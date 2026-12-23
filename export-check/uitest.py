# 화면을 눌러 보고 결과를 확인한다
import asyncio,sys,os
from playwright.async_api import async_playwright
H=os.path.dirname(os.path.abspath(__file__))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport=dict(width=1400,height=860)); er=[]; pg.on('pageerror',lambda e:er.append(str(e))); await pg.goto('file://'+H+'/index.html'); await pg.wait_for_timeout(700)
        n=lambda:pg.inner_text('.num'); print(await n()); await pg.screenshot(path='/tmp/w1.png')
        assert await pg.is_disabled('#send')
        await pg.click('.it button >> nth=3'); await pg.screenshot(path='/tmp/w2.png')
        await pg.fill('#doc input.f','6004100000'); await pg.press('#doc input.f','Tab'); print('세번 고침',await n())
        await pg.click('#fill'); print('다시 채움',await n())
        k=await pg.locator('[data-w]').count()
        for i in range(k): await pg.fill(f'[data-w="{i}"]','현물 확인')
        await pg.fill('#who','이주형'); assert not await pg.is_disabled('#send')
        async with pg.expect_download() as d: await pg.click('#send')
        print(open(await (await d.value).path(),encoding='utf-8-sig').read()[:260])
        await pg.click('#e1'); print('고친 서류',await n()); assert await pg.is_disabled('#send')
        await pg.set_viewport_size(dict(width=390,height=844)); await pg.click('#e0'); print('폰 넘침',await pg.evaluate('document.documentElement.scrollWidth-innerWidth')); await pg.screenshot(path='/tmp/w3.png'); print('오류',er); await b.close()
asyncio.run(main())
