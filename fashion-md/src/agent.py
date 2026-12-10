# 시즌 기획 에이전트: MCP 도구로 그래프를 조회하고, 근거를 단 기획 초안을 제출한다
import asyncio, json, os, pathlib, sys, time
import anthropic
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from graph import season_label, season_months

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEY = __import__("os").environ.get("ANTHROPIC_API_KEY") or ((pathlib.Path.home() / ".anthropic_key").read_text().strip() if (pathlib.Path.home() / ".anthropic_key").exists() else "")  # 키는 환경 변수나 홈 폴더 파일에서만
PRICE = {"claude-sonnet-5-5": (2, 10), "claude-haiku-5-5": (0.10, 0.50), "claude-opus-5-5": (4, 20)}

PLAN_FORMAT = """기획안 JSON 형식(submit_plan에 문자열로 넣는다):
{"season": "<시즌 id>", "summary": "시즌 전체 방향 3~5문장",
 "items": [  // 품목 21개 전부, 품목명은 영어 원문 그대로
  {"type": "Dress",
   "units": {"basis": "Q3:4:units", "factor": 1.05, "reason": "기준값을 고른 이유와 배율 근거"},
   "styles": {"basis": "Q3:4:styles", "factor": 1.0, "reason": "..."},
   "colour_mix": {"Black": 0.30, "White": 0.17, "Blue": 0.14, "기타": 0.39},
   "material_mix": {"Jersey": 0.35, "Viscose": 0.20, "기타": 0.45},
   "facts": [{"ref": "Q3:4:units", "value": 140504, "says": "작년 겨울 원피스 140,504장"}, ...],
   "lessons_used": ["L2"]   // 쓴 교훈 id, 없으면 빈 목록
  }]}
규칙:
- units와 styles는 basis(조회 결과 한 칸)에 factor를 곱해 계산된다. basis는 그 품목이 적힌 줄이어야 한다. factor는 0.3~3.
- colour_mix, material_mix는 비중 합이 1. 주요 색·소재 3~6개와 '기타'.
- facts는 품목마다 2개 이상. value는 조회 결과 그 칸의 값을 그대로 적는다(반올림 금지).
- 근거 번호는 run_query가 돌려준 Qn:줄번호:열이름 그대로. 조회하지 않은 숫자는 근거가 될 수 없다."""


def system_prompt(sid, cutoff):
    ms = season_months(sid)
    return f"""너는 여성복 브랜드의 시즌 기획 MD를 돕는 에이전트다. 목표 시즌은 {season_label(sid)}({ms[0]}~{ms[-1]}, id {sid})이고,
지금은 {cutoff} 말이다. 그래프에는 {cutoff}까지의 판매만 들어 있다.
할 일: 품목 21개마다 시즌 판매 수량, 운영 스타일 수, 색 비중, 소재 비중을 정한 기획 초안을 만든다.
모든 숫자는 그래프 조회 결과에 근거해야 한다. 작년 같은 시즌, 최근 추세, 교훈(있으면)을 함께 본다.
조회는 필요한 만큼 하되, 여러 품목을 한 번에 묶어 조회해 횟수를 줄인다. 계산은 머릿속으로 하지 말고 Cypher 안에서 한다.
설명은 한국어로 쓴다.
{PLAN_FORMAT}"""


async def run(version, sid, cutoff, run_dir, model="claude-sonnet-5-5", max_turns=40):
    run_dir = pathlib.Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "src/mcp_server.py"), "--version", version, "--run-dir", str(run_dir)],
                                   env={**os.environ})
    cli = anthropic.Anthropic(api_key=KEY)
    usage = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    t0, turns, submits, passed, calls = time.time(), 0, 0, False, []
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as ses:
            await ses.initialize()
            tl = (await ses.list_tools()).tools
            tools = [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tl]
            tools[-1]["cache_control"] = {"type": "ephemeral"}
            msgs = [{"role": "user", "content": f"{season_label(sid)} 기획 초안을 만들어 제출해 줘."}]
            sysb = [{"type": "text", "text": system_prompt(sid, cutoff), "cache_control": {"type": "ephemeral"}}]
            while turns < max_turns:
                turns += 1
                for m in msgs:
                    if isinstance(m["content"], list):
                        for b in m["content"]:
                            if isinstance(b, dict):
                                b.pop("cache_control", None)
                if isinstance(msgs[-1]["content"], list):
                    msgs[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
                with cli.messages.stream(model=model, max_tokens=24000, system=sysb, tools=tools, messages=msgs) as st:
                    resp = st.get_final_message()
                u = resp.usage
                usage["input"] += u.input_tokens; usage["output"] += u.output_tokens
                usage["cache_read"] += u.cache_read_input_tokens or 0; usage["cache_write"] += u.cache_creation_input_tokens or 0
                msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in resp.content]})
                uses = [b for b in resp.content if b.type == "tool_use"]
                if not uses:
                    if resp.stop_reason == "max_tokens":
                        msgs.append({"role": "user", "content": "답이 잘렸다. 기획안을 submit_plan으로 다시 제출해 줘."})
                        continue
                    break
                results = []
                for b in uses:
                    res = await ses.call_tool(b.name, b.input)
                    text = "\n".join(c.text for c in res.content if getattr(c, "type", "") == "text")
                    calls.append({"tool": b.name, "chars": len(text)})
                    if b.name == "submit_plan":
                        submits += 1
                        passed = text.startswith("통과")
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": text})
                msgs.append({"role": "user", "content": results})
                if passed or submits >= 3:
                    break
    pi, po = PRICE[model]
    cost = (usage["input"] * pi + usage["cache_write"] * pi * 1.25 + usage["cache_read"] * pi * 0.1 + usage["output"] * po) / 1e6
    meta = {"version": version, "season": sid, "cutoff": cutoff, "model": model, "turns": turns, "submits": submits, "passed": passed,
            "queries": sum(c["tool"] == "run_query" for c in calls), "usage": usage, "cost_usd": round(cost, 4),
            "seconds": round(time.time() - t0, 1)}
    (run_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    (run_dir / "transcript.json").write_text(json.dumps(msgs, ensure_ascii=False, indent=1))
    return meta


if __name__ == "__main__":
    v, sid, cut, out = sys.argv[1:5]
    print(json.dumps(asyncio.run(run(v, sid, cut, out)), ensure_ascii=False))
