# 시즌 기획 에이전트가 쓰는 도구 서버(MCP). 그래프 조회는 읽기 전용이고, 모든 조회 결과에 번호를 매겨 근거로 남긴다
import argparse, json, pathlib, re, sys, time
import logging
from neo4j import GraphDatabase, READ_ACCESS
logging.getLogger("neo4j").setLevel(logging.ERROR)
from mcp.server.mcpserver import MCPServer

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from graph import PORT, AUTH
from verify import verify
from score import types as all_types

ap = argparse.ArgumentParser()
ap.add_argument("--version", default="v2")
ap.add_argument("--run-dir", default="/tmp/fashion-run")
ap.add_argument("--mode", default="plan", help="plan이면 기획안 제출, qa면 질문 답 제출")
ap.add_argument("--http", type=int, default=0, help="0이면 stdio, 숫자면 그 포트로 HTTP(사내 채팅 화면 연결용)")
A, _ = ap.parse_known_args()
RUN = pathlib.Path(A.run_dir)
RUN.mkdir(parents=True, exist_ok=True)
DRV = GraphDatabase.driver(f"bolt://localhost:{PORT[A.version]}", auth=AUTH)
EVID, LOG = {}, []
TYPES = all_types()
WRITE = re.compile(r"\b(create|merge|delete|detach|set|remove|drop|load\s+csv|call\s+(db|dbms|apoc)\.)", re.I)
MAX_ROWS = 200

SCHEMA = {
    "v1": """그래프 구조(원본 표를 그대로 옮긴 꼴)
(:Article {article_id, product_type, product_group, colour, material, pattern, name})
(:Month {ym})  예: '2019-07'
(:Article)-[:SOLD {units, online_units, price_index}]->(:Month)   상품별 그 달 판매
- 시즌 개념은 없다. 겨울=12~2월, 봄=3~5월, 여름=6~8월, 가을=9~11월로 직접 묶어야 한다.
- 데이터는 2018-09-20부터라 2018-09는 한 달이 다 차지 않았다.
- units = 판매 수량, price_index = 가격 지수(원본이 정규화된 값)""",
    "v2": """그래프 구조(시즌과 개념을 세운 꼴)
(:ProductType {name, group})  품목 21개
(:Season {id, name, start_month, end_month, months_known, complete})  id 예: WI20=2019-12~2020-02 겨울, SP20 봄, SU20 여름, AU19 가을
(:Season)-[:NEXT]->(:Season),  (:Season)-[:SAME_SEASON_LAST_YEAR]->(:Season)
(:Month {ym})-[:IN_SEASON]->(:Season)
(:ProductType)-[:SOLD_IN {units, styles, new_styles, online_share, price_index}]->(:Season)   품목×시즌 판매
(:ProductType)-[:SOLD_MONTH {units}]->(:Month)   품목×달 판매
(:ProductType)-[:COLOUR_SHARE {season, units, share}]->(:Colour {name})
(:ProductType)-[:MATERIAL_SHARE {season, units, share}]->(:Material {name})-[:IN_FAMILY]->(:MaterialFamily {name})  소재군: 보온, 가벼움, 기본, 수영복, 기타
(:Article {article_id, name, first_sale_month})-[:OF_TYPE|IN_COLOUR|MADE_OF|HAS_PATTERN]->(...),  (:Article)-[:LAUNCHED_IN]->(:Season)
(:Lesson {id, text, learned_from, error_before, status})-[:ABOUT]->(:ProductType)   지난 시즌 기획과 실제를 비교해 남긴 교훈(있을 때만)
- complete=false 시즌은 달이 다 차지 않았다(AU18은 9/20부터라 new_styles도 믿을 수 없다).
- styles = 그 시즌에 한 장이라도 팔린 상품 수, new_styles = 그 시즌에 처음 팔린 상품 수""",
}

srv = MCPServer(name="fashion-md", instructions="여성복 시즌 기획용 그래프 조회 도구")


@srv.tool(description="그래프 구조 설명을 돌려준다. 첫 조회 전에 한 번 부른다.")
def get_schema() -> str:
    n = DRV.execute_query("match (n) return count(n) as c", routing_="r").records[0]["c"]
    return SCHEMA[A.version] + f"\n노드 수: {n}"


@srv.tool(description="읽기 전용 Cypher 조회. 결과마다 번호 Qn이 붙고, 각 줄은 'Qn:줄번호:열이름'으로 근거에 인용할 수 있다. 최대 200줄.")
def run_query(cypher: str) -> str:
    if WRITE.search(cypher):
        return "거절: 쓰기 명령은 쓸 수 없다"
    t = time.time()
    try:
        with DRV.session(default_access_mode=READ_ACCESS) as s:
            res = s.run(cypher, timeout=20)
            rows = [dict(r) for r in res][:MAX_ROWS + 1]
    except Exception as e:
        LOG.append({"cypher": cypher, "error": str(e)[:300]})
        _save()
        return "조회 오류: " + str(e)[:300]
    cut = len(rows) > MAX_ROWS
    rows = [{k: (v if isinstance(v, (int, float, str, bool)) or v is None else str(v)) for k, v in r.items()} for r in rows[:MAX_ROWS]]
    if rows:  # 'c.share' 같은 열 이름은 겹치지 않으면 'share'로 줄여 인용하기 쉽게 한다
        keys = list(rows[0])
        short = [k.split(".")[-1] for k in keys]
        if len(set(short)) == len(short):
            rows = [{sk: r[k] for k, sk in zip(keys, short)} for r in rows]
    q = len(EVID) + 1
    EVID[q] = {"cypher": cypher, "rows": rows, "ms": round((time.time() - t) * 1000)}
    LOG.append({"q": q, "cypher": cypher, "n": len(rows)})
    _save()
    cols = list(rows[0].keys()) if rows else []
    body = "\n".join(f"{i}\t" + "\t".join(json.dumps(r[c], ensure_ascii=False) for c in cols) for i, r in enumerate(rows))
    return f"Q{q} ({len(rows)}줄{', 200줄에서 잘림' if cut else ''})\n줄\t" + "\t".join(cols) + "\n" + body


def check_answer(answer_text: str) -> str:
    """답 문장의 근거 번호를 모두 풀어, 번호가 실제로 있는지와 같은 문장의 숫자가 근거 값과 맞는지 본다"""
    from verify import lookup, says_matches, parse_ref
    import re as _re
    sents = _re.split(r"(?<=[.!?])\s+|\n", answer_text)  # '19.8' 안의 점에서는 자르지 않는다
    bad, ok = [], 0
    for sent in sents:
        refs = _re.findall(r"Q\d+:\d+:[\w.가-힣]+", sent)
        if not refs:
            continue
        clean = _re.sub(r"Q\d+:\d+:[\w.가-힣]+", "", sent)
        for ref in refs:
            r, err = lookup(EVID, ref)
            if err:
                bad.append(f"{ref}: {err}"); continue
            v = r[parse_ref(ref)[2]]
            vv = [v] if not isinstance(v, (int, float)) or isinstance(v, bool) else [v, v / 10000, v / 1000]
            hit = isinstance(v, (str, bool)) or v is None or any(says_matches(clean, x) for x in vv)
            if hit:
                ok += 1
            else:
                bad.append(f"{ref}: 값 {v}가 같은 문장의 숫자와 맞지 않음")
    return f"근거 {ok + len(bad)}개 중 {ok}개 확인" + ("" if not bad else "\n고칠 것:\n" + "\n".join(bad))


if A.mode == "chat":
    srv.tool(description="답을 내기 전에 부른다. 답 문장 속 근거 번호(Qn:줄:열)가 실제 조회 값과 맞는지 확인해 고칠 곳을 돌려준다.")(check_answer)


def submit_answer(answer_json: str) -> str:
    """질문 답 제출(측정용)"""
    (RUN / "answer.json").write_text(answer_json)
    return "받았다"


if A.mode == "qa":
    srv.tool(description="질문의 답을 제출한다. answer_json은 {\"answer\":..., \"refs\":[...]} 문자열")(submit_answer)


def submit_plan(plan_json: str) -> str:
    try:
        plan = json.loads(plan_json)
    except Exception as e:
        return f"JSON 읽기 실패: {e}"
    lids = []
    if A.version == "v2":
        lids = [r["id"] for r in DRV.execute_query("match (l:Lesson) return l.id as id", routing_="r").records]
    rep = verify(plan, EVID, TYPES, lids)
    k = len(list(RUN.glob("plan_try*.json"))) + 1
    (RUN / f"plan_try{k}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    (RUN / f"verify_try{k}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    if rep["통과"]:
        return f"통과. 근거 {rep['근거 전체']}개 모두 조회 값과 일치."
    lines = [f"- {t}: {'; '.join(p)}" for t, p in rep["문제"].items()]
    return f"보류: 품목 {len(rep['문제'])}개에 문제, 근거 유효율 {rep['근거 유효율']}\n" + "\n".join(lines[:40])


if A.mode == "plan":
    srv.tool(description="시즌 기획안을 제출한다. 근거 대조 결과를 돌려준다. 문제가 있으면 고쳐서 다시 제출한다. plan_json은 기획안 JSON 문자열.")(submit_plan)


def _save():
    (RUN / "evidence.json").write_text(json.dumps(EVID, ensure_ascii=False))
    (RUN / "query_log.json").write_text(json.dumps(LOG, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if A.http:
        srv.run("streamable-http", host="127.0.0.1", port=A.http)
    else:
        srv.run("stdio")
