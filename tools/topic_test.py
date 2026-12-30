#!/usr/bin/env python3
"""Subjects on the map: climbs, difficulty, trees, lookouts. usage: python3 tools/topic_test.py URL"""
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
        txt = lambda: ev("document.querySelector('#view').innerText"); tap = lambda t: ev("(s => { const e = [...document.querySelectorAll('#view .opt')].find(x => x.innerText.trim() === s); if (e) e.click(); return !!e; })(%r)" % t); act = lambda a: ev(f"(() => {{ const e = document.querySelector('#view [data-act={a}]'); if (e) e.click(); return !!e; }})()"); bar = lambda: ev("(b => b.hidden ? '' : b.innerText)(document.querySelector('#topicBar'))")
        ok('nothing at first', await bar() == ''); await act('settings'); await pg.wait_for_timeout(300); ok('subjects are offered in the map settings', await tap('עצים')); await wait("!document.querySelector('#topicBar').hidden"); await tap('מעלות'); await pg.wait_for_timeout(600); t = await bar(); ok('two subjects together', 'מעלות' in t and 'עצים' in t, t); await ev("document.querySelector('[data-topic]') && 1"); await pg.screenshot(path='/tmp/qa/t_set.png')
        await act('home'); await pg.wait_for_timeout(300); await ev("__map.jumpTo({ center: [35.13, 30.95], zoom: 8.5 })"); await wait("__map.areTilesLoaded()"); await pg.wait_for_timeout(1500); ok('they are on the map, and many together are a number', await ev("__map.queryRenderedFeatures({ layers: ['topic-c', 'topic-p'] }).length > 2")); await pg.screenshot(path='/tmp/qa/t_map.png')
        await ev("location.reload()"); await pg.wait_for_timeout(1500); await wait("!!(window.__map && window.__masei && __masei.link)", 60000); await wait("!document.querySelector('#topicBar').hidden"); ok('kept for the next time', 'מעלות' in await bar()); await ev("document.querySelector('#view [data-theme=night]').click()"); await pg.wait_for_timeout(1500); ok('and in the dark map', await ev("!!__map.getLayer('topic-p') && __map.getSource('topic') && document.querySelector('#topicBar').innerText.includes('מעלות')"))
        await ev("document.querySelector('[data-topic]').click()"); await pg.wait_for_timeout(400); ok('one tap takes it off', await bar() == '')
        await pg.click('#q'); await wait("!!document.querySelector('#view [data-act=flt]')"); await act('flt'); await wait("!!document.querySelector('#view [data-act=fltg]')", 30000); await tap('מעלות'); await tap('קשה: 4 ו-5'); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/qa/t_flt.png'); t = await txt(); ok('hard climbs are found', 'להציג' in t and 'אין מקום כזה' not in t, t[:300]); await act('fltgo'); await pg.wait_for_timeout(500); q = await ev("[...document.querySelectorAll('#view .row b')].map(x => x.innerText)"); ok('every one of them is a climb', len(q) > 3 and all('מעל' in x for x in q), q[:9])
        await act('topicmap'); await pg.wait_for_timeout(2500); t = await bar(); ok('"show on the map"', 'מעלות' in t and 'קשה' in t, t); await pg.screenshot(path='/tmp/qa/t_hard.png'); n = await ev("(f => f ? (p => [p.x, p.y])(__map.project(f.geometry.coordinates)) : null)(__map.queryRenderedFeatures({ layers: ['topic-p'] }).find(f => { const p = __map.project(f.geometry.coordinates); return p.y > 180 && p.y < 420 && p.x > 60 && p.x < 300; }))"); ok('dots to touch', bool(n))
        if n: await pg.mouse.click(n[0], n[1]); await pg.wait_for_timeout(900); t = await txt(); ok('a touch opens the place', 'מעל' in t.split('\n')[1], t[:120])
        ok('no errors', errs == [], errs); await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
