# 공시와 주가 수집: 지주사 출자(2단계), 주식 수, 종가, SK 재무, 공시 목록
import json, re, urllib.request, time
from dart import get
from holdcos import HOLDCOS
OUT = '../data/'
subs = json.load(open(OUT + 'listed_subs.json'))
targets = {v[1]: (k, n) for n, (k, v) in [(n, (c, s)) for n, (c, s) in HOLDCOS.items()]}
# 1, 2단계 출자
inv = {}
for n, (c, s) in HOLDCOS.items():
    for y, r in [('2025', '11011'), ('2026', '11012')]:
        inv[f'{c}|{y}|{r}'] = get('otrCprInvstmntSttus', corp_code=c, bsns_year=y, reprt_code=r)
for c, v in subs.items():
    inv[f'{c}|2026|11012'] = get('otrCprInvstmntSttus', corp_code=c, bsns_year='2026', reprt_code='11012')
json.dump(inv, open(OUT + 'invest.json', 'w'), ensure_ascii=False)
print('출자', len(inv))
# 주식 수
allco = {c: (n, s) for n, (c, s) in HOLDCOS.items()}
allco.update({c: (v[0], v[1]) for c, v in subs.items()})
shares = {}
for c in allco:
    d = get('stockTotqySttus', corp_code=c, bsns_year='2026', reprt_code='11012')
    shares[c] = d
json.dump(shares, open(OUT + 'shares.json', 'w'), ensure_ascii=False)
print('주식수', len(shares))
# 종가 (1년)
px = {}
for c, (n, s) in allco.items():
    try:
        t = urllib.request.urlopen(f'https://fchart.stock.naver.com/sise.nhn?symbol={s}&timeframe=day&count=260&requestType=0', timeout=20).read().decode('euc-kr', 'ignore')
        px[s] = [tuple(x.split('|')[i] for i in (0, 4)) for x in re.findall(r'data="([^"]+)"', t)]
    except Exception as e:
        px[s] = []
    time.sleep(0.2)
json.dump(px, open(OUT + 'prices.json', 'w'), ensure_ascii=False)
print('종가', sum(1 for v in px.values() if v))
# SK 재무 (연결)
fin = {}
for y in ['2025', '2026']:
    for r in ['11013', '11012', '11014', '11011']:
        for fs in ['CFS', 'OFS']:
            d = get('fnlttSinglAcntAll', corp_code='00181712', bsns_year=y, reprt_code=r, fs_div=fs)
            if d.get('status') == '000':
                fin[f'{y}|{r}|{fs}'] = d
json.dump(fin, open(OUT + 'sk_fin.json', 'w'), ensure_ascii=False)
print('재무', list(fin))
# 공시 목록 (최근 6개월)
filings = {}
for n, (c, s) in HOLDCOS.items():
    rows = []
    for p in range(1, 6):
        d = get('list', corp_code=c, bgn_de='20260601', end_de='20261212', page_no=p, page_count=100)
        rows += d.get('list', [])
        if p >= int(d.get('total_page', 1) or 1): break
    filings[n] = rows
json.dump(filings, open(OUT + 'filings.json', 'w'), ensure_ascii=False)
print('공시', {k: len(v) for k, v in filings.items()})
