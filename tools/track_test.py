#!/usr/bin/env python3
"""0.30: the line that was really driven is kept beside the planned one; a camera inside the drive; and a drive that was cut off. usage: python3 tools/track_test.py URL"""
import sys, asyncio, json
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:500]}' if not c else ''), flush=True)
    if not c: bad.append(n)
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.srv.test', JSON.stringify('http://127.0.0.1:8799'));"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']); er = []
        r = next(x for x in json.load(open('web/app/routes.json')) if x['id'] == 'adasha'); c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, permissions=['geolocation', 'camera', 'microphone'], geolocation={'longitude': 35.2, 'latitude': 31.4}, service_workers='block')
        async def page():
            g = await c.new_page(); g.on('pageerror', lambda e: er.append(str(e))); await g.add_init_script(INIT); await g.goto(URL + '#t=adasha'); await g.wait_for_timeout(5000); return g
        g = await page(); F = await g.evaluate("(() => { const r = __masei.state.routes.find(x => x.id === 'adasha'), o = []; for (let i = 0; i < r.flat.length && r.cum[i] < 9000; i++) if (!o.length || r.cum[i] - o[o.length - 1][2] > 60) o.push([r.flat[i][0], r.flat[i][1], r.cum[i]]); return o; })()")
        async def go(q, w=90): await c.set_geolocation({'longitude': q[0], 'latitude': q[1], 'accuracy': 6}); await g.wait_for_timeout(w)
        await go(F[0], 500); T = lambda: g.inner_text('#view'); act = lambda a, i=0: g.evaluate("([a, i]) => { const e = document.querySelectorAll(`[data-act=${a}]`)[i]; if (e) e.click(); return !!e; }", [a, i])
        await g.evaluate("document.querySelector('#view .cta[data-act=go]').click()"); await g.wait_for_timeout(2500); await go(F[0], 1200); ok('in a drive', await g.evaluate("!!(__masei.state.nav && __masei.state.nav.gps)"), await T())
        n = len(F); a, z = n // 3, n // 3 + 14
        for i, q in enumerate(F):
            if a <= i < z: k = min(i - a, z - 1 - i, 4) / 4; q = [q[0] + .004 * k, q[1] + .0035 * k]      # a way around, some 500 metres aside
            await go(q)
            if i == a // 2:
                await act('cam'); await g.wait_for_timeout(1800); ok('the camera is inside the drive, and the guidance stays above it', await g.evaluate("!!document.querySelector('#cam video').videoWidth && document.querySelector('#camNav').textContent.length > 3")); await g.click('#camS'); await g.wait_for_timeout(900); t = await g.inner_text('#cam'); ok('a photo is kept, only here', 'רק אצלכם' in t and 'אחרי אישור' in t, t); await g.screenshot(path='/tmp/rt/cam.png')
                await g.click('#camV'); await g.wait_for_timeout(2300); await g.click('#camV'); await g.wait_for_timeout(1200); m = await g.evaluate("JSON.parse(localStorage['masei.pts'])"); ok('a clip too, at the same place', len(m) == 1 and [x['v'] for x in m[0]['media']] == [0, 1] and 'pub' not in m[0], m); await g.click('#camX'); await g.wait_for_timeout(300); ok('back to the drive, which never stopped; the camera is off', await g.evaluate("!document.querySelector('#cam') && !!__masei.state.nav"))
        # cut off in the middle, and on again
        await g.evaluate("__masei.state.nav.keepT = 0"); await go([F[-1][0] + 1e-5, F[-1][1]], 1500); d = await g.evaluate("JSON.parse(localStorage['masei.navdraft'] || 'null')"); ok('the line is kept while driving', d and len(d.get('tr') or []) > 40, d and len(d.get('tr') or [])); await g.close()
        g = await page(); await g.evaluate("location.hash=''; document.querySelector('#view .back') && document.querySelector('#view .back').click()"); await g.wait_for_timeout(500); await act('navresume'); await g.wait_for_timeout(2000); await go([F[-1][0] + 3e-4, F[-1][1]], 1500); await act('stop'); await g.wait_for_timeout(1500); t = await T(); ok('the end: what was planned and what was driven', 'הדרך שנסעתם בפועל' in t and 'במקום אחד נסעתם אחרת' in t, t[:900]); ok('and the photos', await g.evaluate("document.querySelectorAll('#camPics figure').length") == 1); await g.wait_for_timeout(900); await g.screenshot(path='/tmp/rt/trk.png')
        k = await g.evaluate("JSON.parse(localStorage['masei.tracks'])"); ok('kept by itself', len(k) == 1 and len(k[0]['pts']) > 60); ok('drawn on the map', await g.evaluate("(__masei.state.drove || []).length") == 1); await act('trkoff'); await g.wait_for_timeout(800)
        await act('trailkeep'); await g.wait_for_timeout(1200); ok('saved as a route of mine, by its own line', 'כמו שנסענו' in await T() and await g.evaluate("__masei.state.drove") is None, (await T())[:200]); await act('trailkeep'); await g.evaluate("location.hash='#t=adasha'"); await g.wait_for_timeout(1200); ok('the planned route tells that I drove here', 'נסעתם כאן' in await T()); await act('tripgo'); await g.wait_for_timeout(900); ok('and opens the drive again', 'במקום אחד נסעתם אחרת' in await T())
        await act('tripdel'); await act('tripdel'); await g.wait_for_timeout(400); ok('taken off: the line too', await g.evaluate("JSON.parse(localStorage['masei.tracks']).length") == 0); ok('no errors', not er, er[:3]); await b.close(); print('RESULT', 'all passed' if not bad else bad)
asyncio.run(main())
