# 쉬운 말 설명 시험. 사용: python3 run_easy.py check data/blind_easy.json 결과.json (왜곡 심은 풀이 판정) / write 결과.json (상품마다 설명 쓰고 검사)
import json, sys, time, concurrent.futures as cf, pathlib
import engine
P = {p["id"]: p for p in json.load(open("data/products.json", encoding="utf-8"))}
T0 = time.time()
if sys.argv[1] == "check":
    C = json.load(open(sys.argv[2], encoding="utf-8")); out = pathlib.Path(sys.argv[3])
    with cf.ThreadPoolExecutor(8) as ex:
        R = list(ex.map(lambda c: engine.easy_check(c["text"], P[c["product"]]), C))
    json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dist = [c["distorted"] for c in C]
    flag = [any(h["종류"] != "빠짐" for h in r) for r in R]  # 빠짐은 따로 센다(시험 풀이는 일부 항목만 다룸)
    print("왜곡", sum(dist), "중 잡음", sum(f and d for f, d in zip(flag, dist)), "/ 정상", len(C) - sum(dist), "중 잘못 걸림", sum(f and not d for f, d in zip(flag, dist)))
    for c, r in zip(C, R):
        if flag[C.index(c)] != c["distorted"]:
            print(c["product"], c["distorted"], c["why"][:60], [(h["종류"], h["구절"][:30]) for h in r if h["종류"] != "빠짐"])
else:
    out = pathlib.Path(sys.argv[2])
    ids = [k for k, p in P.items() if p["종류"] != "투자성"]
    def one(pid):
        p = P[pid]; s = engine.easy_write(p); text = " ".join(x["글"] for x in s); h = engine.easy_check(text, p); tries = 1
        while h and tries < 3:
            s = engine.easy_write(p, h); text = " ".join(x["글"] for x in s); h = engine.easy_check(text, p); tries += 1
        return {"상품": pid, "문장": s, "남은 문제": h, "쓴 횟수": tries}
    with cf.ThreadPoolExecutor(10) as ex:
        R = list(ex.map(one, ids))
    json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in R:
        print(r["상품"], "쓴 횟수", r["쓴 횟수"], "남은 문제", [(h["종류"], h["구절"][:20]) for h in r["남은 문제"]])
print("토큰", engine.USAGE, round(time.time() - T0))
