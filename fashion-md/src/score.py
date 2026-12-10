# 실제 판매(정답)와 단순 기준안 두 가지를 만들고, 어떤 기획안이든 같은 잣대로 채점한다
import duckdb, pathlib, json
from graph import DB, season_months, ly

ROOT = pathlib.Path(__file__).resolve().parents[1]
OTHER = "기타"


def _con():
    return duckdb.connect(str(DB), read_only=True)


def actual(sid):
    """시즌 실제값: 품목별 판매량, 팔린 스타일 수, 색과 소재 비중"""
    ms = "','".join(season_months(sid))
    c = _con()
    out = {}
    for t, u, s in c.sql(f"select ptype, sum(units), count(distinct article_id) from art_month where ym in ('{ms}') group by 1").fetchall():
        out[t] = {"units": int(u), "styles": int(s), "colour": {}, "material": {}}
    for dim in ("colour", "material"):
        for t, k, u in c.sql(f"select ptype, {dim}, sum(units) from art_month where ym in ('{ms}') group by 1,2").fetchall():
            out[t][dim][k] = u / out[t]["units"]
    return out


def types():
    return [r[0] for r in _con().sql("select distinct ptype from articles order by 1").fetchall()]


def _months_before(cutoff, n):
    y, m = int(cutoff[:4]), int(cutoff[5:])
    res = []
    for _ in range(n):
        res.append(f"{y}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return res


def baselines(sid, cutoff):
    """작년 같은 시즌 그대로(작년안), 작년 × 최근 석 달 성장률(추세안)"""
    last = actual(ly(sid))
    rec = _months_before(cutoff, 3)
    pairs = [(m, f"{int(m[:4]) - 1}{m[4:]}") for m in rec]
    pairs = [(m, q) for m, q in pairs if q >= "2018-10"]  # 2018-09는 20일부터라 비교에서 뺀다
    rec, prv = [m for m, _ in pairs], [q for _, q in pairs]
    c = _con()
    def tot(ms):
        q = "','".join(ms)
        return dict(c.sql(f"select ptype, sum(units) from art_month where ym in ('{q}') group by 1").fetchall())
    a, b = tot(rec), tot(prv)
    ly_plan, tr_plan = {}, {}
    for t in types():
        L = last.get(t, {"units": 0, "styles": 0, "colour": {}, "material": {}})
        ly_plan[t] = {"units": L["units"], "styles": L["styles"], "colour": L["colour"], "material": L["material"]}
        g = min(2.0, max(0.5, a.get(t, 0) / b[t])) if b.get(t) else 1.0
        tr_plan[t] = {"units": round(L["units"] * g), "styles": round(L["styles"] * g ** 0.5), "colour": L["colour"], "material": L["material"],
                      "growth": round(g, 3)}
    return {"작년안": ly_plan, "추세안": tr_plan}


def mix_error(plan_mix, act_mix, keys):
    """기획 비중과 실제 비중의 차이(0~1). 비교 칸은 작년 같은 시즌 상위 5개와 기타로 모두에게 같다"""
    def fold(m):
        m = {k: v for k, v in m.items() if k != OTHER}
        s = sum(m.values())
        if s > 1 + 1e-6:
            m = {k: v / s for k, v in m.items()}
        f = {k: m.get(k, 0.0) for k in keys}
        f[OTHER] = max(0.0, 1 - sum(f.values()))
        return f
    p, a = fold(plan_mix), fold(act_mix)
    return 0.5 * sum(abs(p[k] - a[k]) for k in p)


def fixed_keys(sid, top=5):
    last = actual(ly(sid))
    return {t: {d: [k for k, _ in sorted(v[d].items(), key=lambda x: -x[1])[:top]] for d in ("colour", "material")} for t, v in last.items()}


def score(plan, sid):
    act = actual(sid)
    keys = fixed_keys(sid)
    tu = sum(v["units"] for v in act.values())
    ts = sum(v["styles"] for v in act.values())
    out = {"수량 오차율": 0.0, "스타일 수 오차율": 0.0, "색 비중 오차": 0.0, "소재 비중 오차": 0.0, "품목별": {}}
    for t, A in act.items():
        P = plan.get(t)
        if not P:
            eu, es, ec, em = A["units"], A["styles"], 1.0, 1.0
        else:
            eu, es = abs(P["units"] - A["units"]), abs(P["styles"] - A["styles"])
            K = keys.get(t, {"colour": [], "material": []})
            ec, em = mix_error(P["colour"], A["colour"], K["colour"]), mix_error(P["material"], A["material"], K["material"])
        out["수량 오차율"] += eu / tu
        out["스타일 수 오차율"] += es / ts
        out["색 비중 오차"] += ec * A["units"] / tu
        out["소재 비중 오차"] += em * A["units"] / tu
        out["품목별"][t] = {"실제 수량": A["units"], "기획 수량": P["units"] if P else None, "수량 오차": round(eu / A["units"], 3),
                          "색 오차": round(ec, 3), "소재 오차": round(em, 3)}
    for k in ("수량 오차율", "스타일 수 오차율", "색 비중 오차", "소재 비중 오차"):
        out[k] = round(out[k], 4)
    return out


if __name__ == "__main__":
    for sid, cut in [("WI20", "2019-10"), ("SP20", "2020-01"), ("SU20", "2020-04")]:
        bs = baselines(sid, cut)
        for k, p in bs.items():
            s = score(p, sid)
            print(sid, k, {x: s[x] for x in list(s)[:4]})
