# 흐름 시험: 위반 문안 하나를 넣고 → 권한 없는 사람 승인 시도 → 반려 → 승인까지
import json, sys
import pipeline, audit, engine
C = json.load(open("data/dev_copies.json", encoding="utf-8"))
c = next(x for x in C if x["product"] == "L04" and "P2" in x["labels"]) if len(sys.argv) < 2 else C[int(sys.argv[1])]
case = "T-" + c["product"] + "-1"
s = pipeline.start(case, "kim.sales", c["product"], c["text"])
print("경로", s["path"], "남은 걸린 것", [h["코드"] for h in s["hits"]], "고친 횟수", s["fixes"], "쉬운 설명 문제", len(s["easy_hits"]), "멈춤", bool(s.get("__interrupt__")))
r = pipeline.decide(case, "kim.sales", "승인")
print("작성자 승인 시도:", r.get("거부"))
r = pipeline.decide(case, "lee.compliance", "반려", "하단 고지 글자를 줄이고 첫 줄에 금리 범위를 넣을 것")
print("반려 뒤 경로", r["path"], "남은 걸린 것", [h["코드"] for h in r["hits"]], "멈춤", bool(r.get("__interrupt__")))
r = pipeline.decide(case, "lee.compliance", "승인")
print("결과", r["result"]); print("최종 문안:\n", r["text"][:600])
print("감사 기록", audit.verify(), "토큰", engine.USAGE)
