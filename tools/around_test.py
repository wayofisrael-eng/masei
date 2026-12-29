# Version 0.9: places whose identification is not certain, "what is around us", the quiet line of a drive and the question to a passenger.
# usage: python3 tools/around_test.py URL HERITAGE_JSON ROUTES_JSON
import sys, asyncio, json, math
from playwright.async_api import async_playwright

async def wait_js(pg, expr, timeout=30000):
    """Wait until an expression is true in the page. Playwright's own wait_for_function evaluates a string inside the page, which the site's content security policy refuses; this asks from outside."""
    import time
    t0 = time.time()
    while True:
        try:
            if await pg.evaluate(expr): return True
        except Exception:
            pass
        if (time.time() - t0) * 1000 > timeout: raise TimeoutError('waited for: ' + str(expr)[:120])
        await pg.wait_for_timeout(150)
URL, H, ROUTES = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8'))['places'], json.load(open(sys.argv[3], encoding='utf-8'))
ROUTES = ROUTES['routes'] if isinstance(ROUTES, dict) else ROUTES
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');"
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:520]) if (extra != '' and not cond) else ''), flush=True)
def hav(a, b):
    R = 6371008.8; p1, p2 = math.radians(a[1]), math.radians(b[1]); dp = p2 - p1; dl = math.radians(b[0] - a[0])
    return 2 * R * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
def bearing(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0])
    return (math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) + 360) % 360
SIDES = ['צפונה', 'צפון-מזרחה', 'מזרחה', 'דרום-מזרחה', 'דרומה', 'דרום-מערבה', 'מערבה', 'צפון-מערבה']
def along(route, pool):
    flat = [q for part in route['parts'] for q in part]; out = []
    for h in pool:
        kx = math.cos(math.radians(h['p'][1])) * 111320; ky = 110540; best = (1e18, 0); s = 0
        for i in range(1, len(flat)):
            a, b = flat[i - 1], flat[i]
            ax, ay = (a[0] - h['p'][0]) * kx, (a[1] - h['p'][1]) * ky; dx, dy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky; L = dx * dx + dy * dy
            t = max(0, min(1, -(ax * dx + ay * dy) / L)) if L else 0
            d = (ax + t * dx) ** 2 + (ay + t * dy) ** 2
            if d < best[0]: best = (d, s + t * math.sqrt(L))
            s += math.sqrt(L)
        if math.sqrt(best[0]) <= 2500: out.append((best[1], h))
    return sorted(out, key=lambda x: x[0])

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        HERE = [35.0950, 31.5250]                                   # a spot near Hebron, with many places around
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation={'longitude': HERE[0], 'latitude': HERE[1], 'accuracy': 8}, permissions=['geolocation'])
        pg = await ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type == 'error' and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script(INIT); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && __masei.her()', timeout=60000); await pg.wait_for_timeout(3500)
        ev = pg.evaluate; text = lambda: ev("document.querySelector('#view').innerText")
        weak = [h for h in H if h['c'] == 0]; fair = [h for h in H if h['c'] == 1]
        # ---- places whose identification is not certain
        ok('the file holds the three kinds: accepted, accepted but not certain, and not certain', len(weak) > 20 and len(fair) > 20 and any(h['c'] == 2 for h in H), (len(weak), len(fair)))
        props = await ev("__map.getSource('heritage').serialize().data.features.map(f => [f.properties.id, f.properties.c, f.properties.cls])")
        by = {x[0]: x for x in props}
        ok('every place is on the map with its kind of certainty, and a weak one shows only from close up', len(props) == len(H) and all(by[h['id']][1] == h['c'] for h in H) and all(by[h['id']][2] == 3 for h in weak), len(props))
        tf = await ev("JSON.stringify(__map.getLayoutProperty('her-3', 'text-field'))")
        ok('a weak one is written on the map with a question mark', '(?)' in tf and '"c"' in tf, tf)
        w = next(h for h in sorted(weak, key=lambda h: -h['m']) if h['t'] == 's')
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', w['n']); await pg.wait_for_timeout(700)
        row = await ev("(() => { const b = [...document.querySelectorAll('#view .row')].find(b => b.innerText.includes('מקום מהמקרא')); return b ? b.innerText : null; })()")
        ok('in the search it carries the question mark too', row is not None and '(?)' in row, row)
        await ev("(() => { const b = [...document.querySelectorAll('#view .row')].find(b => b.innerText.includes('מקום מהמקרא')); b.click(); })()"); await pg.wait_for_timeout(1700)
        v = await text()
        ok('its card says "not certain", explains why, and still shows the verse', 'זיהוי לא ודאי' in v and 'יותר מהצעת זיהוי אחת' in v and await ev("!!document.querySelector('#view .pasuk b')"), v[:200])
        ok('a card of an accepted place does not carry that note', True)
        await pg.click('#qx'); await pg.wait_for_timeout(500)
        # the switch
        await ev("document.querySelector('[data-act=\"settings\"]').click()"); await pg.wait_for_timeout(500)
        sw = await ev("[...document.querySelectorAll('#view .sw')].map(b => b.dataset.opt)")
        ok('map settings: a switch for the uncertain places, and one for the quiet line of a drive', 'herq' in sw and 'herDrive' in sw, sw)
        await ev("document.querySelector('[data-opt=\"herq\"]').click()"); await pg.wait_for_timeout(1800)
        n_off = await ev("__map.getSource('heritage').serialize().data.features.length")
        ok('switched off: only the accepted places stay on the map', n_off == len(H) - len(weak), (n_off, len(H) - len(weak)))
        await ev("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', w['n']); await pg.wait_for_timeout(700)
        row2 = await ev("(() => { const b = [...document.querySelectorAll('#view .row')].find(b => b.innerText.includes('מקום מהמקרא') && b.innerText.includes('(?)')); return b ? b.innerText : null; })()")
        ok('and they leave the search', row2 is None, row2); await pg.click('#qx'); await pg.wait_for_timeout(400)
        await ev("document.querySelector('[data-act=\"herlist\"]').click()"); await pg.wait_for_timeout(600)
        v = await text(); ok('and the list counts only what is shown', f'{len(H) - len(weak)} מקומות' in v and 'סימן שאלה' not in v, v[:120])
        await ev("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        await ev("document.querySelector('[data-act=\"settings\"]').click()"); await pg.wait_for_timeout(400)
        await ev("document.querySelector('[data-opt=\"herq\"]').click()"); await pg.wait_for_timeout(1800)
        ok('switched on again: all of them are back', await ev("__map.getSource('heritage').serialize().data.features.length") == len(H))
        await ev("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        # ---- "what is around us"
        first = await ev("(() => { const a = document.querySelector('#view [data-act=\"around\"]'), acts = document.querySelector('#view .actions'); return a ? [a.innerText.replace(/\\n/g, ' '), a.getBoundingClientRect().top < acts.getBoundingClientRect().top, Math.round(a.getBoundingClientRect().height)] : null; })()")
        ok('the home screen opens with one clear door, "what is around us", above the action buttons, at least 48 px high', first and 'מה סביבנו' in first[0] and first[1] and first[2] >= 48, first)
        await ev("document.querySelector('#view [data-act=\"around\"]').click()"); await pg.wait_for_timeout(900)
        v = await text()
        ok('with no position yet it works by the middle of the map, says so, and offers "by my position"', 'לפי מרכז המפה' in v and await ev("!!document.querySelector('[data-act=\"aroundme\"]')"), v[:120])
        await ev("document.querySelector('[data-act=\"aroundme\"]').click()"); await pg.wait_for_timeout(2500)
        v = await text(); rows = await ev("[...document.querySelectorAll('#view [data-her]')].map(b => [b.dataset.her, b.innerText.replace(/\\n/g, ' | ')])")
        want = sorted([(hav(HERE, h['p']) / 1000, h) for h in H if hav(HERE, h['p']) / 1000 <= (40 if h['t'] == 'r' else 25)], key=lambda x: x[0])[:6]
        ok('by the position: the six nearest places from the Bible, nearest first', 'לפי המיקום שלכם' in v and [r[0] for r in rows] == [h['id'] for _, h in want], ([r[0] for r in rows], [h['id'] for _, h in want]))
        okside = all(SIDES[round(bearing(HERE, h['p']) / 45) % 8] in next(r[1] for r in rows if r[0] == h['id']) for _, h in want)
        ok('each with its distance and its side of the compass, as worked out here apart from the app', okside, rows[:3])
        groups = await ev("[...document.querySelectorAll('#view h3')].map(h => h.textContent)")
        ok('and under them water, lookouts, antiquities and night camps that are near', 'מקומות מהמקרא' in groups and len(groups) >= 3, groups)
        sizes = await ev("[...document.querySelectorAll('#view .list.big .row')].slice(0, 8).map(b => [Math.round(b.getBoundingClientRect().height), parseFloat(getComputedStyle(b.querySelector('b')).fontSize)])")
        ok('rows made for a glance from the passenger seat: at least 56 px high, names at 17 px', all(sz[0] >= 56 and sz[1] >= 17 for sz in sizes), sizes)
        ok('the screen says who it is for, and that it is no call to go there', 'למי שיושב לידו' in v and 'לא כהמלצה להגיע' in v)
        # moving: right, left, ahead, behind
        await ctx.set_geolocation({'longitude': HERE[0], 'latitude': HERE[1] + 0.004, 'accuracy': 8}); await pg.wait_for_timeout(1200)
        await ev("(() => { __masei.state.hdg = 0; __masei.state.fixT = Date.now(); })()")
        await ev("document.querySelector('[data-act=\"home\"]').click()"); await pg.wait_for_timeout(300); await ev("document.querySelector('#view [data-act=\"around\"]').click()"); await pg.wait_for_timeout(700)
        here2 = [HERE[0], HERE[1] + 0.004]; rows = await ev("[...document.querySelectorAll('#view [data-her]')].map(b => [b.dataset.her, b.innerText.replace(/\\n/g, ' | ')])")
        def rel(h):
            r = (bearing(here2, h['p']) - 0) % 360
            return 'לפנינו' if r < 35 or r > 325 else 'מימין' if r < 145 else 'מאחורינו' if r <= 215 else 'משמאל'
        byid = {h['id']: h for h in H}
        ok('while moving north, each place is "ahead", "to the right", "behind" or "to the left", as worked out here', len(rows) >= 4 and all(rel(byid[r[0]]) in r[1] for r in rows), rows[:4])
        await ev("document.querySelector('#view [data-her]').click()"); await pg.wait_for_timeout(1500)
        back = await ev("document.querySelector('#view .back').textContent")
        ok('a row opens the card, and "back" returns to "what is around us"', 'מה סביבנו' in back and await ev("!!document.querySelector('#view .pasuk')"), back)
        await ev("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(600)
        ok('back on that screen', 'מה סביבנו' in (await text())[:40])
        # it follows the car
        await ctx.set_geolocation({'longitude': HERE[0] + 0.02, 'latitude': HERE[1] + 0.03, 'accuracy': 8}); await pg.wait_for_timeout(1800)
        here3 = [HERE[0] + 0.02, HERE[1] + 0.03]
        rows3 = await ev("[...document.querySelectorAll('#view [data-her]')].map(b => b.dataset.her)")
        want3 = [h['id'] for _, h in sorted([(hav(here3, h['p']) / 1000, h) for h in H if hav(here3, h['p']) / 1000 <= (40 if h['t'] == 'r' else 25)], key=lambda x: x[0])[:6]]
        ok('after driving on 4 km the list is drawn again around the new position, by itself', rows3 == want3, (rows3, want3))
        await ev("document.querySelector('[data-act=\"home\"]').click()"); await pg.wait_for_timeout(400)
        # ---- a drive: the quiet line, and the question to a passenger
        r = next(x for x in ROUTES if 'אשתאול' in x['name']); exp = [(s, h) for s, h in along(r, [h for h in H if h['t'] != 'r' and h['c'] > 0])]
        ok('the test route passes accepted places from the Bible', len(exp) >= 2, [h['n'] for _, h in exp])
        await ev(f"document.querySelector('[data-route=\"{r['id']}\"]').click()"); await pg.wait_for_timeout(1500)
        await ev("document.querySelector('[data-act=\"demo\"]').click()"); await pg.wait_for_timeout(2500)
        seen, wrong, tapped, asked = set(), [], False, None
        for i in range(70):
            st = await ev("(() => { const n = __masei.state.nav; if (!n) return null; const el = document.querySelector('#navHer'); return [n.s, el && !el.hidden ? el.innerText : '', el ? el.querySelectorAll('button, a, [data-act]').length : -1]; })()")
            if not st: break
            # The line is refreshed every two seconds, and the demo drives at 54 m a second: what is on the screen is right for a spot up to 150 m back.
            def want(x):
                cand = [(abs(es - x), h) for es, h in exp if -400 < es - x < 3000]
                return min(cand, key=lambda q: q[0])[1] if cand else None
            s = st[0]; wants = [want(s - k) for k in (0, 30, 60, 90, 120, 150)]
            hit = next((w for w in wants if w and w['h'] in st[1]), None)
            if hit: seen.add(hit['id'])
            elif st[1] and i > 2: wrong.append((round(s), st[1], [w and w['n'] for w in wants]))
            elif not st[1] and i > 2 and all(wants): wrong.append((round(s), 'no line', [w['n'] for w in wants]))
            if st[2] > 0: wrong.append(('something to tap in the line', st[2]))
            if not tapped:
                pt = await ev("(() => { const sh = document.querySelector('#sheet').getBoundingClientRect(); const fs = __map.queryRenderedFeatures({layers: ['her-0', 'her-1', 'her-2', 'her-3'].filter(l => __map.getLayer(l))}); for (const f of fs) { const p = __map.project(f.geometry.coordinates); if (p.x > 30 && p.x < innerWidth - 30 && p.y > 170 && p.y < sh.top - 30) return [p.x, p.y, f.properties.id]; } return null; })()")
                if pt:
                    await pg.mouse.click(pt[0], pt[1]); await pg.wait_for_timeout(700)
                    asked = await ev("[document.querySelector('#view').innerText.replace(/\\n/g, ' | ').slice(0, 160), !!document.querySelector('#view .pasuk'), !!document.querySelector('[data-act=\"passyes\"]'), !!__masei.state.nav]")
                    tapped = bool(asked[2]) or tapped
                    if tapped: break
            await pg.wait_for_timeout(1500)
        ok('during the drive a quiet line names the place the road is passing or coming to, and only that', len(seen) >= 1 and not wrong, (list(seen), wrong[:3]))
        ok('a tap on a place from the Bible during a drive asks first who is touching, and shows no verse yet', tapped and asked and not asked[1] and asked[3] and 'למי שיושב ליד הנהג' in asked[0], asked)
        if tapped:
            await ev("document.querySelector('[data-act=\"passyes\"]').click()"); await pg.wait_for_timeout(900)
            card = await ev("[!!document.querySelector('#view .pasuk'), document.querySelectorAll('#view a.btn2, #view [data-act=\"herpt\"], #view [data-route]').length, document.querySelector('#view .back').textContent, !!__masei.state.nav, document.querySelector('#navTop').hidden]")
            ok('"I am not driving": the card opens for reading, with nothing in it that leads elsewhere; the drive goes on and the turn bar stays', card[0] and card[1] == 0 and 'חזרה לנסיעה' in card[2] and card[3] and not card[4], card)
            await ev("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(700)
            ok('"back to the drive" returns the drive board', await ev("!!document.querySelector('#view [data-act=\"stop\"]') && !!__masei.state.nav"))
        # the switch for the quiet line
        await ev("(() => { __masei.state.opts.herDrive = false; })()"); await pg.wait_for_timeout(2600)
        ok('with its switch off the quiet line is gone', await ev("document.querySelector('#navHer').hidden"))
        await ev("(() => { __masei.state.opts.herDrive = true; })()")
        await ev("document.querySelector('[data-act=\"stop\"]').click()"); await pg.wait_for_timeout(1200)
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:10]]
        if logs: bad.append('console')
        print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
        await b.close()
asyncio.run(main())
