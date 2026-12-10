# 기준 시점까지 알려진 판매만으로 그래프를 새로 짓는다. v1은 원본 표를 그대로 옮긴 꼴, v2는 시즌과 개념을 세운 꼴이다
import duckdb, pathlib, json
import logging
from neo4j import GraphDatabase
logging.getLogger("neo4j").setLevel(logging.ERROR)

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "fashion.duckdb"
PORT = {"v1": 7688, "v2": 7687}
AUTH = ("neo4j", "fashionmd2026")

FAMILY = {
    "보온": ["Wool", "Knit", "Fleece", "Faux fur", "Velvet", "Corduroy", "Sweatshirt fabric", "Suede-look", "Leather-look"],
    "가벼움": ["Linen", "Chiffon", "Lace", "Mesh", "Satin", "Crepe", "Viscose", "Lyocell"],
    "기본": ["Cotton", "Jersey", "Woven fabric", "Twill", "Denim", "Jacquard"],
    "수영복": ["Swim fabric"],
    "기타": ["Other"],
}
SEASON_NAME = {"WI": "겨울", "SP": "봄", "SU": "여름", "AU": "가을"}


def season_of(ym):
    y, m = int(ym[:4]), int(ym[5:])
    if m == 12:
        return f"WI{(y + 1) % 100:02d}"
    if m <= 2:
        return f"WI{y % 100:02d}"
    return {3: "SP", 4: "SP", 5: "SP", 6: "SU", 7: "SU", 8: "SU"}.get(m, "AU") + f"{y % 100:02d}"


def season_months(sid):
    k, yy = sid[:2], 2000 + int(sid[2:])
    if k == "WI":
        return [f"{yy - 1}-12", f"{yy}-01", f"{yy}-02"]
    s = {"SP": 3, "SU": 6, "AU": 9}[k]
    return [f"{yy}-{m:02d}" for m in range(s, s + 3)]


def season_label(sid):
    k, yy = sid[:2], 2000 + int(sid[2:])
    return f"{yy - 1}-{yy % 100:02d} 겨울" if k == "WI" else f"{yy} {SEASON_NAME[k]}"


def prev_season(sid):
    order = ["WI", "SP", "SU", "AU"]
    k, yy = sid[:2], int(sid[2:])
    i = order.index(k)
    return f"AU{yy - 1:02d}" if i == 0 else f"{order[i - 1]}{yy:02d}"


def ly(sid):
    return f"{sid[:2]}{int(sid[2:]) - 1:02d}"


def frames(cutoff):
    """기준 시점까지의 상품×월 판매"""
    c = duckdb.connect(str(DB), read_only=True)
    am = c.sql(f"select * from art_month where ym <= '{cutoff}'").df()
    arts = c.sql("select a.*, f.first_d from articles a join first_sale f using(article_id)").df()
    arts = arts[arts.first_d.astype(str).str[:7] <= cutoff]
    am["season"] = am.ym.map(season_of)
    return am, arts


def _run(drv, q, rows=None, batch=5000, **kw):
    if rows is None:
        drv.execute_query(q, **kw)
        return
    for i in range(0, len(rows), batch):
        drv.execute_query(q, rows=rows[i:i + batch], **kw)


def wipe(drv):
    while True:
        r = drv.execute_query("match (n) with n limit 20000 detach delete n return count(*) as c").records[0]["c"]
        if r == 0:
            break
    for rec in drv.execute_query("show constraints yield name return name").records:
        drv.execute_query(f"drop constraint `{rec['name']}` if exists")
    for rec in drv.execute_query("show indexes yield name, type where type <> 'LOOKUP' return name").records:
        drv.execute_query(f"drop index `{rec['name']}` if exists")


def build_v1(cutoff):
    am, arts = frames(cutoff)
    drv = GraphDatabase.driver(f"bolt://localhost:{PORT['v1']}", auth=AUTH)
    wipe(drv)
    drv.execute_query("create constraint art_id for (a:Article) require a.article_id is unique")
    drv.execute_query("create constraint month_ym for (m:Month) require m.ym is unique")
    _run(drv, "unwind $rows as r create (:Article {article_id:r.article_id, product_type:r.ptype, product_group:r.pgroup, colour:r.colour, material:r.material, pattern:r.pattern, name:r.prod_name})",
         arts[["article_id", "ptype", "pgroup", "colour", "material", "pattern", "prod_name"]].to_dict("records"))
    _run(drv, "unwind $rows as ym create (:Month {ym:ym})", sorted(am.ym.unique().tolist()))
    rel = am[["article_id", "ym", "units", "online_units", "avg_price_k"]].to_dict("records")
    _run(drv, """unwind $rows as r match (a:Article {article_id:r.article_id}) match (m:Month {ym:r.ym})
                 create (a)-[:SOLD {units:r.units, online_units:r.online_units, price_index:r.avg_price_k}]->(m)""", rel, batch=20000)
    drv.close()
    return {"articles": len(arts), "sold_rels": len(rel)}


def build_v2(cutoff, lessons=()):
    am, arts = frames(cutoff)
    drv = GraphDatabase.driver(f"bolt://localhost:{PORT['v2']}", auth=AUTH)
    wipe(drv)
    for lab, key in [("Article", "article_id"), ("ProductType", "name"), ("Colour", "name"), ("Material", "name"),
                     ("MaterialFamily", "name"), ("Pattern", "name"), ("Season", "id"), ("Month", "ym"), ("Lesson", "id")]:
        drv.execute_query(f"create constraint {lab.lower()}_{key} for (n:{lab}) require n.{key} is unique")
    # 개념 노드
    _run(drv, "unwind $rows as r create (:ProductType {name:r.ptype, group:r.pgroup})",
         arts[["ptype", "pgroup"]].drop_duplicates("ptype").to_dict("records"))
    _run(drv, "unwind $rows as n create (:Colour {name:n})", sorted(arts.colour.unique().tolist()))
    _run(drv, "unwind $rows as n create (:Pattern {name:n})", sorted(arts.pattern.unique().tolist()))
    fam = [{"m": m, "f": f} for f, ms in FAMILY.items() for m in ms]
    _run(drv, "unwind $rows as r merge (f:MaterialFamily {name:r.f}) create (:Material {name:r.m})-[:IN_FAMILY]->(f)", fam)
    # 시즌과 달
    sids = sorted(set(am.season), key=lambda s: season_months(s)[0])
    srows = []
    for s in sids:
        ms = season_months(s)
        have = [m for m in ms if m <= cutoff and m in set(am.ym)]
        srows.append({"id": s, "name": season_label(s), "start": ms[0], "end": ms[-1], "months_known": len(have),
                      "complete": len(have) == 3 and not (s == "AU18")})
    _run(drv, "unwind $rows as r create (:Season {id:r.id, name:r.name, start_month:r.start, end_month:r.end, months_known:r.months_known, complete:r.complete})", srows)
    _run(drv, "unwind $rows as r match (a:Season {id:r.a}) match (b:Season {id:r.b}) create (a)-[:NEXT]->(b)",
         [{"a": a, "b": b} for a, b in zip(sids, sids[1:])])
    _run(drv, "unwind $rows as r match (a:Season {id:r.a}) match (b:Season {id:r.b}) create (a)-[:SAME_SEASON_LAST_YEAR]->(b)",
         [{"a": s, "b": ly(s)} for s in sids if ly(s) in sids])
    _run(drv, "unwind $rows as r match (s:Season {id:r.s}) create (:Month {ym:r.ym})-[:IN_SEASON]->(s)",
         [{"ym": m, "s": season_of(m)} for m in sorted(am.ym.unique())])
    # 상품과 그 속성
    _run(drv, """unwind $rows as r match (t:ProductType {name:r.ptype}) match (c:Colour {name:r.colour})
                 match (m:Material {name:r.material}) match (p:Pattern {name:r.pattern})
                 create (a:Article {article_id:r.article_id, name:r.prod_name, first_sale_month:r.fm})
                 create (a)-[:OF_TYPE]->(t), (a)-[:IN_COLOUR]->(c), (a)-[:MADE_OF]->(m), (a)-[:HAS_PATTERN]->(p)""",
         arts.assign(fm=arts.first_d.astype(str).str[:7])[["article_id", "prod_name", "fm", "ptype", "colour", "material", "pattern"]].to_dict("records"))
    _run(drv, "unwind $rows as r match (a:Article {article_id:r.article_id}) match (s:Season {id:r.s}) create (a)-[:LAUNCHED_IN]->(s)",
         [{"article_id": a, "s": season_of(fm)} for a, fm in zip(arts.article_id, arts.first_d.astype(str).str[:7])])
    # 시즌 사실: 품목×시즌
    ts = am.groupby(["ptype", "season"]).agg(units=("units", "sum"), online=("online_units", "sum"), styles=("article_id", "nunique")).reset_index()
    first = arts.assign(s=arts.first_d.astype(str).str[:7].map(season_of)).groupby(["ptype", "s"]).size().rename("new_styles").reset_index()
    ts = ts.merge(first, left_on=["ptype", "season"], right_on=["ptype", "s"], how="left").fillna({"new_styles": 0})
    pr = am.assign(w=am.avg_price_k * am.units).groupby(["ptype", "season"]).apply(lambda g: g.w.sum() / g.units.sum(), include_groups=False).rename("price").reset_index()
    ts = ts.merge(pr, on=["ptype", "season"])
    _run(drv, """unwind $rows as r match (t:ProductType {name:r.ptype}) match (s:Season {id:r.season})
                 create (t)-[:SOLD_IN {units:r.units, styles:r.styles, new_styles:r.new_styles,
                         online_share:round(1.0*r.online/r.units,3), price_index:round(r.price,2)}]->(s)""",
         ts.assign(new_styles=ts.new_styles.astype(int)).to_dict("records"))
    # 색과 소재 비중
    for dim, lab, rel in [("colour", "Colour", "COLOUR_SHARE"), ("material", "Material", "MATERIAL_SHARE")]:
        g = am.groupby(["ptype", "season", dim]).units.sum().reset_index()
        g["share"] = (g.units / g.groupby(["ptype", "season"]).units.transform("sum")).round(4)
        _run(drv, f"""unwind $rows as r match (t:ProductType {{name:r.ptype}}) match (x:{lab} {{name:r.{dim}}})
                     create (t)-[:{rel} {{season:r.season, units:r.units, share:r.share}}]->(x)""", g.to_dict("records"))
    # 달마다 품목 판매
    tm = am.groupby(["ptype", "ym"]).units.sum().reset_index()
    _run(drv, "unwind $rows as r match (t:ProductType {name:r.ptype}) match (m:Month {ym:r.ym}) create (t)-[:SOLD_MONTH {units:r.units}]->(m)",
         tm.to_dict("records"))
    # 지난 시즌에서 얻은 교훈
    for L in lessons:
        drv.execute_query("""create (l:Lesson {id:$id, text:$text, learned_from:$src, error_before:$err, status:$st})
                             with l unwind $types as tn match (t:ProductType {name:tn}) create (l)-[:ABOUT]->(t)""",
                          id=L["id"], text=L["text"], src=L["learned_from"], err=L.get("error_before"), st=L.get("status", "active"), types=L.get("types", []))
    drv.close()
    return {"articles": len(arts), "type_season": len(ts), "lessons": len(lessons)}


if __name__ == "__main__":
    import sys, time
    t = time.time()
    v, cut = sys.argv[1], sys.argv[2]
    print(json.dumps((build_v1 if v == "v1" else build_v2)(cut), ensure_ascii=False), round(time.time() - t, 1), "초")
