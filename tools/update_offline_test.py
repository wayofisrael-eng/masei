#!/usr/bin/env python3
"""A phone that holds 0.9.1 (the live version) with its data, takes 0.10 by itself, and then works with no reception.
usage: python3 -I tools/update_offline_test.py URL OLD_DIR NEW_DIR SERVED_DIR GPX
The server at URL serves SERVED_DIR. The test fills it from OLD_DIR, uses the app, replaces its contents with NEW_DIR, and opens the app again.
"""
import sys, os, json, shutil, asyncio
from playwright.async_api import async_playwright
URL, OLD, NEW, SERVED, GPX = sys.argv[1:6]
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:600]) if (extra != '' and not cond) else ''), flush=True)
async def wait_js(pg, expr, timeout=30000):
    import time
    t0 = time.time()
    while True:
        try:
            if await pg.evaluate(expr): return True
        except Exception:
            pass
        if (time.time() - t0) * 1000 > timeout: raise TimeoutError('waited for: ' + str(expr)[:120])
        await pg.wait_for_timeout(150)
def fill(src):
    for n in os.listdir(SERVED):
        p = os.path.join(SERVED, n); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for n in os.listdir(src):
        s, d = os.path.join(src, n), os.path.join(SERVED, n)
        shutil.copytree(s, d, symlinks=False) if os.path.isdir(s) else shutil.copy2(os.path.realpath(s), d)
def version(d): return open(os.path.join(d, 'sw.js'), encoding='utf-8').read().split('VERSION = "')[1].split('"')[0]

async def main():
    fill(OLD); v_old, v_new = version(OLD), version(NEW)
    print('old', v_old, 'new', v_new, flush=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', permissions=['geolocation'], geolocation={'longitude': 34.801, 'latitude': 30.61, 'accuracy': 8})
        logs = []
        def watch(pg):
            pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:220]) if m.type == 'error' and 'GPU stall' not in m.text else None)
            pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)[:300]))
        txt = lambda pg, sel: pg.evaluate("s => (document.querySelector(s) || {}).textContent || ''", sel)
        # ---- the phone today: 0.9.1, terms agreed, the Negev saved, a route of the user's own, a point, a recording left in the middle
        pg = await ctx.new_page(); watch(pg)
        await pg.goto(URL); await pg.wait_for_timeout(2500)
        await pg.click('#btnAgree'); await pg.wait_for_timeout(400)
        await pg.evaluate("navigator.serviceWorker.ready.then(r => !!r.active)"); await pg.wait_for_timeout(1500)
        ks = await pg.evaluate("caches.keys()")
        ok('the phone starts on the live version', ('masei-shell-' + v_old) in ks and 'גרסת ניסוי' in (await pg.evaluate("fetch('app.js').then(r => r.text()).then(t => (t.match(/APP_V = '([^']+)'/) || [])[1])") and 'גרסת ניסוי'), ks)
        v_app = await pg.evaluate("fetch('app.js').then(r => r.text()).then(t => (t.match(/APP_V = '([^']+)'/) || [])[1])")
        v_old_app = (open(os.path.join(OLD, 'app.js'), encoding='utf-8').read().split("APP_V = '")[1].split("'")[0]); v_new_app = (open(os.path.join(NEW, 'app.js'), encoding='utf-8').read().split("APP_V = '")[1].split("'")[0])
        ok('and that version is the live one, ' + v_old_app, v_app == v_old_app, v_app)
        await pg.click('#view [data-act=offline]'); await pg.wait_for_timeout(400)
        await pg.click('#view [data-pack="r5"]')
        for _ in range(160):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("(() => { const k = JSON.parse(localStorage.getItem('masei.packs') || '{}'); return k.r5 && k.base ? 1 : 0; })()"): break
        kept = await pg.evaluate("caches.open('masei-maps-1').then(c => c.keys()).then(ks => ks.map(k => k.url.split('/').pop().split('?')[0]))")
        ok('on the live version the Negev and the general map are saved', sorted(k for k in kept if k.endswith('.pmtiles')) [:1] == ['base.pmtiles'] and 'r5.pmtiles' in kept, kept)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
        await pg.set_input_files('#gpxFile', GPX); await pg.wait_for_timeout(1500)
        mine0 = await pg.evaluate("localStorage.getItem('masei.mine')")
        ok('a route of the user is kept on 0.9.1', bool(mine0) and len(json.loads(mine0)) == 1, mine0 and mine0[:120])
        await pg.evaluate("localStorage.setItem('masei.recdraft', JSON.stringify({ t0: Date.now() - 600000, pts: [[34.80, 30.61, 800, Date.now() - 600000], [34.801, 30.611, 801, Date.now() - 590000], [34.802, 30.612, 803, Date.now() - 580000]] }))")
        draft0 = await pg.evaluate("localStorage.getItem('masei.recdraft')"); terms0 = await pg.evaluate("[localStorage.getItem('masei.terms'), localStorage.getItem('masei.termsAt')]")
        await pg.close()
        # ---- the new version goes up
        fill(NEW)
        pg = await ctx.new_page(); watch(pg); logs.clear()
        await pg.goto(URL)
        t_upd = None
        for i in range(40):
            await pg.wait_for_timeout(500)
            try:
                ks = await pg.evaluate("caches.keys()"); v = await pg.evaluate("window.__masei ? (document.documentElement.dataset.v || '') : ''")
            except Exception:
                continue
            if ('masei-shell-' + v_new) in ks and ('masei-shell-' + v_old) not in ks and await pg.evaluate("!!(window.__masei && window.ROUTER)"): t_upd = (i + 1) * 0.5; break
        ok('the new version is taken by itself on the next opening', t_upd is not None, ks)
        print('  taken after', t_upd, 's', flush=True)
        await wait_js(pg, 'window.__map && window.__masei && window.ROUTER', timeout=60000); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#view [data-act=about]').click()"); await pg.wait_for_timeout(500)
        ok('the About screen says ' + v_new_app, ('גרסת ניסוי ' + v_new_app) in await txt(pg, '#view'), (await txt(pg, '#view'))[:200])
        await pg.evaluate("(document.querySelector('#view .back') || document.querySelector('[data-act=home]')).click()"); await pg.wait_for_timeout(400)
        ok('the terms are not asked again', await pg.evaluate("document.querySelector('#first').hidden") and await pg.evaluate("[localStorage.getItem('masei.terms'), localStorage.getItem('masei.termsAt')]") == terms0)
        m0 = json.loads(mine0)[0]; m1 = json.loads(await pg.evaluate("localStorage.getItem('masei.mine')") or '[]')
        same = [m for m in m1 if m.get('id') == m0['id']]
        ok("the user's route is still there, point for point", len(same) == 1 and same[0]['name'] == m0['name'] and same[0]['pts'] == m0['pts'] and await pg.evaluate("id => __masei.state.routes.some(r => r.mine && r.id === id)", m0['id']), [m.get('name') for m in m1])
        rest = [m for m in m1 if m.get('id') != m0['id']]
        ok('the recording that was cut off comes back as a route, marked as restored, with its three points', len(rest) == 1 and rest[0].get('rec') and 'שוחזרה' in rest[0]['name'] and len(rest[0]['pts']) == 3 and await pg.evaluate("localStorage.getItem('masei.recdraft')") == 'null', rest)
        await pg.evaluate("id => document.querySelector('[data-route=\"' + id + '\"]') && document.querySelector('[data-route=\"' + id + '\"]').click()", m0['id']); await pg.wait_for_timeout(1500)
        ok("and the user's route opens, with its readiness block", m0['name'] in await txt(pg, '#view') and await pg.evaluate("!!document.querySelector('#readyBox')"), (await txt(pg, '#view'))[:160])
        await pg.evaluate("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(500)
        for _ in range(60):
            kept = await pg.evaluate("caches.open('masei-maps-1').then(c => c.keys()).then(ks => ks.map(k => k.url.split('/').pop().split('?')[0]))")
            if 'g5.bin' in kept and any(k.startswith('parks') for k in kept): break
            await pg.wait_for_timeout(500)
        ok('the road network of the region saved earlier comes down by itself, with the official reserves, and nothing else', sorted(kept) == ['base.pmtiles', 'g5.bin', 'parks-260111.pmtiles', 'r5.pmtiles'], kept)
        want = await pg.evaluate("__masei.state.manifest.graph.bands[4].bytes"); size = None
        for _ in range(80):                              # a road network kept by the older version is of another build: with reception it is replaced by itself
            size = await pg.evaluate("caches.open('masei-maps-1').then(c => c.keys().then(ks => { const k = ks.find(x => /g5\\.bin/.test(x.url)); return k ? c.match(k).then(r => r.blob()).then(b => b.size) : 0; }))")
            if size == want: break
            await pg.wait_for_timeout(500)
        ok('the kept road network is the one of the new version', size == want, (size, want))
        ok('no errors while updating', not logs, logs[:3]); logs.clear()
        # ---- and now: no reception at all
        await ctx.set_offline(True)
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && window.ROUTER', timeout=60000); await pg.wait_for_timeout(3000)
        ok('with no reception the app opens, on the new version', ('masei-shell-' + v_new) in await pg.evaluate("caches.keys()") and bool(await pg.evaluate("__masei.state.routes.length")))
        await pg.evaluate("__map.jumpTo({ center: [34.801, 30.61], zoom: 14 })"); await pg.wait_for_timeout(2500)
        drawn = await pg.evaluate("__map.queryRenderedFeatures().length")
        ok('the saved map of the Negev is drawn with no reception', drawn > 50, drawn)
        await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(1500)
        await wait_js(pg, 'ROUTER.has(4) || !!document.querySelector("#toast").textContent', timeout=20000)
        ok('the road network of the Negev is read from the device', await pg.evaluate("ROUTER.has(4)"), await txt(pg, '#toast'))
        two = await pg.evaluate("(() => { const a = ROUTER.snap([34.8010, 30.6100], 800), b = ROUTER.snap([34.8140, 30.6290], 800); return a && b ? [a.ll || a.p || [a.lon, a.lat], b.ll || b.p || [b.lon, b.lat]] : null; })()")
        ok('two spots on roads near Mitzpe Ramon are found in it', bool(two) and all(isinstance(x, list) and len(x) == 2 for x in two), two)
        if two:
            await pg.evaluate("ll => __map.fitBounds([[Math.min(ll[0][0], ll[1][0]), Math.min(ll[0][1], ll[1][1])], [Math.max(ll[0][0], ll[1][0]), Math.max(ll[0][1], ll[1][1])]], { padding: { top: 150, bottom: 260, left: 100, right: 60 }, duration: 0, maxZoom: 15 })", two); await pg.wait_for_timeout(1500)
            for ll in two:
                xy = await pg.evaluate("ll => { const p = __map.project(ll); return [p.x, p.y]; }", ll); await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(1200)
            s = await pg.evaluate("(() => { const pl = __masei.state.plan; return pl && { n: pl.pts.length, legs: pl.legs.map(l => ({ road: l.road, m: Math.round(l.m), k: l.pts.length })), hint: document.querySelector('#planHint').textContent, toast: document.querySelector('#toast').textContent }; })()")
            ok('planning with no reception: the line follows the roads of the saved region', bool(s) and s['n'] == 2 and len(s['legs']) == 1 and s['legs'][0]['road'] and s['legs'][0]['k'] > 2, s)
            print('  ', s, flush=True)
        # a spot in a region that was not saved: the line is straight, and the app says why
        await pg.evaluate("__map.jumpTo({ center: [35.30, 32.90], zoom: 13 })"); await pg.wait_for_timeout(1200)
        await pg.mouse.click(195, 300); await pg.wait_for_timeout(2500)
        t = await txt(pg, '#toast'); h = await txt(pg, '#planHint')
        ok('a tap in a region that was not saved: a straight line, and the app says the network did not come down', 'לא ירדה' in t or 'קו ישר' in t or 'ישר' in h, (t, h))
        ok('no errors with no reception', not [l for l in logs if 'ERR_INTERNET_DISCONNECTED' not in l and 'Failed to load resource' not in l], logs[:4])
        await b.close()
    print('RESULT:', 'all passed' if not bad else f'{len(bad)} FAILED: ' + '; '.join(bad))
asyncio.run(main())
