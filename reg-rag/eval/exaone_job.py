# 엑사원 비교용: S6과 같은 찾기 결과로 프롬프트를 만들어 두고(build), 로컬 모델이나 API로 생성과 숫자 대조를 돌린다(run). 단계 S7이면 표 줄과 칸 대조도 한다.
import json, re, sys, time, pathlib
HERE = pathlib.Path(__file__).resolve().parent

def build(out, ids=None, step="S6"):
    sys.path.insert(0, str(HERE.parent / "rag"))
    from answer import ix, SYS_CALC, SYS_CELL, SYS_COND, ctx, parse_asof, TODAY, expand, STEPS, to_korean
    Q = [x for f in ("questions", "questions_hard", "questions_underspec", "questions_para") for x in json.load(open(HERE / f"{f}.json"))]
    prev = {}
    for f in ("S6_haiku.jsonl", "S6_haiku_hard.jsonl", "S6_haiku_underspec.jsonl", "S6_haiku_para.jsonl"):  # Haiku S6가 쓴 찾기용 한국어 질문을 그대로 재사용
        for l in open(HERE.parent / "results" / f):
            r = json.loads(l); prev[r["id"]] = r.get("search_q")
    items = []
    for x in Q:
        if ids and x["id"] not in ids: continue
        q = x["q"]; asof = parse_asof(q)
        sq = prev.get(x["id"]) or q
        index = ix("dated")
        ch = index.search(sq, k=8, asof=asof or TODAY, hybrid=True)
        ch = expand(ch, index, asof or TODAY)
        items.append({"id": x["id"], "q": q, "asof": asof, "system": {"S7": SYS_CELL, "S8": SYS_CELL, "S8cond": SYS_COND}.get(step, SYS_CALC), "step": step,
                      "user": f"[조각]\n{ctx(ch)}\n\n[질문]\n{q}",
                      "chunks": [{"id": c["id"], "lid": c["lid"], "unit": c.get("unit"), "start": c.get("start"), "end": c.get("end"), "text": c["text"]} for c in ch]})
    json.dump(items, open(out, "w"), ensure_ascii=False)
    print("프롬프트", len(items))

NAMES = {"009402": "공무원 여비 규정", "002643": "국가공무원 복무규정", "002303": "공무원수당 등에 관한 규정"}
def law_id(name):
    for lid, n in NAMES.items():
        if n.replace(" ", "") in (name or "").replace(" ", ""): return lid
    for lid, k in (("009402", "여비"), ("002643", "복무"), ("002303", "수당")):
        if k in (name or ""): return lid
def norm_unit(u):
    u = (u or "").replace(" ", "")
    m = re.match(r"(별표\d+(?:의\d+)?)", u)
    if m: return m.group(1).replace("별표", "별표 ")
    m = re.match(r"(제\d+조(?:의\d+)?)", u)
    return m.group(1) if m else u

def run(inp, out, model_path, threads):
    """model_path가 api:<모델 이름>이면 OpenAI 호환 API(API_BASE, API_KEY_FILE, API_EXTRA), 아니면 로컬 GGUF."""
    import os
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "rag"))
    from nums import values, match
    from calc import check as calc_check
    from cells import check as cell_check, shape as shape_check
    api = model_path.startswith("api:")
    if api:
        import requests
        base = os.environ.get("API_BASE", "https://api.exaone.ai/v1")
        key = pathlib.Path(os.environ["API_KEY_FILE"]).read_text().strip()
        extra = json.loads(os.environ.get("API_EXTRA", "{}"))
        mname = model_path[4:]
    else:
        from llama_cpp import Llama, LlamaRAMCache
        m = Llama(model_path, n_ctx=16384, n_threads=threads, n_batch=1024, verbose=False)
        m.set_cache(LlamaRAMCache(capacity_bytes=600 << 20))  # 다시 묻기는 앞부분이 같아 이어서 계산
    finish = []
    done = set()
    if pathlib.Path(out).exists():
        done = {json.loads(l)["id"] for l in open(out)}
    def gen(system, user):
        t = time.time()
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        if api:
            for i in range(5):
                try:
                    resp = requests.post(f"{base}/chat/completions", headers={"Authorization": f"Bearer {key}"}, timeout=180,
                                         json={"model": mname, "messages": msgs, "max_tokens": int(os.environ.get("MAX_TOKENS", "4000")), "temperature": 0, **extra})
                    resp.raise_for_status(); r = resp.json(); break
                except Exception:
                    if i == 4: raise
                    time.sleep(5 * (i + 1))
        else:
            r = m.create_chat_completion(messages=msgs, max_tokens=500, temperature=0)
        txt = r["choices"][0]["message"]["content"] or ""
        finish.append(r["choices"][0].get("finish_reason"))
        mm = re.search(r"\{.*\}", txt, re.S)
        try: o = json.loads(mm.group(0))
        except Exception: o = {"answer": txt, "key_values": [], "citations": [], "abstain": False, "parse_error": True}
        return o, time.time() - t, r["usage"]
    def unsupported(o, chunks, q):
        cites = {(law_id(c.get("law")), norm_unit(c.get("unit"))) for c in (o.get("citations") or []) if isinstance(c, dict)}
        pool = [c for c in chunks if (c["lid"], c.get("unit")) in cites]
        if not pool: return ["인용한 조각 없음"]
        vs = set().union(*[values(c["text"]) for c in pool])
        bad = [kv for kv in (o.get("key_values") or []) if any(not match(v, vs) for v in values(kv))]
        if bad and (o.get("calculation") or "").strip():
            return calc_check(o["calculation"], o.get("key_values", []), vs, q)
        return bad
    def problems(o, it):
        bad = unsupported(o, it["chunks"], it["q"])
        if not bad and it.get("step") in ("S8", "S8cond"): bad = shape_check(o, it["q"])
        if not bad and it.get("step") in ("S7", "S8", "S8cond"): bad = cell_check(o, it["chunks"])
        return bad
    with open(out, "a") as f:
        for it in json.load(open(inp)):
            if it["id"] in done: continue
            t0 = time.time(); toks = 0; finish.clear()
            o, s, u = gen(it["system"], it["user"]); toks += u["prompt_tokens"]
            note = None; first = o; flags = None
            if not o.get("abstain"):
                bad = problems(o, it)
                if bad:
                    flags = bad
                    fb = f"{it['user']}\n\n[검토] 직전 답의 다음 값이 인용한 조각 원문에서 확인되지 않는다: {'; '.join(map(str, bad))}. 조각을 다시 보고 질문 조건에 맞는 줄과 칸의 값으로 고치거나, 확인할 수 없으면 abstain을 true로 하라."
                    o, s, u = gen(it["system"], fb); toks += u["prompt_tokens"]; note = "retry"
                    if not o.get("abstain") and problems(o, it):
                        o = {"answer": "인용한 원문에서 값을 확인하지 못해 답을 보류합니다.", "key_values": [], "citations": o.get("citations", []), "abstain": True, "held": True}; note = "held"
            rec = {"id": it["id"], "out": o, "first": first if note else None, "flags": flags, "asof": it["asof"], "note": note, "finish": list(finish), "sec": round(time.time() - t0, 1), "cost": 0, "prompt_tokens": toks,
                   "retrieved": [{k: c[k] for k in ("id", "lid", "unit", "start", "end")} for c in it["chunks"]]}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
            print(it["id"], rec["sec"], flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "build": build(sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] != "all" else None, sys.argv[4] if len(sys.argv) > 4 else "S6")
    else: run(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
