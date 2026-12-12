# SK증권 공개 지주회사 리포트 목록 수집과 PDF 내려받기 (네이버 증권 리서치)
import json, urllib.request, time, os
from holdcos import HOLDCOS
UA = {'User-Agent': 'Mozilla/5.0'}
def j(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
codes = {s for c, s in HOLDCOS.values()}
picked = []
for kind in ['company', 'industry']:
    for p in range(1, 120):
        rows = j(f'https://m.stock.naver.com/api/research/{kind}?page={p}&pageSize=100')
        if not rows: break
        for r in rows:
            if r.get('brokerName') != 'SK증권': continue
            if kind == 'company' and r.get('itemCode') in codes: picked.append((kind, r))
            if kind == 'industry' and ('지주' in r.get('title', '') or r.get('category') in ('지주회사', '지주')): picked.append((kind, r))
        if rows[-1]['writeDate'] < '2025-01-01': break
        time.sleep(0.2)
    print(kind, 'pages', p, 'picked', len(picked), flush=True)
out = []
os.makedirs('../data/reports', exist_ok=True)
for kind, r in picked:
    d = j(f"https://m.stock.naver.com/api/research/{kind}/{r['researchId']}")['researchContent']
    url = d.get('attachUrl')
    fn = f"../data/reports/{d['writeDate'].replace('-', '')}_{kind}_{r['researchId']}.pdf"
    if url and not os.path.exists(fn):
        open(fn, 'wb').write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
    out.append({'kind': kind, 'id': r['researchId'], 'date': d['writeDate'], 'title': d['title'], 'item': d.get('itemName'), 'url': url, 'file': os.path.basename(fn)})
    time.sleep(0.3)
json.dump(out, open('../data/reports.json', 'w'), ensure_ascii=False, indent=1)
print('done', len(out))
