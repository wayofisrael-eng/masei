# Every road with a name opens as a route: entrance, exit, both directions; and a dirt road without a name, from the map.
# usage: python3 tools/road_test.py URL [SHOTS_DIR]
import sys, asyncio, json, os
from playwright.async_api import async_playwright
URL = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None
APP = os.path.join(os.path.dirname(__file__), '..', 'web', 'app')
LN = json.load(open(f'{APP}/lines.json', encoding='utf-8'))['items']; CAT = {x['id'] for x in json.load(open(f'{APP}/catalog.json', encoding='utf-8'))['items']}; IX = json.load(open(f'{APP}/search.json', encoding='utf-8'))
bad = []
def ok(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if extra != '' else ''), flush=True)
    if not cond: bad.append(name)
def dec(a):
    o, x, y = [], 0, 0
    for i in range(0, len(a), 2): x += a[i]; y += a[i + 1]; o.append((x / 1e5, y / 1e5))
    return o
async def main():
    ok('the list: a hundred lines at least of each kind, ids are unique, every end has a numbered road', min(sum(x['t'] == t for x in LN) for t in ('road', 'trail', 'bike')) >= 100 and len({x['id'] for x in LN}) == len(LN) and all(len(x['e']) == 2 for x in LN), len(LN))
    ok('a line has its own shape, or is in the catalogue', all((x.get('p') and all(len(q) >= 4 for q in x['p'])) or x['id'] in CAT for x in LN))
    ok('all points are inside the map', all(34 < lo < 36.1 and 29.3 < la < 33.6 for x in LN for q in x.get('p', []) for lo, la in dec(q)))
    row = {(r[0], r[2], r[3]) for r in IX['e']}; ok('every line has one row in the search, at a point of its own', all((x['name'], x['c'][0], x['c'][1]) in row for x in LN))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation={'longitude': 35.2091, 'latitude': 30.9266}, permissions=['geolocation', 'clipboard-read', 'clipboard-write'])
        pg = await ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script("localStorage.setItem('masei.terms','2');")
        await pg.goto(URL); await pg.wait_for_timeout(4000); ev = pg.evaluate
        title = lambda: ev("(document.querySelector('#view h2') || {textContent: ''}).textContent"); text = lambda: ev("document.querySelector('#view').innerText")
        async def until(js, ms=20000):
            for _ in range(ms // 150):
                if await ev(js): return True
                await pg.wait_for_timeout(150)
            return False
        SEL = "__masei.state.routes.find(r => r.id === __masei.state.sel)"
        async def shot(n):
            if OUT: await pg.wait_for_timeout(1800); await pg.screenshot(path=f'{OUT}/{n}.png')
        async def find(q, i=0):
            await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', q); await pg.wait_for_timeout(900); await until("document.querySelectorAll('#view [data-go]').length > 0")
            rows = await ev("[...document.querySelectorAll('#view [data-go]')].map(x => x.innerText.replace(/\\n/g, ' | '))"); await pg.click(f'#view [data-go="{i}"]'); await pg.wait_for_timeout(1800); return rows
        rows = await find('ציר המצלעות'); ok('one result for the axis, with its true length', '11 ק"מ' in rows[0] and sum('ציר המצלעות' in x for x in rows) == 1, rows[:3])
        t = await text(); ok('it opens as a route with an entrance and an exit', await title() == 'ציר המצלעות' and 'הכניסה מ' in t and 'היציאה ב' in t and 'יוצאים לדרך' in t, t[:300].replace('\n', ' / '))
        ok('with no position it begins at the end that is on the asphalt', 'על כביש 227' in t.split('היציאה ב')[0]); ok('both ends are marked on the map in words', await ev("[...document.querySelectorAll('.pin b')].map(x => x.textContent)") == ['כניסה', 'יציאה'])
        await shot('r1'); a = await ev(f"[{SEL}.flat[0], {SEL}.flat[{SEL}.flat.length - 1], {SEL}.km]"); wz = await ev("document.querySelector('#view a[href*=waze]').href")
        ok('Waze gets the entrance', f'{a[0][1]:.5f}' in wz, wz); await pg.click('#view [data-act=catflip]'); await pg.wait_for_timeout(700)
        c = await ev(f"[{SEL}.flat[0], {SEL}.flat[{SEL}.flat.length - 1], {SEL}.km]"); wz2 = await ev("document.querySelector('#view a[href*=waze]').href")
        ok('the other side: the ends change places, and Waze with them', c[0] == a[1] and c[1] == a[0] and f'{c[0][1]:.5f}' in wz2 and 'על כביש 227' in (await text()).split('היציאה ב')[1]); await shot('r2')
        ok('one road of the map at a time', await ev("__masei.state.routes.filter(r => r.cat).length") == 1)
        await ev("window.open = u => { window.__u = u; }; navigator.share = undefined"); await pg.click('#view [data-act=rlink]'); await pg.wait_for_timeout(300); u = await ev("decodeURIComponent(window.__u || '')"); ok('it has a link of its own, with the direction', '#ln=ln-' in u and '&d=1' in u, u[-160:])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500); ok('back returns to the results', await ev("!!document.querySelector('#view [data-go]') && !__masei.state.sel"))
        # a drive that begins at the far end
        await pg.click('#view [data-go="0"]'); await pg.wait_for_timeout(1500); await pg.click('#view [data-act=go]'); await pg.wait_for_timeout(3000)
        nv = await ev("__masei.state.nav && [__masei.state.nav.r.flat[0], __masei.state.nav.s, __masei.state.nav.r.name]"); ok('a driver who stands at the far end drives from there', nv and abs(nv[0][0] - 35.209) < .01 and nv[1] < 600, nv); await shot('r3')
        for _ in range(2):
            if await ev("!!__masei.state.nav"): await pg.click('#view [data-act=stop]'); await pg.wait_for_timeout(700)
        # catalogue, climbs, trails
        await pg.goto(URL); await pg.wait_for_timeout(3500); rw = await find('מעלה עזגד'); t = await text(); ok('a road of the catalogue opens the same way', 'הכניסה מ' in t and await ev(f"({SEL} || {{}}).id") == 'osm-r-21', [await title(), rw[:4]])
        await find('שביל ישראל'); t = await text(); ok('a walking trail is marked so, with no drive', 'לא לרכב' in t and 'יוצאים לדרך' not in t, t[:120].replace('\n', ' / '))
        await pg.goto(URL); await pg.wait_for_timeout(3500); await ev("__map.jumpTo({center: [35.13, 30.93], zoom: 11})"); await pg.click('#view [data-act=climbs]'); await pg.wait_for_timeout(1500); await shot('r4')
        ok('the axis carries its grade in the list', 'דירוג 5' in (await text()).split('ציר המצלעות')[1][:60])
        n = await ev("document.querySelectorAll('#view [data-go]').length"); await pg.click('#view [data-go="0"]'); await pg.wait_for_timeout(1500); ok('climbs and axes: a row opens as a route', n > 10 and 'הכניסה' in await text(), await title()); await shot('r5')
        # every named line opens
        r = await ev("""async () => { const L = (await (await fetch('lines.json')).json()).items, out = []; for (const x of L.filter((_, i) => i % 9 === 0)) { location.hash = '#ln=' + x.id + '&d=0'; await new Promise(r => setTimeout(r, 60)); for (let k = 0; k < 40 && __masei.state.sel !== x.id; k++) await new Promise(r => setTimeout(r, 25)); const q = __masei.state.routes.find(z => z.id === x.id), t = document.querySelector('#view').innerText; if (!q || Math.abs(q.cum[q.cum.length - 1] / 1000 - q.gapKm - x.km) > Math.max(.3, x.km * .12) || !/הכניסה/.test(t) || /undefined|NaN/.test(t)) out.push([x.name, x.km, q && q.cum[q.cum.length - 1]]); } return [L.length, out]; }"""); ok('a sample of the lines opens by link, each with its length and ends', len(r[1]) == 0, r[1][:6])
        # from the map
        await pg.goto(URL); await pg.wait_for_timeout(3500); await ev("__map.jumpTo({center: [35.18, 30.918], zoom: 13.5})"); await pg.wait_for_timeout(3500)
        async def tap(ll): q = await ev(f"(() => {{ const p = __map.project({json.dumps(ll)}); return [p.x, p.y]; }})()"); await pg.mouse.click(*q); await pg.wait_for_timeout(1500)
        G = json.load(open('/tmp/qa/tap.json')) if os.path.exists('/tmp/qa/tap.json') else None
        if G: await ev(f"__map.jumpTo({{center: {json.dumps(G)}, zoom: 14}}); __map.panBy([0, 200], {{duration: 0}})"); await pg.wait_for_timeout(3500); await tap(G)
        t = await text(); ok('a dirt road without a name offers itself as a route', await ev("!!document.querySelector('#view [data-act=roadopen]')"), t[:80]); await shot('r6')
        await pg.click('#view [data-act=roadopen]'); await until("/הכניסה/.test(document.querySelector('#view').innerText)", 30000); t = await text(); ok('it opens from end to end', 'הכניסה מ' in t and await ev(f"{SEL}.km") > .2, t[:260].replace('\n', ' / ')); await shot('r7')
        await ev("window.open = u => { window.__u = u; }; navigator.share = undefined"); await pg.click('#view [data-act=rlink]'); await pg.wait_for_timeout(300); ok('it has a link too', '#r=' in await ev("decodeURIComponent(window.__u || '')"))
        km = await ev(f"{SEL}.km"); await pg.click('#view [data-act=catkeep]'); await pg.wait_for_timeout(1200); ok('kept as a route of my own', await ev(f"{SEL}.mine && Math.abs({SEL}.km - {km}) < .3 && JSON.parse(localStorage.getItem('masei.mine')).length === 1") and 'דרך מהמפה הפתוחה' in await text())
        await pg.reload(); await pg.wait_for_timeout(3500); ok('still there after a restart', await ev("__masei.state.routes.some(r => r.mine && r.fromMap)"))
        # the way to the entrance, and back to the road; then everything again with no reception
        await pg.goto(URL + '#ln=ln-6d0a5f26e&d=0'); await pg.wait_for_timeout(4500); ok('the grade is at the top of the screen', 'עד דירוג 5 במפה' in (await text())[:160])
        await ctx.set_geolocation({'longitude': 35.0325, 'latitude': 31.0689}); await pg.click('#btnLocate'); await pg.wait_for_timeout(2500); await pg.click('#view [data-act=toentry]'); go = await until("__masei.state.routes.some(r => r.temp)", 40000); await pg.wait_for_timeout(900)
        ok('a way from here to the entrance is worked out', go and 'הכניסה ל' in await title(), await title())
        if go: await pg.click('#view [data-act=closeto]'); await pg.wait_for_timeout(700); ok('closing it returns to the road', await title() == 'ציר המצלעות')
        if 'serviceWorker' and await ev("!!navigator.serviceWorker && !!navigator.serviceWorker.controller"):
            await pg.goto(URL.split('#')[0]); await pg.wait_for_timeout(1500); await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(3500); await find('ציר המצלעות'); ok('with no reception it opens the same', 'הכניסה מ' in await text() and await ev(f"{SEL}.km") == 11.1); await ctx.set_offline(False)
        else: print('note: no service worker here, the offline step was not run')
        ok('no errors in the console', not [x for x in logs if 'favicon' not in x and 'ERR_INTERNET_DISCONNECTED' not in x and 'ERR_FAILED' not in x], logs[:4]); await b.close()
    print('FAILED: ' + ', '.join(bad) if bad else 'ALL PASSED'); sys.exit(bool(bad))
asyncio.run(main())
