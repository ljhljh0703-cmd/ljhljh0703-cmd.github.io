# 같은 질의응답을 MCP 도구로 내놓는다. 사내 에이전트가 규정 확인을 도구 한 번으로 부르게 하려는 용도.
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rag"))
from mcp.server.mcpserver import MCPServer
from answer import run
from corpus import unit_history, NAMES

mcp = MCPServer("regulation-qa")
R = unit_history()

@mcp.tool()
def ask_regulation(question: str) -> str:
    """공무원 여비, 복무, 수당 규정에 묻는다. 답, 핵심 값, 근거 조문, 답 보류 여부를 JSON으로 돌려준다."""
    r = run(question, "S8")
    return json.dumps({"answer": r["out"].get("answer"), "key_values": r["out"].get("key_values"),
                       "citations": r["out"].get("citations"), "abstain": r["out"].get("abstain"), "as_of": r["asof"]}, ensure_ascii=False)

@mcp.tool()
def get_unit(law: str, unit: str, asof: str = "20261210") -> str:
    """법령 이름(또는 여비, 복무, 수당)과 조문, 별표 번호로 그 시점의 원문을 돌려준다. asof는 YYYYMMDD."""
    key = {"여비": "009402", "복무": "002643", "수당": "002303"}.get(law, law)
    for r in R:
        if (r["lid"] == key or NAMES[r["lid"]] == law) and r["unit"] == unit and r["start"] <= asof < r["end"]:
            return r["text"]
    return "해당 시점에 없는 조문입니다."

if __name__ == "__main__":
    mcp.run()
