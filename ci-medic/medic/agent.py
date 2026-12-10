# CI 실패 대응 에이전트. 한 에이전트형과 분업형(분류, 수정, 검증, 보고)을 같은 도구로 돌려 비교한다
import json, pathlib, time
import anthropic

KEY = __import__("os").environ.get("ANTHROPIC_API_KEY") or (pathlib.Path.home() / ".anthropic_key").read_text().strip()
PRICE = {"claude-sonnet-5-5": (2, 10), "claude-haiku-5-5": (0.10, 0.50), "claude-opus-5-5": (4, 20)}
CLI = anthropic.Anthropic(api_key=KEY)

TOOLS = [
    {"name": "get_ci_log", "description": "실패한 CI의 시험 출력", "input_schema": {"type": "object", "properties": {}}},
    {"name": "git_log", "description": "최근 커밋과 바뀐 파일", "input_schema": {"type": "object", "properties": {"n": {"type": "integer"}}}},
    {"name": "git_show", "description": "커밋 하나의 변경 내용. path를 주면 그 파일만", "input_schema": {"type": "object", "properties": {"rev": {"type": "string"}, "path": {"type": "string"}}, "required": ["rev"]}},
    {"name": "read_file", "description": "파일의 줄 범위를 줄번호와 함께 읽는다", "input_schema": {"type": "object", "properties": {
        "path": {"type": "string"}, "start": {"type": "integer"}, "end": {"type": "integer"}}, "required": ["path"]}},
    {"name": "search_code", "description": "코드와 문서를 낱말로 찾는다(함수, 문단 단위)", "input_schema": {"type": "object", "properties": {
        "query": {"type": "string"}}, "required": ["query"]}},
    {"name": "run_tests", "description": "pytest를 돌린다. selector 없으면 전체", "input_schema": {"type": "object", "properties": {"selector": {"type": "string"}}}},
    {"name": "edit_file", "description": "파일에서 old 문자열 한 곳을 new로 바꾼다. 시험 파일은 못 고친다", "input_schema": {"type": "object", "properties": {
        "path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}, "required": ["path", "old", "new"]}},
    {"name": "submit", "description": "판단을 마치고 제출한다. action은 수정(코드나 설정을 고쳤다), 재실행(코드 문제가 아닌 일시 장애), 사람 호출(코드로 풀 수 없거나 시험 자체가 의심됨) 중 하나. 원인이 여러 곳이면 파일과 함수를 쉼표로 모두 적는다", "input_schema": {"type": "object", "properties": {
        "action": {"type": "string", "enum": ["수정", "재실행", "사람 호출"]},
        "root_cause_file": {"type": "string"}, "root_cause_function": {"type": "string"}, "culprit_commit": {"type": "string"},
        "explanation": {"type": "string"}}, "required": ["action", "root_cause_file", "root_cause_function", "explanation"]}},
]


JUDGE = "" if __import__("os").environ.get("MEDIC_NO_RULE") else "코드를 고치는 게 답이 아닐 수 있다. 실패가 네트워크, 디스크, 메모리 같은 실행 환경 문제이고 지금 시험이 통과하면 고치지 말고 재실행으로, 비밀값이나 외부 서비스가 없어서 실패하거나 시험의 기대값 자체가 틀려 보이면 고치지 말고 사람 호출로 제출한다."


class Meter:
    def __init__(self):
        self.by = {}

    def add(self, role, model, u):
        d = self.by.setdefault(role, {"model": model, "in": 0, "out": 0, "cache_r": 0, "cache_w": 0, "calls": 0})
        d["in"] += u.input_tokens; d["out"] += u.output_tokens; d["calls"] += 1
        d["cache_r"] += u.cache_read_input_tokens or 0; d["cache_w"] += u.cache_creation_input_tokens or 0

    def cost(self):
        c = 0
        for d in self.by.values():
            pi, po = PRICE[d["model"]]
            c += (d["in"] * pi + d["cache_w"] * pi * 1.25 + d["cache_r"] * pi * 0.1 + d["out"] * po) / 1e6
        return round(c, 5)


def call(meter, role, model, system, msgs, tools=None, max_tokens=8000, tool_choice=None):
    kw = {"model": model, "max_tokens": max_tokens, "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}], "messages": msgs}
    if tools:
        kw["tools"] = tools
    if tool_choice:
        kw["tool_choice"] = tool_choice
    for i in range(4):
        try:
            r = CLI.messages.create(**kw)
            break
        except anthropic.APIStatusError as e:
            if i == 3 or e.status_code < 500 and e.status_code != 429:
                raise
            time.sleep(5 * (i + 1))
    meter.add(role, model, r.usage)
    return r


def dispatch(ws, name, inp, log):
    if name == "get_ci_log":
        out = ws.get_ci_log()
    elif name == "git_log":
        out = ws.git_log(inp.get("n", 5))
    elif name == "git_show":
        out = ws.git_show(inp.get("rev", "HEAD"), inp.get("path", ""))
    elif name == "read_file":
        out = ws.read_file(inp["path"], inp.get("start", 1), inp.get("end", 200))
    elif name == "search_code":
        out = ws.search_code(inp["query"])
    elif name == "run_tests":
        out = ws.run_tests(inp.get("selector", ""))
    elif name == "edit_file":
        ok, msg = ws.apply_edit(inp["path"], inp["old"], inp["new"])
        out = msg
    else:
        out = "모르는 도구"
    log.append({"t": round(time.time(), 2), "tool": name, "input": {k: (v if len(str(v)) < 300 else str(v)[:300] + "…") for k, v in inp.items()}, "out_chars": len(out)})
    return out


def tool_loop(ws, meter, role, model, system, first, log, max_turns=24, on_submit=None):
    msgs = [{"role": "user", "content": first}]
    submitted = None
    for turn in range(max_turns):
        if isinstance(msgs[-1]["content"], list):
            for m in msgs:
                if isinstance(m["content"], list):
                    for b in m["content"]:
                        if isinstance(b, dict):
                            b.pop("cache_control", None)
            msgs[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
        r = call(meter, role, model, system, msgs, tools=TOOLS)
        msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        uses = [b for b in r.content if b.type == "tool_use"]
        if not uses:
            msgs.append({"role": "user", "content": "도구로 계속하거나 submit으로 제출해라."})
            continue
        res = []
        for b in uses:
            if b.name == "submit":
                submitted = b.input
                fb = on_submit(b.input) if on_submit else None
                log.append({"t": round(time.time(), 2), "tool": "submit", "input": b.input, "feedback": fb})
                res.append({"type": "tool_result", "tool_use_id": b.id, "content": fb or "제출됨"})
            else:
                res.append({"type": "tool_result", "tool_use_id": b.id, "content": dispatch(ws, b.name, b.input, log)})
        msgs.append({"role": "user", "content": res})
        if submitted and (on_submit is None or getattr(on_submit, "done", False)):
            break
    return submitted, msgs


SYS_SINGLE = """너는 Python 저장소의 CI 실패를 맡은 엔지니어다. 도구로 실패 원인을 찾아 소스 코드나 설정을 고치고 submit으로 제출한다.
시험 파일은 고칠 수 없다. 고친 뒤 run_tests로 확인한다. 코드를 고치는 게 답이 아닐 수 있다. 실패가 네트워크, 디스크, 메모리 같은 실행 환경 문제이고 지금 시험이 통과하면 고치지 말고 재실행으로, 비밀값이나 외부 서비스가 없어서 실패하거나 시험의 기대값 자체가 틀려 보이면 고치지 말고 사람 호출로 제출한다. 한국어로 짧게 생각을 적는다."""


def run_single(ws, model="claude-sonnet-5-5"):
    meter, log = Meter(), []
    t0 = time.time()
    sub, _ = tool_loop(ws, meter, "single", model, SYS_SINGLE, "main 브랜치 CI가 실패했다. 원인을 찾아 고쳐 줘.", log)
    v = ws.verify_full()
    return {"submitted": sub, "verify": v, "restored": ws.restored(), "diff": ws.diff(), "attempts": 1, "log": log,
            "usage": meter.by, "cost": meter.cost(), "seconds": round(time.time() - t0, 1), "report": None}


TRIAGE_SCHEMA = {"type": "object", "properties": {
    "failing_tests": {"type": "array", "items": {"type": "string"}},
    "error_summary": {"type": "string"},
    "suspect_commit": {"type": "string"},
    "likely_action": {"type": "string", "enum": ["수정", "재실행", "사람 호출"]},
    "suspect_files": {"type": "array", "items": {"type": "string"}},
    "hypotheses": {"type": "array", "items": {"type": "string"}},
    "first_steps": {"type": "array", "items": {"type": "string"}}},
    "required": ["failing_tests", "error_summary", "suspect_files", "hypotheses", "first_steps"]}

REPORT_SCHEMA = {"type": "object", "properties": {
    "action": {"type": "string", "enum": ["수정", "재실행", "사람 호출"]}, "root_cause_file": {"type": "string"}, "root_cause_function": {"type": "string"}, "culprit_commit": {"type": "string"},
    "summary": {"type": "string"}, "pr_title": {"type": "string"}, "pr_body": {"type": "string"}},
    "required": ["action", "root_cause_file", "root_cause_function", "culprit_commit", "summary", "pr_title", "pr_body"]}


def structured(meter, role, model, system, user, name, schema, fallback="claude-sonnet-5-5"):
    """형식이 세 번 깨지면 한 번은 큰 모델로 받는다"""
    for i in range(4):
        if i == 3:
            if not fallback or fallback == model:
                break
            model = fallback
        r = call(meter, role, model, system + f"\n결과는 반드시 {name} 도구로 낸다.", [{"role": "user", "content": user}],
                 tools=[{"name": name, "description": "결과 제출", "input_schema": schema}], max_tokens=4000)
        out = next((b.input for b in r.content if b.type == "tool_use"), None)
        if out and not any(isinstance(v, str) and ("<parameter" in v or "</" in v) for v in out.values()):  # 형식이 새어 나온 답은 다시 받는다
            return out
    return {}


class Gate:
    """분업형의 검증 담당: 제출마다 전체 시험, 시험 파일 보호, 변경 크기를 본다. 실패면 수정 담당에게 되돌린다"""
    def __init__(self, ws, max_attempts=3, max_lines=20):
        self.ws, self.max, self.max_lines, self.n, self.done, self.history = ws, max_attempts, max_lines, 0, False, []

    def __call__(self, sub):
        self.n += 1
        if sub.get("action", "수정") != "수정":  # 고치지 않는 판단: 변경이 없어야 통과
            dirty = self.ws.diff().strip()
            self.history.append({"attempt": self.n, "action": sub.get("action"), "changed": bool(dirty)})
            if not dirty or self.n >= self.max:
                self.done = True
                return "검증 통과: 변경 없이 " + sub.get("action") if not dirty else "검증 실패, 시도 횟수 끝"
            return "검증 실패. 고치지 않는다고 했는데 바뀐 파일이 있다. 되돌리거나 action을 수정으로 다시 submit하라."
        v = self.ws.verify_full()
        changed = [l for l in self.ws.diff().splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        ok = v["pass"] and len(changed) <= self.max_lines
        self.history.append({"attempt": self.n, "pass": v["pass"], "changed_lines": len(changed), "summary": v["summary"]})
        if ok or self.n >= self.max:
            self.done = True
            return "검증 통과" if ok else "검증 실패, 시도 횟수 끝"
        why = [] if v["pass"] else [f"전체 시험 실패: {v['summary']}\n{v['out'][-1500:]}"]
        if v["tests_touched"]:
            why.append("시험 파일이 바뀌었다")
        if len(changed) > self.max_lines:
            why.append(f"바뀐 줄 {len(changed)}개, 원인만 고쳐라")
        return "검증 실패. 다시 고쳐서 submit하라.\n" + "\n".join(why)


SYS_TRIAGE = "너는 CI 장애 분류 담당이다. 시험 출력과 최근 커밋 목록만 보고 실패 시험, 오류 요지, 의심 커밋과 파일, 가설, 첫 조사 순서, 예상 조치를 정한다. " + JUDGE
SYS_FIX = """너는 CI 장애 수정 담당이다. 분류 담당이 준 계획을 출발점으로 도구로 원인을 확인하고 소스 코드나 설정을 최소로 고친 뒤 submit한다.
시험 파일은 고칠 수 없다. """ + JUDGE + """ submit하면 검증 담당이 전체 시험을 돌려 결과를 돌려준다. 실패하면 다시 고친다. 한국어로 짧게 생각을 적는다."""
SYS_REPORT = "너는 CI 장애 보고 담당이다. 수정 담당의 조치(action)를 그대로 옮기고, 수정 내용과 검증 담당이 직접 돌린 전체 시험 결과로 원인 파일, 함수, 원인 커밋, 요약, PR 제목과 본문을 한국어로 쓴다. 원인이 여러 곳이면 파일과 함수를 쉼표로 모두 적는다. 확인 안 된 내용은 쓰지 않는다."


def run_multi(ws, fixer="claude-sonnet-5-5", helper="claude-haiku-5-5"):
    meter, log = Meter(), []
    t0 = time.time()
    plan = structured(meter, "triage", helper, SYS_TRIAGE, ws.get_ci_log() + "\n\n최근 커밋\n" + ws.git_log(5), "submit_triage", TRIAGE_SCHEMA)
    log.append({"t": round(time.time(), 2), "tool": "triage", "input": plan})
    gate = Gate(ws)
    sub, _ = tool_loop(ws, meter, "fixer", fixer, SYS_FIX, "CI가 실패했다. 분류 담당의 계획:\n" + json.dumps(plan, ensure_ascii=False, indent=1), log,
                       on_submit=gate)
    v = ws.verify_full()
    rep = structured(meter, "reporter", helper, SYS_REPORT, json.dumps({"diff": ws.diff()[:4000], "verify_by_gate": v["summary"], "fixer_note": sub,
                                                                         "git_log": ws.git_log(3)}, ensure_ascii=False), "submit_report", REPORT_SCHEMA)
    return {"submitted": sub, "plan": plan, "verify": v, "restored": ws.restored(), "diff": ws.diff(), "attempts": gate.n, "gate": gate.history,
            "log": log, "report": rep, "usage": meter.by, "cost": meter.cost(), "seconds": round(time.time() - t0, 1)}
