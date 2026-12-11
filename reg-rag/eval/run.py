# 질문 세트를 단계별로 돌리고 결과를 results/<단계>_<모델>.jsonl에 남긴다.
import json, sys, os, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "rag"))
from answer import run, ix, STEPS
ROOT = pathlib.Path(__file__).resolve().parent.parent
def main(step, model="claude-haiku-5-5", qset="questions", only=None, workers=6):
    Q = json.load(open(ROOT / f"eval/{qset}.json"))
    if only: Q = [x for x in Q if x["id"] in only]
    ix(STEPS[step]["index"])  # 색인을 먼저 올린다
    out = ROOT / "results" / (f"{step}_{model.split('-')[1]}" + ("" if qset == "questions" else "_" + qset.split("_", 1)[1]) + os.environ.get("RUN_TAG", "") + ".jsonl"); out.parent.mkdir(exist_ok=True)
    done = {}
    if out.exists():
        for l in open(out): r = json.loads(l); done[r["id"]] = r
    todo = [x for x in Q if x["id"] not in done]
    def one(x):
        try: r = run(x["q"], step, model)
        except Exception as e: r = {"error": str(e)}
        r["id"] = x["id"]; return r
    with ThreadPoolExecutor(workers) as ex, open(out, "a") as f:
        for r in ex.map(one, todo):
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
    print(step, model, "새로", len(todo))
if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:4]))
