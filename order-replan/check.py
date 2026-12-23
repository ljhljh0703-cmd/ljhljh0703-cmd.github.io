# 화면 계산기 결과를 정수계획으로 다시 풀어 같은 값인지 보고, 비교 기준과 견준다
import json
from plan import *
cs=json.load(open('cases.json'));same=tot=0;gap=[];viol=0
def value(rows,d,share,g):
    O={o['id']:o for o in d['orders']};t=0;C={}
    for r in rows:
        if r.get('none'): t+=1e4*r['qty'];continue
        o=O[r['o']];k=r['o'],r.get('extra',0)
        if k not in C: C[k]={(c['sid'],c['p'],c['mode']):c for x,q,st in lines(o,d) if x==k[1] for c in cells(o,d,share,st)}
        c=C[k][r['sid'],r['p'],r['mode']]; assert abs(c['profit']-r['profit'])<2e-4 and abs(c['landed']-r['landed'])<2e-4,(r,c); t+=score(g,c)*r['qty']
    return t
for x in cs:
    for k in('stay',)+GOALS:
        g='due' if k=='stay' else k; v=value(x['res'][k],x['data'],x['opt']['share'],g); m,_=solve(x['data'],x['opt']['share'],g,k=='stay'); tot+=1
        if abs(v-m)<=max(1,abs(m)*1e-5): same+=1
        else: gap.append((x['i'],k,round(v-m,2),x['tag']))
    viol+=sum(map(len,x['bad'].values()))
K=('stay','rule','duty','due','profit','landed')
agg={k:{f:round(sum(x['sum'][k][f] for x in cs)) for f in('profit','landed','qty','late','none','moved','air')} for k in K}
by={s:{k:round(sum(x['sum'][k]['profit'] for x in cs if x['opt']['share']==s)) for k in('stay','rule','due')} for s in(0,.25,.5,.75,1)}
json.dump(dict(same=same,total=tot,gap=gap,viol=viol,agg=agg,share=by),open('check.json','w'),ensure_ascii=False,indent=1)
print('정수계획과 같은 값',same,'/',tot,'조건 위반',viol,gap[:12]);[print(k,v,round(v['landed']/v['qty'],3)) for k,v in agg.items()];print(by)
