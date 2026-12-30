#!/usr/bin/env python3
"""0.28: our pictures and clips, each at its place.  spots_test.py URL"""
import asyncio, sys, json
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''): print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:500]), flush=True); (None if c else bad.append(n))
async def main():
    S = json.load(open('web/app/spots.json'))['s']; L = {x['id']: x for x in json.load(open('web/app/lines.json'))['items']}; ok('a road that a place opens has the same name', all(L[x['l']]['name'] == x['n'] for x in S if 'l' in x)); ok('inside Israel', all(34.2 < x['p'][0] < 35.7 and 29.4 < x['p'][1] < 33.4 for x in S))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', has_touch=True, service_workers='block'); g = await c.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)))
        await g.add_init_script("if(location.protocol.startsWith('http')){localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true})}")
        await g.goto(URL); await g.wait_for_timeout(5000); await g.evaluate("document.querySelector('#view [data-act=spots]').click()"); await g.wait_for_timeout(1500); ok('the list: every place', await g.locator('.spl li').count() == len(S)); await g.screenshot(path='/tmp/rt/sp1.png')
        for x in S:
            await g.evaluate("document.querySelector('#view [data-act=spgo]') || document.querySelector('#view .back').click()"); await g.wait_for_timeout(300); await g.evaluate("i => document.querySelector(`[data-act=spgo][data-v=${i}]`).click()", x['i']); await g.wait_for_timeout(1700); v = await g.inner_text('#view')
            r = await g.evaluate("(async () => { const i = document.querySelector('.ourpic img'); if (!i) return 0; await i.decode().catch(() => 0); return i.naturalWidth; })()"); q = await g.evaluate("[__map.getCenter().lng, __map.getCenter().lat]"); ok(f"{x['n']}: opens, with its picture and its month, on the map", x['n'] in v and x['t'] in v and x['d'] in v and r > 200 and ('l' in x or 'חזרה לרשימה' in v) and abs(q[0] - x['p'][0]) < .2 and abs(q[1] - x['p'][1]) < .2, (r, q, v[:200]))
            if 'v' in x:
                await g.click('[data-act=spplay]'); await g.wait_for_timeout(1500); w = await g.evaluate("(() => { const v = document.querySelector('.spvid'); return v ? [v.readyState, v.videoHeight, v.error && v.error.message] : null; })()"); ok(f"{x['n']}: the clip plays", w and w[0] >= 2 and w[1] == 960, w)
            if x['i'] in ('ramon', 'gevim'): (await g.evaluate("(document.querySelector('.ourpic')).scrollIntoView()"), await g.wait_for_timeout(400), await g.screenshot(path=f"/tmp/rt/sp_{x['i']}.png"))
        await g.goto('about:blank'); await g.goto(URL); await g.wait_for_timeout(3500); await g.evaluate("__map.jumpTo({center:[34.75,30.75],zoom:10.2})"); await g.wait_for_timeout(2000); n = await g.evaluate("[...document.querySelectorAll('.sppin')].filter(e => getComputedStyle(e).display !== 'none').length"); ok('the pins are on the map from near', n == len(S), n); await g.screenshot(path='/tmp/rt/sp_map.png'); await g.evaluate("__map.jumpTo({zoom:8})"); await g.wait_for_timeout(800); ok('and not from far', await g.evaluate("[...document.querySelectorAll('.sppin')].every(e => getComputedStyle(e).display === 'none')"))
        await c.set_offline(True); ok('no errors', not er, er[:3]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
