# 가상 서류를 시트에 적는다
import engine as E
def put(wb,c):
    a,p,e,x=wb[E.S_INV],wb[E.S_PK],wb[E.S_ERP],wb[E.S_FX]; h=c['inv']
    for i,k in enumerate(['no','date','buyer','dest','inco','cur','fr','ins','free','tot']): a.cell(3+i,2).value=h[k]
    for i,l in enumerate(h['L']):
        for j,v in enumerate(l): a.cell(15+i,1+j).value=v
    k=c['pk']
    for i,n in enumerate(['no','box','pal','nw','gw']): p.cell(3+i,2).value=k[n]
    for i,l in enumerate(k['L']):
        for j,v in enumerate(l): p.cell(10+i,1+j).value=v
    for i,l in enumerate(c['er']):
        for j,v in enumerate(l): e.cell(4+i,1+j).value=v
    for i,(n,v) in enumerate(c['fx'].items()): x.cell(3+i,1).value=n; x.cell(3+i,2).value=v
def putdec(wb,D):
    a,b=wb[E.S_DEC],wb[E.S_ROW]
    for i,k in enumerate(E.HD): a.cell(3+i,2).value=D['h'][k]
    for i,l in enumerate(D['lan']):
        for j,v in enumerate(l): a.cell(19+i,1+j).value=v
    for i,l in enumerate(D['row']):
        for j,v in enumerate(l): b.cell(4+i,1+j).value=v
