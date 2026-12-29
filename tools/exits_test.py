"""Guidance on a highway (0.21): the drive starts by itself when already on the way, the exit is said half a minute before it with the lane and the sign, roundabouts, the map turns with the road, the way back is a real way, and the trips of 2027.  exits_test.py URL"""
import asyncio, sys, math
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:900]), flush=True); (None if c else bad.append(n))
FAKE = """(() => { let cb = null; window.__fix = (lon, lat, h, v) => { window.__last = { coords: { longitude: lon, latitude: lat, accuracy: 6, altitude: 40, heading: h, speed: v }, timestamp: Date.now() }; if (cb) cb(window.__last); };
 const g = { watchPosition: f => { cb = f; if (window.__last) setTimeout(() => f(window.__last), 20); return 7; }, clearWatch: () => { cb = null; }, getCurrentPosition: f => { if (window.__last) setTimeout(() => f(window.__last), 20); } }; Object.defineProperty(navigator, 'geolocation', { value: g, configurable: true });
 window.__said = []; const S = { getVoices: () => [{ lang: 'he-IL', name: 'x' }], addEventListener: () => {}, cancel: () => {}, speak: u => { __said.push(u.text); if (u.onend) setTimeout(u.onend, 5); } }; Object.defineProperty(window, 'speechSynthesis', { value: S, configurable: true }); window.SpeechSynthesisUtterance = function (t) { this.text = t; };
 HTMLMediaElement.prototype.play = function () { __said.push('[' + (this.src || '').split('/').pop().slice(0, 40) + ']'); setTimeout(() => this.onended && this.onended(), 5); return Promise.resolve(); }; })()"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        c = await b.new_context(viewport={'width': 390, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block'); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); ev = g.evaluate
        await g.add_init_script(FAKE + ";localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.instx', String(Date.now()));window.__last={coords:{longitude:34.79,latitude:32.06,accuracy:6,altitude:40,heading:null,speed:0},timestamp:Date.now()};")
        await g.goto(URL + '#p=31.94230,34.83490&n=החצב_20'); await g.wait_for_timeout(9000)
        await g.click('#view [data-act=routeto]')
        for _ in range(60):
            if await ev("!!document.querySelector('#statBox')"): break
            await g.wait_for_timeout(500)
        R = "__masei.state.routes.find(r => r.id === __masei.state.sel)"
        info = await ev(f"(() => {{ const r = {R}; return {{ n: r.name, km: r.km, len: r.cum[r.cum.length - 1] }}; }})()"); print(info)
        await ev("document.querySelector('#sheet').className = 'peek'"); await g.wait_for_timeout(500); await g.screenshot(path='/tmp/qa/x1.png'); ok('with the board down, the start button is in sight', await ev("(() => { const r = document.querySelector('.gopill').getBoundingClientRect(); return r.height > 40 && r.bottom < innerHeight; })()"))
        pts = await ev(f"(() => {{ const r = {R}, out = []; const cum = r.cum, tot = cum[cum.length - 1]; let i = 0; for (let s = 0; s < tot; s += 25) {{ while (cum[i + 1] < s) i++; const a = r.flat[i], b = r.flat[i + 1], f = (s - cum[i]) / ((cum[i + 1] - cum[i]) || 1); out.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, s]); }} return out; }})()")
        def head(a, q): return (math.degrees(math.atan2((q[0] - a[0]) * math.cos(math.radians(a[1])), q[1] - a[1])) + 360) % 360
        k0 = 30; started = None; log = []
        for k in range(k0, len(pts) - 1):
            a, q = pts[k], pts[k + 1]; await ev(f"__fix({a[0]},{a[1]},{head(a, q)},25)"); await g.wait_for_timeout(35)
            if started is None and await ev("!!__masei.state.nav"): started = k; T = await ev("__masei.state.nav.r.turns.map(t => [Math.round(t.s), Math.round(t.d), t.k || '', t.t || '', t.r || ''])"); print('turns', T)
            if started is not None and k % 6 == 0:
                x = await ev("[document.querySelector('#navDist').textContent, document.querySelector('#navText').textContent]"); log.append((round(a[2]), *x))
                ex = [t for t in T if t[2] == 'ex']
                if ex and 0 < ex[-2][0] - a[2] < 700 and not any(l[0] == -1 for l in log): await g.wait_for_timeout(1500); await g.screenshot(path='/tmp/qa/x2.png'); log.append((-1, '', '')); br = await ev("[__map.getBearing(), __map.getPitch()]"); ok('the map looks along the road', abs(((br[0] - head(a, q)) + 540) % 360 - 180) < 25 and br[1] > 40, (br, head(a, q)))
            if not await ev("!!__masei.state.nav") and started is not None: break
        ok('the guidance started by itself', started is not None and started - k0 <= 6, started); S = await ev('__said'); print('\n'.join(S))
        ok('an exit is on the way, with its sign', any(t[2] == 'ex' and t[3] for t in T), T); far = [s for s in S if 'נתיב' in s]; ok('said well before, with the lane', bool(far), S); ok("Dor's voice opens the drive", any(s.startswith('[dor-start') for s in S), S[:4])
        sg = [t[3].split(',')[0] for t in T if t[2] == 'ex' and t[3] and t[0] > 1500]; ok('every exit of the way is said with its sign', all(any(x in s for s in S) for x in sg), (sg, S)); ok('no call to leave for Waze on a way of roads', not any('Waze' in s for s in S))
        print(log[:4], '...', log[-6:])
        # ---- on the map before a drive, moving: the map turns with the road
        c2 = await b.new_context(viewport={'width': 390, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block'); g = await c2.new_page(); ev = g.evaluate; g.on('pageerror', lambda e: errs.append(str(e)))
        await g.add_init_script(FAKE + ";localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');window.__last={coords:{longitude:34.7705,latitude:31.9535,accuracy:6,altitude:40,heading:90,speed:20},timestamp:Date.now()};"); await g.goto(URL); await g.wait_for_timeout(8000)
        await g.click('#btnLocate'); await g.wait_for_timeout(1500); ok('the position button, on the move: the map faces the way we drive', abs(await ev('__map.getBearing()') - 90) < 3, await ev('__map.getBearing()'))
        # ---- the way back
        await ev("location.hash = '#p=31.94230,34.83490&n=החצב_20'"); await g.wait_for_timeout(2500); await ev("__fix(34.7705,31.9535,null,0)"); await g.click('#view [data-act=routeto]')
        for _ in range(60):
            if await ev("!!document.querySelector('#statBox')"): break
            await g.wait_for_timeout(500)
        one = await ev(f"(() => {{ const r = {R}; return [r.id, r.flat[0], r.flat[r.flat.length - 1], r.cum[r.cum.length - 1]]; }})()"); await ev("document.querySelector('#view [data-act=turnround]').click()"); await g.wait_for_timeout(5000)
        two = await ev(f"(() => {{ const r = {R}; return [r.id, r.flat[0], r.flat[r.flat.length - 1], r.cum[r.cum.length - 1], !!r.turned]; }})()"); d = lambda a, q: math.hypot((a[0] - q[0]) * 94500, (a[1] - q[1]) * 110540)
        ok('the way back is worked out on the roads, not mirrored', two[0] != one[0] and not two[4] and d(two[1], one[2]) < 60 and d(two[2], one[1]) < 60, (one, two)); print('there', round(one[3]), 'back', round(two[3]))
        # ---- trips
        await ev("location.hash = '#trips'"); await g.wait_for_timeout(2500); t = await ev("document.querySelector('#view').innerText"); ok('all the trips of 2027 are on the board, by date', all(x in t for x in ('14–15.1.2027', '25–26.2.2027', '25–26.4.2027', '13–14.5.2027', '15–16.7.2027', '17.8.2027', '18–19.10.2027', '4–5.11.2027', '28–29.12.2027')) and t.index('25–26.2.2027') < t.index('28–29.12.2027'), t); ok('and lead to their pages', await ev("[...document.querySelectorAll('#view a.row')].filter(a => /2027$/.test(a.href)).length") == 7, ''); await g.screenshot(path='/tmp/qa/x3.png')
        ok('no errors', not errs, errs[:3]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
