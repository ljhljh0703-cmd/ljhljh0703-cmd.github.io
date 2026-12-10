# 사내 화면(LibreChat 등)과 다른 서비스가 부르는 HTTP 창구. 기획 실행, 근거 조회, 교훈 목록을 낸다
import asyncio, json, pathlib, sys, uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from agent import run
from graph import build_v2, season_label
from verify import parse_ref

ROOT = pathlib.Path(__file__).resolve().parents[1]
BT = ROOT / "runs" / "backtest"
app = FastAPI(title="패션 MD 시즌 기획 에이전트")
CUTOFF = {"WI20": "2019-10", "SP20": "2020-01", "SU20": "2020-04"}
_lock = asyncio.Lock()


class PlanReq(BaseModel):
    season: str
    use_lessons: bool = True
    model: str = "claude-sonnet-5-5"


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/seasons")
def seasons():
    return [{"id": s, "name": season_label(s), "cutoff": c} for s, c in CUTOFF.items()]


@app.post("/plan")
async def plan(req: PlanReq):
    if req.season not in CUTOFF:
        raise HTTPException(404, "모르는 시즌")
    async with _lock:  # 그래프를 시점마다 다시 지으므로 한 번에 하나만
        lessons = []
        lp = BT / "lessons.json"
        if req.use_lessons and lp.exists():
            order = list(CUTOFF)
            lessons = [L for L in json.loads(lp.read_text()) if L["status"] == "active" and order.index(L["learned_from"]) < order.index(req.season)]
        build_v2(CUTOFF[req.season], lessons)
        d = ROOT / "runs" / "api" / f"{req.season}_{uuid.uuid4().hex[:8]}"
        meta = await run("v2", req.season, CUTOFF[req.season], d, model=req.model)
    return {"run": f"api/{d.name}", "meta": meta}


def _run_dir(run_id):
    """run_id 예: backtest/SU20/A3_v2_lessons_1, api/SU20_1a2b3c4d"""
    d = (ROOT / "runs" / run_id).resolve()
    if (ROOT / "runs").resolve() not in d.parents or not (d / "meta.json").exists():
        raise HTTPException(404, "실행 기록 없음")
    return d


@app.get("/runs/{run_id:path}/evidence/{ref}")
def evidence(run_id: str, ref: str):
    """근거 번호(Q3:4:units) 하나를 원래 조회문과 그 줄로 풀어 준다"""
    p = parse_ref(ref)
    if not p:
        raise HTTPException(400, "근거 번호 형식은 Qn:줄:열")
    ev = json.loads((_run_dir(run_id) / "evidence.json").read_text())
    e = ev.get(str(p[0]))
    if not e or p[1] >= len(e["rows"]):
        raise HTTPException(404, "근거 없음")
    return {"cypher": e["cypher"], "row": e["rows"][p[1]], "value": e["rows"][p[1]].get(p[2])}


@app.get("/runs/{run_id:path}")
def get_run(run_id: str):
    d = _run_dir(run_id)
    tries = sorted(d.glob("plan_try*.json"), key=lambda p: int(p.stem[8:]))
    if not tries:
        raise HTTPException(404, "기획안 없음")
    k = tries[-1].stem[8:]
    return {"meta": json.loads((d / "meta.json").read_text()), "plan": json.loads(tries[-1].read_text()),
            "verify": json.loads((d / f"verify_try{k}.json").read_text())}


@app.get("/lessons")
def lessons():
    lp = BT / "lessons.json"
    return json.loads(lp.read_text()) if lp.exists() else []
