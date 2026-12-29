# Points that belong to a route: chosen freely on the map, dropped with one tap while driving or recording,
# carried in the route's file, read from a file that has them, and kept when the route is deleted.
# usage: python3 tools/waypoints_test.py URL GPX
import sys, asyncio, re, os, tempfile
from playwright.async_api import async_playwright
URL, GPX = sys.argv[1], sys.argv[2]
raw = open(GPX, encoding='utf-8', errors='replace').read()
pts = [(float(lo), float(la)) for la, lo in re.findall(r'<(?:trkpt|rtept)[^>]*lat="([\d.]+)"[^>]*lon="([\d.]+)"', raw)]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], geolocation={'longitude': pts[0][0], 'latitude': pts[0][1], 'accuracy': 8}, locale='he-IL', timezone_id='Asia/Jerusalem', accept_downloads=True)
        pg = await ctx.new_page(); logs, bad = [], []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');")
        await pg.goto(URL); await pg.wait_for_timeout(3500)
        ev = pg.evaluate
        def ok(name, cond, extra=''):
            print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if extra != '' else ''), flush=True)
            if not cond: bad.append(name)
        async def fix(pt, acc=8): await ctx.set_geolocation({'longitude': pt[0], 'latitude': pt[1], 'accuracy': acc}); await pg.wait_for_timeout(260)
        text = lambda: ev("document.querySelector('#view').innerText")
        npts = lambda: ev("__masei.state.pts.length")

        ok('the header and the home screen carry the name of the nonprofit', await ev("document.querySelector('.brand .word').textContent") == 'ידיעת דרך' and await ev("document.querySelector('.brand .org').textContent") == 'מסעי · ניווט שטח 4X4' and 'עמותת ידיעת דרך ישראל' in await ev("document.querySelector('#view .brandrow').innerText") and (await ev("document.title")).startswith('ידיעת דרך · מסעי'), await ev("document.title"))
        ok('no quick-point button when nothing is being driven or recorded', await ev("document.getElementById('btnPin').hidden"))

        # ---- a route of my own, and a point chosen freely on the map
        await pg.set_input_files('#gpxFile', GPX); await pg.wait_for_timeout(2500)
        rid = await ev("__masei.state.sel")
        v = await text()
        ok('the route screen has a "points in the route" part, empty at first', 'נקודות במסלול' in v and 'עוד אין נקודות במסלול הזה' in v and await ev("!!document.querySelector('#view [data-act=rtpt]')"))
        ok('the route screen offers the traveller\'s prayer', await ev("!!document.querySelector('#view [data-act=prayer]')"))
        await pg.click('#view [data-act=rtpt]'); await pg.wait_for_timeout(600)
        ok('choosing a place: a bar that says to tap the map, with a cancel button in view', 'נוגעים במפה' in await text() and await ev("(() => { const b = document.querySelector('#view [data-act=pickx]'); if (!b) return false; const r = b.getBoundingClientRect(); return r.width > 50 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; })()"))
        await pg.click('#view [data-act=pickx]'); await pg.wait_for_timeout(500)
        ok('cancel returns to the route, and the next tap on the map makes no point', await ev("__masei.state.sel") == rid and await ev("!__masei.state.pick") and await npts() == 0)
        await pg.click('#view [data-act=rtpt]'); await pg.wait_for_timeout(600)
        # tap the map at the place where a point of the route's middle is drawn
        mid = pts[len(pts) // 2]
        await ev(f"__map.jumpTo({{center: [{mid[0]}, {mid[1]}], zoom: 14}})"); await pg.wait_for_timeout(900)
        xy = await ev(f"(() => {{ const p = __map.project([{mid[0]}, {mid[1]}]); return [p.x, p.y]; }})()")
        await pg.mouse.click(xy[0], min(xy[1], 520)); await pg.wait_for_timeout(900)
        ok('a tap on the map opens the point form', await ev("!!document.querySelector('#ptName')") and 'חזרה למסלול' in await text())
        await pg.fill('#ptName', 'תצפית על הנחל'); await pg.fill('#ptNote', 'עצירה לקפה'); await pg.click('#view [data-act=ptsave]'); await pg.wait_for_timeout(700)
        x = await ev("__masei.state.pts[0]")
        ok('the point is saved inside the route', await npts() == 1 and x.get('rid') == rid and x['name'] == 'תצפית על הנחל', x)
        ok('its card says which route it belongs to, and where along it', 'נקודה במסלול' in await text() and 'ק"מ' in await text())
        ok('the pin on the map is drawn as a route point', await ev("document.querySelectorAll('.mypin.rt').length") == 1)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(900)
        v = await text()
        ok('back on the route screen, the point is listed with its place along the route', 'תצפית על הנחל' in v and 'במסלול' in v and 'עצירה לקפה' in v and 'נקודה אחת' in v, [l for l in v.split('\n') if 'במסלול' in l][:3])
        # ---- the route's file carries its points
        async with pg.expect_download() as dl: await pg.click('#view [data-act=gpx]')
        d = await dl.value; path = os.path.join(tempfile.mkdtemp(), 'out.gpx'); await d.save_as(path); out = open(path, encoding='utf-8').read()
        ok('the exported file has the point as a waypoint, before the track', '<wpt ' in out and '<name>תצפית על הנחל</name>' in out and '<desc>עצירה לקפה</desc>' in out and out.index('<wpt ') < out.index('<trk>'), out[:260].replace('\n', ' '))
        # ---- a real drive along the route: one tap keeps a point where the car is
        await fix(pts[0]); await pg.click('#view [data-act=go]'); await pg.wait_for_timeout(1500)
        ok('while driving, the quick-point button is in view above the sheet', await ev("(() => { const b = document.getElementById('btnPin'); if (b.hidden) return false; const r = b.getBoundingClientRect(), s = document.getElementById('sheet').getBoundingClientRect(); return r.width > 44 && r.bottom <= s.top + 2 && r.top > 150 && r.left >= 0 && r.right <= innerWidth; })()"))
        k = max(3, len(pts) // 10)
        for q in pts[1:k]: await fix(q)
        await pg.click('#btnPin'); await pg.wait_for_timeout(500)
        x = await ev("__masei.state.pts[0]"); here = pts[k - 1]
        ok('one tap saves a point at the car\'s place, in the route being driven', await npts() == 2 and x.get('rid') == rid and abs(x['p'][0] - here[0]) < 2e-4 and abs(x['p'][1] - here[1]) < 2e-4, x)
        ok('a note says it was kept, and that the name comes later', 'נשמרה במסלול' in await ev("document.querySelector('#toast').textContent"))
        ok('the drive goes on: no form opened', await ev("!!document.querySelector('#view [data-act=stop]')") and await ev("!document.querySelector('#ptName')"))
        await pg.evaluate("(() => { const q = () => document.querySelector('#view [data-act=stop]'); q().click(); if (q()) q().click(); })()"); await pg.wait_for_timeout(1200)
        if await ev("document.querySelector('#view h2').textContent") == 'סיכום הנסיעה':       # 0.10: a real drive of half a kilometre or more ends on its summary
            got = await ev("[...document.querySelectorAll('#view [data-pt] b')].map(b => b.textContent)")
            ok('the summary of the drive lists the point that was dropped in it, and only that one', got == ['נקודה 2'], got)
            await pg.click('#view .two [data-route]'); await pg.wait_for_timeout(1200)
        ok('after the drive the button is gone, and the route lists two points in order', await ev("document.getElementById('btnPin').hidden") and 'נקודות' in await text() and await ev("[...document.querySelectorAll('#view [data-pt]')].length") == 2)
        order = await ev("[...document.querySelectorAll('#view [data-pt] b')].map(b => b.textContent)")
        ok('the points are ordered by their place along the route', order == ['נקודה 2', 'תצפית על הנחל'], order)
        # the dropped point can be named at the stop, and taken out of the route
        await pg.click('#view [data-pt]'); await pg.wait_for_timeout(700)
        await pg.click('#view [data-act=ptform]'); await pg.wait_for_timeout(300); await pg.fill('#ptName', 'מעבר סלעים'); await pg.click('#view [data-act=ptsave]'); await pg.wait_for_timeout(500)
        ok('naming it later keeps it in the route', await ev("__masei.state.pts.find(x => x.name === 'מעבר סלעים').rid") == rid)
        await pg.click('#view [data-act=ptroute]'); await pg.wait_for_timeout(500)
        ok('"out of the route" keeps the point among my points', await ev("!__masei.state.pts.find(x => x.name === 'מעבר סלעים').rid") and await npts() == 2 and await ev("!!document.querySelector('#view [data-act=ptroute]')") and 'הוספה למסלול' in await text())
        await pg.click('#view [data-act=ptroute]'); await pg.wait_for_timeout(500)
        ok('and "add to the route" puts it back', await ev("__masei.state.pts.find(x => x.name === 'מעבר סלעים').rid") == rid)
        # ---- a point coming up is announced during a drive (the demo is enough: it runs the same check)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(800)
        km = await ev("(() => { const b = [...document.querySelectorAll('#view [data-pt]')].find(b => b.querySelector('b').textContent === 'מעבר סלעים'); const m = b && b.querySelector('small').textContent.match(/([\\d.]+)/); return m ? +m[1] : null; })()")
        await ev("document.querySelector('#toast').hidden = true")
        await pg.click('#view [data-act=demo]'); await pg.wait_for_timeout(600)
        await ev(f"__masei.state.nav.s = Math.max(0, {km} * 1000 - 500)")      # the demo jumps to half a kilometre before the point
        said = False; t = ''
        for _ in range(60):
            t = await ev("document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent")
            if 'מעבר סלעים' in t and 'בעוד' in t: said = True; break
            await pg.wait_for_timeout(250)
        ok('the demo drive announces the route point before it', said, t)
        await pg.evaluate("(() => { const q = () => document.querySelector('#view [data-act=stop]'); q().click(); if (q()) q().click(); })()"); await pg.wait_for_timeout(1000)
        # ---- a recording: points dropped on the way go into the route that the recording becomes
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        await fix(pts[0]); await pg.click('#view [data-act=record]'); await pg.wait_for_timeout(600)
        if await pg.locator('#view [data-act=recgo]').count(): await pg.click('#view [data-act=recgo]'); await pg.wait_for_timeout(900)
        ok('while recording, the quick-point button is shown', await ev("!document.getElementById('btnPin').hidden"))
        for q in pts[1:40:3]: await fix(q)
        await pg.click('#btnPin'); await pg.wait_for_timeout(400)
        tmp = await ev("__masei.state.pts[0].rid")
        for q in pts[40:80:3]: await fix(q)
        await pg.click('#view [data-act=recstop]'); await pg.wait_for_timeout(1500)
        newid = await ev("__masei.state.sel"); x = await ev("__masei.state.pts[0]")
        ok('the point dropped while recording belongs to the saved recording', str(tmp).startswith('rec:') and str(newid).startswith('rec') and x.get('rid') == newid and 'נקודה 1' in await text(), [tmp, newid, x.get('rid')])
        # ---- a file with waypoints brings them in
        wp = '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><wpt lat="%f" lon="%f"><name>מעיין קטן</name><desc>מים בחורף</desc></wpt><wpt lat="10" lon="10"><name>רחוק</name></wpt><trk><trkseg>%s</trkseg></trk></gpx>' % (pts[5][1], pts[5][0], ''.join('<trkpt lat="%f" lon="%f"/>' % (q[1], q[0]) for q in pts[:60]))
        f = os.path.join(tempfile.mkdtemp(), 'with points.gpx'); open(f, 'w', encoding='utf-8').write(wp)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        n0 = await npts(); await pg.set_input_files('#gpxFile', f); await pg.wait_for_timeout(2200)
        imp = await ev("__masei.state.sel"); x = await ev("__masei.state.pts.find(x => x.name === 'מעיין קטן')")
        ok('a file with waypoints brings them in as the route\'s points, and leaves out one outside the map', await npts() == n0 + 1 and x and x.get('rid') == imp and x['note'] == 'מים בחורף' and 'מעיין קטן' in await text(), x)
        # ---- everything is still there after a reload; a deleted route leaves its points
        await pg.reload(); await pg.wait_for_timeout(3500)
        ok('after a reload the points and their routes are still there', await npts() == n0 + 1 and await ev("__masei.state.pts.filter(x => x.rid).length") == n0 + 1 and await ev("document.querySelectorAll('.mypin.rt').length") == n0 + 1)
        await ev(f"document.querySelector('#view [data-route=\"{imp}\"]').click()"); await pg.wait_for_timeout(1200)
        await pg.click('#view [data-act=del]'); await pg.wait_for_timeout(200); await pg.click('#view [data-act=del]'); await pg.wait_for_timeout(700)
        ok('deleting a route keeps its point among my points', await npts() == n0 + 1 and await ev("!__masei.state.pts.find(x => x.name === 'מעיין קטן').rid") and 'הנקודות שלו נשארו' in await ev("document.querySelector('#toast').textContent"))
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:12]]
        print('RESULT', 'all passed' if not bad and not logs else f'{len(bad)} failed: {bad}')
        await b.close()
asyncio.run(main())
