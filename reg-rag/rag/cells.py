# 상자 문자로 그린 표를 줄과 칸으로 풀고, 답이 말한 줄과 칸에 그 값이 실제로 있는지 본다.
import re, unicodedata
from nums import values, match

VERT = set("│┃║")
HORZ = set("─━═")
BOX = set("│┃║─━═┌┐└┘├┤┬┴┼┏┓┗┛┣┫┳┻╋┠┨┯┷┿╂┝┥┰┸╀╁╃╄╅╆╇╈╉╊╟╢╤╧╪╫╒╓╕╖╘╙╛╜╞╡╥╨")

def w(ch):
    return 2 if unicodedata.east_asian_width(ch) in "WFA" else 1

def placed(line):
    """줄의 글자마다 화면상 시작 위치를 붙인다."""
    out, x = [], 0
    for ch in line:
        out.append((x, ch)); x += w(ch)
    return out

def norm(s):
    s = re.sub(r"[\s·,.\(\)「」『』:;]", "", s or "")
    return s.replace("등급", "")

def near(tok, text):
    """tok이 text에 그대로 있거나, 글자 순서대로 짧은 거리 안에 흩어져 있으면 참(표 칸 줄바꿈 대비)."""
    if tok in text: return True
    if len(tok) < 3: return False
    for s in range(len(text)):
        if text[s] != tok[0]: continue
        k, e = 0, s
        while e < len(text) and e - s < 3 * len(tok) and k < len(tok):
            if text[e] == tok[k]: k += 1
            e += 1
        if k == len(tok): return True
    return False

def tables(text):
    """글 속 상자 표를 찾아 [{rows: 줄 목록(칸 글자 목록), blocks: 칸별 묶음, head: 칸별 머리말}]로 돌려준다."""
    lines = text.split("\n")
    out, cur = [], []
    for ln in lines + [""]:
        s = ln.strip()
        if s and s[0] in BOX: cur.append(ln.rstrip())
        else:
            if len(cur) >= 3: out.append(parse(cur))
            cur = []
    return [t for t in out if t]

def parse(lines):
    P = [placed(l) for l in lines]
    if not any(any(ch in VERT for _, ch in p) for p in P): return None
    xs = sorted({x for p in P for x, ch in p if ch in VERT or ch in "┼┿╂╋┬┴┯┷├┤┠┨┝┥┌┐└┘┏┓┗┛"})
    bounds = []
    for x in xs:
        if not bounds or x - bounds[-1] > 2: bounds.append(x)
    if len(bounds) < 2: return None
    ncol = len(bounds) - 1
    JUNC = VERT | set("┼┿╂╋┬┴┯┷├┤┠┨┝┥┌┐└┘┏┓┗┛")
    def segs(p):
        # 이 줄에 세로선이 없는 경계는 건너뛴다. 아래 줄에서만 나뉘는 칸 위로 글이 이어질 때 왼쪽 칸에 붙인다
        here = {x for x, ch in p if ch in JUNC}
        live = [j for j in range(ncol) if j == 0 or any(abs(bounds[j] - x) <= 2 for x in here)]
        c = [""] * ncol
        for x, ch in p:
            for j in range(ncol):
                if bounds[j] <= x < bounds[j + 1]:
                    k = max(l for l in live if l <= j); c[k] += ch; break
        return c
    rows, cuts = {}, {}
    for i, p in enumerate(P):
        sg = segs(p)
        cuts[i] = [any(ch in HORZ for ch in s) for s in sg]
        rows[i] = ["" if cuts[i][j] else "".join(ch for ch in sg[j] if ch not in BOX) for j in range(ncol)]
    blocks = [[] for _ in range(ncol)]
    openb = [None] * ncol
    head_end = None
    for i in range(len(P)):
        if head_end is None and sum(cuts[i]) >= ncol - 1 and any(b is not None and b[2].strip() for b in openb): head_end = i
        for j in range(ncol):
            if cuts[i][j]:
                if openb[j] is not None: blocks[j].append(openb[j]); openb[j] = None
                continue
            if not rows[i][j].strip() and openb[j] is None: continue
            if openb[j] is None: openb[j] = [i, i, ""]
            openb[j][1] = i; openb[j][2] += rows[i][j].strip()
    for j in range(ncol):
        if openb[j] is not None: blocks[j].append(openb[j])
    head_end = head_end or 0
    head = ["".join(b[2] for b in blocks[j] if b[0] < head_end) for j in range(ncol)]
    # 머리말이 여러 칸에 걸치면 비어 있는 아래 칸이 왼쪽 머리말을 물려받는다
    for j in range(1, ncol):
        if not head[j]: head[j] = head[j - 1]
    data = [i for i in range(len(P)) if any(r.strip() for r in rows[i])]
    return {"data": data, "cells": rows, "blocks": blocks, "head": head, "head_end": head_end, "ncol": ncol}

def where(t, v):
    """값 v가 들어 있는 (줄, 칸) 목록. 머리말 줄은 뺀다."""
    out = []
    for i in t["data"]:
        if i < t["head_end"]: continue
        for j, s in enumerate(t["cells"][i]):
            if match(v, values(s)): out.append((i, j))
    return out

def context(t, i, j):
    """(i, j) 칸이 놓인 줄을 가리키는 글. 값 칸이 여러 줄을 합친 칸이면 그 줄들을 모두 본다."""
    r0, r1 = i, i
    for b in t["blocks"][j]:
        if b[0] <= i <= b[1]:
            if any(not t["cells"][m][j].strip() for m in range(b[0], b[1] + 1)): r0, r1 = b[0], b[1]
            break
    parts, seen = [], set()
    for k in range(t["ncol"]):
        if k == j: continue
        for l in range(r0, r1 + 1):
            for n, b in enumerate(t["blocks"][k]):
                if b[0] <= l <= b[1]:
                    texts = [t["cells"][m][k].strip() for m in range(b[0], b[1] + 1)]
                    # 맨 앞 칸이나 빈 줄이 섞인 칸(합친 칸)은 묶음 전체, 나머지는 그 줄만
                    merged = len(texts) > 1 and (k == 0 or any(x == "" for x in texts))
                    key = (k, n) if merged else (k, n, l)
                    if key not in seen:
                        seen.add(key); parts.append(b[2] if merged else t["cells"][l][k].strip())
                    break
    return "".join(parts)

def table_values(chunks):
    """조각들의 표 칸에서 나온 숫자 전부."""
    vs = set()
    for c in chunks:
        for t in tables(c["text"]):
            for i in t["data"]:
                if i < t["head_end"]: continue
                for s in t["cells"][i]: vs |= values(s)
    return vs

def check(out, chunks):
    """cells에 적힌 (값, 줄, 칸)이 표에 그대로 있는지 본다. 문제 목록을 돌려준다."""
    tabs = [t for c in chunks for t in tables(c["text"])]
    if not tabs: return []
    probs = []
    given = out.get("cells") or []
    tv = table_values(chunks)
    plain = set().union(set(), *[values("\n".join(l for l in c["text"].split("\n") if not (l.strip() and l.strip()[0] in BOX))) for c in chunks])
    # 표에서만 나오는 값(조문 글에는 없는 값)인데 칸 정보가 없으면 문제로 본다
    for kv in out.get("key_values") or []:
        for v in values(kv):
            in_table = match(v, tv) and not match(v, plain)
            told = any(match(v, values(str(c.get("value", "")))) for c in given)
            if in_table and not told and not (out.get("calculation") or "").strip():
                probs.append(f"{kv}: 표에서 읽은 값이면 cells에 줄과 칸을 적어야 한다")
    for c in given:
        vs = values(str(c.get("value", "")))
        if not vs: continue
        v = next(iter(vs))
        rows = [tok for r in (c.get("row") or []) for tok in (norm(x) for x in str(r).split()) if tok]
        col = norm(c.get("col"))
        hits = [(t, i, j) for t in tabs for i, j in where(t, v)]
        if not hits: continue   # 표 밖(조문) 값은 숫자 대조에 맡긴다
        ok = False
        for t, i, j in hits:
            ctxn = norm(context(t, i, j)); hd = norm(t["head"][j])
            if all(near(r, ctxn) for r in rows) and (not col or col in hd or (hd and hd in col)):
                ok = True; break
        if not ok:
            t, i, j = hits[0]
            probs.append(f"{c.get('value')}: 표에서 이 값은 '{context(t, i, j)[:60]}' 줄의 '{t['head'][j]}' 칸에 있다. 적은 줄 {c.get('row')}, 칸 '{c.get('col')}'과 맞지 않는다")
    return probs

REF = re.compile(r"(별표\s*\d+(?:의\d+)?|제\s*\d+\s*(?:조(?:의\s*\d+)?|항|호|목)|\d+\.\s)")
def shape(out, question):
    """핵심 값에 묻는 값이 들어 있는지 본다. 조문 번호나 질문에 이미 있는 숫자만 있으면 문제로 본다."""
    if not re.search(r"몇|얼마|며칠|how many|how much|what percent", question or "", re.I): return []   # 수량을 묻는 질문만
    kvs = [str(k) for k in (out.get("key_values") or [])]
    if not kvs: return ["핵심 값이 비어 있다"]
    qd = re.sub(r"\d{4}\s*년(\s*\d{1,2}\s*월)?(\s*\d{1,2}\s*일)?|(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}|(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}", " ", question or "")
    qv = values(qd)   # 질문 속 날짜는 빼고 본다
    for k in kvs:
        rest = REF.sub(" ", k)
        if any(not match(v, qv) for v in values(rest)): return []
    calc = out.get("calculation") or ""
    if re.search(r"\d", calc) and re.search(r"[×x*+\-÷/]", calc): return []   # 숫자가 든 계산식이 있을 때만 계산 결과로 본다
    return [f"핵심 값 {kvs}에 질문이 묻는 값이 없다. 조문 번호나 칸 이름이 아닌 값(일수, 금액, 비율)을 원문 표기로 넣어라"]
