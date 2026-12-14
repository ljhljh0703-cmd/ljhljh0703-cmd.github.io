# 리서치 아카이브 탐색 (모델 없음): 색인(회사, 항목 사전) → 그래프 근거 → 유효성(기준일, 충돌) → 답 또는 보류
# 비교 기준선 1: 일반 검색 1순위 조각의 값 / 기준선 2: 같은 검색에서 가장 최근 리포트 조각의 값
import json, re
from neo import q
from fastembed import TextEmbedding
HOLD = ['현대지에프홀딩스', 'SK스퀘어', '삼성물산', '롯데지주', '한화', 'LS', 'CJ', 'LG', 'SK']
METRIC = [('목표 할인율', r'목표\s*할인율|타깃\s*할인율|Target\s*할인율'), ('NAV 대비 할인율', r'할인율|디스카운트'), ('목표주가', r'목표\s*주가|목표가|TP'),
          ('투자의견', r'투자\s*의견|의견'), ('순차입금', r'순차입금'), ('NAV', r'NAV|순자산가치'), ('지분율', r'지분율|지분'),
          ('실적', r'매출|영업이익|순이익|지분법|실적')]
ACC = [('영업이익', r'영업이익'), ('지배주주순이익', r'순이익'), ('지분법손익', r'지분법'), ('매출', r'매출')]
_e = None
def josa(w, a='은', b='는'):
    c = ord(w[-1]) - 0xAC00
    return a if 0 <= c <= 11171 and c % 28 else b

def embed(t):
    global _e
    _e = _e or TextEmbedding('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
    return [float(x) for x in list(_e.embed([t]))[0]]
_subs = None
def sub_names():
    global _subs
    _subs = _subs or [r['n'] for r in q("MATCH (:Company {holdco:true})-[:OWNS]->(c:Company) WHERE c.listed RETURN DISTINCT c.name AS n")]
    return _subs
_rdates = None
def report_dates():
    global _rdates
    _rdates = _rdates or [r['d'] for r in q("MATCH (r:Report) RETURN DISTINCT r.date AS d ORDER BY d")]
    return _rdates
def parse_date(t):
    m = re.search(r'(20\d\d)[.\-년\s]+(\d{1,2})[.\-월\s]+(\d{1,2})', t)
    if m: return f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}'
    # 연도 없는 날짜(10/31, 9월 23일자): 같은 월일의 가장 최근 리포트로 읽고, 없으면 그 월일 그대로 둬서 보류로 보낸다
    m = re.search(r'(?<![\d.])(\d{1,2})\s*/\s*(\d{1,2})(?![\d/])', t) or re.search(r'(?<!\d)(\d{1,2})\s*월\s*(\d{1,2})\s*일', t)
    if not m: return ''
    md = f'{int(m.group(1)):02d}-{int(m.group(2)):02d}'
    hit = [d for d in report_dates() if d.endswith(md)]
    return hit[-1] if hit else f'0000-{md}'
def route(question):
    qq = question.replace(' ', '')
    tail = question
    toks = [re.sub(r'(의|은|는|이|가|을|를|에서|에|와|과)$', '', t) for t in re.findall(r'[0-9A-Za-z가-힣㈜]+', question)]
    ent = next((t for t in toks if t in HOLD), '')
    if '합산' in question or '9개사' in qq or '커버리지' in question: ent = '9개사 합산' if not ent or ent == 'SK' else ent
    met = next((m for m, p in METRIC if re.search(p, question)), '기타')
    ent2 = ''
    if met == '지분율':
        from norm import norm
        names = {norm(s): s for s in sub_names() + HOLD}
        for t in toks:
            if t != ent and norm(t) in names: ent2 = names[norm(t)]; break
    acc = next((a for a, p in ACC if re.search(p, question)), '') if met == '실적' else ''
    pm = re.search(r'(20\d\d)\s*년?\s*([1-4])\s*분기|([1-4])Q(\d\d)', question)
    period = (f'{pm.group(1)}Q{pm.group(2)}' if pm.group(1) else f'20{pm.group(4)}Q{pm.group(3)}') if pm else ''
    return {'entity': ent, 'entity2': ent2, 'metric': met, 'account': acc, 'period': period, 'date': parse_date(question),
            'yoy': bool(re.search(r'전년\s*동기|YoY', question)), 'qoq': bool(re.search(r'전분기|QoQ', question))}
def norm_val(v):
    return re.sub(r'[,\s%원]', '', str(v))
def ans(status, value, text, ev, trace):
    return {'status': status, 'value': value, 'answer': text, 'evidence': ev, 'trace': trace}
def archive_answer(question):
    r = route(question); tr = {'route': r}
    met, ent = r['metric'], r['entity']
    if met == '지분율' and ent and r['entity2']:
        rows = q('''MATCH (p:Company {name:$a})-[o:OWNS]->(c:Company) WHERE (c.name = $b OR o.raw_name CONTAINS $b) AND NOT o.raw_name CONTAINS '우선주'
                    RETURN o.raw_rate AS v, o.asof AS d, o.period AS src, o.rcept AS id ORDER BY o.asof DESC''', a=ent, b=r['entity2'])
        if rows:
            top = rows[0]; old = [x for x in rows[1:] if x['v'] != top['v']]
            txt = f"{top['d']} 기준 {ent}의 {r['entity2']} 지분율은 {top['v']}%입니다({top['src']}, 공시 {top['id']})." + (f" 이전 기준일 {old[0]['d']}에는 {old[0]['v']}%였습니다." if old else '')
            return ans('답', top['v'], txt, [top['id']] + [o['id'] for o in old[:1]], tr)
        path = q('''MATCH p=(a:Company {name:$a})-[o1:OWNS]->(m:Company)-[o2:OWNS]->(c:Company) WHERE (c.name = $b OR o2.raw_name CONTAINS $b)
                    AND o1.period = '2026 반기보고서' AND o2.period = '2026 반기보고서' AND o1.rate > 0 AND o2.rate > 0
                    RETURN m.name AS mid, o1.rate AS r1, o2.rate AS r2, o1.rcept AS id1, o2.rcept AS id2 LIMIT 3''', a=ent, b=r['entity2'])
        if path:
            p = path[0]; eff = round(p['r1'] * p['r2'] / 100, 2)
            return ans('답', f"직접 보유 없음, {p['mid']} 경유 {eff}%", f"{ent}{josa(ent)} {r['entity2']}{josa(r['entity2'],'을','를')} 직접 보유하지 않고 {p['mid']}({p['r1']}%)를 거쳐 보유합니다. {p['mid']}의 {r['entity2']} 지분율 {p['r2']}%를 곱한 간접 지분은 {eff}%입니다(2026-06-30 기준, 공시 {p['id1']}, {p['id2']}).", [p['id1'], p['id2']], tr)
        return ans('보류', '', f"공시 그래프에 {ent}와 {r['entity2']} 사이 지분 관계가 없어 답하지 않습니다.", [], tr)
    if met == '실적' and r['account']:
        rows = {(x['p'], x['rs']): x for x in q("MATCH (:Company {key:'00181712'})-[:REPORTED]->(f:FinFact)-[:FROM]->(fi:Filing) WHERE f.account=$a RETURN f.period AS p, f.value AS v, f.restated AS rs, fi.rcept AS id", a=r['account'])}
        if ent != 'SK' or not r['period'] or (r['period'], False) not in rows:
            return ans('보류', '', '분기 실적은 SK 연결 기준 2025년 1분기~2026년 3분기만 그래프에 있어 답하지 않습니다.', [], tr)
        cur = rows[(r['period'], False)]
        if r['yoy'] or r['qoq']:
            y, qn = int(r['period'][:4]), int(r['period'][-1])
            base = f'{y - 1}Q{qn}' if r['yoy'] else (f'{y}Q{qn - 1}' if qn > 1 else f'{y - 1}Q4')
            b = rows.get((base, True)) if r['yoy'] else None
            orig = rows.get((base, False))
            b = b or orig
            if not b: return ans('보류', '', '비교 기간 값이 없어 답하지 않습니다.', [], tr)
            pct = round((cur['v'] - b['v']) / abs(b['v']) * 100, 1)
            note = ''
            if r['yoy'] and orig and b is not orig and orig['v'] != b['v']:
                p0 = round((cur['v'] - orig['v']) / abs(orig['v']) * 100, 1)
                note = f" 원래 {base} 보고서 값 {orig['v'] / 1e12:.2f}조원으로 계산하면 {p0:+.1f}%가 되지만, 최신 보고서가 비교 수치를 {b['v'] / 1e12:.2f}조원으로 고쳐 실었습니다."
            return ans('답', f'{pct:+.1f}%', f"SK {r['period']} 연결 {r['account']} {cur['v'] / 1e12:.2f}조원은 {base} {b['v'] / 1e12:.2f}조원 대비 {pct:+.1f}%입니다(공시 {cur['id']}).{note}", [cur['id'], b['id']], tr)
        return ans('답', f"{cur['v'] / 1e12:.2f}조원", f"SK {r['period']} 연결 {r['account']}{josa(r['account'])} {cur['v'] / 1e12:.2f}조원입니다(공시 {cur['id']}).", [cur['id']], tr)
    if met in ('NAV 대비 할인율', '목표 할인율', '목표주가', '투자의견', '순차입금', 'NAV') and ent:
        rows = q('''MATCH (f:Fact {entity:$e, metric:$m})-[:FROM]->(c:Chunk)-[:PART_OF]->(d:Report)
                    RETURN f.value AS v, f.unit AS u, f.eff_date AS ed, f.report_date AS rd, f.history_row AS h, f.quote AS quote, c.page AS page, d.title AS title, c.id AS id''', e=ent, m=met)
        if r['date']:
            rows = [x for x in rows if x['rd'] == r['date'] and not x['h']]
        else:
            rows = [x for x in rows if not x['h']] or rows
        if not rows:
            return ans('보류', '', f"아카이브에 {ent}의 {met} 근거가 없어 답하지 않습니다.", [], dict(tr, evidence_n=0))
        top = max(x['ed'] for x in rows)
        latest = [x for x in rows if x['ed'] == top]
        vals = sorted({norm_val(x['v']) for x in latest})
        older = sorted({(x['ed'], norm_val(x['v'])) for x in rows if x['ed'] != top}, reverse=True)
        unit = latest[0]['u'] or ''
        src = '; '.join(sorted({f"{x['rd']} 「{x['title']}」 {x['page']}쪽" for x in latest}))
        tr.update({'evidence_n': len(rows), 'top_date': top, 'values': vals})
        if len(vals) > 1:
            per = '; '.join(f"{v}{unit}: " + ', '.join(sorted({f"{x['title']} {x['page']}쪽" for x in latest if norm_val(x['v']) == v})) for v in vals)
            return ans('충돌', vals, f"{top} 기준 {ent}의 {met} 값이 출처마다 다릅니다. {per}. 어느 값이 맞는지 확인이 필요합니다.", [x['id'] for x in latest], tr)
        prev = next((o for o in older if o[1] != vals[0]), None)
        txt = f"{top} 기준 {ent}의 {met}{josa(met)} {vals[0]}{unit}입니다(근거: {src})." + (f" 이전 {prev[0]} 값 {prev[1]}{unit}에서 바뀌었습니다." if prev and not r['date'] else '')
        return ans('답', vals[0], txt, [x['id'] for x in latest], tr)
    return ans('보류', '', '질문을 아카이브 항목으로 판별하지 못해 답하지 않습니다.', [], tr)
_sc = {}
def search(question, k=8):
    if (question, k) in _sc: return _sc[(question, k)]
    words = ' OR '.join(re.findall(r'[가-힣A-Za-z0-9]{2,}', question))
    kw = q('''CALL db.index.fulltext.queryNodes('chunk_text', $w) YIELD node, score MATCH (node)-[:PART_OF]->(d:Report)
              RETURN node.id AS id, node.text AS text, node.page AS page, d.date AS date, d.title AS title, score ORDER BY score DESC LIMIT $k''', w=words, k=k)
    vec = q('''CALL db.index.vector.queryNodes('chunk_vec', $k, $v) YIELD node, score MATCH (node)-[:PART_OF]->(d:Report)
               RETURN node.id AS id, node.text AS text, node.page AS page, d.date AS date, d.title AS title, score''', k=k, v=embed(question))
    # 두 목록을 순위 합으로 섞음
    rank = {}
    for lst in (kw, vec):
        for i, x in enumerate(lst):
            rank.setdefault(x['id'], [x, 0])[1] += 1 / (60 + i)
    _sc[(question, k)] = [x for x, s in sorted(rank.values(), key=lambda t: -t[1])]
    return _sc[(question, k)]
def pick_value(text, metric):
    pat = dict(METRIC).get(metric)
    if not pat: return ''
    for m in re.finditer(pat, text):
        seg = text[m.end():m.end() + 60]
        if metric == '투자의견':
            v = re.search(r'(매수|중립|매도|Buy|Hold)', seg)
        else:
            v = re.search(r'(-?\d[\d,]*\.?\d*)\s*(만\s*원|원|%)?', seg)
        if v:
            if metric == '목표주가' and v.group(2) and '만' in v.group(2): return f"{int(float(v.group(1).replace(',', '')) * 10000):,}"
            return v.group(1)
    return ''
def baseline(question, mode='top'):
    r = route(question)
    hits = search(question)
    if mode == 'latest': hits = sorted(hits, key=lambda x: x['date'], reverse=True)
    for h in hits:
        v = pick_value(h['text'], r['metric'])
        if v: return {'status': '답', 'value': v, 'answer': f"{h['date']} 「{h['title']}」 {h['page']}쪽: {v}", 'evidence': [h['id']], 'trace': {'route': r}}
    return {'status': '보류', 'value': '', 'answer': '검색 결과에서 값을 찾지 못함', 'evidence': [], 'trace': {'route': r}}
if __name__ == '__main__':
    import sys
    for qs in sys.argv[1:]:
        print(qs); print(json.dumps(archive_answer(qs), ensure_ascii=False)[:600]); print(' 기준선:', baseline(qs)['answer'][:120]); print(' 최신 우선:', baseline(qs, 'latest')['answer'][:120])
