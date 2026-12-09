# 실제 상품설명서 PDF에서 사실표를 뽑는다. 칸마다 원문 구절을 같이 받고, 구절이 원문에 있는지와 칸의 숫자가 구절에 있는지를 코드로 확인한다
import json, re, subprocess, sys, pathlib, concurrent.futures as cf
import engine
from check_rules import numbers
ROOT = pathlib.Path(__file__).resolve().parent
REAL = ROOT / "real"
FIELDS = {
    "예금성": ["명칭", "판매사", "기간", "가입금액", "기본금리", "우대금리", "최고금리", "이자 지급", "중도해지", "만기 후", "예금자보호", "수수료", "세제혜택", "그 밖의 혜택과 지원금"],
    "대출성": ["명칭", "판매사", "금리", "금리 산정", "우대금리", "한도", "기간", "상환방법", "신용 요건", "중도상환수수료", "연체이자율", "부대비용", "이자 계산", "신용 영향"],
}
SYS = """너는 은행 상품설명서에서 상품 사실표를 뽑는 도구다. 설명서에 적힌 것만 쓴다.
- 칸마다 값과, 그 값을 뒷받침하는 설명서 구절을 그대로 복사한 근거를 함께 낸다. 근거는 설명서 글자 그대로, 한 칸에 짧은 구절 1~2개(각 80자 이내).
- 값의 숫자는 근거 구절에 있는 숫자만 쓴다. 계산하지 않는다. 범위는 양 끝을 다 쓴다.
- 우대금리는 [{"조건": "...", "금리": "연 0.00%p"}] 목록으로 쓴다.
- 설명서에 없는 칸은 값을 "설명서에 없음", 근거를 빈 목록으로 둔다. 영업점 고시 등으로 미뤄 둔 경우는 그 말을 값으로 쓴다.
JSON 하나만 출력한다: {"종류": "예금성|대출성", "칸": {"칸 이름": {"값": "...", "근거": ["구절"]}}}"""

def text_of(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout

def n(s):
    return re.sub(r"\s+", "", s or "")

def one(pdf):
    t = text_of(pdf)
    kind = "대출성" if re.search(r"대출", t[:600]) else "예금성"
    out = engine.call_json(SYS, f"뽑을 칸: {', '.join(FIELDS[kind])}\n\n설명서:\n{t[:60000]}", 16000)
    cells = out.get("칸", {})
    T = n(t)
    rep = {}
    for k in FIELDS[kind]:
        c = cells.get(k) or {"값": "설명서에 없음", "근거": []}
        v = c.get("값"); v = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
        qs = [q for q in c.get("근거", []) if q]
        found = [q for q in qs if n(q) in T]
        qn = set().union(*[numbers(q) for q in found]) if found else set()
        vn = numbers(v)
        rep[k] = {"값": v, "근거": qs, "근거 원문 있음": len(found) == len(qs), "근거 없는 숫자": sorted(map(str, vn - qn)) if vn else []}
    p = {"id": pdf.stem, "종류": kind}
    for k, c in rep.items():
        p[k] = c["값"]
        if k == "우대금리":
            try: p[k] = json.loads(c["값"])
            except Exception: pass
    return {"파일": pdf.name, "사실표": p, "검사": rep}

if __name__ == "__main__":
    out = ROOT / "results/real_facts.json"
    old = {r["파일"]: r for r in json.load(open(out, encoding="utf-8"))} if out.exists() else {}
    todo = [p for p in sorted(REAL.glob("*.pdf")) if p.name in sys.argv[1:] or (sys.argv[1:] == ["빈 것"] and sum(c["값"] != "설명서에 없음" for c in old.get(p.name, {"검사": {}})["검사"].values()) == 0)]
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(one, todo):
            old[r["파일"]] = r
    R = [old[k] for k in sorted(old)]
    json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot = bad_q = bad_n = miss = 0
    for r in R:
        for k, c in r["검사"].items():
            if c["값"] == "설명서에 없음": miss += 1; continue
            tot += 1; bad_q += not c["근거 원문 있음"]; bad_n += bool(c["근거 없는 숫자"])
        print(r["파일"], r["사실표"]["종류"], [k for k, c in r["검사"].items() if not c["근거 원문 있음"] or c["근거 없는 숫자"]])
    print("채운 칸", tot, "없음", miss, "근거가 원문에 없음", bad_q, "근거 없는 숫자", bad_n, "토큰", engine.USAGE)
