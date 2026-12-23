# 화면을 모든 조합으로 눌러 오류와 표 합계를 본다
import asyncio,itertools
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1360,'height':900}); er=[]; pg.on('pageerror',lambda e:er.append(str(e)))
        await pg.route('**/cdn.jsdelivr.net/**',lambda r:r.abort()); await pg.goto('file://'+__import__('os').path.abspath('index.html')); n=bad=0
        for ev in itertools.product([0,1],repeat=4):
            for sh in(0,25,100):
                await pg.evaluate("([ev,sh])=>{['ni','a1','pj','gt'].forEach((k,i)=>S.ev[k]=ev[i]);document.getElementById('share').value=sh;run();}",[ev,sh])
                for g in('stay','profit','landed','due'):
                    r=await pg.evaluate("""g=>{S.pick=g;let e=0;for(const o of M.d.orders){S.row=o.id;draw();if(!document.getElementById('wh').textContent.startsWith(o.id))e++;}
                      const cells=[...document.querySelectorAll('.q:not(.gone)')].reduce((a,x)=>a+ +x.textContent.replace(/,/g,''),0),c=csv().split('\\r\\n').slice(3).reduce((a,l)=>a+ +l.split(',')[6],0),z=(a,b)=>Math.abs(a-b)<.6,want=M.d.orders.reduce((a,o)=>a+o.qty,0);
                      return [e,z(cells+M.s[g].none,want),z(c,want),E.audit(M.r[g],M.d.orders,M.d).length]}""",g); n+=1
                    if r!=[0,True,True,0]: bad+=1; print(ev,sh,g,r)
        await pg.fill('[data-o="A-102"] [data-f=qty]','0'); await pg.keyboard.press('Tab'); print('취소',await pg.inner_text('[data-o="A-102"] td:last-child'))
        for v in('63.4','-5','90000','abc'):
            await pg.evaluate("v=>{const e=document.querySelector('[data-o=\"A-103\"] [data-f=qty]');e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));}",v); print(v,'→',await pg.input_value('[data-o="A-103"] [data-f=qty]'))
        for mv in(1,2,4):
            for ad in(0,2,4): await pg.evaluate("([a,b])=>{document.getElementById('mv').value=a;document.getElementById('ad').value=b;run();}",[mv,ad]); n+=1
        await pg.reload(); await pg.fill('#rs','항공비, 납기'); await pg.click('#ok'); await pg.reload(); await pg.fill('#rs','x'); await pg.evaluate("document.getElementById('rs').value=''"); print('같은 조건이면 이유',(await pg.evaluate('csv()')).split('\r\n')[0]); await pg.click('[data-e=gt]'); print('조건 바뀐 뒤',(await pg.evaluate('csv()')).split('\r\n')[0]); await pg.click('[data-e=gt]'); print('기록',await pg.inner_text('#log')); print((await pg.evaluate('csv()'))[:120])
        await pg.fill('[data-o="A-101"] [data-f=due]',''); await pg.keyboard.press('Tab'); print('빈 납기 뒤',await pg.input_value('[data-o="A-101"] [data-f=due]'))
        print(n,'화면, 이상',bad,'오류',er); await b.close()
asyncio.run(main())
