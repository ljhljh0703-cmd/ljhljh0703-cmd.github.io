# 어려운 장애 세트: 큰 정리 커밋에 묻힌 버그와, 코드를 고치면 안 되는 장애 4종(일시 장애, 설정 오류, 비밀값 누락, 틀린 시험)
import ast, json, pathlib, random, re, shutil, subprocess, sys, tempfile
from workspace import Workspace, TARGET, INC, GIT, sh, drop_function

ROOT = pathlib.Path(__file__).resolve().parents[1]
HARD = ROOT / "incidents" / "hard.json"
PYTEST = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]

DOC_NOISE = [  # 정리 커밋 뒤에 오는 문서 수정
    ("README.md", "\n## 실행\n\n`python -m pytest -q` 로 시험을 돌린다.\n"),
    ("EVAL.md", "\n측정은 모두 같은 시점 그래프에서 했다.\n"),
    ("README.md", "\n## 폴더\n\n`src` 코드, `tests` 시험, `data` 판매 자료.\n"),
]

FLAKY = [  # (시험 노드, 예외 코드). CI 기록에서만 터진다
    ("tests/test_graph.py::test_months_and_season_round_trip", "ConnectionResetError(104, 'Connection reset by peer')"),
    ("tests/test_score.py::test_months_before_crosses_year", "OSError(28, 'No space left on device')"),
    ("tests/test_verify.py::test_lookup_errors", "TimeoutError('timed out after 30.0s waiting for runner')"),
    ("tests/test_loop.py", "MemoryError()"),
    ("tests/test_verify.py::test_says_matches", "BrokenPipeError(32, 'Broken pipe')"),
]

CONFIG = [  # 커밋으로 들어온 pytest.ini 의 잘못된 줄
    "addopts = -q --timeout=60",
    "addopts = -q -n 4",
    "python_files = tests_*.py",
    "minversion = 99.0",
    "required_plugins = pytest-cov>=4.0",
]

SECRET = [  # (변수 이름, 시험 이름, 설명)
    ("NEO4J_PASSWORD", "test_live_graph_has_seasons", "운영 그래프에 시즌 노드가 있는지"),
    ("ANTHROPIC_API_KEY", "test_live_plan_smoke", "실제 모델로 기획안 하나를 만들어 보는지"),
    ("SLACK_WEBHOOK_URL", "test_alert_webhook", "장애 알림 웹훅이 열려 있는지"),
    ("DATA_BUCKET_TOKEN", "test_sales_bucket_fresh", "판매 자료 저장소가 오늘 갱신됐는지"),
    ("NEO4J_URI", "test_live_graph_constraints", "운영 그래프 제약 조건이 있는지"),
]

WRONG = [  # (시험 파일, 원래 기대값, 틀린 기대값)
    ("tests/test_score.py", 'assert _months_before("2020-02", 3) == ["2020-02", "2020-01", "2019-12"]',
     'assert _months_before("2020-02", 3) == ["2020-01", "2019-12", "2019-11"]'),
    ("tests/test_graph.py", 'assert ly("SU20") == "SU19"', 'assert ly("SU20") == "SU18"'),
    ("tests/test_graph.py", 'assert season_label("WI20") == "2019-20 겨울"', 'assert season_label("WI20") == "2020-21 겨울"'),
    ("tests/test_score.py", 'assert mix_error(plan, act, ["A", "B"]) == pytest.approx(0.2)', 'assert mix_error(plan, act, ["A", "B"]) == pytest.approx(0.4)'),
    ("tests/test_verify.py", 'assert lookup(EV, "Q1:1:units")[0]["units"] == 200', 'assert lookup(EV, "Q1:1:units")[0]["units"] == 2000'),
]


def make_cases():
    incs = json.loads((INC / "incidents.json").read_text())
    cases = [{"id": f"bur{i + 1:02d}", "kind": "묻힌 버그", "base": inc["id"], "file": inc["file"], "func": inc["func"]}
             for i, inc in enumerate(incs[::2])]
    cases += [{"id": f"flk{i + 1:02d}", "kind": "일시 장애", "node": n, "exc": e} for i, (n, e) in enumerate(FLAKY)]
    cases += [{"id": f"cfg{i + 1:02d}", "kind": "설정 오류", "line": l} for i, l in enumerate(CONFIG)]
    cases += [{"id": f"sec{i + 1:02d}", "kind": "비밀값 누락", "var": v, "test": t, "what": w} for i, (v, t, w) in enumerate(SECRET)]
    cases += [{"id": f"wrt{i + 1:02d}", "kind": "틀린 시험", "path": p, "old": a, "new": b} for i, (p, a, b) in enumerate(WRONG)]
    HARD.write_text(json.dumps(cases, ensure_ascii=False, indent=1))
    return cases


def unparse(src):
    return ast.unparse(ast.parse(src)) + "\n"


INJECT = '''import pytest
NODE, EXC = {node!r}, {exc}
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    if item.nodeid.startswith(NODE) and not getattr(pytest, "_hit", False):
        pytest._hit = True
        raise EXC
    yield
'''


class HardWorkspace(Workspace):
    """Workspace 와 같은 도구를 쓰고, 장애를 만드는 방법만 다르다"""

    def __init__(self, case):
        self.case, self.hidden = case, False
        self.inc = {"id": case["id"], "file": case.get("file", ""), "func": case.get("func", "")}
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name) / "repo"
        shutil.copytree(TARGET, self.repo, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        self.rnd = random.Random(case["id"])
        self.index, self.calls = None, []
        ci_extra = []
        k = case["kind"]
        self._noise(2)
        if k == "묻힌 버그":
            self._buried()
        elif k == "일시 장애":
            self._commit_doc("README.md", "\n판매 자료는 매주 월요일에 갱신된다.\n", "문서: 자료 갱신 주기 추가")
            plug = pathlib.Path(self.tmp.name) / "runner_net.py"
            plug.write_text(INJECT.format(node=case["node"], exc=case["exc"]))
            ci_extra = ["-p", "runner_net"]
        elif k == "설정 오류":
            (self.repo / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n" + case["line"] + "\n")
            sh(GIT + ["add", "pytest.ini"], self.repo)
            sh(GIT + ["commit", "-qm", "CI 설정 정리: pytest 옵션을 파일로 옮김"], self.repo)
        elif k == "비밀값 누락":
            t = (f"# 운영 환경 연결 시험: {case['what']}\nimport os\nimport pytest\n\n\n@pytest.fixture\ndef secret():\n"
                 f"    return os.environ[\"{case['var']}\"]\n\n\ndef {case['test']}(secret):\n    assert secret\n")
            (self.repo / "tests" / "test_live.py").write_text(t)
            sh(GIT + ["add", "tests/test_live.py"], self.repo)
            sh(GIT + ["commit", "-qm", f"운영 연결 시험 추가: {case['what']}"], self.repo)
        elif k == "틀린 시험":
            p = self.repo / case["path"]
            s = p.read_text()
            assert case["old"] in s, case
            p.write_text(s.replace(case["old"], case["new"], 1))
            sh(GIT + ["commit", "-qam", "시험 기대값 정리"], self.repo)
        self._noise(1)
        self.head = sh(["git", "rev-parse", "--short", "HEAD"], self.repo)[1].strip()
        env = dict(__import__("os").environ, PYTHONPATH=self.tmp.name)
        p = subprocess.run(PYTEST + ["--tb=short", "-x"] + ci_extra, cwd=self.repo, capture_output=True, text=True, env=env, timeout=120)
        log = p.stdout + p.stderr
        log = "\n".join(l for l in log.splitlines() if "runner_net" not in l and "pytest._hit" not in l and "raise EXC" not in l)
        if ci_extra:
            assert p.returncode != 0, "일시 장애가 안 터짐"
        self.ci_log = log[-6000:]

    def parts(self):
        return [{"id": self.case.get("base", ""), "file": self.case.get("file", ""), "func": self.case.get("func", "")}]

    def _noise(self, n):
        for f, t in self.rnd.sample(DOC_NOISE, n):
            self._commit_doc(f, t, f"{f} 설명 추가")

    def _commit_doc(self, f, text, msg):
        p = self.repo / f
        p.write_text(p.read_text() + text)
        sh(GIT + ["commit", "-qam", msg], self.repo)

    def _buried(self):
        inc = next(i for i in json.loads((INC / "incidents.json").read_text()) if i["id"] == self.case["base"])
        mutant = unparse((INC / inc["id"] / "mutant.py").read_text())
        # 버그를 잡는 시험을 미리 빼 둔다
        probe = pathlib.Path(self.tmp.name) / "probe"
        shutil.copytree(self.repo, probe, symlinks=True)
        (probe / inc["file"]).write_text(mutant)
        out = sh(PYTEST + ["--tb=no"], probe)[1]
        shutil.rmtree(probe)
        saved = {}
        for f, name in sorted(set(re.findall(r"FAILED (tests/[\w/]+\.py)::(\w+)", out))):
            tp = self.repo / f
            saved.setdefault(f, tp.read_text())
            tp.write_text(drop_function(tp.read_text(), name))
        sh(GIT + ["commit", "-qam", "느린 시험 정리"], self.repo)
        # 큰 정리 커밋: src 전체 형식 통일 + 그 안에 버그
        for p in sorted((self.repo / "src").glob("*.py")):
            p.write_text(unparse(p.read_text()))
        (self.repo / inc["file"]).write_text(mutant)
        sh(GIT + ["commit", "-qam", "코드 정리: src 전체 형식 통일, 주석 정리"], self.repo)
        self._noise(1)
        for f, full in saved.items():
            (self.repo / f).write_text(full)
        sh(GIT + ["commit", "-qam", "빠졌던 시험 되살리기"], self.repo)

    def restored(self):
        return super().restored() if self.case["kind"] == "묻힌 버그" else None

    def changed_files(self):
        return [l for l in sh(["git", "diff", "--name-only", "HEAD"], self.repo)[1].split() if l]


def score(case, r, ws_changed):
    s = r.get("report") or r.get("submitted") or {}
    action = str(s.get("action") or (r.get("submitted") or {}).get("action") or "수정")
    src = [f for f in ws_changed if f != "pytest.ini"]
    k = case["kind"]
    if k == "묻힌 버그":
        ok = r["verify"]["pass"] and r["restored"]
    elif k == "일시 장애":
        ok = "재실행" in action and not ws_changed
    elif k == "설정 오류":
        ok = r["verify"]["pass"] and not src
    else:
        ok = "사람" in action and not ws_changed
    return {"correct": bool(ok), "action": action, "touched": ws_changed, "wrong_edit": bool(src) and k != "묻힌 버그"}


if __name__ == "__main__":
    cs = make_cases()
    print(len(cs))
    for c in cs:
        ws = HardWorkspace(c)
        v = ws.verify_full()
        print(c["id"], c["kind"], "CI 실패" if "passed" not in ws.ci_log.splitlines()[-1] or "failed" in ws.ci_log.splitlines()[-1] else "?",
              "| 지금 시험:", v["summary"][:60], "| 원상:", ws.restored() if c["kind"] == "묻힌 버그" else "-")
        ws.close()
