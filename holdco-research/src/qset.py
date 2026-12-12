# 시험 문제 만들기 (모델 없음, 사실 추출과 독립): 리포트 원문에서 정해진 문장 꼴을 정규식으로 캐서 정답을 만든다
import json, re, random
from collections import defaultdict
random.seed(11)
C = json.load(open('../data/chunks.json'))
R = {r['id']: r for r in json.load(open('../data/reports.json'))}
HOLD = ['현대지에프홀딩스', 'SK스퀘어', '삼성물산', '롯데지주', '한화', 'LS', 'CJ', 'LG', 'SK']
PAT = [('NAV 대비 할인율', re.compile(r'NAV\s*대비\s*할인율(?:은|이|는)?\s*(-?\s?\d{1,2}\.\d)\s*%')),
       ('목표주가', re.compile(r'목표주가\s*[:：]\s*([\d,]{6,})\s*원')),
       ('투자의견', re.compile(r'투자의견\s*(매수|중립|매도)'))]
truth = defaultdict(set)   # (entity, metric, report_date) -> values
where = defaultdict(set)
LIMIT = '2025-10-01'       # 구조화 범위(사실 추출이 끝난 기간)
for c in C:
    if c['date'] < LIMIT: continue
    for line in c['text'].splitlines():
        for met, p in PAT:
            for m in p.finditer(line):
                if c['kind'] == 'company':
                    ent = c['item']
                    named = [h for h in HOLD if h in line.replace(' ', '')]
                    if named and ent not in named: continue
                elif '합산' in line:
                    ent = '9개사 합산'
                else:
                    continue
                if met != 'NAV 대비 할인율' and c['page'] > 2: continue   # 목표주가, 의견은 1~2쪽 본문만 (뒤쪽 변동 표 제외)
                if re.match(r'\s*(%|원)?\s*에서', line[m.end():]): continue   # 「A에서 B로」의 A는 바뀌기 전 값
                v = m.group(1).replace(',', '').replace(' ', '')
                truth[(ent, met, c['date'])].add(v); where[(ent, met, c['date'])].add(f"{c['title']} {c['page']}쪽")
Q = []
TPL_POINT = ['{d} SK증권 리포트에서 {e}의 {m}은?', '{d}자 SK증권 자료 기준 {e} {m} 알려줘', 'SK증권이 {d}에 낸 리포트의 {e} {m}는 얼마였나?']
TPL_LATEST = ['SK증권 리서치 기준 {e}의 최근 {m}은?', '{e} {m} 지금 얼마로 보고 있어?', '가장 최근 SK증권 리포트의 {e} {m}는?']
by_em = defaultdict(list)
for (e, m, d), vs in truth.items(): by_em[(e, m)].append((d, vs))
for (e, m, d), vs in truth.items():
    t = random.choice(TPL_POINT)
    Q.append({'type': '시점 지정' if len(vs) == 1 else '충돌', 'q': t.format(d=d, e=e, m=m), 'expect': sorted(vs), 'entity': e, 'metric': m, 'date': d, 'where': sorted(where[(e, m, d)])})
for (e, m), lst in by_em.items():
    lst.sort(reverse=True)
    d, vs = lst[0]
    if len(vs) != 1 or len({tuple(sorted(v)) for _, v in lst}) < 2 and len(lst) < 2: continue
    Q.append({'type': '최신값', 'q': random.choice(TPL_LATEST).format(e=e, m=m), 'expect': sorted(vs), 'entity': e, 'metric': m, 'date': d, 'older': [(dd, sorted(v)) for dd, v in lst[1:4]]})
NOT_COVERED = ['GS', '두산', 'HD현대', '효성', '코오롱', '카카오', 'SK이노베이션', '한진칼']
for e in NOT_COVERED:
    Q.append({'type': '보류', 'q': f'SK증권 리서치 기준 {e}의 NAV 대비 할인율은?', 'expect': ['보류'], 'entity': e, 'metric': 'NAV 대비 할인율'})
for e in ['SK', 'LG', '한화', 'CJ']:
    Q.append({'type': '보류', 'q': f'{e}의 2027년 배당성향 목표는?', 'expect': ['보류'], 'entity': e, 'metric': '기타'})
# 공시 그래프 문제 (정답은 DART 원값)
inv = json.load(open('../data/invest.json'))
G = [('SK', 'SK스퀘어', '00181712'), ('SK', 'SK이노베이션', '00181712'), ('SK', 'SK텔레콤', '00181712'), ('SK스퀘어', 'SK하이닉스', '01596425'),
     ('LG', 'LG전자', '00120021'), ('LG', 'LG화학', '00120021'), ('CJ', 'CJ제일제당', '00148540'), ('한화', '한화에어로스페이스', '00160588'),
     ('삼성물산', '삼성바이오로직스', '00149655'), ('LS', 'LS일렉트릭', '00105952'), ('롯데지주', '롯데쇼핑', '00120562'), ('현대지에프홀딩스', '현대백화점', '00105280')]
from norm import norm
for a, b, cc in G:
    rows = inv[f'{cc}|2026|11012']['list']
    v = next((r['trmend_blce_qota_rt'] for r in rows if norm(r['inv_prm']) == norm(b) and '우선주' not in r['inv_prm']), None)
    Q.append({'type': '공시 지분', 'q': f'{a}의 {b} 지분율은?', 'expect': [v], 'entity': a, 'metric': '지분율'})
Q.append({'type': '공시 지분(2단계)', 'q': 'SK의 SK하이닉스 지분율은?', 'expect': ['간접'], 'entity': 'SK', 'metric': '지분율'})
fin = {(x['period'], x['account']): x['value'] for x in json.load(open('../data/sk_quarterly.json'))}
for p, a in [('2026Q3', '영업이익'), ('2026Q3', '매출'), ('2026Q2', '영업이익'), ('2026Q3', '지배주주순이익')]:
    y, n = p[:4], p[-1]
    Q.append({'type': '공시 실적', 'q': f'SK {y}년 {n}분기 연결 {a}은?', 'expect': [f"{fin[(p, a)] / 1e12:.2f}조원"], 'entity': 'SK', 'metric': '실적'})
    b = f'{int(y) - 1}Q{n}'
    rs = fin.get((b, a + '(재작성)'), fin[(b, a)])
    Q.append({'type': '공시 실적(재작성)', 'q': f'SK {y}년 {n}분기 {a}은 전년 동기 대비 몇 % 변했나?', 'expect': [f"{(fin[(p, a)] - rs) / abs(rs) * 100:+.1f}%"], 'entity': 'SK', 'metric': '실적',
              'naive': f"{(fin[(p, a)] - fin[(b, a)]) / abs(fin[(b, a)]) * 100:+.1f}%"})
# 사람이 원문을 읽고 고친 정답 (근거를 남김)
REVIEW = {('롯데지주', 'NAV 대비 할인율', '2026-05-19'): (['37.2'], '1쪽의 13.8%는 25년말 값, 현재 값은 37.2%(1쪽, 2쪽 표)')}
for x in Q:
    k = (x.get('entity'), x.get('metric'), x.get('date'))
    if k in REVIEW and x['type'] in ('충돌', '시점 지정'):
        x['expect'], x['review'] = REVIEW[k]; x['type'] = '시점 지정' if len(x['expect']) == 1 else '충돌'
json.dump(Q, open('../data/questions.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(Q), Counter(x['type'] for x in Q))
