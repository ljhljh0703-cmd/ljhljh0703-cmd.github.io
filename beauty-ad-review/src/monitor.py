# 운영 점검표: 결과 파일에서 매주 볼 숫자를 뽑아 기준을 넘으면 경고하고, 기준 원문이 바뀌었는지 확인한다
# 사용: python3 monitor.py            (점검표 출력, 경고가 있으면 종료 코드 1)
#       python3 monitor.py --save-law (지금 기준 원문을 기준값으로 저장)
import json, sys, hashlib, pathlib, re
from llm import ROOT

PRICE = {"입력": 2 / 1e6, "출력": 10 / 1e6}   # Claude Sonnet 5.5, 달러
LIMIT = {"버린 인용": 0.02, "빠진 강점": 0.08, "남은 걸림": 0, "새 숫자": 0, "검사 1건 비용": 0.02, "정상 오탐": 0.05}
R = ROOT / "results"


def load(name):
    p = R / name
    return json.load(open(p, encoding="utf-8")) if p.exists() else None


def points(k):
    if isinstance(k, str):
        try: k = json.loads(k)
        except Exception: return []
    return [p for p in k if isinstance(p, dict) and "kept" in p]


rows, warn = [], []


def add(name, value, shown):
    rows.append((name, shown, LIMIT.get(name)))
    if name in LIMIT and value > LIMIT[name]:
        warn.append(name)


u = load("blind_합침_사용량.json"); J = load("blind_합침.json"); C = json.load(open(ROOT / "data/blind_copies.json", encoding="utf-8"))
if u and J:
    add("버린 인용", u["버림"] / max(u["인용"], 1), f'{u["버림"]} / {u["인용"]}')
    cost = (u["입력"] * PRICE["입력"] + u["출력"] * PRICE["출력"]) / len(J)
    add("검사 1건 비용", cost, f"{cost:.4f}달러")
    ok = [r for c, r in zip(C, J) if not c["labels"]]
    fp = sum(any(h["코드"] != "CHECK" for h in r["걸린 것"]) for r in ok)
    add("정상 오탐", fp / max(len(ok), 1), f"{fp} / {len(ok)}")
    ck = sum(bool(r["걸린 것"]) and all(h["코드"] == "CHECK" for h in r["걸린 것"]) for r in ok)
    add("정상 문구 실증 확인", ck / max(len(ok), 1), f"{ck} / {len(ok)}")
F = load("blind_fix.json")
if F:
    left = sum(bool(r["남은 걸림"]) for r in F.values())
    add("남은 걸림", left, f"{left} / {len(F)}")
    nn = sum(bool(r["새 숫자"]) for r in F.values())
    add("새 숫자", nn, f"{nn} / {len(F)}")
    tot = lost = 0
    for r in F.values():
        d = r.get("되살림", {})
        k = points(d["강점"]) if d.get("상태") == "받아들임" else points(r["강점"])
        tot += len(k); lost += sum(1 for p in k if not p["kept"] and p.get("needed") is False)
    add("빠진 강점", lost / max(tot, 1), f"{lost} / {tot}")

# 기준 원문 바뀜
law = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "data/law").glob("*.txt"))}
base = ROOT / "data/law_hash.json"
if "--save-law" in sys.argv:
    json.dump(law, open(base, "w"), ensure_ascii=False, indent=1); print("기준값 저장", len(law)); sys.exit(0)
changed = []
if base.exists():
    old = json.load(open(base))
    changed = [k for k in law if old.get(k) != law[k]] + [k for k in old if k not in law]
if changed:
    warn.append("기준 원문 바뀜")

print("| 항목 | 값 | 경고 기준 |\n|---|---|---|")
for n, v, l in rows:
    print(f"| {n} | {v} | {'' if l is None else ('0 초과' if l == 0 else f'{l} 초과')} |")
print(f"| 기준 원문 | {'바뀜: ' + ', '.join(changed) if changed else '그대로'} | 바뀌면 |")
print("\n경고:", ", ".join(warn) if warn else "없음")
sys.exit(1 if warn else 0)
