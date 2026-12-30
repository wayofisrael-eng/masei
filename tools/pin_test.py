#!/usr/bin/env python3
"""0.31: a touch on the map in the middle of a drive marks a place far from the vehicle. usage: python3 tools/pin_test.py URL"""
import sys, asyncio, json
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:500]}' if not c else ''), flush=True)
    if not c: bad.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); er = []
        c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, permissions=['geolocation'], geolocation={'longitude': 35.2, 'latitude': 31.4}, service_workers='block'); g = await c.new_page(); g.on('pageerror', lambda e: er.append(str(e)))
        await g.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');"); await g.goto(URL + '#t=adasha'); await g.wait_for_timeout(5000)
        F = await g.evaluate("(() => { const r = __masei.state.routes.find(x => x.id === 'adasha'), o = []; for (let i = 0; i < r.flat.length && r.cum[i] < 9000; i++) if (!o.length || r.cum[i] - o[o.length - 1][2] > 60) o.push([r.flat[i][0], r.flat[i][1], r.cum[i]]); return o; })()")
        async def go(q, w=250): await c.set_geolocation({'longitude': q[0], 'latitude': q[1], 'accuracy': 6}); await g.wait_for_timeout(w)
        act = lambda a, i=0: g.evaluate("([a, i]) => { const e = document.querySelectorAll(`[data-act=${a}]`)[i]; if (e) e.click(); return !!e; }", [a, i]); card = lambda: g.evaluate("document.querySelector('#navCard').hidden ? '' : document.querySelector('#navCard').innerText"); pts = lambda: g.evaluate("JSON.parse(localStorage['masei.pts'] || '[]')")
        await go(F[0], 500); await act('go'); await g.wait_for_timeout(2500)
        for q in F[:20]: await go(q)
        await g.wait_for_timeout(1500); X, Y = 90, 330; ll = await g.evaluate(f"(() => {{ const q = __map.unproject([{X}, {Y}]); return [q.lng, q.lat]; }})()"); await g.touchscreen.tap(X, Y); await g.wait_for_timeout(900); t = await card()
        ok('a touch on an empty place: the distance, and what to do', 'סימנתם במפה' in t and 'מכם' in t and 'לשמור נקודה' in t and 'לנסוע לשם' in t, t); ok('and a mark on the map', await g.evaluate("document.querySelectorAll('.spot.pinned').length") == 1); ok('the guidance is not covered', await g.evaluate("document.querySelector('#navCard').getBoundingClientRect().top >= document.querySelector('#navTop').getBoundingClientRect().bottom")); await g.screenshot(path='/tmp/rt/pin1.png'); ok('nothing kept yet', await pts() == [])
        await act('pinsave'); await g.wait_for_timeout(500); P = await pts(); at = await g.evaluate("__masei.state.pos"); d = lambda a, z: ((a[0] - z[0]) ** 2 + (a[1] - z[1]) ** 2) ** .5; ok('kept there, not where the vehicle is', len(P) == 1 and d(P[0]['p'], ll) < d(at, ll) / 3 and P[0]['rid'] == 'adasha', [P, ll, at]); await g.screenshot(path='/tmp/rt/pin2.png'); await act('pinname'); await g.wait_for_timeout(300); ok('a name with one touch', (await pts())[0]['name'] == 'תצפית'); ok('the drive goes on', await g.evaluate("!!__masei.state.nav") and await card() == '')
        await g.touchscreen.tap(X, Y + 60); await g.wait_for_timeout(700); await g.wait_for_timeout(12500); ok('no answer: it goes away, and nothing is kept', await card() == '' and len(await pts()) == 1 and await g.evaluate("document.querySelectorAll('.spot.pinned').length") == 0)
        await g.evaluate("document.querySelector('.mypin').click()"); await g.wait_for_timeout(300); t = await card(); ok('a touch on a saved mark: its name and distance, nothing to save again', 'תצפית' in t and 'מכם' in t and 'לשמור' not in t, t); await act('tipx')
        await g.touchscreen.tap(X, Y + 60); await g.wait_for_timeout(700); await act('pinrep'); await g.wait_for_timeout(500); t = await g.inner_text('#view'); ok('a report there', 'במקום שנגעתם בו' in t, t[:200]); await g.evaluate("document.querySelector('#view [data-rep=gate]').click()"); await g.wait_for_timeout(500); R = await g.evaluate("__masei.state.reports[0].p"); at = await g.evaluate("__masei.state.pos"); ok('it stands there', d(R, at) > .0005, [R, at])
        await g.evaluate("window.__p = null"); tgt = await g.evaluate("(() => { const r = __masei.state.routes.find(x => x.id === 'adasha'); let i = 0; while (r.cum[i] < 5200) i++; return [r.flat[i][0], r.flat[i][1]]; })()"); await g.evaluate(f"__masei.state.nav.free = true; __map.jumpTo({{center: {tgt}, zoom: 15, bearing: 0, pitch: 0, padding: {{top: 0, bottom: 0, left: 0, right: 0}}}})"); await g.wait_for_timeout(900); xy = await g.evaluate(f"(() => {{ const q = __map.project({tgt}); return [q.x + 24, q.y]; }})()")
        await g.touchscreen.tap(*xy); await g.wait_for_timeout(700); await act('pingo'); await g.wait_for_timeout(5000); n = await g.evaluate("(() => { const n = __masei.state.nav; return n && { back: n.back, main: n.main && n.main.id, dest: n.r.dest && n.r.dest.p, f: n.r.flat.map(q => [q[0], q[1]]) }; })()"); ok('drive there: a leg to the mark, and the route waits', n and n['back'] == 'pt' and n['main'] == 'adasha' and 'אל הנקודה שסימנתם' in await g.inner_text('#view'), n and [n['back'], n['main']])
        if n and n['back'] == 'pt':
            f = n['f']
            for q in f[::max(1, len(f) // 40)] + [f[-1]]: await go(q, 200)
            await go([f[-1][0] + 1e-6, f[-1][1]], 1500); m = await g.evaluate("(() => { const n = __masei.state.nav; return n && [n.r.id, n.main, n.back]; })()"); ok('there: back to the route by itself', m and m[0] == 'adasha' and not m[1], m)
        await act('stop'); await g.wait_for_timeout(1200); ok('after the drive the mark is in the summary', 'תצפית' in await g.inner_text('#view'), (await g.inner_text('#view'))[:500]); ok('no errors', not er, er[:3]); await b.close(); print('RESULT', 'all passed' if not bad else bad)
asyncio.run(main())
