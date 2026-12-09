# 저장한 모델 읽기 결과로 코드 쪽 측정만 다시 돌려 채점한다(모델 호출 없음)
import json, sys, pathlib
from unittest import mock
import image_check
d = pathlib.Path(sys.argv[1]); T = json.load(open(d / sys.argv[2])); R = json.load(open(sys.argv[3]))
tp = fp = fn = tn = 0; lines_ok = lines_tot = wrong = 0
for t in T:
    L = [{k: v for k, v in ln.items() if k != "잰 값"} for ln in R[t["파일"]]["줄"]]
    with mock.patch.object(image_check, "ask", return_value=L):
        r = image_check.check_image(str(d / t["파일"]))
    got = bool(r["걸린 것"]); want = t["정답"]["위반"]
    tp += got and want; fp += got and not want; fn += want and not got; tn += not got and not want
    bad = set(t["정답"]["작은 글자"]) | set(t["정답"]["흐린 글자"])
    norm = lambda x: x.replace(" ", "")
    for b in bad:
        lines_tot += 1; lines_ok += any(norm(h["구절"])[:6] in norm(b) or norm(b)[:6] in norm(h["구절"]) for h in r["걸린 것"])
    for h in r["걸린 것"]:
        if not any(norm(h["구절"])[:6] in norm(b) or norm(b)[:6] in norm(h["구절"]) for b in bad):
            wrong += 1; print("  잘못 짚은 줄", t["파일"], h["코드"], h["구절"][:30], h["이유"])
    if got != want:
        print("틀림", t["파일"], t["정답"], [(h["코드"], h["구절"][:20], h["이유"]) for h in r["걸린 것"]])
print("위반 배너 잡음", tp, "/", tp + fn, "정상 배너 잘못 건", fp, "/", fp + tn, "위반 줄 짚음", lines_ok, "/", lines_tot, "잘못 짚은 줄", wrong)
