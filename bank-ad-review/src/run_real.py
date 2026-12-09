# 실제 문서 시험. easy: 실제 설명서에서 뽑은 사실표로 쉬운 설명을 쓰고 검사한 뒤, 설명의 숫자를 설명서 원문과 한 번 더 대조한다
# ads: 실제 은행 상품 안내 화면(준법감시인 심의를 거쳐 게시된 글)을 심의 도구에 넣어 무엇이 걸리는지 본다
import json, re, sys, time, pathlib, concurrent.futures as cf
import engine
from check_rules import numbers
from extract_real import text_of
ROOT = pathlib.Path(__file__).resolve().parent
F = {r["파일"][:-4]: r["사실표"] for r in json.load(open(ROOT / "results/real_facts.json", encoding="utf-8"))}
T0 = time.time()
BANK = {"hana": "하나은행", "shinhan": "신한은행", "woori": "우리은행", "kb": "KB국민은행", "nh": "농협은행", "ibk": "IBK기업은행", "samsung": "삼성화재"}

def easy(pid):
    p = F[pid]; src = numbers(text_of(ROOT / "real" / f"{pid}.pdf"))
    s = engine.easy_write(p); text = " ".join(x["글"] for x in s); h = engine.easy_check(text, p); tries = 1
    while h and tries < 3:
        s = engine.easy_write(p, h); text = " ".join(x["글"] for x in s); h = engine.easy_check(text, p); tries += 1
    off = sorted(str(k) for k in numbers(text) - src)
    return {"상품": pid, "설명": text, "남은 문제": h, "쓴 횟수": tries, "원문에 없는 숫자": off}

if sys.argv[1] == "easy":
    out = ROOT / "results/real_easy.json"
    old = {r["상품"]: r for r in json.load(open(out, encoding="utf-8"))} if out.exists() else {}
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(easy, sys.argv[2:] or sorted(F)):
            old[r["상품"]] = r
    R = [old[k] for k in sorted(old)]
    json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in R:
        print(r["상품"], "쓴 횟수", r["쓴 횟수"], "남은", [(h["종류"], h["구절"][:20]) for h in r["남은 문제"]], "원문에 없는 숫자", r["원문에 없는 숫자"])
else:
    ads = sorted((ROOT / "real/ads").glob("*.txt"))
    def one(f):
        t = f.read_text(encoding="utf-8"); p = dict(F[f.stem])
        if p.get("판매사") in (None, "설명서에 없음"):  # 기금 대출처럼 설명서에 은행 이름이 없으면 받은 곳(파일 이름 앞)으로 채운다
            p["판매사"] = BANK[f.stem.split("_")[0]]
        return {"화면": f.stem, "걸림": engine.review(t, p)}
    with cf.ThreadPoolExecutor(4) as ex:
        R = list(ex.map(one, ads))
    json.dump(R, open(ROOT / "results/real_ads.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in R:
        print("==", r["화면"], len(r["걸림"]))
        for h in r["걸림"]: print("  ", h["코드"], "|", h["구절"][:60], "|", h["이유"][:110])
print("토큰", engine.USAGE, round(time.time() - T0))
