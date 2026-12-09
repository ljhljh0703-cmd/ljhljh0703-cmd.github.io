# 전체 흐름 시험: 시험 문안마다 그래프를 심의 대기 직전까지 돌린다. 사용: python3 flow_eval.py data/blind_copies.json 결과.json (이어서 돌릴 수 있음)
import json, sys, time, pathlib, concurrent.futures as cf
import pipeline, engine
C = json.load(open(sys.argv[1], encoding="utf-8")); out = pathlib.Path(sys.argv[2])
R = json.load(open(out, encoding="utf-8")) if out.exists() else [None] * len(C)
G = pipeline.build(hitl=False)
T0 = time.time()

def one(i):
    c = C[i]
    s = G.invoke({"case": f"E{i:03d}", "author": "kim.sales", "product": c["product"], "text": c["text"]})
    first = s["history"][0]["걸린 것"] if s.get("history") else s["hits"]
    return {"라벨": c["labels"], "처음 걸린 것": sorted({h["코드"] for h in first}), "고친 횟수": s["fixes"], "남은 걸린 것": [h["코드"] for h in s["hits"]],
            "쉬운 설명 문제": [h["종류"] for h in s.get("easy_hits", [])], "최종 문안": pipeline.stamp(s["text"], f"E{i:03d}")[1], "경로": s["path"]}

todo = [i for i, r in enumerate(R) if r is None]
with cf.ThreadPoolExecutor(10) as ex:
    fut = {ex.submit(one, i): i for i in todo}
    try:
        for f in cf.as_completed(fut, timeout=160):
            try:
                R[fut[f]] = f.result()
            except Exception as e:
                print("오류", fut[f], repr(e)[:100])
    except cf.TimeoutError:
        pass
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("남음", sum(r is None for r in R), "토큰", engine.USAGE, round(time.time() - T0))
