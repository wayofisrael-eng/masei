#!/usr/bin/env python3
"""Relief, contour lines and the measured water. usage: python3 tools/relief_test.py URL"""
import sys, asyncio
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:500]}' if not c else ''), flush=True)
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        c = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='he-IL', timezone_id='Asia/Jerusalem'); await c.add_init_script(INIT); pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); ev = pg.evaluate
        async def wait(js, ms=30000):
            for _ in range(ms // 150):
                if await ev(js): return True
                await pg.wait_for_timeout(150)
            return False
        await pg.goto(URL); ok('opens', await wait("!!(window.__map && window.__masei && __masei.link)", 60000))
        for th in ('day', 'night'):
            await ev("(document.querySelector('#view .back')||{click(){}}).click()"); await wait("!!document.querySelector('#view [data-theme=night]')"); await ev(f"document.querySelector('#view [data-theme={th}]').click()"); await pg.wait_for_timeout(1200)
            for nm, x, y, z in (('ramon', 34.88, 30.62, 10), ('akrabim', 35.13, 30.905, 13.6)):
                await ev(f"__map.jumpTo({{ center: [{x},{y}], zoom: {z} }})"); await wait("__map.areTilesLoaded()"); await pg.wait_for_timeout(1500); await pg.screenshot(path=f'/tmp/qa/r_{nm}_{th}.png')
            h = await ev("__map.queryRenderedFeatures({ layers: ['cont-i'] }).map(f => f.properties.h)"); ok(th + ': contour lines with heights that fit the place', len(h) > 0 and all(v % 100 == 0 and -500 < v < 900 for v in h), h[:9])
        await ev("location.hash = '#p=32.84147,35.51109&n=x'"); await pg.wait_for_timeout(500); await ev("location.hash = '#x'"); await pg.click('#q'); await pg.fill('#q', 'עין ארובות'); await pg.wait_for_timeout(900); await ev("(document.querySelector('#view [data-go]')||{click(){}}).click()"); await pg.wait_for_timeout(900); t = await ev("document.querySelector('#view').innerText"); ok('the last measurement on the card of a spring, with its source and date', 'רשות המים' in t and '9.9.2025' in t and 'לא שהמים ראויים לשתייה' in t, t); await pg.screenshot(path='/tmp/qa/r_water.png')
        await ev("(document.querySelector('#view .back')||{click(){}}).click()"); await pg.wait_for_timeout(500); await ev("document.querySelector('#q').blur()"); [await ev("(document.querySelector('#view .back')||{click(){}}).click()") or await pg.wait_for_timeout(250) for _ in range(3)]; await ev("location.reload()"); await pg.wait_for_timeout(1500); await wait("!!(window.__map && window.__masei && __masei.link) && !!document.querySelector('#view [data-act=settings]')", 60000); await ev("document.querySelector('#view [data-act=settings]').click()"); await pg.wait_for_timeout(200); await ev("document.querySelector('#view [data-opt=relief]').click()"); await pg.wait_for_timeout(900)
        ok('the switch takes it off', await ev("!__map.getStyle().layers.some(l => /^(relief|cont)/.test(l.id))")); await ev("document.querySelector('#view [data-opt=relief]').click()"); await pg.wait_for_timeout(900); ok('and back', await ev("__map.getStyle().layers.filter(l => /^(relief|cont)/.test(l.id)).length === 4"))
        ok('it is not forced on the download of a route', await ev("__masei.state.manifest.sources.filter(s => /relief|contours/.test(s.id)).length === 2")); ok('no errors', errs == [], errs); await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
