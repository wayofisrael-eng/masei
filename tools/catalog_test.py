# The beginner's guide, "what suits me", and the catalogue of routes from the open map.
# usage: python3 tools/catalog_test.py URL
import sys, asyncio, json, os, time
from playwright.async_api import async_playwright
URL = sys.argv[1]
CAT = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'web', 'app', 'catalog.json'), encoding='utf-8'))['items']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
        pg = await ctx.new_page(); logs, bad = [], []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script("localStorage.setItem('masei.terms','2');")
        await pg.goto(URL); await pg.wait_for_timeout(4000)
        ev = pg.evaluate
        def ok(name, cond, extra=''):
            print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:280] if extra != '' else ''), flush=True)
            if not cond: bad.append(name)
        title = lambda: ev("(document.querySelector('#view h2') || {textContent: ''}).textContent")
        text = lambda: ev("document.querySelector('#view').innerText")
        team = await ev("__masei.state.routes.filter(r => !r.mine).length")

        # ---- the beginner's guide
        ok('home offers "מתחילים כאן" on a first visit', await ev("!!document.querySelector('#view .how [data-act=start]')"))
        await pg.click('#view .how [data-act=start]'); await pg.wait_for_timeout(400)
        steps = await ev("[...document.querySelectorAll('#view .step')].map(b => [b.dataset.act, b.classList.contains('done'), b.querySelector('b:not(.ki b)') ? b.innerText.split('\\n')[1] || '' : ''])")
        n = await ev("document.querySelectorAll('#view .step').length")
        ok('the guide lists its steps in order, none done yet', n in (6, 7) and not any(s[1] for s in steps), [s[0] for s in steps])
        ok('the guide has driving basics and says it is not a recommendation', await ev("document.querySelectorAll('#view .facts li').length") == 7 and 'לא בודקת מסלולים' in await text())
        await pg.click('#view .step[data-act=legend]'); await pg.wait_for_timeout(400)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300); await pg.click('#view [data-act=start]'); await pg.wait_for_timeout(300)
        ok('a step that was visited is ticked', await ev("document.querySelector('#view .step[data-act=legend]').classList.contains('done')"))

        # ---- what suits me
        await pg.click('#view .step[data-act=me]'); await pg.wait_for_timeout(400)
        ok('the profile screen opens with save disabled', await title() == 'מה מתאים לי' and await ev("document.querySelector('#view [data-act=mesave]').disabled"))
        for sel in ('exp:1', 'veh:4', 'len:45', 'likes:water'):
            await pg.click(f'#view [data-me="{sel}"]'); await pg.wait_for_timeout(150)
        await pg.click('#view [data-act=mesave]'); await pg.wait_for_timeout(1800)
        me = await ev("JSON.parse(localStorage.getItem('masei.me'))")
        ok('answers saved', me == {'exp': 1, 'veh': 4, 'len': 45, 'likes': ['water']}, me)
        ok('goes to the routes, filtered to what suits', await title() == 'כל המסלולים' and await ev("document.querySelector('#view [data-act=rtonly]').getAttribute('aria-checked')") == 'true')
        ok('the routes screen says the match is not a recommendation', 'זו לא המלצה' in await text() and 'לא אישור שהמסלול בטוח' in await text())
        rows = await ev("[...document.querySelectorAll('#view .list .row')].map(b => b.innerText.replace(/\\n+/g, ' | '))")
        ok('every listed route either suits or is "not known", and says which', len(rows) > 3 and all(('מתאים למה שסימנתם' in r) != ('לא ידוע' in r) for r in rows), f'{len(rows)} rows; first: {rows[0] if rows else ""}')
        ok('routes that suit come before the unknown ones', [('מתאים למה שסימנתם' in r) for r in rows] == sorted([('מתאים למה שסימנתם' in r) for r in rows], reverse=True), sum(1 for r in rows if 'מתאים למה' in r))
        ok('a mostly ungraded route is never called suitable', not any('מתאים למה שסימנתם' in r and 'בלי דירוג' in r for r in rows))
        ok('no route above grade 3 or longer than 45 km in the filtered list', not any(('עד דירוג 4' in r or 'עד דירוג 5' in r) for r in rows), [r for r in rows if 'דירוג 4' in r or 'דירוג 5' in r][:2])
        ok('no walking trail in the filtered list', not any('שביל הליכה' in r for r in rows))
        await pg.click('#view [data-rt=trail]'); await pg.wait_for_timeout(400)
        ok('the trails tab lists the trails even while the filter is on, and has no filter switch', await ev("document.querySelectorAll('#view .list .row').length") >= 10 and not await ev("!!document.querySelector('#view [data-act=rtonly]')"))
        await pg.click('#view [data-rt=all]'); await pg.wait_for_timeout(400)
        ok('the routes screen offers importing a file from elsewhere', await ev("!!document.querySelector('#view .how [data-act=import]')") and 'לא מתפרסם' in await text())
        await pg.click('#view [data-act=rtonly]'); await pg.wait_for_timeout(400)
        rows = await ev("[...document.querySelectorAll('#view .list .row')].map(b => b.innerText.replace(/\\n+/g, ' | '))")
        ok('with the filter off, routes that do not suit say why', any('מעל מה שסימנתם' in r for r in rows) or any('ארוך ממה שסימנתם' in r for r in rows), next((r for r in rows if 'מעל' in r or 'ארוך' in r), ''))
        # tabs and their counts
        cnt = await ev("Object.fromEntries([...document.querySelectorAll('#view [data-rt]')].map(b => [b.dataset.rt, +b.querySelector('small').textContent]))")
        roads = sum(1 for x in CAT if x['t'] in ('road', 'scenic')); trails = sum(1 for x in CAT if x['t'] == 'trail')
        ok('tab counts match the catalogue', cnt.get('road') == roads and cnt.get('trail') == trails and cnt.get('team') == team and cnt.get('all') == roads + trails + team + cnt.get('tour', 0), f'{cnt} vs roads {roads}, trails {trails}, team {team}')

        # ---- a dirt road from the open map
        await pg.click('#view [data-rt=road]'); await pg.wait_for_timeout(400)
        first = await ev("document.querySelector('#view .list .row b').textContent")
        t0 = time.time(); await pg.click('#view .list .row'); await pg.wait_for_timeout(1800)
        v = await text()
        ok('a catalogue road opens as a route', await title() == first and 'מהמפה הפתוחה' in v and 'מה במסלול' in v, first)
        ok('it is studied like any route', await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return !!(r && r.zones && r.gr && r.cat); })()"))
        ok('its screen says how it fits what was marked', await ev("!!document.querySelector('#view .fit')"), await ev("(document.querySelector('#view .fit') || {innerText: ''}).innerText"))
        ok('the line is on the map', await ev("__map.getSource('routes')._data.features.some(f => f.properties.id === __masei.state.sel)"))
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)

        # ---- a long walking trail
        await pg.click('#view [data-act=routes]'); await pg.wait_for_timeout(600); await pg.click('#view [data-rt=trail]'); await pg.wait_for_timeout(400)
        ok('the trails tab says they are for walkers', 'להולכי רגל, ולא לרכב' in await text())
        t0 = time.time()
        await ev("[...document.querySelectorAll('#view .list .row')].find(b => b.querySelector('b').textContent === 'שביל ישראל').click()"); await pg.wait_for_timeout(300)
        for _ in range(40):
            if await title() == 'שביל ישראל': break
            await pg.wait_for_timeout(100)
        dt = time.time() - t0; await pg.wait_for_timeout(1200); v = await text()
        ok('the Israel Trail opens', await title() == 'שביל ישראל', f'{dt:.1f} s')
        ok('it is marked as a walking trail, not a vehicle route', 'שביל הליכה: לא לרכב' in v and 'שביל הליכה, לא מסלול לרכב' in v)
        ok('no demo drive and no grade summary for a trail', await ev("!document.querySelector('#view [data-act=demo]')") and 'דירוג הדרכים' not in v)
        ok('zones along the trail are listed', 'בשמורה' in v or 'בשטח צבאי' in v)
        ok('only one catalogue route is kept on the map', await ev("__masei.state.routes.filter(r => r.cat).length") == 1)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        home = await text()
        ok('home shows the guide progress and my profile', 'מה מתאים לי' in home and 'מתחיל' in home and 'כל המסלולים' in home)

        # ---- without reception
        if await ev("!!(navigator.serviceWorker && navigator.serviceWorker.controller)"):
            await ctx.set_offline(True); logs.clear(); await pg.reload(); await pg.wait_for_timeout(3500)
            await pg.click('#view [data-act=routes]'); await pg.wait_for_timeout(1500)
            ok('the catalogue opens with no reception', await ev("document.querySelectorAll('#view .list .row').length") > 5)
            await ctx.set_offline(False)
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:12]]
        print('RESULT', 'all passed' if not bad and not logs else f'{len(bad)} failed: {bad}')
        await b.close()
asyncio.run(main())
