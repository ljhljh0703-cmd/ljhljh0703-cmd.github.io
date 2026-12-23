// 상황 300개를 만들어 세 배정안과 비교 기준의 결과를 남긴다
const {Engine:E}=require('./engine.js');const fs=require('fs');const d=JSON.parse(fs.readFileSync('data.json'));
let s=20261223;const R=()=>((s=(s*48271)%2147483647)/2147483647),pick=a=>a[Math.floor(R()*a.length)];
const shift=(x,n)=>new Date(Date.parse(x+'T00:00:00Z')+n*864e5).toISOString().slice(0,10);
const out=[];const N=+process.argv[2]||300;let ms=0;
for(let i=0;i<N;i++){const e=JSON.parse(JSON.stringify(d));e.orders.forEach(o=>o.had=o.qty);const opt={share:pick([0,.25,.5,.75,1])};const tag=[];
 if(R()<.4){e.orders=e.orders.concat(e.projection.map(o=>({...o,had:undefined,qty:Math.max(5,Math.round(o.qty*(.5+R()*.5)/5)*5)})));tag.push('프로젝션');}
 for(let k=0;k<1+Math.floor(R()*3);k++){const o=pick(e.orders);if(R()<.6){o.qty=Math.max(5,Math.round(o.qty*(.5+R()*1.4)/5)*5);tag.push('수량');}if(R()<.5){o.due=shift(o.due,-Math.floor(R()*35)+7);tag.push('납기');}}
 if(R()<.35){const st=pick(Object.keys(e.sites)),a=Math.floor(R()*6);for(const t in e.sites[st].cap)e.sites[st].cap[t]=e.sites[st].cap[t].map((v,p)=>p>=a&&p<a+3?Math.max(e.sites[st].used[t][p],Math.round(v*.3)):v);tag.push('투입 중단');}
 if(R()<.3){e.tariff[0].rate.VN=pick([.1,.15,.2]);e.tariff[0].rate.ID=pick([0,.1,.19]);tag.push('관세');}
 const rec={i,tag,opt,data:e,res:{}};const t0=process.hrtime.bigint();
 for(const g of['profit','landed','due'])rec.res[g]=E.solve(e.orders,e,opt,g);ms+=Number(process.hrtime.bigint()-t0)/1e6;
 rec.res.stay=E.stay(e.orders,e,opt);rec.res.rule=E.rule(e.orders,e,opt);rec.res.duty=E.byDuty(e.orders,e,opt);
 rec.sum={};rec.bad={};for(const k in rec.res){rec.sum[k]=E.sum(rec.res[k],e.orders);rec.bad[k]=E.audit(rec.res[k],e.orders,e);}out.push(rec);}
fs.writeFileSync('cases.json',JSON.stringify(out));console.log(N,'상황, 세 안 계산 평균',(ms/N).toFixed(1),'ms');
