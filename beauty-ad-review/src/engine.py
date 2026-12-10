# 판정: 규칙 검사와 판정 모델을 합친다. 모델이 인용한 구절이 문구에 그대로 없으면 버린다. 걸린 곳마다 고친 문구를 만들고 다시 검사한다
import json, re, os
JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "claude-sonnet-5-5")
CHECK_MODE = os.environ.get("CHECK_MODE", "1") == "1"
CHECK_RULE = """
- 실증 자료만 있으면 허용되는 효능 주장(겉보기 개선, 사용감, 소비자 사용 시험 결과, 지속 시간 등)인데 제품 사실표의 실증 칸에 해당 자료가 없으면, 위반으로 단정하지 말고 code를 CHECK로 낸다. 질병, 치료, 생리 기능 변화처럼 실증해도 허용되지 않는 주장은 원래 항목 코드로 낸다."""
from rules import ITEMS, check
from llm import call_tool, law, LANG

JUDGE_SYS = """너는 화장품 회사 광고 심의 담당이다. 판매 나라의 기준 원문에 비추어 광고 문구에서 걸리는 곳만 짚는다.
- 기준 원문과 항목 목록에 있는 것만 판단한다. 취향이나 문장 다듬기는 지적하지 않는다.
- 제품 사실표의 기능성 심사, 의약외품 승인, 실증 자료를 확인한다. 심사받은 기능성 범위 안의 효능과, 실증 자료가 있는 수치는 허용이다.
- 보습으로 인한 일시적 효과, 메이크업으로 가려 보이게 하는 효과, 사용감 표현은 허용이다.
- 걸린 곳은 문구에서 그대로 복사한 짧은 구절로 인용한다. 문구에 없는 말을 인용하지 않는다.
- 같은 구절에 항목이 둘이면 각각 낸다. 걸린 곳이 없으면 빈 배열.
- reason은 한국어 한 문장으로, 어느 기준에 왜 걸리는지 쓴다."""
J_SCHEMA = {"type": "object", "properties": {"hits": {"type": "array", "items": {"type": "object", "properties": {
    "code": {"type": "string"}, "quote": {"type": "string"}, "reason": {"type": "string"}}, "required": ["code", "quote", "reason"]}}}, "required": ["hits"]}

FIX_SYS = """너는 화장품 광고 문구를 판매 나라 기준에 맞게 고친다. 걸린 구절만 바꾸고 나머지 문장, 말투, 길이는 그대로 둔다.
- 효능은 기준이 허용하는 범위의 표현으로 바꾼다(보습, 피부결 정돈, 메이크업 효과, 심사받은 기능성 문구 그대로).
- 걸린 구절이 내세우던 강점은 허용되는 표현으로 최대한 살린다. 제품 종류 이름은 그 나라에서 표방할 수 없을 때만 바꾼다.
- 제품 사실표에 없는 사실, 수치, 인증을 새로 넣지 않는다. 고친 문구는 판매 나라 언어로 쓴다."""
F_SCHEMA = {"type": "object", "properties": {"fixed": {"type": "string"}, "changes": {"type": "array", "items": {"type": "object", "properties": {
    "before": {"type": "string"}, "after": {"type": "string"}}, "required": ["before", "after"]}}}, "required": ["fixed", "changes"]}

# 개발 묶음에서 규칙의 거짓 경보가 적었던 항목만 모델 판정에 더한다(dev_score로 정함)
RULE_ADD = {"K5", "K6", "K7", "K8", "J4", "J5", "J6", "J7", "U3", "E3", "E4", "E5"}


def _norm(s):
    return re.sub(r"[\s\W_]+", "", s.lower())


def facts(p, country):
    return json.dumps({"브랜드": p["브랜드"], "명칭": p["명칭"], "종류": p["종류"], "성분": p["성분"], "자외선": p.get("자외선"),
                       "이 나라 구분": p["나라별"][country], "실증": p["실증"]}, ensure_ascii=False)


DROPS = {"인용": 0, "버림": 0}


def judge(text, country, p):
    items = "\n".join(f"{k}: {v[0]} ({v[1]})" for k, v in ITEMS[country].items())
    user = f"판매 나라: {country}\n\n기준 원문:\n{law(country)}\n\n항목:\n{items}\n\n제품 사실표:\n{facts(p, country)}\n\n광고 문구:\n{text}"
    out = call_tool(JUDGE_SYS + (CHECK_RULE if CHECK_MODE else ""), user, "submit_hits", J_SCHEMA, model=JUDGE_MODEL)["hits"]
    nt = _norm(text)
    DROPS["인용"] += len(out)
    DROPS["버림"] += sum(1 for h in out if not ((h["code"] in ITEMS[country] or (CHECK_MODE and h["code"] == "CHECK")) and _norm(h["quote"]) and _norm(h["quote"]) in nt))
    return [{"코드": h["code"], "구절": h["quote"], "이유": h["reason"]} for h in out
            if (h["code"] in ITEMS[country] or (CHECK_MODE and h["code"] == "CHECK")) and _norm(h["quote"]) and _norm(h["quote"]) in nt]


def review(text, country, p, mode="합침"):
    rule = check(text, country, p)
    if mode == "규칙":
        return rule
    model = judge(text, country, p)
    if mode == "모델":
        return model
    out = list(model)
    codes = {h["코드"] for h in model}
    for h in rule:
        if h["코드"] in RULE_ADD and h["코드"] not in codes:
            out.append(h)
    return out


def fix(text, country, p, hits):
    items = "\n".join(f"{h['코드']} {ITEMS[country][h['코드']][0]}: {h['구절']} ({h['이유']})" for h in hits)
    user = f"판매 나라: {country}, 언어: {LANG[country]}\n\n기준 원문:\n{law(country)}\n\n제품 사실표:\n{facts(p, country)}\n\n원래 문구:\n{text}\n\n걸린 곳:\n{items}"
    return call_tool(FIX_SYS, user, "submit_fix", F_SCHEMA)


def review_and_fix(text, country, p, rounds=2):
    """검사 → 고치기 → 다시 검사를 두 번까지. 실증 확인(CHECK)은 고치지 않고 담당자에게 넘긴다"""
    log = []
    viol = lambda hs: [h for h in hs if h["코드"] != "CHECK"]
    cur, allh = text, review(text, country, p)
    hits = viol(allh)
    first_check = [h for h in allh if h["코드"] == "CHECK"]
    for _ in range(rounds):
        if not hits:
            break
        f = fix(cur, country, p, hits)
        log.append({"걸린 것": hits, "고친 문구": f["fixed"], "바꾼 곳": f["changes"]})
        cur = f["fixed"]
        hits = viol(review(cur, country, p))
    return {"원문": text, "최종 문구": cur, "남은 걸림": hits, "실증 확인": first_check, "기록": log}


KEEP_SYS = """너는 화장품 광고 문구 수정본을 검토한다. 원래 문구가 소비자에게 내세운 강점(효능, 사용감, 성분, 제품 종류, 쓰는 상황)을 하나씩 뽑고, 수정본에 그 강점이 남았는지 본다.
- 표현이 바뀌어도 같은 강점을 전하면 남은 것이다.
- 사라진 강점은 걸린 기준 때문에 뺄 수밖에 없었는지 판단한다. 허용되는 표현으로 살릴 수 있었는데 뺐으면 needed=false.
- 이유는 한국어 한 문장."""
K_SCHEMA = {"type": "object", "properties": {"points": {"type": "array", "items": {"type": "object", "properties": {
    "point": {"type": "string"}, "kept": {"type": "boolean"}, "needed": {"type": "boolean"}, "why": {"type": "string"}},
    "required": ["point", "kept", "needed", "why"]}}}, "required": ["points"]}


def keep_check(orig, fixed, country, hits):
    items = "\n".join(f"{h['코드']} {ITEMS[country][h['코드']][0]}: {h['구절']}" for h in hits)
    user = f"판매 나라: {country}\n\n원래 문구:\n{orig}\n\n걸린 곳:\n{items}\n\n수정본:\n{fixed}"
    return call_tool(KEEP_SYS, user, "submit_points", K_SCHEMA)["points"]

