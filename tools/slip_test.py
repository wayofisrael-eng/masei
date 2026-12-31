"""A turn by a slip lane is told (31.12.2026, from Idan's recording near Be'er Ya'akov), the exit of a roundabout is counted, the arrow agrees with the words, the map comes back to the vehicle by itself.  slip_test.py URL lonA latA lonB latB lonF latF"""
import asyncio, sys, math, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(HERE + '/exits_test.py', encoding='utf-8').read(); FAKE = SRC[SRC.index('FAKE = """') + 10:SRC.index('})()"""', SRC.index('FAKE = """')) + 4]
URL = sys.argv[1]; A = [float(x) for x in sys.argv[2:4]]; B = [float(x) for x in sys.argv[4:6]]; FK = [float(x) for x in sys.argv[6:8]]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:900]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        c = await b.new_context(viewport={'width': 360, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block'); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); ev = g.evaluate
        await g.add_init_script(FAKE + ";localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.instx', String(Date.now()));window.__last={coords:{longitude:%f,latitude:%f,accuracy:6,altitude:40,heading:null,speed:0},timestamp:Date.now()};" % (A[0], A[1]))
        await g.goto(URL + f'#p={B[1]},{B[0]}&n=יעד'); await g.wait_for_timeout(9000); await g.click('#view [data-act=routeto]')
        for _ in range(60):
            if await ev("!!document.querySelector('#statBox')"): break
            await g.wait_for_timeout(500)
        R = "__masei.state.routes.find(r => r.id === __masei.state.sel)"
        pts = await ev(f"(() => {{ const r = {R}, out = []; const cum = r.cum, tot = cum[cum.length - 1]; let i = 0; for (let s = 0; s < tot; s += 12) {{ while (cum[i + 1] < s) i++; const a = r.flat[i], b = r.flat[i + 1], f = (s - cum[i]) / ((cum[i + 1] - cum[i]) || 1); out.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, s]); }} return out; }})()")
        await ev("document.querySelector('#view [data-act=go]').click()"); await g.wait_for_timeout(2500); T = await ev("__masei.state.nav.r.turns.map(t => [Math.round(t.s), Math.round(t.d), t.k || '', t.fk || 0, t.x || 0])"); print('turns', T); d = lambda a, q: math.hypot((a[0] - q[0]) * 94500, (a[1] - q[1]) * 110540); at = min(pts, key=lambda q: d(q, FK))[2]; ok('the way passes at the junction', min(d(q, FK) for q in pts) < 15); t = [x for x in T if abs(x[0] - at) < 60]; ok('a right turn stands there', bool(t) and t[0][1] > 40 and t[0][2] == '', (at, T)); rb = [x for x in T if x[2] == 'rb']; ok('roundabouts after it, with the number of the exit', len(rb) >= 1 and any(x[4] for x in rb), T)
        def head(a, q): return (math.degrees(math.atan2((q[0] - a[0]) * math.cos(math.radians(a[1])), q[1] - a[1])) + 360) % 360
        k = max(0, int((at - 420) // 12)); log = []; shot = 0
        while k < len(pts) - 1 and pts[k][2] < at + 300:
            a, q = pts[k], pts[k + 1]; await ev(f"__fix({a[0]},{a[1]},{head(a, q)},12)"); await g.wait_for_timeout(120); x = await ev("[document.querySelector('#navDist').textContent, document.querySelector('#navText').textContent, document.querySelector('#navArrow svg').style.transform]"); log.append((round(a[2] - at), *x)); k += 1
            if not shot and -90 < a[2] - at < -40: shot = 1; await g.screenshot(path='/tmp/rt/slip1.png')
        print(*log[::3], sep='\n'); ok('before the junction it says to turn right', all('ימינה' in x[2] for x in log if -200 < x[0] < -25), log); st = [x for x in log if 'ממשיכים ישר' in x[2]]; ok('the arrow of "straight" is straight', all(x[3] == 'rotate(0deg)' for x in st), st[:3]); S = await ev('__said'); ok('and it was said aloud', any('ימינה' in s or 'tr' in s for s in S), S)
        await ev("(() => { const n = __masei.state.nav; n.free = true; n.freeT = Date.now() - 5000; document.querySelector('#navCtr').hidden = false; })()"); r = await ev("(() => { const e = [...document.querySelectorAll('#navFabs > *')].filter(x => x.offsetWidth); const q = document.querySelector('#navCtr'); return [Math.min(...e.map(x => x.getBoundingClientRect().left)) >= 0 && Math.max(...e.map(x => x.getBoundingClientRect().right)) <= innerWidth, q.getBoundingClientRect().height < 52 && q.scrollWidth <= q.clientWidth + 1, q.querySelector('span').getClientRects().length]; })()"); await g.screenshot(path='/tmp/rt/slip2.png'); ok('360 wide: every button is whole, and the words are on one line', r == [True, True, 1], r)
        a = pts[k]; await ev(f"__fix({a[0]},{a[1]},90,12)"); ok('five seconds after a touch the map is left alone', await ev("__masei.state.nav.free")); await ev("__masei.state.nav.freeT = Date.now() - 21000"); await ev(f"__fix({a[0]},{a[1]},90,12)"); await g.wait_for_timeout(200); ok('after twenty it comes back by itself', not await ev("__masei.state.nav.free"))
        ok('no errors', not errs, errs[:3]); await b.close(); print('RESULT', 'all passed' if not bad else bad)
asyncio.run(main())
