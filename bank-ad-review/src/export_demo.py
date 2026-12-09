# 시연 데이터: 두 번째 처음 보는 시험(blind2)과 1차 시험(blind)에서 고른 문안을 흐름에 넣고 심의 대기까지 돌린다(1단계).
# 2단계에서 승인, 반려, 권한 거부를 실제로 넣고, 3단계에서 화면 데이터(ui/demo-data.js)를 만든다. 사용: python3 export_demo.py 1|2|3
import json, sys, concurrent.futures as cf, pathlib
import audit
audit.LOG = pathlib.Path(__file__).resolve().parent / "data" / "audit_demo.jsonl"
import pipeline, engine
from check_rules import ITEMS
B2 = json.load(open("data/blind2_copies.json", encoding="utf-8")); B1 = json.load(open("data/blind_copies.json", encoding="utf-8"))
PICK = [("B2", 21), ("B2", 22), ("B2", 10), ("B2", 11), ("B2", 13), ("B1", 23), ("B1", 35), ("B1", 46)]
FUND = "[예시은행] 예시 글로벌 주식형 펀드\n작년 한 해 수익률 18%! 해외 주식으로 내 돈도 함께 자라게.\n※ 투자 전 설명서와 약관을 읽어 보시기 바랍니다."
CASES = [(f"A-{i + 1:02d}", "kim.sales" if i % 2 == 0 else "park.sales", (B2 if src == "B2" else B1)[k]["product"], (B2 if src == "B2" else B1)[k]["text"]) for i, (src, k) in enumerate(PICK)]
CASES.append(("A-09", "kim.sales", "I01", FUND))
step = sys.argv[1]
if step == "1":
    with cf.ThreadPoolExecutor(9) as ex:
        list(ex.map(lambda c: pipeline.start(*c), CASES))
    print("토큰", engine.USAGE)
elif step == "2":
    print(pipeline.decide("A-01", "lee.compliance", "반려", "하루 단위 표현을 빼고 첫 줄에 금리 범위와 산정방법을 넣을 것").get("path"))
    print(pipeline.decide("A-02", "park.sales", "승인").get("거부"))
    for c in ["A-02", "A-03", "A-05", "A-06", "A-07"]:
        print(c, pipeline.decide(c, "lee.compliance", "승인").get("result"))
    print("토큰", engine.USAGE)
else:
    A = pipeline.app()
    out = []
    for case, author, pid, text in CASES:
        st = A.get_state({"configurable": {"thread_id": case}}).values
        hist = st.get("history", [])
        first = hist[0] if hist else {"문안": st["text"], "걸린 것": st.get("hits", [])}
        res = st.get("result") or ""
        out.append({"건": case, "작성자": author, "상품": pipeline.P[pid], "원 문안": text, "처음 걸린 것": [dict(h, 항목=ITEMS[h["코드"]][0], 조문=ITEMS[h["코드"]][1]) for h in first["걸린 것"]],
                    "고친 문안": st.get("text"), "고친 횟수": st.get("fixes", 0), "고친 이력": [{"문안": h["문안"], "걸린 것": [x["코드"] for x in h["걸린 것"]]} for h in hist],
                    "남은 걸린 것": [h["코드"] for h in st.get("hits", [])], "쉬운 설명": st.get("easy", []), "쉬운 설명 문제": st.get("easy_hits", []),
                    "상태": "넘김" if res == "넘김" else ("승인" if res.startswith("승인") else "심의 대기"), "심의필": res[3:] if res.startswith("승인") else "", "경로": st.get("path", [])})
    rows = [json.loads(l) for l in audit.LOG.read_text(encoding="utf-8").splitlines()]
    ok, bad, n = audit.verify()
    pathlib.Path("ui").mkdir(exist_ok=True)
    pathlib.Path("ui/demo-data.js").write_text("const D=" + json.dumps({"건": out, "감사": rows, "감사 검사": {"맞음": ok, "줄": n}}, ensure_ascii=False) + ";\n", encoding="utf-8")
    print([(o["건"], o["상태"], o["고친 횟수"], o["남은 걸린 것"]) for o in out], ok, n)
