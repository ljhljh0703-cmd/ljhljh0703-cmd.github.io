# 두 가지 조각 내기: 기준선(고정 길이)과 구조 조각(조문, 항, 표 행 묶음).
import re
from corpus import NAMES, unit_history, version_texts

def fixed_chunks(size=800, overlap=100):
    out = []
    for v in version_texts():
        t = v["text"]; i = 0
        while i < len(t):
            out.append({"id": f"B{len(out)}", "lid": v["lid"], "text": f"[{NAMES[v['lid']]}]\n" + t[i:i + size],
                        "unit": None, "start": None, "end": None})
            i += size - overlap
    return out

SEP = re.compile(r"^\s*[├┠┝┣┢╟]")  # 표 가로줄
PARA = re.compile(r"^(?:[①-⑳]|<\d+>)")

def _split_table(text, limit):
    lines = text.split("\n")
    # 머리: 첫 가로줄(머리행 아래)까지
    seps = [i for i, l in enumerate(lines) if SEP.match(l)]
    if not seps: return _split_lines(lines, limit, [])
    head = lines[:seps[0] + 1]
    rows, cur = [], []
    for l in lines[seps[0] + 1:]:
        if SEP.match(l) and cur:  # 가로줄은 다음 행 앞에 붙여 둔다(합친 칸 정보 보존)
            rows.append(cur); cur = []
        cur.append(l)
    if cur: rows.append(cur)
    rows2 = []
    for r in rows:  # 행 하나가 너무 길면 줄 단위로 나눈다
        while sum(len(x) for x in r) > limit:
            acc, n = 0, 0
            while n < len(r) and acc + len(r[n]) <= limit: acc += len(r[n]); n += 1
            n = max(n, 1); rows2.append(r[:n]); r = r[n:]
        if r: rows2.append(r)
    rows = rows2
    out, buf = [], []
    for r in rows:
        if buf and sum(len(x) for x in buf) + sum(len(x) for x in r) > limit:
            out.append("\n".join(head + buf)); buf = []
        buf += r
    if buf: out.append("\n".join(head + buf))
    return out

def _split_lines(lines, limit, head):
    out, buf = [], []
    for l in lines:
        if buf and sum(len(x) for x in buf) + len(l) > limit and PARA.match(l):
            out.append("\n".join(head + buf)); buf = []
        buf.append(l)
    if buf: out.append("\n".join(head + buf))
    # 항 구분이 없어 여전히 긴 조각은 줄 단위로 자른다
    res = []
    for c in out:
        while len(c) > limit * 2:
            cut = c.rfind("\n", 0, limit * 2)
            cut = cut if cut > 0 else limit * 2
            res.append(c[:cut]); c = "\n".join(head) + "\n" + c[cut:].lstrip("\n")
        res.append(c)
    return res

TOP = re.compile(r"^\s*[┌┏┍]")
BOT = re.compile(r"^\s*[└┗┕]")

def segments(text):
    """글 덩어리와 표 덩어리를 나눈다. 표는 위 테두리부터 아래 테두리까지."""
    segs, cur, in_t = [], [], False
    for l in text.split("\n"):
        if not in_t and TOP.match(l):
            if cur: segs.append(("text", cur)); cur = []
            in_t = True
        cur.append(l)
        if in_t and BOT.match(l):
            segs.append(("table", cur)); cur = []; in_t = False
    if cur: segs.append(("table" if in_t else "text", cur))
    return segs

def split_unit(text, limit):
    """표는 통째로 두고, 한 표가 너무 길 때만 그 표의 머리행을 붙여 행 묶음으로 자른다."""
    pieces = []
    segs = segments(text); lead = []
    for i, (kind, lines) in enumerate(segs):
        if kind == "text" and i + 1 < len(segs) and segs[i + 1][0] == "table" and len("\n".join(lines)) < 400:
            lead = lines; continue  # 표 바로 앞 짧은 제목은 표에 붙인다
        if kind == "table": lines = lead + lines; lead = []
        body = "\n".join(lines)
        if kind == "table" and len(body) > limit * 2.5:
            pieces += _split_table(body, int(limit * 2))
        elif kind == "text" and len(body) > limit:
            pieces += _split_lines(lines, limit, [])
        else:
            pieces.append(body)
    out, buf = [], ""
    for p in pieces:  # 작은 조각은 한도 안에서 이어 붙인다
        if buf and len(buf) + len(p) > limit: out.append(buf); buf = ""
        buf = (buf + "\n" + p) if buf else p
    if buf: out.append(buf)
    return out

def fmt_date(d): return f"{d[:4]}.{int(d[4:6])}.{int(d[6:])}"

def struct_chunks(limit=1200, with_dates=False):
    out = []
    for r in unit_history():
        name = NAMES[r["lid"]]
        pieces = split_unit(r["text"], limit) if len(r["text"]) > limit else [r["text"]]
        for k, p in enumerate(pieces):
            hdr = f"[{name} {r['unit']}({r['title']})]"
            if with_dates:
                hdr += f" 시행 {fmt_date(r['start'])}부터" + ("" if r["end"] == "99991231" else f" {fmt_date(r['end'])} 전까지")
            if k: hdr += f" (이어짐 {k + 1})"
            out.append({"id": f"S{len(out)}", "lid": r["lid"], "unit": r["unit"], "title": r["title"],
                        "start": r["start"], "end": r["end"], "text": hdr + "\n" + p})
    return out
