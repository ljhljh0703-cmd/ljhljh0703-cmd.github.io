# 질문 -> 찾기 -> 답하기. 단계(S0~S4)별 설정을 한 곳에서 켜고 끈다.
import json, os, re, time, pathlib
import anthropic
from index import Index
from corpus import NAMES
from nums import values, match
from calc import check as calc_check
from cells import check as cell_check, shape as shape_check

KEY = os.environ.get("ANTHROPIC_API_KEY") or pathlib.Path(os.environ.get("ANTHROPIC_KEY_FILE", "/dev/null")).read_text().strip()
CLI = anthropic.Anthropic(api_key=KEY)
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2, 10)}
TODAY = "20261210"

STEPS = {
    "S0": dict(index="base", hybrid=False, dated=False, verify=False),   # 고정 길이, 판 섞임, 벡터만
    "S1": dict(index="struct", hybrid=False, dated=False, verify=False), # 조문, 표 단위 조각
    "S2": dict(index="dated", hybrid=False, dated=True, verify=False),   # 시행일 표시와 시점 거르기
    "S3": dict(index="dated", hybrid=True, dated=True, verify=False, ko=True),   # 단어 검색 섞기, 외국어 질문은 한국어로 바꿔 찾기
    "S4": dict(index="dated", hybrid=True, dated=True, verify=True, ko=True),    # 숫자 대조 후 답 보류
    "S5": dict(index="dated", hybrid=True, dated=True, verify=True, ko=True, calc=True),  # 계산한 값은 계산식을 검산
    "S6": dict(index="dated", hybrid=True, dated=True, verify=True, ko=True, calc=True, link=True),  # 가리키는 별표와 같은 표의 나머지 조각을 함께
    "S7": dict(index="dated", hybrid=True, dated=True, verify=True, ko=True, calc=True, link=True, cell=True),  # 표 값은 줄과 칸까지 대조
    "S8": dict(index="dated", hybrid=True, dated=True, verify=True, ko=True, calc=True, link=True, cell=True, shape=True),  # 핵심 값이 묻는 값인지(조문 번호, 칸 이름, 질문 속 숫자가 아닌지) 확인
    "S8cond": dict(index="dated", hybrid=True, dated=True, verify=True, ko=True, calc=True, link=True, cell=True, shape=True, cond=True),  # 시도 후 뺌: 조건이 빠지면 조건별로 답하라는 지시
}
_IX = {}
def ix(name):
    if name not in _IX: _IX[name] = Index(name)
    return _IX[name]

MON = {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}
def parse_asof(q):
    m = re.search(r"(\d{4})\s*년\s*(\d{1,2})\s*월(?:\s*(\d{1,2})\s*일)?", q)
    if m: return f"{m[1]}{int(m[2]):02d}{int(m[3] or 1):02d}"
    m = re.search(r"(january|february|march|april|may|june|july|august|september|october|november|december)\s+(?:(\d{1,2}),?\s+)?(\d{4})", q, re.I)
    if m: return f"{m[3]}{MON[m[1].lower()]:02d}{int(m[2] or 1):02d}"
    return None

SYS = """너는 공공기관 규정 질의응답 도우미다. 아래 [조각]만 근거로 답한다.
- 조각에 답이 없으면 abstain을 true로 하고 지어내지 않는다.
- key_values에는 질문이 묻는 값만 원문 표기 그대로 넣는다(예: "20일", "25,000원", "10분의 3", "4.1퍼센트").
- citations에는 실제로 근거로 쓴 조각의 법령 이름과 조문 또는 별표 번호를 적는다(예: {"law": "국가공무원 복무규정", "unit": "제20조"}).
- 질문이 영어면 answer는 영어로 쓰되 key_values는 원문 표기를 쓴다.
- 오늘은 2026년 12월 10일이다. 질문에 날짜가 없으면 오늘 시행 중인 규정으로 답한다.
JSON 하나만 출력한다: {"answer": "...", "key_values": ["..."], "citations": [{"law": "...", "unit": "..."}], "abstain": false}"""

SYS_CALC = SYS.replace('JSON 하나만 출력한다: {"answer": "...", "key_values": ["..."],', '- 원문 값을 더하거나 곱해 답을 낸 경우 calculation에 원문 숫자로 쓴 계산식을 적는다(예: "25,000원 × 3 + 100,000원 × 2"). 계산이 없으면 빈 문자열. 이때 key_values에는 계산 결과(최종 답 값)를 넣는다.\nJSON 하나만 출력한다: {"answer": "...", "key_values": ["..."], "calculation": "",')

SYS_CELL = SYS_CALC.replace('JSON 하나만 출력한다: {"answer": "...", "key_values": ["..."], "calculation": "",', '- key_values 값을 표에서 읽었으면 cells에 값마다 그 값이 놓인 줄과 칸을 표에 적힌 말 그대로 적는다(형식: {"value": "값", "row": ["줄을 가리키는 칸의 말", "..."], "col": "값이 있는 칸의 머리말"}). 표에서 읽지 않았으면 빈 목록.\nJSON 하나만 출력한다: {"answer": "...", "key_values": ["..."], "cells": [], "calculation": "",')

SYS_COND = SYS_CELL.replace("- 질문이 영어면", "- 질문에 답을 가르는 조건(직급, 지역, 근무연수, 자녀 순서, 사유 등)이 빠져 값이 둘 이상으로 갈리면, 조건 하나를 골라 답하지 말고 조건별 값을 모두 key_values에 넣고 answer에 조건과 값을 짝지어 적는다. 질문에 조건이 다 있으면 그 조건에 맞는 값만 넣고 다른 경우의 값은 넣지 않는다.\n- 질문이 영어면")

def call(model, system, user, meter):
    for i in range(4):
        try:
            r = CLI.messages.create(model=model, max_tokens=3000, system=system, messages=[{"role": "user", "content": user}])
            break
        except Exception as e:
            if i == 3: raise
            time.sleep(3 * (i + 1))
    pi, po = PRICE[model]
    meter["cost"] += (r.usage.input_tokens * pi + r.usage.output_tokens * po) / 1e6
    meter["calls"] += 1
    t = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
    m = re.search(r"\{.*\}", t, re.S)
    try:
        return json.loads(m.group(0))
    except Exception:
        return {"answer": t, "key_values": [], "citations": [], "abstain": False, "parse_error": True}

def to_korean(q, meter):
    """찾기용으로만 쓰는 한국어 질문. 답은 원래 질문으로 한다."""
    r = CLI.messages.create(model="claude-haiku-5-5", max_tokens=300, system="공무원 규정 검색용으로 질문을 한국어 한 문장으로 옮긴다. 규정에 나올 법한 용어(일비, 숙박비, 경조사 휴가, 가족수당, 연가, 정근수당, 정액급식비, 명절휴가비, 시간외근무 등)를 쓴다. 옮긴 문장만 출력한다.", messages=[{"role": "user", "content": q}])
    pi, po = PRICE["claude-haiku-5-5"]
    meter["cost"] += (r.usage.input_tokens * pi + r.usage.output_tokens * po) / 1e6; meter["calls"] += 1
    return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip() or q

def expand(chunks, index, asof, extra=6):
    """찾은 조각이 속한 표의 나머지 조각과, 조각이 가리키는 같은 법령의 별표를 덧붙인다."""
    have = {c["id"] for c in chunks}
    live = [c for c in index.chunks if (c["start"] or "0") <= asof < (c["end"] or "99999999")]
    want = []
    for c in chunks[:4]:
        want.append((c["lid"], c.get("unit")))
        for m in re.findall(r"별표\s*(\d+(?:의\d+)?)", c["text"].split("\n", 1)[-1]):
            want.append((c["lid"], f"별표 {m}"))
    add = []
    for key in dict.fromkeys(want):
        for c in live:
            if (c["lid"], c.get("unit")) == key and c["id"] not in have:
                add.append(c); have.add(c["id"])
                if len(add) >= extra: return chunks + add
    return chunks + add

def law_id(name):
    for lid, n in NAMES.items():
        if n.replace(" ", "") in (name or "").replace(" ", ""): return lid
    for lid, k in (("009402", "여비"), ("002643", "복무"), ("002303", "수당")):
        if k in (name or ""): return lid
    return None

def norm_unit(u):
    u = (u or "").replace(" ", "")
    m = re.match(r"(별표\d+(?:의\d+)?)", u)
    if m: return m.group(1).replace("별표", "별표 ")
    m = re.match(r"(제\d+조(?:의\d+)?)", u)
    return m.group(1) if m else u

def ctx(chunks):
    return "\n\n".join(f"[조각 {i + 1}]\n{c['text']}" for i, c in enumerate(chunks))

def run(q, step, model="claude-haiku-5-5", k=8, today=TODAY):
    """today: 질문에 날짜가 없을 때 기준일. 개정 반영 전 색인을 흉내 낼 때 바꾼다."""
    cfg = STEPS[step]; meter = {"cost": 0.0, "calls": 0}
    t0 = time.time()
    asof = parse_asof(q) if cfg["dated"] else None
    sq = q
    if cfg.get("ko") and len(re.findall(r"[가-힣]", q)) < len(q) * 0.2:
        sq = to_korean(q, meter)
    chunks = ix(cfg["index"]).search(sq, k=k, asof=(asof or today) if cfg["dated"] else None, hybrid=cfg["hybrid"])
    if cfg.get("link"):
        chunks = expand(chunks, ix(cfg["index"]), asof or today)  # 덧붙인 조각도 찾은 조각 목록에 남긴다
    user = f"[조각]\n{ctx(chunks)}\n\n[질문]\n{q}"
    sysp0 = SYS_COND if cfg.get("cond") else SYS_CELL if cfg.get("cell") else SYS_CALC if cfg.get("calc") else SYS
    sysp = sysp0.replace("2026년 12월 10일", f"{today[:4]}년 {int(today[4:6])}월 {int(today[6:])}일")
    out = call(model, sysp, user, meter)
    note = None
    def problems(o):
        bad = unsupported(o, chunks, q if cfg.get("calc") else None)
        if not bad and cfg.get("shape"): bad = shape_check(o, q)
        if not bad and cfg.get("cell"): bad = cell_check(o, chunks)
        return bad
    if cfg["verify"] and not out.get("abstain"):
        bad = problems(out)
        first_bad = bad
        if bad:
            fb = f"{user}\n\n[검토] 직전 답의 다음 값이 인용한 조각 원문에서 확인되지 않는다: {'; '.join(bad)}. 조각을 다시 보고 질문 조건에 맞는 줄과 칸의 값으로 고치거나, 확인할 수 없으면 abstain을 true로 하라."
            out = call(model, sysp, fb, meter)
            note = "retry"
            if not out.get("abstain") and problems(out):
                out = {"answer": "인용한 원문에서 값을 확인하지 못해 답을 보류합니다.", "key_values": [], "citations": out.get("citations", []), "abstain": True, "held": True}
                note = "held"
    return {"out": out, "flags": (first_bad if cfg["verify"] and not locals().get("first_bad") is None else None), "asof": asof, "search_q": sq if sq != q else None, "retrieved": [{"id": c["id"], "lid": c["lid"], "unit": c.get("unit"), "start": c.get("start"), "end": c.get("end")} for c in chunks],
            "sec": round(time.time() - t0, 2), "cost": round(meter["cost"], 6), "calls": meter["calls"], "note": note}

def unsupported(out, chunks, question=None):
    """key_values 숫자가 인용 단위 조각에 있는지 본다. 인용이 조각 밖이면 그것도 문제로 본다.
    question을 주면(S5) 원문에 없는 값은 계산식으로 검산해 통과시킬 수 있다."""
    cites = {(law_id(c.get("law")), norm_unit(c.get("unit"))) for c in out.get("citations", [])}
    pool = [c for c in chunks if (c["lid"], c.get("unit")) in cites]
    if not pool: return ["인용한 조각 없음"]
    vs = set().union(*[values(c["text"]) for c in pool])
    bad = []
    for kv in out.get("key_values", []):
        for v in values(kv):
            if not match(v, vs): bad.append(kv); break
    if bad and question is not None and (out.get("calculation") or "").strip():
        probs = calc_check(out["calculation"], out.get("key_values", []), vs, question)
        return probs
    return bad
