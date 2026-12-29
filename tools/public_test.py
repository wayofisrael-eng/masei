"""0.19: the official reserves layer and the "public information" screen.  public_test.py URL [picdir]"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; PIC = sys.argv[2] if len(sys.argv) > 2 else None; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:500]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(theme='day', w=390, h=844):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block')
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
            await g.add_init_script(f"if (!localStorage.getItem('masei.terms')) {{ localStorage.setItem('masei.terms','2'); localStorage.setItem('masei.how','1'); localStorage.setItem('masei.theme', '\"{theme}\"'); }}")
            await g.goto(URL)
            for _ in range(80):
                if await g.evaluate("!!(window.__masei && window.__map && __map.isStyleLoaded())"): break
                await g.wait_for_timeout(500)
            await g.wait_for_timeout(3000); return g
        async def at(g, lon, lat, z=12):
            await g.evaluate("([x, y, z]) => __map.jumpTo({ center: [x, y], zoom: z })", [lon, lat, z])
            for _ in range(30):
                await g.wait_for_timeout(300)
                if await g.evaluate("__map.areTilesLoaded()"): break
            await g.wait_for_timeout(400)
            return await g.evaluate("([x, y]) => { const q = __map.project([x, y]); return __map.queryRenderedFeatures(q, { layers: __map.getStyle().layers.map(l => l.id).filter(i => /^prot-/.test(i)) }).map(f => [f.layer.id, f.properties.n, f.properties.s]); }", [lon, lat])
        g = await page()
        ids = await g.evaluate("__map.getStyle().layers.map(l => l.id).filter(i => /^prot-/.test(i))"); ok('the reserves are drawn from the official file only', ids and all(i.endswith('@parks') for i in ids), ids)
        for z in (8, 10, 12, 14, 16):
            f = await at(g, 34.84, 30.58, z); ok(f'zoom {z}: Ramon crater is inside a declared reserve', any(x[0] == 'prot-f@parks' and x[2] == 1 for x in f), f)
        f = await at(g, 34.80, 32.09, 12); ok('Tel Aviv is not inside a reserve', not f, f)
        RX = await g.evaluate("fetch('terrain.json').then(r => r.json()).then(j => { const z = j.zones.filter(z => z.t === 'rsa' && /רכס מנוחה/.test(z.n || '')); return [z.length, j.zones.filter(z => z.t === 'res').length, j.zones.filter(z => z.t === 'rsa').length]; })")
        ok('the phone’s own file has declared and approved ground apart', RX[0] >= 1 and RX[1] > 500 and RX[2] > 300, RX)
        await g.evaluate("location.hash = '#t=mahshefot'"); await g.wait_for_timeout(3500); t = await g.inner_text('#view')
        ok('a route tells declared from approved', '6.3 ק"מ בשמורה' in t and '18.5 ק"מ בשטח שאושר' in t and 'עוד לא הוכרז' in t, t[:900])
        d = await g.evaluate("(async () => { for (let i = 0; i < 40 && !(__masei.state.routes.find(r => r.id === 'mahshefot') || {}).dev; i++) await new Promise(r => setTimeout(r, 500)); const r = __masei.state.routes.find(r => r.id === 'mahshefot'); return r.dev && [r.dev.zones.res, r.dev.zones.rsa]; })()")
        ok('and the phone, working alone, gets nearly the same figures', d and abs(d[0] - 6.3) < .5 and abs(d[1] - 18.5) < 1, d)
        await g.evaluate("location.hash = ''"); g = await page()
        await g.click('#btnMenu'); await g.wait_for_timeout(700); await g.evaluate("document.querySelector('#homeMore [data-act=sources], #view [data-act=sources]').click()"); await g.wait_for_timeout(600); t = await g.inner_text('#view')
        ok('public information: owner and date of each layer', all(w in t for w in ('רשות הטבע והגנים', '11.1.2026', 'OpenStreetMap', '25.12.2026', 'זה לא קובץ של צה"ל')), t[:600])
        ok('nothing wider than the screen', await g.evaluate("[...document.querySelectorAll('#view *')].every(e => { const r = e.getBoundingClientRect(); return !r.width || (r.left > -1 && r.right < innerWidth + 1); })"))
        if PIC: await g.screenshot(path=PIC + '/sources.png')
        await g.click('[data-srcopt=res]'); await g.wait_for_timeout(1800)
        ok('the switch takes the layer off the map and stays on the screen', await g.evaluate("!__map.getStyle().layers.some(l => /^prot-/.test(l.id))") and 'מידע ציבורי' in await g.inner_text('#view') and await g.get_attribute('[data-srcopt=res]', 'aria-checked') == 'false')
        await g.click('[data-srcopt=res]'); await g.wait_for_timeout(1500); ok('and back', await g.evaluate("__map.getStyle().layers.filter(l => /^prot-/.test(l.id)).length === 10"))
        await g.click('#view [data-act=rtgrules]'); await g.wait_for_timeout(500); t = await g.inner_text('#view'); ok('the Authority’s seven rules go with the layer', 'רשימת כללים זו תצורף' in t and 'אין לבצע כל שינוי' in t and '7.' in t)
        await g.click('#view .back'); await g.wait_for_timeout(400); ok('back returns to public information', 'על המפה' in await g.inner_text('#view'))
        await g.click('#view .back'); await g.wait_for_timeout(600)
        await g.fill('#q', 'חולות שונרה'); await g.wait_for_timeout(1800); r = await g.inner_text('#view'); ok('a reserve that was missing is found by name', 'חולות שונרה' in r, r[:200])
        await g.locator('#view button.row', has_text='שונרה').first.click(); await g.wait_for_timeout(4500); t = await g.inner_text('#view'); ok('and its card says that it is approved, not declared', 'עוד לא הוכרז' in t, t[:300])
        if PIC: await g.screenshot(path=PIC + '/shunra.png')
        ok('and whom to ask about a reserve', '*3639' in t and '08-9902926' in t or '*3639' in t, t[-600:])
        async def find(q, first):
            await g.fill('#q', q); await g.wait_for_timeout(1800); await g.locator('#view button.row', has_text=first).first.click(); await g.wait_for_timeout(4000); return await g.inner_text('#view')
        t = await find('עינות עוזי', 'עינות עוזי'); ok('a spring says what travellers wrote, and when', 'הבריכה הראשית של עינות עוזי' in t and 'נערכה לאחרונה ב-2026' in t, t[:700])
        if PIC: await g.screenshot(path=PIC + '/uzi.png')
        async def spot(lon, lat):
            await g.evaluate("([x, y]) => { location.hash = '#p=' + y + ',' + x; }", [lon, lat]); await g.wait_for_timeout(3500); return await g.inner_text('#view')
        ZM = await g.evaluate("(async () => { const j = await (await fetch('terrain.json')).json(); return j.zones.filter(z => z.t === 'mil').map(z => { const r = z.p[0]; let x = 0, y = 0, sx = 0, sy = 0, n = 0; for (let i = 0; i < r.length; i += 2) { x += r[i]; y += r[i + 1]; sx += x; sy += y; n++; } return [sx / n / 1e5, sy / n / 1e5, n]; }); })()")
        for nm, lo, hi, num in (('south', 30.2, 31.0, '08-9902926'), ('north', 32.8, 33.2, '073-3483007'), ('center', 31.8, 32.25, '02-5305042')):
            hit = None
            for x, y, n in [z for z in ZM if lo < z[1] < hi and z[2] < 400][:14]:
                t = await spot(round(x, 5), round(y, 5))
                if 'בתיאום ובאישור מראש' in t: hit = t; break
            ok(f'a firing zone in the {nm} shows its own number', hit and num in hit and sum(k in hit for k in ('08-9902926', '073-3483007', '02-5305042')) == 1, (hit or 'none')[-500:])
        if PIC: await g.screenshot(path=PIC + '/mil.png')
        t = await spot(34.7818, 32.0853); ok('in town there is nobody to coordinate with', 'עם מי מתאמים כאן' not in t)
        await g.evaluate("location.hash = '#t=mahshefot'"); await g.wait_for_timeout(3500); t = await g.inner_text('#view'); ok('a route lists whom to call', 'עם מי מתאמים במסלול הזה' in t and '08-9902926' in t and '*3639' in t)
        await g.locator('#view [data-act=coord]').first.click(); await g.wait_for_timeout(500); h = await g.evaluate("[...document.querySelectorAll('#view .phones a')].map(a => a.getAttribute('href'))"); ok('all the numbers dial', h == ['tel:089902926', 'tel:089902928', 'sms:0529010563', 'tel:025305042', 'tel:0733483007', 'tel:*3639', 'https://wa.me/972549642434', 'tel:1800350550'], h)
        ok('nothing wider than the screen there', await g.evaluate("[...document.querySelectorAll('#view *')].every(e => { const r = e.getBoundingClientRect(); return !r.width || (r.left > -1 && r.right < innerWidth + 1); })"))
        if PIC: await g.screenshot(path=PIC + '/coord.png')
        await g.click('#view .back'); await g.wait_for_timeout(600); ok('back returns to the route', 'מה במסלול' in await g.inner_text('#view'))
        if PIC:
            for th in ('day', 'night'):
                g = await page(th); await at(g, 34.95, 30.35, 9.6); await g.screenshot(path=f'{PIC}/map_{th}.png')
        ok('no errors on the page', not errs, errs[:4]); await b.close()
    print('FAILED ' + str(len(bad)) if bad else 'ALL PASSED')
asyncio.run(main())
