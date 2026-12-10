# 규제 기관이 판단한 실제 광고 문구로 검사기를 잰다. 제품 사실은 모르니 기능성, 승인, 실증이 없는 일반 화장품으로 둔다
# 사용: python3 run_real.py data/real_cases.json results/real.json  (이어서 돌릴 수 있음)
import json, sys, time, pathlib, concurrent.futures as cf
import engine
from llm import USAGE

C = json.load(open(sys.argv[1], encoding="utf-8")); out = pathlib.Path(sys.argv[2])
R = json.load(open(out, encoding="utf-8")) if out.exists() else [None] * len(C)
NAT = {"KR": {"구분": "일반화장품", "기능성": []}, "JP": {"区分": "化粧品"}, "US": {"구분": "cosmetic"}, "UK": {"구분": "cosmetic"}}


def prod(c):
    return {"브랜드": "", "명칭": c.get("product", ""), "종류": c.get("product", ""), "성분": [],
            "나라별": {c["country"]: NAT[c["country"]]}, "실증": []}


def one(i):
    c = C[i]; t = time.time()
    h = engine.review(c["copy"], c["country"], prod(c))
    return {"걸린 것": h, "초": round(time.time() - t, 1)}


T0 = time.time()
todo = [i for i, r in enumerate(R) if r is None]
with cf.ThreadPoolExecutor(24) as ex:
    fut = {ex.submit(one, i): i for i in todo}
    try:
        for f in cf.as_completed(fut, timeout=165):
            try:
                R[fut[f]] = f.result()
            except Exception as e:
                print("실패", fut[f], e)
    except cf.TimeoutError:
        pass
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

S = {}
for c, r in zip(C, R):
    if r is None: continue
    s = S.setdefault(c["country"], {"위반": 0, "잡음": 0, "문제없음": 0, "잘못 걸음": 0})
    if c["verdict"] == "violation":
        s["위반"] += 1; s["잡음"] += bool(r["걸린 것"])
    else:
        s["문제없음"] += 1; s["잘못 걸음"] += bool(r["걸린 것"])
for k, v in sorted(S.items()): print(k, v)
print("남음", sum(r is None for r in R), "토큰", USAGE, round(time.time() - T0))
