# 뽑은 사실 정리 규칙(기계): 의견 변동 표의 과거 줄은 그 날짜를 기준일로, 만원 단위 환산, 적정주가는 목표주가에서 제외, 회사 이름 통일
import json, re
from neo import q
HOLD = ['SK스퀘어', 'SK', '삼성물산', '한화', 'LS', 'CJ', 'LG', '현대지에프홀딩스', '롯데지주']
F = [x for x in json.load(open('../data/facts.json')) if x['verified']]
out = []
for x in F:
    e = re.sub(r'\s+', '', x['entity'] or '')
    if '합산' in e: e = '9개사합산'
    if e not in HOLD and e != '9개사합산': continue
    x['entity'] = '9개사 합산' if e == '9개사합산' else e
    quote = x['quote']; v = str(x['value']).strip()
    if x['metric'] == '목표주가' and ('적정주가' in quote or '적정 주가' in quote): continue
    m = re.match(r'\s*(20\d\d)[.\-](\d\d)[.\-](\d\d)\s+(매수|중립|Hold|Buy|매도|Not Rated)', quote)
    hist = bool(m)
    asof = f'{m.group(1)}-{m.group(2)}-{m.group(3)}' if m else ''
    if not asof and x.get('asof'):
        a = re.search(r'(20\d\d)[.\-/년 ]+(\d{1,2})[.\-/월 ]+(\d{1,2})', x['asof'])
        if a: asof = f'{a.group(1)}-{int(a.group(2)):02d}-{int(a.group(3)):02d}'
    if x['metric'] == '목표주가':
        num = float(v.replace(',', '')) if re.fullmatch(r'[\d,\.]+', v) else None
        if num is None: continue
        if re.search(re.escape(v) + r'\s*만\s*원', quote) or num < 10000: num *= 10000
        v = f'{int(num):,}'; x['unit'] = '원'
    # 값이 항목 이름 바로 뒤에 나와야 그 항목의 값으로 인정. 평균, 연초, 목표 같은 수식어가 붙은 값은 버림
    KW = {'NAV 대비 할인율': r'할인율', '목표 할인율': r'할인율', '목표주가': r'목표주가|목표\s*주가|TP', '순차입금': r'순차입금', 'NAV': r'NAV'}
    if x['metric'] in KW:
        ok = False
        qn = re.sub(r'\s+', ' ', quote)
        for mk in re.finditer(KW[x['metric']], qn):
            pre = qn[max(0, mk.start() - 16):mk.start()]
            if x['metric'] == 'NAV 대비 할인율' and re.search(r'평균|최고|최저|연초|목표|Target|역사|적용|타깃|기존', pre): continue
            if x['metric'] == '목표 할인율' and not re.search(r'목표|Target|타깃|적용', quote[max(0, mk.start() - 12):mk.end() + 12]): continue
            if x['metric'] == '목표주가' and re.search(r'기존|이전|종전', qn[mk.end():mk.end() + 6]): continue
            seg = qn[mk.end():mk.end() + 30]
            first = re.search(r'-?\d[\d,]*\.?\d*', seg)
            raw = str(x['value']).replace('%', '').strip()
            if first and first.group(0).replace(',', '') == raw.replace(',', ''):
                if re.match(r'\s*(%|만\s*원|원)?\s*에서', seg[first.end():]): continue   # 「A에서 B로」의 A는 바뀌기 전 값
                if x['metric'] == 'NAV 대비 할인율' and re.search(r'적용', seg[first.end():first.end() + 10]): continue   # 「할인율 50%를 적용」은 목표 할인율
                ok = True; break
        if not ok: continue
    if x['metric'] == '투자의견':
        v = re.sub(r'\(.*?\)', '', v).strip()
    if x['metric'] in ('NAV 대비 할인율', '목표 할인율'):
        v = v.replace('%', '')
        if not re.fullmatch(r'-?\d+(\.\d+)?', v): continue
        x['unit'] = '%'
    x.update({'value': v, 'asof_norm': asof, 'eff_date': asof or x['date'], 'history_row': hist})
    out.append(x)
json.dump(out, open('../data/facts_clean.json', 'w'), ensure_ascii=False, indent=0)
print(len(out))
q('MATCH (f:Fact) DETACH DELETE f')
for i in range(0, len(out), 300):
    q('''UNWIND $rows AS r MATCH (c:Chunk {id: r.chunk})
         CREATE (f:Fact {entity: r.entity, metric: r.metric, target: coalesce(r.target, ''), value: r.value, unit: coalesce(r.unit, ''),
                         asof: r.asof_norm, eff_date: r.eff_date, report_date: r.date, page: r.page, quote: r.quote, history_row: r.history_row})
         CREATE (f)-[:FROM]->(c)
         WITH f MATCH (co:Company {holdco: true}) WHERE co.name = f.entity MERGE (f)-[:ABOUT]->(co)''', rows=out[i:i + 300])
print(q('MATCH (f:Fact) RETURN count(f) AS n'), q('MATCH (f:Fact)-[:ABOUT]->() RETURN count(f) AS n'))
