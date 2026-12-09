# 시험 문안을 판정해 결과를 저장한다. 사용: python3 run_copies.py data/dev_copies.json 합침 결과.json  (이어서 돌릴 수 있음)
import json, sys, time, concurrent.futures as cf, pathlib
import engine
P = {p["id"]: p for p in json.load(open("data/products.json", encoding="utf-8"))}
C = json.load(open(sys.argv[1], encoding="utf-8")); mode = sys.argv[2]; out = pathlib.Path(sys.argv[3])
R = json.load(open(out, encoding="utf-8")) if out.exists() else [None] * len(C)
T0 = time.time()
todo = [i for i, r in enumerate(R) if r is None]
with cf.ThreadPoolExecutor(8) as ex:
    fut = {ex.submit(engine.review, C[i]["text"], P[C[i]["product"]], mode): i for i in todo}
    for f in cf.as_completed(fut, timeout=165):
        R[fut[f]] = {"걸린 것": f.result()}
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("남음", sum(r is None for r in R), "토큰", engine.USAGE, round(time.time() - T0))
