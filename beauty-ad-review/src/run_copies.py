# 시험 문구를 판정해 저장하고 채점한다. 사용: python3 run_copies.py data/dev_copies.json 합침 results/dev_합침.json  (이어서 돌릴 수 있음)
import json, sys, time, pathlib, concurrent.futures as cf
import engine
from llm import USAGE, ROOT

P = {p["id"]: p for p in json.load(open(ROOT / "data/products.json", encoding="utf-8"))}
C = json.load(open(sys.argv[1], encoding="utf-8")); mode = sys.argv[2]; out = pathlib.Path(sys.argv[3])
out.parent.mkdir(exist_ok=True)
R = json.load(open(out, encoding="utf-8")) if out.exists() else [None] * len(C)
todo = [i for i, r in enumerate(R) if r is None]
T0 = time.time()
with cf.ThreadPoolExecutor(24) as ex:
    def one(i):
        t = time.time(); h = engine.review(C[i]["text"], C[i]["country"], P[C[i]["product"]], mode)
        return {"걸린 것": h, "초": round(time.time() - t, 1)}
    fut = {ex.submit(one, i): i for i in todo}
    try:
        for f in cf.as_completed(fut, timeout=160):
            try:
                R[fut[f]] = f.result()
            except Exception as e:
                print("실패", fut[f], e)
    except cf.TimeoutError:
        pass
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
st = pathlib.Path(str(out).replace(".json", "_사용량.json"))
S = json.load(open(st)) if st.exists() else {"입력": 0, "출력": 0, "인용": 0, "버림": 0, "벽시계초": 0}
for k in ("입력", "출력"): S[k] += USAGE[k]
for k in ("인용", "버림"): S[k] += engine.DROPS[k]
S["벽시계초"] += round(time.time() - T0)
json.dump(S, open(st, "w"), ensure_ascii=False)
print("남음", sum(r is None for r in R), "토큰", USAGE, round(time.time() - T0))
