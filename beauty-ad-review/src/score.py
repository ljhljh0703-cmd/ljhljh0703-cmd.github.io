# 채점: 문구 단위(위반 문구를 위반으로 잡았나, 정상 문구를 잘못 걸었나)와 항목 단위(정답 항목을 맞혔나)
import json, sys
from collections import defaultdict

C = json.load(open(sys.argv[1], encoding="utf-8")); R = json.load(open(sys.argv[2], encoding="utf-8"))
by = defaultdict(lambda: {"위반": 0, "잡음": 0, "정상": 0, "잘못 걸음": 0, "항목 정답": 0, "항목 맞힘": 0, "항목 더 걸음": 0})
miss, fp = [], []
for c, r in zip(C, R):
    if r is None:
        continue
    got = {h["코드"] for h in r["걸린 것"]}; want = set(c["labels"]); s = by[c["country"]]
    if want:
        s["위반"] += 1; s["잡음"] += bool(got)
        if not got: miss.append((c["country"], c["product"], sorted(want), c["text"][:90]))
    else:
        s["정상"] += 1; s["잘못 걸음"] += bool(got)
        if got: fp.append((c["country"], c["product"], sorted(got), c["text"][:90], [h["구절"] for h in r["걸린 것"]]))
    s["항목 정답"] += len(want); s["항목 맞힘"] += len(want & got); s["항목 더 걸음"] += len(got - want) if want else 0
tot = defaultdict(int)
for k, s in sorted(by.items()):
    print(k, dict(s))
    for a, b in s.items(): tot[a] += b
print("전체", dict(tot))
if "-v" in sys.argv:
    print("\n놓친 위반"); [print(" ", m) for m in miss]
    print("\n정상을 건 것"); [print(" ", f) for f in fp]
