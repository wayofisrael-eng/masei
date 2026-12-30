#!/usr/bin/env python3
"""The second, stricter quality round (27.12.2026), written after reading what breaks web apps in the field:
a content security policy, the phone's rule that only a touch may start speech and sound, a screen that will not stay on,
an iPhone that deletes saved maps after a week in Safari, saved data that comes back in a wrong form, a kept file that no longer reads, fast fingers.
usage: python3 -I tools/qa2_test.py URL web/app/routes.json      (a build with the team's routes)
"""
import sys, json, asyncio, math
from playwright.async_api import async_playwright

async def wait_js(pg, expr, timeout=30000):
    """Wait until an expression is true in the page. Playwright's own wait_for_function evaluates a string inside the page, which the site's content security policy refuses; this asks from outside."""
    import time
    t0 = time.time()
    while True:
        try:
            if await pg.evaluate(expr): return True
        except Exception:
            pass
        if (time.time() - t0) * 1000 > timeout: raise TimeoutError('waited for: ' + str(expr)[:120])
        await pg.wait_for_timeout(150)
URL = sys.argv[1]
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
CSP = "window.__csp = []; document.addEventListener('securitypolicyviolation', e => window.__csp.push([e.violatedDirective, String(e.blockedURI).slice(0, 60)]));"
VOICE = """
  window.__said = []; window.__played = [];
  const v = { lang: 'he-IL', name: 'Test Hebrew', default: true, localService: true, voiceURI: 'test-he' };
  const ss = { getVoices: () => [v], speak: u => window.__said.push(u.text), cancel: () => {}, addEventListener: () => {}, removeEventListener: () => {}, speaking: false, pending: false };
  Object.defineProperty(window, 'speechSynthesis', { value: ss, configurable: true });
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  HTMLMediaElement.prototype.play = function () { window.__played.push(String(this.src).slice(0, 5)); window.__el = this; if (/start/.test(this.src)) window.__start = 1; return Promise.resolve(); };
"""
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:700]) if (extra != '' and not cond) else ''), flush=True)
TOAST = "document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent"
_R = json.load(open(sys.argv[2])); _R = _R['routes'] if isinstance(_R, dict) else _R
_flat = [q for part in next(x for x in _R if 'אשתאול' in x['name'])['parts'] for q in part]
def _along(m):
    d = 0
    for a, c in zip(_flat, _flat[1:]):
        seg = math.hypot((c[0] - a[0]) * 95000, (c[1] - a[1]) * 110540)
        if d + seg >= m: f = (m - d) / seg; return [a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f]
        d += seg
A, B = _along(30), _along(520)                         # two spots on the team's route from Eshtaol, half a kilometre apart: both on dirt roads of the map

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
        async def open_(vw=390, vh=844, init=INIT + CSP, wait="window.__map && window.__masei && __masei.state.routes.length", **kw):
            ctx = await b.new_context(viewport={'width': vw, 'height': vh}, locale='he-IL', timezone_id='Asia/Jerusalem', **kw); pg = await ctx.new_page(); pg.logs = []
            pg.on('console', lambda m: pg.logs.append(m.type + ': ' + m.text[:200]) if m.type == 'error' and 'GPU stall' not in m.text and 'Content Security Policy' not in m.text and 'Failed to load resource' not in m.text else None); pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR ' + str(e)[:300]))
            await pg.add_init_script(init); await pg.goto(URL); await wait_js(pg, wait, timeout=60000); await pg.wait_for_timeout(2500)
            return ctx, pg
        rid = None
        # ---- 1. the content security policy
        ctx, pg = await open_(); ev = pg.evaluate
        rid = await ev("__masei.state.routes.find(r => r.name.includes('אשתאול')).id")
        csp = await ev("(document.querySelector('meta[http-equiv=\"Content-Security-Policy\"]') || {}).content || ''")
        ok('the page carries a content security policy: scripts, styles, pictures, sounds and requests only from the site itself', all(x in csp for x in ("default-src 'self'", "script-src 'self'", "connect-src 'self'", "object-src 'none'", "form-action 'none'")) and "'unsafe-eval'" not in csp.replace("'wasm-unsafe-eval'", '') and "script-src 'self' blob: 'wasm-unsafe-eval';" in csp, csp)
        ok('and asks browsers not to tell other sites where a link was opened from', await ev("(document.querySelector('meta[name=referrer]') || {}).content") == 'no-referrer')
        r = await ev("(async () => { const s = document.createElement('script'); s.textContent = 'window.__inline = 1'; document.head.appendChild(s); const s2 = document.createElement('script'); s2.src = 'https://example.com/x.js'; document.head.appendChild(s2); let f = 'ok'; try { await fetch('https://example.com/collect?d=1', { mode: 'no-cors' }); } catch (e) { f = 'blocked'; } const im = new Image(); im.src = 'https://example.com/p.gif'; await new Promise(r => setTimeout(r, 700)); return [window.__inline, f, window.__csp.map(x => x[0]).sort()]; })()")
        ok('a script written into the page does not run; a script, a request and a picture from another site are refused', r[0] is None and r[1] == 'blocked' and any('script-src' in x for x in r[2]) and any('connect-src' in x for x in r[2]) and any('img-src' in x for x in r[2]), r)
        await ev("window.__csp.length = 0")
        # a walk through the app: nothing of its own is refused
        await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500)
        await ev("document.querySelector('[data-act=demo]').click()"); await pg.wait_for_timeout(3500); await ev("document.querySelector('[data-act=stop]').click()"); await pg.wait_for_timeout(900)
        await ev("document.querySelector('[data-act=home]').click()"); await pg.wait_for_timeout(600)
        await ev("document.querySelector('#btnLayers').click()"); await pg.wait_for_timeout(600); await ev("document.querySelector('[data-theme=night]').click()"); await pg.wait_for_timeout(1500); await ev("document.querySelector('[data-theme=day]').click()"); await pg.wait_for_timeout(1200)
        await ev("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
        await ev("location.hash = '#h=hab3fd96'"); await wait_js(pg, "__masei.state.her === 'hab3fd96'", timeout=15000); await pg.wait_for_timeout(1500)
        await ev("document.querySelector('[data-act=voicerec]').click()"); await pg.wait_for_timeout(1500); await ev("document.querySelector('[data-act=voicestop]').click()"); await wait_js(pg, "!!document.querySelector('#voiceBox audio')", timeout=8000)
        card = await ev("(async () => { const b = await (await fetch(URL.createObjectURL(__masei.state.herCards.values().next().value))).blob(); return b.size; })()")
        await ev("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
        await ev("document.querySelector('[data-act=plan]').click()"); await pg.wait_for_timeout(900)
        await ev("ll => __map.jumpTo({ center: ll, zoom: 14.5 })", _along(275)); await pg.wait_for_timeout(1500)
        for ll in (A, B):
            xy = await ev("ll => { const p = __map.project(ll); return [p.x, p.y]; }", ll); await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(1300)
        road = await ev("__masei.state.plan.legs.map(l => l.road)")
        await ev("document.querySelector('[data-act=planexit]').click()"); await pg.wait_for_timeout(300); await ev("document.querySelector('[data-act=planexit]').click()"); await pg.wait_for_timeout(500)
        v = await ev("window.__csp.slice()")
        ok('a walk through the app (a route, a demo drive, night and day, a card with its picture and a recording, a plan that follows roads): the policy refuses nothing of the app\u2019s own', v == [] and card > 30000 and road == [True] and not pg.logs, (v, card, road, pg.logs[:3]))
        await ctx.close()

        # ---- 2. only a touch may start speech and sound: the tap that starts a drive starts both
        ctx, pg = await open_(init=INIT + VOICE + "localStorage.setItem('masei.voices', JSON.stringify(['hab3fd96']));", permissions=['geolocation'], geolocation={'longitude': A[0], 'latitude': A[1], 'accuracy': 8}); ev = pg.evaluate
        await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500)
        r = await ev("(() => { window.__said.length = 0; window.__played.length = 0; document.querySelector('[data-act=go]').click(); return [window.__said.slice(), window.__played.slice(), !!__masei.state.nav]; })()")
        ok('inside the tap on "navigate", before any position arrives, a silent word is spoken and a silent sound is played: later the phone lets the app speak', r[0] == [' '] and r[1] == ['data:'] and r[2] is False, r)
        await wait_js(pg, "!!(__masei.state.nav && __masei.state.nav.gps)", timeout=15000); await pg.wait_for_timeout(1500)
        ok('and the first real words come after it: the recording, on the very element that the tap unlocked', await ev("window.__start === 1 && window.__played.includes('http:')")); await ev("window.__el.dispatchEvent(new Event('ended'))"); await pg.wait_for_timeout(300); ok('then the phone says how far', any('עד סוף המסלול' in x or 'עד תחילת המסלול' in x for x in await ev("window.__said.slice()")))
        await ctx.close()

        # ---- 3. a phone that will not keep its screen on
        for name, stub, want in (('has no way to keep the screen on', "Object.defineProperty(Navigator.prototype, 'wakeLock', { get: () => undefined, configurable: true }); delete Navigator.prototype.wakeLock;", True),
                                 ('refuses to keep the screen on (battery saver)', "Object.defineProperty(Navigator.prototype, 'wakeLock', { get: () => ({ request: () => Promise.reject(new DOMException('no', 'NotAllowedError')) }), configurable: true });", True),
                                 ('keeps the screen on', "Object.defineProperty(Navigator.prototype, 'wakeLock', { get: () => ({ request: () => Promise.resolve({ addEventListener() {}, release: () => Promise.resolve() }) }), configurable: true });", False)):
            ctx, pg = await open_(init=INIT + stub, permissions=['geolocation'], geolocation={'longitude': A[0], 'latitude': A[1], 'accuracy': 8}); ev = pg.evaluate
            await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500)
            await ev("document.querySelector('[data-act=go]').click()"); await wait_js(pg, "!!(__masei.state.nav && __masei.state.nav.gps)", timeout=15000)
            seen = ''
            for _ in range(16):
                await pg.wait_for_timeout(500); t = await ev(TOAST)
                if 'המסך עלול' in t: seen = t
            ok(f'a phone that {name}: ' + ('a few seconds into the drive the app says that navigation stops when the screen goes dark, and what to set' if want else 'no such notice'), (('הניווט נעצר' in seen and 'נעילה אוטומטית' in seen) if want else seen == ''), seen)
            await ctx.close()

        # ---- 4. an iPhone in Safari: saved maps can be deleted after a week
        UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
        ctx, pg = await open_(user_agent=UA); ev = pg.evaluate
        await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500)
        row = await ev("[...document.querySelectorAll('#readyBox .row')].map(r => r.innerText.replace(/\\n/g, ' | '))[1]")
        ok('on an iPhone in Safari the route screen says how to add the app to the home screen, and that without it saved maps can be deleted after a week', 'הוספה למסך הבית' in row and 'עלולות להימחק אחרי שבוע' in row, row)
        await ev("document.querySelector('[data-act=home]').click()"); await pg.wait_for_timeout(500)
        await ev("(document.querySelector('[data-act=offline]') || document.querySelector('[data-act=maps]') || [...document.querySelectorAll('#view button')].find(b => b.textContent.includes('מפות בלי קליטה'))).click()"); await pg.wait_for_timeout(800)
        v = await ev("document.querySelector('#view').innerText")
        ok('and the screen of saved maps opens with the same warning', 'מפות בלי קליטה' in v and 'עלולות להימחק אם לא פותחים את מסעי במשך שבוע' in v, v[:200]); await ctx.close()
        ctx, pg = await open_(user_agent=UA, init=INIT + "Object.defineProperty(Navigator.prototype, 'standalone', { get: () => true, configurable: true });"); ev = pg.evaluate
        await ev("(document.querySelector('[data-act=offline]') || document.querySelector('[data-act=maps]') || [...document.querySelectorAll('#view button')].find(b => b.textContent.includes('מפות בלי קליטה'))).click()"); await pg.wait_for_timeout(800)
        ok('opened from the home screen of an iPhone, there is no such warning', 'עלולות להימחק' not in await ev("document.querySelector('#view').innerText")); await ctx.close()

        # ---- 5. saved data that comes back in a wrong form
        junk = json.dumps([{'id': 't1', 't0': 1798000000000, 'km': '12.5', 'min': 'x', 'rid': 5, 'name': '<img src=x onerror="window.__xss=1">נסיעה', 'her': 'hab3fd96'}, {'id': 't2', 't0': 'never', 'km': 3}, 'text', None, {'id': 't3', 't0': 1798100000000, 'km': 4, 'her': ['hab3fd96', 7, {'a': 1}], 'name': None}])
        ctx, pg = await open_(init=INIT + f"localStorage.setItem('masei.trips', {json.dumps(junk)}); localStorage.setItem('masei.voices', JSON.stringify({{ a: 1 }})); localStorage.setItem('masei.snap', '\"yes\"');"); ev = pg.evaluate
        ok('a log of drives that came back damaged: the app opens, and shows the two drives that can be read', '2 נסיעות' in (await ev("(document.querySelector('#view [data-act=triplog]') || {}).innerText || ''")), await ev("(document.querySelector('#view [data-act=triplog]') || {}).innerText"))
        await ev("document.querySelector('#view [data-act=triplog]').click()"); await pg.wait_for_timeout(600); await ev("document.querySelector('#view [data-act=tripopen]').click()"); await pg.wait_for_timeout(1500)
        v = await ev("[document.querySelector('#view h2').textContent, document.querySelectorAll('#view img').length, window.__xss, document.querySelector('#view .stats').innerText.replace(/\\n/g, ' ')]")
        ok('its summary opens; a name that carries a script is shown as text and runs nothing', v[0] == 'סיכום הנסיעה' and v[1] == 0 and v[2] is None, v)
        await ev("location.hash = '#h=hab3fd96'"); await wait_js(pg, "__masei.state.her === 'hab3fd96'", timeout=15000); await pg.wait_for_timeout(1000)
        ok('a list of recordings that is not a list is read as empty', 'מקליטים עד דקה' in await ev("(document.querySelector('#voiceBox') || {}).innerText || ''") and not pg.logs, pg.logs[:3]); await ctx.close()

        # ---- 6. a kept road network that no longer reads, and fast fingers
        ctx, pg = await open_(); ev = pg.evaluate
        await ev("(async () => { const m = __masei.state.manifest, g = m.graph.bands.find(x => x.id === 'r4'), c = await caches.open('masei-maps-1'); await c.put(new URL(g.url, location.href).href + '?b=' + encodeURIComponent(m.built), new Response(new Blob([new Uint8Array(g.bytes)]), { headers: { 'content-type': 'application/octet-stream' } })); })()")
        await ev("ll => __map.jumpTo({ center: ll, zoom: 14.5 })", _along(275)); await pg.wait_for_timeout(1500); await ev("document.querySelector('[data-act=plan]').click()"); await pg.wait_for_timeout(1500)
        pts = [_along(30 + 98 * k) for k in range(6)]
        xy = await ev("pts => pts.map(ll => { const p = __map.project(ll); return [p.x, p.y]; })", pts)
        for x, y in xy: await pg.mouse.click(x, y)                      # six taps with no pause between them
        await wait_js(pg, "__masei.state.plan.pts.length === 6 && !__masei.state.plan.wait", timeout=15000); await pg.wait_for_timeout(500)
        s = await ev("(() => { const pl = __masei.state.plan; return [pl.pts.length, pl.legs.length, pl.legs.filter(l => l.road).length, pl.snaps.filter(Boolean).length, document.querySelectorAll('.pdot.plan').length]; })()")
        size = await ev("(async () => { const m = __masei.state.manifest, g = m.graph.bands.find(x => x.id === 'r4'), r = await (await caches.open('masei-maps-1')).match(new URL(g.url, location.href).href + '?b=' + encodeURIComponent(m.built)); const b = new Uint8Array(await (await r.blob()).arrayBuffer()); return [b.length === g.bytes, String.fromCharCode(b[0], b[1], b[2], b[3])]; })()")
        ok('a kept road network file that held nothing readable was thrown away and fetched again', size == [True, 'MSG1'], size)
        ok('six taps with no pause, while that file was still coming: six points in the order of the taps, five legs, and those between two roads follow the road', s[0] == 6 and s[1] == 5 and s[4] == 6 and s[2] >= 1 and s[3] >= 2, s)
        order = await ev("pts => __masei.state.plan.pts.map((p, i) => Math.hypot((p[0] - pts[i][0]) * 95000, (p[1] - pts[i][1]) * 110540))", pts)
        ok('each point lies by the tap that made it, in order', all(d < 400 for d in order), [round(d) for d in order])
        ok('no errors', not pg.logs, pg.logs[:3]); await ctx.close()
        print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
        await b.close()
asyncio.run(main())
