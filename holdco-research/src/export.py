# 공개 화면용 데이터와 회사 노트(위키 문서)를 그래프에서 뽑아 만든다. 리포트 원문은 싣지 않고 제목, 쪽, 숫자만
import json, re, os, collections
from neo import q
from holdcos import HOLDCOS
OUT = '/home/claude/ljhljh0703-cmd.github.io/holdco-research/'
os.makedirs(OUT + 'notes', exist_ok=True)
D = '../data/'
nav = json.load(open(D + 'nav_auto.json'))
brief = json.load(open(D + 'brief.json'))
ev = json.load(open(D + 'eval_run.json'))
ck = json.load(open(D + 'eval_checker.json'))
cm = json.load(open(D + 'sk_comment.json'))
reports = json.load(open(D + 'reports.json'))
def latest_fact(e, m):
    rows = q('''MATCH (f:Fact {entity:$e, metric:$m})-[:FROM]->(c:Chunk)-[:PART_OF]->(d:Report) WHERE NOT f.history_row
               RETURN f.value AS v, f.unit AS u, f.eff_date AS ed, d.title AS t, c.page AS p ORDER BY f.eff_date DESC''', e=e, m=m)
    hist = collections.OrderedDict()
    for r in rows:
        hist.setdefault(r['ed'], set()).add(r['v'].replace(',', '') if m != '투자의견' else r['v'])
    top = rows[0] if rows else None
    return {'value': top['v'] if top else '', 'unit': top['u'] if top else '', 'date': top['ed'] if top else '', 'src': f"{top['t']} {top['p']}쪽" if top else '',
            'conflict': len(hist.get(top['ed'], [])) > 1 if top else False, 'history': [[d, sorted(v)] for d, v in list(hist.items())[:8]]}
cos = []
for n, (cc, sc) in HOLDCOS.items():
    h = nav.get(n, {})
    subs2 = q('''MATCH (:Company {key:$k})-[o:OWNS]->(c:Company)-[o2:OWNS]->(g:Company) WHERE o.period='2026 반기보고서' AND o2.period='2026 반기보고서'
                 AND c.listed AND g.listed AND g.close_date >= '20261201' AND o2.rate >= 20 AND NOT o2.raw_name CONTAINS '우선주' AND o.rate > 0
                 RETURN c.name AS mid, g.name AS g, o2.rate AS r ORDER BY r DESC LIMIT 8''', k=cc)
    flt = q("MATCH (c:Company {key:$k}) RETURN c.close AS close, c.close_date AS cd, c.shares AS sh, c.treasury AS tr", k=cc)[0]
    cos.append({'name': n, 'code': sc, 'corp': cc, 'mcap': h.get('mcap'), 'close': flt['close'], 'close_date': flt['cd'], 'shares': flt['sh'], 'treasury': flt['tr'],
                'listed': [{k: x[k] for k in ('sub', 'rate', 'qty', 'close', 'value', 'rcept')} for x in h.get('listed', [])],
                'unlisted_book': h.get('unlisted_book', 0), 'unlisted_n': h.get('unlisted_n', 0), 'flags': h.get('flags', []), 'second': subs2,
                'research': {m: latest_fact(n, m) for m in ('투자의견', '목표주가', 'NAV 대비 할인율')},
                'filings': brief['items'].get(n, [])[:12]})
# 회사 노트(위키): 그래프에서 렌더, 숫자마다 공시 번호
idx = ['# 지주회사 리서치 아카이브 색인', '', '커버리지 9곳(2026-05-28 SK증권 지주회사 리포트 기준). 숫자는 그래프 정본에서 렌더.', '']
for c in cos:
    idx.append(f"- [[{c['name']}]]: 시가총액 {c['mcap'] / 1e12:.2f}조원, 상장 자회사 {len(c['listed'])}곳")
    L = [f"# {c['name']}", '', f"- 종목코드 {c['code']}, 종가 {c['close']:,.0f}원({c['close_date']}), 보통주 {c['shares']:,.0f}주, 시가총액 {c['mcap'] / 1e12:.2f}조원", '',
         '## 상장 자회사 (2026-06-30 보유 주식 수 × 종가)']
    for x in c['listed']:
        L.append(f"- [[{x['sub']}]] {x['rate']}%, {x['value'] / 1e12:.2f}조원 (공시 {x['rcept']})")
    if c['second']:
        L += ['', '## 2단계 (상장 자회사의 상장 자회사, 20% 이상)'] + [f"- [[{s['mid']}]] → [[{s['g']}]] {s['r']}%" for s in c['second']]
    L += ['', '## SK증권 리서치 최신값'] + [f"- {m}: {v['value']}{v['unit']} ({v['date']}, {v['src']})" + (' ⚠ 같은 날 다른 값 있음' if v['conflict'] else '') for m, v in c['research'].items() if v['value']]
    L += ['', '## 확인 필요'] + ([f"- {f}" for f in c['flags']] or ['- 없음'])
    open(OUT + f"notes/{c['name']}.md", 'w').write('\n'.join(L) + '\n')
open(OUT + 'notes/index.md', 'w').write('\n'.join(idx) + '\n')
# 질문 예시: 유형별로 고름
pick = collections.defaultdict(list)
for r in ev['rows']:
    pick[r['type']].append(r)
want = {'최신값': 4, '충돌': 3, '보류': 3, '공시 지분': 2, '공시 지분(2단계)': 1, '공시 실적(재작성)': 2, '공시 실적': 1, '시점 지정': 3}
PIN = '2026-05-19자 SK증권 자료 기준 LG NAV 대비 할인율 알려줘'
demo = [r for r in ev['rows'] if r['q'] == PIN]
for t, n in want.items():
    rows = sorted(pick[t], key=lambda r: (not r['ok_archive'], r['ok_top']))
    demo += [r for r in rows if r['q'] != PIN][:n]
pr = json.load(open(D + 'para/para_run.json'))
PARA = ['SK증권 10/31 리포트에서 SK TP 얼마였어?', 'SK증권 9월 23일자 리포트의 삼성물산 디스카운트율은?', 'SK증권 5/19 리포트에서 CJ에 대한 의견은?']
demo = [dict(r, type='바꿔 말한 질문') for q0 in PARA for r in pr['rows'] if r['q'] == q0] + demo
for r in demo:
    for k in ('archive', 'base_top', 'base_latest', 'base_rag'):
        if k not in r: continue
        a = re.sub(r'\s+', ' ', r[k]['answer'])[:400]
        a = re.sub(r'(?<![\d.,-])(\d{4,7})(?=원)', lambda m: f"{int(m.group(1)):,}", a)
        r[k]['answer'] = re.sub(r'(20\d\d)Q([1-4])', r'\1년 \2분기', a)
meta = {'reports': len(reports), 'reports_range': [min(r['date'] for r in reports), max(r['date'] for r in reports)], 'struct_from': '2025-10-01',
        'chunks': q('MATCH (c:Chunk) RETURN count(c) AS n')[0]['n'], 'facts': q('MATCH (f:Fact) RETURN count(f) AS n')[0]['n'],
        'companies': q('MATCH (c:Company) RETURN count(c) AS n')[0]['n'], 'owns': q('MATCH ()-[o:OWNS]->() RETURN count(o) AS n')[0]['n'],
        'price_date': cos[0]['close_date']}
def _jq(t):
    for w, j in (('할인율는', '할인율은'), ('목표주가은', '목표주가는'), ('투자의견는', '투자의견은'), ('배당성향는', '배당성향은')):
        t = t.replace(w, j)
    return t
for r in demo: r['q'] = _jq(r['q'])
data = {'meta': meta, 'companies': cos, 'demo': demo, 'eval': {k: v for k, v in ev.items() if k != 'rows'}, 'checker': {k: v for k, v in ck.items() if k != '놓친 예와 오탐 예'},
        'comment': {'text': cm['text'], 'tries': [{'try': x['try'], 'errors': x['errors']} for x in cm['log']], 'refs': cm['refs']},
        'brief': {k: brief[k] for k in ('since', 'until', 'total', 'head', 'stats')}, 'para': {k: v for k, v in pr.items() if k != 'rows'}}
open(OUT + 'data.js', 'w').write('window.DATA=' + json.dumps(data, ensure_ascii=False) + ';\n')
print('ok', len(demo), os.path.getsize(OUT + 'data.js'))
