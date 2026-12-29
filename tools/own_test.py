# A route of the user's own (imported from a GPX file) gets the full study on the device: zones, grades, points along the way, fuel.
# Then a real drive along it: the warning before a graded stretch, and the spoken prompts (with a stand-in Hebrew voice).
# usage: python3 tools/own_test.py URL GPX
import sys, asyncio, re, math
from playwright.async_api import async_playwright
URL, GPX = sys.argv[1], sys.argv[2]
raw = open(GPX, encoding='utf-8', errors='replace').read()
pts = [(float(lo), float(la)) for la, lo in re.findall(r'<(?:trkpt|rtept)[^>]*lat="([\d.]+)"[^>]*lon="([\d.]+)"', raw)]
VOICE = """
  window.__said = [];
  { const pl = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { const m = /dor-(\\w+)/.exec(this.src); if (m) window.__said.push('דור:' + m[1]); return pl.call(this); }; }
  const v = { lang: 'he-IL', name: 'stand-in', default: false, localService: true, voiceURI: 'x' };
  const ss = { getVoices: () => [v], speak: u => window.__said.push(u.text), cancel: () => {}, addEventListener: () => {}, removeEventListener: () => {}, speaking: false, pending: false };
  Object.defineProperty(window, 'speechSynthesis', { value: ss, configurable: true });
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], geolocation={'longitude': pts[0][0], 'latitude': pts[0][1], 'accuracy': 8}, locale='he-IL', timezone_id='Asia/Jerusalem')
        pg = await ctx.new_page()
        logs, bad = [], []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');" + VOICE)
        await pg.goto(URL); await pg.wait_for_timeout(3500)
        ev = pg.evaluate
        def ok(name, cond, extra=''):
            print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if extra != '' else ''), flush=True)
            if not cond: bad.append(name)
        async def fix(pt, acc=8): await ctx.set_geolocation({'longitude': pt[0], 'latitude': pt[1], 'accuracy': acc}); await pg.wait_for_timeout(240)

        await pg.set_input_files('#gpxFile', GPX); await pg.wait_for_timeout(2500)
        r = await ev("(() => { const r = __masei.state.routes.find(x => x.mine); return r && { km: r.km, zones: r.zones, fords: r.fords, gates: r.gates, near: r.near, fuel: r.fuel, along: (r.along || []).map(a => a[0] + ' ' + a[2]), gr: r.gr && { km: r.gr.km, max: r.gr.max, graded: r.gr.graded, solid: r.gr.solid, runs: r.gr.runs.map(x => [Math.round(x[0]), Math.round(x[1]), x[2], x[3]]) } }; })()")
        ok('the imported route was studied on the device', bool(r and r['zones'] and r['gr']), r and {k: r[k] for k in ('km', 'zones', 'fords', 'gates')})
        ok('nearest town and fuel found from the search index', bool(r['near'] and r['fuel']), [r['near'], r['fuel']])
        print('     along:', r['along'][:8]); print('     grades:', r['gr']['km'], 'max', r['gr']['max'], '| runs', r['gr']['runs'][:6])
        txt = await ev("document.querySelector('#view').innerText")
        ok('route screen lists the zones', ('בשמורה' in txt or 'בשטח צבאי' in txt) if (r['zones']['res'] >= 0.3 or r['zones']['mil'] >= 0.3) else True)
        ok('route screen has the grade summary', 'דירוג' in txt, [l for l in txt.split('\n') if 'דירוג' in l][:2])
        ok('route screen no longer says imported routes are unchecked', 'אין כאן בדיקה' not in txt and 'עוד לא נטענה' not in txt)
        feats = await ev("__map.getSource('grade')._data.features.length")
        hard = [x for x in r['gr']['runs'] if x[2] >= 3]
        ok('grade colour drawn on the route line', feats == len(hard), f'{feats} features, {len(hard)} runs of grade 3+')
        await pg.evaluate("document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(500)
        row = await ev("(document.querySelector('#view .list:not(.near) [data-route]') || {innerText: ''}).innerText.replace(/\\n+/g, ' | ')")
        ok('home row shows the badges', (('עד דירוג' in row) if r['gr']['max'] >= 3 else True) and (('שמורה' in row) if r['zones']['res'] >= 1 else True), row)
        await pg.reload(); await pg.wait_for_timeout(4000)
        r2 = await ev("(() => { const r = __masei.state.routes.find(x => x.mine); return r && { zones: r.zones, max: r.gr && r.gr.max, near: r.near, along: (r.along || []).length }; })()")
        ok('after a reload the route is studied again by itself', bool(r2 and r2['zones'] and r2['max'] == r['gr']['max'] and r2['near']), r2)

        # ---- settings: the voice switch
        await pg.click('#btnLayers'); await pg.wait_for_timeout(400)
        sw = await ev("(() => { const b = document.querySelector('#view [data-opt=voice]'); return b && [b.getAttribute('aria-checked'), b.disabled, b.innerText.replace(/\\n+/g, ' | ')]; })()")
        ok('voice switch is on when the phone has a Hebrew voice', bool(sw) and sw[0] == 'true' and sw[1] is False, sw)
        await pg.click('#view [data-opt=voice]'); await pg.wait_for_timeout(250)
        await pg.click('#view [data-opt=voice]'); await pg.wait_for_timeout(250)
        said = await ev("window.__said.slice()")
        ok('turning the voice on says so', said == ['הנחיות בקול פועלות.'], said)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)

        # ---- a real drive: start 350 m before the first hard stretch, and drive into it
        runs = [x for x in r['gr']['runs'] if x[2] >= 4]
        if runs:
            tgt = runs[0][0]
            cum, i0, i1 = 0.0, 0, len(pts) - 1
            def hav(a, b):
                p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0]); dp = p2 - p1
                h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
                return 2 * 6371008.8 * math.asin(math.sqrt(h))
            cums = [0.0]
            for a, c in zip(pts, pts[1:]): cums.append(cums[-1] + hav(a, c))
            def at(m):                                   # a position on the route's line, m metres from its start
                m = max(0.0, min(m, cums[-1])); i = max(1, next(i for i, c in enumerate(cums) if c >= m)); f = (m - cums[i - 1]) / ((cums[i] - cums[i - 1]) or 1)
                return (pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f)
            walk = [at(m) for m in range(int(max(0, tgt - 500)), int(tgt + 160), 40)]
            pts_drive = walk; i0, i1 = 0, len(walk) - 1
            await fix(pts_drive[i0])
            await pg.click('#view [data-route]'); await pg.wait_for_timeout(700)
            await ev("window.__said.length = 0")
            await pg.click('#view [data-act=go]'); await pg.wait_for_timeout(1800)
            toasts = []
            for i in range(i0, i1 + 1):
                await fix(pts_drive[i]); t = await ev("document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent")
                if t and t not in toasts: toasts.append(t)
            said = await ev("window.__said.slice()")
            real = [x for x in said if x.strip()]          # 0.10: inside the tap a silent blank is spoken first, so that the phone lets the app speak later
            ok('drive starts with a spoken line', bool(real) and (real[0].startswith('דרך צלחה') or real[0] == 'דור:start') and said[0] == ' ', said[:2])
            ok('a hard stretch is announced once, before it', sum(1 for t in toasts if 'דרך בדירוג' in t) == 1 and sum(1 for t in said if 'דרך בדירוג' in t) == 1, [t for t in toasts if 'דירוג' in t] + [t for t in said if 'דירוג' in t])
            off = (pts_drive[i1][0] + 0.004, pts_drive[i1][1])
            await fix(off); await fix(off); await fix(pts_drive[i1]); await fix(pts_drive[i1])
            said = await ev("window.__said.slice()")
            ok('leaving the route and coming back are spoken', 'דור:off' in said and 'דור:back' in said, said[-4:])
            await pg.click('#view [data-act=stop]'); await pg.wait_for_timeout(600)
            n = await ev("window.__said.length"); await fix(pts_drive[i1]); await pg.wait_for_timeout(300)
            ok('nothing is spoken after the drive is stopped', (await ev("window.__said.length")) == n)
        else: print('note: no grade 4-5 stretch on this route; drive test skipped')
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:12]]
        print('RESULT', 'all passed' if not bad and not logs else f'{len(bad)} failed: {bad}')
        await b.close()
asyncio.run(main())
