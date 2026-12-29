# Places from the Hebrew Bible: the layer on the map, the card with the verse, the list, the route screen, search and the switch.
# What the screen shows is compared with the data file, and the places along a route are worked out here again, apart from the app.
# usage: python3 tools/heritage_test.py URL HERITAGE_JSON [ROUTES_JSON]
import sys, asyncio, json, math, re
from playwright.async_api import async_playwright
URL, HJ = sys.argv[1], sys.argv[2]
H = json.load(open(HJ, encoding='utf-8'))['places']
ROUTES = json.load(open(sys.argv[3], encoding='utf-8')) if len(sys.argv) > 3 else []
BY = {h['n']: h for h in sorted(H, key=lambda h: h['m'])}          # by label; of two with one label, the one more verses name
strip = lambda s: re.sub('[\u0591-\u05c7]', '', s)

def along(route):                                                  # the same rule as the app, written again: 2.5 km for a place, 8 km for a land, in route order
    flat = [q for part in route['parts'] for q in part]; out = []
    for h in H:
        kx = math.cos(math.radians(h['p'][1])) * 111320; ky = 110540; best = (1e18, 0); s = 0
        for i in range(1, len(flat)):
            a, b = flat[i - 1], flat[i]
            ax, ay = (a[0] - h['p'][0]) * kx, (a[1] - h['p'][1]) * ky; dx, dy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky; L = dx * dx + dy * dy
            t = max(0, min(1, -(ax * dx + ay * dy) / L)) if L else 0
            d = (ax + t * dx) ** 2 + (ay + t * dy) ** 2
            if d < best[0]: best = (d, s + t * math.sqrt(L))
            s += math.sqrt(L)
        if math.sqrt(best[0]) <= (8000 if h['t'] == 'r' else 2500): out.append((best[1], h['id']))
    return [i for _, i in sorted(out)]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
        pg = await ctx.new_page(); logs, bad = [], []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');")
        await pg.goto(URL); await pg.wait_for_timeout(4500)
        ev = pg.evaluate
        def ok(name, cond, extra=''):
            print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:400] if extra != '' else ''), flush=True)
            if not cond: bad.append(name)
        text = lambda: ev("document.querySelector('#view').innerText")
        async def tap(h, zoom):                                    # bring the place into the open part of the map, and tap its mark
            await ev(f"__map.jumpTo({{center: [{h['p'][0]}, {h['p'][1]}], zoom: {zoom}, padding: {{top: 90, bottom: 430, left: 0, right: 0}}}})"); await pg.wait_for_timeout(1500)
            xy = await ev(f"(() => {{ const p = __map.project([{h['p'][0]}, {h['p'][1]}]); return [p.x, p.y]; }})()")
            await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(1700)
            await ev("__map.setPadding({top: 0, bottom: 0, left: 0, right: 0})")          # the padding was this test's own
            return xy

        # ---- the data and the layer
        n = await ev("__masei.her() && __masei.her().list.length")
        ok('the places are loaded: as many as in the file', n == len(H), (n, len(H)))
        src = await ev("__map.getSource('heritage').serialize().data.features.length")
        ok('all of them are on the map as a layer of their own', src == len(H), src)
        lay = await ev("__map.getStyle().layers.filter(l => l.id.startsWith('her-')).map(l => l.id)")
        ok('five layers: a land as a name alone, and four steps of zoom for the rest', sorted(lay) == ['her-0', 'her-1', 'her-2', 'her-3', 'her-r'], lay)
        order = await ev("(() => { const ids = __map.getStyle().layers.map(l => l.id); return [ids.findIndex(i => i.startsWith('her-')), ids.findIndex(i => i.startsWith('place-')), ids.findIndex(i => i === 'rt-sel')]; })()")
        ok('drawn above the routes and under the names of towns, so the map keeps its own names first', order[2] < order[0] < order[1], order)
        col = await ev("[__map.getPaintProperty('her-0', 'text-color'), MASEI_PAL.day.her]")
        ok('in its own colour, not the gold of the chosen route', col[0] == col[1] and col[0].lower() != (await ev("MASEI_PAL.day.gold")).lower(), col)
        await ev("__map.jumpTo({center: [35.05, 31.45], zoom: 8.2})"); await pg.wait_for_timeout(2500)
        seen = await ev("[...new Set(__map.queryRenderedFeatures({layers: __map.getStyle().layers.filter(l => l.id.startsWith('her-')).map(l => l.id)}).map(f => f.properties.id))]")
        few = {h['id'] for h in H if h['m'] < 20 and h['t'] != 'r'}
        ok('from far, only places that many verses name, and the lands', len(seen) >= 5 and not (set(seen) & few) and BY['ירושלים']['id'] in seen, [next(h['n'] for h in H if h['id'] == i) for i in seen][:16])
        ok('the icon of the layer was drawn', await ev("__map.hasImage('poi-day-her')"))

        # ---- the card
        h = BY['חברון']
        await tap(h, 13)
        v = await text()
        ok('a tap on the mark opens the card of the place, with its name as the verses write it', await ev("document.querySelector('#view .hername') && document.querySelector('#view .hername').textContent") == h['h'] and 'מקום מהמקרא' in v, v[:120])
        shown = await ev("document.querySelector('#view .pasuk p').textContent")
        ok('the verse on the screen is the verse of the file, letter for letter', shown == h['x'], shown[:80])
        ok('the name is marked inside the verse', await ev("document.querySelector('#view .pasuk b').textContent") == h['x'][h['k'][0]:h['k'][1]])
        ok('with its reference, and how many verses name the place', await ev("document.querySelector('#view .pasuk cite').textContent") == h['r'] and f"ב-{h['m']} פסוקים" in v)
        ok('no cantillation marks, and the four-letter name does not appear', not re.search('[\u0591-\u05af]', shown) and 'יהוה' not in strip(v) and "ה'" in shown, shown[-40:])
        href = await ev("document.querySelector('#view a[href*=sefaria]').href")
        ok('a link to the chapter on Sefaria', href == 'https://www.sefaria.org.il/' + h['q'] + '?lang=he', href)
        ok('the card says that an identification is a suggestion, that the place is shown for knowledge only, and where the text is from',
           'הצעה של חוקרים' in v and 'לידיעה בלבד' in v and 'ויקיטקסט' in v and 'OpenBible.info' in v and 'STEPBible' in v and await ev("!!document.querySelector('#view .note a[href*=\"he.wikisource.org\"]')"))
        ok('no button on this card sends the driver there', await ev("!document.querySelector('#view a[href*=waze]')") and 'ניווט' not in v)
        ov = await ev("(() => { const v = document.querySelector('#view'); return v.scrollWidth - v.clientWidth; })()")
        ok('nothing spills over the side of the card', ov <= 1, ov)
        await pg.screenshot(path='build/shots/her-card-day.png')
        await pg.click('#view [data-act=herpt]'); await pg.wait_for_timeout(900)
        v = await text()
        ok('"grid reference and sharing" opens the usual card of a point, with the place\'s name', 'נקודת ציון' in v and 'העתקת הנ"צ' in v and h['n'] in v, v[:80])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(700)
        ok('and its back button returns to the verse', await ev("!!document.querySelector('#view .pasuk')") and await ev("document.querySelector('#view .hername').textContent") == h['h'])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(900)
        ok('back from the card: the home screen', 'המסלולים' in await text() and await ev("!document.querySelector('#view .pasuk')"))

        # ---- a place inside Area A says so, whatever layers are on
        await ev("(() => { const o = JSON.parse(localStorage.getItem('masei.opts') || '{}'); return o; })()")
        await pg.click('#view [data-act=settings]'); await pg.wait_for_timeout(500); await pg.click('#view [data-opt=oslo]'); await pg.wait_for_timeout(1500)
        ok('the layer of Areas A and B is switched off for this check', await ev("__map.getStyle().layers.filter(l => l.id.startsWith('oslo-')).length") == 0)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        await tap(BY['שכם'], 13)
        v = await text()
        ok('Shechem: the card says it lies inside Area A, also with that layer off', 'בתוך שטח A, לפי המפה' in v and await ev("document.querySelector('#view .hername').textContent") == BY['שכם']['h'], v[:160])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        await tap(BY['מגידו'], 13)
        v = await text()
        ok('Megiddo: no such note, and a national park is named as one', 'שטח A' not in v and 'שטח B' not in v and 'בתוך שמורה או גן לאומי' in v, v[:160])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        await pg.click('#view [data-act=settings]'); await pg.wait_for_timeout(500); await pg.click('#view [data-opt=oslo]'); await pg.wait_for_timeout(1500); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)

        # ---- a place whose identification is less sure, and a land
        unsure = next(x for x in sorted(H, key=lambda x: -x['m']) if x['c'] == 1 and x['t'] == 's')
        await tap(unsure, 13)
        ok('a place with a fair identification says so on its card', 'הזיהוי מקובל, לא ודאי' in await text() and await ev("document.querySelector('#view .hername').textContent") == unsure['h'], unsure['n'])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(600)
        land = BY['הערבה']
        await ev(f"__map.jumpTo({{center: [{land['p'][0]}, {land['p'][1] - 0.12}], zoom: 9.5}})"); await pg.wait_for_timeout(2200)
        box = await ev("(() => { const f = __map.queryRenderedFeatures({layers: ['her-r']}).find(f => f.properties.n === 'הערבה'); if (!f) return null; const p = __map.project(f.geometry.coordinates); return [p.x, p.y]; })()")
        ok('a land is drawn as a name on the map', box is not None, box)
        if box:
            hit = await ev("(() => { for (const dy of [-18, 18, 0]) for (const dx of [0, -40, 40]) { const f = __map.queryRenderedFeatures([%f + dx, %f + dy], {layers: ['her-r']}); if (f.length) return [%f + dx, %f + dy]; } return null; })()" % (box[0], box[1], box[0], box[1]))
            await pg.mouse.click(*(hit or box)); await pg.wait_for_timeout(1700)             # the name stands beside its spot, wherever the map had room
            v = await text()
            ok('a tap on the name of a land opens its card', await ev("document.querySelector('#view .hername') && document.querySelector('#view .hername').textContent") == land['h'] and 'אזור' in v, v[:90])
            await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(600)
        moved = next(x for x in H if x.get('z') and x['n'] == 'ים המלח')
        await ev("__masei.her()"); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', 'ים המלח'); await pg.wait_for_timeout(900)
        rows = await ev("[...document.querySelectorAll('#view .row')].map(r => r.innerText.replace(/\\n/g, ' | '))")
        ok('search finds a place from the Bible by its everyday spelling', any(strip(moved['h']) in strip(r) and 'מקום מהמקרא' in r for r in rows), rows[:4])
        i = next(k for k, r in enumerate(rows) if 'מקום מהמקרא' in r and strip(moved['h']) in strip(r))
        await pg.click(f'#view .row >> nth={i}'); await pg.wait_for_timeout(1700)
        v = await text()
        ok('from the results: the card, with a note that the place goes on across the border, and "back to the results"', 'נמשך גם מעבר לגבול' in v and 'חזרה לתוצאות' in v and await ev("document.querySelector('#view .hername').textContent") == moved['h'], v[:100])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(700)
        ok('back: the results again', await ev("document.querySelectorAll('#view .row').length") >= 1 and await ev("document.querySelector('#q').value") == 'ים המלח')
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', 'חֶבְרוֹן'); await pg.wait_for_timeout(800)
        rows = await ev("[...document.querySelectorAll('#view .row')].map(r => r.innerText.replace(/\\n/g, ' | '))")
        ok('a name typed with its vowel points is found as well', any('מקום מהמקרא' in r and 'חֶבְרוֹן' in r for r in rows), rows[:3])
        await pg.click('#qx'); await pg.wait_for_timeout(700)

        # ---- the list
        await ev("__map.jumpTo({center: [34.95, 31.25], zoom: 10})"); await pg.wait_for_timeout(600)
        await pg.click('#view [data-act=herlist]'); await pg.wait_for_timeout(900)
        v = await text()
        ids = await ev("[...document.querySelectorAll('#view [data-her]')].map(b => b.dataset.her)")
        want = [x['id'] for x in sorted(H, key=lambda x: math.hypot((x['p'][0] - 34.95) * math.cos(math.radians(31.25)), x['p'][1] - 31.25))[:40]]
        ok('the list: how many places there are, and the 40 nearest to the middle of the map', f'{len(H)} מקומות' in v and len(ids) == 40 and set(ids[:12]) == set(want[:12]) and ids[0] == want[0], (ids[:3], want[:3]))
        ok('each row: the name with its vowels, and the reference', (await ev("document.querySelector('#view [data-her] b').textContent")).replace(' (?)', '') == next(x for x in H if x['id'] == ids[0])['h'] and next(x for x in H if x['id'] == ids[0])['r'] in v)
        await pg.screenshot(path='build/shots/her-list.png')
        await pg.click('#view [data-her] >> nth=1'); await pg.wait_for_timeout(1600)
        ok('from the list: the card, and "back to the list"', 'חזרה לרשימה' in await text() and await ev("document.querySelector('#view .hername').textContent") == next(x for x in H if x['id'] == ids[1])['h'])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(700)
        ok('back: the list', await ev("document.querySelectorAll('#view [data-her]').length") == 40)

        # ---- the switch
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(600)
        await pg.click('#view [data-act=settings]'); await pg.wait_for_timeout(600)
        ok('the map settings have a switch for the layer, on at first', await ev("document.querySelector('#view [data-opt=her]').getAttribute('aria-checked')") == 'true' and 'מקומות מהמקרא' in await text())
        await pg.click('#view [data-opt=her]'); await pg.wait_for_timeout(1500)
        ok('switched off: the layer leaves the map', await ev("__map.getStyle().layers.filter(l => l.id.startsWith('her-')).length") == 0 and await ev("document.querySelector('#view [data-opt=her]').getAttribute('aria-checked')") == 'false')
        h2 = BY['באר שבע']
        await tap(h2, 13)
        ok('and a tap where a mark was opens no card of a place from the Bible', await ev("!document.querySelector('#view .pasuk')"))
        await ev("document.querySelector('#view [data-act=home]') ? document.querySelector('#view [data-act=home]').click() : (document.querySelector('#view .back') && document.querySelector('#view .back').click())"); await pg.wait_for_timeout(700)
        await pg.click('#view [data-act=herlist]'); await pg.wait_for_timeout(700)
        ok('the list says that the layer is off, and still opens', 'השכבה כבויה' in await text() and await ev("document.querySelectorAll('#view [data-her]').length") == 40)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(600)
        await pg.click('#view [data-act=settings]'); await pg.wait_for_timeout(600); await pg.click('#view [data-opt=her]'); await pg.wait_for_timeout(1500)
        ok('switched on again: the layer is back, with all its places', await ev("__map.getStyle().layers.filter(l => l.id.startsWith('her-')).length") == 5 and await ev("__map.getSource('heritage').serialize().data.features.length") == len(H))
        await ev("localStorage.getItem('masei.opts')")
        await pg.click('#view [data-act=legend]'); await pg.wait_for_timeout(500)
        ok('the legend explains the mark', 'מקום מהמקרא' in await text())
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)

        # ---- night
        await pg.evaluate("__masei.flip()"); await pg.wait_for_timeout(2000)
        col = await ev("[__map.getPaintProperty('her-0', 'text-color'), MASEI_PAL.night.her, __map.getSource('heritage').serialize().data.features.length]")
        ok('on the dark map the layer keeps its places, in the night colour', col[0] == col[1] and col[2] == len(H), col)
        await tap(h, 13)
        ok('the card opens on the dark map too', await ev("document.querySelector('#view .hername') && document.querySelector('#view .hername').textContent") == h['h'])
        await pg.screenshot(path='build/shots/her-card-night.png')
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        await pg.evaluate("__masei.flip()"); await pg.wait_for_timeout(1800)

        # ---- along a route
        for r in ROUTES:
            want = along(r)
            await ev(f"document.querySelector('#view [data-act=home]') && document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(300)
            await ev(f"(() => {{ const b = [...document.querySelectorAll('#view [data-route]')].find(b => b.dataset.route === {json.dumps(r['id'])}); if (b) b.click(); }})()"); await pg.wait_for_timeout(1700)
            if await ev("__masei.state.sel") != r['id']: ok('the route opened: ' + r['id'], False); continue
            got = await ev("[...document.querySelectorAll('#herBox [data-her]')].map(b => b.dataset.her)")
            ok(f"route {r['id']}: the places along it are the ones worked out here ({len(want)}), in the order the route meets them", got == want[:10] and (('מקומות מהמקרא לאורך המסלול' in await text()) == bool(want)), (got, want[:10]))
            if want:
                await pg.click('#herBox [data-her] >> nth=0'); await pg.wait_for_timeout(1500)
                ok(f"route {r['id']}: a row opens the card, with a way back to the route", 'חזרה למסלול' in await text() and await ev("!!document.querySelector('#view .pasuk')"))
                await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(900)
                ok(f"route {r['id']}: and back is the route", await ev("__masei.state.sel") == r['id'] and await ev("!!document.querySelector('#herBox')"))
        if ROUTES:
            # ---- while driving: no card
            r = next((x for x in ROUTES if along(x)), ROUTES[0])
            await ev(f"(() => {{ const b = [...document.querySelectorAll('#view [data-route]')].find(b => b.dataset.route === {json.dumps(r['id'])}); if (b) b.click(); }})()"); await pg.wait_for_timeout(1200)
            await pg.click('#view [data-act=demo]'); await pg.wait_for_timeout(1800)
            ok('a demo drive started', await ev("!!__masei.state.nav"))
            await tap(h, 13)
            ok('while driving, a tap on a mark opens no card', await ev("!document.querySelector('#view .pasuk')") and await ev("!!__masei.state.nav"))
            await ev("document.querySelector('[data-act=stop]') && document.querySelector('[data-act=stop]').click()"); await pg.wait_for_timeout(900)

        # ---- narrow phones
        for w in (360, 320):
            await pg.set_viewport_size({'width': w, 'height': 700}); await pg.wait_for_timeout(500)
            await ev("document.querySelector('#view [data-act=home]') && document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(400)
            long = max(H, key=lambda x: len(x['x']))
            await ev(f"document.querySelector('#q').focus()"); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', strip(long['h'])); await pg.wait_for_timeout(800)
            await ev(f"(() => {{ const b = [...document.querySelectorAll('#view .row')].find(b => b.innerText.includes('מקום מהמקרא')); if (b) b.click(); }})()"); await pg.wait_for_timeout(1500)
            ov = await ev("(() => { const v = document.querySelector('#view'); return [v.scrollWidth - v.clientWidth, !!document.querySelector('#view .pasuk')]; })()")
            ok(f'at {w} px the longest verse fits the card', ov[0] <= 1 and ov[1], ov)
            if w == 320: await pg.screenshot(path='build/shots/her-card-320.png')
            await pg.click('#qx'); await pg.wait_for_timeout(500)
        sw = await ev("fetch('sw.js').then(r => r.text()).then(t => t.includes('heritage.json')).catch(() => null)")
        ok('the file is among those kept on the device, for use with no reception', sw is True, sw)
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:12]]
        if logs: bad.append('console')
        print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
        await b.close()
asyncio.run(main())
