# 엑셀 양식에 잘못된 값을 한 칸씩 넣어 고칠 칸을 짚는지, 공장과 기간을 늘려도 도는지 본다
import datetime as dt,subprocess,sys
from openpyxl import load_workbook
import replan_xlsx as R
B='오더변경_양식.xlsx'; F='/tmp/x_in.xlsx'; ok=n=0
def go(name,f,want):
    global ok,n; wb=load_workbook(B); f(wb); wb.save(F); p=subprocess.run([sys.executable,'replan_xlsx.py',F,'/tmp/x_out.xlsx'],capture_output=True,text=True); n+=1
    good=not p.stderr and ((p.returncode==0) if want is None else (p.returncode==1 and want in p.stdout)); ok+=good; print('맞음' if good else '틀림',name,'|',(p.stdout.strip().split('\n')[1:2] or p.stdout.strip().split('\n'))[0],p.stderr[-200:])
def put(s,c,v): return lambda wb:wb[s].__setitem__(c,v)
for a in[('수량 90000','오더','G2',90000,'G2'),('단가 $3.4','오더','I2','$3.4','I2'),('단가 빈칸','오더','I2',None,'I2'),('단가 음수','오더','I2',-1,'I2'),('소재 레이온','오더','E2','레이온','E2'),('품목 우븐','오더','D2','우븐','D2'),('납기 빈칸','오더','K2',None,'K2'),('납기 3월말','오더','K2','3월말','K2'),('오더 겹침','오더','A3','A-101','A3'),('관세 12.5','관세','E4',12.5,'E4'),('없는 공장','오더','L2','미얀마','L2'),('열 이름 바뀜','오더','G1','수량','G1'),('조건 글자','조건','B2','이십오','B2'),('없는 바이어','오더','B2','바이어 Z','B2')]: go(a[0],put(*a[1:4]),a[4])
go('납기 2027/03/25',put('오더','K2','2027/03/25'),None); go('수량 63.2',put('오더','G2',63.2),None); go('취소(수량 0)',put('오더','G3',0),None)
def site(wb):
    wb['공장'].append(['엘살바도르','SV','예',1.06,.5,4.4,9]); p=[c.value for c in wb['공장 능력'][1]][3:]; wb['공장 능력'].append(['엘살바도르','니트','능력']+[40]*len(p)); wb['공장 능력'].append(['엘살바도르','니트','진행 중']+[20]*len(p)); wb['승인 공장'].append(['바이어 A','엘살바도르']); wb['관세'].append([dt.date(2026,7,24),'무역법 301조','나라 세율','SV',.1])
go('공장 추가',site,None)
def per(wb):
    wb['기간'].append(['5월 상',dt.date(2027,5,15)]); w=wb['공장 능력']; w.cell(1,12,'5월 상')
    for r in range(2,w.max_row+1): w.cell(r,12,60 if w.cell(r,3).value=='능력' else 10)
go('기간 추가',per,None); print(ok,'/',n)
