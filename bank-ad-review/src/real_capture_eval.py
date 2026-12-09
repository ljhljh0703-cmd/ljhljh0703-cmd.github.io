# 실제 은행 화면 캡처로 그림 판정을 잰다. 정답 = 화면 코드에 적힌 글자 크기와 글자색, 글자를 지운 캡처에서 잰 배경색
import json, sys, os, difflib
import numpy as np
from PIL import Image
import image_check as ic

CACHE = "results/real_capture_lines.json"


def items():
    out = []
    for m in json.load(open("banners/real/hana/hana_meta.json")):
        out.append({"id": f"hana{m['k']}", "file": f"banners/real/hana/hana{m['k']}.jpg", "sc": m["sc"], "lines": m["lines"]})
    for m in json.load(open("banners/real/toss/toss_meta.json")):
        out.append({"id": m["name"], "file": f"banners/real/toss/{m['name']}.jpg", "sc": m["sc"], "lines": m["lines"]})
    return out


def rgb(s):
    return [int(v) for v in s[s.index("(") + 1:s.index(")")].split(",")[:3]]


def read_all(ids):
    c = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    for it in items():
        if it["id"] in ids and it["id"] not in c:
            c[it["id"]] = ic.ask(it["file"])
            json.dump(c, open(CACHE, "w"), ensure_ascii=False, indent=1)
    return c


def iou(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0
    i = (x1 - x0) * (y1 - y0)
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


def evaluate(c):
    rows, screens = [], []
    for it in items():
        sc = it["sc"]; arr = np.array(Image.open(it["file"]).convert("RGB"))
        seen, truth = set(), []
        for l in it["lines"]:
            key = (round(l["x"]), round(l["y"]))
            if key in seen:
                continue
            seen.add(key)
            truth.append(dict(l, box=[l["x"] * sc, l["y"] * sc, (l["x"] + l["w"]) * sc, (l["y"] + l["h"]) * sc]))
        big = max(t["fs"] for t in truth)
        for t in truth:
            t["코드상자"] = ic.measure(arr, t["box"])
        topc = max((t["코드상자"] or {}).get("높이", 0) for t in truth if t["fs"] == big)
        model = [l for l in c.get(it["id"], []) if l.get("상자")]
        for l in model:
            l["잰"] = ic.measure(arr, l["상자"])
        mtop = max([l["잰"]["높이"] for l in model if l["잰"]] or [0])
        used = set()
        for t in truth:
            cand = sorted(((iou(t["box"], l["상자"]), i) for i, l in enumerate(model)), reverse=True)
            best = model[cand[0][1]] if cand and cand[0][0] >= 0.3 else None
            if not best:  # 상자가 어긋나면 글로 맞춘다(같은 줄 높이 안에 있을 때만)
                for i, l in enumerate(model):
                    s = difflib.SequenceMatcher(None, "".join(t["t"].split())[:30], "".join(l.get("글", "").split())[:30]).ratio()
                    if s >= 0.7 and abs((l["상자"][1] + l["상자"][3]) / 2 - (t["box"][1] + t["box"][3]) / 2) < (t["box"][3] - t["box"][1]):
                        best = l; break
            if best:
                used.add(id(best))
            mm = best["잰"] if best else None
            rows.append({"화면": it["id"], "글": t["t"][:40], "글자크기": t["fs"], "가장 큰 글자": big, "정답비율": round(t["fs"] / big, 3),
                         "정답대비": round(ic.contrast(rgb(t["col"]), t["bg"]), 2),
                         "코드상자비율": round(t["코드상자"]["높이"] / topc, 3) if t["코드상자"] and topc else None,
                         "코드상자대비": t["코드상자"]["대비"] if t["코드상자"] else None,
                         "읽음": bool(best), "모델비율": round(mm["높이"] / mtop, 3) if mm and mtop else None,
                         "모델대비": mm["대비"] if mm else None, "모델역할": best.get("역할") if best else None})
        screens.append({"화면": it["id"], "정답 줄": len(truth), "모델 줄": len(model), "코드에 없는 글": [l.get("글", "")[:30] for l in model if id(l) not in used]})
    return rows, screens


if __name__ == "__main__":
    if sys.argv[1] == "read":
        read_all(sys.argv[2:])
    else:
        rows, screens = evaluate(json.load(open(CACHE)))
        json.dump({"줄": rows, "화면": screens}, open("results/real_capture_eval.json", "w"), ensure_ascii=False, indent=1)
        for s in screens:
            print(json.dumps(s, ensure_ascii=False))
