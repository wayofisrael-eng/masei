#!/usr/bin/env python3
"""The car's screen: the page with a stand-in for the Android side. usage: car_test.py URL"""
import sys, asyncio, json
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + ((' | ' + str(x)[:500]) if not c else ''), flush=True)
HOST = "window.__got=[];window.MaseiHost={car:true,post:m=>{window.__got.push(m)},on:f=>{window.__do=f}};"
AGREE = "try{localStorage.setItem('masei.terms',JSON.stringify((window.MASEI_TERMS||{v:1}).v))}catch(e){}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def ctx(host, w=800, h=480, pos=(34.69029, 30.95146)):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation={'latitude': pos[1], 'longitude': pos[0], 'accuracy': 8}, permissions=['geolocation'], service_workers='block')
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
            if host: await g.add_init_script(HOST)
            return c, g
        async def get(g, t, ms=20000, n=1):
            for _ in range(ms // 100):
                a = [x for x in await g.evaluate('window.__got') if x['t'] == t]
                if len(a) >= n: return a[-1]
                await g.wait_for_timeout(100)
            return None
        async def do(g, **m): await g.evaluate('m => window.__do(m)', m)
        c, g = await ctx(True); await g.goto(URL); r = await get(g, 'ready'); ok('before the terms are agreed to on the phone, the car is told so', r and r['terms'] is False, r)
        v = await g.evaluate('window.MASEI_TERMS.v'); await g.evaluate(f"localStorage.setItem('masei.terms','{v}')"); await g.reload(); r = await get(g, 'ready'); ok('ready', r and r['terms'] and r['map'] and not r['rest'], r); await g.wait_for_timeout(5000)
        seen = await g.evaluate("[...document.body.children].filter(e => e.getBoundingClientRect().height > 0).map(e => e.id)"); ok('only the map is on the screen', set(seen) == {'map', 'carOsm'}, seen)
        await do(g, c='box', l=.375, t=.125, r=.025, b=.042); await do(g, c='list'); L = await get(g, 'list'); I = L['items']; ok('the routes, nearest first', len(I) >= 6 and I[0].get('away') is not None and all(I[i]['away'] <= I[i+1]['away'] for i in range(len(I)-1)), I[:3]); print('  ', [(x['name'], x['km'], x['away']) for x in I[:4]])
        await do(g, c='find', q='עין עקב'); F = await get(g, 'found'); ok('a search, in the words of the app', F and any('עקב' in x['name'] for x in F['items']), F)
        rid = next(x['id'] for x in I if 'רמון' in x['name'] or True); await do(g, c='show', id=rid); await g.wait_for_timeout(2500); await g.screenshot(path='/tmp/qa/c1.png')
        await g.evaluate('window.__got=[]'); await do(g, c='go', id=rid, sim=True); n = await get(g, 'nav', n=4); ok('the simulated drive gives turns', n and n['sim'] and n['left'] > 0 and n['text'] and n['min'] is not None, n); await g.wait_for_timeout(7000); await g.screenshot(path='/tmp/qa/c2.png')
        n2 = await get(g, 'nav', n=8); ok('and it moves', n2 and n2['left'] < n['left'], (n, n2)); q = await g.evaluate('(() => { const q = window.__map.project(window.__masei.state.pos); return [q.x, q.y] })()'); ok('the vehicle stands in the middle of what the car leaves free', abs(q[0] - 540) < 25 and 250 < q[1] < 460, q)
        await do(g, c='dark', on=True); await g.wait_for_timeout(3500); await g.screenshot(path='/tmp/qa/c3.png'); ok('dark when the car asks', await g.evaluate("document.body.classList.contains('night')"))
        await do(g, c='pan', x=.15, y=0); z = await g.evaluate('window.__map.getZoom()'); await do(g, c='zoom', by=1); ok('zoom', await g.evaluate('window.__map.getZoom()') > z); await do(g, c='center'); await do(g, c='stop'); e = await get(g, 'end'); ok('stopped', bool(e))
        await g.evaluate('window.__got=[]'); await do(g, c='go', p=[34.7739, 30.8437], name='שדה בוקר <b>x</b>'); n = await get(g, 'nav', 60000); ok('to a place, along the roads', n and not n['sim'] and n['left'] > 5000 and '<' not in n['name'], (n, await g.evaluate('window.__got'))); await g.wait_for_timeout(3000); await g.screenshot(path='/tmp/qa/c4.png'); await do(g, c='stop')
        await g.evaluate('window.__got=[]'); far = I[-1]['id']; await do(g, c='go', id=far); n = await get(g, 'nav', 90000); ok('a far route: first the way to where it begins', n and n['then'] and 'תחילת' in n['name'], (n, await g.evaluate('window.__got'))); await do(g, c='stop')
        await g.evaluate('window.__got=[]'); await do(g, c='go', id='nothing'); f = await get(g, 'fail'); ok('a route that is not there is said, not a crash', bool(f)); await do(g, c='go', p=[2, 48], name='x'); await do(g, c='zzz'); await g.evaluate('window.__do(null)'); await g.evaluate("window.__do('x')")
        c2, k = await ctx(False, 390, 780); await k.goto(URL); await k.wait_for_timeout(6000); ok('on a phone nothing changed', not await k.evaluate("document.body.classList.contains('incar')") and await k.evaluate("document.querySelector('#sheet').getBoundingClientRect().height > 0"))
        ok('no errors', not errs, errs); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
