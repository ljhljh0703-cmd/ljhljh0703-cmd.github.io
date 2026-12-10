# 리뷰로 다음 신제품 찾기: 낮은 별점 리뷰에서 불만 분류표 만들기 → 전체 분류 → 독립 표시와 대조 → 불만 상위와 제품 아이디어
# 자료: Amazon Reviews 2023(McAuley Lab, 연구용 공개 묶음) 중 한국 브랜드 선크림, 세럼/앰플 리뷰 2021~2023년, 별점 3 이하
# 사용: python3 review_mine.py codebook | classify | reference | summary | ideas
import json, sys, random, re, pathlib, collections, concurrent.futures as cf
from llm import call_tool, USAGE, ROOT

D = ROOT / "reviews"
REV = json.load(open(D / "low_reviews.json", encoding="utf-8"))
BYID = {r["id"]: r for r in REV}


def save(name, obj):
    (D / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def load(name):
    p = D / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


CB_SCHEMA = {"type": "object", "properties": {"codes": {"type": "array", "items": {"type": "object", "properties": {
    "code": {"type": "string"}, "name": {"type": "string"}, "definition": {"type": "string"}, "not": {"type": "string"}},
    "required": ["code", "name", "definition", "not"]}}}, "required": ["codes"]}


def codebook():
    """종류마다 리뷰 150개를 읽고 불만 분류표를 만든다. 분류표는 이 표본 밖 리뷰로 채점한다"""
    rnd = random.Random(7); out = {}
    for cat in ("선크림", "세럼앰플"):
        pool = [r for r in REV if r["cat"] == cat]; s = rnd.sample(pool, 150)
        txt = "\n\n".join(f"[{r['rating']:.0f}점] {r['title']} / {r['text'][:600]}" for r in s)
        sysm = "너는 화장품 회사 상품기획 담당이다. 낮은 별점 리뷰를 읽고 불만 분류표를 만든다. 분류는 제품을 고치거나 새로 만들 때 손댈 수 있는 단위로 나눈다(제형, 사용감, 자극, 효과, 향, 용기, 가격, 배송과 가품 등). 서로 겹치지 않게, 9~12개. 이름과 정의는 한국어로."
        out[cat] = call_tool(sysm, f"종류: {cat}\n\n리뷰 150개:\n{txt}", "submit_codebook", CB_SCHEMA, model="claude-opus-5-5", max_tokens=6000)["codes"]
        out[cat + "_표본"] = [r["id"] for r in s]
    save("codebook.json", out)
    for cat in ("선크림", "세럼앰플"):
        print(cat); [print(" ", c["code"], c["name"], "-", c["definition"][:60]) for c in out[cat]]


CL_SCHEMA = {"type": "object", "properties": {"labels": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "items": {"type": "array", "items": {"type": "object", "properties": {"code": {"type": "string"}, "quote": {"type": "string"}}, "required": ["code", "quote"]}}},
    "required": ["id", "items"]}}}, "required": ["labels"]}


def _cls(cat, batch, model):
    cb = load("codebook.json")[cat]
    table = "\n".join(f"{c['code']} {c['name']}: {c['definition']} (해당 안 됨: {c['not']})" for c in cb)
    txt = "\n\n".join(f"<{r['id']}> [{r['rating']:.0f}점] {r['title']} / {r['text'][:900]}" for r in batch)
    sysm = ("너는 리뷰 불만을 분류한다. 리뷰마다 해당하는 불만 코드를 모두 고른다. 불만이 없거나 분류표에 맞는 것이 없으면 빈 배열. "
            "코드마다 그 불만이 드러난 구절을 리뷰에서 그대로 복사해 quote에 넣는다(영어 원문 그대로, 120자 이내). 리뷰마다 items를 낸다.")
    got = call_tool(sysm, f"분류표:\n{table}\n\n리뷰:\n{txt}", "submit_labels", CL_SCHEMA, model=model, max_tokens=8000)["labels"]
    ok = {c["code"] for c in cb}
    res = {}
    for g in got:
        if g["id"] in BYID:
            its = [x for x in g.get("items", []) if x["code"] in ok]
            res[g["id"]] = {"codes": sorted({x["code"] for x in its}), "quotes": {x["code"]: x["quote"] for x in its}}
    return res


def classify(model="claude-haiku-5-5", out="labels.json", ids=None):
    have = load(out) or {}
    todo = [r for r in REV if r["id"] not in have and (ids is None or r["id"] in ids)]
    batches = []
    for cat in ("선크림", "세럼앰플"):
        rs = [r for r in todo if r["cat"] == cat]
        batches += [(cat, rs[i:i + 20]) for i in range(0, len(rs), 20)]
    with cf.ThreadPoolExecutor(24) as ex:
        fut = [ex.submit(_cls, cat, b, model) for cat, b in batches]
        try:
            for f in cf.as_completed(fut, timeout=160):
                try:
                    have.update(f.result())
                except Exception as e:
                    print("실패", e)
        except cf.TimeoutError:
            pass
    save(out, have)
    print("분류", len(have), "/", len(REV) if ids is None else len(ids), "토큰", USAGE)


def reference():
    """표본 밖에서 종류마다 100개를 뽑아 다른 모델(Opus)이 따로 분류한다. 일치율을 잰다"""
    cb = load("codebook.json"); rnd = random.Random(11); ids = []
    for cat in ("선크림", "세럼앰플"):
        pool = [r["id"] for r in REV if r["cat"] == cat and r["id"] not in set(cb[cat + "_표본"])]
        ids += rnd.sample(pool, 100)
    classify(model="claude-opus-5-5", out="ref_labels.json", ids=set(ids))
    save("ref_ids.json", ids)


def agree():
    L, R, ids = load("labels.json"), load("ref_labels.json"), load("ref_ids.json")
    tp = fp = fn = 0; exact = 0; per = collections.Counter()
    for i in ids:
        if i not in L or i not in R:
            continue
        a, b = set(L[i]["codes"]), set(R[i]["codes"])
        tp += len(a & b); fp += len(a - b); fn += len(b - a); exact += a == b
        for c in a & b: per[(c, "맞음")] += 1
        for c in a - b: per[(c, "더 붙임")] += 1
        for c in b - a: per[(c, "빠뜨림")] += 1
    n = sum(1 for i in ids if i in L and i in R)
    res = {"리뷰 수": n, "정밀도": round(tp / max(1, tp + fp), 3), "재현율": round(tp / max(1, tp + fn), 3), "완전 일치": exact, "코드별": {f"{k[0]}|{k[1]}": v for k, v in sorted(per.items())}}
    save("agree.json", res); print(res)


def summary():
    """불만 비율은 코드로 센다. 인용은 리뷰 원문에 그대로 있는지 확인한 것만 쓴다"""
    L, cb = load("labels.json"), load("codebook.json"); out = {}
    cnt = json.load(open(D / "counts.json", encoding="utf-8"))
    for cat in ("선크림", "세럼앰플"):
        rs = [r for r in REV if r["cat"] == cat and r["id"] in L]
        c = collections.Counter(code for r in rs for code in set(L[r["id"]]["codes"]))
        names = {x["code"]: x["name"] for x in cb[cat]}
        rows = []
        for code, k in c.most_common():
            qs = [L[r["id"]]["quotes"][code] for r in rs if code in L[r["id"]]["quotes"] and len(L[r["id"]]["quotes"][code]) > 15 and L[r["id"]]["quotes"][code].lower() in BYID[r["id"]]["text"].lower()]
            stores = collections.Counter(r["store"].upper() for r in rs if code in L[r["id"]]["codes"])
            rows.append({"code": code, "name": names[code], "리뷰 수": k, "비율": round(k / len(rs), 3), "인용": qs[:5], "브랜드": stores.most_common(5)})
        out[cat] = {"분류한 리뷰": len(rs), "전체 리뷰(2021~2023)": cnt[f"{cat}|전체"], "불만": rows}
    save("summary.json", out)
    for cat, v in out.items():
        print(cat, v["분류한 리뷰"], "/", v["전체 리뷰(2021~2023)"])
        for r in v["불만"][:6]:
            print(f"  {r['name']} {r['리뷰 수']} ({r['비율']*100:.0f}%) | {r['인용'][0][:70] if r['인용'] else ''}")


ID_SCHEMA = {"type": "object", "properties": {"ideas": {"type": "array", "items": {"type": "object", "properties": {
    "name": {"type": "string"}, "solves": {"type": "array", "items": {"type": "string"}}, "concept": {"type": "string"},
    "how": {"type": "string"}, "check": {"type": "string"}, "copy_us": {"type": "string"}}, "required": ["name", "solves", "concept", "how", "check", "copy_us"]}}}, "required": ["ideas"]}


def ideas():
    S = load("summary.json"); out = {}
    for cat in ("선크림", "세럼앰플"):
        top = S[cat]["불만"][:6]
        txt = "\n".join(f"{r['code']} {r['name']}: 리뷰 {r['리뷰 수']}건({r['비율']*100:.0f}%), 예: " + " / ".join(q[:120] for q in r["인용"][:3]) for r in top)
        sysm = ("너는 한국 화장품 회사의 상품기획 담당이다. 미국 아마존 낮은 별점 리뷰의 불만 상위 목록을 보고 다음 신제품 아이디어 3개를 낸다. "
                "아이디어마다 어떤 불만 코드를 푸는지(solves), 한 줄 컨셉, 무엇을 바꾸는지(제형, 용기, 성분, 사용법), 출시 전에 무엇으로 확인할지(check), 미국 아마존 상세페이지용 첫 문장(copy_us, 영어)을 쓴다. "
                "불만 목록에 없는 근거를 지어내지 않는다. copy_us는 화장품으로 표방할 수 있는 범위로 쓴다. 이름과 설명은 한국어.")
        out[cat] = call_tool(sysm, f"종류: {cat}\n불만 상위:\n{txt}", "submit_ideas", ID_SCHEMA, model="claude-opus-5-5", max_tokens=6000)["ideas"]
    save("ideas.json", out)
    for cat, v in out.items():
        print(cat); [print(" ", i["name"], i["solves"], "|", i["copy_us"]) for i in v]


if __name__ == "__main__":
    {"codebook": codebook, "classify": classify, "reference": reference, "agree": agree, "summary": summary, "ideas": ideas}[sys.argv[1]]()
