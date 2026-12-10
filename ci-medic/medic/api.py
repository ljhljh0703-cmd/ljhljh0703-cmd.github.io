# CI가 실패하면 부르는 HTTP 창구. GitHub Actions가 시험 출력을 보내면 분업형 에이전트가 원인을 찾고 수정안과 PR 본문을 돌려준다
import json, pathlib, sys, uuid, hmac, hashlib, os
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, HTTPException, Request, Header
from pydantic import BaseModel

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from workspace import RepoWorkspace
import agent

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
REPOS = {"fashion-md": pathlib.Path(os.environ.get("MEDIC_REPO", ROOT / "target"))}  # 이 서버가 다루는 저장소(사내라면 체크아웃 경로)
app = FastAPI(title="CI 장애 대응 에이전트")
pool = ThreadPoolExecutor(2)
JOBS = {}


class Incident(BaseModel):
    repo: str
    ci_log: str | None = None
    fixer_model: str = "claude-sonnet-5-5"


def work(job, inc):
    ws = RepoWorkspace(REPOS[inc.repo], inc.ci_log)
    try:
        r = agent.run_multi(ws, inc.fixer_model)
    finally:
        ws.close()
    RUNS.mkdir(exist_ok=True)
    (RUNS / f"{job}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    JOBS[job] = "done"


@app.get("/health")
def health():
    return {"ok": True, "repos": list(REPOS)}


@app.post("/incidents")
def open_incident(inc: Incident):
    if inc.repo not in REPOS:
        raise HTTPException(404, "모르는 저장소")
    job = uuid.uuid4().hex[:10]
    JOBS[job] = "running"
    pool.submit(work, job, inc)
    return {"job": job, "status": "running"}


@app.get("/incidents/{job}")
def get_incident(job: str):
    p = RUNS / f"{job}.json"
    if p.exists():
        r = json.loads(p.read_text())
        return {"status": "done", "fixed": r["verify"]["pass"], "attempts": r["attempts"], "report": r["report"], "diff": r["diff"],
                "cost_usd": r["cost"], "seconds": r["seconds"]}
    if job in JOBS:
        return {"status": JOBS[job]}
    raise HTTPException(404, "없는 작업")


@app.post("/webhooks/github")
async def github(request: Request, x_hub_signature_256: str = Header(default=""), x_github_event: str = Header(default="")):
    """workflow_run 실패 알림을 받으면 장애를 연다. 서명은 GITHUB_WEBHOOK_SECRET으로 확인한다"""
    body = await request.body()
    secret = os.environ.get("GITHUB_WEBHOOK_SECRET", "").encode()
    if secret:
        good = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(good, x_hub_signature_256):
            raise HTTPException(401, "서명 불일치")
    ev = json.loads(body or b"{}")
    run = ev.get("workflow_run", {})
    if x_github_event != "workflow_run" or run.get("conclusion") != "failure":
        return {"ignored": True}
    repo = run.get("repository", {}).get("name", "")
    if repo not in REPOS:
        return {"ignored": True, "why": "다루지 않는 저장소"}
    return open_incident(Incident(repo=repo))
