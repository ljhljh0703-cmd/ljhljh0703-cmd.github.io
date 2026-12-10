# 대상 저장소에 버그 하나씩 심은 커밋을 만들고, 시험이 깨지는 것만 장애 사례로 남긴다. 사례마다 CI 기록(시험 출력)을 함께 저장한다
import ast, json, pathlib, random, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
TARGET = ROOT / "target"
OUT = ROOT / "incidents"
FILES = ["src/graph.py", "src/verify.py", "src/score.py", "src/loop.py"]
FUNCS = {"season_of", "season_months", "season_label", "prev_season", "ly", "parse_ref", "lookup", "same", "says_matches", "row_mentions",
         "verify", "to_scorable", "mix_error", "_months_before", "review", "apply_replaces"}
CMP = {ast.Lt: "<=", ast.LtE: "<", ast.Gt: ">=", ast.GtE: ">", ast.Eq: "!=", ast.NotEq: "=="}
BIN = {ast.Add: "-", ast.Sub: "+", ast.Mult: "/", ast.Div: "*"}
MSG = {"src/graph.py": ["시즌 계산 정리", "시즌 이름 표기 다듬기", "달 계산 단순화"],
       "src/verify.py": ["근거 대조 규칙 다듬기", "대조기 허용 오차 조정", "근거 번호 처리 정리"],
       "src/score.py": ["채점 함수 정리", "비중 오차 계산 다듬기"],
       "src/loop.py": ["교훈 효과 판정 정리", "교훈 대체 처리 다듬기"]}


def func_spans(tree):
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name in FUNCS:
            yield n


def candidates(path):
    src = (TARGET / path).read_text()
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    offs = [0]
    for l in lines:
        offs.append(offs[-1] + len(l.encode()))
    b = src.encode()

    def pos(lineno, col):
        return offs[lineno - 1] + col

    out = []
    for fn in func_spans(tree):
        for n in ast.walk(fn):
            reps = []
            if isinstance(n, ast.Compare) and len(n.ops) == 1 and type(n.ops[0]) in CMP:
                L, R = n.left, n.comparators[0]
                a, z = pos(L.end_lineno, L.end_col_offset), pos(R.lineno, R.col_offset)
                seg = b[a:z].decode()
                old = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}[type(n.ops[0])]
                if old in seg:
                    reps.append(("비교 연산자", a, z, seg.replace(old, CMP[type(n.ops[0])], 1)))
            elif isinstance(n, ast.BinOp) and type(n.op) in BIN:
                L, R = n.left, n.right
                a, z = pos(L.end_lineno, L.end_col_offset), pos(R.lineno, R.col_offset)
                seg = b[a:z].decode()
                old = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}[type(n.op)]
                if seg.strip() == old:
                    reps.append(("산술 연산자", a, z, seg.replace(old, BIN[type(n.op)], 1)))
            elif isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
                a, z = pos(n.lineno, n.col_offset), pos(n.end_lineno, n.end_col_offset)
                v = n.value
                nv = (v + 1) if isinstance(v, int) else round(v * 10, 6)
                reps.append(("상수", a, z, repr(nv)))
            elif isinstance(n, ast.BoolOp):
                for i in range(len(n.values) - 1):
                    L, R = n.values[i], n.values[i + 1]
                    a, z = pos(L.end_lineno, L.end_col_offset), pos(R.lineno, R.col_offset)
                    seg = b[a:z].decode()
                    old, new = (" and ", " or ") if isinstance(n.op, ast.And) else (" or ", " and ")
                    if old in seg:
                        reps.append(("논리 연산자", a, z, seg.replace(old, new, 1)))
            elif isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Slice):
                s = n.slice
                for part in (s.lower, s.upper):
                    if isinstance(part, ast.Constant) and isinstance(part.value, int):
                        a, z = pos(part.lineno, part.col_offset), pos(part.end_lineno, part.end_col_offset)
                        reps.append(("자르기 범위", a, z, repr(part.value + 1)))
            for kind, a, z, new in reps:
                mut = (b[:a] + new.encode() + b[z:]).decode()
                line = src[: len(b[:a].decode())].count("\n") + 1
                out.append({"file": path, "func": fn.name, "kind": kind, "line": line, "old": b[a:z].decode(), "new": new, "source": mut})
    return out


def run_tests(workdir):
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-x"], cwd=workdir,
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout[-6000:]


def try_mutant(m):
    with tempfile.TemporaryDirectory() as td:
        w = pathlib.Path(td) / "repo"
        shutil.copytree(TARGET, w, symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
        (w / m["file"]).write_text(m["source"])
        try:
            rc, log = run_tests(w)
        except subprocess.TimeoutExpired:
            return None
    return (m, rc, log)


def main(n_pick=40, seed=11):
    random.seed(seed)
    cands = [c for f in FILES for c in candidates(f)]
    random.shuffle(cands)
    print("후보", len(cands), flush=True)
    killed = []
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(try_mutant, cands):
            if r and r[1] != 0:
                killed.append(r)
    print("시험이 깨지는 변형", len(killed), "/", len(cands), flush=True)
    # 함수마다 고르게 뽑는다
    byf = {}
    for r in killed:
        byf.setdefault(r[0]["func"], []).append(r)
    pick = []
    while len(pick) < n_pick and any(byf.values()):
        for k in list(byf):
            if byf[k] and len(pick) < n_pick:
                pick.append(byf[k].pop())
    OUT.mkdir(exist_ok=True)
    meta = []
    for i, (m, rc, log) in enumerate(pick, 1):
        d = OUT / f"inc{i:02d}"
        d.mkdir(exist_ok=True)
        (d / "ci_log.txt").write_text(log)
        (d / "mutant.py").write_text(m["source"])
        msg = random.choice(MSG[m["file"]])
        meta.append({"id": f"inc{i:02d}", "file": m["file"], "func": m["func"], "kind": m["kind"], "line": m["line"], "old": m["old"],
                     "new": m["new"], "commit_msg": msg})
    (OUT / "incidents.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print("사례", len(meta))


if __name__ == "__main__":
    main()
