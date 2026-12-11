# 개정이 들어왔을 때 다시 채점할 질문만 골라 개정 전과 후로 물어 본다. results/amend_<기준일>.json
import json, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "rag"))
from corpus import unit_history
from nums import values, match
from answer import run, ix, STEPS, TODAY
from score import judge

def main(cut, step="S8"):
    H = unit_history()
    Q = [x for f in ("questions", "questions_hard") for x in json.load(open(HERE / f"{f}.json")) if not x["asof"] and not x["abstain"] and x["cat"] != "calc"]
    changed = {(r["lid"], r["unit"]) for r in H if cut < r["start"] <= TODAY}
    aff = [x for x in Q if any(tuple(c) in changed for c in x["cite"])]
    def text_at(lid, unit, d):
        return " ".join(r["text"] for r in H if r["lid"] == lid and r["unit"] == unit and r["start"] <= d < r["end"])
    ix(STEPS[step]["index"])
    def one(x):
        before = run(x["q"], step, today=cut)
        return {"id": x["id"], "q": x["q"], "gold": x["gold"], "cite": x["cite"],
                "before": before["out"].get("key_values"), "before_ok_now": judge(x, before)["ok"]}
    with ThreadPoolExecutor(6) as ex: rows = list(ex.map(one, aff))
    after = {json.loads(l)["id"]: json.loads(l) for f in (f"{step}_haiku.jsonl", f"{step}_haiku_hard.jsonl") for l in open(HERE.parent / "results" / f)}
    for r in rows:
        x = next(q for q in aff if q["id"] == r["id"])
        r["after"] = after[r["id"]]["out"].get("key_values"); r["after_ok"] = judge(x, after[r["id"]])["ok"]
    vals = lambda kv: values(" ".join(map(str, kv or [])))
    ch = [r for r in rows if vals(r["before"]) != vals(r["after"])]   # 개정 전 색인과 후 색인에서 답이 달라진 질문
    for r in ch:
        old = values(" ".join(text_at(l, u, cut) for l, u in r["cite"]))
        r["before_in_old_text"] = bool(r["before"]) and all(match(v, old) for v in vals(r["before"]))
    summ = {"cut": cut, "today": TODAY, "changed_units": len(changed), "questions": len(Q), "affected": len(rows),
            "answer_changed": len(ch), "changed_before_in_old_text": sum(r["before_in_old_text"] for r in ch), "changed_after_ok": sum(r["after_ok"] for r in ch),
            "all_after_ok": sum(r["after_ok"] for r in rows)}
    json.dump({"summary": summ, "rows": rows}, open(HERE.parent / f"results/amend_{cut}.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False))
    for r in ch: print(r["id"], r["q"][:40], "| 개정 전", r["before"], "| 개정 후", r["after"], r["after_ok"])

if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:3]))
