# 시연 화면에 들어갈 숫자를 한 파일로 모은다. 원본 거래는 넣지 않고 집계와 기획안, 근거 조회만 넣는다
import json, glob, pathlib, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from score import actual, baselines, fixed_keys
from graph import season_label, ly
from verify import parse_ref, to_scorable

ROOT = pathlib.Path(__file__).resolve().parents[1]
BT = ROOT / "runs" / "backtest"
K = ["수량 오차율", "스타일 수 오차율", "색 비중 오차", "소재 비중 오차"]
ARM = {"A1_v1": "그래프 원본형", "A2_v2": "그래프 재설계형", "A3_v2_lessons": "재설계형 + 교훈"}


def run_view(d, sid):
    ev = json.loads((d / "evidence.json").read_text())
    tries = sorted(d.glob("plan_try*.json"), key=lambda p: int(p.stem[8:]))
    plan = json.loads(tries[-1].read_text())
    rep = json.loads((d / f"verify_try{tries[-1].stem[8:]}.json").read_text())
    first = json.loads((d / "verify_try1.json").read_text())
    act, ly_act = actual(sid), actual(ly(sid))
    sc = to_scorable(plan, rep)
    used = {}
    items = []
    for it in plan["items"]:
        t = it["type"]
        refs = [it["units"]["basis"], it["styles"]["basis"]] + [f["ref"] for f in it["facts"]]
        for r in refs:
            q, row, col = parse_ref(r)
            used.setdefault(q, set()).add(row)
        A = act[t]
        def top(m, plan_mix):  # 기획에 적힌 칸마다 실제 비중, 나머지는 기타
            keys = [k for k in plan_mix if k != "기타"]
            out = [[k, round(m.get(k, 0.0), 4)] for k in keys]
            return out + [["기타", round(max(0.0, 1 - sum(v for _, v in out)), 4)]]
        items.append({"type": t, "plan_units": sc[t]["units"], "plan_styles": sc[t]["styles"], "actual_units": A["units"], "actual_styles": A["styles"],
                      "ly_units": ly_act[t]["units"], "units": it["units"], "styles": it["styles"], "facts": it["facts"],
                      "lessons_used": it.get("lessons_used", []),
                      "colour_plan": [[k, v] for k, v in it["colour_mix"].items()], "colour_actual": top(A["colour"], it["colour_mix"]),
                      "material_plan": [[k, v] for k, v in it["material_mix"].items()], "material_actual": top(A["material"], it["material_mix"])})
    evid = {str(q): {"cypher": ev[str(q)]["cypher"], "rows": {str(r): ev[str(q)]["rows"][r] for r in sorted(rows)}} for q, rows in used.items()}
    meta = json.loads((d / "meta.json").read_text())
    return {"summary": plan.get("summary", ""), "items": items, "evidence": evid, "meta": meta,
            "first_try_problems": first["문제"], "facts_total": rep["근거 전체"], "facts_ok": rep["근거 유효"]}


def main():
    out = {"seasons": [], "lessons": json.loads((BT / "lessons.json").read_text())}
    for sid in ("WI20", "SP20", "SU20"):
        res = json.loads((BT / f"{sid}.json").read_text())
        arms = {}
        for k, arr in res["arms"].items():
            arms[ARM[k]] = {x: round(st.mean(a["score"][x] for a in arr), 4) for x in K}
            arms[ARM[k]]["비용"] = round(st.mean(a["meta"]["cost_usd"] for a in arr), 3)
            arms[ARM[k]]["조회"] = round(st.mean(a["meta"]["queries"] for a in arr), 1)
            arms[ARM[k]]["회차별 수량 오차"] = [round(a["score"]["수량 오차율"], 4) for a in arr]
        base = {k: {x: round(v[x], 4) for x in K} for k, v in res["baselines"].items()}
        prod = BT / sid / ("A3_v2_lessons_1" if (BT / sid / "A3_v2_lessons_1").exists() else "A2_v2_1")
        view = run_view(prod, sid)
        prev = {"SP20": "WI20", "SU20": "SP20"}.get(sid)
        view["lessons_in_graph"] = [L["id"] for L in json.loads((BT / f"lessons_after_{prev}.json").read_text()) if L["status"] == "active"] if prev else []
        out["seasons"].append({"id": sid, "name": season_label(sid), "cutoff": res["cutoff"], "baselines": base, "arms": arms,
                               "run": str(prod.relative_to(ROOT)), "view": view, "new_lessons": res["new_lessons"]})
    out["qa"] = json.loads((ROOT / "runs" / "qa" / "results.json").read_text())
    out["mutation"] = json.loads((ROOT / "runs" / "mutation.json").read_text())
    p = ROOT / "page" / "data.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(p, round(p.stat().st_size / 1024), "KB")


if __name__ == "__main__":
    main()
