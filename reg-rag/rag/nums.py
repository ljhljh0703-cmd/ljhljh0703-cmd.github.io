# 글에서 숫자를 뽑아 비교 가능한 값으로 바꾼다(만원, 분의, million 처리).
import re
NUM = re.compile(r"(\d+(?:\.\d+)?)(\s*(?:만|천|million|thousand))?")
FRAC = re.compile(r"(\d+)\s*분의\s*(\d+)")
SLASH = re.compile(r"(?<![\d.])(\d+)\s*/\s*(\d+)(?![\d.])")

def values(text):
    if not text: return set()
    t = re.sub(r"(?<=\d),(?=\d{3})", "", str(text))
    out = set()
    for m in NUM.finditer(t):
        v = float(m.group(1)); u = (m.group(2) or "").strip()
        v *= {"만": 1e4, "천": 1e3, "million": 1e6, "thousand": 1e3}.get(u, 1)
        out.add(round(v, 4))
    for m in FRAC.finditer(t):
        a, b = int(m.group(1)), int(m.group(2))
        if a: out.add(round(b / a, 4))
    for m in SLASH.finditer(t):
        a, b = int(m.group(1)), int(m.group(2))
        if b: out.add(round(a / b, 4))
    return out

def match(v, s, tol=0.002):
    return any(abs(v - x) <= max(tol, abs(v) * 1e-3) for x in s)
