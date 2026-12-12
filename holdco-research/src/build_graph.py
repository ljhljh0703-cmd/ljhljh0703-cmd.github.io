# 수집 데이터를 정본 그래프용 표로 정리하고 Neo4j에 적재 (숫자 정본 = 그래프)
import json, re
from holdcos import HOLDCOS
from norm import norm
from neo import q
D = '../data/'
cc = json.load(open(D + 'corpcodes.json'))
byname = {}
for r in cc:
    k = norm(r['corp_name'])
    if k not in byname or (r['stock_code'] and not byname[k]['stock_code']):
        byname[k] = r
inv = json.load(open(D + 'invest.json'))
shares = json.load(open(D + 'shares.json'))
prices = json.load(open(D + 'prices.json'))
def num(s):
    try:
        return float(str(s).replace(',', '').strip())
    except Exception:
        return None
holdco_codes = {c for c, s in HOLDCOS.values()}
companies, owns = {}, []
def company(corp_code=None, name=None):
    if corp_code:
        r = next((x for x in cc if x['corp_code'] == corp_code), None)
        key = corp_code; nm = r['corp_name'] if r else name; sc = r['stock_code'] if r else ''
    else:
        k = norm(name); r = byname.get(k)
        if r: key, nm, sc = r['corp_code'], r['corp_name'], r['stock_code']
        else: key, nm, sc = 'N:' + k, name.strip().replace('\n', ''), ''
    companies.setdefault(key, {'key': key, 'name': nm, 'stock_code': sc, 'listed': bool(sc), 'holdco': key in holdco_codes})
    return key
for k, d in inv.items():
    parent, y, rc = k.split('|')
    pk = company(parent)
    period = '2025 사업보고서' if rc == '11011' else '2026 반기보고서'
    for r in d.get('list', []):
        nm = r['inv_prm'].strip()
        if nm in ('합계', '-') or not nm: continue
        rate = num(r.get('trmend_blce_qota_rt'))
        ck = company(name=nm)
        if ck == pk: continue
        owns.append({'p': pk, 'c': ck, 'rate': rate, 'book': num(r.get('trmend_blce_acntbk_amount')), 'qty': num(r.get('trmend_blce_qy')),
                     'asof': r.get('stlm_dt', ''), 'rcept': r['rcept_no'], 'period': period, 'raw_name': nm, 'raw_rate': r.get('trmend_blce_qota_rt')})
# 주식 수, 종가, 시가총액
for key, c in companies.items():
    s = shares.get(key, {})
    isc = lambda se: (lambda t: t.startswith('보통주') or t.startswith('의결권있는'))(re.sub(r'\s+', '', se or ''))
    row = next((x for x in s.get('list', []) if isc(x.get('se'))), None)
    common = num(row['istc_totqy']) if row else None
    treas = num(row['tesstk_co']) if row else None
    px = prices.get(c['stock_code']) or []
    if px:
        c['close'], c['close_date'] = float(px[-1][1]), px[-1][0]
    if common:
        c['shares'], c['treasury'] = common, treas
        if c.get('close'): c['mcap'] = c['close'] * common
json.dump({'companies': companies, 'owns': owns}, open(D + 'graph_tables.json', 'w'), ensure_ascii=False)
print('회사', len(companies), '지분 관계', len(owns), '시총 있음', sum(1 for c in companies.values() if c.get('mcap')))
if __name__ == '__main__':
    q('MATCH (n) DETACH DELETE n')
    q('CREATE CONSTRAINT co IF NOT EXISTS FOR (c:Company) REQUIRE c.key IS UNIQUE')
    q('CREATE CONSTRAINT fi IF NOT EXISTS FOR (f:Filing) REQUIRE f.rcept IS UNIQUE')
    q('UNWIND $rows AS r MERGE (c:Company {key: r.key}) SET c += r', rows=list(companies.values()))
    for i in range(0, len(owns), 500):
        q('''UNWIND $rows AS r MATCH (p:Company {key: r.p}), (c:Company {key: r.c})
             MERGE (f:Filing {rcept: r.rcept}) SET f.period = r.period, f.url = 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' + r.rcept
             CREATE (p)-[:OWNS {rate: r.rate, book: r.book, qty: r.qty, asof: r.asof, rcept: r.rcept, period: r.period, raw_name: r.raw_name, raw_rate: r.raw_rate}]->(c)
             MERGE (p)-[:FILED]->(f)''', rows=owns[i:i + 500])
    print(q('MATCH (c:Company) RETURN count(c) AS n')[0], q('MATCH ()-[o:OWNS]->() RETURN count(o) AS n')[0])
