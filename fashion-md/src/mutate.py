# 근거 대조기 자체를 시험한다: 통과한 실제 기획안에 일부러 틀린 곳을 하나씩 심고, 대조기가 잡는지 센다
import json, glob, random, copy, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from verify import verify, parse_ref
from score import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
random.seed(7)
TYPES = types()


def load(d):
    ev = {int(k): v for k, v in json.loads((d / "evidence.json").read_text()).items()}
    tries = sorted(d.glob("plan_try*.json"), key=lambda p: int(p.stem[8:]))
    return json.loads(tries[-1].read_text()), ev


def other_row(ev, ref, typ):
    q, row, col = parse_ref(ref)
    rows = ev[q]["rows"]
    cand = [i for i, r in enumerate(rows) if i != row and col in r and not any(v == typ for v in r.values() if isinstance(v, str))]
    return f"Q{q}:{random.choice(cand)}:{col}" if cand else None


def mutations(plan, ev):
    out = []
    for it in plan["items"]:
        t = it["type"]
        f = random.choice(it["facts"])
        if isinstance(f["value"], (int, float)) and f["value"]:
            m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
            g = next(z for z in x["facts"] if z["ref"] == f["ref"]); g["value"] = round(f["value"] * 1.03, 4) if isinstance(f["value"], float) else int(f["value"] * 1.03) + 1
            out.append(("근거 값 3% 부풀림", m))
        m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
        q, row, col = parse_ref(x["facts"][0]["ref"]); x["facts"][0]["ref"] = f"Q{q + 50}:{row}:{col}"
        out.append(("없는 조회 번호 인용", m))
        nb = other_row(ev, it["units"]["basis"], t)
        if nb:
            m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
            x["units"]["basis"] = nb
            out.append(("다른 품목 줄을 기준값으로", m))
        m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
        g = next((z for z in x["facts"] if isinstance(z.get("value"), int) and z["value"] > 100), None)
        if g:
            g["says"] = g["says"].replace(f"{g['value']:,}", f"{int(g['value'] * 1.2):,}").replace(str(g["value"]), str(int(g["value"] * 1.2)))
            if str(int(g["value"] * 1.2)) in g["says"].replace(",", ""):
                out.append(("설명 문장의 숫자만 20% 부풀림", m))
        q, row, col = parse_ref(it["units"]["basis"])
        same = [i for i, r in enumerate(ev[q]["rows"]) if i != row and t in [v for v in r.values() if isinstance(v, str)] and col in r]
        if same:
            m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
            x["units"]["basis"] = f"Q{q}:{random.choice(same)}:{col}"
            out.append(("같은 품목 다른 시즌 줄을 기준값으로", m))
        m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
        x["units"]["factor"] = 4.0
        out.append(("조정 배율 4배", m))
        m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
        k = next(iter(x["colour_mix"])); x["colour_mix"][k] = round(x["colour_mix"][k] + 0.1, 4)
        out.append(("색 비중 합 1.1", m))
        m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
        x["facts"] = x["facts"][:1]
        out.append(("근거 1개만", m))
        m = copy.deepcopy(plan); x = next(i for i in m["items"] if i["type"] == t)
        x["lessons_used"] = ["L99"]
        out.append(("없는 교훈 인용", m))
    m = copy.deepcopy(plan); m["items"] = m["items"][1:]
    out.append(("품목 하나 빠짐", m))
    return out


if __name__ == "__main__":
    tally, clean = {}, [0, 0]
    for d in sorted(glob.glob(str(ROOT / "runs/backtest/*/A*_*"))):
        plan, ev = load(pathlib.Path(d))
        lids = [f"L{i}" for i in range(1, 40)]
        clean[1] += 1; clean[0] += verify(plan, ev, TYPES, lids)["통과"]
        for name, m in mutations(plan, ev):
            r = verify(m, ev, TYPES, lids)
            a = tally.setdefault(name, [0, 0]); a[1] += 1; a[0] += not r["통과"]
    res = {"원본 통과": clean, "심은 오류별 잡은 수": tally, "전체": [sum(a for a, _ in tally.values()), sum(b for _, b in tally.values())]}
    (ROOT / "runs" / "mutation.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))
