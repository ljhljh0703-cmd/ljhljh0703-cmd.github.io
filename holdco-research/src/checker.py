# 규칙 검산기 (모델 없음): 숫자, 단위, 증감 방향, 기간을 정본 표와 대조
import re
ACCTS = ['매출', '영업이익', '지배주주순이익', '지분법손익']
def fmt_forms(v):
    f = set()
    for d in (0, 1, 2):
        f.add(f"{round(v / 1e12, d):.{d}f}조"); f.add(f"{round(v / 1e8):,}억".replace('.0', ''))
    f.add(f"{round(v / 1e8):,}억원"); f.add(f"{round(v / 1e8)}억")
    return {x.replace(',', '') for x in f}
def allowed(table):
    '''table: {(period, account): value, ('chg', period, base, account): pct}'''
    a = set()
    for k, v in table.items():
        if k[0] == 'chg':
            for d in (0, 1):
                a.add(f"{abs(round(v, d)):.{d}f}%")
        elif isinstance(v, (int, float)):
            a |= fmt_forms(v)
        else:
            a.add(str(v))
    return a
NUM = re.compile(r'(-?\d[\d,]*\.?\d*)\s*(조원|조|억원|억|%|배|원)')
def numbers_with_unit(text):
    out = []
    for m in NUM.finditer(text):
        n, u = m.group(1).replace(',', ''), m.group(2)
        u = {'조원': '조', '억원': '억'}.get(u, u)
        out.append((n + u, m.start()))
    return out
PERIOD = re.compile(r'(20\d\d)\s*년?\s*([1-4])\s*분기|(20\d\d)Q([1-4])|([1-4])Q(\d\d)')
def check(text, table, target, base_yoy, base_qoq, extra_allowed=()):
    '''문장마다: 숫자가 허용 집합에 있는가, 증감 방향이 계산과 같은가, 기간이 대상 또는 비교 기간인가'''
    errors = []
    al = allowed(table) | set(extra_allowed)
    for n, pos in numbers_with_unit(text):
        if n.lstrip('-') not in al and n not in al:
            errors.append(('숫자', n))
    ok_periods = {target, base_yoy, base_qoq}
    for m in PERIOD.finditer(text):
        p = f"{m.group(1)}Q{m.group(2)}" if m.group(1) else (f"{m.group(3)}Q{m.group(4)}" if m.group(3) else f"20{m.group(6)}Q{m.group(5)}")
        if p not in ok_periods:
            errors.append(('기간', p))
    chg = [(abs(v), v) for k, v in table.items() if k[0] == 'chg']
    UP, DOWN = r'증가|늘|개선|성장|상승|확대', r'감소|줄|악화|하락|축소|부진'
    for m in re.finditer(r'(\d+\.?\d*)\s*%', text):
        x = float(m.group(1)); after = text[m.end():m.end() + 14]
        # 바로 뒤가 또 다른 숫자면 그 숫자의 방향 단어를 함께 씀(「38.4%, 609.3% 늘어」)
        dw = re.search(f'({UP})|({DOWN})', after)
        if not dw: continue
        cands = [v for a, v in chg if abs(round(a, 1) - x) < 0.051 or abs(round(a) - x) < 0.51]
        if not cands: continue
        up = bool(dw.group(1))
        if all((v > 0) != up for v in cands):
            errors.append(('방향', f'{x}%'))
    for sent in re.split(r'(?<=[.다])\s+', text):
        for acc in ACCTS:
            if acc not in sent: continue
            for base, word in ((base_yoy, '전년'), (base_qoq, '전분기')):
                if word not in sent: continue
                ch = table.get(('chg', target, base, acc))
                if ch is None: continue
                up = re.search(r'증가|늘|개선|성장|상승|확대', sent); down = re.search(r'감소|줄|악화|하락|축소|부진', sent)
                if (ch > 0 and down and not up) or (ch < 0 and up and not down):
                    errors.append(('방향', f'{acc} {word}'))
    # 부호로 쓴 증감(+38.4%)도 계산 부호와 대조
    for m in re.finditer(r'([+-−])\s*(\d+\.?\d*)\s*%', text):
        x = float(m.group(2)); up = m.group(1) == '+'
        cands = [v for a, v in chg if abs(round(a, 1) - x) < 0.051]
        if cands and all((v > 0) != up for v in cands):
            errors.append(('방향', m.group(0)))
    # 표에 없는 해석과 평가: 숫자 검산이 못 잡으므로 표현으로 막음
    for w in re.findall(r'큰 폭|크게|대폭|급증|급감|증가세|감소세|호조|견인|기여|덕분|때문|영향|힘입|우려|기대|긍정|부정적|눈에 띄', text):
        errors.append(('표현', w))
    return errors
