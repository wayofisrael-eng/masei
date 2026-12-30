#!/usr/bin/env python3
"""0.28: Dor says the turns. Every recorded sentence is held against the turn that is really ahead and against its true distance.  navvoice_test.py URL"""
import time, asyncio, sys, math, re, json
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:700]), flush=True); (None if c else bad.append(n))
FAKE = """(() => { let cb = null; window.__fix = (lon, lat, h, v) => { window.__last = { coords: { longitude: lon, latitude: lat, accuracy: 6, altitude: 40, heading: h, speed: v }, timestamp: Date.now() }; if (cb) cb(window.__last); };
 const g = { watchPosition: f => { cb = f; if (window.__last) setTimeout(() => f(window.__last), 20); return 7; }, clearWatch: () => { cb = null; }, getCurrentPosition: f => { if (window.__last) setTimeout(() => f(window.__last), 20); } }; Object.defineProperty(navigator, 'geolocation', { value: g, configurable: true });
 window.__said = []; const S = { getVoices: () => [{ lang: 'he-IL', name: 'x' }], addEventListener: () => {}, cancel: () => {}, speak: u => { __said.push(u.text); if (u.onend) setTimeout(u.onend, 5); } }; Object.defineProperty(window, 'speechSynthesis', { value: S, configurable: true }); window.SpeechSynthesisUtterance = function (t) { this.text = t; };
 HTMLMediaElement.prototype.play = function () { __said.push('[' + (this.src || '').split('/').pop().slice(0, 40) + ']'); setTimeout(() => this.onended && this.onended(), 5); return Promise.resolve(); }; })()"""
R = "__masei.state.routes.find(r => r.id === __masei.state.sel)"
D = {'d0': 0, 'd50': 50, 'd100': 100, 'd200': 200, 'd300': 300, 'd500': 500, 'd1000': 1000}
def want(d, k, f):
    s = d > 0
    if k == 'rb': return 'rs' if abs(d) < 40 else 'ru' if abs(d) > 150 else 'rr' if s else 'rl'
    if k == 'ex': return ('kr' if s else 'kl') if f else ('er' if s else 'el')
    if not k and abs(d) >= 110: return 'tr2' if s else 'tl2'
    return 'tr' if s else 'tl'
async def drive(b, rid, v, heb=True, off=False):
    c = await b.new_context(viewport={'width': 390, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block'); g = await c.new_page(); ev = g.evaluate; errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
    it = next(x for x in json.load(open('web/app/catalog.json'))['items'] if x['id'] == rid); p0 = [it['p'][0][0] / 1e5, it['p'][0][1] / 1e5]; F = FAKE if heb else FAKE.replace("[{ lang: 'he-IL', name: 'x' }]", '[]')
    await g.add_init_script(F + f";localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');new MutationObserver(()=>{{document.querySelectorAll('.mpane[hidden]').forEach(e=>{{e.hidden=false}});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{{e.open=true}})}}).observe(document,{{subtree:true,childList:true}});localStorage.setItem('masei.opts', JSON.stringify(Object.assign(JSON.parse(localStorage.getItem('masei.opts')||'{{}}'),{{person:{'false' if off else 'true'},herVoice:false}})));window.__last={{coords:{{longitude:{p0[0]},latitude:{p0[1]},accuracy:6,altitude:40,heading:null,speed:0}},timestamp:Date.now()}};")
    await g.goto(URL + '#ln=' + rid + '&d=0'); await g.wait_for_timeout(8000); await ev("document.querySelector('#view .cta[data-act=go]').click()"); await g.wait_for_timeout(2500)
    if not await ev("!!(__masei.state.nav && __masei.state.nav.gps)"): await ev("(document.querySelector('[data-act=gonow]')||document.querySelector('[data-act=go]')).click()"); await g.wait_for_timeout(2500)
    ok(f'the drive began ({rid})', await ev("!!(__masei.state.nav && __masei.state.nav.gps)"))
    T = await ev("__masei.state.nav.r.turns.map(t => [t.s, t.d, t.k || '', !!t.f, t.t || t.r || ''])"); pts = await ev("(() => { const r = __masei.state.nav.r, out = [], cum = r.cum, tot = Math.min(cum[cum.length - 1], 4500); let i = 0; for (let s = 0; s < tot; s += %d) { while (cum[i + 1] < s) i++; const a = r.flat[i], b = r.flat[i + 1], f = (s - cum[i]) / ((cum[i + 1] - cum[i]) || 1); out.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]); } return out; })()" % v)
    await ev("__said.length = 0"); rows = []
    for k in range(1, len(pts)):
        a, q = pts[k - 1], pts[k]; h = (math.degrees(math.atan2((q[0] - a[0]) * math.cos(math.radians(a[1])), q[1] - a[1])) + 360) % 360
        x = await ev(f"(async () => {{ const n0 = __said.length; __fix({q[0]},{q[1]},{h},{v}); await new Promise(r => setTimeout(r, 28)); return [__masei.state.nav ? __masei.state.nav.s : -1, __said.slice(n0)]; }})()")
        if x[1]: rows.append(x)
        if k % 100 == 0: print('   ', k, 'of', len(pts), round(time.time() % 10000), flush=True)
    await c.close(); return T, rows, errs
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); J = [x for x in json.load(open('web/app/catalog.json'))['items'] if x['t'] == 'tour']; total = 0; kinds = set()
        for rid, v in ((J[2]['id'], 8), (J[40]['id'], 6), (J[26]['id'], 14)):
            T, rows, errs = await drive(b, rid, v); told, wrong, heard = set(), [], 0
            for s, said in rows:
                w = [m[1] for m in (re.match(r'\[dor-(\w+)\.m4a\]', q) for q in said) if m]
                for i, d in enumerate(w):
                    if d not in D or i + 1 >= len(w): continue
                    heard += 1; t = next((t for t in T if t[0] > s + 4), None); nd = t[0] - s if t else -1; kinds.add(w[i + 1])
                    if not t or w[i + 1] != want(t[1], t[2], t[3]) or (abs(nd - D[d]) > max(22, D[d] * .17) if d != 'd0' else nd > 46): wrong.append((round(s), d, w[i + 1], t and [round(z) if isinstance(z, float) else z for z in t], round(nd)))
                    if t: told.add(t[0])
            passed = [t for t in T if 120 < t[0] < 4300]; missed = [round(t[0]) for t in passed if t[0] not in told]; total += heard
            ok(f'{rid}: each of {heard} sentences is true, in side and in distance', heard > 3 and not wrong, wrong[:6]); near = sum(1 for m in missed if any(0 < m - t[0] < 180 for t in T)); print('   turns', len(passed), 'not said by themselves', len(missed), 'of them right after another', near); ok(f'{rid}: no turn is left out', len(missed) == near, missed); ok(f'{rid}: no errors', not errs, errs)
        print('kinds heard', sorted(kinds), total)
        T, rows, errs = await drive(b, J[2]['id'], 8, heb=False); S = [q for _, r in rows for q in r]; ok('a phone with no Hebrew voice hears the turns too', sum('dor-t' in q for q in S) > 3 and not any(not q.startswith('[') for q in S), S[:8])
        T, rows, errs = await drive(b, J[2]['id'], 8, off=True); S = [q for _, r in rows for q in r]; ok('switched off: the voice of the phone, as before', any('פנייה' in q for q in S) and not any(re.match(r'\[dor-(d\d|t[rl])', q) for q in S), S[:8])
        await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
