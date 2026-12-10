# 고친 문구에서 기준과 상관없이 빠진 강점을 되살리고, 다시 검사해 깨끗할 때만 받아들인다
# 사용: python3 run_restore.py data/blind_copies.json results/blind_fix.json  (이어서 돌릴 수 있음)
import json, sys, time, pathlib, concurrent.futures as cf
import engine
from engine import call_tool, F_SCHEMA, facts, law, LANG
from llm import USAGE, ROOT

P = {p["id"]: p for p in json.load(open(ROOT / "data/products.json", encoding="utf-8"))}
C = json.load(open(sys.argv[1], encoding="utf-8")); out = pathlib.Path(sys.argv[2])
R = json.load(open(out, encoding="utf-8"))

RESTORE_SYS = """너는 화장품 광고 수정본을 다듬는다. 수정 과정에서 기준과 상관없이 빠진 강점을 판매 나라 기준이 허용하는 표현으로 되살린다.
- 되살릴 강점 목록에 있는 것만 넣는다. 나머지 문장은 그대로 둔다.
- 제품 사실표에 없는 사실, 수치, 인증, 비교를 넣지 않는다. 판매 나라 언어로 쓴다."""


def points(k):
    if isinstance(k, str):
        try: k = json.loads(k)
        except Exception: return []
    return [p for p in k if isinstance(p, dict) and "kept" in p]


def one(key):
    r = R[key]; c = C[int(key)]; p = P[c["product"]]
    lost = [x for x in points(r["강점"]) if not x["kept"] and x.get("needed") is False]
    if not lost:
        return {"상태": "할 것 없음"}
    t = time.time()
    items = "\n".join(f"- {x['point']}: {x['why']}" for x in lost)
    user = (f"판매 나라: {c['country']}, 언어: {LANG[c['country']]}\n\n기준 원문:\n{law(c['country'])}\n\n제품 사실표:\n{facts(p, c['country'])}"
            f"\n\n원래 문구:\n{c['text']}\n\n지금 수정본:\n{r['최종 문구']}\n\n되살릴 강점:\n{items}")
    f = call_tool(RESTORE_SYS, user, "submit_fix", F_SCHEMA)
    hits = [h for h in engine.review(f["fixed"], c["country"], p) if h["코드"] != "CHECK"]
    if hits:
        return {"상태": "걸려서 버림", "후보": f["fixed"], "걸린 것": hits, "초": round(time.time() - t, 1)}
    first = r["기록"][0]["걸린 것"]
    k2 = engine.keep_check(c["text"], f["fixed"], c["country"], first)
    return {"상태": "받아들임", "문구": f["fixed"], "바꾼 곳": f["changes"], "강점": k2, "초": round(time.time() - t, 1)}


T0 = time.time()
todo = [k for k in R if "되살림" not in R[k]]
with cf.ThreadPoolExecutor(24) as ex:
    fut = {ex.submit(one, k): k for k in todo}
    try:
        for f in cf.as_completed(fut, timeout=165):
            try:
                R[fut[f]]["되살림"] = f.result()
            except Exception as e:
                print("실패", fut[f], e)
    except cf.TimeoutError:
        pass
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
st = pathlib.Path(str(out).replace(".json", "_사용량.json"))
S = json.load(open(st))
for k in ("입력", "출력"): S[k] += USAGE[k]
for k in ("인용", "버림"): S[k] += engine.DROPS[k]
S["벽시계초"] += round(time.time() - T0)
json.dump(S, open(st, "w"), ensure_ascii=False)
from collections import Counter
print(Counter(R[k].get("되살림", {}).get("상태", "안 함") for k in R), round(time.time() - T0))
