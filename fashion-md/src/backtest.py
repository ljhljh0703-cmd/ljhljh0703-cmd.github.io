# 지난 세 시즌을 시점 그대로 다시 기획해 본다(2019-20 겨울, 2020 봄, 2020 여름). 기준안 둘과 에이전트 세 갈래를 같은 잣대로 비교한다
import asyncio, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from graph import build_v1, build_v2
from agent import run
from score import baselines, score
from verify import to_scorable
import loop

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "backtest"
SEASONS = [("WI20", "2019-10"), ("SP20", "2020-01"), ("SU20", "2020-04")]
NEXT_CUT = {"WI20": "2020-01", "SP20": "2020-04", "SU20": "2020-08"}
REPS = 2


def load_plan(d):
    tries = sorted(d.glob("plan_try*.json"), key=lambda p: int(p.stem[8:]))
    if not tries:
        return None, None
    k = tries[-1].stem[8:]
    return json.loads(tries[-1].read_text()), json.loads((d / f"verify_try{k}.json").read_text())


async def arm(version, sid, cut, name):
    ds = [OUT / sid / f"{name}_{i}" for i in range(1, REPS + 1)]
    async def one(d):
        if (d / "meta.json").exists():  # 이미 돈 실행은 다시 돌리지 않는다
            return json.loads((d / "meta.json").read_text())
        return await run(version, sid, cut, d)
    return await asyncio.gather(*[one(d) for d in ds]), ds


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lessons, nid = [], 1
    for sid, cut in SEASONS:
        t = time.time()
        if (OUT / f"{sid}.json").exists() and (OUT / f"lessons_after_{sid}.json").exists():
            lessons = json.loads((OUT / f"lessons_after_{sid}.json").read_text())
            nid = max(int(L["id"][1:]) for L in lessons) + 1 if lessons else 1
            continue
        print(sid, "그래프", build_v1(cut), build_v2(cut), flush=True)
        (m1, d1), (m2, d2) = await asyncio.gather(arm("v1", sid, cut, "A1_v1"), arm("v2", sid, cut, "A2_v2"))
        active = [L for L in lessons if L["status"] == "active"]
        if active:
            print(sid, "교훈 그래프", build_v2(cut, active), flush=True)
            m3, d3 = await arm("v2", sid, cut, "A3_v2_lessons")
        else:
            m3, d3 = m2, d2  # 첫 시즌은 교훈이 없어 A2와 같다
        res = {"season": sid, "cutoff": cut, "baselines": {}, "arms": {}}
        for k, p in baselines(sid, cut).items():
            res["baselines"][k] = {x: v for x, v in score(p, sid).items()}
        for name, ms, ds in (("A1_v1", m1, d1), ("A2_v2", m2, d2), ("A3_v2_lessons", m3, d3)):
            res["arms"][name] = []
            for m, d in zip(ms, ds):
                p, rep = load_plan(d)
                sc = score(to_scorable(p, rep), sid) if p else None
                res["arms"][name].append({"dir": str(d.relative_to(ROOT)), "meta": m, "verify": {k: rep[k] for k in ("통과", "근거 유효", "근거 전체", "근거 유효율")} if rep else None,
                                          "problems": len(rep["문제"]) if rep else None, "score": sc})
        # 다음 시즌을 위한 교훈: 운영 갈래(A3) 1회차 기획을 다음 기준 시점까지 나온 실제와 대조
        p, rep = load_plan(d3[0])
        items = {it["type"]: it for it in p["items"]}
        tab = loop.table(items, to_scorable(p, rep), sid, NEXT_CUT[sid])
        loop.review(lessons, tab)
        new, use = loop.judge(tab, [L for L in lessons if L["status"] == "active"])
        for L in new:
            L.update({"id": f"L{nid}", "learned_from": sid, "status": "active", "error_before": None}); nid += 1
        lessons += new
        loop.apply_replaces(lessons, new)
        res["lesson_table"] = tab
        res["new_lessons"] = [L["id"] for L in new]
        res["judge_usage"] = use
        (OUT / f"{sid}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
        (OUT / "lessons.json").write_text(json.dumps(lessons, ensure_ascii=False, indent=1))
        (OUT / f"lessons_after_{sid}.json").write_text(json.dumps(lessons, ensure_ascii=False, indent=1))
        print(sid, "끝", round(time.time() - t), "초", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
