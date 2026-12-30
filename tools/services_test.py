#!/usr/bin/env python3
"""Lodging, food, fuel and services in the search, the filters and the cards, and the way to Google for the same area. usage: python3 tools/services_test.py URL"""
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
        txt = lambda: ev("document.querySelector('#view').innerText"); rows = lambda: ev("[...document.querySelectorAll('#view .row')].map(x => x.innerText)")
        await ev("__map.jumpTo({ center: [34.803, 30.609], zoom: 12 })"); await pg.click('#q'); await wait("!!document.querySelector('#view [data-cat]')")
        for name, kind in (('לינה', 'lodge'), ('אוכל', 'food'), ('דלק', 'fuel'), ('מכולת', 'shop')):
            await ev(f"[...document.querySelectorAll('#view [data-cat]')].find(x => x.innerText.trim() === '{name}').click()"); await wait("document.querySelectorAll('#view .row').length > 3"); await pg.wait_for_timeout(250); q = await rows(); g = await ev("(document.querySelector('#view .goog')||{}).href"); ok(f'{name} near Mitzpe Ramon: a list, and Google for the same area', len(q) > 3 and g and '@30.609' in g, (q[:3], g))
            if kind == 'lodge': await pg.screenshot(path='/tmp/qa/s_lodge.png')
        await ev("[...document.querySelectorAll('#view [data-cat]')].find(x => x.innerText.trim() === 'לינה').click()"); await pg.wait_for_timeout(300); await ev("document.querySelector('#view .row').click()"); await pg.wait_for_timeout(700); t = await txt(); ok('a card: what it is, and the Google box', 'שואלים את המקום לפני שנוסעים' in t and 'Google Maps' in t, t[:500]); await ev("document.querySelector('.pinfo').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/qa/s_card.png')
        await ev("document.querySelector('#view .back').click()"); await pg.click('#q'); await wait("!!document.querySelector('#view [data-act=flt]')"); await ev("document.querySelector('#view [data-act=flt]').click()"); await wait("!!document.querySelector('#view [data-act=fltk]')")
        tap = lambda s: ev("(s => { const e = [...document.querySelectorAll('#view .opt')].find(x => x.innerText.trim() === s); if (e) e.click(); return !!e; })(%r)" % s)
        await tap('אוכל'); await tap('אוכל כשר'); await tap('30 ק"מ'); await pg.wait_for_timeout(300); ok('nothing like that nearby: it says so and offers Google', await ev("document.querySelector('#view [data-act=fltgo]').disabled && !!document.querySelector('.fltgo .goog')")); await tap('כל הארץ'); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/qa/s_flt.png'); await ev("document.querySelector('#view [data-act=fltgo]').click()"); await pg.wait_for_timeout(500); q = await rows(); ok('the filter: food, kosher', len(q) > 0, q[:4]); ok('and Google stands under the filter too', await ev("/אוכל/.test(decodeURIComponent((document.querySelector('#view .goog')||{}).href||''))")); await ev("document.querySelector('#view [data-act=fltclr]').click()")
        for w, first in (('חיפה', 'חיפה'), ('עין גדי', 'עין גדי'), ('מצפה רמון', 'מצפה רמון'), ('ערד', 'ערד')):
            await pg.fill('#q', w); await pg.wait_for_timeout(800); q = await rows(); ok(f'"{w}" still finds the place first, not a business', len(q) > 1 and any(x.split('\n')[0].replace('עֵין גֶּדִי', 'עין גדי') == first for x in q[:2]) and not any(k in x for x in q[:2] for k in ('לינה', 'אוכל', 'חנות')), q[:3])
        for w in ('ארז 4x4', 'ארז 4X4', 'ארז 4 על 4'):
            await pg.fill('#q', w); await pg.wait_for_timeout(900); q = await rows(); ok(f'a business by its name: "{w}"', q and 'מוסך ארז' in q[0], q[:3])
        await pg.screenshot(path='/tmp/qa/s_biz.png'); ok('and a way on to Waze and Google', await ev("document.querySelectorAll('#view a[href^=\"https://waze.com/ul?q=\"],#view a[href^=\"https://www.google.com/maps/search/?api=1\"]').length === 2")); await ev("document.querySelector('#view [data-go]').click()"); await pg.wait_for_timeout(700); t = await txt(); ok('its card: address, telephone and whose list it is', 'היוגב 12, חולון' in t and 'להתקשר' in t and 'משרד התחבורה' in t, t[:600]); await ev("document.querySelector('.pinfo').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/qa/s_bizc.png')
        ok('nothing is cut on a narrow phone', await ev("document.documentElement.scrollWidth <= innerWidth")); ok('no errors', errs == [], errs); await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
