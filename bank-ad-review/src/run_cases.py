# 금융당국 보도자료에 실린 위반 유형과 문구로 만든 문안 시험. 사용: python3 run_cases.py
import json, time, concurrent.futures as cf
import engine
P = {p["id"]: p for p in json.load(open("data/case_products.json", encoding="utf-8"))}
import sys
C = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/case_copies.json", encoding="utf-8"))
T0 = time.time()
with cf.ThreadPoolExecutor(10) as ex:
    R = list(ex.map(lambda c: engine.review(c["text"], P[c["product"]]), C))
json.dump(R, open("results/" + ("case_blind" if len(sys.argv) > 1 else "case_merge") + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for c, r in zip(C, R):
    got = sorted({h["코드"] for h in r}); ok = (set(c["labels"]) <= set(got)) if c["labels"] else not got
    print("맞음" if ok else "틀림", c.get("id", ""), c.get("case", c.get("why", "")[:40]), "기대", c["labels"], "걸린", got)
    if not ok:
        for h in r: print("    ", h["코드"], "|", h["구절"][:40], "|", h["이유"][:90])
print("토큰", engine.USAGE, round(time.time() - T0))
