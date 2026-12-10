# 판단 기준 문장을 뺀 채로 코드 밖 장애 20건을 돌려, 그 문장이 없으면 몇 건을 잘못 고치는지 잰다
import os, json, sys, pathlib
os.environ["MEDIC_NO_RULE"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import run_eval, hard
from concurrent.futures import ThreadPoolExecutor
run_eval.OUT = run_eval.ROOT / "results" / "no_rule"
cases = [c for c in json.loads(hard.HARD.read_text()) if c["kind"] != "묻힌 버그"]
jobs = [(a, c) for a in run_eval.ARMS for c in cases]
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(lambda j: (j[0], j[1]["kind"], run_eval.one_hard(*j)), jobs))
summ = {}
for a, k, r in res:
    s = summ.setdefault(a, {}).setdefault(k, {"n": 0, "맞는 조치": 0, "잘못 고침": 0})
    s["n"] += 1
    if "error" in r:
        continue
    s["맞는 조치"] += r["correct"]; s["잘못 고침"] += r["wrong_edit"]
(run_eval.OUT / "summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1))
print(json.dumps(summ, ensure_ascii=False, indent=1))
