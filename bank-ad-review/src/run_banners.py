# 그림 판정 시험: 글자 크기와 색을 정해 그린 배너로 위반을 맞히는지 잰다. 사용: python3 run_banners.py banners/dev truth_1.json 결과.json
import json, sys, pathlib, time, concurrent.futures as cf
import engine, image_check
d = pathlib.Path(sys.argv[1]); T = json.load(open(d / sys.argv[2], encoding="utf-8")); out = pathlib.Path(sys.argv[3])
R = json.load(open(out, encoding="utf-8")) if out.exists() else {}
T0 = time.time()
todo = [t for t in T if t["파일"] not in R]
def one(t):
    r = image_check.check_image(str(d / t["파일"]))
    return t["파일"], {"걸린 것": r["걸린 것"], "가장 큰 글자": r["가장 큰 글자"], "줄": [{k: v for k, v in ln.items()} for ln in r["줄"]]}
with cf.ThreadPoolExecutor(8) as ex:
    fut = [ex.submit(one, t) for t in todo]
    try:
        for f in cf.as_completed(fut, timeout=150):
            try:
                k, v = f.result(); R[k] = v
            except Exception as e:
                print("오류", repr(e)[:120])
    except cf.TimeoutError:
        pass
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
tp = fp = fn = tn = 0
for t in T:
    if t["파일"] not in R:
        continue
    got = bool(R[t["파일"]]["걸린 것"]); want = t["정답"]["위반"]
    tp += got and want; fp += got and not want; fn += want and not got; tn += not got and not want
    if got != want:
        print("틀림", t["파일"], "정답", t["정답"], "걸린", [(h["코드"], h["구절"][:20], h["이유"]) for h in R[t["파일"]]["걸린 것"]])
print("남음", len(T) - len(R), "위반 잡음", tp, "/", tp + fn, "정상 잘못 건", fp, "/", fp + tn, "토큰", engine.USAGE, round(time.time() - T0))
