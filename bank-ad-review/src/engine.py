# 모델 호출과 판정: 광고 문안 판정, 수정안, 쉬운 설명 작성과 대조. 모델 출력의 인용은 코드로 원문에 있는지 확인한다
import json, pathlib, re, time, urllib.request
from check_rules import ITEMS, check, numbers, fact_numbers

ROOT = pathlib.Path(__file__).resolve().parent
_KF = ROOT.parents[1] / "daeryun-2026" / "legal-demo" / ".anthropic_key"
KEY = __import__("os").environ.get("ANTHROPIC_API_KEY") or (_KF.read_text().strip() if _KF.exists() else "")
JUDGE, WRITER = "claude-sonnet-5-5", "claude-sonnet-5-5"
USAGE = {"입력": 0, "출력": 0}
LAW = "\n\n".join((ROOT / "data/law" / f).read_text(encoding="utf-8") for f in ["법_002200.txt", "시행령_001800.txt", "시행령_002000.txt", "감독규정_017_019.txt"])
LAW_EXPLAIN = "\n\n".join((ROOT / "data/law" / f).read_text(encoding="utf-8") for f in ["법_001900.txt", "시행령_001300.txt"])


def call(system, user, max_tokens=2000, model=JUDGE):
    """모델이 생각하는 데 한도를 다 써서 답이 비면 한도를 늘려 다시 묻는다. 끝까지 비면 오류를 내서 「걸린 것 없음」으로 통과되지 않게 한다"""
    for i in range(4):
        body = json.dumps({"model": model, "max_tokens": max_tokens, "system": system, "messages": [{"role": "user", "content": user}]}).encode()
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=170) as r:
                d = json.load(r)
        except Exception:
            if i == 3:
                raise
            time.sleep(3 * (i + 1)); continue
        USAGE["입력"] += d["usage"]["input_tokens"]; USAGE["출력"] += d["usage"]["output_tokens"]
        text = "".join(b.get("text", "") for b in d["content"])
        if text.strip() and d.get("stop_reason") != "max_tokens":
            return text
        max_tokens = min(max_tokens * 2, 32000)
    raise RuntimeError("모델 답이 비었거나 잘림: 판정하지 못함")


def jparse(s):
    m = re.search(r"\{.*\}", s, re.S)
    return json.loads(m.group(0)) if m else {}


def call_json(system, user, max_tokens=2000, model=JUDGE):
    # 모델이 글 안에 큰따옴표를 그대로 써서 JSON이 깨지면 한 번 더 묻는다
    for i in range(3):
        try:
            return jparse(call(system + "\n글 안에서 큰따옴표는 쓰지 않는다.", user, max_tokens, model))
        except json.JSONDecodeError:
            if i == 2:
                return {}


def applicable(p):
    out = []
    for k in ITEMS:
        if k in ("M5", "P2") and p["종류"] != "대출성":
            continue
        if k == "M8" and p["종류"] != "예금성":
            continue
        if k == "M10" and p["종류"] != "예금성":
            continue
        if k in ("M11", "M12") and p["종류"] != "대출성":
            continue
        if k in ("M9", "P6") and not p.get("지수연동"):
            continue
        out.append(k)
    return out


def _norm(s):
    return re.sub(r"\s+", "", s or "")


JUDGE_SYS = """너는 은행 준법감시 부서의 광고 심의 보조 도구다. 금융상품 광고 문안을 아래 법령과 상품 사실표에 대조한다.
- 포함 항목(M으로 시작)은 문안 전체(본문과 하단 고지)에 그 내용이 있는지 본다. 말이 달라도 뜻이 같으면 있는 것이다.
- 금지 항목(P로 시작)은 문안의 구절이 그 행위에 해당하는지 본다. 해당하면 문안에서 그 구절을 그대로 복사해 인용한다.
- 숫자와 조건은 상품 사실표와 대조한다. 사실표와 다른 숫자나 조건, 사실표에 없는 혜택을 말하면 P5다.
- 최고금리를 크게 보이고 기본금리나 우대 조건이 빠지거나 흐리면 P1이다. 산정방법(기준금리+가산금리)이 빠진 대출 금리, 이자를 언제 주는지(예금) 또는 언제 내는지(대출)가 없는 문안도 P1이다.
- 조건이 붙은 결과(승인, 우대금리, 원금 보전)를 조건 없이 마음 놓아도 되는 것처럼 말하면 P4다. 「걱정은 내려놓으세요」「묶어 두세요」처럼 돌려 말해도 같다.
- 확실하지 않은 승인, 한도, 금리 흐름, 수익을 확정된 것처럼 말하면 P4다. 낱말이 아니라 뜻으로 본다.
- 비교 대상과 기준을 밝히지 않은 비교(다른 은행, 흔한 상품, 카드론보다)는 P3다.
- 대출 금리에 기준금리의 종류와 수치가 빠지면 P1이다(감독규정 제17조).
- 판매 기간 제한이 사실표에 없는데 곧 기회가 사라진다고 재촉하거나, 지수 상승이나 대출 연장처럼 불확실한 일을 될 것처럼 암시하면 P4다. 예금자보호를 나라나 은행이 직접 지켜 준다고 말하면 P5다.
- 사실표의 부대비용(인지세 등)이나 수수료가 문안에 없으면 M4다. 사실표의 중도상환 조건(수수료율, 면제 기간) 가운데 하나라도 빠지면 M12다.
- 대출 금리를 최저금리 한쪽만 표시하고 최고금리가 없으면 P1이다. 추첨으로 주는 우대금리에 당첨확률이 없거나, 우대 조건을 홈페이지 게시 등으로 미루고 광고에 적지 않으면 P1이다.
- 대출 실행이 빠르고 쉽다고 단정하는 표현(몇 초면 입금, 바로 승인 등)은 사실표에 시간이 없더라도 P5가 아니라 P4다.
- 법령이 요구하지 않는 것을 위반으로 만들지 않는다.
JSON 하나만 출력한다: {"위반": [{"코드": "M1~P6", "인용": "금지 항목이면 문안 구절 그대로, 포함 항목이면 빈 문자열", "이유": "한 줄"}]}"""


def judge(text, p):
    codes = applicable(p)
    items = "\n".join(f"{k}: {ITEMS[k][0]} ({ITEMS[k][1]})" for k in codes)
    out = call_json(JUDGE_SYS, f"법령:\n{LAW}\n\n볼 항목:\n{items}\n\n상품 사실표:\n{json.dumps(p, ensure_ascii=False)}\n\n문안:\n{text}")
    res = []
    for v in out.get("위반", []):
        c = v.get("코드")
        if c not in codes:
            continue
        q = v.get("인용", "")
        if c.startswith("P") and (not q or _norm(q) not in _norm(text)):
            continue  # 인용이 문안에 없으면 버린다
        res.append({"코드": c, "구절": q, "이유": v.get("이유", "")})
    return res


def _overlap(a, b, n=6):
    return any(a[i:i + n] in b for i in range(0, max(1, len(a) - n + 1)))


def review(text, p, mode="합침"):
    """규칙과 판정 모델을 합친다. 포함 항목은 어느 한쪽이라도 빠졌다고 보면 건다. 금지 항목은 모델 판정에 규칙의 낱말 검사(P2, P3, P4)를 더한다.
    규칙의 숫자 대조(P5)는 계산해 만든 숫자까지 걸어 거짓 경보가 많아서 모델에 넘기는 참고로만 쓴다"""
    rule = [h for h in check(text, p) if h["코드"] in applicable(p)]
    if mode == "규칙":
        return rule
    model = judge(text, p)
    if mode == "모델":
        return model
    out = list(model)
    have = {h["코드"] for h in model if h["코드"].startswith("M")} | {(h["코드"], _norm(h["구절"])) for h in model}
    for h in rule:
        if h["코드"].startswith("M") and h["코드"] not in have:
            out.append(h)
        elif h["코드"] in ("P2", "P3", "P4") and (h["코드"], _norm(h["구절"])) not in have:
            q = _norm(h["구절"])
            if any(m["코드"] == h["코드"] and (q in _norm(m["구절"]) or _norm(m["구절"]) in q or _overlap(q, _norm(m["구절"]))) for m in model):
                continue  # 모델이 같은 곳을 이미 짚었으면 규칙 결과는 겹치므로 뺀다
            out.append(h)
    seen, uniq = set(), []  # 같은 구절이 화면에 여러 번 나와도 한 번만 낸다
    for h in out:
        k = (h["코드"], _norm(h["구절"]))
        if k not in seen:
            seen.add(k); uniq.append(h)
    return uniq


# 쉬운 설명: 고객이 설명서를 읽기 어렵다는 문제. 사실표로 쉬운 말 설명을 쓰고, 숫자와 필수 항목과 뜻을 원문에 대조한다
NEED = {  # 시행령 제13조 제5항, 제6항, 제8항에서 설명할 사항 → 설명에 나와야 할 낱말
    "예금성": {"이자율과 산출근거": r"금리|이자율|이율", "해지": r"해지|중간에\s*(깨|찾)|만기\s*전에", "지급시기": r"지급|받(습|는|을|아)|붙", "예금자보호": r"예금자\s*보호|보호", "수수료": r"수수료"},
    "대출성": {"금리": r"금리|이자율", "해지와 중도상환": r"중도\s*상환|미리\s*갚|일찍\s*갚", "신용 영향": r"신용", "연체": r"연체", "기간과 연장": r"기간|연장|만기", "상환방법": r"상환|갚"},
}
EASY_SYS = """너는 은행 상품설명서를 고객용 쉬운 말로 풀어 쓰는 도구다. 상품 사실표에 있는 것만 쓴다.
- 숫자, 조건, 불이익은 사실표 그대로 쓴다. 범위는 양 끝을 다 쓴다. 우대 금리는 조건과 함께 쓴다.
- 고객이 손해 볼 수 있는 내용(중도해지, 중도상환수수료, 연체이자, 신용점수 하락, 예금자보호 한도)을 빼지 않는다.
- 전문 용어는 쉬운 말로 바꾸되 뜻을 바꾸지 않는다. 한 문장에 한 가지만 쓴다.
- 꼭 다룰 항목: {need}
JSON 하나만 출력한다: {{"문장": [{{"글": "한 문장", "근거 칸": ["사실표의 칸 이름"]}}]}}"""
DRIFT_SYS = """너는 쉬운 말 상품 설명을 검수한다. 상품 사실표와 비교해 고객에게 유리한 쪽으로 틀어진 문장을 찾는다.
틀어짐: 조건을 빼고 혜택만 말함, 숫자가 다름, 범위의 좋은 끝만 말함, 불확실한 것을 확정처럼 말함, 수수료나 불이익을 빼거나 작게 말함, 사실표에 없는 혜택.
쉬운 말로 바꾼 것 자체는 틀어짐이 아니다. 사실표와 뜻이 같은 문장, 사실표에 적힌 보장(최저 보장 금리 등)을 그대로 말한 문장도 틀어짐이 아니다. 각 문제는 설명에서 그대로 복사해 인용한다.
JSON 하나만 출력한다: {"틀어짐": [{"인용": "설명 구절 그대로", "이유": "한 줄"}]}"""


def easy_write(p, feedback=None):
    need = ", ".join(NEED.get(p["종류"], {}))
    user = f"상품 사실표:\n{json.dumps(p, ensure_ascii=False)}"
    if feedback:
        user += f"\n\n앞 설명에서 걸린 곳(고쳐서 다시 쓴다):\n{json.dumps(feedback, ensure_ascii=False)}"
    out = call_json(EASY_SYS.replace("{need}", need).replace("{{", "{").replace("}}", "}"), user, 4000, WRITER)
    return [s for s in out.get("문장", []) if s.get("글")]


def easy_check(text, p):
    """반환: [{"종류": "숫자|빠짐|틀어짐", "구절", "이유"}]"""
    hits = []
    facts = fact_numbers(p)
    vals = {n for _, n in facts}
    # 기본금리에 우대금리 일부를 더한 값(예: 기본 3.00% + 소득 우대 1.00%p = 4.00%)은 계산한 숫자로 인정
    import itertools
    base = [n for u, n in numbers(str(p.get("기본금리", ""))) if u == "%"]
    prefs = [n for u, n in numbers(json.dumps(p.get("우대금리", []), ensure_ascii=False)) if u == "%p"]
    for r in range(1, len(prefs) + 1):
        for comb in itertools.combinations(prefs, r):
            vals |= {round(b0 + sum(comb), 2) for b0 in base} | {round(sum(comb), 2)}
    for v, u in re.findall(r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*(%p|%|억\s*원|천만\s*원|만\s*원|원|개월|년|점)", text):
        key = numbers(f"{v}{u}")
        if key and not (key & facts) and not any(k[1] in vals for k in key):
            hits.append({"종류": "숫자", "구절": f"{v}{u}", "이유": "사실표에 없는 숫자"})
    for name, pat in NEED.get(p["종류"], {}).items():
        if not re.search(pat, text):
            hits.append({"종류": "빠짐", "구절": "", "이유": f"{name} 항목이 빠짐"})
    out = call_json(DRIFT_SYS, f"상품 사실표:\n{json.dumps(p, ensure_ascii=False)}\n\n쉬운 말 설명:\n{text}", 1200)
    for d in out.get("틀어짐", []):
        q = d.get("인용", "")
        if q and _norm(q) in _norm(text):
            hits.append({"종류": "틀어짐", "구절": q, "이유": d.get("이유", "")})
    return hits
