# 수출신고서 초안 작성과 대조 (엑셀 매크로와 같은 규칙의 Python판)
import math
from rules import R
S_INV,S_PK,S_ERP,S_FX,S_DEC,S_ROW='송장','포장명세서','ERP 출고','환율','신고서','신고서 행'
INCO='EXW,FAS,FCA,FOB,CFR,CIF,CPT,CIP,DAP,DPU,DDP'.split(',')
ALIAS={'YDS':'YD','YARD':'YD','YARDS':'YD','MTR':'M','MTS':'M','PC':'PCS','EA':'PCS','PCE':'PCS','DOZ':'DZ','DZN':'DZ','GROSS':'GRS','GR':'GRS','KGS':'KG','CONE':'CON','CNE':'CON'}
def unit(u): u=u.upper().replace(' ','').replace('.',''); return ALIAS.get(u,u)
def code(m): return m.upper().replace(' ','')
UNIT={'YD':('M',.9144),'M':('M',1),'PCS':('PCS',1),'DZ':('PCS',12),'GRS':('PCS',144),'KG':('KG',1),'CON':('CON',1)}
def rnd(x,n=0):
    k=10**n; return math.floor(x*k+.5+1e-7)/k if x>=0 else -rnd(-x,n)
def cut(x): return math.floor(x+1e-6)
def tonum(v):
    if isinstance(v,(int,float)) and not isinstance(v,bool): return float(v)
    if isinstance(v,str):
        t=v.replace(',','').replace(' ','')
        if t and all(c in '0123456789.-' for c in t):
            try: return float(t)
            except ValueError: pass
    return None
def num(v): x=tonum(v); return 0. if x is None else x
def isbad(v): return txt(v)!='' and tonum(v) is None
def txt(v):
    if v is None: return ''
    if isinstance(v,float) and v==int(v): v=int(v)
    v=str(v)
    for c in '\xa0\r\n\t': v=v.replace(c,' ')
    return v.strip(' ')
def base(q,u):
    k=UNIT.get(u.upper()); return (k[0],q*k[1]) if k else (u.upper(),q)
def near(a,b,tol): return abs(a-b)<=tol+1e-9
def brand(b): b=b.replace(' ',''); return b.upper() if b else 'NO'
def big(a,b):
    a,b=abs(a),abs(b); return min(a,b)>0 and max(a,b)/min(a,b)>=100-1e-9

def read(wb):
    a,p,e,x=wb[S_INV],wb[S_PK],wb[S_ERP],wb[S_FX]
    h=dict(no=txt(a['B3'].value),buyer=txt(a['B5'].value),dest=txt(a['B6'].value).upper(),inco=txt(a['B7'].value).upper(),
      cur=txt(a['B8'].value).upper(),fr=num(a['B9'].value),ins=num(a['B10'].value),free=txt(a['B11'].value).upper(),tot=num(a['B12'].value))
    def rows(ws,r0,key,n):
        out=[]
        for r in range(r0,r0+300):
            v=[ws.cell(r,c).value for c in range(1,n+1)]
            if txt(v[key-1])!='': out.append((r,v))
        return out
    inv=[dict(r=r,m=code(txt(v[1])),nm=txt(v[2]),br=txt(v[3]),q=num(v[4]),u=unit(txt(v[5])),p=num(v[6]),a=num(v[7]),o=txt(v[8]).upper()) for r,v in rows(a,15,2,9)]
    ph=dict(no=txt(p['B3'].value),box=num(p['B4'].value),pal=num(p['B5'].value),nw=num(p['B6'].value),gw=num(p['B7'].value))
    pk=[dict(r=r,m=code(txt(v[0])),q=num(v[1]),u=unit(txt(v[2])),box=num(v[3]),nw=num(v[4]),gw=num(v[5])) for r,v in rows(p,10,1,6)]
    er=[dict(r=r,m=code(txt(v[1])),nm=txt(v[2]),q=num(v[3]),u=unit(txt(v[4])),hs=txt(v[5]).replace('.','').replace('-',''),o=txt(v[6]).upper(),
        ct=num(v[7]),sy=num(v[8]),ry=num(v[9]),sp=num(v[10]),dy=txt(v[11]),g=num(v[12]),w=num(v[13])) for r,v in rows(e,4,2,14)]
    fx={txt(x.cell(r,1).value).upper():num(x.cell(r,2).value) for r in range(3,23) if txt(x.cell(r,1).value)}
    bad=[]
    for ws,nm,r0,r1,kc,cols in((a,S_INV,15,314,2,(5,7,8)),(p,S_PK,10,309,1,(2,4,5,6)),(e,S_ERP,4,303,2,(4,))):
        for r in range(r0,r1+1):
            if txt(ws.cell(r,kc).value)=='': continue
            for c in cols:
                v=ws.cell(r,c).value; w=(nm,'%s%d'%('ABCDEFGH'[c-1],r),code(txt(ws.cell(r,kc).value)))
                if isbad(v): bad.append((*w,'숫자가 아님 '+txt(v)))
                elif c==cols[0] and num(v)<=0: bad.append((*w,'수량이 0 이하'))
        if any(txt(ws.cell(r,kc).value)!='' for r in range(r1+1,r1+201)): bad.append((nm,'%s%d'%('AB'[kc-1],r1+1),'자료','300줄을 넘어 뒤쪽을 읽지 않음'))
    return dict(h=h,inv=inv,ph=ph,pk=pk,er=er,fx=fx,bad=bad)

def mats(d):
    """자재별로 모은다. 순서는 송장에 나온 순서"""
    M=[]
    ix={}
    for l in d['inv']:
        if l['m'] not in ix:
            ix[l['m']]=len(M); M.append(dict(m=l['m'],r=l['r'],nm=l['nm'],br=brand(l['br']),u=l['u'],q=0.,p=l['p'],a=0.,o=l['o'],e=None,bq=0.,bu=''))
        t=M[ix[l['m']]]; bu,bq=base(l['q'],l['u'])
        t['bq']+=bq; t['bu']=bu; t['a']+=l['a']
        t['q']+= l['q'] if l['u']==t['u'] else bq/UNIT.get(t['u'],('',1))[1]
    for t in M:
        for e in d['er']:
            if e['m']==t['m'] and t['e'] is None: t['e']=e
        P=[p for p in d['pk'] if p['m']==t['m']]
        t['pk']=P; t['nw']=sum(p['nw'] for p in P); t['box']=sum(p['box'] for p in P)
    return M

def hsmust(e):
    """편물 원단의 세번이 혼용률, 가공과 맞는지. 맞으면 빈 글자"""
    hs=e['hs']
    if len(hs)!=10 or not hs.isdigit(): return '10자리 숫자가 아님'
    mm=e['sy']+e['sp']; al=e['ct']+mm+e['ry']
    if hs[:4] not in('6004','6006') or al<=0: return ''
    if not near(al,100,.5): return '혼용률 합이 100%가 아님'
    if e['sp']>=5: return '' if hs[:4]=='6004' else '탄성사 5% 이상은 6004호'
    if hs[:4]=='6004': return '탄성사 5% 미만은 6006호'
    k=''
    if e['ct']>mm+e['ry']: k='2'
    elif e['ct']<mm+e['ry']: k='3' if mm>e['ry'] else '4' if mm<e['ry'] else ''
    if k and hs[4]!=k: return '가장 많은 섬유가 '+{'2':'면이면 6006.2','3':'합성섬유면 6006.3','4':'재생섬유면 6006.4'}[k]
    dy={'표백':'1','염색':'2','색사':'3','날염':'4'}.get(e['dy'],'')
    if dy and hs[5]!=dy: return '가공이 '+e['dy']+'이면 여섯째 자리가 '+dy
    return ''

CTERM=('CFR','CPT','CIF','CIP')
def offset(h,fx): return (h['fr']+h['ins'])*fx if h['inco'] in CTERM else 0.

def dockey(t):
    e=t['e']; return (e['hs'] if e else '',e['nm'] if e else t['nm'],t['br'],t['o'])

def draft(d):
    """서류로 신고서를 채운다"""
    h=d['h']; fx=d['fx'].get(h['cur'],0.); M=mats(d); L=[]; ix={}
    for t in M:
        k=dockey(t)
        if k not in ix: ix[k]=len(L); L.append(dict(k=k,ms=[]))
        L[ix[k]]['ms'].append(t)
    tot=sum(t['a'] for t in M); off=offset(h,fx)
    lan,row=[],[]
    for i,l in enumerate(L,1):
        am=sum(t['a'] for t in l['ms']); krw=cut(am*fx-(off*am/tot if tot else 0))
        lan.append([i,*l['k'][:3],rnd(sum(t['nw'] for t in l['ms']),1),krw,l['k'][3],sum(t['box'] for t in l['ms'])])
        for j,t in enumerate(l['ms'],1): row.append([i,j,t['m'],t['nm'],rnd(t['q'],4),t['u'],rnd(t['p'],6),rnd(t['a'],4)])
    fr=h['free']=='Y'
    hd=dict(no=h['no'],buyer=h['buyer'],dest=h['dest'],deal='29' if fr else '11',pay='PT' if fr else 'TT',inco=h['inco'],cur=h['cur'],amt=rnd(tot,2),
        fx=fx,fr=cut(h['fr']*fx),ins=cut(h['ins']*fx),krw=sum(x[5] for x in lan),gw=rnd(sum(p['gw'] for p in d['pk']),1),box=sum(p['box'] for p in d['pk']))
    return dict(h=hd,lan=lan,row=row)

HD=['no','buyer','dest','deal','pay','inco','cur','amt','fx','fr','ins','krw','gw','box']  # 신고서 B3:B16
def readdec(wb):
    a,b=wb[S_DEC],wb[S_ROW]
    h={k:a.cell(3+i,2).value for i,k in enumerate(HD)}
    for k in HD: h[k]=num(h[k]) if k in('amt','fx','fr','ins','krw','gw','box') else txt(h[k])
    lan=[]
    for r in range(19,119):
        v=[a.cell(r,c).value for c in range(1,9)]
        if txt(v[0]): lan.append(dict(r=r,i=txt(v[0]),hs=txt(v[1]).replace('.','').replace('-',''),nm=txt(v[2]),br=txt(v[3]),nw=num(v[4]),krw=num(v[5]),o=txt(v[6]).upper(),box=num(v[7])))
    row=[]
    for r in range(4,304):
        v=[b.cell(r,c).value for c in range(1,9)]
        if txt(v[2]): row.append(dict(r=r,i=txt(v[0]),j=txt(v[1]),m=code(txt(v[2])),nm=txt(v[3]),q=num(v[4]),u=unit(txt(v[5])),p=num(v[6]),a=num(v[7])))
    return dict(h=h,lan=lan,row=row)

def check(d,dec):
    F=[]; h=d['h']; M=mats(d); ph=d['ph']; by={t['m']:t for t in M}
    def add(c,s,cell,who,msg,a=0,b=0): F.append(dict(c=c,s=s,cell=cell,who=who,msg=msg,pt=50 if big(a,b) else R[c][3]))
    f=lambda x:('%.4f'%x).rstrip('0').rstrip('.')
    # 서류끼리
    for x in d['bad']: add('A15',*x)
    if h['free'] not in('Y','N'): add('A15',S_INV,'B11','무상 여부','Y나 N이 아님 '+h['free'])
    for l in d['inv']:
        t=by[l['m']]
        if brand(l['br'])!=t['br']: add('A15',S_INV,'D%d'%l['r'],l['m'],'한 자재에 상표가 둘')
        if l['o']!=t['o']: add('A15',S_INV,'I%d'%l['r'],l['m'],'한 자재에 원산지가 둘')
    for nm,L,c in((S_INV,d['inv'],'F'),(S_PK,d['pk'],'C'),(S_ERP,d['er'],'E')):
        for x in L:
            if x['u'] not in UNIT: add('A15',nm,'%s%d'%(c,x['r']),x['m'],'모르는 단위 '+x['u'])
    for t in M:
        if not t['pk']: add('A1',S_INV,'B%d'%t['r'],t['m'],'포장명세서에 없음')
        if t['e'] is None: add('A1',S_INV,'B%d'%t['r'],t['m'],'ERP 출고에 없음')
    for nm,L,c in((S_PK,d['pk'],'A'),(S_ERP,d['er'],'B')):
        for x in L:
            if x['m'] not in by: add('A1',nm,'%s%d'%(c,x['r']),x['m'],'송장에 없음')
    for t in M:
        for nm,L,c in((S_PK,d['pk'],'B'),(S_ERP,d['er'],'D')):
            X=[x for x in L if x['m']==t['m']]
            if X:
                q=0.;same=True;su=True
                for x in X:
                    bu,bq=base(x['q'],x['u']); q+=bq; same=same and bu==t['bu']; su=su and x['u']==t['u']
                if not same: add('A2',nm,'%s%d'%(c,X[0]['r']),t['m'],'단위가 송장과 다름')
                elif not near(q,t['bq'],0 if su else t['bq']*.001): add('A2',nm,'%s%d'%(c,X[0]['r']),t['m'],'송장 %s / %s %s %s'%(f(rnd(t['bq']/(ud:=base(1,t['u'])[1] if su else 1),2)),nm,f(rnd(q/ud,2)),t['u'] if su else t['bu']),q,t['bq'])
    for l in d['inv']:
        if l['a']<=0: add('A10',S_INV,'H%d'%l['r'],l['m'],'금액이 비었거나 0')
        elif not near(rnd(l['q']*l['p'],2),l['a'],.011): add('A3',S_INV,'H%d'%l['r'],l['m'],'계산 %s / 송장 %s'%(f(rnd(l['q']*l['p'],2)),f(l['a'])),l['q']*l['p'],l['a'])
        if not near(l['p'],by[l['m']]['p'],0) : add('A13',S_INV,'G%d'%l['r'],l['m'],'단가 %s / %s'%(f(by[l['m']]['p']),f(l['p'])),l['p'],by[l['m']]['p'])
    s=sum(l['a'] for l in d['inv'])
    if not near(s,h['tot'],.011): add('A4',S_INV,'B12','합계','줄 합계 %s / 총금액 %s'%(f(rnd(s,2)),f(h['tot'])),s,h['tot'])
    for l in d['inv']:
        o=[e['o'] for e in d['er'] if e['m']==l['m'] and e['o']!=l['o']]
        if o: add('A5',S_INV,'I%d'%l['r'],l['m'],'송장 %s / ERP %s'%(l['o'],o[0]))
    for t in M:
        e=t['e']
        if e:
            for z in d['er']:
                if z['m']==t['m']:
                    w=hsmust(z) or ('같은 자재의 세번이 둘' if z['hs']!=e['hs'] else '')
                    if w: add('A6',S_ERP,'F%d'%z['r'],t['m'],w)
            if e['g']>0 and e['w']>0 and t['pk'] and t['bu']=='M':
                k=t['bq']*e['w']*.0254*e['g']/1000
                if not near(t['nw'],k,k*.1): add('A7',S_PK,'E%d'%t['pk'][0]['r'],t['m'],'계산 %s / 포장명세서 %s KG'%(f(rnd(k,1)),f(rnd(t['nw'],1))),t['nw'],k)
    for p in d['pk']:
        if p['gw']<p['nw']-1e-9: add('A8',S_PK,'F%d'%p['r'],p['m'],'총중량 %s < 순중량 %s'%(f(p['gw']),f(p['nw'])))
    for k,cell,nm,tol in(('gw','B7','총중량',.051),('nw','B6','순중량',.051)):
        s=sum(p[k] for p in d['pk'])
        if not near(s,ph[k],tol): add('A8',S_PK,cell,nm+' 합계','줄 합계 %s / 적힌 값 %s'%(f(rnd(s,1)),f(ph[k])),s,ph[k])
    s=sum(p['box'] for p in d['pk'])
    if not near(s,ph['box'],0): add('A9',S_PK,'B4','포장개수 합계','줄 합계 %s / 적힌 값 %s%s'%(f(s),f(ph['box']),' (팔레트 수와 같음)' if ph['box']==ph['pal'] else ''))
    if h['inco'] not in INCO: add('A11',S_INV,'B7','인도조건','없는 부호 '+h['inco'])
    if d['fx'].get(h['cur'],0)<=0: add('A11',S_INV,'B8','통화','환율표에 없음 '+h['cur'])
    if h['inco'] in INCO:
        if h['inco']=='FOB':
            if h['fr']+h['ins']>0: add('A12',S_INV,'B9','운임, 보험료','FOB인데 운임이나 보험료가 있음')
        elif h['inco'] in CTERM:
            if h['fr']<=0: add('A12',S_INV,'B9','운임',h['inco']+'인데 운임이 없음')
            if h['inco'] in('CIF','CIP') and h['ins']<=0: add('A12',S_INV,'B10','보험료',h['inco']+'인데 보험료가 없음')
        else: add('A12',S_INV,'B7','인도조건',h['inco']+'는 FOB로 환산할 비용을 관세사와 확인')
    if ph['no']!=h['no']: add('A14',S_PK,'B3','송장번호','송장 %s / 포장명세서 %s'%(h['no'],ph['no']))
    if not dec['row'] and not dec['lan']: return F
    # 신고서와 서류
    D=dec['h']; g=draft(d)['h']; fx=g['fx']
    if D['no']!=h['no']: add('B16',S_DEC,'B3','송품장부호','송장 %s / 신고서 %s'%(h['no'],D['no']))
    if D['buyer'].upper()!=h['buyer'].upper(): add('B23',S_DEC,'B4','구매자','송장 %s / 신고서 %s'%(h['buyer'],D['buyer']))
    if D['dest'].upper()!=h['dest']: add('B1',S_DEC,'B5','목적국','송장 %s / 신고서 %s'%(h['dest'],D['dest']))
    if D['deal']!=g['deal']: add('B2',S_DEC,'B6','거래구분','서류로는 %s / 신고서 %s'%(g['deal'],D['deal']))
    if (h['free']=='Y')!=(D['pay'].upper() in('PT','GN')): add('B3',S_DEC,'B7','결제방법','무상 여부 %s / 신고서 %s'%(h['free'],D['pay']))
    if D['inco'].upper()!=h['inco'] or D['cur'].upper()!=h['cur']: add('B22',S_DEC,'B8','인도조건, 통화','송장 %s %s / 신고서 %s %s'%(h['inco'],h['cur'],D['inco'],D['cur']))
    if not near(D['amt'],g['amt'],.011): add('B22',S_DEC,'B10','결제금액','송장 %s / 신고서 %s'%(f(g['amt']),f(D['amt'])),D['amt'],g['amt'])
    for k,c,cell,nm,tol in(('fr','B20','B12','운임',1),('ins','B21','B13','보험료',1),('gw','B17','B15','총중량',.051),('box','B18','B16','총포장개수',0)):
        if not near(D[k],g[k],tol): add(c,S_DEC,cell,nm,'서류로는 %s / 신고서 %s'%(f(g[k]),f(D[k])),D[k] if c=='B17' else 0,g[k])
    if not near(D['fx'],fx,.005): add('B24',S_DEC,'B11','환율','환율표 %s / 신고서 %s'%(f(fx),f(D['fx'])))
    s=sum(l['krw'] for l in dec['lan'])
    if not near(D['krw'],s,1): add('B19',S_DEC,'B14','총신고가격','란 합계 %s / 신고서 %s'%(f(s),f(D['krw'])),D['krw'],s)
    elif not near(D['krw'],g['krw'],len(dec['lan'])+len(M)): add('B19',S_DEC,'B14','총신고가격','서류로는 %s / 신고서 %s'%(f(g['krw']),f(D['krw'])),D['krw'],g['krw'])
    seen=set(); lans={l['i'] for l in dec['lan']}
    for r in dec['row']:
        t=by.get(r['m']); w='%s란 %s'%(r['i'],r['m'])
        if t is None or r['m'] in seen: add('B5',S_ROW,'C%d'%r['r'],w,'송장에 없거나 두 번 적힘'); continue
        seen.add(r['m'])
        if r['i'] not in lans: add('B4',S_ROW,'A%d'%r['r'],w,'란 표에 없는 란')
        if r['nm'].upper()!=t['nm'].upper(): add('B25',S_ROW,'D%d'%r['r'],w,'송장 %s / 신고서 %s'%(t['nm'],r['nm']))
        if r['u']!=t['u'] or not near(r['q'],t['q'],.0001): add('B6',S_ROW,'E%d'%r['r'],w,'송장 %s %s / 신고서 %s %s'%(f(t['q']),t['u'],f(r['q']),r['u']),r['q'],t['q'])
        if not near(r['p'],t['p'],.000001): add('B7',S_ROW,'G%d'%r['r'],w,'송장 %s / 신고서 %s'%(f(t['p']),f(r['p'])),r['p'],t['p'])
        if not near(r['a'],t['a'],.011): add('B8',S_ROW,'H%d'%r['r'],w,'송장 %s / 신고서 %s'%(f(t['a']),f(r['a'])),r['a'],t['a'])
    for t in M:
        if t['m'] not in seen: add('B5',S_INV,'B%d'%t['r'],t['m'],'신고서에 없음')
    tot=sum(t['a'] for t in M); off=offset(h,fx); used={}
    for l in dec['lan']:
        T=[];nr=0
        for r in dec['row']:
            if r['i']==l['i']:
                nr+=1
                if r['m'] in by and by[r['m']] not in T: T.append(by[r['m']])
        w=l['i']+'란'
        if not T: 
            if nr==0: add('B4',S_DEC,'A%d'%l['r'],w,'행이 없는 란')
            continue
        k=dockey(T[0]); mix=[t['m'] for t in T if dockey(t)!=k]
        if mix: add('B4',S_DEC,'A%d'%l['r'],w,'나눠야 할 자재가 한 란에 있음: '+mix[0])
        elif k in used: add('B4',S_DEC,'A%d'%l['r'],w,used[k]+'란과 합쳐야 함')
        else: used[k]=l['i']
        if l['hs'] not in [dockey(t)[0] for t in T]: add('B9',S_DEC,'B%d'%l['r'],w,'ERP %s / 신고서 %s'%(k[0],l['hs']))
        if l['nm'].upper() not in [dockey(t)[1].upper() for t in T]: add('B10',S_DEC,'C%d'%l['r'],w,'ERP %s / 신고서 %s'%(k[1],l['nm']))
        if l['br'].upper() not in [dockey(t)[2] for t in T]: add('B11',S_DEC,'D%d'%l['r'],w,'송장 %s / 신고서 %s'%(k[2],l['br'] or '빈칸'))
        if l['o'] not in [dockey(t)[3] for t in T]: add('B12',S_DEC,'G%d'%l['r'],w,'송장 %s / 신고서 %s'%(k[3],l['o']))
        nw=rnd(sum(t['nw'] for t in T),1); am=sum(t['a'] for t in T); kr=cut(am*fx-(off*am/tot if tot else 0)); bx=sum(t['box'] for t in T)
        if not near(l['nw'],nw,.051): add('B13',S_DEC,'E%d'%l['r'],w,'포장명세서 %s / 신고서 %s'%(f(nw),f(l['nw'])),l['nw'],nw)
        if not near(l['krw'],kr,1): add('B14',S_DEC,'F%d'%l['r'],w,'계산 %s / 신고서 %s'%(f(kr),f(l['krw'])),l['krw'],kr)
        if not near(l['box'],bx,0): add('B15',S_DEC,'H%d'%l['r'],w,'포장명세서 %s / 신고서 %s'%(f(bx),f(l['box'])))
    return F

def score(F):
    """신고서 한 건의 예상 점수. 같은 칸은 한 번, 결제금액이나 운임 때문에 바뀐 2란 이하 신고가격은 빼고, 란마다 72점, 한 건 500점까지(고시 제8조)"""
    s={}; pay=any(x['c'] in('A4','A12','B20','B21','B22') for x in F)
    for x in F:
        if pay and x['c']=='B14' and x['cell']!='F19': continue
        k=(x['s'],x['cell']); s.setdefault(k,[0,'']); 
        if x['pt']>s[k][0]: s[k][0]=x['pt']
        if x['s']==S_ROW or (x['s']==S_DEC and int(x['cell'][1:])>=19): s[k][1]=x['who'].split('란')[0]
    lan={}
    for p,n in s.values(): lan[n]=lan.get(n,0)+p
    return min(500,sum(min(72,v) if n else v for n,v in lan.items()))
