# 운영 화면 숫자: 시험 문안 72건(처음 보는 시험 두 벌)의 흐름 결과와 판정 비교를 모은다 → ui/ops-data.js
import json, collections, subprocess
from check_rules import ITEMS
F = [("data/blind_copies.json", "results/v2/blind_flow.json", "results/v2/blind_flow_audit.json"), ("data/blind2_copies.json", "results/v2/blind2_flow.json", "results/v2/blind2_flow_audit.json")]
hit = collections.Counter(); fixes = collections.Counter(); n = 0; audit_bad = 0; clean_pass = 0; clean = 0
for cf_, rf, af in F:
    C = json.load(open(cf_)); R = json.load(open(rf)); A = json.load(open(af))
    for c, r, a in zip(C, R, A):
        n += 1
        for k in r["처음 걸린 것"]:
            hit[k] += 1
        fixes[r["고친 횟수"]] += 1
        audit_bad += bool(a["문제"])
        if not c["labels"]:
            clean += 1; clean_pass += r["고친 횟수"] == 0


def sc(copies, res):
    import ast, re
    out = subprocess.run(["python3", "score.py", copies] + ([res] if res else []), capture_output=True, text=True).stdout.splitlines()
    per = ast.literal_eval(out[1].split(":", 1)[1].strip())
    got = sum(int(v.split("/")[0]) for v in per.values()); tot = sum(int(v.split("/")[1]) for v in per.values())
    return {"잡은 위반": got, "전체 위반": tot, "정상 문안 잘못 건 수": int(re.findall(r"\d+", out[3])[0]), "정상 문안 수": int(re.findall(r"\d+", out[0])[1])}


tests = {}
for name, copies, runs in [("처음 보는 시험 1 (48건)", "data/blind_copies.json", {"규칙만": None, "판정 모델만": "results/v2/blind_model_final.json", "합친 판정": "results/v2/blind_merge_final.json"}),
                           ("처음 보는 시험 2 (24건)", "data/blind2_copies.json", {"합친 판정": "results/v2/blind2_merge_final.json"})]:
    tests[name] = {k: sc(copies, v) for k, v in runs.items()}
ops = {"건수": n, "걸린 항목": [{"코드": k, "항목": ITEMS[k][0], "수": v} for k, v in hit.most_common()], "고친 횟수": dict(fixes),
       "다른 모델 재검토에서 문제": audit_bad, "정상 문안": clean, "정상 문안 수정 없이 통과": clean_pass, "시험": tests}
open("ui/ops-data.js", "w").write("const O=" + json.dumps(ops, ensure_ascii=False) + ";\n")
print(json.dumps(ops, ensure_ascii=False, indent=1)[:2500])
