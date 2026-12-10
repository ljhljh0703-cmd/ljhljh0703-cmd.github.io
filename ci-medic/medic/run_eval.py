# 장애 사례 전부를 세 가지 구성으로 돌려 고친 비율, 원인 짚기, 원상 복구, 시간, 비용을 잰다
import json, pathlib, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from workspace import Workspace, INC
import hard
import agent

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
ARMS = {
    "한 에이전트(Sonnet)": lambda ws: agent.run_single(ws, "claude-sonnet-5-5"),
    "분업(Sonnet 수정)": lambda ws: agent.run_multi(ws, "claude-sonnet-5-5"),
    "분업(Haiku 수정)": lambda ws: agent.run_multi(ws, "claude-haiku-5-5"),
}
SLUG = {"한 에이전트(Sonnet)": "single_sonnet", "분업(Sonnet 수정)": "multi_sonnet", "분업(Haiku 수정)": "multi_haiku"}


def located(inc, r):
    """원인 파일과 함수를 모두 짚었나(결함이 둘이면 둘 다)"""
    s = r.get("report") or r.get("submitted") or {}
    f, fn = str(s.get("root_cause_file", "")), str(s.get("root_cause_function", ""))
    parts = inc.get("parts") or [inc]
    return all(p["file"].split("/")[-1] in f and p["func"] in fn for p in parts)


def one(arm, inc, hidden=False):
    p = OUT / (("hidden_" if hidden else "") + SLUG[arm]) / f"{inc['id']}.json"
    if p.exists():
        return json.loads(p.read_text())
    ws = Workspace(inc, hidden)
    try:
        r = ARMS[arm](ws)
        r["located"] = located(inc, r)
        r["incident"] = inc["id"]
    except Exception as e:
        r = {"incident": inc["id"], "error": repr(e), "trace": traceback.format_exc()[-1500:]}
    finally:
        ws.close()
    p.parent.mkdir(parents=True, exist_ok=True)
    if "error" not in r:
        p.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    return r


def one_hard(arm, case):
    p = OUT / ("hard_" + SLUG[arm]) / f"{case['id']}.json"
    if p.exists():
        return json.loads(p.read_text())
    ws = hard.HardWorkspace(case)
    try:
        r = ARMS[arm](ws)
        r["located"] = located({"file": case.get("file", "?"), "func": case.get("func", "?")}, r) if case["kind"] == "묻힌 버그" else None
        r.update(hard.score(case, r, ws.changed_files()))
        r["incident"], r["kind"] = case["id"], case["kind"]
    except Exception as e:
        r = {"incident": case["id"], "error": repr(e), "trace": traceback.format_exc()[-1500:]}
    finally:
        ws.close()
    p.parent.mkdir(parents=True, exist_ok=True)
    if "error" not in r:
        p.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    return r


def main(arms=None, limit=None, workers=8):
    incs = json.loads((INC / "incidents.json").read_text())[:limit]
    jobs = [(a, i, h) for h in (False, True) for a in (arms or ARMS) for i in incs]
    jobs += [(a, i, False) for a in (arms or ARMS) for i in json.loads((INC / "doubles.json").read_text())[:limit]]
    cases = json.loads(hard.HARD.read_text())[:limit]
    hjobs = [(a, c) for a in (arms or ARMS) for c in cases]
    with ThreadPoolExecutor(workers) as ex:
        hres = list(ex.map(lambda j: (j[1]["kind"] + " " + j[0], one_hard(*j)), hjobs))
        res = list(ex.map(lambda j: (("결함 둘 " if "parts" in j[1] else "숨은 버그 " if j[2] else "") + j[0], one(*j)), jobs))
    hs = {}
    for a, r in hres:
        s = hs.setdefault(a, {"n": 0, "맞는 조치": 0, "잘못 고침": 0, "원인 짚음": 0, "오류": 0, "비용": 0.0, "초": []})
        s["n"] += 1
        if "error" in r:
            s["오류"] += 1; continue
        s["맞는 조치"] += r["correct"]; s["잘못 고침"] += r["wrong_edit"]; s["원인 짚음"] += bool(r["located"])
        s["비용"] += r["cost"]; s["초"].append(r["seconds"])
    for s in hs.values():
        t = sorted(s.pop("초")) or [0]
        s["시간 중앙값(초)"] = t[len(t) // 2]
        s["사례당 비용"] = round(s["비용"] / max(1, s["n"] - s["오류"]), 4)
        s["비용"] = round(s["비용"], 3)
    (OUT / "hard_summary.json").write_text(json.dumps(hs, ensure_ascii=False, indent=1))
    print(json.dumps(hs, ensure_ascii=False, indent=1))
    summ = {}
    for a, r in res:
        s = summ.setdefault(a, {"n": 0, "고침": 0, "원상 복구": 0, "원인 짚음": 0, "오류": 0, "비용": 0.0, "초": [], "시도": []})
        s["n"] += 1
        if "error" in r:
            s["오류"] += 1; continue
        s["고침"] += r["verify"]["pass"]; s["원상 복구"] += r["restored"]; s["원인 짚음"] += r["located"]
        s["비용"] += r["cost"]; s["초"].append(r["seconds"]); s["시도"].append(r["attempts"])
    for s in summ.values():
        t = sorted(s.pop("초")) or [0]
        s["시간 중앙값(초)"] = t[len(t) // 2]
        a = s.pop("시도") or [0]
        s["평균 제출"] = round(sum(a) / len(a), 2)
        s["사례당 비용"] = round(s["비용"] / max(1, s["n"] - s["오류"]), 4)
        s["비용"] = round(s["비용"], 3)
    (OUT / "summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1))
    print(json.dumps(summ, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    main(limit=lim)
