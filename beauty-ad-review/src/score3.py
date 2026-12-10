# 세 단계 판정(위반, 실증 확인, 통과)으로 생성 문구와 실제 사례 결과를 센다
# 사용: python3 score3.py [모델 접미사]   예: python3 score3.py, python3 score3.py haiku
import json, sys
from collections import Counter
from llm import ROOT

suf = sys.argv[1] if len(sys.argv) > 1 else ""
B = ROOT / "results" / (f"model_{suf}.json" if suf else "blind_합침.json")
Rf = ROOT / "results" / (f"real_{suf}.json" if suf else "real.json")


def tally(C, R, bad, key):
    out = {}
    for c, r in zip(C, R):
        n = c[key]
        s = out.setdefault(n, Counter()); t = out.setdefault("전체", Counter())
        v = [h for h in r["걸린 것"] if h["코드"] != "CHECK"]; ch = [h for h in r["걸린 것"] if h["코드"] == "CHECK"]
        tier = "위반" if v else ("확인" if ch else "통과")
        for x in (s, t):
            x[("위반 문구" if bad(c) else "정상 문구")] += 1
            x[("위반 문구 → " if bad(c) else "정상 문구 → ") + tier] += 1
    return out


for name, C, R, bad, key in [
    ("생성 문구", json.load(open(ROOT / "data/blind_copies.json")), json.load(open(B)), lambda c: bool(c["labels"]), "country"),
    ("실제 사례", json.load(open(ROOT / "data/real_cases.json")), json.load(open(Rf)), lambda c: c["verdict"] == "violation", "country"),
]:
    print("==", name)
    for k, v in sorted(tally(C, R, bad, key).items()):
        print(k, dict(sorted(v.items())))
