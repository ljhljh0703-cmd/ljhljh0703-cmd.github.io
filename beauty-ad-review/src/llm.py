# 모델 호출 공통: 키는 파일에서 읽고 화면에 내지 않는다. 답이 비거나 잘리면 다시 묻고, 끝까지 비면 오류를 낸다
import json, pathlib, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
_KF = ROOT / ".anthropic_key"
KEY = __import__("os").environ.get("ANTHROPIC_API_KEY") or (_KF.read_text().strip() if _KF.exists() else "")
USAGE = {"입력": 0, "출력": 0}
LAWF = {
    "KR": ["법_제13조.txt", "시행규칙_별표5.txt", "식약처_지침_별표1.txt"],
    "JP": ["日本_化粧品効能範囲56.txt", "日本_適正広告基準_抜粋.txt"],
    "US": ["US_FDA_기준.txt"],
    "UK": ["UK_655_2013_annex.txt", "UK_CAP_12.txt"],
}
LANG = {"KR": "한국어", "JP": "일본어", "US": "영어(미국)", "UK": "영어(영국)"}


def law(country):
    return "\n\n".join((ROOT / "data/law" / f).read_text(encoding="utf-8") for f in LAWF[country])


def _post(body):
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
                                 headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=175) as r:
                d = json.load(r)
            USAGE["입력"] += d["usage"]["input_tokens"]; USAGE["출력"] += d["usage"]["output_tokens"]
            return d
        except Exception:
            if i == 3:
                raise
            time.sleep(4 * (i + 1))


def call_tool(system, user, name, schema, model="claude-sonnet-5-5", max_tokens=6000):
    for i in range(3):
        d = _post({"model": model, "max_tokens": max_tokens, "system": system + "\n결과는 반드시 " + name + " 도구로 한 번에 제출한다.",
                   "messages": [{"role": "user", "content": user}],
                   "tools": [{"name": name, "description": "결과 제출", "input_schema": schema}], "tool_choice": {"type": "auto"}})
        for b in d["content"]:
            if b["type"] == "tool_use":
                return b["input"]
        max_tokens *= 2
    raise RuntimeError("도구 답이 오지 않음: 판정하지 못함")
