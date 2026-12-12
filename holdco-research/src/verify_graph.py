# C1: 그래프 지분 관계를 DART 원본 응답과 전수 대조
import json
from neo import q
from dart import get
from holdcos import HOLDCOS
inv = json.load(open('../data/invest.json'))
src = {}
for k, d in inv.items():
    for r in d.get('list', []):
        nm = r['inv_prm'].strip()
        if nm in ('합계', '-') or not nm: continue
        src[(k.split('|')[0], r['rcept_no'], nm)] = r.get('trmend_blce_qota_rt')
g = q('MATCH (p:Company)-[o:OWNS]->(c:Company) RETURN p.key AS p, o.rcept AS rc, o.raw_name AS nm, o.raw_rate AS rr, o.rate AS rate')
gm = {(x['p'], x['rc'], x['nm']): x for x in g}
miss = [k for k in src if k not in gm]
diff = [k for k in src if k in gm and str(gm[k]['rr']) != str(src[k])]
self_loop = len(src) - len(gm)
print(json.dumps({'원본 행': len(src), '그래프 관계': len(g), '빠진 행': len(miss), '값 다름': len(diff), '보유 0 또는 처분(-)': sum(1 for x in g if x['rate'] is None)}, ensure_ascii=False))
print(miss[:5])
