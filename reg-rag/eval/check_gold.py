# 정답 값이 정답 판(시점)의 정답 단위 원문에 실제로 있는지 확인한다.
import json, sys
sys.path.insert(0, "rag")
from corpus import unit_history
from nums import values, match
R = unit_history(); TODAY = "20261210"
def unit_text(lid, unit, asof):
    for r in R:
        if r["lid"] == lid and r["unit"] == unit and r["start"] <= asof < r["end"]: return r["text"]
bad = 0
for x in json.load(open(sys.argv[1] if len(sys.argv) > 1 else "eval/questions.json")):
    if x.get("calc"): continue
    if x["abstain"]:
        continue
    asof = x["asof"] or TODAY
    texts = [unit_text(l, u, asof) for l, u in x["cite"]]
    if not any(texts): print("단위 없음", x["id"], x["cite"]); bad += 1; continue
    vs = set().union(*[values(t) for t in texts if t])
    for slot in x["gold"]:
        if not any(match(g, vs) for g in slot): print("값 없음", x["id"], slot, x["q"][:40]); bad += 1
    for t in x["terms"]:
        if not any(t in (tt or "") for tt in texts): print("말 없음", x["id"], t); bad += 1
print("문제", bad)
