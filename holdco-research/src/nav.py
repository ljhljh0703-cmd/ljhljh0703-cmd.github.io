# 지주사 NAV 표의 자동 계산 부분 (상장 자회사 지분가치 = 보유 주식 수 × 종가). 판단이 드는 칸은 가정 칸으로 비움
import json
from neo import q
from holdcos import HOLDCOS
rows = q('''MATCH (p:Company {holdco:true})-[o:OWNS]->(c:Company)
WHERE o.period = '2026 반기보고서' AND NOT o.raw_name CONTAINS '우선주' AND o.rate IS NOT NULL AND o.rate > 0
RETURN p.name AS holdco, p.mcap AS hmcap, p.close_date AS pdate, c.name AS sub, c.listed AS listed, c.close AS close, c.close_date AS cdate,
       o.qty AS qty, o.rate AS rate, o.book AS book, o.asof AS asof, o.rcept AS rcept ORDER BY holdco, listed DESC''')
LATEST = max(r['cdate'] or '' for r in rows)
out = {}
for r in rows:
    h = out.setdefault(r['holdco'], {})
    for k, v in {'holdco': r['holdco'], 'mcap': r['hmcap'], 'price_date': r['pdate'], 'listed': [], 'unlisted_book': 0, 'unlisted_n': 0, 'flags': []}.items(): h.setdefault(k, v)
    stale = r['listed'] and r['cdate'] and r['cdate'] < LATEST
    if stale:
        h_ = out.setdefault(r['holdco'], {}); h_.setdefault('flags', []).append(f"{r['sub']}: 마지막 종가 {r['cdate']}, 상장폐지 여부 확인 필요. 장부가로 대체")
    if r['listed'] and r['close'] and r['qty'] and not stale:
        h['listed'].append({'sub': r['sub'], 'qty': r['qty'], 'rate': r['rate'], 'close': r['close'], 'value': r['qty'] * r['close'], 'asof': r['asof'], 'rcept': r['rcept'], 'book': r['book']})
    elif r['book']:
        h['unlisted_book'] += r['book']; h['unlisted_n'] += 1
for h in out.values():
    h['listed'].sort(key=lambda x: -x['value'])
    h['listed_value'] = sum(x['value'] for x in h['listed'])
    h['mcap_to_listed'] = h['mcap'] / h['listed_value'] if h['listed_value'] else None
    h['assumptions'] = {'비상장 자회사 평가': '장부가(공시) 또는 애널리스트 입력', '자체 사업가치': '애널리스트 입력', '브랜드가치': '애널리스트 입력', '순차입금': '애널리스트 입력(별도 기준 정의 포함)', '자사주 처리': '애널리스트 입력'}
json.dump(out, open('../data/nav_auto.json', 'w'), ensure_ascii=False, indent=1)
for h in out.values():
    print(h['holdco'], round(h['listed_value'] / 1e12, 2), '조 /', round(h['mcap'] / 1e12, 2), '조', [(x['sub'], round(x['value'] / 1e12, 2)) for x in h['listed'][:4]])
