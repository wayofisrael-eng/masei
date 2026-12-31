# End-to-end check of the hosted build on a phone-size screen: service worker, saved map, no reception, real positions, recording.
# usage: python3 tools/field_test.py http://127.0.0.1:8766/ path/to/route.gpx
import sys, asyncio, re, math, json
from playwright.async_api import async_playwright
URL, GPX = sys.argv[1], sys.argv[2]
pts = [(float(lo), float(la)) for la, lo in re.findall(r'<trkpt lat="([-\d.]+)" lon="([-\d.]+)"', open(GPX, encoding='utf-8').read())]
def hav(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0]); dp = p2 - p1
    return 2 * 6371008.8 * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
def walk(pts, step, n, start=0):                    # n points every `step` metres along the line, from index `start`
    out = []; i = start; cur = pts[i]; left = step
    while len(out) < n and i < len(pts) - 1:
        d = hav(cur, pts[i + 1])
        if d < left: left -= d; i += 1; cur = pts[i]; continue
        f = left / d; cur = (cur[0] + (pts[i + 1][0] - cur[0]) * f, cur[1] + (pts[i + 1][1] - cur[1]) * f); out.append(cur); left = step
    return out
async def main():
    res = []; ok = lambda name, cond, extra='': (res.append((name, bool(cond))), print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra) if extra != '' else ''), flush=True))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], geolocation={'longitude': pts[0][0], 'latitude': pts[0][1], 'accuracy': 8}, locale='he-IL', timezone_id='Asia/Jerusalem')
        pg = await ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:220]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)[:300]))
        txt = lambda sel: pg.evaluate("s => (document.querySelector(s) || {}).textContent || ''", sel)
        toast = lambda: txt('#toast')
        async def fix(pt, acc=8): await ctx.set_geolocation({'longitude': pt[0], 'latitude': pt[1], 'accuracy': acc}); await pg.wait_for_timeout(260)
        await pg.goto(URL); await pg.wait_for_timeout(2500)
        await pg.click('#btnAgree'); await pg.wait_for_timeout(400)
        ready = await pg.evaluate("navigator.serviceWorker.ready.then(r => !!r.active)")
        await pg.wait_for_timeout(1500)
        shell = await pg.evaluate("caches.keys().then(async ks => { const k = ks.find(x => x.startsWith('masei-shell-')); return k ? (await (await caches.open(k)).keys()).length : 0; })")
        ok('service worker active, app files kept', ready and shell >= 30, f'{shell} files')
        ok('home with no routes explains what to do', 'עוד אין כאן מסלולים' in await txt('#view'))
        # ---- save the Negev map on the device
        await pg.click('#view [data-act=offline]'); await pg.wait_for_timeout(400)
        ok('field maps screen lists the files', await pg.locator('#view [data-pack][data-do=get]').count() == 10, await pg.locator('#view [data-pack]').count())
        await pg.click('#view [data-pack="r5"]')
        for _ in range(120):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("JSON.parse(localStorage.getItem('masei.packs') || '{}').r5 && JSON.parse(localStorage.getItem('masei.packs') || '{}').base ? 1 : 0"): break
        kept = await pg.evaluate("caches.open('masei-maps-1').then(c => c.keys()).then(ks => ks.map(k => k.url.split('/').pop()))")
        ok('the Negev file and the general map are on the device, and with the Negev its road network (0.10)', sorted(k.split('?')[0] for k in kept) == ['base.pmtiles', 'g5.bin', 'parks-260111.pmtiles', 'r5.pmtiles'], kept)
        ok('the screen says so', (await txt('#pk-r5')).startswith('שמורה במכשיר') and (await txt('#pk-base')).startswith('שמורה במכשיר'), await txt('#pk-r5'))
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
        # ---- import a route: it must stay after a reload
        await pg.set_input_files('#gpxFile', GPX); await pg.wait_for_timeout(1500)
        ok('import says it was kept on the device', 'נשמר במכשיר' in await toast(), await toast())
        # ---- no reception from here on
        await ctx.set_offline(True); logs.clear()
        await pg.reload(); await pg.wait_for_timeout(3500)
        ok('opens with no reception', 'המסלולים' in await txt('#view'), (await txt('#view h2'))[:30])
        ok('the imported route is still there', await pg.locator('#view .list:not(.near) [data-route]').count() == 1)
        await pg.evaluate("void __map.jumpTo({ center: [%f, %f], zoom: 12.5 })" % pts[0]); 
        for _ in range(30):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("__map.areTilesLoaded()"): break
        feats = await pg.evaluate("__map.queryRenderedFeatures().filter(f => f.source === 'r5').length")
        ok('saved map draws with no reception', feats > 20, f'{feats} features from the saved file')
        await pg.evaluate("void __map.jumpTo({ center: [35.5, 33.0], zoom: 12.5 })"); await pg.wait_for_timeout(2500)
        ok('a region that was not saved gets a plain notice', 'לא נשמר במכשיר' in await toast(), await toast())
        errs = [l for l in logs if 'error' in l.lower()]; ok('no errors in the console while offline', not errs, errs[:3]); logs.clear()
        # ---- a real drive, fed with positions along the route
        await pg.evaluate("document.querySelector('#view .list:not(.near) [data-route]').click()"); await pg.wait_for_timeout(1200)
        await fix(pts[0]); await pg.click('#view [data-act=go]'); await pg.wait_for_timeout(1500)
        ok('drive starts', await pg.evaluate("document.body.classList.contains('driving') && !document.querySelector('#navTop').hidden"), (await txt('#navText')) + ' / ' + (await txt('#navDist')))
        left0 = float(await txt('#navLeft'))
        for q in walk(pts, 40, 14): await fix(q)
        left1 = float(await txt('#navLeft')); st = await pg.evaluate("(() => { const c = __map.getCenter(); return [c.lng, c.lat, __map.getPitch(), __map.getZoom()]; })()")
        ok('distance left goes down', left0 - left1 > 0.4, f'{left0} -> {left1} km')
        last = walk(pts, 40, 14)[-1]
        ok('the map follows the position', hav((st[0], st[1]), last) < 250 and st[2] > 30, f'{round(hav((st[0], st[1]), last))} m from the position, pitch {round(st[2])}')
        ok('instruction is a turn or the end of the route', re.search('פנייה|סוף המסלול|חסר קטע', await txt('#navText')), await txt('#navText'))
        side = (last[0] + 0.0030, last[1] + 0.0020)                                   # about 350 m off the line
        await fix(side); await fix(side)
        ok('off the route is said plainly', re.search('מחוץ|ירדתם|חזרה|מחפשים|הדרך|לא במפה', await txt('#navText')) and await pg.evaluate("document.querySelector('#navTop').classList.contains('off')"), (await txt('#navText')) + ' / ' + (await txt('#navDist')))
        await fix(last); await fix(last)
        ok('back on the route', 'מחוץ' not in await txt('#navText'), await txt('#navText'))
        await pg.mouse.move(195, 300); await pg.mouse.down(); await pg.mouse.move(120, 380, steps=5); await pg.mouse.up(); await pg.wait_for_timeout(400)
        ok('dragging the map frees it, and a button brings it back', await pg.evaluate("!document.querySelector('#navCtr').hidden"))
        await pg.click('#navCtr'); await pg.wait_for_timeout(1200)
        st = await pg.evaluate("(() => { const c = __map.getCenter(); return [c.lng, c.lat]; })()"); ok('recentre works', hav(tuple(st), last) < 250, round(hav(tuple(st), last)))
        await pg.click('#view [data-act=stop]'); await pg.wait_for_timeout(300); ok('one stray tap in the middle of a drive does not end it', await pg.evaluate("!!document.querySelector('#view [data-act=stop]') && document.body.classList.contains('driving')")); await pg.click('#view [data-act=stop]'); await pg.wait_for_timeout(1500)
        pd = await pg.evaluate("(() => { const p = __map.getPadding(); return [p.top, p.bottom, Math.round(__map.getPitch())]; })()")
        ok('stop returns to the route screen with a clean camera', pd == [0, 0, 0] and not await pg.evaluate("document.body.classList.contains('driving')"), pd)
        # ---- recording
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
        await pg.evaluate("document.querySelector('#view [data-act=record]').click()"); await pg.wait_for_timeout(500)
        intro = await pg.locator('#view [data-act=recgo]').count()
        ok('the first recording explains what a recording is', intro == 1, await pg.evaluate("(document.querySelector('#view h2') || {textContent: ''}).textContent"))
        if intro: await pg.evaluate("document.querySelector('#view [data-act=recgo]').click()"); await pg.wait_for_timeout(900)
        await fix(pts[0]); seg = walk(pts, 30, 14)
        for q in seg: await fix(q)
        km = float(await txt('#recKm')); ok('recording counts distance', 0.8 < km < 1.1, f'{km} km: back to the start (0.56) and 14 steps of 30 m')
        await fix((seg[-1][0] + 0.01, seg[-1][1]), acc=300); km2 = float(await txt('#recKm'))
        ok('a poor position is not recorded', abs(km2 - km) < 0.01, km2)
        await pg.evaluate("document.querySelector('#view [data-act=recstop]').click()"); await pg.wait_for_timeout(1200)
        ok('recording saved on the device', 'נשמר במכשיר' in await toast() and 'הקלטה' in await txt('#view h2'), await toast())
        gpx = await pg.evaluate("(() => { const m = JSON.parse(localStorage.getItem('masei.mine')); return [m.length, m[0].rec, m[0].pts.length, m[1].pts.length]; })()")
        ok('two own routes kept: the recording and the import', gpx[0] == 2 and gpx[1] is True, gpx)
        async with pg.expect_download() as dl: await pg.evaluate("document.querySelector('#view [data-act=gpx]').click()")
        d = await dl.value; body = open(await d.path(), encoding='utf-8').read()
        ok('own route goes out as a GPX file', d.suggested_filename.endswith('.gpx') and body.count('<trkpt') == gpx[2] and body.startswith('<?xml'), f'{d.suggested_filename}: {body.count("<trkpt")} points')
        await pg.evaluate("document.querySelector('#view [data-act=del]').click()"); await pg.wait_for_timeout(300); first = await txt('#view [data-act=del]'); await pg.evaluate("document.querySelector('#view [data-act=del]').click()"); await pg.wait_for_timeout(600)
        ok('deleting an own route asks first, then deletes', 'שוב' in first and await pg.evaluate("JSON.parse(localStorage.getItem('masei.mine')).length") == 1, first)
        await pg.evaluate("document.querySelector('#view [data-route]').click()"); await pg.wait_for_timeout(600)
        # ---- a recording cut off by a closed browser
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300); await pg.evaluate("document.querySelector('#view [data-act=record]').click()"); await pg.wait_for_timeout(800)
        for q in walk(pts, 30, 30, start=200): await fix(q)
        await pg.reload(); await pg.wait_for_timeout(3500)
        names = await pg.evaluate("[...document.querySelectorAll('#view [data-route] b')].map(b => b.textContent)")
        ok('a cut-off recording comes back', any('שוחזרה' in n for n in names), names)
        errs = [l for l in logs if 'error' in l.lower()]; ok('no errors in the console during the drive and the recordings', not errs, errs[:3]); logs.clear()
        # ---- back in reception: the update check answers
        await ctx.set_offline(False); await pg.click('#btnAbout'); await pg.wait_for_timeout(400)
        ok('about shows the trial version', 'גרסת ניסוי' in await txt('#view'))
        await pg.evaluate("document.querySelector('#view [data-act=update]').click()"); await pg.wait_for_timeout(2500)
        ok('update check answers', 'הגרסה האחרונה' in await toast(), await toast())
        await b.close()
    bad = [n for n, c in res if not c]; print(f'\n{len(res) - len(bad)} of {len(res)} passed' + ('' if not bad else ' | FAILED: ' + '; '.join(bad)))
asyncio.run(main())
