# 오더 재배정을 정수계획(SciPy HiGHS)으로 푸는 계산기. 엑셀판과 화면 계산기의 대조에 쓴다
import datetime as dt,numpy as np
from collections import defaultdict
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy.sparse import lil_matrix
D=dt.date.fromisoformat
GOALS=('profit','landed','due')
def duty(o,sid,day,d):
    s=d['sites'][sid]
    if s['cafta'] and o['yarn']: return 0.0
    r=d['mfn'][o['fiber']]
    act=[t for t in d['tariff'] if 'rate' in t and D(t['from'])<=day]
    if act: r+=act[-1]['rate'].get(s['nation'],0)
    return r+sum(t['add'].get(s['nation'],0) for t in d['tariff'] if 'add' in t and D(t['from'])<=day)
def lines(o,d):
    x=max(0,o['qty']-(o.get('had') or o['qty'])); a=o.get('add'); a=d['addPeriods'] if a is None else a
    return [l for l in((0,o['qty']-x,o['start']),(1,x,o['start']+a)) if l[1]>0]
def cells(o,d,share,start,only=None):
    for sid,s in d['sites'].items():
        if o['type'] not in s['cap'] or sid not in d['approved'][o['buyer']] or (o['fabric'] and o['fabric']!=sid) or (o['yarn'] and not s['cafta']) or (only and sid!=only): continue
        mv=bool(o['plan']) and o['plan']!=sid
        for p in range(start+(d['movePeriods'] if mv else 0),len(d['periods'])):
            for mode in('sea','air'):
                day=D(d['periodEnd'][p])+dt.timedelta(d['handlingDays']+(d['airDays'] if mode=='air' else s['transit'])); late=(day-D(o['due'])).days
                if late>d['lateMaxDays']: continue
                r=duty(o,sid,day,d); t=o['fob']*r; pen=o['fob']*d['lateRate'] if late>0 else 0; air=(s['air']-s['sea'])*o['kg'] if mode=='air' else 0
                yield dict(o=o['id'],sid=sid,p=p,mode=mode,late=late,rate=r,make=o['cost']*s['cf'],duty=t,air=air,pen=pen,profit=o['fob']-o['cost']*s['cf']-t*share-air-pen-(d['moveCost'] if mv else 0),landed=o['fob']+s['sea']*o['kg']+t*(1-share),day=day)
def score(g,c): return {'profit':-c['profit'],'landed':c['landed']+c['pen']+c['air']-.01*c['profit'],'due':(1000 if c['late']>0 else 0)-c['profit']}[g]
def solve(d,share,g,stay=False):
    V=[];O={o['id']:o for o in d['orders']};L=[(o,x,q,st) for o in d['orders'] for x,q,st in lines(o,d)]
    for i,(o,x,q,st) in enumerate(L):
        best={}
        for c in cells(o,d,share,st,o['plan'] if stay else None):
            k=c['sid'],c['p']
            if k not in best or score(g,c)<score(g,best[k]): best[k]=c
        V+=[(i,c,score(g,c)) for c in best.values()]+[(i,None,1e4)]
    n=len(V);Y=sorted({(L[i][0]['id'],c['sid']) for i,c,_ in V if c});yi={k:n+j for j,k in enumerate(Y)};R=[]
    for i,l in enumerate(L): R.append(([(j,1) for j,v in enumerate(V) if v[0]==i],l[2],l[2]))
    for o in d['orders']: R.append(([(yi[k],1) for k in Y if k[0]==o['id']],0,d['maxSites'] if o.get('split',True) else 1))
    cap=defaultdict(list);site=defaultdict(list)
    for j,(i,c,_) in enumerate(V):
        if c: o=L[i][0]; cap[c['sid'],o['type'],c['p']].append((j,o.get('w') or 1)); site[o['id'],c['sid']].append((j,1))
    for (s,t,p),e in cap.items(): R.append((e,0,max(0,d['sites'][s]['cap'][t][p]-d['sites'][s]['used'][t][p])))
    for k,e in site.items(): R.append((e+[(yi[k],-O[k[0]]['qty'])],-np.inf,0))
    A=lil_matrix((len(R),n+len(Y)))
    for r,(e,_,_) in enumerate(R):
        for j,x in e: A[r,j]=x
    r=milp(np.array([v[2] for v in V]+[0]*len(Y)),constraints=LinearConstraint(A.tocsr(),[x[1] for x in R],[x[2] for x in R]),integrality=np.array([0]*n+[1]*len(Y)),bounds=Bounds(0,[np.inf]*n+[1]*len(Y)),options=dict(mip_rel_gap=0))
    rows=[dict(c,qty=round(r.x[j],3)) if c else dict(o=L[i][0]['id'],none=True,qty=round(r.x[j],3)) for j,(i,c,_) in enumerate(V) if r.x[j]>5e-4]
    return r.fun,rows
def summary(rows,d):
    P={o['id']:o['plan'] for o in d['orders']};m=[r for r in rows if not r.get('none')];s=lambda f:sum(r['qty'] for r in m if f(r));q=s(lambda r:1)
    return dict(profit=sum(r['profit']*r['qty'] for r in m),unit=sum(r['landed']*r['qty'] for r in m)/q if q else 0,late=s(lambda r:r['late']>0),air=s(lambda r:r['mode']=='air'),moved=s(lambda r:P[r['o']] and P[r['o']]!=r['sid']),none=sum(r['qty'] for r in rows if r.get('none')))
