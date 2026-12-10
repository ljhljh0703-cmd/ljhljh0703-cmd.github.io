# 시연 화면(index.html) 한 장을 결과 파일에서 만드는 스크립트
import json, html, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "page"
OUT.mkdir(exist_ok=True)

demo = json.load(open(ROOT / "results/demo_examples.json"))
summary = json.load(open(ROOT / "reviews/summary.json"))
ideas = json.load(open(ROOT / "reviews/ideas.json"))
codebook = json.load(open(ROOT / "reviews/codebook.json"))

def nodot(x):
    if isinstance(x, str): return x.replace("·", ", ")
    if isinstance(x, list): return [nodot(v) for v in x]
    if isinstance(x, dict): return {k: nodot(v) for k, v in x.items()}
    return x

data = {"items": demo["items"], "examples": demo["examples"],
        "summary": summary, "ideas": ideas, "codebook": codebook}
ko = json.load(open(ROOT / "items_ko.json"))
for n, m in ko.items():
    for c, name in m.items():
        if c in data["items"].get(n, {}): data["items"][n][c] = [name, data["items"][n][c][1]]
for n in data["items"]: data["items"][n]["CHECK"] = ["실증 자료가 있어야 허용되는 효능 주장", "광고주 실증 자료 확인"]
data = nodot(data)

tpl = (ROOT / "page_template.html").read_text()
page = tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False))
(OUT / "index.html").write_text(page)
print("ok", len(page))
