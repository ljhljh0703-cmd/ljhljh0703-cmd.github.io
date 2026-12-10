# 위반 문구를 검사 → 고치기 → 다시 검사로 돌리고, 고친 문구에 사실표에 없는 숫자가 새로 들어갔는지 본다
# 사용: python3 run_fix.py data/blind_copies.json results/blind_fix.json  (이어서 돌릴 수 있음)
import json, re, sys, time, pathlib, concurrent.futures as cf
import engine
from llm import USAGE, ROOT

P = {p["id"]: p for p in json.load(open(ROOT / "data/products.json", encoding="utf-8"))}
C = json.load(open(sys.argv[1], encoding="utf-8")); out = pathlib.Path(sys.argv[2])
idx = [i for i, c in enumerate(C) if c["labels"]]
R = json.load(open(out, encoding="utf-8")) if out.exists() else {}
NUM = re.compile(r"\d+(?:[.,]\d+)?")


def new_numbers(before, after, p):
    known = set(NUM.findall(before)) | set(NUM.findall(json.dumps(p, ensure_ascii=False)))
    return sorted(set(NUM.findall(after)) - known)


def one(i):
    c = C[i]; p = P[c["product"]]
    t = time.time()
    r = engine.review_and_fix(c["text"], c["country"], p)
    r["초"] = round(time.time() - t, 1)
    r["새 숫자"] = new_numbers(c["text"], r["최종 문구"], p)
    first = r["기록"][0]["걸린 것"] if r["기록"] else []
    r["강점"] = engine.keep_check(c["text"], r["최종 문구"], c["country"], first) if first else []
    return r


T0 = time.time()
todo = [i for i in idx if str(i) not in R]
with cf.ThreadPoolExecutor(24) as ex:
    fut = {ex.submit(one, i): i for i in todo}
    try:
        for f in cf.as_completed(fut, timeout=160):
            try:
                R[str(fut[f])] = f.result()
            except Exception as e:
                print("실패", fut[f], e)
    except cf.TimeoutError:
        pass
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
st = pathlib.Path(str(out).replace(".json", "_사용량.json"))
S = json.load(open(st)) if st.exists() else {"입력": 0, "출력": 0, "인용": 0, "버림": 0, "벽시계초": 0}
for k in ("입력", "출력"): S[k] += USAGE[k]
for k in ("인용", "버림"): S[k] += engine.DROPS[k]
S["벽시계초"] += round(time.time() - T0)
json.dump(S, open(st, "w"), ensure_ascii=False)
done = [R[k] for k in R]
print("끝낸 것", len(done), "/", len(idx), "남은 걸림 없음", sum(not r["남은 걸림"] for r in done),
      "한 번에 해결", sum(len(r["기록"]) == 1 and not r["남은 걸림"] for r in done),
      "새 숫자 들어감", sum(bool(r["새 숫자"]) for r in done), "토큰", USAGE, round(time.time() - T0))
