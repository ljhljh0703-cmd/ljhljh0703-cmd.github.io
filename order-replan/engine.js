// 오더 변경 재배정 계산기: 능력, 승인 공장, 원단, 납기를 지키며 물량을 나누는 최소 비용 흐름
(function(root){
const DAY=864e5, D=s=>Date.parse(s+'T00:00:00Z');
const r4=x=>Math.round(x*1e4)/1e4;
function dutyRate(o,sid,entry,data){
  const s=data.sites[sid];
  if(s.cafta&&o.yarn) return {rate:0,parts:[['중미 협정 무관세',0]]};
  const parts=[['기본 관세',data.mfn[o.fiber]]]; let cur=0,lab='';
  for(const t of data.tariff){ if(D(t.from)<=entry){ if(t.rate){cur=t.rate[s.nation]||0;lab=t.label;} } }
  if(cur) parts.push([lab,cur]);
  for(const t of data.tariff) if(t.add&&D(t.from)<=entry&&t.add[s.nation]) parts.push([t.label,t.add[s.nation]]);
  return {rate:r4(parts.reduce((a,p)=>a+p[1],0)),parts};
}
// 한 오더를 한 공장, 한 보름에 만들 때 벌당 값. 못 하는 칸이면 null
function cell(o,sid,p,mode,data,opt){
  const s=data.sites[sid];
  if(!s.cap[o.type]) return null;
  if(!data.approved[o.buyer].includes(sid)) return null;
  if(o.fabric&&o.fabric!==sid) return null;
  if(o.yarn&&!s.cafta) return null; // 역내 원사로 잡은 오더는 중미 안에서만 옮긴다
  const moved=!!o.plan&&sid!==o.plan, start=o.start+(moved?data.movePeriods:0);
  if(p<start) return null;
  const arrive=D(data.periodEnd[p])+DAY*(data.handlingDays+(mode==='air'?data.airDays:s.transit));
  const late=Math.round((arrive-D(o.due))/DAY);
  if(late>data.lateMaxDays) return null;
  const d=dutyRate(o,sid,arrive,data), duty=o.fob*d.rate;
  const make=o.cost*s.cf, airx=mode==='air'?(s.air-s.sea)*o.kg:0, pen=late>0?o.fob*data.lateRate:0, mv=moved?data.moveCost:0;
  const profit=o.fob-make-duty*opt.share-airx-pen-mv;
  const landed=o.fob+s.sea*o.kg+duty*(1-opt.share);
  return {o:o.id,sid,p,mode,late,arrive,rate:d.rate,parts:d.parts,duty:r4(duty),make:r4(make),air:r4(airx),pen:r4(pen),move:mv,profit:r4(profit),landed:r4(landed)};
}
const SCORE={
  profit:c=>-c.profit,
  landed:c=>c.landed+c.pen+c.air-0.01*c.profit,
  due:c=>(c.late>0?1000:0)-c.profit,
  duty:c=>(c.late>0?1000:0)+c.duty*100+c.landed
};
function bestCell(o,sid,p,data,opt,goal){
  let b=null; for(const m of ['sea','air']){ const c=cell(o,sid,p,m,data,opt); if(c&&(!b||SCORE[goal](c)<SCORE[goal](b)-1e-9)) b=c; } return b;
}
function free(data,sid,type,p){ const s=data.sites[sid]; return s.cap[type]?Math.max(0,s.cap[type][p]-s.used[type][p]):0; }
// 늘어난 수량은 추가 원단이 들어온 뒤에만 만든다. 공장 능력은 기본 티 환산으로 센다
function lines(orders,data){ const a=[]; for(const o of orders){ const x=Math.max(0,o.qty-(o.had??o.qty)); if(o.qty-x>0)a.push({...o,qty:o.qty-x}); if(x)a.push({...o,qty:x,start:o.start+(o.add??data.addPeriods),extra:1}); } return a; }
function flow(orders,data,opt,goal,allow){
  const U=100, S=0,T=1; let n=2; const g=[[],[]]; const add=()=>{g.push([]);return n++;};
  const edge=(u,v,cap,cost,meta)=>{g[u].push({v,cap,cost,meta,r:g[v].length});g[v].push({v:u,cap:0,cost:-cost,r:g[u].length-1});};
  const node={}; 
  for(const o of lines(orders,data)){
    const w=o.w||1,u=add(); edge(S,u,Math.round(o.qty*w*U),0); edge(u,T,1e9,Math.round(1e10/w),{o:o.id,none:true,w});
    for(const sid of allow[o.id]) for(let p=0;p<data.periods.length;p++){
      const c=bestCell(o,sid,p,data,opt,goal); if(!c) continue;
      const k=sid+o.type+p; if(!(k in node)){ const f=Math.floor(free(data,sid,o.type,p)*U+1e-6); node[k]=add(); edge(node[k],T,f,0); }
      edge(u,node[k],1e9,Math.round(SCORE[goal](c)/w*1e6)+p,{...c,w,...(o.extra?{extra:1}:{})});
    }
  }
  for(;;){
    const dist=Array(n).fill(Infinity),inq=Array(n).fill(false),pre=Array(n); dist[S]=0; const q=[S];
    while(q.length){ const u=q.shift(); inq[u]=false; g[u].forEach((e,i)=>{ if(e.cap>0&&dist[u]+e.cost<dist[e.v]){dist[e.v]=dist[u]+e.cost;pre[e.v]=[u,i]; if(!inq[e.v]){inq[e.v]=true;q.push(e.v);} } }); }
    if(dist[T]===Infinity) break;
    let f=1e12; for(let v=T;v!==S;){const[u,i]=pre[v];f=Math.min(f,g[u][i].cap);v=u;}
    for(let v=T;v!==S;){const[u,i]=pre[v];const e=g[u][i];e.cap-=f;g[v][e.r].cap+=f;v=u;}
  }
  const rows=[]; for(let u=2;u<n;u++) for(const e of g[u]) if(e.meta){ const f=g[e.v][e.r].cap; if(f>0){ const {w,...m}=e.meta; rows.push({...m,qty:Math.round(f/U/w*1e4)/1e4}); } }
  return rows;
}
function total(rows,goal){ return rows.reduce((a,r)=>a+(r.none?1e4:SCORE[goal](r))*r.qty,0); }
// 한 오더를 세 공장 넘게 나누면 그 오더의 공장 둘짜리 조합을 모두 풀어 가장 나은 것을 고른다
function solve(orders,data,opt,goal,sites){
  const go=(allow)=>{
    const rows=flow(orders,data,opt,goal,allow);
    for(const o of orders){
      const used=[...new Set(rows.filter(r=>r.o===o.id&&!r.none).map(r=>r.sid))]; const mx=o.split===false?1:data.maxSites; if(used.length<=mx) continue;
      let best=null; const a=allow[o.id];
      if(mx===1){ for(const x of a){ const t=go({...allow,[o.id]:[x]}); if(!best||total(t,goal)<total(best,goal)) best=t; } return best; }
      for(let i=0;i<a.length;i++) for(let j=i+1;j<a.length;j++){ const t=go({...allow,[o.id]:[a[i],a[j]]}); if(!best||total(t,goal)<total(best,goal)) best=t; }
      return best;
    }
    return rows;
  };
  const allow={}; orders.forEach(o=>allow[o.id]=sites?sites(o):Object.keys(data.sites).filter(s=>data.approved[o.buyer].includes(s)));
  return go(allow);
}
// 비교 기준도 같은 계산기로 푼다. 기존 배정 유지 = 공장은 그대로 두고 생산 시기와 항공 전환만 조정
const stay=(orders,data,opt)=>solve(orders,data,opt,'due',o=>o.plan?[o.plan]:data.approved[o.buyer]);
// 엑셀에서 손으로 하듯 납기 빠른 오더부터 원래 공장, 남는 능력이 있는 싼 승인 공장, 항공, 지연 순서로 채운다
function rule(orders,data,opt){
  const use={},rows=[],cost=x=>x.make+x.duty*opt.share+x.move+x.air;
  for(const o of [...orders].sort((a,b)=>a.due<b.due?-1:a.due>b.due?1:0)){ const w=o.w||1,mx=o.split===false?1:data.maxSites,sites=new Set();
    for(const l of lines([o],data)){ let left=l.qty;
      const put=(ok,key)=>{ const c=[]; for(const sid in data.sites) for(let p=0;p<data.periods.length;p++) for(const m of ['sea','air']){ const x=cell(l,sid,p,m,data,opt); if(x&&ok(x)) c.push(x); }
        c.sort((a,b)=>key(a)-key(b)||a.p-b.p);
        for(const x of c){ if(left<1e-6) break; if(!sites.has(x.sid)&&sites.size>=mx) continue; const k=x.sid+o.type+x.p,q=Math.min(left,(free(data,x.sid,o.type,x.p)-(use[k]||0))/w); if(q<1e-6) continue;
          use[k]=(use[k]||0)+q*w; left-=q; sites.add(x.sid); rows.push({...x,qty:q,...(l.extra?{extra:1}:{})}); } };
      put(x=>(!o.plan||x.sid===o.plan)&&x.mode==='sea'&&x.late<=0,x=>o.plan?x.p:cost(x));
      put(x=>x.mode==='sea'&&x.late<=0,cost); put(x=>x.late<=0,cost); put(()=>true,x=>-x.profit);
      if(left>1e-6) rows.push({o:o.id,none:true,qty:left}); } }
  return rows;
}
const byDuty=(orders,data,opt)=>solve(orders,data,opt,'duty');
function sum(rows,orders){
  const plan={}; orders.forEach(o=>plan[o.id]=o.plan); const t={qty:0,none:0,late:0,air:0,moved:0,profit:0,landed:0,duty:0};
  for(const r of rows){ if(r.none){t.none+=r.qty;continue;} t.qty+=r.qty; if(r.late>0)t.late+=r.qty; if(r.mode==='air')t.air+=r.qty; if(plan[r.o]&&r.sid!==plan[r.o])t.moved+=r.qty; t.profit+=r.profit*r.qty; t.landed+=r.landed*r.qty; t.duty+=r.duty*r.qty; }
  t.unit=t.qty?t.landed/t.qty:0; return t;
}
// 배정과 따로 도는 검사: 능력, 승인, 원단, 수량, 나눔 수
function audit(rows,orders,data){
  const bad=[],use={},by={}; const O={}; orders.forEach(o=>O[o.id]=o);
  for(const r of rows){ const o=O[r.o]; by[r.o]=(by[r.o]||0)+r.qty; if(r.none) continue;
    const s=data.sites[r.sid]; if(!s.cap[o.type]) {bad.push(o.id+' 품목');continue;}
    if(!data.approved[o.buyer].includes(r.sid)) bad.push(o.id+' 승인 공장');
    if(o.fabric&&o.fabric!==r.sid) bad.push(o.id+' 원단 위치');
    if(o.yarn&&!s.cafta) bad.push(o.id+' 원사 지역');
    if(r.p<o.start+(r.extra?(o.add??data.addPeriods):0)+(o.plan&&r.sid!==o.plan?data.movePeriods:0)) bad.push(o.id+' 원단 입고 전');
    if(r.late>data.lateMaxDays) bad.push(o.id+' 납기 허용일 초과');
    const k=r.sid+'|'+o.type+'|'+r.p; use[k]=(use[k]||0)+r.qty*(o.w||1); }
  for(const k in use){const[s,t,p]=k.split('|'); if(use[k]>free(data,s,t,+p)+.01) bad.push(k+' 능력 초과');}
  for(const o of orders){ if(Math.abs((by[o.id]||0)-o.qty)>.01) bad.push(o.id+' 수량'); if(new Set(rows.filter(r=>r.o===o.id&&!r.none).map(r=>r.sid)).size>(o.split===false?1:data.maxSites)) bad.push(o.id+' 나눔 수'); }
  return bad;
}
root.Engine={cell,rule,lines,dutyRate,solve,stay,byDuty,sum,audit,free,D};
})(typeof module!=='undefined'?module.exports:window);
