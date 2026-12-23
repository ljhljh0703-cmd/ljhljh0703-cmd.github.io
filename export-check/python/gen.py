# 가상 선적 서류와 심은 오류 만들기 (검사 규칙 파일을 불러오지 않음)
import random,copy
FAB=[('KNITTED FABRIC, COTTON, DYED','6006220000',60,40,0,0,'염색'),('KNITTED FABRIC, COTTON, DYED','6006220000',100,0,0,0,'염색'),('KNITTED FABRIC, POLYESTER, DYED','6006320000',35,65,0,0,'염색'),
 ('KNITTED FABRIC, COTTON, YARN DYED','6006230000',95,5,0,0,'색사'),('KNITTED FABRIC, POLYESTER, PRINTED','6006340000',0,100,0,0,'날염'),('KNITTED FABRIC, ELASTIC','6004100000',57,38,0,5,'염색'),('KNITTED FABRIC, ELASTIC','6004100000',0,92,0,8,'염색'),
 ('KNITTED FABRIC, RAYON, DYED','6006420000',40,0,60,0,'염색'),('KNITTED FABRIC, POLYESTER, DYED','6006320000',49,47,0,4,'염색'),('KNITTED FABRIC, RAYON, PRINTED','6006440000',0,30,66,4,'날염')]
TRM=[('WOVEN LABEL','5807101000','PCS',.012,.0004),('PLASTIC BUTTON','9606210000','GRS',1.35,.05),('METAL ZIPPER','9607110000','PCS',.21,.014),('PLASTIC ZIPPER','9607191000','PCS',.13,.009),
 ('SEWING THREAD, POLYESTER','5401102000','CON',1.05,.16),('PRINTED PAPER TAG','4821100000','PCS',.02,.0012),('ELASTIC WOVEN TAPE','5806200000','YD',.045,.006)]
FX={'USD':1412.35,'EUR':1631.2,'JPY':9.42}
DEST=['VN','ID','GT']
def case(rg):
    n=rg.randint(4,9); nf=rg.randint(2,4); I=[];P=[];E=[]
    inco=rg.choice(['FOB','FOB','CIF','CFR','CPT']); free='Y' if rg.random()<.7 else 'N'; no='SW%06d'%rg.randint(260001,269999)
    used=set()
    for i in range(n):
        while 1:
            c=('FB' if i<nf else 'TR')+'%05d'%rg.randint(10000,99999)
            if c not in used: used.add(c);break
        o=rg.choice(['KR','KR','KR','CN']); br=rg.choice(['','','','CLOVER TEX','SAMIL']) if i<nf else rg.choice(['','','YKK','HANA TRIM'])
        if i<nf:
            nm,hs,ct,sy,ry,sp,dy=rg.choice(FAB); g=rg.choice([160,180,200,220,260,300]); w=rg.choice([58,60,64,68,72]); u='YD'; q=rg.randint(800,9000); p=round(rg.uniform(2.1,5.9),2)
            nw=round(q*.9144*w*.0254*g/1000*rg.uniform(.95,1.05),1); box=max(1,round(nw/22)); gw=round(nw*1.02+box*.4,1)
        else:
            nm,hs,u,p0,k=rg.choice(TRM); ct=sy=ry=sp=0;dy='';g=w=None; q={'PCS':rg.randint(30,400)*100,'GRS':rg.randint(40,400),'CON':rg.randint(50,900),'YD':rg.randint(20,200)*100}[u]
            p=round(p0*rg.uniform(.8,1.3),4); nw=max(.5,round(q*k,1)); box=max(1,round(nw/15)) if rg.random()>.25 else 0; gw=round(nw+max(.2,box*.6),1)
        ln=rg.choice([1,1,2]); qs=[q] if ln==1 else [q//3,q-q//3]
        for k2,qq in enumerate(qs): I.append(['ST%03d'%rg.randint(100,999),c,nm.title(),br,qq,u,p,round(qq*p+1e-9,2),o])
        pu,pq=(('M',round(q*.9144,2)) if u=='YD' and rg.random()<.3 else (u,q)); P.append([c,pq,pu,box,nw,gw])
        E.append(['OUT%05d'%rg.randint(1,99999),c,nm,q,u,hs,o,ct or None,sy or None,ry or None,sp or None,dy or None,g,w])
    if sum(x[3] for x in P)==0: P[0][3]=1
    rg.shuffle(P); rg.shuffle(E)
    tot=round(sum(x[7] for x in I),2); cur=rg.choice(['USD','USD','USD','EUR'])
    fr=round(tot*rg.uniform(.02,.05),2) if inco in('CIF','CFR','CPT') else 0; ins=round(tot*.0015,2) if inco=='CIF' else 0
    b=sum(x[3] for x in P)
    return dict(inv=dict(no=no,date='2027-01-%02d'%rg.randint(4,28),buyer='GARMENT FACTORY '+rg.choice('ABC'),dest=rg.choice(DEST),inco=inco,cur=cur,fr=fr,ins=ins,free=free,tot=tot,L=I),
      pk=dict(no=no,box=b,pal=max(1,b//20+1) if b>3 else b+5,nw=round(sum(x[4] for x in P),1),gw=round(sum(x[5] for x in P),1),L=P),er=E,fx=dict(FX))
def pick(rg,L,f=lambda x:True): 
    c=[i for i,x in enumerate(L) if f(x)]; return rg.choice(c) if c else None
# 서류 오류: 이름, 잡아야 할 규칙, 바꾸는 법(대상 자재나 칸 이름을 돌려줌)
def _drop(L,k):
    def f(c,rg): 
        i=rg.randrange(len(c[L]['L']) if L=='pk' else len(c[L])); X=c[L]['L'] if L=='pk' else c[L]; m=X[i][k]
        x=X.pop(i)
        if L=='pk': c['pk']['box']-=x[3]; c['pk']['nw']=round(c['pk']['nw']-x[4],1); c['pk']['gw']=round(c['pk']['gw']-x[5],1)
        return m
    return f
def e_q(c,rg): i=rg.randrange(len(c['pk']['L'])); x=c['pk']['L'][i]; x[1]=round(x[1]*rg.choice([.9,1.05,1.1,.98]),0)+1; return x[0]
def e_q100(c,rg):
    i=rg.randrange(len(c['er'])); x=c['er'][i]; x[3]*=100; return x[1]
def e_unit(c,rg):
    i=pick(rg,c['er'],lambda x:x[4] in('YD','GRS'))
    if i is None: return
    x=c['er'][i]; x[4]={'YD':'M','GRS':'DZ'}[x[4]]; return x[1]
def e_amt(c,rg):
    x=rg.choice(c['inv']['L']); s=str(int(x[7])); o=x[7]
    x[7]=round(x[7]+rg.choice([9,90,-9 if o>20 else 9]),2); c['inv']['tot']=round(c['inv']['tot']+x[7]-o,2); return x[1]
def e_tot(c,rg): c['inv']['tot']=round(c['inv']['tot']*rg.choice([1.01,.99,1.1])+1,2); return '합계'
def e_org(c,rg): x=rg.choice(c['er']); x[6]='CN' if x[6]=='KR' else 'KR'; return x[1]
def e_hs(c,rg):
    i=pick(rg,c['er'],lambda x:x[5][:4]=='6006'); 
    if i is None: return
    x=c['er'][i]; x[5]=x[5][:4]+rg.choice([k for k in '234' if k!=x[5][4]])+x[5][5:]; return x[1]
def e_hs9(c,rg): x=rg.choice(c['er']); x[5]=x[5][:9]; return x[1]
def e_hsel(c,rg):
    i=pick(rg,c['er'],lambda x:x[5][:4]=='6004')
    if i is None: return
    x=c['er'][i]; x[5]='6006320000' if (x[8] or 0)>(x[7] or 0) else '6006220000'; return x[1]
def e_nw(c,rg):
    i=pick(rg,c['pk']['L'],lambda x:x[0][:2]=='FB'); x=c['pk']['L'][i]; n=round(x[4]/2.2046 if rg.random()<.5 else x[4]*10,1)
    c['pk']['nw']=round(c['pk']['nw']+n-x[4],1); g=round(n*1.02+x[3]*.4,1); c['pk']['gw']=round(c['pk']['gw']+g-x[5],1); x[4]=n;x[5]=g; return x[0]
def e_gn(c,rg): x=rg.choice(c['pk']['L']); x[4],x[5]=x[5],x[4]; c['pk']['nw']=round(sum(y[4] for y in c['pk']['L']),1); c['pk']['gw']=round(sum(y[5] for y in c['pk']['L']),1); return x[0]
def e_gsum(c,rg): c['pk']['gw']=round(c['pk']['gw']+rg.choice([10,100,-5]),1); return '총중량 합계'
def e_pal(c,rg): c['pk']['box']=c['pk']['pal']; return '포장개수 합계'
def e_zero(c,rg):
    if c['inv']['free']!='Y': return
    x=rg.choice(c['inv']['L']); c['inv']['tot']=round(c['inv']['tot']-x[7],2); x[6]=x[7]=0; return x[1]
def e_inco(c,rg): c['inv']['inco']=rg.choice(['CNF','C&F','DDU']); return '인도조건'
def e_cur(c,rg): c['inv']['cur']='US'; return '통화'
def e_fr(c,rg):
    h=c['inv']
    if h['inco'] in('CIF','CFR','CPT'): h['fr']=0; return '운임'
    h['fr']=350.; return '운임, 보험료'
def e_price(c,rg):
    m=[x[1] for x in c['inv']['L']]; d=[y for y in m if m.count(y)>1]
    if not d: return
    k=rg.choice(sorted(set(d))); x=[y for y in c['inv']['L'] if y[1]==k][1]; o=x[7]; x[6]=round(x[6]*1.1+.01,4); x[7]=round(x[4]*x[6]+1e-9,2); c['inv']['tot']=round(c['inv']['tot']+x[7]-o,2); return k
def e_no(c,rg): c['pk']['no']=c['pk']['no'][:-2]+c['pk']['no'][-1]+c['pk']['no'][-2] if c['pk']['no'][-1]!=c['pk']['no'][-2] else c['pk']['no'][:-1]; return '송장번호'
def e_term(c,rg): c['inv']['inco']=rg.choice(['EXW','DAP','DDP']); return '인도조건'
def e_sum(c,rg):
    i=pick(rg,c['er'],lambda x:x[1][:2]=='FB' and (x[8] or 0)>=20)
    if i is None: return
    x=c['er'][i]; x[8]-=10; return x[1]
def e_free(c,rg): c['inv']['free']=rg.choice(['무상','YES','']); return '무상 여부'
def e_text(c,rg): x=rg.choice(c['er']); x[3]='확인 중'; return x[1]
DOC=[('포장명세서에서 자재 빠짐','A1',_drop('pk',0)),('ERP 출고에서 자재 빠짐','A1',_drop('er',1)),('수량 다름','A2',e_q),('수량 100배','A2',e_q100),('단위 잘못 적음','A2',e_unit),('줄 금액 틀림','A3',e_amt),('총금액 틀림','A4',e_tot),
 ('원산지 다름','A5',e_org),('면과 합성섬유 세번 바뀜','A6',e_hs),('세번 자리 빠짐','A6',e_hs9),('스판 원단 세번 틀림','A6',e_hsel),('순중량 단위 착오','A7',e_nw),('순중량과 총중량 바뀜','A8',e_gn),('총중량 합계 틀림','A8',e_gsum),
 ('팔레트 수를 포장개수로 적음','A9',e_pal),('무상 자재 금액 0','A10',e_zero),('인도조건 부호 틀림','A11',e_inco),('통화 부호 틀림','A11',e_cur),('운임이 인도조건과 안 맞음','A12',e_fr),('같은 자재 단가 둘','A13',e_price),('송장번호 틀림','A14',e_no),('FOB 환산이 필요한 인도조건','A12',e_term),('혼용률 합이 100%가 아님','A6',e_sum),('수량 칸에 글자','A15',e_text),('무상 여부를 말로 적음','A15',e_free)]
# 신고서 오류: 완성된 신고서(h, lan, row)를 바꾼다. 돌려주는 값은 (시트, 대상)
def _h(k,f):
    def g(D,c,rg):
        v=f(D['h'][k],c,rg)
        if v is None or v==D['h'][k]: return
        D['h'][k]=v; return 'h'
    return g
def _l(j,f,cond=lambda l:True):
    def g(D,c,rg):
        i=pick(rg,D['lan'],cond)
        if i is None: return
        l=D['lan'][i]; v=f(l[j],c,rg)
        if v==l[j]: return
        if j==5: D['h']['krw']+=v-l[5]
        l[j]=v; return '%s란'%l[0]
    return g
def _r(j,f):
    def g(D,c,rg): r=rg.choice(D['row']); r[j]=f(r[j],c,rg); return r[2]
    return g
def d_merge(D,c,rg):
    if len(D['lan'])<2: return
    i=rg.randrange(1,len(D['lan'])); x=D['lan'][i]; y=D['lan'][0]
    for r in D['row']:
        if r[0]==x[0]: r[0]=y[0]
    y[4]=round(y[4]+x[4],1); y[5]+=x[5]; y[7]+=x[7]; D['lan'].pop(i); return '%s란'%y[0]
def d_drop(D,c,rg): return D['row'].pop(rg.randrange(len(D['row'])))[2]
DEC=[('구매자 틀림','B23',_h('buyer',lambda v,c,rg:v[:-1]+('B' if v[-1]!='B' else 'C'))),('목적국 틀림','B1',_h('dest',lambda v,c,rg:rg.choice([x for x in ['VN','ID','GT','US'] if x!=v]))),('거래구분 틀림','B2',_h('deal',lambda v,c,rg:'11' if v=='29' else '29')),('결제방법 틀림','B3',_h('pay',lambda v,c,rg:'TT' if v=='PT' else 'PT')),
 ('나눠야 할 란을 합침','B4',d_merge),('행 빠짐','B5',d_drop),('신고 수량 틀림','B6',_r(4,lambda v,c,rg:v+rg.choice([10,100]))),('신고 수량 100배','B6',_r(4,lambda v,c,rg:v*100)),('신고 단위 틀림','B6',_r(5,lambda v,c,rg:'M' if v=='YD' else 'KG')),('신고 단가 틀림','B7',_r(6,lambda v,c,rg:round(v+.1,4))),
 ('신고 금액 틀림','B8',_r(7,lambda v,c,rg:round(v+90,2))),('신고 세번 틀림','B9',_l(1,lambda v,c,rg:v[:5]+('3' if v[5]!='3' else '4')+v[6:])),('신고 품명 틀림','B10',_l(2,lambda v,c,rg:'FABRIC')),('상표 빈칸','B11',_l(3,lambda v,c,rg:'',lambda l:l[3]=='NO')),
 ('신고 원산지 틀림','B12',_l(6,lambda v,c,rg:'CN' if v=='KR' else 'KR')),('신고 순중량 틀림','B13',_l(4,lambda v,c,rg:round(v+5,1))),('운임을 안 뺀 신고가격','B14',_l(5,None)),('란 포장개수 틀림','B15',_l(7,lambda v,c,rg:v+1)),
 ('신고 송품장부호 틀림','B16',_h('no',lambda v,c,rg:v[:-1])),('신고 총중량에 순중량 적음','B17',_h('gw',lambda v,c,rg:round(sum(x[4] for x in c['pk']['L']),1))),('신고 총포장개수에 팔레트 수','B18',_h('box',lambda v,c,rg:c['pk']['pal'])),
 ('총신고가격 틀림','B19',_h('krw',lambda v,c,rg:v+rg.choice([1000,10000]))),('운임을 외화로 적음','B20',_h('fr',lambda v,c,rg:c['inv']['fr'] if v else None)),('보험료를 외화로 적음','B21',_h('ins',lambda v,c,rg:c['inv']['ins'] if v else None)),
 ('결제금액에서 운임을 뺌','B22',_h('amt',lambda v,c,rg:round(v-c['inv']['fr'],2) if c['inv']['fr'] else round(v+100,2)))]
def _krw(D,c,rg):
    h=c['inv']
    if not h['fr']: return
    fx=c['fx'][h['cur']]; tot=h['tot']; d=0
    for l in D['lan']:
        am=sum(r[7] for r in D['row'] if r[0]==l[0]); v=int(am*fx); d+=v-l[5]; l[5]=v
    D['h']['krw']+=d; return '%s란'%D['lan'][0][0]
DEC+=[('신고서 환율 틀림','B24',_h('fx',lambda v,c,rg:round(v*rg.choice([.98,1.03]),2))),('거래품명 틀림','B25',_r(3,lambda v,c,rg:'Fabric'))]
DEC=[(a,b,_krw if b=='B14' else f) for a,b,f in DEC]

# 규칙이 못 보는 오류(한계를 재려고 심는다)
def m_trim(c,rg):
    i=pick(rg,c['er'],lambda x:x[1][:2]=='TR')
    if i is None: return
    x=c['er'][i]; x[5]='6217100000'; return x[1]
def m_all(c,rg):
    l=rg.choice(c['inv']['L']); m=l[1]
    for x in c['inv']['L']:
        if x[1]==m: o=x[7]; x[4]+=100; x[7]=round(x[4]*x[6]+1e-9,2); c['inv']['tot']=round(c['inv']['tot']+x[7]-o,2); add=1
    n=sum(1 for x in c['inv']['L'] if x[1]==m)*100
    for x in c['pk']['L']:
        if x[0]==m: x[1]=round(x[1]+n*(.9144 if x[2]=='M' else 1),2)
    for x in c['er']:
        if x[1]==m: x[3]+=n
    if m[:2]=='FB' and sum(x[4] for x in c['inv']['L'] if x[1]==m)<3000: return
    return m
def m_nw(c,rg):
    i=pick(rg,c['pk']['L'],lambda x:x[0][:2]=='TR')
    if i is None: return
    x=c['pk']['L'][i]; x[4]=round(x[4]*.8,1); c['pk']['nw']=round(sum(y[4] for y in c['pk']['L']),1); return x[0]
def m_price(c,rg):
    l=rg.choice(c['inv']['L']); m=l[1]
    for x in c['inv']['L']:
        if x[1]==m: o=x[7]; x[6]=round(x[6]*1.2,4); x[7]=round(x[4]*x[6]+1e-9,2); c['inv']['tot']=round(c['inv']['tot']+x[7]-o,2)
    return m
def m_mix(c,rg):
    i=pick(rg,c['er'],lambda x:x[5][:4]=='6006'); 
    if i is None: return
    x=c['er'][i]; x[5]='6006320000' if x[5][4]!='3' else '6006220000'; x[7],x[8],x[9],x[10],x[11]=(0,100,0,0,'염색') if x[5][4]=='3' else (100,0,0,0,'염색'); return x[1]
MISS=[('부자재 세번을 엉뚱하게 등록',m_trim),('세 서류가 같은 수량으로 틀림',m_all),('부자재 순중량 20% 적음',m_nw),('단가 자체를 20% 높게 적음',m_price),('혼용률과 세번이 함께 틀림',m_mix)]
