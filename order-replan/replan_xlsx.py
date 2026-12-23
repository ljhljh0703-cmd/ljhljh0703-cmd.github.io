# 오더 변경 엑셀을 받아 배정안을 엑셀로 낸다: python3 replan_xlsx.py 입력.xlsx 결과.xlsx (빈 양식: --양식 양식.xlsx)
import datetime as dt,json,re,sys
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill
from openpyxl.utils import get_column_letter
from plan import *
COL=['오더','바이어','스타일','품목','소재','기존 수량(천 벌)','바뀐 수량(천 벌)','기본 티 환산','단가(달러)','기준 원가(달러)','미국 도착 납기','기존 공장','원단 위치','생산 가능 시기','추가 원단 입고','역내 원사','나눠 만들기','벌당 무게(kg)']
KEY=['id','buyer','style','type','fiber','had','qty','w','fob','cost','due','plan','fabric','start','addp','yarn','split','kg']
SITE=['공장','나라 코드','중미 협정','원가 계수','해상 운임(kg당)','항공 운임(kg당)','해상 일수']
COND=[('관세 분담(우리 몫, %)','share',0,100),('지연 벌금(단가의 %)','lateRate',0,100),('공장 옮김 비용(벌당 달러)','moveCost',0,10),('공장 옮길 때 준비(보름 수)','movePeriods',0,12),('납기 허용 지연(일)','lateMaxDays',0,60),('출고와 통관(일)','handlingDays',0,60),('항공 운송(일)','airDays',1,30),('한 오더를 나눌 공장 수','maxSites',1,5)]
NAME={'stay':'기존 배정 유지','profit':'이익 우선','landed':'바이어 원가 우선','due':'납기 우선'}
def head(ws,row):
    ws.append(row)
    for c in ws[ws.max_row]: c.font=Font(bold=True); c.fill=PatternFill('solid',fgColor='E3F0EE')
def fit(ws):
    for i,col in enumerate(ws.columns,1): ws.column_dimensions[get_column_letter(i)].width=max(8,min(28,max(sum(2 if ord(ch)>127 else 1 for ch in str(c.value if c.value is not None else '')) for c in col)+2))
    ws.freeze_panes='A2'
def template(d,path):
    wb=Workbook(); ws=wb.active; ws.title='오더'; head(ws,COL); P=d['periods']; N=lambda k:d['sites'][k]['name'] if k else None
    for o in d['orders']:
        v=dict(o,had=o['qty'],due=D(o['due']),plan=N(o['plan']),fabric=N(o['fabric']),start=P[o['start']],addp=P[min(len(P)-1,o['start']+d['addPeriods'])],yarn='예' if o['yarn'] else '아니오',split='예' if o['split'] else '아니오')
        if o['id']=='A-101': v.update(qty=90,due=D('2027-03-10'))
        ws.append([v[k] for k in KEY])
    fit(ws); ws=wb.create_sheet('기간'); head(ws,['이름','끝나는 날'])
    for a,b in zip(P,d['periodEnd']): ws.append([a,D(b)])
    fit(ws); ws=wb.create_sheet('공장'); head(ws,SITE)
    for s in d['sites'].values(): ws.append([s['name'],s['nation'],'예' if s['cafta'] else '아니오',s['cf'],s['sea'],s['air'],s['transit']])
    fit(ws); ws=wb.create_sheet('공장 능력'); head(ws,['공장','품목','구분']+P)
    for s in d['sites'].values():
        for t in s['cap']: ws.append([s['name'],t,'능력']+s['cap'][t]); ws.append([s['name'],t,'진행 중']+s['used'][t])
    fit(ws); ws=wb.create_sheet('승인 공장'); head(ws,['바이어','공장'])
    for b,a in d['approved'].items():
        for x in a: ws.append([b,N(x)])
    fit(ws); ws=wb.create_sheet('관세'); head(ws,['적용일','이름','구분','대상','세율'])
    for f,v in d['mfn'].items(): ws.append([None,'기본 관세','소재',f,v])
    for t in d['tariff']:
        for c,v in (t.get('rate') or t['add']).items(): ws.append([D(t['from']),t['label'],'나라 세율' if 'rate' in t else '나라 추가',c,v])
    for c in ws['E'][1:]: c.number_format='0.0%'
    fit(ws); ws=wb.create_sheet('조건'); head(ws,['항목','값'])
    for n,k,_,_ in COND: ws.append([n,{'share':25,'lateRate':d['lateRate']*100}.get(k,d.get(k))])
    fit(ws); wb.save(path)
def read(path):
    wb=load_workbook(path,data_only=True); err=[]; need={'오더':COL,'기간':['이름','끝나는 날'],'공장':SITE,'공장 능력':['공장','품목','구분'],'승인 공장':['바이어','공장'],'관세':['적용일','이름','구분','대상','세율'],'조건':['항목','값']}
    for t,w in need.items():
        if t not in wb.sheetnames: err.append(f'{t} 시트가 없음'); continue
        got=[c.value for c in wb[t][1]]; err+=[f'{t} 시트 {get_column_letter(i+1)}1: "{x}" 자리에 "{got[i] if i<len(got) else ""}"' for i,x in enumerate(w) if i>=len(got) or got[i]!=x]
    if err: return None,None,err
    def rows(t): return [(n,list(r)) for n,r in enumerate(wb[t].iter_rows(min_row=2,values_only=True),2) if any(v not in(None,'') for v in r)]
    def bad(t,n,i,why): err.append(f'{t} 시트 {get_column_letter(i+1)}{n}: {why}')
    def num(t,n,i,v,lo,hi):
        if isinstance(v,(int,float)) and not isinstance(v,bool) and lo<=v<=hi: return v
        bad(t,n,i,f'"{"" if v is None else v}" 대신 {lo}에서 {hi} 사이 숫자'); return lo
    def day(t,n,i,v):
        if isinstance(v,dt.datetime): return v.date().isoformat()
        m=re.fullmatch(r'\s*(\d{4})[-./](\d{1,2})[-./](\d{1,2})\s*',str(v or ''))
        try: return dt.date(*map(int,m.groups())).isoformat()
        except (AttributeError,ValueError): bad(t,n,i,f'"{v or ""}" 대신 날짜(예 2027-03-25)'); return '2027-01-01'
    def one(t,n,i,v,ok):
        if v in ok: return v
        bad(t,n,i,f'"{"" if v is None else v}" 대신 {", ".join(map(str,ok))} 가운데 하나'); return None
    d=dict(periods=[],periodEnd=[],sites={},mfn={},tariff=[],approved={},orders=[],addPeriods=1)
    for n,r in rows('기간'): d['periods'].append(str(r[0])); d['periodEnd'].append(day('기간',n,1,r[1]))
    if d['periodEnd']!=sorted(set(d['periodEnd'])): err.append('기간 시트: 끝나는 날이 순서대로가 아님')
    P=d['periods']
    for n,r in rows('공장'): d['sites'][r[0]]=dict(name=r[0],nation=r[1],cafta=one('공장',n,2,r[2],['예','아니오'])=='예',cf=num('공장',n,3,r[3],.3,3),sea=num('공장',n,4,r[4],0,50),air=num('공장',n,5,r[5],0,100),transit=num('공장',n,6,r[6],0,90),cap={},used={})
    S=list(d['sites'])
    got=[c.value for c in wb['공장 능력'][1]][3:3+len(P)]
    if got!=P: err.append('공장 능력 시트 D1부터: 기간 시트의 이름과 순서가 다름')
    for n,r in rows('공장 능력'):
        s=one('공장 능력',n,0,r[0],S); k=one('공장 능력',n,2,r[2],['능력','진행 중']); v=[num('공장 능력',n,3+i,(r[3:]+[None]*len(P))[i],0,100000) for i in range(len(P))]
        if s and k: d['sites'][s]['cap' if k=='능력' else 'used'][r[1]]=v
    for s,x in d['sites'].items():
        for t in x['cap']: x['used'].setdefault(t,[0]*len(P))
    types=sorted({t for x in d['sites'].values() for t in x['cap']})
    for n,r in rows('승인 공장'):
        s=one('승인 공장',n,1,r[1],S)
        if s: d['approved'].setdefault(r[0],[]).append(s)
    T={}
    for n,r in rows('관세'):
        k=one('관세',n,2,r[2],['소재','나라 세율','나라 추가']); v=num('관세',n,4,r[4],0,1)
        if k=='소재': d['mfn'][r[3]]=v
        elif k: T.setdefault((day('관세',n,0,r[0]),r[1],'rate' if k=='나라 세율' else 'add'),{})[r[3]]=v
    d['tariff']=[{'from':a,'label':b,k:v} for (a,b,k),v in sorted(T.items(),key=lambda x:x[0][0])]
    C={r[0]:(n,r[1]) for n,r in rows('조건')}
    for name,k,lo,hi in COND:
        if name not in C: err.append(f'조건 시트: "{name}" 줄이 없음'); continue
        d[k]=num('조건',C[name][0],1,C[name][1],lo,hi)
    for k in('movePeriods','maxSites'): d[k]=int(d.get(k,1))
    share=d.pop('share',25)/100; d['lateRate']=d.get('lateRate',0)/100; seen=set()
    for n,r in rows('오더'):
        o=dict(zip(KEY,r)); t='오더'; i=KEY.index
        if not o['id'] or o['id'] in seen: bad(t,n,0,f'오더 번호가 비었거나 겹침 "{o["id"] or ""}"')
        seen.add(o['id']); one(t,n,1,o['buyer'],list(d['approved'])); one(t,n,3,o['type'],types); one(t,n,4,o['fiber'],list(d['mfn']))
        for k,lo,hi in(('had',0,5000),('qty',0,5000),('w',.1,10),('fob',.1,500),('cost',.1,500),('kg',.01,5)): o[k]=num(t,n,i(k),o[k],lo,hi)
        o['due']=day(t,n,i('due'),o['due']); o['plan']=one(t,n,i('plan'),o['plan'],S) if o['plan'] else None; o['fabric']=one(t,n,i('fabric'),o['fabric'],S) if o['fabric'] else None
        a=one(t,n,i('start'),o['start'],P); b=one(t,n,i('addp'),o['addp'] or o['start'],P); o['start']=P.index(a) if a else 0; o['add']=max(0,P.index(b)-o['start']) if b else 0
        o['yarn']=one(t,n,i('yarn'),o['yarn'],['예','아니오'])=='예'; o['split']=one(t,n,i('split'),o['split'],['예','아니오'])=='예'
        if o['qty']>0: d['orders'].append(o)
    return d,share,err
def run(src,out):
    d,share,err=read(src)
    if err: print('고칠 칸 '+str(len(err))+'개\n'+'\n'.join(err)); return 1
    O={o['id']:o for o in d['orders']}; wb=Workbook(); ws=wb.active; ws.title='비교'; head(ws,['배정안','이익(천 달러)','유지 대비','바이어 도착 원가(벌당)','늦는 물량','항공','공장 옮김','못 받음']); base=None
    for g in NAME:
        _,rows=solve(d,share,'due' if g=='stay' else g,g=='stay'); s=summary(rows,d); base=s['profit'] if base is None else base
        ws.append([NAME[g],round(s['profit'],1),round(s['profit']-base,1),round(s['unit'],3)]+[round(s[k],1) for k in('late','air','moved','none')])
        w=wb.create_sheet(NAME[g]); head(w,['오더','바이어','스타일','공장','생산 시기','운송','수량(천 벌)','납기까지 여유(일)','관세율','생산 원가','관세(벌당)','도착 원가','우리 이익'])
        for x in rows:
            o=O[x['o']]; w.append([o['id'],o['buyer'],o['style']]+(['못 받음','','',x['qty']] if x.get('none') else [x['sid'],d['periods'][x['p']],'항공' if x['mode']=='air' else '해상',round(x['qty'],1),-x['late'],round(x['rate'],4)]+[round(x[k],2) for k in('make','duty','landed','profit')]))
        for c in w['I'][1:]: c.number_format='0.0%'
        fit(w)
    fit(ws); wb.save(out); print('저장',out); return 0
if __name__=='__main__':
    a=sys.argv[1:]
    if len(a)!=2: sys.exit('쓰는 법: python3 replan_xlsx.py 입력.xlsx 결과.xlsx, 빈 양식은 python3 replan_xlsx.py --양식 양식.xlsx')
    template(json.load(open('data.json')),a[1]) if a[0]=='--양식' else sys.exit(run(*a))
