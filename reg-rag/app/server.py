# 규정 질의응답 API. /ask 로 묻고, 모든 답은 logs/answers.jsonl 에 남아 실패 기록 화면이 읽는다.
import json, sys, time, pathlib
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rag"))
from answer import run, unsupported, ix, STEPS
from corpus import unit_history, NAMES

app = FastAPI(title="규정 질의응답")
LOG = ROOT / "logs" / "answers.jsonl"; LOG.parent.mkdir(exist_ok=True)
R = unit_history()

class Ask(BaseModel):
    question: str
    step: str = "S6"
    model: str = "claude-haiku-5-5"

@app.on_event("startup")
def warm():
    ix(STEPS["S6"]["index"])

@app.get("/health")
def health():
    return {"ok": True, "laws": list(NAMES.values()), "units": len(R)}

@app.post("/ask")
def ask(a: Ask):
    r = run(a.question, a.step, a.model)
    rec = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "q": a.question, "step": a.step, **r}
    rec["status"] = "보류" if r["out"].get("abstain") else ("재시도 후 답" if r.get("note") == "retry" else "답")
    with open(LOG, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

@app.get("/unit")
def unit(law: str, unit: str, asof: str = "20261210"):
    """특정 시점의 조문이나 별표 원문. law는 여비, 복무, 수당 또는 법령 이름"""
    law = {"여비": "009402", "복무": "002643", "수당": "002303"}.get(law, law)
    for r in R:
        if (r["lid"] == law or NAMES[r["lid"]] == law) and r["unit"] == unit and r["start"] <= asof < r["end"]:
            return {"law": NAMES[r["lid"]], "unit": unit, "title": r["title"], "start": r["start"], "end": r["end"], "text": r["text"]}
    return {"error": "해당 시점에 없는 단위"}

@app.get("/failures")
def failures(limit: int = 50):
    rows = [json.loads(l) for l in open(LOG)] if LOG.exists() else []
    return [r for r in rows if r["status"] != "답"][-limit:]

@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "app" / "failures.html").read_text()
