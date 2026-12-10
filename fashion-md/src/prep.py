# H&M 공개 거래 데이터에서 여성복 의류 21종의 일별 판매를 뽑아 분석용 표로 만든다
import duckdb, re, pathlib, json

RAW = pathlib.Path("/home/claude/hm/raw")
DB = pathlib.Path(__file__).resolve().parents[1] / "data" / "fashion.duckdb"
TYPES = ["Dress", "Trousers", "Sweater", "Blouse", "Top", "Bikini top", "Swimwear bottom", "T-shirt", "Vest top",
         "Shorts", "Skirt", "Blazer", "Shirt", "Jacket", "Swimsuit", "Leggings/Tights", "Cardigan", "Bodysuit",
         "Coat", "Hoodie", "Jumpsuit/Playsuit"]
# 설명문에서 소재를 뽑는 순서. 앞에 있는 것이 먼저 잡힌다
MATERIALS = [("denim", "Denim"), ("linen", "Linen"), ("wool", "Wool"), ("cashmere", "Wool"), ("satin", "Satin"),
             ("chiffon", "Chiffon"), ("lace", "Lace"), ("velvet", "Velvet"), ("corduroy", "Corduroy"),
             ("leather", "Leather-look"), ("faux fur", "Faux fur"), ("pile", "Faux fur"), ("fleece", "Fleece"),
             ("sweatshirt fabric", "Sweatshirt fabric"), ("knit", "Knit"), ("rib", "Knit"), ("viscose", "Viscose"),
             ("lyocell", "Lyocell"), ("crêpe", "Crepe"), ("crepe", "Crepe"), ("mesh", "Mesh"), ("jersey", "Jersey"),
             ("twill", "Twill"), ("cotton", "Cotton"), ("jacquard", "Jacquard"), ("suede", "Suede-look"), ("velour", "Velvet"),
             ("felted", "Wool"), ("woven", "Woven fabric"), ("weave", "Woven fabric"), ("lined", "Swim fabric"), ("bikini", "Swim fabric"), ("swim", "Swim fabric")]


def material(desc):
    d = desc.lower() if isinstance(desc, str) else ""
    for k, v in MATERIALS:
        if re.search(r"\b" + re.escape(k), d):
            return v
    return "Other"


if __name__ == "__main__":
    DB.parent.mkdir(exist_ok=True)
    c = duckdb.connect(str(DB))
    art = c.sql(f"select * from '{RAW}/articles.parquet'").df()
    art = art[(art.index_group_name == "Ladieswear") & (art.product_type_name.isin(TYPES))].copy()
    art["material"] = art.detail_desc.map(material)
    art = art.rename(columns={"product_type_name": "ptype", "perceived_colour_master_name": "colour",
                              "graphical_appearance_name": "pattern", "product_group_name": "pgroup"})
    c.register("a", art[["article_id", "ptype", "pgroup", "colour", "pattern", "material", "prod_name"]])
    c.sql("create or replace table articles as select * from a")
    c.sql(f"""create or replace table sales as
        select cast(t.t_dat as date) d, t.article_id, a.ptype, a.pgroup, a.colour, a.pattern, a.material, t.price, t.sales_channel_id ch
        from read_parquet('{RAW}/t*.parquet') t join articles a using(article_id)""")
    n = c.sql("select count(*), count(distinct article_id), min(d), max(d) from sales").fetchall()[0]
    m = c.sql("select material, count(*) from articles group by 1 order by 2 desc").fetchall()
    print(n); print(m)
    json.dump({"rows": n[0], "articles": n[1], "from": str(n[2]), "to": str(n[3]), "materials": m},
              open(DB.parent / "prep_stats.json", "w"), ensure_ascii=False, indent=1)
