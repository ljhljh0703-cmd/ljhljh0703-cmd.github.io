# 규정 원문(법령 API 응답)을 버전별 조문, 별표 단위와 고정 길이 조각으로 바꾼다.
import json, re, glob, pathlib
from collections import defaultdict
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
NAMES = {"009402": "공무원 여비 규정", "002643": "국가공무원 복무규정", "002303": "공무원수당 등에 관한 규정"}
SHORT = {"009402": "여비", "002643": "복무", "002303": "수당"}
FAR = "99991231"

def _l(v): return v if isinstance(v, list) else ([v] if v else [])
CLEAN = re.compile(r"<img[^>]*>|</img>|<(개정|신설|전문개정|본조신설)[^>]*>|\[(전문개정|본조신설)[^\]]*\]")

def clean(t): return CLEAN.sub("", t).rstrip()

def versions(lid):
    """같은 시행일에 여러 판이 있으면 나중 공포본을 쓴다. 반환: [(시행일, 파일)] 오름차순"""
    idx = json.load(open(RAW / "index.json"))
    by = {}
    for r in idx:
        if r["법령ID"] != lid: continue
        k = r["시행일자"]
        if k not in by or r["공포일자"] > by[k]["공포일자"]: by[k] = r
    return [(k, RAW / by[k]["file"]) for k in sorted(by)]

IMG = re.compile(r'<img[^>]*flSeq=(\d+)[^>]*>')
_IMGMAP = None
def img_map():
    """조문 속 그림(표) 번호 -> 그 그림을 글로 옮긴 표. 어느 판에서든 글이 있으면 쓴다."""
    global _IMGMAP
    if _IMGMAP is None:
        _IMGMAP = {}
        for f in glob.glob(str(RAW / "*" / "*.json")):
            s = json.load(open(f))
            for m in re.finditer(r'<img[^>]*flSeq=(\d+)[^>]*>(.*?)</img>', _flat(s), re.S):
                body = m.group(2).strip()
                if body and len(body) > 20: _IMGMAP.setdefault(m.group(1), body)
    return _IMGMAP

def _flat(d):
    out = []
    def walk(v):
        if isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, list): [walk(x) for x in v]
        elif isinstance(v, str): out.append(v)
    walk(d); return "\n".join(out)

def fill_images(t):
    """글 없이 그림만 실린 표를 다른 판의 같은 그림 글로 채운다"""
    mp = img_map()
    def rep(m):
        rest = t[m.end():m.end() + 40]
        if "┌" in rest or "</img>" in rest[:5]: return m.group(0)
        body = mp.get(m.group(1))
        return m.group(0) + ("\n" + body + "\n" if body else "")
    return IMG.sub(rep, t)

def parse(f, fill=True):
    d = json.load(open(f))["법령"]
    units = []  # (unit_id, title, text)
    for x in _l(d["조문"]["조문단위"]):
        if x.get("조문여부") != "조문": continue
        uid = "제" + x["조문번호"] + "조" + (("의" + x["조문가지번호"]) if x.get("조문가지번호") else "")
        parts = [x["조문내용"]]
        for h in _l(x.get("항")):
            hv = h.get("항내용", "")
            if isinstance(hv, list): hv = " ".join(map(str, hv))
            if hv: parts.append(hv)
            for o in _l(h.get("호")):
                parts.append(str(o.get("호내용", "")))
                for m in _l(o.get("목")):
                    mv = m.get("목내용", "")
                    if isinstance(mv, list): mv = "\n".join(map(str, mv))
                    parts.append(str(mv))
        raw = "\n".join(parts)
        units.append((uid, x.get("조문제목", ""), clean(fill_images(raw) if fill else raw)))
    for x in _l(d.get("별표", {}).get("별표단위")):
        c = x.get("별표내용") or [[]]
        num = int(x["별표키"][:4]); br = int(x["별표키"][4:6])
        uid = f"별표 {num}" + (f"의{br}" if br else "")
        units.append((uid, x["별표제목문자열"], clean("\n".join(l.rstrip() for l in c[0]))))
    return units

def unit_history(fill=True):
    """법령별, 단위별로 문구가 같은 구간을 묶는다. 반환: 행 목록 {lid, unit, title, text, start, end}"""
    rows = []
    for lid in NAMES:
        vs = versions(lid)
        cur = {}  # uid -> row
        for i, (eff, f) in enumerate(vs):
            seen = set()
            for uid, title, text in parse(f, fill):
                seen.add(uid)
                r = cur.get(uid)
                if r and r["text"] == text: continue
                if r: r["end"] = eff
                if text.strip() in ("", "삭제") or title.startswith("삭제"):
                    cur.pop(uid, None); continue
                r = {"lid": lid, "unit": uid, "title": title, "text": text, "start": eff, "end": FAR}
                rows.append(r); cur[uid] = r
            for uid in list(cur):
                if uid not in seen: cur[uid]["end"] = eff; cur.pop(uid)
    return rows

def version_texts():
    """기준선용: 판마다 전체 본문 한 덩어리"""
    out = []
    for lid in NAMES:
        for eff, f in versions(lid):
            body = "\n\n".join(f"{u} {t}\n{x}" for u, t, x in parse(f, fill=False))
            out.append({"lid": lid, "eff": eff, "text": body})
    return out
