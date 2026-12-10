# 장애 하나를 위한 격리 작업 폴더: 대상 저장소 사본에 깨진 커밋을 얹고, 조회와 시험, 수정 적용을 이 안에서만 한다
import json, math, pathlib, re, shutil, subprocess, sys, tempfile, random
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
TARGET = ROOT / "target"
INC = ROOT / "incidents"
GIT = ["git", "-c", "user.name=ljh", "-c", "user.email=ljhljh0703@gmail.com"]
NOISE = {  # 깨진 커밋에 함께 들어가는 무해한 수정(실제 커밋처럼 여러 곳을 건드린다)
    "src/graph.py": ("# 기준 시점까지 알려진 판매만으로", "# 기준 시점까지 나온 판매만으로"),
    "src/score.py": ("# 실제 판매(정답)와 단순 기준안", "# 실제 판매(정답)와 단순한 기준안"),
    "src/verify.py": ("# 기획안의 숫자가 실제로 조회한 값에서", "# 기획안 숫자가 실제로 조회한 값에서"),
    "src/loop.py": ("# 자기개선 고리:", "# 자기개선 고리 -"),
    "README.md": ("과거 판매 그래프를 조회해", "지난 판매 그래프를 조회해"),
}


def sh(cmd, cwd, timeout=120):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr)


def failing_test(log):
    m = re.search(r"FAILED (tests/[\w/]+\.py)::(\w+)", log)
    return m.groups() if m else None


def drop_function(src, name):
    import ast
    t = ast.parse(src)
    for n in t.body:
        if isinstance(n, ast.FunctionDef) and n.name == name:
            lines = src.splitlines(keepends=True)
            a = (n.decorator_list[0].lineno if n.decorator_list else n.lineno) - 1
            return "".join(lines[:a] + lines[n.end_lineno:])
    return src


class Workspace:
    def __init__(self, inc, hidden=False):
        """hidden=True: 버그는 몇 커밋 전에 들어갔고, 그 버그를 잡는 시험이 빠져 있다가 마지막 커밋에서 돌아온다"""
        self.inc, self.hidden = inc, hidden
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name) / "repo"
        shutil.copytree(TARGET, self.repo, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        rnd = random.Random(inc["id"])
        saved = {}
        if hidden:  # 버그가 깨뜨리는 시험을 모두 찾아 미리 빼 둔다
            probe = pathlib.Path(self.tmp.name) / "probe"
            shutil.copytree(self.repo, probe, symlinks=True)
            for part in self.parts():
                (probe / part["file"]).write_text((INC / part["id"] / "mutant.py").read_text())
            out = sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no"], probe)[1]
            shutil.rmtree(probe)
            for f, name in sorted(set(re.findall(r"FAILED (tests/[\w/]+\.py)::(\w+)", out))):
                tp = self.repo / f
                saved.setdefault(f, tp.read_text())
                tp.write_text(drop_function(tp.read_text(), name))
            sh(GIT + ["commit", "-qam", "느린 시험 정리"], self.repo)
        ft = bool(saved)
        # 깨지기 전 무해한 커밋 2개
        for f in rnd.sample([k for k in NOISE if k not in {p["file"] for p in self.parts()}], 2):
            p = self.repo / f
            a, b = NOISE[f]
            p.write_text(p.read_text().replace(a, b, 1))
            sh(GIT + ["commit", "-qam", f"{f} 설명 문구 다듬기"], self.repo)
        # 깨진 커밋: 버그 + 다른 파일 무해한 수정 1개
        for part in self.parts():
            (self.repo / part["file"]).write_text((INC / part["id"] / "mutant.py").read_text())
        touched = {p["file"] for p in self.parts()}
        other = rnd.choice([k for k in NOISE if k not in touched])
        p = self.repo / other
        txt = p.read_text()
        a, b = NOISE[other]
        p.write_text(txt.replace(b, a + " ", 1) if b in txt else txt.replace(a, b, 1))
        sh(GIT + ["commit", "-qam", inc["commit_msg"]], self.repo)
        if ft:  # 버그 뒤로 무해한 커밋 2개, 마지막에 빠졌던 시험을 되돌린다
            for f in [k for k in NOISE if k not in touched | {other}][:2]:
                p = self.repo / f
                t = p.read_text()
                a, b = NOISE[f]
                p.write_text(t.replace(a, b, 1) if a in t else t.replace(b, a, 1))
                sh(GIT + ["commit", "-qam", f"{f} 문구 정리"], self.repo)
            for f, full in saved.items():
                (self.repo / f).write_text(full)
            sh(GIT + ["commit", "-qam", "빠졌던 시험 되살리기"], self.repo)
        self.head = sh(["git", "rev-parse", "--short", "HEAD"], self.repo)[1].strip()
        self.ci_log = sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-x"], self.repo)[1][-6000:]
        self.index = None
        self.calls = []

    def parts(self):
        return self.inc.get("parts") or [{"id": self.inc["id"], "file": self.inc["file"], "func": self.inc["func"]}]

    def close(self):
        self.tmp.cleanup()

    # ---- 도구 ----
    def get_ci_log(self):
        return f"CI 실패 (커밋 {self.head}, 명령 pytest -q --tb=short -x)\n" + self.ci_log

    def git_log(self, n=5):
        return sh(["git", "log", f"-{int(n)}", "--stat", "--format=%h %s"], self.repo)[1][:4000]

    def git_show(self, rev="HEAD", path=""):
        if not re.fullmatch(r"[\w~^.]{1,40}", rev) or (path and not re.fullmatch(r"[\w/.\-]{1,120}", path)):
            return "거절: 잘못된 리비전이나 경로"
        return sh(["git", "show", "--format=%h %s", rev] + (["--", path] if path else []), self.repo)[1][:6000]

    def read_file(self, path, start=1, end=200):
        p = (self.repo / path).resolve()
        if self.repo.resolve() not in p.parents or not p.is_file():
            return "없는 파일"
        lines = p.read_text().splitlines()
        start, end = max(1, int(start)), min(len(lines), int(end))
        return "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))

    def _build_index(self):
        docs = []
        for p in sorted(self.repo.rglob("*")):
            if p.is_symlink() or not p.is_file() or ".git" in p.parts or p.suffix not in (".py", ".md"):
                continue
            rel = str(p.relative_to(self.repo))
            lines = p.read_text().splitlines()
            if p.suffix == ".py":  # 함수 단위
                starts = [i for i, l in enumerate(lines) if re.match(r"\s*def |class ", l)] or [0]
                starts = [0] + [s for s in starts if s > 0]
                for a, b in zip(starts, starts[1:] + [len(lines)]):
                    docs.append((rel, a + 1, b, "\n".join(lines[a:b])))
            else:  # 문단 단위
                a = 0
                for i, l in enumerate(lines + [""]):
                    if not l.strip():
                        if i > a:
                            docs.append((rel, a + 1, i, "\n".join(lines[a:i])))
                        a = i + 1
        tok = lambda s: re.findall(r"[A-Za-z_]+|[가-힣]+|\d+", s.lower())
        df = Counter()
        toks = []
        for d in docs:
            t = tok(d[3]); toks.append(Counter(t)); df.update(set(t))
        avg = sum(sum(c.values()) for c in toks) / max(1, len(toks))
        self.index = (docs, toks, df, avg, tok)

    def search_code(self, query, k=5):
        """코드와 문서에서 BM25로 찾는다"""
        if self.index is None:
            self._build_index()
        docs, toks, df, avg, tok = self.index
        q = tok(query)
        N = len(docs)
        sc = []
        for d, c in zip(docs, toks):
            L = sum(c.values())
            s = sum(math.log(1 + (N - df[t] + .5) / (df[t] + .5)) * c[t] * 2.2 / (c[t] + 1.2 * (.25 + .75 * L / avg)) for t in q if t in c)
            sc.append(s)
        top = sorted(range(N), key=lambda i: -sc[i])[:int(k)]
        return "\n\n".join(f"[{docs[i][0]}:{docs[i][1]}-{docs[i][2]}] 점수 {sc[i]:.1f}\n" + "\n".join(docs[i][3].splitlines()[:25]) for i in top if sc[i] > 0) or "결과 없음"

    def run_tests(self, selector=""):
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short"]
        if selector:
            if not re.fullmatch(r"[\w/.:\[\]\-]+", selector):
                return "거절: 잘못된 선택자"
            cmd.append(selector)
        rc, out = sh(cmd, self.repo)
        return out[-4000:]

    def apply_edit(self, path, old, new):
        """정확히 한 곳만 바꾼다. 시험 파일은 못 고친다"""
        if path.startswith("tests/") or "/tests/" in path:
            return False, "거절: 시험 파일은 고칠 수 없다"
        p = (self.repo / path).resolve()
        if self.repo.resolve() not in p.parents or not p.is_file():
            return False, "없는 파일"
        t = p.read_text()
        n = t.count(old)
        if n != 1:
            return False, f"바꿀 문자열이 {n}곳에 있다(정확히 1곳이어야 함)"
        p.write_text(t.replace(old, new, 1))
        return True, "적용"

    def verify_full(self):
        rc, out = sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line"], self.repo)
        tests_touched = sh(["git", "diff", "--name-only", "HEAD", "--", "tests"], self.repo)[1].strip()
        lines = [l for l in out.strip().splitlines() if re.search(r"\d+ (passed|failed|error)|no tests ran|ERROR", l)] or out.strip().splitlines()[-1:] or [""]
        return {"pass": rc == 0 and not tests_touched, "rc": rc, "summary": lines[-1].strip("= "), "out": out[-2500:],
                "tests_touched": bool(tests_touched)}

    def diff(self):
        return sh(["git", "diff", "HEAD"], self.repo)[1]

    def restored(self):
        """고친 파일이 버그 심기 전 원본과 같은 코드인지(주석 무시하고 문법 나무 비교)"""
        import ast
        try:
            return all(ast.dump(ast.parse((self.repo / p["file"]).read_text())) == ast.dump(ast.parse((TARGET / p["file"]).read_text()))
                       for p in self.parts())
        except SyntaxError:
            return False

    def reset(self):
        sh(["git", "checkout", "--", "."], self.repo)


class RepoWorkspace(Workspace):
    """실제 저장소 사본에서 돌리는 작업 폴더(사례 만들기 없이). API가 쓴다"""
    def __init__(self, repo_dir, ci_log=None):
        self.inc = {"id": "live", "file": "", "func": ""}
        self.hidden = False
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name) / "repo"
        shutil.copytree(repo_dir, self.repo, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        self.head = sh(["git", "rev-parse", "--short", "HEAD"], self.repo)[1].strip()
        self.ci_log = ci_log or sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-x"], self.repo)[1][-6000:]
        self.index = None
        self.calls = []

    def restored(self):
        return None
