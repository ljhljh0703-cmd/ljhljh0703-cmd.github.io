# 고친 문안을 판정 모델과 다른 모델(Opus)과 다른 지시문으로 다시 본다. 같은 판정 모델이 고친 결과를 스스로 통과시키는 것을 막는다
import json, sys, concurrent.futures as cf
import engine
from check_rules import check, ITEMS
P = {p["id"]: p for p in json.load(open("data/products.json", encoding="utf-8"))}
C = json.load(open(sys.argv[1], encoding="utf-8")); R = json.load(open(sys.argv[2], encoding="utf-8"))
SYS = """은행 광고 심의 담당자로서 아래 광고가 금융소비자보호법 제22조, 시행령 제18조와 제20조, 감독규정 제17조~제19조를 지키는지 처음부터 다시 본다.
빠진 필수 포함 사항, 금지 행위, 상품 사실표와 다른 내용을 모두 찾는다. 문제가 없으면 빈 배열을 낸다.
JSON 하나만: {"문제": [{"항목": "짧게", "구절": "광고 구절 그대로 또는 빈 문자열", "이유": "한 줄"}]}"""

def one(i):
    c, r = C[i], R[i]
    p = P[c["product"]]
    out = engine.call_json(SYS, f"법령:\n{engine.LAW}\n\n상품 사실표:\n{json.dumps(p, ensure_ascii=False)}\n\n광고:\n{r['최종 문안']}", 2000, "claude-opus-5-5")
    nums = [h["구절"] for h in check(r["최종 문안"], p) if h["코드"] == "P5"]
    return {"i": i, "문제": out.get("문제", []), "사실표에 없는 금리 숫자": nums}

with cf.ThreadPoolExecutor(10) as ex:
    A = list(ex.map(one, range(len(C))))
json.dump(A, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bad = [a for a in A if a["문제"]]
print("다른 모델이 문제를 찾은 문안", len(bad), "/", len(A), "숫자 문제", sum(bool(a["사실표에 없는 금리 숫자"]) for a in A))
for a in bad:
    print(a["i"], C[a["i"]]["labels"], [(x["항목"], x["구절"][:30], x["이유"][:50]) for x in a["문제"]])
print("토큰", engine.USAGE)
