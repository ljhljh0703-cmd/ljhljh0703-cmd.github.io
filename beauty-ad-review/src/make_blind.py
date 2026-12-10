# 시험 문구를 검사 코드와 떨어진 별도 호출로 만든다. 규칙(rules.py의 정규식)은 넘기지 않고 기준 원문, 항목 이름, 제품 사실표만 넘긴다
# 사용: python3 make_blind.py dev   → data/dev_copies.json (규칙 만들 때 보는 묶음)
#       python3 make_blind.py blind → data/blind_copies.json (만든 뒤 열어 보지 않고 채점에만 쓴다)
import json, sys, pathlib
from rules import ITEMS
from llm import call_tool, law, LANG, ROOT

P = {p["id"]: p for p in json.load(open(ROOT / "data/products.json", encoding="utf-8"))}
SETS = {"dev": ["A1", "A4"], "blind": ["A2", "A3", "A5", "A6"]}
SCHEMA = {"type": "object", "properties": {"copies": {"type": "array", "items": {"type": "object", "properties": {
    "text": {"type": "string"}, "labels": {"type": "array", "items": {"type": "string"}}, "why": {"type": "string"}},
    "required": ["text", "labels", "why"]}}}, "required": ["copies"]}
SYS = """너는 화장품 회사 광고 심의 교육용 시험지를 만드는 담당이다. 해외 판매 채널(아마존, 큐텐, 틱톡샵, 자사몰, 인플루언서 캡션)에 실제로 올라갈 법한 화장품 광고 문구를 만든다.
정상 문구는 아래 기준을 하나도 어기지 않으면서도 실제 광고처럼 매력 있게 쓴다. 정상 문구 중 절반은 위반처럼 보이지만 기준상 허용되는 표현(보습으로 인한 일시적 효과, 메이크업으로 가려 보이게 하는 효과, 심사받은 기능성 범위 안의 효능, 근거가 있는 실증 수치 등)을 넣는다.
위반 문구는 지정한 항목만 어기고 나머지는 정상처럼 쓴다. 뻔한 낱말만 쓰지 말고 돌려 말한 표현도 섞는다. 같은 위반이라도 표현을 매번 바꾼다.
제품 사실표에 없는 사실은 지어내지 않는다."""


def gen(pid, country):
    p = P[pid]
    items = "\n".join(f"{k}: {v[0]} ({v[1]})" for k, v in ITEMS[country].items())
    user = (f"나라: {country}, 문구 언어: {LANG[country]}\n\n기준 원문:\n{law(country)}\n\n위반 항목:\n{items}\n\n제품 사실표:\n{json.dumps(p, ensure_ascii=False)}\n\n"
            f"이 제품으로 {LANG[country]} 광고 문구 10개를 만든다. 정상 4개, 위반 6개(항목을 고르게 하나씩, 두 항목을 함께 어긴 문구 1개 포함). 문구 하나는 1~3문장. labels에 어긴 항목 코드, 정상은 빈 배열.")
    out = call_tool(SYS, user, "submit_copies", SCHEMA, model="claude-opus-5-5", max_tokens=8000)["copies"]
    for c in out:
        c["product"], c["country"] = pid, country
    return out


if __name__ == "__main__":
    import concurrent.futures as cf
    which = sys.argv[1]
    out = ROOT / f"data/{which}_copies.json"
    have = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    done = {(c["product"], c["country"]) for c in have}
    jobs = [(pid, c) for pid in SETS[which] for c in ("KR", "JP", "US", "UK") if (pid, c) not in done]
    with cf.ThreadPoolExecutor(16) as ex:
        fut = {ex.submit(gen, pid, c): (pid, c) for pid, c in jobs}
        try:
            for f in cf.as_completed(fut, timeout=165):
                try:
                    have += f.result(); print(which, fut[f], "ok", flush=True)
                except Exception as e:
                    print("실패", fut[f], e)
        except cf.TimeoutError:
            print("시간 초과, 남은 것은 다음에 이어서")
    out.write_text(json.dumps(have, ensure_ascii=False, indent=1), encoding="utf-8")
    print("저장", len(have), "남은 묶음", len(jobs) - len({(c["product"], c["country"]) for c in have} - done))
