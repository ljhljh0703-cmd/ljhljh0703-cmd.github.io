# 시연 화면용 data.json: 단계별 요약, 질문별 답, 찾은 조각 목록
import json, sys, pathlib, glob, statistics
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "rag"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from score import summarize, judge
from nums import values
from corpus import NAMES
ROOT = pathlib.Path(__file__).resolve().parent.parent
STEP_NAME = {"S0": "기준선", "S1": "조문, 표 단위로 자르기", "S2": "시행일 붙이고 시점 거르기", "S3": "단어 검색 섞기",
             "S4": "숫자 대조 후 보류", "S5": "계산식 검산", "S6": "가리키는 별표 함께 가져오기",
             "S7": "표 줄과 칸 대조", "S8": "핵심 값 꼴 확인"}
SHORT = {"009402": "여비 규정", "002643": "복무규정", "002303": "수당 규정"}
def load(p): return {json.loads(l)["id"]: json.loads(l) for l in open(p)}
Q = {x["id"]: x for f in ("questions", "questions_hard", "questions_underspec", "questions_para") for x in json.load(open(ROOT / f"eval/{f}.json"))}
out = {"steps": [], "hard": [], "repeat": {}, "models": [], "questions": []}
def summ(p):
    s = summarize(p); rows = s.pop("rows")
    secs = [r["sec"] for r in rows if r["sec"]]
    s["p90"] = sorted(secs)[int(len(secs) * 0.9)] if secs else None
    return s, rows
per_q = {}
for tag, fn, key in (("main", "", "steps"), ("hard", "_hard", "hard"), ("u", "_underspec", None), ("p", "_para", None)):
    for st in STEP_NAME:
        p = ROOT / f"results/{st}_haiku{fn}.jsonl"
        if not p.exists(): continue
        s, rows = summ(p)
        if key: out[key].append({"step": st, "name": STEP_NAME[st], **s})
        raw = load(p)
        for r in rows:
            o = raw[r["id"]]
            per_q.setdefault(r["id"], {})[st] = {
                "ok": r["ok"], "err": r["err"], "abstain": r["abstain"],
                "answer": (o.get("out") or {}).get("answer", ""), "kv": (o.get("out") or {}).get("key_values", []),
                "calc": (o.get("out") or {}).get("calculation", ""),
                "cites": [f'{c.get("law","")} {c.get("unit","")}'.strip() for c in (o.get("out") or {}).get("citations", [])],
                "got": [f'{SHORT.get(x["lid"], "")} {x["unit"] or "고정 길이 조각"}' + (f' ({x["start"][:4]}.{int(x["start"][4:6])}.{int(x["start"][6:])}~)' if x.get("start") else "") for x in o.get("retrieved", [])],
                "note": o.get("note"), "sec": o.get("sec"), "search_q": o.get("search_q")}
for st, tagname in (("S3", "S3"), ("S6", "S6")):
    accs = []
    for p in sorted(glob.glob(str(ROOT / f"results/{st}_haiku_hard*.jsonl"))):
        s, _ = summ(p); accs.append(s["ok"])
    out["repeat"][st] = accs
for p in sorted(glob.glob(str(ROOT / "results/*_sonnet*.jsonl"))):
    s, _ = summ(p); name = pathlib.Path(p).stem
    out["models"].append({"run": name, "ok": s["ok"], "n": s["n"], "cost": s["cost"], "p50": s["p50"], "errs": s["errs"]})
for exn, exf in (("엑사원 1.2B S6", ROOT / "results/S6_exaone-1.2b_mixed.jsonl"), ("엑사원 1.2B S8", ROOT / "results/S8_exaone-1.2b_mixed.jsonl"), ("K-엑사원 2.5 S8", ROOT / "results/S8_k-exaone-2.5_mixed.jsonl"), ("K-엑사원 2.5 S8", ROOT / "results/S8_k-exaone-2.5_hardrest.jsonl"), ("K-엑사원 2.5 S8", ROOT / "results/S8_k-exaone-2.5_underspec.jsonl"), ("K-엑사원 2.5 S8", ROOT / "results/S8_k-exaone-2.5_basic.jsonl"), ("K-엑사원 2.5 S8", ROOT / "results/S8_k-exaone-2.5_para.jsonl")):
    if not exf.exists(): continue
    ex = load(exf)
    for qid, o in ex.items():
        j = judge(Q[qid], o)
        per_q.setdefault(qid, {})[exn] = {
            "ok": j["ok"], "err": j["err"], "abstain": j["abstain"],
            "answer": (o.get("out") or {}).get("answer", ""), "kv": (o.get("out") or {}).get("key_values", []),
            "calc": (o.get("out") or {}).get("calculation", ""),
            "cites": [f'{c.get("law","")} {c.get("unit","")}'.strip() for c in (o.get("out") or {}).get("citations", []) if isinstance(c, dict)],
            "got": [f'{SHORT.get(x["lid"], "")} {x["unit"]}' + (f' ({x["start"][:4]}.{int(x["start"][4:6])}.{int(x["start"][6:])}~)' if x.get("start") else "") for x in o.get("retrieved", [])],
            "note": o.get("note"), "sec": o.get("sec"), "search_q": None}
cmp = ROOT / "results/exaone_compare.json"
if cmp.exists(): out["exaone"] = json.load(open(cmp))
# 조건 빠짐, 말투 바꿈, 개정 뒤 다시 채점
groups = {}
for qid, x in Q.items():
    if "base" in x: groups.setdefault(x["base"], []).append(qid)
extra = []
for st in ("S0", "S2", "S4", "S6", "S7", "S8"):
    fu, fp, fb = (ROOT / f"results/{st}_haiku{t}.jsonl" for t in ("_underspec", "_para", ""))
    if not (fu.exists() and fp.exists()): continue
    U, P, B = load(fu), load(fp), load(fb)
    same = sum(all(judge(Q[i], R[i])["ok"] for i, R in [(g, B)] + [(k, P) for k in ks]) for g, ks in groups.items())
    extra.append({"step": st, "u": sum(judge(Q[i], r)["ok"] for i, r in U.items()), "un": len(U),
                  "p": sum(judge(Q[i], r)["ok"] for i, r in P.items()), "pn": len(P), "same": same, "sn": len(groups)})
out["extra"] = extra
am = ROOT / "results/amend_20240101.json"
if am.exists():
    a = json.load(open(am)); out["amend"] = {"s": a["summary"], "ex": [{"q": r["q"], "before": r["before"], "after": r["after"], "ok": r["after_ok"]} for r in a["rows"] if values(" ".join(map(str, r["before"] or []))) != values(" ".join(map(str, r["after"] or [])))]}
for qid, x in Q.items():
    sets = {"H": "어려운", "U": "조건 빠짐", "P": "말투 바꿈"}
    gold = ["/".join(f"{v:g}" for v in s) for s in x["gold"]] + x["terms"]
    if x["cat"] == "underspec": gold = ["값 둘 이상 또는 보류(" + ", ".join(f"{v:g}" for v in x["options"][:6]) + (" 등" if len(x["options"]) > 6 else "") + ")"]
    out["questions"].append({"id": qid, "set": sets.get(qid[0], "기본"), "cat": x["cat"], "lang": x["lang"], "q": x["q"],
                             "gold": gold, "abstain": x["abstain"],
                             "cite": [f"{SHORT[l]} {u}" for l, u in x["cite"]], "runs": per_q.get(qid, {})})
dst = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "page/data.json"
dst.parent.mkdir(exist_ok=True, parents=True)
json.dump(out, open(dst, "w"), ensure_ascii=False)
print("저장", dst, len(out["questions"]))

from corpus import versions
out["history"] = [
 {"law": "국가공무원 복무규정", "versions": [v for v, _ in versions("002643")], "changes": [
   {"date": "20240702", "text": "형제자매 사망 경조사 휴가 1일에서 3일. 연가 일수 표에서 1년 이상 2년 미만 12일, 2년 이상 3년 미만 14일이 1년 이상 3년 미만 15일로, 3년 이상 4년 미만 15일이 16일로"},
   {"date": "20250211", "text": "배우자 출산 경조사 휴가 10일에서 20일. 미숙아 출산 시 출산휴가 100일"},
   {"date": "20250722", "text": "장기재직휴가: 10년 이상 20년 미만 5일, 20년 이상 7일"},
   {"date": "20260623", "text": "장기재직휴가에 5년 이상 10년 미만 3일 추가"}]},
 {"law": "공무원수당 등에 관한 규정", "versions": [v for v, _ in versions("002303")], "changes": [
   {"date": "20250103", "text": "정근수당 2년 미만 5%에서 10% 등 구간 조정. 가족수당 자녀 3만, 7만, 11만원에서 5만, 8만, 12만원. 육아휴직수당 상한 조정"},
   {"date": "20260102", "text": "정액급식비 월 14만원에서 16만원"}]},
 {"law": "공무원 여비 규정", "versions": [v for v, _ in versions("009402")], "changes": [
   {"date": "20260701", "text": "근무지 내 국내 출장 정의를 호로 나눔. 통합특별시 숙박비 적용 기준 추가"}]},
]
out["fixes"] = [
 {"t": "그림으로만 실린 표", "d": "복무규정 제15조 연가 일수 표가 2024.7.2판과 2025.2.11판에는 그림 파일로만 실려 글이 없었다. 같은 그림 번호를 쓴 다른 판의 표 글로 채웠다."},
 {"t": "표 두 개를 담은 별표", "d": "정근수당 별표를 자를 때 두 번째 표(가산금)가 첫 표 머리행 아래로 붙었고, 합친 칸을 알려 주는 가로줄도 지워졌다. 표마다 머리행을 따로 두고 가로줄을 남겼다."},
 {"t": "영어 질문", "d": "벡터 검색만으로는 영어 질문 22개 중 16개(S2). 찾기용 질문만 한국어로 옮기고 답은 원래 질문으로 하니 21개(S3)."},
 {"t": "숫자 대조가 계산 문제를 망침", "d": "어려운 세트 계산 13문항이 S3 12개에서 S4 3개로 떨어졌다. 원문에 없는 계산 결과를 근거 없음으로 보고 다시 묻자 퍼센트 같은 재료 숫자로 답을 바꿨다. 계산식을 받아 식 속 숫자가 원문이나 질문에 있는지, 식을 계산하면 답이 나오는지 검산하게 고쳤다(S5)."},
 {"t": "지시 두 개가 부딪힘", "d": "S5 첫 판은 계산식 지시와 핵심 값은 원문 표기로 쓰라는 지시가 부딪혀 결과 대신 재료 숫자를 핵심 값에 넣었다(어려운 세트 27/39). 계산한 경우 핵심 값에 결과를 넣으라고 고쳐 34/39."},
 {"t": "별표 건너기", "d": "4급 공무원의 런던 숙박비 상한은 별표 1(호 구분), 별표 4 비고(도시 등급), 별표 4 표를 모두 봐야 나온다. 찾은 조각이 가리키는 별표와 같은 표의 나머지 조각을 붙이니 5문항 중 2개에서 4개(S6)."},
 {"t": "채점 기준", "d": "일비의 2분의 1을 묻는 질문에 12,500원으로 답한 것을 오답으로 셌다. 맞는 답이라 정답 값에 넣고 모든 단계를 다시 매겼다."},
 {"t": "같은 표 다른 칸", "d": "숫자 대조는 값이 원문 어딘가에 있으면 통과시켰다. 표에서 읽은 값은 줄과 칸을 함께 받고, 표를 줄과 칸으로 풀어 그 자리에 그 값이 있는지 대조했다(S7). 첫판은 조문 글에도 있는 작은 숫자까지 칸 정보를 요구해 기본 세트가 98/130으로 떨어졌고, 표에만 있는 값으로 좁혀 128/130(가족수당 표를 고친 뒤 129/130)."},
 {"t": "대조 장치가 맞는 답을 막음", "d": "보류는 오답으로 세지 않아 묻히기 쉬워 하나씩 열어 장치 탓과 모델 탓을 나눴다. 가족수당 표는 아래 줄에서만 칸이 나뉘어 위 줄 칸 이름이 두 칸으로 잘려 뒤섞였다. 맞는 답 20,000원을 Haiku와 K-엑사원 모두 보류했다. 그 줄에 세로선이 없는 경계는 건너뛰게 고치고 기존 정답 336개를 다시 대조했다. S8 129 → 130. K-엑사원의 나머지 보류 2개는 다시 물으면 맞아 실행마다 흔들리는 한계로 두고 점수는 첫 실행 값을 썼다."},
 {"t": "조문 번호를 답으로 냄", "d": "엑사원 1.2B 오답 9개 중 5개는 핵심 값에 숫자 대신 별표 번호나 칸 이름을 넣은 답이었다. 별표 번호 숫자가 원문에 있어 숫자 대조를 통과했다. 핵심 값이 조문 번호, 칸 이름, 질문 속 숫자뿐이면 다시 묻게 했다(S8)."},
 {"t": "조건별로 답하라는 지시", "d": "조건이 빠지면 조건별 값을 모두 적으라는 지시를 더하자 조건 빠진 질문 12개는 모두 맞았지만, 조건이 다 있는 기본 세트에서 다른 경우 값까지 늘어놓은 답이 8건 나와 120/130으로 떨어졌다. 지시를 뺐다."},
 {"t": "경우별 나열 채점", "d": "조건이 다 주어진 질문에 다른 경우의 값까지 늘어놓은 답을 정답으로 세고 있었다. 따로 세고 모든 단계를 다시 매겼다(S0 87에서 86)."},
]
json.dump(out, open(dst, "w"), ensure_ascii=False)
