# C3: 검산기 성능. 검산 통과한 코멘트에 오류를 종류별로 심어 잡는 비율, 정상 바꿔쓰기에서 잘못 막는 비율
import json, re, random
from report import build, write
from checker import check
random.seed(7)
CASES = [('2026Q3', '2025Q3', '2026Q2'), ('2026Q2', '2025Q2', '2026Q1'), ('2026Q1', '2025Q1', '2025Q4')]
def tpl(tab, tgt, yoy, qoq, v):
    T = lambda p, a: f"{tab[(p, a)] / 1e12:.2f}조원"
    C = lambda b, a: tab[('chg', tgt, b, a)]
    w = lambda c: '늘었다' if c > 0 else '줄었다'
    s = [f"{tgt} 연결 매출은 {T(tgt, '매출')}으로 전년 동기 {T(yoy, '매출')} 대비 {abs(C(yoy, '매출')):.1f}% {w(C(yoy, '매출'))}.",
         f"영업이익은 {T(tgt, '영업이익')}으로 전년 동기 대비 {abs(C(yoy, '영업이익')):.1f}% {w(C(yoy, '영업이익'))}.",
         f"지배주주순이익은 {T(tgt, '지배주주순이익')}으로 전분기 {T(qoq, '지배주주순이익')} 대비 {abs(C(qoq, '지배주주순이익')):.1f}% {w(C(qoq, '지배주주순이익'))}.",
         f"지분법손익은 {T(tgt, '지분법손익')}으로 전분기 대비 {abs(C(qoq, '지분법손익')):.1f}% {w(C(qoq, '지분법손익'))}."]
    return ' '.join(s if v == 0 else [s[1], s[0], s[3], s[2]])
texts = []
saved = json.load(open('../data/sk_comment.json'))
tab, src = build(*CASES[0]); texts.append((saved['text'], tab, *CASES[0], len(saved['log'])))
for tgt, yoy, qoq in CASES:
    tab, src = build(tgt, yoy, qoq)
    for v in (0, 1):
        texts.append((tpl(tab, tgt, yoy, qoq, v), tab, tgt, yoy, qoq, 1))
pre = [check(t[0], t[1], t[2], t[3], t[4], extra_allowed={f'{i}' for i in range(1, 10)}) for t in texts]
print('원본 통과', sum(1 for e in pre if not e), '/', len(pre), [e for e in pre if e])
def mutate(t, kind):
    if kind == '숫자':
        ms = list(re.finditer(r'\d+\.\d+(?=\s*(조|%))', t))
        if not ms: return None
        m = random.choice(ms); s = m.group(0); i = random.choice([j for j, ch in enumerate(s) if ch.isdigit()])
        d = str((int(s[i]) + random.randint(1, 8)) % 10)
        return t[:m.start()] + s[:i] + d + s[i + 1:] + t[m.end():]
    if kind == '단위':
        ms = list(re.finditer(r'조원', t))
        if not ms: return None
        m = random.choice(ms); return t[:m.start()] + '억원' + t[m.end():]
    if kind == '방향':
        pairs = [('늘어', '줄어'), ('증가', '감소'), ('감소', '증가'), ('줄어', '늘어'), ('늘었', '줄었'), ('줄었', '늘었')]
        opts = [(a, b) for a, b in pairs if a in t]
        if not opts: return None
        a, b = random.choice(opts); idx = [m.start() for m in re.finditer(a, t)]
        i = random.choice(idx); return t[:i] + b + t[i + len(a):]
    if kind == '기간':
        ms = list(re.finditer(r'(20\d\d)Q([1-4])|(20\d\d)년\s*([1-4])분기', t))
        if not ms: return None
        m = random.choice(ms)
        y = int(m.group(1) or m.group(3)); qn = int(m.group(2) or m.group(4))
        ny = y - 2
        rep = f'{ny}Q{qn}' if m.group(1) else f'{ny}년 {qn}분기'
        return t[:m.start()] + rep + t[m.end():]
res = {k: [0, 0] for k in ['숫자', '단위', '방향', '기간']}
samples = []
for t, tab, tgt, yoy, qoq, _ in texts:
    for kind in res:
        for _ in range(8):
            m = mutate(t, kind)
            if not m or m == t: continue
            e = check(m, tab, tgt, yoy, qoq, extra_allowed={f'{i}' for i in range(1, 10)})
            res[kind][0] += 1; res[kind][1] += bool(e)
            if not e: samples.append({'kind': kind, 'text': m})
# 정상 바꿔쓰기: 숫자는 그대로 두고 문장만 바꿈
fp = [0, 0]
for t, tab, tgt, yoy, qoq, _ in texts:
    for _ in range(3):
        sents = re.split(r'(?<=다\.)\s*|(?<=\])\s+', t); random.shuffle(sents)
        p = ' '.join(x for x in sents if x)
        for a, b in random.sample([('늘었다', '증가했다'), ('줄었다', '감소했다'), ('조원', '조 원'), ('대비', '와 비교해'), ('으로', '로')], 3): p = p.replace(a, b)
        e = check(p, tab, tgt, yoy, qoq, extra_allowed={f'{i}' for i in range(1, 10)})
        fp[0] += 1; fp[1] += bool(e)
        if e: samples.append({'kind': '정상 오탐', 'text': p, 'errors': e})
out = {'기준 코멘트 수': len(texts), '모델 작성': 1, '규칙 틀 작성': len(texts) - 1, '심은 오류': {k: {'심음': v[0], '잡음': v[1], '비율': round(v[1] / v[0] * 100, 1) if v[0] else None} for k, v in res.items()},
       '정상 바꿔쓰기': {'수': fp[0], '잘못 막음': fp[1]}, '놓친 예와 오탐 예': samples[:20]}
json.dump(out, open('../data/eval_checker.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != '놓친 예와 오탐 예'}, ensure_ascii=False))
