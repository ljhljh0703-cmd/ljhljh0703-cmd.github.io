# 계산식 검산: 식에 쓴 숫자가 원문이나 질문에 있고, 식을 계산하면 답 값이 나오는지 본다.
import re, ast, operator
from nums import values, match
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def _num(tok):
    v = values(tok)
    return max(v) if v else None

def to_expr(s):
    """'25,000원×3 + 100,000원×2' -> ('25000*3+100000*2', [25000,3,100000,2])"""
    s = s.split("=")[0]
    s = s.replace("×", "*").replace("x", "*").replace("÷", "/").replace("−", "-")
    s = re.sub(r"(\d+)\s*분의\s*(\d+)", r"(\2/\1)", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*퍼센트|(\d+(?:\.\d+)?)\s*%", lambda m: f"({m.group(1) or m.group(2)}/100)", s)
    s = re.sub(r"(?<=\d),(?=\d{3})", "", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*만", lambda m: str(float(m.group(1)) * 10000), s)
    s = re.sub(r"[^\d.+\-*/() ]", " ", s)
    s = re.sub(r"(?<=[\d)])\s+(?=[\d(])", "*", s.strip())  # 띄어 쓴 곱 방지용(거의 안 씀)
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]
    return s, nums

def evaluate(expr):
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant): return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -ev(n.operand)
        raise ValueError("식")
    return ev(ast.parse(expr, mode="eval"))

def check(calc, key_values, source_vals, question):
    """문제 없으면 [] , 있으면 이유 목록"""
    try:
        expr, nums = to_expr(calc)
        got = evaluate(expr)
    except Exception:
        return ["계산식을 읽지 못함"]
    allowed = source_vals | values(question) | {1, 2, 3, 4, 5, 6, 7, 10, 12, 30, 100}
    bad = [n for n in nums if not match(n, allowed)]
    probs = [f"근거 없는 숫자 {n:g}" for n in bad]
    kv = set().union(*[values(k) for k in key_values]) if key_values else set()
    if kv and not match(round(got, 4), kv) and not any(abs(got - k) <= 1 for k in kv):
        probs.append(f"계산 결과 {got:g}가 답 값과 다름")
    return probs
