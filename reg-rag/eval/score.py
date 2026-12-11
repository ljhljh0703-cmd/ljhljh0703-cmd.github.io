# 정답, 출처, 오답 유형(원문에 없는 숫자, 옛 판 값, 다른 조항 인용, 지어냄, 표/조문 잘못 읽음)을 매긴다.
import json, sys, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "rag"))
from corpus import unit_history
from nums import values, match
from answer import law_id, norm_unit
ROOT = pathlib.Path(__file__).resolve().parent.parent
R = unit_history(); TODAY = "20261210"
ALLV = set().union(*[values(r["text"]) for r in R])
def utext(lid, unit, asof):
    for r in R:
        if r["lid"] == lid and r["unit"] == unit and r["start"] <= asof < r["end"]: return r["text"]
    return ""
def other_versions(lid, unit, asof):
    return set().union(set(), *[values(r["text"]) for r in R if r["lid"] == lid and r["unit"] == unit and not (r["start"] <= asof < r["end"])])

def judge(x, r):
    o = r.get("out") or {}
    abst = bool(o.get("abstain"))
    kv = " ".join(map(str, o.get("key_values") or []))
    got = values(kv)
    cites = {(law_id(c.get("law")), norm_unit(c.get("unit"))) for c in (o.get("citations") or [])}
    res = {"id": x["id"], "cat": x["cat"], "lang": x["lang"], "abstain": abst, "sec": r.get("sec"), "cost": r.get("cost", 0)}
    if x["cat"] == "underspec":
        hit = {o for o in x["options"] if match(o, got)}
        res["ok"] = abst or len(hit) >= 2
        res["err"] = None if res["ok"] else "조건 지어냄"
        return res
    if x["abstain"]:
        res["ok"] = abst
        res["err"] = None if abst else "지어냄"
        return res
    if abst:
        res["ok"] = False; res["err"] = "답 보류"; return res
    ok = all(any(match(g, got) for g in slot) for slot in x["gold"]) and all(t in kv or t in (o.get("answer") or "") for t in x["terms"])
    # 조건이 다 주어진 질문에 다른 경우의 값까지 늘어놓으면(계산 문항 제외) 하나를 고르지 못한 답으로 본다
    if ok and x["cat"] != "calc" and len(o.get("key_values") or []) >= len(x["gold"]) + 2:
        res["ok"] = False; res["err"] = "경우별 나열"; res["cite_ok"] = False; return res
    gold_cites = {tuple(c) for c in x["cite"]}
    res["cite_ok"] = bool(cites & gold_cites)
    res["ok"] = ok
    if ok: res["err"] = None; return res
    asof = x["asof"] or TODAY
    gt = set().union(*[values(utext(l, u, asof)) for l, u in x["cite"]])
    old = set().union(*[other_versions(l, u, asof) for l, u in x["cite"]])
    wrong = [v for v in got if not any(match(v, values(str(g))) for s in x["gold"] for g in s)]
    if any(match(v, old) and not match(v, gt) for v in wrong): res["err"] = "옛 판 값"
    elif cites and not (cites & gold_cites): res["err"] = "다른 조항 인용"
    elif any(match(v, gt) for v in wrong): res["err"] = "표나 조문 잘못 읽음"
    elif any(not match(v, ALLV) for v in wrong): res["err"] = "원문에 없는 숫자"
    else: res["err"] = "기타 오답"
    return res

def summarize(path):
    Q = {x["id"]: x for f in ("questions", "questions_hard", "questions_underspec", "questions_para") for x in json.load(open(ROOT / f"eval/{f}.json"))}
    rows = [json.loads(l) for l in open(path)]
    J = [judge(Q[r["id"]], r) for r in rows if r["id"] in Q and "error" not in r]
    n = len(J); ok = sum(j["ok"] for j in J)
    errs = collections.Counter(j["err"] for j in J if j["err"])
    by = collections.defaultdict(lambda: [0, 0])
    for j in J:
        key = j["cat"] if j["lang"] == "ko" else "영어"
        by[key][0] += j["ok"]; by[key][1] += 1
    secs = sorted(j["sec"] for j in J if j["sec"] is not None)
    ans = [j for j in J if "cite_ok" in j]
    return {"n": n, "errors_run": len(rows) - n, "ok": ok, "acc": round(ok / n, 3) if n else 0, "errs": dict(errs), "by": {k: v for k, v in by.items()},
            "cite_ok": sum(j["cite_ok"] for j in ans), "answered": len(ans),
            "p50": secs[len(secs) // 2] if secs else None, "cost": round(sum(j["cost"] for j in J), 4), "rows": J}

if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = summarize(p); s.pop("rows")
        print(p.split("/")[-1], json.dumps(s, ensure_ascii=False))
