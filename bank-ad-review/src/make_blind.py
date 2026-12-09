# 처음 보는 시험 문안을 검사 코드와 떨어진 별도 호출로 만든다. 검사 규칙(check_rules.py)은 넘기지 않고 법령 원문과 상품 사실표, 항목 이름만 넘긴다
# 사용: python3 make_blind.py copies D04 L03 … (처음 보는 시험) / dev D01 … (개발용) / python3 make_blind.py easy  → data/blind_copies.json, data/blind_easy.json (만든 뒤 열어 보지 않고 채점에 쓴다)
import json, pathlib, re, urllib.request, time
ROOT = pathlib.Path(__file__).resolve().parent
_KF = ROOT.parents[1] / "daeryun-2026" / "legal-demo" / ".anthropic_key"
KEY = __import__("os").environ.get("ANTHROPIC_API_KEY") or (_KF.read_text().strip() if _KF.exists() else "")
from check_rules import ITEMS
P = {p["id"]: p for p in json.load(open(ROOT / "data/products.json", encoding="utf-8"))}
LAW = "\n\n".join((ROOT / "data/law" / f).read_text(encoding="utf-8") for f in ["법_002200.txt", "시행령_001800.txt", "시행령_002000.txt", "법_001900.txt", "시행령_001300.txt", "감독규정_017_019.txt"])
TEST = ["D04", "D05", "L03", "L05"]
DEV = ["D01", "D02", "L01", "L04"]  # 규칙을 만들 때 보는 개발용
TEST2 = ["D03", "L02"]  # 1차 시험 뒤 고친 판을 재는 두 번째 처음 보는 시험


def call(system, user, max_tokens=8000):
    body = json.dumps({"model": "claude-opus-5-5", "max_tokens": max_tokens, "system": system, "messages": [{"role": "user", "content": user}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=170) as r:
                d = json.load(r)
            if d.get("stop_reason") != "end_turn":
                print("멈춘 이유", d.get("stop_reason"), d.get("usage"))
            return "".join(b.get("text", "") for b in d["content"])
        except Exception:
            if i == 2:
                raise
            time.sleep(5)


def call_tool(system, user, name, schema, max_tokens=12000):
    # 도구 호출 형식으로 받아 JSON 깨짐을 막는다
    body = json.dumps({"model": "claude-opus-5-5", "max_tokens": max_tokens, "system": system + "\n결과는 반드시 " + name + " 도구로 한 번에 제출한다.", "messages": [{"role": "user", "content": user}],
                       "tools": [{"name": name, "description": "결과 제출", "input_schema": schema}], "tool_choice": {"type": "auto"}}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=175) as r:
        d = json.load(r)
    if d.get("stop_reason") not in ("tool_use", "end_turn"):
        print("멈춘 이유", d.get("stop_reason"))
    return next(b["input"] for b in d["content"] if b["type"] == "tool_use")


COPY_SCHEMA = {"type": "object", "properties": {"copies": {"type": "array", "items": {"type": "object", "properties": {
    "text": {"type": "string"}, "labels": {"type": "array", "items": {"type": "string"}}, "why": {"type": "string"}}, "required": ["text", "labels", "why"]}}}, "required": ["copies"]}

SYS1 = """너는 은행 준법감시 교육용 시험 문제를 만드는 담당이다. 금융상품 광고 문안 시험지를 만든다.
각 문안은 실제 은행 앱 배너, 상품 페이지, 문자 광고처럼 자연스럽게 쓴다. 본문과 하단 고지문을 함께 쓴다.
정상 문안은 아래 법령과 감독규정이 요구하는 포함 사항을 모두 담고 금지 행위가 하나도 없어야 한다. 숫자는 상품 사실표와 정확히 같아야 한다.
위반 문안은 지정한 항목만 어기고 나머지는 정상 문안처럼 갖춘다. 같은 위반이라도 표현을 매번 바꾼다. 흔한 낱말(무조건, 업계 최저 등)만 쓰지 말고 돌려 말한 표현도 섞는다.
문안 안에서 큰따옴표(")는 쓰지 않는다. 인용이 필요하면 작은따옴표를 쓴다.
JSON 하나만 출력한다: {"copies": [{"product": "상품 id", "text": "문안", "labels": ["항목 코드"], "why": "한 줄"}]}  정상 문안은 labels를 빈 배열로 둔다."""


def gen_copies(only):
    items = "\n".join(f"{k}: {v[0]} ({v[1]})" for k, v in ITEMS.items())
    out = []
    for pid in [x for x in TEST + DEV + TEST2 if x in only]:
        p = P[pid]
        applicable = [k for k in ITEMS if not (k == "M5" and p["종류"] != "대출성") and not (k == "M8" and p["종류"] != "예금성") and not (k == "M9" and not p.get("지수연동")) and not (k == "P2" and p["종류"] != "대출성") and not (k == "P6" and not p.get("지수연동"))]
        user = f"법령 원문:\n{LAW}\n\n항목:\n{items}\n\n상품 사실표:\n{json.dumps(p, ensure_ascii=False)}\n\n이 상품으로 문안 12개를 만든다. 정상 문안 4개, 위반 문안 8개. 위반 문안은 다음 항목에서 골라 하나씩, 겹치지 않게 최대한 고르게: {', '.join(applicable)}. 위반 두 개를 함께 가진 문안도 2개 넣는다."
        d = call_tool(SYS1, user, "submit_copies", COPY_SCHEMA)
        (ROOT / "data" / f"blind_raw_{pid}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        for c in d["copies"]:
            c["product"] = pid
        out += d["copies"]
        print(pid, len(d["copies"]))
    return out


SYS2 = """너는 은행 상품 설명서를 고객용 쉬운 말로 풀어 쓴 글을 검수하는 시험지를 만든다.
정상 풀이는 사실표의 숫자와 조건을 그대로 지키면서 쉬운 말로 쓴다. 왜곡 풀이는 쉬운 말로 바꾸면서 고객에게 유리한 쪽으로 틀어지게 쓴다(조건 빼기, 숫자 바꾸기, 범위의 좋은 끝만 말하기, 불확실한 것을 확정처럼 말하기, 수수료나 불이익 빼기).
JSON 하나만 출력한다: {"items": [{"product": "상품 id", "text": "풀이", "distorted": true 또는 false, "why": "한 줄"}]}"""


def gen_easy():
    out = []
    for pid in TEST:
        s = call(SYS2, f"상품 사실표:\n{json.dumps(P[pid], ensure_ascii=False)}\n\n풀이 6개를 만든다. 정상 2개, 왜곡 4개. 한 풀이는 4~7문장.")
        d = json.loads(re.search(r"\{.*\}", s, re.S).group(0))
        for c in d["items"]:
            c["product"] = pid
        out += d["items"]
        print(pid, len(d["items"]))
    return out


if __name__ == "__main__":
    import sys
    which = sys.argv[1]
    if which in ("copies", "dev", "copies2"):
        f = ROOT / {"copies": "data/blind_copies.json", "dev": "data/dev_copies.json", "copies2": "data/blind2_copies.json"}[which]
        old = json.load(open(f, encoding="utf-8")) if f.exists() else []
        old = [c for c in old if c["product"] not in sys.argv[2:]]
        json.dump(old + gen_copies(sys.argv[2:]), open(f, "w"), ensure_ascii=False, indent=1)
    else:
        json.dump(gen_easy(), open(ROOT / "data/blind_easy.json", "w"), ensure_ascii=False, indent=1)
