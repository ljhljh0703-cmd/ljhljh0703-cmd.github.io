# 같은 문항에서 Haiku와 엑사원 실행들을 나란히 비교한다. results/exaone_compare.json
import json, sys, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "rag"))
from score import judge
ROOT = pathlib.Path(__file__).resolve().parent.parent
Q = {x["id"]: x for f in ("questions", "questions_hard", "questions_underspec", "questions_para") for x in json.load(open(ROOT / f"eval/{f}.json"))}
def load(*fs):
    d = {}
    for f in fs:
        p = ROOT / "results" / f
        if p.exists():
            for l in open(p): r = json.loads(l); d[r["id"]] = r
    return d
RUNS = [("Claude Haiku 5.5, S6", ("S6_haiku.jsonl", "S6_haiku_hard.jsonl")),
        ("Claude Haiku 5.5, S8", ("S8_haiku.jsonl", "S8_haiku_hard.jsonl")),
        ("엑사원 4.0 1.2B, S6", ("S6_exaone-1.2b_mixed.jsonl",)),
        ("엑사원 4.0 1.2B, S8", ("S8_exaone-1.2b_mixed.jsonl",)),
        ("K-엑사원 2.5, S8", ("S8_k-exaone-2.5_mixed.jsonl",))]
ids = list(load("S6_exaone-1.2b_mixed.jsonl"))
def summ(R):
    J = [judge(Q[i], R[i]) for i in ids]
    g = collections.defaultdict(lambda: [0, 0])
    for j in J:
        k = "어려운" if j["id"].startswith("H") else "기본 표본"
        g[k][0] += j["ok"]; g[k][1] += 1
        if j["lang"] == "en": g["영어"][0] += j["ok"]; g["영어"][1] += 1
        if j["cat"] in ("absent", "range", "time_absent"): g["답이 없는 질문"][0] += j["ok"]; g["답이 없는 질문"][1] += 1
    secs = sorted(R[i].get("sec") or 0 for i in ids)
    errs = collections.Counter(j["err"] for j in J if j["err"])
    return {"ok": sum(j["ok"] for j in J), "n": len(J), "errs": dict(errs), "wrong": sum(v for k, v in errs.items() if k != "답 보류"),
            "by": dict(g), "p50": secs[len(secs) // 2], "cost": round(sum(R[i].get("cost", 0) for i in ids), 4),
            "retry": sum(1 for i in ids if R[i].get("note") == "retry"), "held": sum(1 for i in ids if R[i].get("note") == "held")}
rows = []
for name, fs in RUNS:
    R = load(*fs)
    if all(i in R for i in ids): rows.append({"name": name, **summ(R)})
res = {"ids": ids, "rows": rows}
for r in rows: print(r["name"], r["ok"], "/", r["n"], "틀린 답", r["wrong"], r["errs"], r["p50"])
json.dump(res, open(ROOT / "results/exaone_compare.json", "w"), ensure_ascii=False)
