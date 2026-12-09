# 광고 문안 심의 흐름(LangGraph): 상품 종류 나누기 → 문안 검수 → 걸리면 수정안 → 쉬운 설명 작성과 대조 → 준법감시인 심의 대기 → 승인 또는 반려 뒤 다시 수정
# 단계마다 감사 기록을 남기고, 승인은 준법감시인 역할만, 작성자 본인은 승인 불가
import hashlib, json, operator, re
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
import engine, audit
from check_rules import ITEMS

P = {p["id"]: p for p in json.load(open(engine.ROOT / "data/products.json", encoding="utf-8"))}
FIX_SYS = """너는 은행 광고 문안을 금융소비자보호법에 맞게 고치는 담당이다. 걸린 곳만 고치고 나머지 문장과 말투는 그대로 둔다.
빠진 포함 사항은 상품 사실표의 내용으로 하단 고지에 더한다. 숫자는 사실표 그대로 쓴다. 근거 없는 비교, 단정, 하루 단위 이자 표시는 지운다.
최고금리를 쓰면 기본금리와 우대 조건을 같은 곳에 함께 쓴다. 대출 금리는 범위와 산정방법(기준금리+가산금리)을 함께 쓴다.
이자 지급 시기(예금) 또는 납부 시기(대출), 중도해지 이율이나 중도상환수수료를 하단 고지에 넣는다. 조건이 붙은 결과를 확정처럼 말하는 문장은 조건을 밝혀 고친다.
사실표에 이자 계산 방식(단리, 복리)이 있으면 쓰고, 대출은 기준금리의 종류와 수치를 금리 옆에 쓴다. 중도상환수수료는 부과 기준(상환금액 등)과 면제 조건까지 쓴다. 예금자보호의 주체는 예금보험공사로 쓴다. 재촉하는 말과 불확실한 일을 될 것처럼 암시하는 제목은 사실만 남기고 지운다.
자리표시(대괄호, 확인 후 기재 같은 빈칸)를 쓰지 않는다. 심의필 번호는 원래 문안에 있던 줄을 그대로 두고, 없으면 「준법감시인 심의필」 한 줄만 쓴다. 번호는 승인 때 붙는다.
JSON 하나만 출력한다: {"문안": "고친 문안"}"""
MAX_FIX = 2


def stamp(text, case):
    """승인할 때 심의필 줄을 새 번호로 바꾼다. 줄이 없으면 끝에 붙인다"""
    no = f"제2026-광고-{int(hashlib.sha1(case.encode()).hexdigest(), 16) % 10000:04d}호"
    lines = text.splitlines()
    out = [re.sub(r"(준법감시인\s*)?(사전)?심의\s*필.*$", f"준법감시인 심의필 {no}", l) if re.search(r"심의\s*필", l) else l for l in lines]
    if out == lines and not any(re.search(r"심의\s*필", l) for l in lines):
        out.append(f"예시은행 준법감시인 심의필 {no}")
    return no, "\n".join(out)


class S(TypedDict, total=False):
    case: str
    author: str
    product: str
    text: str
    hits: list
    fixes: int
    history: Annotated[list, operator.add]
    easy: list
    easy_hits: list
    easy_tries: int
    memo: str
    result: str
    path: Annotated[list, operator.add]


def build(hitl=False):
    def route_product(s):
        p = P[s["product"]]
        audit.record(s["case"], s["author"], "접수", {"상품": p["명칭"], "종류": p["종류"], "문안 길이": len(s["text"])})
        return {"path": ["상품 종류 나누기"], "fixes": 0, "easy_tries": 0, "memo": ""}

    def kind(s):
        return "다른 담당으로 넘김" if P[s["product"]]["종류"] == "투자성" else "문안 검수"

    def handoff(s):
        audit.record(s["case"], "도구", "넘김", {"사유": "투자성 상품은 자본시장법 광고 규정과 투자 광고 심의 담당"})
        return {"result": "넘김", "path": ["다른 담당으로 넘김"]}

    def review(s):
        hits = engine.review(s["text"], P[s["product"]])
        audit.record(s["case"], "도구", "문안 검수", {"걸린 항목": sorted({h["코드"] for h in hits}), "모델": engine.JUDGE})
        return {"hits": hits, "path": ["문안 검수"]}

    def after_review(s):
        if s["hits"] and s["fixes"] < MAX_FIX:
            return "수정안"
        return "쉬운 설명"

    def fix(s):
        p = P[s["product"]]
        req = [{"항목": ITEMS[h["코드"]][0], "조문": ITEMS[h["코드"]][1], "구절": h["구절"], "이유": h["이유"]} for h in s["hits"]]
        user = f"상품 사실표:\n{json.dumps(p, ensure_ascii=False)}\n\n문안:\n{s['text']}\n\n걸린 곳:\n{json.dumps(req, ensure_ascii=False)}"
        if s.get("memo"):
            user += f"\n\n준법감시인 반려 사유:\n{s['memo']}"
        new = engine.call_json(FIX_SYS, user, 2500, engine.WRITER).get("문안") or s["text"]
        audit.record(s["case"], "도구", "수정안", {"고친 횟수": s["fixes"] + 1, "반려 사유 반영": bool(s.get("memo"))})
        return {"history": [{"문안": s["text"], "걸린 것": s["hits"]}], "text": new, "fixes": s["fixes"] + 1, "memo": "", "path": ["수정안"]}

    def easy(s):
        p = P[s["product"]]
        sents = engine.easy_write(p, s.get("easy_hits") or None)
        hits = engine.easy_check(" ".join(x["글"] for x in sents), p)
        audit.record(s["case"], "도구", "쉬운 설명", {"문장 수": len(sents), "남은 문제": len(hits)})
        return {"easy": sents, "easy_hits": hits, "easy_tries": s["easy_tries"] + 1, "path": ["쉬운 설명"]}

    def after_easy(s):
        return "쉬운 설명" if s["easy_hits"] and s["easy_tries"] < 3 else "준법감시 심의"

    def approve(s):
        if not hitl:
            return {"result": "심의 대기", "path": ["준법감시 심의"]}
        d = interrupt({"건": s["case"], "걸린 것": len(s["hits"]), "쉬운 설명 문제": len(s["easy_hits"])})
        if d.get("결정") == "승인":
            no, text = stamp(s["text"], s["case"])
            audit.record(s["case"], d["누가"], "승인", {"심의필": no, "남은 걸린 것": len(s["hits"])})
            return {"result": "승인 " + no, "text": text, "path": ["준법감시 심의"]}
        audit.record(s["case"], d["누가"], "반려", {"사유": d.get("메모", "")})
        return {"result": "반려", "memo": d.get("메모", ""), "fixes": 0, "path": ["준법감시 심의"]}

    def after_approve(s):
        return "수정안" if s.get("result") == "반려" and s.get("memo") else END

    g = StateGraph(S)
    for n, f in [("상품 종류 나누기", route_product), ("다른 담당으로 넘김", handoff), ("문안 검수", review), ("수정안", fix), ("쉬운 설명", easy), ("준법감시 심의", approve)]:
        g.add_node(n, f)
    g.set_entry_point("상품 종류 나누기")
    g.add_conditional_edges("상품 종류 나누기", kind, ["다른 담당으로 넘김", "문안 검수"])
    g.add_edge("다른 담당으로 넘김", END)
    g.add_conditional_edges("문안 검수", after_review, ["수정안", "쉬운 설명"])
    g.add_edge("수정안", "문안 검수")
    g.add_conditional_edges("쉬운 설명", after_easy, ["쉬운 설명", "준법감시 심의"])
    g.add_conditional_edges("준법감시 심의", after_approve, ["수정안", END])
    if not hitl:
        return g.compile()
    # 심의는 며칠 뒤에 할 수도 있으니 멈춘 상태를 파일에 둔다(서버를 다시 켜도 이어짐)
    import os
    db = sqlite3.connect(os.environ.get("CKPT", str(engine.ROOT / "data" / "checkpoints.sqlite")), check_same_thread=False, timeout=60)
    return g.compile(checkpointer=SqliteSaver(db))


APP = None


def app():
    global APP
    APP = APP or build(hitl=True)
    return APP


def start(case, author, product, text):
    app()
    return APP.invoke({"case": case, "author": author, "product": product, "text": text}, {"configurable": {"thread_id": case}})


def decide(case, who, decision, memo=""):
    app()
    # 권한은 그래프를 이어 가기 전에 확인한다(멈춘 단계를 다시 돌릴 때 기록이 겹치지 않게)
    st = APP.get_state({"configurable": {"thread_id": case}})
    ok, why = audit.can_approve(who, st.values["author"])
    if not ok:
        audit.record(case, who, "권한 거부", {"사유": why})
        return {"거부": why, **st.values}
    return APP.invoke(Command(resume={"누가": who, "결정": decision, "메모": memo}), {"configurable": {"thread_id": case}})
