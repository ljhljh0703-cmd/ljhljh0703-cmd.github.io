# 거래 1,548만 줄을 상품×월 판매 표로 줄인다. 그래프와 채점은 모두 이 표에서 나온다
import duckdb, pathlib
DB = pathlib.Path(__file__).resolve().parents[1] / "data" / "fashion.duckdb"
c = duckdb.connect(str(DB))
c.execute("""create or replace table art_month as
select article_id, ptype, colour, material, pattern, strftime(d,'%Y-%m') ym,
       count(*) units, sum(case when ch=2 then 1 else 0 end) online_units, round(avg(price)*1000,2) avg_price_k
from sales group by all""")
c.execute("""create or replace table first_sale as select article_id, min(d) first_d from sales group by 1""")
print(c.sql("select count(*), sum(units) from art_month").fetchall())
