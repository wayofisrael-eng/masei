"""0.18: the plain actions a driver expects of every thing: rename, turn round, tell home, back the same way, pause, go on after a cut, my position, delete, move, KML and KMZ.  basic_test.py URL"""
import asyncio, sys, json, os, tempfile, zipfile, math
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:500]), flush=True); (None if c else bad.append(n))
KML = '<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>נחל א</name><LineString><coordinates>%s</coordinates></LineString></Placemark><Placemark><name>באר &lt;b&gt;</name><description><![CDATA[<img src=x onerror=alert(1)>מים <b>קרים</b>]]></description><Point><coordinates>35.21,31.31,0</coordinates></Point></Placemark>%s</Document></kml>'
LINE = ' '.join(f'{35.2 + i / 1000:.5f},31.30000,{100 + i}' for i in range(40))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(geo=None, init=''):
            c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', geolocation=geo, permissions=['geolocation', 'clipboard-read', 'clipboard-write'] if geo else [])
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); g.on('console', lambda m: errs.append(m.text[:200]) if 'MASEIERR' in m.text else None); g.on('dialog', lambda d: errs.append('DIALOG'))
            await g.add_init_script("if (!localStorage.getItem('masei.terms')) { localStorage.setItem('masei.terms','2'); localStorage.setItem('masei.how','1'); localStorage.setItem('masei.recHow','1'); localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true}); " + init + " } window.__sent = []; navigator.share = d => { __sent.push(d); return Promise.resolve(); };")
            await up(g); return g
        async def up(g):
            await g.goto(URL)
            for _ in range(80):
                if await g.evaluate("!!(window.__masei && __masei.flip)"): break
                await g.wait_for_timeout(500)
            await g.wait_for_timeout(3500)
        T = "document.querySelector('#view').innerText"
        async def act(g, a, ms=700): await g.evaluate(f"document.querySelector('#view [data-act={a}]').click()"); await g.wait_for_timeout(ms)
        pts = [[35.2 + i / 1000, 31.3, 100 + i] for i in range(40)]
        init = "localStorage.setItem('masei.mine', JSON.stringify([{id:'m1',name:'ישן',rec:true,pts:%s}])); localStorage.setItem('masei.trips', JSON.stringify([{id:'t1',t0:1700000000000,min:30,km:5,rid:'m1',name:'נסיעה א',her:[]}])); localStorage.setItem('masei.recent', JSON.stringify([{name:'ערד',kind:'town',p:[35.2,31.25]}])); localStorage.setItem('masei.pts', JSON.stringify([{id:'p1',name:'באר',p:[35.21,31.31],t:1700000000000,media:[]}]))" % json.dumps(pts)
        P0 = {'latitude': 31.3, 'longitude': 35.2, 'accuracy': 8}; g = await page(P0, init); ev = g.evaluate
        await ev("document.querySelector('[data-route=m1]').click()"); await g.wait_for_timeout(1200)
        await act(g, 'rename'); await g.fill('#rnIn', '  דרך <b>חדשה</b> '); await act(g, 'rensave'); ok('a route is renamed, and stays so', await ev("document.querySelector('#view h2').textContent") == 'דרך <b>חדשה</b>' and 'חדשה' in await ev("localStorage.getItem('masei.mine')"), await ev(T))
        was = await ev("(() => { const r = __masei.state.routes.find(r => r.id === 'm1'); return [r.asc, r.desc, r.flat[0][0]]; })()"); await act(g, 'turnround', 1500)
        now = await ev("(() => { const r = __masei.state.routes.find(r => r.id === __masei.state.sel); return [r.desc, r.asc, r.flat[r.flat.length - 1][0], !!r.turned, r.temp, r.km]; })()"); ok('turned round: the climbs change places, the source is as it was', now[:3] == was and now[3] and now[4] and 'ההפוך' in await ev(T), [was, now])
        await act(g, 'turnround', 1200); ok('and turned back: the source itself', await ev("__masei.state.sel") == 'm1')
        await act(g, 'tellhome'); await act(g, 'thsend'); m = (await ev('__sent'))[-1]['text']; ok('a message for home: when we leave, when we should be back, and what to do if not', all(x in m for x in ('יוצאים ', 'חוזרים עד', 'אם לא שמעתם', '100', 'https://')), m); await act(g, 'route')
        # ---- a real drive
        await ev("document.querySelector('#view').scrollTop = 500"); await act(g, 'go', 4000); lon = 35.2; ok('the drive opens at its numbers and buttons, wherever the page was before', await ev("document.querySelector('#view').scrollTop") == 0 and await ev("(() => { const r = document.querySelector('.navacts .nsos').getBoundingClientRect(), k = document.elementFromPoint(r.left + 20, r.top + 20); return !!k && !!k.closest('.nsos'); })()"))
        async def drive(n, step=.0006, dlat=0):
            nonlocal lon
            for _ in range(n): lon += step; await g.context.set_geolocation({'latitude': 31.3 + dlat, 'longitude': lon, 'accuracy': 6}); await g.wait_for_timeout(330)
        await drive(14); ok('the drive goes on along the route', await ev("__masei.state.nav.s") > 500); ok('the way really driven is kept', await ev("__masei.state.nav.tr.length") > 8)
        await ev("__masei.state.nav.keepT = 0"); await drive(2); await up(g); t = await ev(T); ok('the phone closed the app in the middle: the home screen offers to go on', 'הנסיעה נקטעה' in t and await ev("document.querySelector('#sheet').classList.contains('low')"), t[:200])
        await act(g, 'navresume', 4000); ok('and the drive goes on from where it was', await ev("!!__masei.state.nav && __masei.state.nav.r.id") == 'm1' and await ev("__masei.state.nav.s") > 500)
        await drive(12); await ev("document.querySelector('#view [data-act=goback]').click()"); await g.wait_for_timeout(300); ok('one tap on "back the same way" only asks', await ev("__masei.state.nav.r.id") == 'm1'); await act(g, 'goback', 1500)
        n = await ev("(() => { const n = __masei.state.nav; return [n.r.name, n.r.turned, n.off, n.r.flat[0][0] > n.r.flat[n.r.flat.length - 1][0], n.gps]; })()"); ok('back the same way: the line of what was driven, the other way', n[0] == 'חזרה באותה דרך' and n[1] and n[2] < 60 and n[3] and n[4], n); s0 = await ev("__masei.state.nav.s"); await drive(6, -.0006); ok('and it leads back', await ev("__masei.state.nav.s") > s0 + 200, await ev("__masei.state.nav.s"))
        await act(g, 'here'); t = await ev(T); ok('where am I, in the middle of a drive: the numbers, big, and back to the drive', '/' in t and 'שליחת המיקום' in t and 'חזרה לנסיעה' in t, t); await act(g, 'heresend'); m = (await ev('__sent'))[-1]['text']; ok('the message holds the grid reference and a link', 'נ"צ' in m and 'maps.google.com' in m, m)
        await ev("document.querySelector('#view .back').click()"); await g.wait_for_timeout(500); await act(g, 'stop', 600)
        if await ev("!!__masei.state.nav"): await act(g, 'stop', 1500)
        ok('a drive that was ended is not offered again', await ev("localStorage.getItem('masei.navdraft')") == 'null'); t = await ev(T)
        if 'סיכום הנסיעה' in t:
            await act(g, 'trailkeep', 1200); ok('the way driven is kept as a route of my own', await ev("__masei.state.routes.filter(r => r.mine && !r.temp).length") == 2)
        else: ok('the summary of the drive', False, t[:200])
        # ---- recording
        await g.evaluate("location.hash = ''"); await g.click('#rtBack'); await g.wait_for_timeout(700); await act(g, 'record', 1500); await drive(8); km = await ev("__masei.state.rec.km"); await act(g, 'recpause'); await drive(6); ok('a paused recording does not grow', km > .3 and await ev("__masei.state.rec.km") == km, km); await act(g, 'recpause'); await drive(4); ok('and goes on after it', await ev("__masei.state.rec.km") > km)
        ok('the map buttons stand above the board of a recording', await ev("document.querySelector('#btnLocate').getBoundingClientRect().bottom < document.querySelector('#sheet').getBoundingClientRect().top"))
        ok('all the buttons of a recording are in reach', await ev("[...document.querySelectorAll('.recacts button')].every(e => { const r = e.getBoundingClientRect(); return r.bottom <= innerHeight && r.width > 40; })"))
        await act(g, 'recdrop', 300); ok('one tap does not delete a recording', await ev("!!__masei.state.rec")); k = await ev("__masei.state.routes.length"); await act(g, 'recdrop', 900); ok('two taps do, and nothing is kept', await ev("!__masei.state.rec") and await ev("__masei.state.routes.length") == k)
        # ---- my position from the map, journal, searches, points
        await g.click('#btnLocate'); await g.wait_for_timeout(1500); await g.click('#btnLocate'); await g.wait_for_timeout(900); ok('a second tap on "my position" gives its numbers', 'איפה אני' in await ev(T)); await ev("document.querySelector('#view .back').click()"); await g.wait_for_timeout(600)
        n = await ev("JSON.parse(localStorage.getItem('masei.trips')).length"); await act(g, 'triplog'); await ev("document.querySelector('[data-act=tripopen][data-id=t1]').click()"); await g.wait_for_timeout(500); await act(g, 'tripdel', 300); await act(g, 'tripdel'); ok('a drive is deleted from the journal', await ev("JSON.parse(localStorage.getItem('masei.trips')).length") == n - 1 and '"t1"' not in await ev("localStorage.getItem('masei.trips')"))
        await ev("(document.querySelector('#view .back') || document.body).click()"); await g.wait_for_timeout(500); await g.click('#q'); await g.wait_for_timeout(700); ok('recent searches can be cleared', 'ערד' in await ev(T)); await act(g, 'recentdel'); ok('and they are gone', await ev("localStorage.getItem('masei.recent')") == '[]' and 'ערד' not in await ev(T)); await up(g)
        await ev("document.querySelector('[data-pt=p1]').click()"); await g.wait_for_timeout(1800); await act(g, 'ptmove'); await g.mouse.click(200, 300); await g.wait_for_timeout(900); ok('a point of mine is moved on the map', await ev("JSON.parse(localStorage.getItem('masei.pts')).find(x => x.id === 'p1').p[0]") != 35.21 and 'באר' in await ev(T)); await g.context.close()
        # ---- plan: drag a point
        g = await page(); ev = g.evaluate; await ev("__map.jumpTo({ center: [35.2, 31.3], zoom: 13 })"); await act(g, 'plan', 1500)
        for xy in ((120, 200), (200, 300), (280, 200)): await g.mouse.click(*xy); await g.wait_for_timeout(1500)
        a = await ev("[__masei.state.plan.pts.length, __masei.state.plan.legs.length, __masei.state.plan.pts[1], __masei.state.plan.legs.reduce((a, l) => a + l.m, 0)]"); q = await ev("(() => { const p = __map.project(__masei.state.plan.pts[1]); return [p.x, p.y]; })()")
        await g.mouse.move(*q); await g.mouse.down(); await g.mouse.move(q[0] + 10, q[1] + 60, steps=6); await g.mouse.up(); await g.wait_for_timeout(1500)
        c = await ev("[__masei.state.plan.pts.length, __masei.state.plan.legs.length, __masei.state.plan.pts[1], __masei.state.plan.legs.reduce((a, l) => a + l.m, 0)]"); ok('a point of a plan is dragged, and the way is worked out again', a[0] == 3 == c[0] and c[1] == 2 and a[2] != c[2] and a[3] != c[3], [a, c])
        e = await ev("(() => { const L = __masei.state.plan.legs, P = __masei.state.plan.pts, near = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 2e-4; return L.every((l, i) => near(l.pts[0], P[i]) && near(l.pts[l.pts.length - 1], P[i + 1])); })()"); ok('and the line still goes through every point', e); await g.context.close()
        # ---- files
        d = tempfile.mkdtemp(); f = lambda n: os.path.join(d, n); one = KML % (LINE, ''); open(f('one.kml'), 'w', encoding='utf-8').write(one); zipfile.ZipFile(f('two.kmz'), 'w', zipfile.ZIP_DEFLATED).writestr('doc.kml', KML % (LINE, f'<Placemark><name>נחל ב</name><MultiGeometry><LineString><coordinates>{LINE}</coordinates></LineString></MultiGeometry></Placemark>'))
        open(f('w.gpx'), 'w', encoding='utf-8').write('<gpx xmlns="http://www.topografix.com/GPX/1/1"><wpt lat="31.3" lon="35.2"><name>מעיין</name></wpt><wpt lat="31.4" lon="35.3"><name>תצפית</name></wpt></gpx>'); open(f('bad.kmz'), 'wb').write(b'PK\x03\x04' + os.urandom(400)); open(f('bad.kml'), 'w').write('<kml><Placemark>'); open(f('far.kml'), 'w', encoding='utf-8').write(KML.replace('35.21,31.31', '2,48') % ('2,48 2.1,48.1', ''))
        g = await page(); ev = g.evaluate; cnt = "[__masei.state.routes.filter(r => r.mine).length, __masei.state.pts.length]"
        async def imp(n): await ev("document.querySelector('#gpxFile') || document.querySelector('#btnMenu').click()"); await g.set_input_files('#gpxFile', f(n)); await g.wait_for_timeout(1600); r = [await ev(cnt), await ev("document.querySelector('#toast').innerText")]; await g.evaluate("document.querySelector('#view .back') && document.querySelector('#view .back').click()"); await g.wait_for_timeout(600); return r
        r = await imp('one.kml'); ok('a KML: the route with its name, and its place with a clean description', r[0] == [1, 1] and await ev("[__masei.state.routes.find(r => r.mine).name, __masei.state.pts[0].note]") == ['נחל א', 'מים קרים'], r)
        r = await imp('two.kmz'); ok('a KMZ with two routes', r[0] == [3, 2], r); r = await imp('w.gpx'); ok('a GPX of places alone goes to my points', r[0] == [3, 4], r)
        for n in ('bad.kmz', 'bad.kml', 'far.kml'): r = await imp(n); ok(f'{n}: refused in words, nothing is added', r[0] == [3, 4] and r[1], r)
        ok('no page errors', not errs, errs[:4]); await b.close(); print('RESULT', bad or 'all passed')
asyncio.run(main())
