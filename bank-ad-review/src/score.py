# 문안 시험 채점: 항목별로 잡은 수, 정상 문안에서 잘못 건 수. 사용: python3 score.py data/dev_copies.json [결과파일]
import json, sys, collections
from check_rules import check
P = {p["id"]: p for p in json.load(open("data/products.json", encoding="utf-8"))}
C = json.load(open(sys.argv[1], encoding="utf-8"))
A = [a for a in sys.argv[2:] if a != "-v"]
R = json.load(open(A[0], encoding="utf-8")) if A else None
hit = collections.Counter(); tot = collections.Counter(); fp = collections.Counter(); clean_bad = 0; rows = []
for i, c in enumerate(C):
    got = {h["코드"] for h in (R[i]["걸린 것"] if R else check(c["text"], P[c["product"]]))}
    want = set(c["labels"])
    for l in want:
        tot[l] += 1; hit[l] += l in got
    extra = got - want
    for l in extra:
        fp[l] += 1
    if not want and got:
        clean_bad += 1
    rows.append((i, c["product"], sorted(want), sorted(got)))
print("위반 문안", sum(1 for c in C if c["labels"]), "정상", sum(1 for c in C if not c["labels"]))
print("항목별 잡음:", {k: f"{hit[k]}/{tot[k]}" for k in sorted(tot)})
print("라벨에 없는데 건 것:", dict(fp))
print("정상 문안 중 하나라도 건 수:", clean_bad)
print("위반 문안을 통째로 놓친 수:", sum(1 for _, _, w, g in rows if w and not (set(w) & set(g))))
if "-v" in sys.argv:
    for r in rows:
        if set(r[2]) != set(r[3]):
            print(r)
