// 맞는 배정에 틀린 곳을 하나씩 넣고, 그 규칙의 검사가 잡는지 센다. 넣는 줄은 무작위
const {Engine:E}=require('./engine.js');const cs=JSON.parse(require('fs').readFileSync('cases.json'));
let s=7;const R=()=>((s=(s*48271)%2147483647)/2147483647);const T={},H={};
for(const x of cs){const os=x.data.orders,d=x.data,O=Object.fromEntries(os.map(o=>[o.id,o])),base=x.res.profit;
 const run=(k,ok,f)=>{const c=base.map((q,i)=>i).filter(i=>!base[i].none&&ok(base[i],O[base[i].o]));if(!c.length)return;const r=JSON.parse(JSON.stringify(base)),q=r[c[Math.floor(R()*c.length)]];f(q,O[q.o],r);T[k]=(T[k]||0)+1;if(E.audit(r,os,d).some(m=>m.endsWith(k)))H[k]=(H[k]||0)+1;};
 const un=o=>Object.keys(d.sites).find(k=>!d.approved[o.buyer].includes(k)&&d.sites[k].cap[o.type]);
 run('승인 공장',(q,o)=>un(o),(q,o)=>q.sid=un(o)); run('원단 위치',(q,o)=>o.fabric,(q,o)=>q.sid=Object.keys(d.sites).find(k=>k!==o.fabric&&d.sites[k].cap[o.type]));
 run('원사 지역',(q,o)=>o.yarn,q=>q.sid='VN'); run('수량',()=>1,q=>q.qty+=1); run('원단 입고 전',(q,o)=>o.start>0,(q,o)=>q.p=o.start-1);
 run('능력 초과',()=>1,(q,o)=>q.qty+=(E.free(d,q.sid,o.type,q.p)+1)/(o.w||1)); run('납기 허용일 초과',()=>1,q=>q.late=d.lateMaxDays+1);
 run('나눔 수',(q,o)=>Object.values(d.sites).filter(v=>v.cap[o.type]).length>2,(q,o,r)=>Object.keys(d.sites).filter(k=>d.sites[k].cap[o.type]).forEach(k=>r.push({...q,sid:k,qty:.1})));}
console.log('심은 수',T,'그 규칙이 잡은 수',H);
