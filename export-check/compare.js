const X=require('./engine.js'),O=JSON.parse(require('fs').readFileSync(process.argv[2]));let a=0,b=0,n=0;
for(const o of O){const d=X.read(o.w),D=X.draft(d),F=X.check(d,X.readdec(o.w));const p=JSON.stringify([D.h,D.lan,D.row].map(x=>x))==JSON.stringify([o.D.h,o.D.lan,o.D.row]);const q=JSON.stringify(F.map(f=>[f.c,f.pt,f.s,f.cell,f.who,f.msg]))==JSON.stringify(o.F)&&X.score(F)==o.s;a+=p;b+=q;if((!p||!q)&&n++<3)console.log(p,q,F.slice(0,2),o.F.slice(0,2))}
console.log('채운 신고서 같음',a,'대조 결과 같음',b,'/',O.length)
