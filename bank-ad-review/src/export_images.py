# 시연 화면의 그림 심의 데이터(ui/image-data.js)와 그림 파일(ui/img)을 만든다
import json, shutil, pathlib
from unittest import mock
from PIL import Image
import image_check
from check_rules import ITEMS
ROOT = pathlib.Path(__file__).resolve().parent
H2 = json.load(open(ROOT / "results/v2/banner_hold2.json"))
P = {p["id"]: p for p in json.load(open(ROOT / "data/case_products.json"))}
PICK = [("G-01", "banners/hold2/b4_000.jpg", None), ("G-02", "banners/hold2/b4_022.jpg", None), ("G-03", "banners/hold2/b4_006.jpg", None), ("G-04", "banners/hold2/b4_021.jpg", None),
        ("G-05", "banners/real/fsc_before.jpg", "R1"), ("G-06", "banners/real/fsc_after.jpg", "R1")]
NAMES = {"B1": ("글자 크기 불균형", "감독규정 제18조"), "B2": ("색 대비 부족", "감독규정 제18조"), "B3": ("읽기 어려운 불이익 글", "감독규정 제18조"), "B4": ("기준 근처, 사람 확인", "감독규정 제18조")}
out = []; (ROOT / "ui/img").mkdir(exist_ok=True)
for gid, f, pid in PICK:
    path = ROOT / f
    if pid is None:
        L = [{k: v for k, v in ln.items() if k != "잰 값"} for ln in H2[path.name]["줄"]]
        with mock.patch.object(image_check, "ask", return_value=L):
            r = image_check.check_image(str(path))
        text_hits = []
    else:
        rr = image_check.review_image(str(path), P[pid]); r = {"줄": rr["줄"], "걸린 것": rr["그림"]}
        text_hits = [dict(h, 항목=ITEMS[h["코드"]][0], 조문=ITEMS[h["코드"]][1]) for h in rr["문안"]]
    im = Image.open(path); dst = "img/" + path.name; shutil.copy(path, ROOT / "ui" / dst)
    lines = [{"글": ln.get("글", ""), "역할": ln.get("역할"), "상자": ln.get("상자"), "잰 값": {k: (float(v) if k == "대비" else v) for k, v in (ln.get("잰 값") or {}).items()} or None} for ln in r["줄"]]
    out.append({"건": gid, "그림": dst, "크기": list(im.size), "출처": "금융위원회 보도자료(2023.9.14) 예시 그림" if pid else "시험 배너", "줄": lines,
                "그림 걸린 것": [dict(h, 항목=NAMES[h["코드"]][0], 조문=NAMES[h["코드"]][1]) for h in r["걸린 것"]], "문안 걸린 것": text_hits})
    print(gid, [h["코드"] for h in r["걸린 것"]], [h["코드"] for h in text_hits])
(ROOT / "ui/image-data.js").write_text("const G=" + json.dumps(out, ensure_ascii=False) + ";\n", encoding="utf-8")
