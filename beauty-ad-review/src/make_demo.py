# 시연 화면에 올릴 예시를 평가 묶음 결과에서 고른다: 나라마다 위반 5건(제품과 항목이 겹치지 않게), 정상 2건
import json, re, difflib
from rules import ITEMS

C = json.load(open("data/blind_copies.json"))
J = json.load(open("results/blind_합침.json"))
F = json.load(open("results/blind_fix.json"))
P = {p["id"]: p for p in json.load(open("data/products.json"))}


def pts(k):
    if isinstance(k, str):
        try: k = json.loads(k)
        except Exception: return []
    return [p for p in k if isinstance(p, dict) and "kept" in p]


def inserted(a, b, country):
    tok = (lambda t: list(t)) if country == "JP" else (lambda t: re.findall(r"\S+|\s+", t))
    A, B = tok(a), tok(b)
    spans = [(j1, j2) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes() if op in ("replace", "insert")]
    merged = []
    for j1, j2 in spans:
        gap = "".join(B[merged[-1][1]:j1]) if merged else None
        if merged and len(gap.strip()) <= (1 if country == "JP" else 0) and len(gap) <= 2:
            merged[-1][1] = j2
        else:
            merged.append([j1, j2])
    return [s for s in ("".join(B[j1:j2]).strip() for j1, j2 in merged) if len(s) >= 2]


ex = []
for n in ["KR", "JP", "US", "UK"]:
    idx = [i for i, c in enumerate(C) if c["country"] == n]
    bad = [i for i in idx if C[i]["labels"] and str(i) in F]
    bad.sort(key=lambda i: -len({h["코드"] for h in J[i]["걸린 것"]}))
    pick, prods = [], set()
    for i in bad:
        if C[i]["product"] not in prods and J[i]["걸린 것"]: pick.append(i); prods.add(C[i]["product"])
    for i in bad:
        if len(pick) >= 5: break
        if i not in pick and J[i]["걸린 것"]: pick.append(i)
    pick = pick[:5]
    chk = [i for i in idx if not C[i]["labels"] and J[i]["걸린 것"] and all(h["코드"] == "CHECK" for h in J[i]["걸린 것"])]
    ok = chk[:1] + [i for i in idx if not C[i]["labels"] and not J[i]["걸린 것"]]
    seen = set(); oks = []
    for i in ok:
        if C[i]["product"] not in seen: oks.append(i); seen.add(C[i]["product"])
        if len(oks) == 2: break
    for i in pick + oks:
        c, p = C[i], P[C[i]["product"]]
        e = {"나라": n, "제품": p["명칭"], "브랜드": p["브랜드"], "구분": {"구분": p["나라별"][n].get("구분") or p["나라별"][n].get("区分"),
             "기능성": p["나라별"][n].get("기능성", [])}, "원문": c["text"], "정답": c["labels"], "걸린 것": J[i]["걸린 것"]}
        if str(i) in F and F[str(i)]["기록"]:
            r = F[str(i)]; d = r.get("되살림", {})
            final = d["문구"] if d.get("상태") == "받아들임" else r["최종 문구"]
            k = pts(d["강점"]) if d.get("상태") == "받아들임" else pts(r["강점"])
            e["고친 문구"] = final
            e["바꾼 곳"] = [{"after": s} for s in inserted(c["text"], final, n)]
            e["뺀 강점"] = [{"이유": x["why"], "불가피": x.get("needed", True)} for x in k if not x["kept"]]
        ex.append(e)
from llm import call_tool
T_SCHEMA = {"type": "object", "properties": {"ko": {"type": "array", "items": {"type": "string"}}}, "required": ["ko"]}
todo = [h for e in ex for h in e["걸린 것"] if len(re.findall("[가-힣]", h["이유"])) < len(h["이유"]) * 0.3]
for k in range(0, len(todo), 20):
    part = todo[k:k + 20]
    out = call_tool("화장품 광고 심의 판정 이유를 한국어 한 문장씩으로 옮긴다. 뜻을 바꾸지 않는다. 인용된 광고 구절은 원문 그대로 둔다.",
                    "\n".join(f"{i}. {h['이유']}" for i, h in enumerate(part)), "submit_ko", T_SCHEMA, model="claude-haiku-5-5")["ko"]
    if len(out) == len(part):
        for h, t in zip(part, out): h["이유"] = t
json.dump({"items": ITEMS, "examples": ex}, open("results/demo_examples.json", "w"), ensure_ascii=False, indent=1)
print(len(ex), sum(1 for e in ex if e["걸린 것"]))
