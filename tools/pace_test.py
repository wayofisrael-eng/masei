#!/usr/bin/env python3
"""The hour of arrival (0.49): a route with no times of its own is not taken for 15 km/h on asphalt, and a drive that took longer makes the next one longer. usage: pace_test.py URL SERVER_DIR"""
import os
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crew_test.py'), encoding='utf-8').read(); exec(compile(SRC[:SRC.index('async def store(route)')], 'c', 'exec'))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        c = await b.new_context(viewport={'width': 390, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', service_workers='block', geolocation={'latitude': 31.9405, 'longitude': 34.8305, 'accuracy': 8}, permissions=['geolocation']); await c.route(API + '/**', handle)
        g = await c.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)[:200])); await g.add_init_script(INIT); await g.add_init_script("{ const d = Date.now; window.__off = 0; Date.now = () => d.call(Date) + window.__off; }")
        ev = g.evaluate; S = 'window.__masei.state'
        async def click(t): await ev("t => { const x = [...document.querySelectorAll('#view button')].find(b => b.innerText.includes(t)); if (!x) throw new Error('no ' + t); x.click(); }", t)
        mins = lambda: ev("(() => { const t = document.querySelector('#navMin').textContent, m = /(\\d+)/.exec(t); return m ? +m[1] : t; })()")
        async def go(strip):
            await g.goto(URL + '#p=32.00063,34.83475&n=x'); await g.reload(); await g.wait_for_timeout(14000); pre = await ev("document.querySelector('.invn b').innerText"); await click('מסלול במסעי'); await g.wait_for_timeout(5000)
            if strip: await ev(f"(() => {{ const r = {S}.routes.find(x => x.id === {S}.sel); delete r.eta; delete r.tp; delete r.raw; }})()")      # as a route that came from a link or a group
            await click('יוצאים לדרך'); await g.wait_for_timeout(6000); return pre
        pre = await go(True); m = await mins(); ok('a route with no times of its own: 10 km through towns are 12 to 25 minutes, and not 38', isinstance(m, int) and 12 <= m <= 25, (pre, m))
        n = await ev(f"{S}.nav.r.cum.length"); pts = await ev(f"(() => {{ const r = {S}.nav.r, T = r.cum[r.cum.length - 1], o = []; let k = 1; for (let s = 0; s < T - 300; s += 110) {{ while (r.cum[k] < s) k++; const f = (s - r.cum[k - 1]) / ((r.cum[k] - r.cum[k - 1]) || 1), a = r.flat[k - 1], b = r.flat[k], P = r.tp; let i = 1; while (i < P.length - 1 && P[i][0] < s) i++; const d = P[i][0] - P[i - 1][0]; o.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, P[i - 1][1] + (d ? (P[i][1] - P[i - 1][1]) * (s - P[i - 1][0]) / d : 0)]); }} return o; }})()")
        last = 0; mid = None
        for i, q in enumerate(pts):                      # the drive takes half as long again as was expected
            await ev("ms => { window.__off += ms; }", (q[2] - last) * 1500); last = q[2]; await c.set_geolocation({'latitude': q[1], 'longitude': q[0], 'accuracy': 6}); await g.wait_for_timeout(170)
            if i == len(pts) // 2: mid = [await mins(), round((pts[-1][2] - q[2]) / 60, 1)]
        ok('in the middle of a slow drive what is left is told longer than the map says', isinstance(mid[0], int) and mid[0] > mid[1] * 1.05, mid)
        await ev("document.querySelector('[data-act=navstop], [data-act=navend], [data-act=navx]').click()"); await g.wait_for_timeout(1500); P = await ev("localStorage.getItem('masei.pace')"); 
        if not P: await ev("[...document.querySelectorAll('#view button')].filter(b => /סיום|לסיים|לעצור/.test(b.innerText))[0]?.click()"); await g.wait_for_timeout(1500); P = await ev("localStorage.getItem('masei.pace')")
        J = json.loads(P or '{}'); k = J.get('k', {}); r = sum(v[1] for v in k.values()) / max(1, sum(v[0] for v in k.values())); ok('what it took is kept: about one and a half of what was expected', 1.25 < r < 1.75 and len(J.get('log', [])) == 1, (P, r))
        q = await ev("localStorage.getItem('masei.rideq')"); post = await go(False); mm = lambda t: int(''.join(ch for ch in t if ch.isdigit())); ok('the next drive to the same place is told longer, and not wildly so', mm(pre) < mm(post) <= mm(pre) * 1.4, (pre, post))
        ok('no error in the page', not er, er); await b.close(); print('RESULT', 'FAILED: ' + '; '.join(bad) if bad else 'all passed')
asyncio.run(main())
