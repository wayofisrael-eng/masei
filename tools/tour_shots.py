#!/usr/bin/env python3
"""Every main screen, as a phone shows it, for a look by eye. usage: python3 -I tools/tour_shots.py URL OUT_DIR WIDTH HEIGHT THEME"""
import sys, asyncio, os
from playwright.async_api import async_playwright
URL, OUT, W, H, TH = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; os.makedirs(OUT, exist_ok=True)
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.themePref','\"%s\"');" % TH
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        c = await b.new_context(viewport={'width': W, 'height': H}, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation={'latitude': 31.61, 'longitude': 35.28}, permissions=['geolocation']); await c.add_init_script(INIT)
        await c.route('**://api.open-meteo.com/**', lambda r: r.abort())
        pg = await c.new_page(); await pg.goto(URL)
        for _ in range(300):
            if await pg.evaluate("!!(window.__map && window.__masei && __masei.link)"): break
            await pg.wait_for_timeout(150)
        await pg.wait_for_timeout(5000); n = [0]
        async def shot(name, scroll=0):
            if scroll: await pg.evaluate("s => { document.querySelector('#view').scrollTop = s }", scroll)
            await pg.wait_for_timeout(700); n[0] += 1; await pg.screenshot(path=f'{OUT}/{n[0]:02d}_{name}.png')
        async def act(a): await pg.evaluate("a => { const e = document.querySelector('#view [data-act=' + a + ']'); if (e) e.click(); }", a); await pg.wait_for_timeout(600)
        async def back(): await pg.evaluate("(() => { for (let i = 0; i < 4; i++) { const e = document.querySelector('#view .back'); if (e) e.click(); } })()"); await pg.wait_for_timeout(400)
        await shot('home'); await pg.evaluate("document.querySelector('#sheet').className = 'full'"); await shot('home2', 420); await shot('home3', 1100)
        for a in ('start', 'howto', 'routes', 'me', 'herlist', 'offline', 'settings', 'legend', 'guide', 'rescue', 'report', 'about', 'plan'):
            await act(a); await shot(a); await (act('planexit') if a == 'plan' else back())
        await pg.evaluate("location.hash='#t=adasha'"); await pg.wait_for_timeout(2500); await shot('route'); await pg.evaluate("document.querySelector('#sheet').className = 'full'"); await shot('route2', 430); await shot('route3', 1050); await act('demo'); await pg.wait_for_timeout(3500); await shot('drive')
        await b.close()
asyncio.run(main())
