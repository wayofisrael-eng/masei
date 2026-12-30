"""0.18: the low home board, the menu, the hours of the map, favourites, the backup file and the picture of a group trip.  design_test.py URL"""
import asyncio, sys, json, datetime as dt, tempfile, os
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:500]), flush=True); (None if c else bad.append(n))
IL = dt.timezone(dt.timedelta(hours=2))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        errs = []
        async def page(hour=12, w=390, h=844, geo=None, init='', wait=5500):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', accept_downloads=True, **({'geolocation': geo, 'permissions': ['geolocation']} if geo else {}))
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); await g.clock.install(time=dt.datetime(2026, 12, 29, int(hour), int(hour % 1 * 60), tzinfo=IL))
            await g.add_init_script("if (!localStorage.getItem('masei.terms')) { localStorage.setItem('masei.terms','2'); localStorage.setItem('masei.how','1'); localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true}); " + init + " }")
            await g.goto(URL); 
            for _ in range(80):
                if await g.evaluate("!!(window.__masei && __masei.flip)"): break
                await g.wait_for_timeout(500)
            await g.wait_for_timeout(wait); return g
        vis = "s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(), k = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return r.width > 0 && r.top >= 0 && r.bottom <= innerHeight + 1 && r.left >= 0 && r.right <= innerWidth && !!k && (e === k || e.contains(k) || k.contains(e)); }"
        lands = []
        for h, want in ((8, 'morning'), (12, 'day'), (16, 'sunset'), (21, 'night')):
            g = await page(h, wait=2500); lands.append(await g.evaluate("__map.getPaintProperty('bg', 'background-color')")); ok(f'at {h}:00 the map is in its {want} colours', await g.evaluate("[__masei.state.hour, document.body.classList.contains('night')]") == [want, h == 21]); await g.context.close()
        ok('four different maps', len(set(map(str, lands))) == 4, lands)
        g = await page(16.7, wait=2500); await g.clock.run_for(20 * 60000); await g.wait_for_timeout(1500); ok('the sun sets while the app is open: the map and the screen turn dark by themselves', await g.evaluate("[__masei.state.hour, document.body.classList.contains('night')]") == ['night', True], await g.evaluate("__masei.state.hour")); await g.context.close()
        for w, h in ((390, 844), (360, 640), (320, 568), (412, 915)):
            g = await page(w=w, h=h, geo={'latitude': 31.9, 'longitude': 34.84}); q = [await g.evaluate(vis, s) for s in ('.hcard', '#homeTop [data-act=routes]', '#homeTop [data-act=plan]', '#homeTop [data-act=rescue]', '#btnMenu', '#btnLocate', '#btnLayers')]
            ok(f'{w}x{h}: the card, the actions, the menu and the map buttons are all on the first screen', all(q), q)
            z = await g.evaluate("__map.getZoom()"); ok(f'{w}x{h}: the map opens where the driver is', 9 < z < 10.5, z)
            await g.evaluate("location.hash = '#t=adasha'"); await g.wait_for_timeout(2600)
            q = [await g.evaluate(vis, s) for s in ('#rtBack', '#rtFav', '#rtShare')]; ok(f'{w}x{h}: a route has its three buttons over the map', all(q), q)
            if h >= 800: ok(f'{w}x{h}: "set out" is on the first screen of a route', await g.evaluate(vis, '#view [data-act=go]'))
            ok(f'{w}x{h}: nothing is wider than the screen', await g.evaluate("[...document.querySelectorAll('#view *, #rtTop *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && !e.closest('.cats,.media,svg') && (r.right > innerWidth + 1 || r.left < -1); }).length") == 0)
            await g.evaluate("document.querySelector('#view [data-act=demo]').click()"); await g.wait_for_timeout(2500); q = [await g.evaluate(vis, s) for s in ('#navTop', '.navacts .rep', '.navacts .nsos', '.navacts .stop', '#navLeft')]; ok(f'{w}x{h}: the drive: the turn, the numbers and three buttons, all in reach', all(q), q)
            sz = await g.evaluate("[...document.querySelectorAll('.navacts button')].map(e => { const r = e.getBoundingClientRect(); return Math.min(r.width, r.height); })"); ok(f'{w}x{h}: and large enough for a thumb', min(sz) >= 46, sz); await g.context.close()
        g = await page(geo={'latitude': 31.9, 'longitude': 34.84}); await g.click('#btnMenu'); await g.wait_for_timeout(700)
        ok('the menu opens the board, at the menu', await g.evaluate("document.querySelector('#sheet').classList.contains('full') && document.body.classList.contains('menu')") and await g.evaluate(vis, '#homeMore [data-act=mtab]'))
        await g.click('#homeMore [data-theme=night]'); await g.wait_for_timeout(1500); ok('dark is chosen in the menu, and the menu stays', await g.evaluate("[__masei.state.pref, __masei.state.hour, document.body.classList.contains('menu')]") == ['night', 'night', True])
        await g.click('#homeMore [data-theme=auto]'); await g.wait_for_timeout(1200); await g.go_back(); await g.wait_for_timeout(700); ok('the phone’s "back" closes the menu, and not the app', await g.evaluate("!document.body.classList.contains('menu') && document.querySelector('#sheet').classList.contains('low')"))
        await g.click('.hcard'); await g.wait_for_timeout(1500); ok('the card opens the closest route', await g.evaluate("__masei.state.sel") == 'eshtaol-einkarem')
        await g.click('#rtFav'); fav = await g.evaluate("localStorage.getItem('masei.fav')"); ok('the heart keeps the route', 'eshtaol' in fav and await g.get_attribute('#rtFav', 'aria-pressed') == 'true', fav)
        await g.evaluate("document.querySelector('#view [data-act=tostops]').click()"); await g.wait_for_timeout(600); ok('"stops" goes to the stops', await g.evaluate(vis, '#depIn'))
        await g.click('#rtBack'); await g.wait_for_timeout(900); ok('back is home', await g.evaluate("!!document.querySelector('#homeTop') && !document.body.classList.contains('onroute')")); await g.context.close()
        # ---- backup and restore
        pts = [[35.0 + i / 1000, 31.3, 100] for i in range(40)]
        init = "localStorage.setItem('masei.mine', JSON.stringify([{id:'m1',name:'הדרך שלי',rec:true,pts:%s}])); localStorage.setItem('masei.pts', JSON.stringify([{id:'p1',name:'באר',note:'x',p:[35.01,31.3],t:1700000000000,media:[{id:'q'}]}])); localStorage.setItem('masei.crew', JSON.stringify([{id:'abc',key:'SECRETKEY'}]));" % json.dumps(pts)
        g = await page(init=init); await g.click('#btnMenu'); await g.wait_for_timeout(500); await g.evaluate("document.querySelector('[data-act=backup]').click()"); await g.wait_for_timeout(500); t = await g.inner_text('#view'); ok('the backup page says what there is', 'מסלול אחד' in t and 'נקודה אחת' in t, t)
        async with g.expect_download() as d: await g.click('[data-act=bkout]')
        f = os.path.join(tempfile.mkdtemp(), 'b.json'); await (await d.value).save_as(f); raw = open(f, encoding='utf-8').read(); ok('the file holds the route and the point, and no trip keys or pictures', 'הדרך שלי' in raw and 'באר' in raw and 'SECRETKEY' not in raw and 'media' not in raw); await g.context.close()
        g = await page(init="localStorage.setItem('masei.mine', JSON.stringify([{id:'m9',name:'אחרת',pts:%s}]));" % json.dumps(pts)); await g.evaluate("document.querySelector('[data-act=backup]').click()"); await g.wait_for_timeout(400); await g.set_input_files('#bkFile', f); await g.wait_for_timeout(9000)
        n = await g.evaluate("[__masei.state.routes.filter(r => r.mine).map(r => r.name).sort(), __masei.state.pts.length, document.querySelector('#view').innerText.includes('שוחזרו')]"); ok('restored on another phone, beside what it had', n == [['אחרת', 'הדרך שלי'], 1, True], n)
        await g.set_input_files('#bkFile', f); await g.wait_for_timeout(1200); ok('the same file again adds nothing', 'כבר נמצא' in await g.inner_text('#toast'), await g.inner_text('#toast'))
        for name, body in (('not json', 'שלום'), ('another json', '{"a":1}'), ('spoiled lists', json.dumps({'masei': 1, 'mine': [None, 5, {'id': '<img>', 'pts': [[1, 2], [3, 4]]}, {'id': 'z', 'pts': [[999, 2], [3, 4]]}], 'pts': 'x', 'trips': {}, 'fav': 7}))):
            open(f + 'x', 'w', encoding='utf-8').write(body); was = await g.evaluate("localStorage.getItem('masei.mine')"); await g.set_input_files('#bkFile', f + 'x'); await g.wait_for_timeout(700); ok(f'a bad file ({name}) changes nothing', await g.evaluate("localStorage.getItem('masei.mine')") == was)
        await g.context.close()
        # ---- the picture of a group trip
        g = await page(wait=2500); c = "({ id: 'abcdef0123', trip: { name: 'לילה במדבר', date: '2027-01-14', hour: '07:30', routes: [] } })"
        await g.evaluate(f"__masei.pic({c})"); await g.wait_for_timeout(2500); r = await g.evaluate(f"(() => {{ const x = __masei.pic({c}); return x && [x.type, x.size]; }})()"); ok('a picture with the name and the date is ready', bool(r) and r[0] == 'image/png' and r[1] > 15000, r)
        s = await g.evaluate(f"new Promise(res => {{ const f = new FileReader(); f.onload = () => res(f.result); f.readAsDataURL(__masei.pic({c})); }})"); import base64; open('/tmp/qa/tripcard.png', 'wb').write(base64.b64decode(s.split(',')[1]))
        ok('no page errors', not errs, errs); await b.close(); print('RESULT', bad or 'all passed')
asyncio.run(main())
