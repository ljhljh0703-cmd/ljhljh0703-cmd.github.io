# 심은 오류 시험: 종류별로 규칙과 자리까지 맞게 잡는지, 맞는 서류에서 울리는지
import random,copy,openpyxl,json,sys,math
import engine as E, gen as G
from fill import put,putdec
def blank():
    w=openpyxl.Workbook(); w.remove(w.active)
    for s in(E.S_INV,E.S_PK,E.S_ERP,E.S_FX,E.S_DEC,E.S_ROW): w.create_sheet(s)
    return w
def oracle(c):
    """초안을 다른 방법으로 다시 계산(검사 엔진과 코드 공유 없음)"""
    from decimal import Decimal as D,ROUND_HALF_UP,ROUND_FLOOR
    h=c['inv']; er={x[1]:x for x in c['er']}; g={}; amt={}
    for l in h['L']: amt[l[1]]=amt.get(l[1],D(0))+D(str(l[7])); 
    br={l[1]:(l[3].replace(' ','') or 'NO') for l in h['L']}
    tot=sum(amt.values()); fx=D(str(c['fx'][h['cur']])); off=(D(str(h['fr']))+D(str(h['ins'])))*fx
    for m in amt: g.setdefault((er[m][5],er[m][2],br[m],er[m][6]),[]).append(m)
    pk={x[0]:x for x in c['pk']['L']}
    out={}
    for k,ms in g.items():
        a=sum(amt[m] for m in ms); out[k]=(float(sum(D(str(pk[m][4])) for m in ms).quantize(D('.1'),ROUND_HALF_UP)),int((a*fx-off*a/tot).to_integral_value(ROUND_FLOOR)),sum(pk[m][3] for m in ms),sorted(ms))
    return out,float(tot)
CLEAN=1000
def main(n=100,seed=20261224):
    rg=random.Random(seed); res={}; clean=0; bad=0; dr=0; base={}; extra=0; N=0
    for i in range(CLEAN):
        c=G.case(rg); w=blank(); put(w,c); d=E.read(w); D=E.draft(d); putdec(w,D); F=E.check(d,E.readdec(w))
        if F: bad+=1; print('오경보',F[:2])
        o,t=oracle(c); mine={(l[1],l[2],l[3],l[6]):(l[4],l[5],l[7],sorted(r[2] for r in D['row'] if r[0]==l[0])) for l in D['lan']}
        ok=set(o)==set(mine) and all(abs(o[k][0]-mine[k][0])<.051 and abs(o[k][1]-mine[k][1])<=1 and o[k][2:]==mine[k][2:] for k in o) and abs(D['h']['amt']-t)<.01
        dr+=ok
    for kind,rule,f in G.DOC+G.DEC:
        hit=tot=b=ex=0; isdoc=(kind,rule,f) in G.DOC
        for _ in range(5000):
            if tot==n: break
            c=G.case(rg)
            if isdoc:
                t=f(c,rg)
                if t is None: continue
                w=blank(); put(w,c); d=E.read(w); F=E.check(d,dict(h={},lan=[],row=[]))
                q=lambda L,k:round(sum(x[k] for x in L),1)
                b+= abs(sum(l[7] for l in c['inv']['L'])-c['inv']['tot'])>.011 or q(c['pk']['L'],5)!=c['pk']['gw'] or q(c['pk']['L'],3)!=c['pk']['box'] or abs(q([l for l in c['pk']['L'] if l[2]!='M'],1)-q([x for x in c['er'] if not isinstance(x[3],str) and x[1] not in {l[0] for l in c['pk']['L'] if l[2]=='M'}],3))>.011
            else:
                w=blank(); put(w,c); d=E.read(w); D=E.draft(d); T=copy.deepcopy(D); t=f(D,c,rg)
                if t is None: continue
                putdec(w,D); F=E.check(d,E.readdec(w))
                h=c['inv']; H=D['h']; b+= abs(H['amt']-h['tot'])>.011 or abs(H['gw']-c['pk']['gw'])>.051 or H['box']!=c['pk']['box'] or abs(sum(r[7] for r in D['row'])-h['tot'])>.011 or sum(l[5] for l in D['lan'])!=H['krw'] or abs(sum(l[4] for l in D['lan'])-c['pk']['nw'])>.15 or sum(l[7] for l in D['lan'])!=H['box'] or abs(sum(r[4] for r in D['row'])-sum(l[4] for l in c['inv']['L']))>.011
            tot+=1
            good=[x for x in F if x['c']==rule and (t=='h' or t in x['who'])]
            hit+=bool(good); ex+=any(t!='h' and t not in x['who'] and not x['s']==E.S_INV and x['c'][0]=='A' for x in F)
        res[kind]=(rule,hit,tot,b,ex); print(f'{kind:20s} {rule:4s} 찾음 {hit}/{tot}  합계만 {b}/{tot}  다른 자리도 울림 {ex}')
    miss={}
    for kind,f in G.MISS:
        h=t2=0
        while t2<n:
            c=G.case(rg); t=f(c,rg)
            if t is None: continue
            w=blank(); put(w,c); d=E.read(w); h+=bool(E.check(d,dict(h={},lan=[],row=[]))); t2+=1
        miss[kind]=h; print('한계',kind,h,'/',t2)
    H=sum(v[1] for v in res.values());T=sum(v[2] for v in res.values());B=sum(v[3] for v in res.values())
    print('초안 대조',dr,'/1000  맞는 서류에서 울림',bad,'/1000  심은 오류',H,'/',T,' 합계만',B)
    json.dump(dict(res=res,miss=miss,draft=dr,clean_false=bad,hit=H,tot=T,base=B),open('test-result.json','w'),ensure_ascii=False,indent=1)
if __name__=='__main__': main()
