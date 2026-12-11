# 같은 문항에서 S6 Haiku와 S6 엑사원 4.0 1.2B 비교
import json, sys, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "rag"))
from score import judge
ROOT = pathlib.Path(__file__).resolve().parent.parent
Q = {x["id"]: x for f in ("questions", "questions_hard") for x in json.load(open(ROOT / f"eval/{f}.json"))}
def load(*fs):
    d = {}
    for f in fs:
        for l in open(ROOT / "results" / f): r = json.loads(l); d[r["id"]] = r
    return d
ex = load("S6_exaone-1.2b_mixed.jsonl")
hk = load("S6_haiku.jsonl", "S6_haiku_hard.jsonl")
ids = [i for i in ex]
def summ(R):
    J = [judge(Q[i], R[i]) for i in ids]
    g = collections.defaultdict(lambda: [0, 0])
    for j in J:
        k = "어려운" if j["id"].startswith("H") else "기본 표본"
        g[k][0] += j["ok"]; g[k][1] += 1
        if j["lang"] == "en": g["영어"][0] += j["ok"]; g["영어"][1] += 1
        if j["cat"] in ("absent", "range", "time_absent"): g["답이 없는 질문"][0] += j["ok"]; g["답이 없는 질문"][1] += 1
    secs = sorted(R[i].get("sec") or 0 for i in ids)
    return {"ok": sum(j["ok"] for j in J), "n": len(J), "errs": dict(collections.Counter(j["err"] for j in J if j["err"])),
            "by": dict(g), "p50": secs[len(secs) // 2], "cost": round(sum(R[i].get("cost", 0) for i in ids), 4),
            "retry": sum(1 for i in ids if R[i].get("note") == "retry"), "held": sum(1 for i in ids if R[i].get("note") == "held")}
res = {"ids": ids, "haiku": summ(hk), "exaone": summ(ex)}
print(json.dumps({k: v for k, v in res.items() if k != "ids"}, ensure_ascii=False, indent=1))
json.dump(res, open(ROOT / "results/exaone_compare.json", "w"), ensure_ascii=False)
