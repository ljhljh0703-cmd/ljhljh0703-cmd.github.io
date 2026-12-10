# 시연 화면에 넣을 기록을 모은다. 사례마다 세 구성의 결과, 분류 계획, 도구 호출 순서, 검증, 수정 차이, PR 본문
import json, glob, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = ROOT / "results"
ARMS = [("single_sonnet", "한 에이전트(Sonnet)"), ("multi_sonnet", "분업(Sonnet 수정)"), ("multi_haiku", "분업(Haiku 수정)")]
FUNC_KO = {"season_of": "달 → 시즌", "season_months": "시즌 → 달", "season_label": "시즌 이름", "prev_season": "직전 시즌", "ly": "작년 같은 시즌",
           "parse_ref": "근거 번호 읽기", "lookup": "근거 찾기", "same": "값 같음 판정", "says_matches": "설명 속 숫자 대조", "row_mentions": "품목 줄 확인",
           "verify": "기획안 대조", "to_scorable": "채점용 변환", "mix_error": "비중 오차", "_months_before": "이전 달 목록", "review": "교훈 효과 판정",
           "apply_replaces": "교훈 대체"}


def slim(r):
    if not r:
        return None
    log = [{"tool": l["tool"], "input": l.get("input") if l["tool"] in ("edit_file", "git_show", "read_file", "search_code", "run_tests", "submit") else None,
            "feedback": l.get("feedback")} for l in r["log"] if l["tool"] != "triage"]
    return {"correct": r.get("correct"), "action": r.get("action") or (r.get("report") or {}).get("action") or (r.get("submitted") or {}).get("action"), "pass": r["verify"]["pass"], "summary": r["verify"]["summary"], "restored": r["restored"], "located": r["located"],
            "cost": r["cost"], "seconds": r["seconds"], "attempts": r["attempts"], "plan": r.get("plan"), "gate": r.get("gate"),
            "report": r.get("report"), "submitted": r.get("submitted"), "diff": r["diff"][:3000], "log": log}


def main():
    incs = json.loads((ROOT / "incidents/incidents.json").read_text())
    dbl = json.loads((ROOT / "incidents/doubles.json").read_text())
    cases = []
    for group, items, prefix in (("최근 커밋 버그", incs, ""), ("숨은 버그", incs, "hidden_"), ("결함 둘", dbl, "")):
        for inc in items:
            parts = inc.get("parts") or [inc]
            runs = {}
            for slug, name in ARMS:
                p = R / f"{prefix}{slug}" / f"{inc['id']}.json"
                runs[name] = slim(json.loads(p.read_text())) if p.exists() else None
            first = next((r for r in runs.values() if r), None)
            cases.append({"id": inc["id"], "group": group, "where": [{"file": p["file"], "func": p["func"], "ko": FUNC_KO.get(p["func"], p["func"])} for p in parts],
                          "kind": inc.get("kind"), "commit_msg": inc.get("commit_msg"), "runs": runs})
    hard = json.loads((ROOT / "incidents/hard.json").read_text())
    for c in hard:
        runs = {}
        for slug, name in ARMS:
            p = R / f"hard_{slug}" / f"{c['id']}.json"
            runs[name] = slim(json.loads(p.read_text())) if p.exists() else None
        if c["kind"] == "묻힌 버그":
            where = [{"file": c["file"], "func": c["func"], "ko": FUNC_KO.get(c["func"], c["func"])}]
            msg = "코드 정리: src 전체 형식 통일, 주석 정리"
        else:
            ko = {"일시 장애": c.get("exc", "").split("(")[0], "설정 오류": c.get("line", ""), "비밀값 누락": c.get("var", ""), "틀린 시험": c.get("path", "")}[c["kind"]]
            where = [{"file": "", "func": "", "ko": f"{c['kind']}: {ko}"}]
            msg = None
        cases.append({"id": c["id"], "group": "어려운 세트, " + c["kind"], "kind": c["kind"], "where": where, "commit_msg": msg, "runs": runs, "hard": True})
    read = {}
    for pre, label in (("", "최근 커밋 버그"), ("hidden_", "숨은 버그"), ("hard_", "묻힌 버그")):
        for slug, name in ARMS:
            fs = [f for f in glob.glob(str(R / f"{pre}{slug}" / "*.json")) if ("bur" in f if pre == "hard_" else "dbl" not in f)]
            n = code = 0
            for f in fs:
                tl = [l["tool"] for l in json.loads(open(f).read())["log"]]
                n += 1; code += any(t in tl for t in ("read_file", "search_code"))
            read.setdefault(label, {})[name] = [code, n]
    out = {"read": read, "hard_summary": json.loads((R / "hard_summary.json").read_text()),
           "no_rule": json.loads((R / "no_rule/summary.json").read_text()),
           "cases": cases, "summary": json.loads((R / "summary.json").read_text()),
           "v1_double": json.loads((ROOT / "results_v1/summary.json").read_text()) if (ROOT / "results_v1/summary.json").exists() else None}
    # 첫 측정의 결함 둘 결과(바꾸기 전)
    v1 = {}
    for slug, name in ARMS:
        fs = glob.glob(str(ROOT / "results_v1" / slug / "dbl*.json"))
        if fs:
            rs = [json.loads(open(f).read()) for f in fs]
            v1[name] = {"n": len(rs), "고침": sum(r["verify"]["pass"] for r in rs), "원인 짚음": sum(r["located"] for r in rs)}
    out["v1_double"] = v1
    p = ROOT / "page" / "data.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(round(p.stat().st_size / 1024), "KB", len(cases))


if __name__ == "__main__":
    main()
