// 수출신고서 채우기와 대조: 엑셀 매크로, Python판과 같은 규칙
(function(g){
const S=['송장','포장명세서','ERP 출고','환율','신고서','신고서 행'],[INV,PK,ERP,FX,DEC,ROW]=S;
const INCO='EXW,FAS,FCA,FOB,CFR,CIF,CPT,CIP,DAP,DPU,DDP'.split(','),CT=['CFR','CPT','CIF','CIP'];
const AL={YDS:'YD',YARD:'YD',YARDS:'YD',MTR:'M',MTS:'M',PC:'PCS',EA:'PCS',PCE:'PCS',DOZ:'DZ',DZN:'DZ',GROSS:'GRS',GR:'GRS',KGS:'KG',CONE:'CON',CNE:'CON'};
const U={YD:['M',.9144],M:['M',1],PCS:['PCS',1],DZ:['PCS',12],GRS:['PCS',144],KG:['KG',1],CON:['CON',1]};
const PT=c=>c=='A15'||c=='B24'?0:c=='B4'?18:c=='A1'||c=='B5'?10:['A7','A8','A9','A12','A14','B3','B13','B14','B15','B16','B17','B18','B20','B21'].includes(c)?1:5;
const HD=['no','buyer','dest','deal','pay','inco','cur','amt','fx','fr','ins','krw','gw','box'],NUM=['amt','fx','fr','ins','krw','gw','box'];
const txt=v=>v==null?'':String(v).replace(/[\u00a0\r\n\t]/g,' ').replace(/^ +| +$/g,''),up=v=>txt(v).toUpperCase();
const tonum=v=>{if(typeof v=='number')return v;if(typeof v=='string'){const t=v.replace(/[, ]/g,'');if(t&&/^[0-9.-]+$/.test(t)&&!isNaN(Number(t)))return Number(t)}return null},num=v=>tonum(v)??0;
const unit=u=>{u=u.toUpperCase().replace(/[ .]/g,'');return AL[u]||u},code=m=>m.toUpperCase().replace(/ /g,''),brand=b=>b.replace(/ /g,'').toUpperCase()||'NO';
const rnd=(x,n=0)=>{const k=10**n;return x>=0?Math.floor(x*k+.5+1e-7)/k:-rnd(-x,n)},cut=x=>Math.floor(x+1e-6),near=(a,b,t)=>Math.abs(a-b)<=t+1e-9;
const big=(a,b)=>{a=Math.abs(a);b=Math.abs(b);return Math.min(a,b)>0&&Math.max(a,b)/Math.min(a,b)>=100-1e-9},f=x=>x.toFixed(4).replace(/0+$/,'').replace(/\.$/,'');
const base=(q,u)=>U[u]?[U[u][0],q*U[u][1]]:[u,q],sum=(L,k)=>L.reduce((s,x)=>s+x[k],0),L=c=>'ABCDEFGHIJKLMN'[c-1];
function read(wb){
  const c=(s,r,k)=>(wb[s]||{})[L(k)+r],rows=(s,r0,key,n)=>{const o=[];for(let r=r0;r<r0+300;r++){if(txt(c(s,r,key))!=='')o.push([r,Array.from({length:n},(_,i)=>c(s,r,i+1))])}return o},b=(s,r)=>c(s,r,2);
  const h={no:txt(b(INV,3)),buyer:txt(b(INV,5)),dest:up(b(INV,6)),inco:up(b(INV,7)),cur:up(b(INV,8)),fr:num(b(INV,9)),ins:num(b(INV,10)),free:up(b(INV,11)),tot:num(b(INV,12))};
  const inv=rows(INV,15,2,9).map(([r,v])=>({r,m:code(txt(v[1])),nm:txt(v[2]),br:txt(v[3]),q:num(v[4]),u:unit(txt(v[5])),p:num(v[6]),a:num(v[7]),o:up(v[8])}));
  const ph={no:txt(b(PK,3)),box:num(b(PK,4)),pal:num(b(PK,5)),nw:num(b(PK,6)),gw:num(b(PK,7))};
  const pk=rows(PK,10,1,6).map(([r,v])=>({r,m:code(txt(v[0])),q:num(v[1]),u:unit(txt(v[2])),box:num(v[3]),nw:num(v[4]),gw:num(v[5])}));
  const er=rows(ERP,4,2,14).map(([r,v])=>({r,m:code(txt(v[1])),nm:txt(v[2]),q:num(v[3]),u:unit(txt(v[4])),hs:txt(v[5]).replace(/[.-]/g,''),o:up(v[6]),ct:num(v[7]),sy:num(v[8]),ry:num(v[9]),sp:num(v[10]),dy:txt(v[11]),g:num(v[12]),w:num(v[13])}));
  const fx={};for(let r=3;r<23;r++)if(txt(c(FX,r,1)))fx[up(c(FX,r,1))]=num(b(FX,r));
  const bad=[];for(const[s,r0,kc,cols]of[[INV,15,2,[5,7,8]],[PK,10,1,[2,4,5,6]],[ERP,4,2,[4]]])for(let r=r0;r<r0+300;r++){const m=txt(c(s,r,kc));if(m==='')continue;for(const k of cols){const v=c(s,r,k);if(txt(v)!==''&&tonum(v)===null)bad.push([s,L(k)+r,code(m),'숫자가 아님 '+txt(v)]);else if(k==cols[0]&&num(v)<=0)bad.push([s,L(k)+r,code(m),'수량이 0 이하'])}}
  return{h,inv,ph,pk,er,fx,bad}
}
function mats(d){const M=[],ix={};
  for(const l of d.inv){if(!(l.m in ix)){ix[l.m]=M.length;M.push({m:l.m,r:l.r,nm:l.nm,br:brand(l.br),u:l.u,q:0,p:l.p,a:0,o:l.o,e:null,bq:0,bu:''})}
    const t=M[ix[l.m]],[bu,bq]=base(l.q,l.u);t.bq+=bq;t.bu=bu;t.a+=l.a;t.q+=l.u==t.u?l.q:bq/(U[t.u]||['',1])[1]}
  for(const t of M){t.e=d.er.find(e=>e.m==t.m)||null;t.pk=d.pk.filter(p=>p.m==t.m);t.nw=sum(t.pk,'nw');t.box=sum(t.pk,'box')}return M}
function hs(e){const h=e.hs;if(!/^\d{10}$/.test(h))return'10자리 숫자가 아님';const mm=e.sy+e.sp,al=e.ct+mm+e.ry,t=h.slice(0,4);
  if((t!='6004'&&t!='6006')||al<=0)return'';if(!near(al,100,.5))return'혼용률 합이 100%가 아님';if(e.sp>=5)return t=='6004'?'':'탄성사 5% 이상은 6004호';if(t=='6004')return'탄성사 5% 미만은 6006호';
  let k='';if(e.ct>mm+e.ry)k='2';else if(e.ct<mm+e.ry)k=mm>e.ry?'3':mm<e.ry?'4':'';
  if(k&&h[4]!=k)return'가장 많은 섬유가 '+{2:'면이면 6006.2',3:'합성섬유면 6006.3',4:'재생섬유면 6006.4'}[k];
  const dy={표백:'1',염색:'2',색사:'3',날염:'4'}[e.dy]||'';return dy&&h[5]!=dy?'가공이 '+e.dy+'이면 여섯째 자리가 '+dy:''}
const off=(h,fx)=>CT.includes(h.inco)?(h.fr+h.ins)*fx:0,key=t=>[t.e?t.e.hs:'',t.e?t.e.nm:t.nm,t.br,t.o],ks=t=>key(t).join('\u0001');
function draft(d){const h=d.h,fx=d.fx[h.cur]||0,M=mats(d),G=[],ix={};for(const t of M){const k=ks(t);if(!(k in ix)){ix[k]=G.length;G.push([])}G[ix[k]].push(t)}
  const tot=sum(M,'a'),of=off(h,fx),lan=[],row=[];
  G.forEach((T,i)=>{const am=sum(T,'a'),k=key(T[0]);lan.push([i+1,k[0],k[1],k[2],rnd(sum(T,'nw'),1),cut(am*fx-(tot?of*am/tot:0)),k[3],sum(T,'box')]);T.forEach((t,j)=>row.push([i+1,j+1,t.m,t.nm,rnd(t.q,4),t.u,rnd(t.p,6),rnd(t.a,4)]))});
  const y=h.free=='Y';return{h:{no:h.no,buyer:h.buyer,dest:h.dest,deal:y?'29':'11',pay:y?'PT':'TT',inco:h.inco,cur:h.cur,amt:rnd(tot,2),fx,fr:cut(h.fr*fx),ins:cut(h.ins*fx),krw:lan.reduce((s,x)=>s+x[5],0),gw:rnd(sum(d.pk,'gw'),1),box:sum(d.pk,'box')},lan,row}}
function readdec(wb){const a=wb[DEC]||{},b=wb[ROW]||{},h={};HD.forEach((k,i)=>{const v=a['B'+(3+i)];h[k]=NUM.includes(k)?num(v):txt(v)});const lan=[],row=[];
  for(let r=19;r<119;r++)if(txt(a['A'+r]))lan.push({r,i:txt(a['A'+r]),hs:txt(a['B'+r]).replace(/[.-]/g,''),nm:txt(a['C'+r]),br:txt(a['D'+r]),nw:num(a['E'+r]),krw:num(a['F'+r]),o:up(a['G'+r]),box:num(a['H'+r])});
  for(let r=4;r<304;r++)if(txt(b['C'+r]))row.push({r,i:txt(b['A'+r]),m:code(txt(b['C'+r])),nm:txt(b['D'+r]),q:num(b['E'+r]),u:unit(txt(b['F'+r])),p:num(b['G'+r]),a:num(b['H'+r])});return{h,lan,row}}
function check(d,dec){const F=[],h=d.h,M=mats(d),ph=d.ph,by={};M.forEach(t=>by[t.m]=t);
  const add=(c,s,cell,who,msg,a=0,b=0)=>F.push({c,s,cell,who,msg,pt:big(a,b)?50:PT(c)});
  d.bad.forEach(x=>add('A15',...x));if(h.free!='Y'&&h.free!='N')add('A15',INV,'B11','무상 여부','Y나 N이 아님 '+h.free);
  for(const l of d.inv){const t=by[l.m];if(brand(l.br)!=t.br)add('A15',INV,'D'+l.r,l.m,'한 자재에 상표가 둘');if(l.o!=t.o)add('A15',INV,'I'+l.r,l.m,'한 자재에 원산지가 둘')}
  for(const[s,X,c]of[[INV,d.inv,'F'],[PK,d.pk,'C'],[ERP,d.er,'E']])for(const x of X)if(!U[x.u])add('A15',s,c+x.r,x.m,'모르는 단위 '+x.u);
  for(const t of M){if(!t.pk.length)add('A1',INV,'B'+t.r,t.m,'포장명세서에 없음');if(!t.e)add('A1',INV,'B'+t.r,t.m,'ERP 출고에 없음')}
  for(const[s,X,c]of[[PK,d.pk,'A'],[ERP,d.er,'B']])for(const x of X)if(!by[x.m])add('A1',s,c+x.r,x.m,'송장에 없음');
  for(const t of M)for(const[s,Y,c]of[[PK,d.pk,'B'],[ERP,d.er,'D']]){const X=Y.filter(x=>x.m==t.m);if(!X.length)continue;let q=0,same=true,su=true;for(const x of X){const[bu,bq]=base(x.q,x.u);q+=bq;same=same&&bu==t.bu;su=su&&x.u==t.u}
    if(!same)add('A2',s,c+X[0].r,t.m,'단위가 송장과 다름');else if(!near(q,t.bq,su?0:t.bq*.001)){const k=su?base(1,t.u)[1]:1;add('A2',s,c+X[0].r,t.m,`송장 ${f(rnd(t.bq/k,2))} / ${s} ${f(rnd(q/k,2))} ${su?t.u:t.bu}`,q,t.bq)}}
  for(const l of d.inv){const c=rnd(l.q*l.p,2);if(l.a<=0)add('A10',INV,'H'+l.r,l.m,'금액이 비었거나 0');else if(!near(c,l.a,.011))add('A3',INV,'H'+l.r,l.m,`계산 ${f(c)} / 송장 ${f(l.a)}`,l.q*l.p,l.a);if(!near(l.p,by[l.m].p,0))add('A13',INV,'G'+l.r,l.m,`단가 ${f(by[l.m].p)} / ${f(l.p)}`,l.p,by[l.m].p)}
  let s=sum(d.inv,'a');if(!near(s,h.tot,.011))add('A4',INV,'B12','합계',`줄 합계 ${f(rnd(s,2))} / 총금액 ${f(h.tot)}`,s,h.tot);
  for(const l of d.inv){const o=d.er.find(e=>e.m==l.m&&e.o!=l.o);if(o)add('A5',INV,'I'+l.r,l.m,`송장 ${l.o} / ERP ${o.o}`)}
  for(const t of M){const e=t.e;if(!e)continue;for(const z of d.er)if(z.m==t.m){const w=hs(z)||(z.hs!=e.hs?'같은 자재의 세번이 둘':'');if(w)add('A6',ERP,'F'+z.r,t.m,w)}
    if(e.g>0&&e.w>0&&t.pk.length&&t.bu=='M'){const k=t.bq*e.w*.0254*e.g/1000;if(!near(t.nw,k,k*.1))add('A7',PK,'E'+t.pk[0].r,t.m,`계산 ${f(rnd(k,1))} / 포장명세서 ${f(rnd(t.nw,1))} KG`,t.nw,k)}}
  for(const p of d.pk)if(p.gw<p.nw-1e-9)add('A8',PK,'F'+p.r,p.m,`총중량 ${f(p.gw)} < 순중량 ${f(p.nw)}`);
  for(const[k,c,n]of[['gw','B7','총중량'],['nw','B6','순중량']]){s=sum(d.pk,k);if(!near(s,ph[k],.051))add('A8',PK,c,n+' 합계',`줄 합계 ${f(rnd(s,1))} / 적힌 값 ${f(ph[k])}`,s,ph[k])}
  s=sum(d.pk,'box');if(!near(s,ph.box,0))add('A9',PK,'B4','포장개수 합계',`줄 합계 ${f(s)} / 적힌 값 ${f(ph.box)}${ph.box==ph.pal?' (팔레트 수와 같음)':''}`,s,ph.box);
  if(!INCO.includes(h.inco))add('A11',INV,'B7','인도조건','없는 부호 '+h.inco);if((d.fx[h.cur]||0)<=0)add('A11',INV,'B8','통화','환율표에 없음 '+h.cur);
  if(INCO.includes(h.inco)){if(h.inco=='FOB'){if(h.fr+h.ins>0)add('A12',INV,'B9','운임, 보험료','FOB인데 운임이나 보험료가 있음')}else if(CT.includes(h.inco)){if(h.fr<=0)add('A12',INV,'B9','운임',h.inco+'인데 운임이 없음');if((h.inco=='CIF'||h.inco=='CIP')&&h.ins<=0)add('A12',INV,'B10','보험료',h.inco+'인데 보험료가 없음')}else add('A12',INV,'B7','인도조건',h.inco+'는 FOB로 환산할 비용을 관세사와 확인')}
  if(ph.no!=h.no)add('A14',PK,'B3','송장번호',`송장 ${h.no} / 포장명세서 ${ph.no}`);
  if(!dec.row.length&&!dec.lan.length)return F;
  const D=dec.h,g=draft(d).h,fx=g.fx;
  if(D.no!=h.no)add('B16',DEC,'B3','송품장부호',`송장 ${h.no} / 신고서 ${D.no}`);if(up(D.buyer)!=up(h.buyer))add('B23',DEC,'B4','구매자',`송장 ${h.buyer} / 신고서 ${D.buyer}`);if(up(D.dest)!=h.dest)add('B1',DEC,'B5','목적국',`송장 ${h.dest} / 신고서 ${D.dest}`);
  if(D.deal!=g.deal)add('B2',DEC,'B6','거래구분',`서류로는 ${g.deal} / 신고서 ${D.deal}`);if((h.free=='Y')!=['PT','GN'].includes(up(D.pay)))add('B3',DEC,'B7','결제방법',`무상 여부 ${h.free} / 신고서 ${D.pay}`);
  if(up(D.inco)!=h.inco||up(D.cur)!=h.cur)add('B22',DEC,'B8','인도조건, 통화',`송장 ${h.inco} ${h.cur} / 신고서 ${D.inco} ${D.cur}`);if(!near(D.amt,g.amt,.011))add('B22',DEC,'B10','결제금액',`송장 ${f(g.amt)} / 신고서 ${f(D.amt)}`,D.amt,g.amt);
  for(const[k,c,cell,n,t]of[['fr','B20','B12','운임',1],['ins','B21','B13','보험료',1],['gw','B17','B15','총중량',.051],['box','B18','B16','총포장개수',0]])if(!near(D[k],g[k],t))add(c,DEC,cell,n,`서류로는 ${f(g[k])} / 신고서 ${f(D[k])}`,c=='B17'?D[k]:0,g[k]);
  if(!near(D.fx,fx,.005))add('B24',DEC,'B11','환율',`환율표 ${f(fx)} / 신고서 ${f(D.fx)}`);
  s=sum(dec.lan,'krw');if(!near(D.krw,s,1))add('B19',DEC,'B14','총신고가격',`란 합계 ${f(s)} / 신고서 ${f(D.krw)}`,D.krw,s);else if(!near(D.krw,g.krw,dec.lan.length+M.length))add('B19',DEC,'B14','총신고가격',`서류로는 ${f(g.krw)} / 신고서 ${f(D.krw)}`,D.krw,g.krw);
  const seen=new Set,lans=new Set(dec.lan.map(l=>l.i));
  for(const r of dec.row){const t=by[r.m],w=`${r.i}란 ${r.m}`;if(!t||seen.has(r.m)){add('B5',ROW,'C'+r.r,w,'송장에 없거나 두 번 적힘');continue}seen.add(r.m);
    if(!lans.has(r.i))add('B4',ROW,'A'+r.r,w,'란 표에 없는 란');if(up(r.nm)!=up(t.nm))add('B25',ROW,'D'+r.r,w,`송장 ${t.nm} / 신고서 ${r.nm}`);
    if(r.u!=t.u||!near(r.q,t.q,.0001))add('B6',ROW,'E'+r.r,w,`송장 ${f(t.q)} ${t.u} / 신고서 ${f(r.q)} ${r.u}`,r.q,t.q);if(!near(r.p,t.p,.000001))add('B7',ROW,'G'+r.r,w,`송장 ${f(t.p)} / 신고서 ${f(r.p)}`,r.p,t.p);if(!near(r.a,t.a,.011))add('B8',ROW,'H'+r.r,w,`송장 ${f(t.a)} / 신고서 ${f(r.a)}`,r.a,t.a)}
  for(const t of M)if(!seen.has(t.m))add('B5',INV,'B'+t.r,t.m,'신고서에 없음');
  const tot=sum(M,'a'),of=off(h,fx),used={};
  for(const l of dec.lan){const R=dec.row.filter(r=>r.i==l.i),T=[];R.forEach(r=>{if(by[r.m]&&!T.includes(by[r.m]))T.push(by[r.m])});const w=l.i+'란';if(!T.length){if(!R.length)add('B4',DEC,'A'+l.r,w,'행이 없는 란');continue}
    const k=key(T[0]),kk=ks(T[0]),mix=T.find(t=>ks(t)!=kk),has=(i,v)=>T.some(t=>key(t)[i].toUpperCase()==v.toUpperCase());
    if(mix)add('B4',DEC,'A'+l.r,w,'나눠야 할 자재가 한 란에 있음: '+mix.m);else if(kk in used)add('B4',DEC,'A'+l.r,w,used[kk]+'란과 합쳐야 함');else used[kk]=l.i;
    if(!has(0,l.hs))add('B9',DEC,'B'+l.r,w,`ERP ${k[0]} / 신고서 ${l.hs}`);if(!has(1,l.nm))add('B10',DEC,'C'+l.r,w,`ERP ${k[1]} / 신고서 ${l.nm}`);if(!has(2,l.br))add('B11',DEC,'D'+l.r,w,`송장 ${k[2]} / 신고서 ${l.br||'빈칸'}`);if(!has(3,l.o))add('B12',DEC,'G'+l.r,w,`송장 ${k[3]} / 신고서 ${l.o}`);
    const nw=rnd(sum(T,'nw'),1),am=sum(T,'a'),kr=cut(am*fx-(tot?of*am/tot:0)),bx=sum(T,'box');
    if(!near(l.nw,nw,.051))add('B13',DEC,'E'+l.r,w,`포장명세서 ${f(nw)} / 신고서 ${f(l.nw)}`,l.nw,nw);if(!near(l.krw,kr,1))add('B14',DEC,'F'+l.r,w,`계산 ${f(kr)} / 신고서 ${f(l.krw)}`,l.krw,kr);if(!near(l.box,bx,0))add('B15',DEC,'H'+l.r,w,`포장명세서 ${f(bx)} / 신고서 ${f(l.box)}`)}
  return F}
function score(F){const s={},pay=F.some(x=>['A4','A12','B20','B21','B22'].includes(x.c));for(const x of F){if(pay&&x.c=='B14'&&x.cell!='F19')continue;const k=x.s+x.cell;s[k]??=[0,''];s[k][0]=Math.max(s[k][0],x.pt);if(x.s==ROW||(x.s==DEC&&+x.cell.slice(1)>=19))s[k][1]=x.who.split('란')[0]}
  const l={};Object.values(s).forEach(([p,n])=>l[n]=(l[n]||0)+p);return Math.min(500,Object.entries(l).reduce((a,[n,v])=>a+(n?Math.min(72,v):v),0))}
function put(wb,D){const a=wb[DEC]={},b=wb[ROW]={};HD.forEach((k,i)=>a['B'+(3+i)]=D.h[k]);D.lan.forEach((l,i)=>l.forEach((v,j)=>a[L(j+1)+(19+i)]=v));D.row.forEach((l,i)=>l.forEach((v,j)=>b[L(j+1)+(4+i)]=v))}
g.EX={S,read,draft,readdec,check,score,put,HD,txt};if(typeof module!='undefined')module.exports=g.EX;
})(typeof window!='undefined'?window:globalThis);
