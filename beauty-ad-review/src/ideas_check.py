# 아이디어의 미국 상세페이지 첫 문장을 문구 검사기로 돌린다. 출시 전 제품이라 미국 구분은 화장품, OTC 의약품 요건 미충족으로 둔다
import json, concurrent.futures as cf
import engine
from llm import ROOT
I = json.load(open(ROOT / "reviews/ideas.json", encoding="utf-8"))
def facts(name, cat):
    return {"브랜드": "(신제품)", "명칭": name, "종류": cat, "성분": [], "실증": [], "나라별": {"US": {"구분": "cosmetic", "비고": "OTC 선스크린 요건(의약품 표시) 미충족, 자외선 차단 표방 불가" if cat == "선크림" else ""}}}
jobs = [(cat, i) for cat, v in I.items() for i in v]
with cf.ThreadPoolExecutor(8) as ex:
    res = list(ex.map(lambda j: engine.review_and_fix(j[1]["copy_us"], "US", facts(j[1]["name"], j[0])), jobs))
for (cat, i), r in zip(jobs, res):
    i["문구 검사"] = {"걸린 것": r["기록"][0]["걸린 것"] if r["기록"] else [], "고친 문구": r["최종 문구"], "남은 걸림": r["남은 걸림"]}
    print(cat, i["name"], [h["코드"] + ":" + h["구절"] for h in i["문구 검사"]["걸린 것"]], "→", r["최종 문구"][:110])
json.dump(I, open(ROOT / "reviews/ideas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
