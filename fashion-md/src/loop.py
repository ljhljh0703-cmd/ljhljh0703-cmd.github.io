# 자기개선 고리: 지난 기획과 그때까지 나온 실제 판매를 대조표로 만들고, 판정 모델이 다음 시즌에 쓸 교훈을 쓴다. 효과 없던 교훈은 내린다
import json, pathlib, sys
import anthropic, duckdb

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from graph import DB, season_months, ly, season_label
from score import OTHER

KEY = __import__("os").environ.get("ANTHROPIC_API_KEY") or ((pathlib.Path.home() / ".anthropic_key").read_text().strip() if (pathlib.Path.home() / ".anthropic_key").exists() else "")  # 키는 환경 변수나 홈 폴더 파일에서만


def known(sid, upto):
    """기준 시점까지 나온 시즌 실제값(달이 다 안 찼을 수 있음)과 작년 같은 달 비중"""
    ms = [m for m in season_months(sid) if m <= upto]
    lms = season_months(ly(sid))
    lk = [f"{int(m[:4]) - 1}{m[4:]}" for m in ms]
    c = duckdb.connect(str(DB), read_only=True)
    def agg(mm):
        q = "','".join(mm)
        out = {}
        for t, u in c.sql(f"select ptype, sum(units) from art_month where ym in ('{q}') group by 1").fetchall():
            out[t] = {"units": u, "colour": {}, "material": {}}
        for d in ("colour", "material"):
            for t, k, u in c.sql(f"select ptype,{d},sum(units) from art_month where ym in ('{q}') group by 1,2").fetchall():
                out[t][d][k] = u / out[t]["units"]
        return out
    return ms, agg(ms), agg(lk), agg(lms)


def table(plan_items, scorable, sid, upto):
    ms, act, ly_part, ly_full = known(sid, upto)
    rows = []
    for t, P in scorable.items():
        if t not in act or t not in ly_full:
            continue
        frac = ly_part.get(t, {"units": 0})["units"] / ly_full[t]["units"]
        exp = P["units"] * frac
        a = act[t]["units"]
        lyexp = ly_full[t]["units"] * frac
        dev = lambda d: sorted(((k, round(P[d].get(k, 0) - v, 3)) for k, v in act[t][d].items() if v >= 0.05 or P[d].get(k, 0) >= 0.05),
                               key=lambda x: -abs(x[1]))[:3]
        rows.append({"품목": t, "기획 수량(알려진 달 환산)": round(exp), "실제": a, "오차%": round(100 * (exp - a) / a, 1),
                     "작년안 오차%": round(100 * (lyexp - a) / a, 1), "색 차이(기획-실제)": dev("colour"), "소재 차이(기획-실제)": dev("material"),
                     "기획 이유": (plan_items.get(t, {}).get("units", {}) or {}).get("reason", "")[:160],
                     "쓴 교훈": plan_items.get(t, {}).get("lessons_used", [])})
    return {"시즌": sid, "알려진 달": ms, "표": rows}


SCHEMA = {"type": "object", "properties": {"lessons": {"type": "array", "items": {"type": "object", "properties": {
    "text": {"type": "string", "description": "다음 시즌 기획자가 바로 쓸 수 있는 조건과 행동. 숫자 근거 포함, 2문장 이내"},
    "types": {"type": "array", "items": {"type": "string"}, "description": "적용 품목 영어 원문. 전체면 빈 목록"},
    "evidence": {"type": "string", "description": "대조표에서 가져온 숫자"},
    "replaces": {"type": "array", "items": {"type": "string"}, "description": "이 교훈이 고치거나 뒤집는 기존 교훈 id. 없으면 빈 목록"}},
    "required": ["text", "types", "evidence", "replaces"]}}},
    "required": ["lessons"]}


def judge(tab, old_lessons, model="claude-sonnet-5-5"):
    cli = anthropic.Anthropic(api_key=KEY)
    sysm = ("너는 여성복 시즌 기획의 사후 검토자다. 지난 기획과 실제 판매 대조표를 보고, 다음 시즌 기획에 쓸 교훈을 3~6개 쓴다.\n"
            "- 특정 시즌에만 맞는 말 말고, 다른 시즌에도 쓸 수 있는 조건부 규칙으로 쓴다(예: '최근 석 달 전년비가 1.3배를 넘는 품목은 배율을 ~').\n"
            "- 작년안보다 기획이 나빴던 품목, 오차가 큰 품목, 색·소재가 반복해서 어긋난 방향을 우선한다.\n"
            "- 대조표에 없는 숫자를 지어내지 않는다. 이미 있는 교훈과 겹치면 쓰지 않는다.\n"
            "- 이미 있는 교훈이 이번 결과와 반대로 나왔으면, 고친 교훈을 쓰고 replaces에 그 id를 적는다. 그 교훈은 내려간다.\n결과는 submit_lessons 도구로 낸다.")
    user = json.dumps({"대조표": tab, "이미 있는 교훈": [{"id": l["id"], "text": l["text"]} for l in old_lessons]}, ensure_ascii=False)
    for _ in range(3):
        r = cli.messages.create(model=model, max_tokens=16000, system=sysm, messages=[{"role": "user", "content": user}],
                                tools=[{"name": "submit_lessons", "description": "교훈 제출", "input_schema": SCHEMA}],
                                tool_choice={"type": "auto"})
        out = next((b.input for b in r.content if b.type == "tool_use"), {})
        (pathlib.Path("/tmp") / "judge_last.json").write_text(json.dumps([b.model_dump() for b in r.content], ensure_ascii=False, default=str))
        ls = out.get("lessons")
        if isinstance(ls, str):
            try:
                ls = json.loads(ls)
            except Exception:
                ls = None
        if isinstance(ls, list) and ls and all(isinstance(x, dict) and x.get("text") for x in ls):
            return ls, {"input": r.usage.input_tokens, "output": r.usage.output_tokens}
    raise RuntimeError("교훈 답이 형식에 맞지 않음")


def review(lessons, tab):
    """지난 시즌에 쓰인 교훈의 효과: 그 교훈을 쓴 품목이 작년안보다 나았나. 두 번 연속 나빴으면 내린다"""
    by = {r["품목"]: r for r in tab["표"]}
    for L in lessons:
        if L.get("status") != "active":
            continue
        used = [r for r in tab["표"] if L["id"] in r["쓴 교훈"]]
        if not used:
            continue
        better = sum(abs(r["오차%"]) < abs(r["작년안 오차%"]) for r in used)
        L.setdefault("history", []).append({"시즌": tab["시즌"], "쓴 품목": len(used), "작년안보다 나음": better})
        if better * 2 < len(used):
            L["strikes"] = L.get("strikes", 0) + 1
            if L["strikes"] >= 2:
                L["status"] = "retired"
        else:
            L["strikes"] = 0
    return lessons


def apply_replaces(lessons, new):
    """새 교훈이 뒤집은 기존 교훈을 내린다"""
    by = {L["id"]: L for L in lessons}
    for N in new:
        for rid in N.get("replaces", []) or []:
            if rid in by and by[rid]["status"] == "active":
                by[rid]["status"] = "superseded"
                by[rid]["superseded_by"] = N["id"]
    return lessons
