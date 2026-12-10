# MD 질문 24개로 그래프 두 가지(v1 원본형, v2 재설계형)의 답 정확도와 근거 정확도를 잰다. 정답은 SQL로 따로 계산한다
import asyncio, json, os, pathlib, sys, time
import anthropic, duckdb
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from graph import DB, FAMILY, season_months
from verify import lookup, parse_ref

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEY = __import__("os").environ.get("ANTHROPIC_API_KEY") or ((pathlib.Path.home() / ".anthropic_key").read_text().strip() if (pathlib.Path.home() / ".anthropic_key").exists() else "")  # 키는 환경 변수나 홈 폴더 파일에서만
FAM = {m: f for f, ms in FAMILY.items() for m in ms}
C = duckdb.connect(str(DB), read_only=True)


def ms(s):
    return "('" + "','".join(season_months(s)) + "')"


def units(t, s):
    return C.sql(f"select sum(units) from art_month where ptype='{t}' and ym in {ms(s)}").fetchall()[0][0]


def styles(t, s):
    return C.sql(f"select count(distinct article_id) from art_month where ptype='{t}' and ym in {ms(s)}").fetchall()[0][0]


def top_share(t, s, dim):
    r = C.sql(f"select {dim}, sum(units) u from art_month where ptype='{t}' and ym in {ms(s)} group by 1 order by 2 desc").fetchall()
    return r[0][0], round(r[0][1] / sum(x[1] for x in r), 4)


def fam_share(t, s, fam):
    r = C.sql(f"select material, sum(units) from art_month where ptype='{t}' and ym in {ms(s)} group by 1").fetchall()
    return round(sum(u for m, u in r if FAM.get(m) == fam) / sum(u for _, u in r), 4)


def new_styles(t, s):
    q = "','".join(season_months(s))
    return C.sql(f"select count(*) from articles a join first_sale f using(article_id) where a.ptype='{t}' and strftime(f.first_d,'%Y-%m') in ('{q}')").fetchall()[0][0]


def online_top(s):
    r = C.sql(f"select ptype, sum(online_units)*1.0/sum(units) from art_month where ym in {ms(s)} group by 1 order by 2 desc").fetchall()
    return r[0][0]


def yoy(t, s, l):
    return round(units(t, s) / units(t, l), 3)


Q = [
    ("2019 여름(6~8월) 원피스(Dress) 판매 수량은?", units("Dress", "SU19"), "num"),
    ("2019-20 겨울(2019-12~2020-02) 스웨터(Sweater) 판매 수량은?", units("Sweater", "WI20"), "num"),
    ("2020 봄(3~5월) 바지(Trousers)에서 한 장이라도 팔린 스타일(상품) 수는?", styles("Trousers", "SP20"), "num"),
    ("2019 가을(9~11월) 코트(Coat) 판매 수량은?", units("Coat", "AU19"), "num"),
    ("2020 여름 비키니 상의(Bikini top) 판매 수량은?", units("Bikini top", "SU20"), "num"),
    ("2019 봄 블라우스(Blouse) 판매 스타일 수는?", styles("Blouse", "SP19"), "num"),
    ("2020 봄 바지(Trousers) 판매는 2019 봄의 몇 배인가? 소수 셋째 자리까지", yoy("Trousers", "SP20", "SP19"), "num"),
    ("2019-20 겨울 카디건(Cardigan) 판매는 2018-19 겨울의 몇 배인가? 소수 셋째 자리까지", yoy("Cardigan", "WI20", "WI19"), "num"),
    ("2020 여름 반바지(Shorts) 판매는 2019 여름의 몇 배인가? 소수 셋째 자리까지", yoy("Shorts", "SU20", "SU19"), "num"),
    ("2019 가을 코트(Coat) 판매에서 가장 많이 팔린 색은?", top_share("Coat", "AU19", "colour")[0], "str"),
    ("2019 가을 코트(Coat) 판매에서 가장 많이 팔린 색의 수량 비중은? 0~1 사이 소수", top_share("Coat", "AU19", "colour")[1], "share"),
    ("2020 여름 원피스(Dress) 판매에서 비중 1위 소재는?", top_share("Dress", "SU20", "material")[0], "str"),
    ("2020 여름 원피스(Dress) 판매에서 비중 1위 소재의 수량 비중은? 0~1 사이 소수", top_share("Dress", "SU20", "material")[1], "share"),
    ("2019-20 겨울 티셔츠(T-shirt) 판매에서 비중 1위 색은?", top_share("T-shirt", "WI20", "colour")[0], "str"),
    ("2019-20 겨울 카디건(Cardigan) 판매 중 보온 소재(울, 니트, 플리스, 인조 모피, 벨벳, 코듀로이, 맨투맨 원단, 스웨이드풍, 가죽풍) 비중은? 0~1 사이 소수", fam_share("Cardigan", "WI20", "보온"), "share"),
    ("2020 여름 원피스(Dress) 판매 중 가벼운 소재(린넨, 시폰, 레이스, 메시, 새틴, 크레이프, 비스코스, 라이오셀) 비중은? 0~1 사이 소수", fam_share("Dress", "SU20", "가벼움"), "share"),
    ("2019 가을 재킷(Jacket) 판매 중 보온 소재 비중은? 0~1 사이 소수", fam_share("Jacket", "AU19", "보온"), "share"),
    ("2020 봄 블라우스(Blouse) 판매 중 가벼운 소재 비중은? 0~1 사이 소수", fam_share("Blouse", "SP20", "가벼움"), "share"),
    ("2020 봄(3~5월)에 처음 판매를 시작한 블라우스(Blouse) 스타일 수는?", new_styles("Blouse", "SP20"), "num"),
    ("2019-20 겨울에 처음 판매를 시작한 코트(Coat) 스타일 수는?", new_styles("Coat", "WI20"), "num"),
    ("2020 여름에 처음 판매를 시작한 원피스(Dress) 스타일 수는?", new_styles("Dress", "SU20"), "num"),
    ("2020 봄 온라인 판매 비중이 가장 높았던 품목은? 품목명 영어 원문", online_top("SP20"), "str"),
    ("2019 여름 온라인 판매 비중이 가장 높았던 품목은? 품목명 영어 원문", online_top("SU19"), "str"),
    ("2019-20 겨울 스웨터(Sweater) 판매에서 비중 1위 색은?", top_share("Sweater", "WI20", "colour")[0], "str"),
]

SYS = """너는 여성복 MD의 질문에 답하는 에이전트다. 그래프를 조회해 답을 구하고 submit_answer로 낸다.
시즌: 겨울=12~2월(예: 2019-20 겨울=2019-12~2020-02), 봄=3~5월, 여름=6~8월, 가을=9~11월. 그래프는 2020-08까지 들어 있다.
answer_json 형식: {"answer": 숫자 또는 문자열, "refs": ["Qn:줄:열", ...]}
- refs에는 답과 같은 값이 들어 있는 조회 칸을 적는다. 비율·배수도 Cypher 안에서 계산해 그 칸을 근거로 든다.
- 계산은 머릿속으로 하지 말고 Cypher로 한다."""


def check(ans, truth, kind):
    try:
        if kind == "str":  # 「Jersey (약 20.7%)」처럼 설명이 붙어도 첫 낱말이 맞으면 정답
            first = str(ans).strip().replace("(", " ").split()[0].lower() if str(ans).strip() else ""
            return first == str(truth).lower() or str(ans).strip().lower() == str(truth).lower()
        a = float(ans)
        if kind == "share" and a > 1.5:
            a = a / 100
        tol = 0.005 if kind == "share" else max(abs(truth) * 0.005, 0.0015)
        return abs(a - truth) <= tol
    except Exception:
        return False


def ref_ok(refs, ev, ans, kind):
    for ref in refs or []:
        r, err = lookup(ev, ref)
        if err:
            continue
        v = r[parse_ref(ref)[2]]
        if kind == "str" and isinstance(v, str) and check(ans, v, "str"):
            return True
        if kind != "str" and isinstance(v, (int, float)):
            try:
                if check(v, float(ans), kind) or (kind == "share" and check(v / 100, float(ans), kind)):
                    return True
            except (TypeError, ValueError):
                pass
    return False


async def ask(version, i, q, out, model):
    d = out / f"{version}_q{i:02d}"
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    d.mkdir(parents=True, exist_ok=True)
    p = StdioServerParameters(command=sys.executable, args=[str(ROOT / "src/mcp_server.py"), "--mode", "qa", "--version", version, "--run-dir", str(d)], env={**os.environ})
    cli = anthropic.AsyncAnthropic(api_key=KEY)
    usage, t0, answer, turns, queries = [0, 0], time.time(), None, 0, 0
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in (await s.list_tools()).tools]
            msgs = [{"role": "user", "content": q}]
            while turns < 15 and answer is None:
                turns += 1
                resp = await cli.messages.create(model=model, max_tokens=8000, system=SYS, tools=tools, messages=msgs)
                usage[0] += resp.usage.input_tokens; usage[1] += resp.usage.output_tokens
                msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in resp.content]})
                uses = [b for b in resp.content if b.type == "tool_use"]
                if not uses:
                    break
                res = []
                for b in uses:
                    x = await s.call_tool(b.name, b.input)
                    txt = "\n".join(c.text for c in x.content if getattr(c, "type", "") == "text")
                    if b.name == "run_query":
                        queries += 1
                    if b.name == "submit_answer":
                        try:
                            answer = json.loads(b.input["answer_json"])
                        except Exception:
                            txt = "JSON 읽기 실패, 다시 내라"
                    res.append({"type": "tool_result", "tool_use_id": b.id, "content": txt})
                msgs.append({"role": "user", "content": res})
    ev = json.loads((d / "evidence.json").read_text()) if (d / "evidence.json").exists() else {}
    res = {"q": i, "version": version, "answer": answer, "turns": turns, "queries": queries, "tokens": usage, "seconds": round(time.time() - t0, 1)}
    (d / "transcript.json").write_text(json.dumps(msgs, ensure_ascii=False, indent=1))
    (d / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return res


async def main(model="claude-sonnet-5-5"):
    from graph import build_v1, build_v2
    out = ROOT / "runs" / "qa"
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "built").exists():
        build_v1("2020-08"); build_v2("2020-08"); (out / "built").write_text("2020-08")
    sem = asyncio.Semaphore(6)
    async def one(v, i, q):
        async with sem:
            return await ask(v, i, q, out, model)
    res = await asyncio.gather(*[one(v, i, q[0]) for v in ("v1", "v2") for i, q in enumerate(Q)])
    table = []
    for r in res:
        _, truth, kind = Q[r["q"]]
        a = (r["answer"] or {}).get("answer")
        ev = {int(k): v for k, v in json.loads((out / f"{r["version"]}_q{r["q"]:02d}" / "evidence.json").read_text()).items()} if (out / f"{r['version']}_q{r['q']:02d}" / "evidence.json").exists() else {}
        ok = a is not None and check(a, truth, kind)
        table.append({**r, "truth": truth, "kind": kind, "correct": ok, "cited": ok and ref_ok((r["answer"] or {}).get("refs"), ev, a, kind)})
    (out / "results.json").write_text(json.dumps(table, ensure_ascii=False, indent=1))
    for v in ("v1", "v2"):
        T = [t for t in table if t["version"] == v]
        print(v, "정답", sum(t["correct"] for t in T), "/", len(T), "근거까지 맞음", sum(t["cited"] for t in T),
              "조회", sum(t["queries"] for t in T), "토큰", sum(sum(t["tokens"]) for t in T))


if __name__ == "__main__":
    asyncio.run(main())
