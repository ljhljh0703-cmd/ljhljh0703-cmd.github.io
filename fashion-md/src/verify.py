# 기획안의 숫자가 실제로 조회한 값에서 나왔는지 대조한다. 모델 없이 규칙으로만 판정한다
import math

OTHER = "기타"


def parse_ref(ref):
    try:
        q, row, col = str(ref).split(":", 2)
        return int(q.lstrip("Qq")), int(row), col
    except Exception:
        return None


def lookup(evidence, ref):
    p = parse_ref(ref)
    if not p:
        return None, "근거 표기 형식 오류"
    q, row, col = p
    e = evidence.get(q)
    if e is None:
        return None, f"Q{q} 조회 기록 없음"
    if not (0 <= row < len(e["rows"])):
        return None, f"Q{q} {row}번째 줄 없음"
    r = e["rows"][row]
    if col not in r:
        return None, f"Q{q} 열 '{col}' 없음"
    return r, None


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def same(a, b):
    if _num(a) and _num(b):
        if b == 0:
            return abs(a) < 1e-9
        return abs(a - b) <= max(abs(b) * 0.005, 0.0006)
    return str(a).strip() == str(b).strip()


NUM = __import__("re").compile(r"(?<![\d.])-?\d[\d,]*(?:\.\d+)?(?![\d.,]|\s*(?:월|일|년|분기|개월|번째|위))")  # 달, 날짜, 순위는 근거 값이 아니다


def says_matches(says, value):
    """설명 문장에 숫자가 있으면 그중 하나는 근거 값과 맞아야 한다(백분율, 천 단위 쉼표 허용)"""
    if not isinstance(says, str) or not _num(value):
        return True
    nums = []
    for m in NUM.findall(says):
        try:
            nums.append(float(m.replace(",", "")))
        except ValueError:
            pass
    nums = [n for n in nums if not (1900 <= n <= 2100 and float(n).is_integer())]  # 연도는 뺀다
    if not nums:
        return True
    cands = [value, value * 100, round(value, 2), round(value, 1), round(value * 100, 1), round(value * 100)]
    return any(any(abs(n - c) <= max(abs(c) * 0.006, 0.006) for c in cands) for n in nums)


def row_mentions(row, name):
    return any(isinstance(v, str) and v == name for v in row.values())


def verify(plan, evidence, types, lesson_ids=()):
    """품목마다 근거 대조. 돌려주는 것: 통과 여부, 품목별 문제, 근거 유효율, 계산된 수량"""
    items = {it.get("type"): it for it in plan.get("items", [])}
    problems, facts_ok, facts_all, resolved = {}, 0, 0, {}
    for t in types:
        it, pr = items.get(t), []
        if it is None:
            problems[t] = ["품목 누락"]
            continue
        nums = {}
        for key in ("units", "styles"):
            spec = it.get(key) or {}
            r, err = lookup(evidence, spec.get("basis"))
            if err:
                pr.append(f"{key} 기준값: {err}")
                continue
            col = parse_ref(spec["basis"])[2]
            base, f = r[col], spec.get("factor")
            if not _num(base):
                pr.append(f"{key} 기준값이 숫자가 아님")
                continue
            if not row_mentions(r, t):
                pr.append(f"{key} 기준값이 다른 품목 줄에서 옴")
            if not _num(f) or not (0.3 <= f <= 3.0):
                pr.append(f"{key} 조정 배율 {f} 범위 밖(0.3~3)")
                f = 1.0
            nums[key] = round(base * f)
        for key, label in (("colour_mix", "색"), ("material_mix", "소재")):
            mix = it.get(key) or {}
            vals = [v for v in mix.values() if _num(v)]
            if not vals or any(v < 0 for v in vals):
                pr.append(f"{label} 비중 비었거나 음수")
            elif abs(sum(vals) - 1) > 0.02:
                pr.append(f"{label} 비중 합 {sum(vals):.3f}(1이어야 함)")
        for fct in it.get("facts", []):
            facts_all += 1
            r, err = lookup(evidence, fct.get("ref"))
            if err:
                pr.append(f"근거 {fct.get('ref')}: {err}")
                continue
            col = parse_ref(fct["ref"])[2]
            if not same(fct.get("value"), r[col]):
                pr.append(f"근거 {fct['ref']}: 적은 값 {fct.get('value')} ≠ 조회 값 {r[col]}")
                continue
            if not says_matches(fct.get("says"), r[col]):
                pr.append(f"근거 {fct['ref']}: 설명 속 숫자가 근거 값 {r[col]}과 다름")
                continue
            facts_ok += 1
        if len(it.get("facts", [])) < 2:
            pr.append("근거 2개 미만")
        for lid in it.get("lessons_used", []):
            if lid not in lesson_ids:
                pr.append(f"없는 교훈 {lid}")
        if pr:
            problems[t] = pr
        resolved[t] = nums
    extra = [t for t in items if t not in types]
    if extra:
        problems["(목록 밖)"] = [f"없는 품목 {', '.join(map(str, extra))}"]
    return {"통과": not problems, "문제": problems, "근거 유효": facts_ok, "근거 전체": facts_all,
            "근거 유효율": round(facts_ok / facts_all, 4) if facts_all else 0.0, "수량": resolved}


def to_scorable(plan, report):
    """채점기가 읽는 꼴로 바꾼다. 계산이 안 된 칸은 비워 둔다"""
    out = {}
    for it in plan.get("items", []):
        t = it.get("type")
        n = report["수량"].get(t, {})
        if "units" not in n or "styles" not in n:
            continue
        out[t] = {"units": n["units"], "styles": n["styles"],
                  "colour": {k: v for k, v in (it.get("colour_mix") or {}).items() if _num(v)},
                  "material": {k: v for k, v in (it.get("material_mix") or {}).items() if _num(v)}}
    return out
