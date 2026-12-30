# Shabbat and festivals: when the app rests and when it opens again, checked against a Hebrew calendar and a sun calculation that are apart from the app,
# and what the user sees: the rest screen, the emergency board, a drive that is not cut.
# usage: python3 tools/rest_test.py URL
import sys, asyncio, json, math, datetime as dt
import ephem
from convertdate import hebrew
from zoneinfo import ZoneInfo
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
URL = sys.argv[1]; IL = ZoneInfo('Asia/Jerusalem'); UTC = dt.timezone.utc
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
REF = [[35.57, 33.28], [35.69, 32.99], [34.99, 32.79], [35.22, 31.78], [34.78, 32.08], [34.79, 31.25], [35.39, 31.46], [34.80, 30.61], [35.16, 30.17], [34.95, 29.56]]
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:520]) if (extra != '' and not cond) else ''), flush=True)
YT = {(7, 1), (7, 2), (7, 10), (7, 15), (7, 22), (1, 15), (1, 21), (3, 6)}
def is_rest(d):                                                    # a civil date in Israel
    h = hebrew.from_gregorian(d.year, d.month, d.day)
    return d.weekday() == 5 or (h[1], h[2]) in YT
def sun(d, lon, lat, deg):                                         # when the sun's centre goes down through `deg` on that date, UTC
    o = ephem.Observer(); o.lon, o.lat, o.elevation, o.pressure, o.horizon = str(lon), str(lat), 0, 0, str(deg)
    o.date = dt.datetime(d.year, d.month, d.day, 9, 0)             # about noon in Israel
    return o.next_setting(ephem.Sun(), use_center=True).datetime().replace(tzinfo=UTC)
first = lambda d: min(sun(d, p[0], p[1], -0.833) for p in REF) - dt.timedelta(minutes=40)
last = lambda d: max(sun(d, p[0], p[1], -8.5) for p in REF)
ms = lambda t: int(t.timestamp() * 1000)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type == 'error' and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script(INIT); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && !!__masei.rest && !!__masei.restNext', timeout=60000); await pg.wait_for_timeout(2500)
        ev = pg.evaluate
        ok('today, an ordinary day, the app is open: no rest screen', await ev("document.querySelector('#rest').hidden && !document.body.classList.contains('rest')"))
        if 'ui' not in sys.argv:
            # ---- three years, every day at noon: rest or not, against a Hebrew calendar apart from the app
            days = [dt.date(2027, 1, 1) + dt.timedelta(days=i) for i in range(365 * 3 + 1)]
            noon = [ms(dt.datetime(d.year, d.month, d.day, 12, 0, tzinfo=IL)) for d in days]
            got = await ev("ts => ts.map(t => __masei.rest(t))", noon)
            wrong = [(str(d), is_rest(d), g) for d, g in zip(days, got) if is_rest(d) != (g is not None)]
            n_rest = sum(1 for d in days if is_rest(d)); n_yt = sum(1 for d in days if is_rest(d) and d.weekday() != 5)
            ok(f'2027 to 2029, each of {len(days)} days at noon: resting on {n_rest} days (every Shabbat, and {n_yt} festival days on a weekday), open on all the others', not wrong, wrong[:5])
            mid = [ms(dt.datetime(d.year, d.month, d.day, 10, 0, tzinfo=IL)) for d in days if d.weekday() not in (4, 5) and not is_rest(d) and not is_rest(d + dt.timedelta(days=1))]
            got2 = await ev("ts => ts.filter(t => __masei.rest(t)).length", mid)
            ok(f'and on the morning of {len(mid)} ordinary weekdays it is never closed by mistake', got2 == 0, got2)
            # ---- the minute it starts and the minute it ends, against a sun calculation apart from the app
            periods = []; i = 0
            while i < len(days):
                if is_rest(days[i]):
                    j = i
                    while j + 1 < len(days) and is_rest(days[j + 1]): j += 1
                    periods.append((days[i], days[j])); i = j + 1
                else: i += 1
            periods = [x for x in periods if x[0] > days[0] and x[1] < days[-1]]
            worst, fails = 0, []
            for a, z in periods:
                s, e = first(a - dt.timedelta(days=1)), last(z)
                r = await ev("ts => ts.map(t => __masei.rest(t))", [ms(s) - 150000, ms(s) + 150000, ms(e) - 150000, ms(e) + 150000])
                good = r[0] is None and r[1] is not None and r[2] is not None and r[3] is None
                if r[1] is not None: worst = max(worst, abs(r[1][0] - ms(e)) / 1000)
                if not good or (r[1] is not None and abs(r[1][0] - ms(e)) > 90000): fails.append((str(a), str(z), [x is not None for x in r], r[1] and round((r[1][0] - ms(e)) / 1000)))
            many = sum(1 for a, z in periods if a != z)
            ok(f'{len(periods)} rests ({many} of them longer than a day): each starts 40 minutes before the earliest sunset in the country and ends at the latest nightfall, within a minute and a half of the separate calculation', not fails, fails[:4])
            print(f'NOTE the largest gap between the app and the separate sun calculation, at the end of a rest: {worst:.0f} seconds')
            two = [x for x in periods if (x[1] - x[0]).days >= 1]
            print('NOTE rests longer than a day: ' + ', '.join(f'{a} to {z}' for a, z in two[:8]))
            # ---- the notice ahead of a rest (0.9.1): from 30 hours before it, with the same start and end
            nf = []
            for a, z in periods:
                s, e = first(a - dt.timedelta(days=1)), last(z)
                r = await ev("ts => ts.map(t => __masei.restNext(t))", [ms(s) - int(30.5 * 3600e3), ms(s) - int(29.5 * 3600e3), ms(s) - 150000, ms(s) + 150000])
                good = r[0] is None and r[3] is None and all(x is not None and abs(x[0] - ms(s)) <= 90000 and abs(x[1] - ms(e)) <= 90000 for x in r[1:3])
                if not good: nf.append((str(a), str(z), r))
            ok(f'the notice ahead of each of the {len(periods)} rests: none 30.5 hours before; from 29.5 hours before until it starts it names the start and the end of the separate calculation; none once it has started', not nf, nf[:3])
        await ctx.close()

        # ---- what the user sees. Friday 1.1.2027
        async def at(when, vw=390, vh=844, init=INIT):
            ctx = await b.new_context(viewport={'width': vw, 'height': vh}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx.new_page(); pg.logs = []
            pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR: ' + str(e)[:300])); pg.on('console', lambda m: pg.logs.append(m.text[:200]) if m.type == 'error' and 'GPU stall' not in m.text else None)
            await pg.add_init_script(init); await pg.clock.install(time=when); await pg.goto(URL)
            await wait_js(pg, 'window.__map && window.__masei && !!__masei.rest', timeout=60000); await pg.clock.run_for(3000); await pg.wait_for_timeout(1500)
            return ctx, pg
        st = "(() => ({ open: document.querySelector('#rest').hidden, cls: document.body.classList.contains('rest'), t: document.querySelector('#restT').textContent, p: document.querySelector('#restP').textContent, par: document.querySelector('#restPar').textContent, view: document.querySelector('#view').innerText.slice(0, 80).replace(/\\n/g, ' | '), q: getComputedStyle(document.querySelector('.search')).visibility }))()"
        fri = dt.date(2027, 1, 1); s_exp, e_exp = first(fri), last(fri + dt.timedelta(days=1))
        ctx, pg = await at(dt.datetime(2027, 1, 1, 13, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('Friday at 13:00: open, and the home screen shows the Shabbat hours', a['open'] and not a['cls'] and await pg.evaluate("!!document.querySelector('.skyline.shab')"), a)
        NOTE = "(document.querySelector('.restnote') || {}).textContent || ''"
        note = await pg.evaluate(NOTE); starts = {(s_exp.astimezone(IL) + dt.timedelta(seconds=k)).strftime('%H:%M') for k in (-5, 0, 5)}
        hm_end = (e_exp.astimezone(IL) + dt.timedelta(seconds=59)).strftime('%H:%M')
        ok('and it says ahead of time that the app rests: from today at the hour worked out here, until tomorrow at the hour it opens, and that a drive is not cut', 'מסעי נחה בשבת:' in note and any('מהיום ב-' + x in note for x in starts) and 'עד מחר ב-' + hm_end in note and 'לא נקטעת' in note, (note, starts, hm_end))
        fit = await pg.evaluate("(() => { const n = document.querySelector('.restnote').getBoundingClientRect(), v = document.querySelector('#view').getBoundingClientRect(); return [n.left >= v.left - 1 && n.right <= v.right + 1, document.scrollingElement.scrollWidth <= innerWidth] })()")
        ok('the notice fits the board, with no sideways scroll', fit == [True, True], fit)
        await ctx.close()
        ctx, pg = await at(dt.datetime(2026, 12, 31, 12, 0, tzinfo=IL)); note = await pg.evaluate(NOTE)
        ok('Thursday at noon: the notice is already there, from tomorrow until Shabbat day', 'מסעי נחה בשבת:' in note and any('ממחר ב-' + x in note for x in starts) and 'עד יום שבת ב-' + hm_end in note, note); await ctx.close()
        ctx, pg = await at(dt.datetime(2026, 12, 31, 8, 0, tzinfo=IL))
        ok('Thursday at 08:00, more than 30 hours ahead: no notice yet', not await pg.evaluate("!!document.querySelector('.restnote')")); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 1, 3, 12, 0, tzinfo=IL))
        ok('Sunday: no notice', not await pg.evaluate("!!document.querySelector('.restnote')") and await pg.evaluate("document.querySelector('#rest').hidden")); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 4, 21, 12, 0, tzinfo=IL)); note = await pg.evaluate(NOTE)
        ok('the eve of Pesach (Wednesday 21.4.2027): the notice names the festival, from today until tomorrow', 'מסעי נחה בחג:' in note and 'מהיום ב-' in note and 'עד מחר ב-' in note, note); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 6, 10, 12, 0, tzinfo=IL)); note = await pg.evaluate(NOTE)
        ok('the eve of a Shavuot that falls on Friday (Thursday 10.6.2027): one notice for the festival and Shabbat together, until Shabbat day', 'מסעי נחה בשבת ובחג:' in note and 'מהיום ב-' in note and 'עד יום שבת ב-' in note, note); await ctx.close()
        ctx, pg = await at(s_exp.astimezone(IL) + dt.timedelta(minutes=4)); a = await pg.evaluate(st)
        hm = (e_exp.astimezone(IL) + dt.timedelta(seconds=59)).strftime('%H:%M')
        ok('four minutes into the rest: the Shabbat screen, saying why and that it opens tomorrow at the hour worked out here', (not a['open']) and a['cls'] and a['t'] == 'שבת שלום' and 'נחה בשבת' in a['p'] and 'מחר בשעה ' + hm in a['p'], (a, hm))
        ok('with the name of the portion of that Shabbat', a['par'] == 'פרשת שמות', a['par'])
        ok('the search is hidden behind it', a['q'] == 'hidden', a['q'])
        box = await pg.evaluate("(() => { const b = document.querySelector('#btnEmg').getBoundingClientRect(), c = document.querySelector('#rest .card').getBoundingClientRect(); return [Math.round(b.height), b.bottom <= innerHeight, c.width <= innerWidth, [...document.querySelectorAll('#rest a[href^=\"tel:\"]')].map(a => a.getAttribute('href'))]; })()")
        ok('the screen has an emergency door at least 44 px high, and the numbers 100 and 101 to call', box[0] >= 44 and box[1] and box[2] and box[3] == ['tel:100', 'tel:101'], box)
        await pg.click('#btnEmg'); await pg.wait_for_timeout(600); a = await pg.evaluate(st)
        ok('the emergency door: the map stays, with a board that says what works and when the rest opens', a['open'] and a['cls'] and 'מצב חירום' in a['view'] and 'המפה והמיקום פועלים' in a['view'], a)
        v = await pg.evaluate("document.querySelector('#view').innerText")
        ok('the board says the nonprofit is not active on Shabbat, that a request waits for the end of Shabbat, and to call 100 in danger', 'לא פעילה בשבת' in v and 'בצאת השבת' in v and '100' in v, v[:200])
        await pg.evaluate("document.querySelector('[data-act=\"rescue\"]').click()"); await pg.wait_for_timeout(600)
        r = await pg.evaluate("[document.querySelector('#view h2').textContent, !!document.querySelector('#view a[href^=\"tel:100\"]'), !!document.querySelector('#rSend')]")
        ok('from it the rescue screen opens, with the emergency numbers and the message to Liri', r == ['חילוץ', True, True], r)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        ok('and "back" from the rescue screen returns to the emergency board, not to the home screen', 'מצב חירום' in await pg.evaluate("document.querySelector('#view').innerText.slice(0, 30)"))
        c0 = await pg.evaluate("__map.getCenter().toArray()"); await pg.mouse.click(190, 250); await pg.wait_for_timeout(700)
        ok('a tap on the map opens nothing', 'מצב חירום' in await pg.evaluate("document.querySelector('#view').innerText.slice(0, 30)"))
        await pg.evaluate("__map.jumpTo({center: [35.2, 31.5], zoom: 12})"); await pg.wait_for_timeout(1500)
        ok('the map itself can still be moved and drawn', await pg.evaluate("__map.queryRenderedFeatures().length") > 50)
        await pg.evaluate("document.querySelector('[data-act=\"restback\"]').click()"); await pg.wait_for_timeout(500); a = await pg.evaluate(st)
        ok('"back to the Shabbat screen" shows it again', not a['open'], a)
        await pg.go_back(); await pg.wait_for_timeout(500)
        ok('no errors', not pg.logs, pg.logs[:3]); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 1, 2, 11, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('Shabbat morning: the rest screen, opening "today" at that hour', (not a['open']) and 'היום בשעה ' + hm in a['p'], (a, hm)); await ctx.close()
        ctx, pg = await at(e_exp.astimezone(IL) - dt.timedelta(minutes=3)); a = await pg.evaluate(st)
        await pg.clock.fast_forward(6 * 60000); await pg.wait_for_timeout(900); z = await pg.evaluate(st)
        ok('three minutes before the end it rests; left open, it opens by itself when Shabbat ends, with the home screen', (not a['open']) and z['open'] and not z['cls'] and 'מה סביבנו' in await pg.evaluate("document.querySelector('#view').innerText"), (a, z)); await ctx.close()
        # a drive that is already going on is not cut
        ctx, pg = await at(s_exp.astimezone(IL) - dt.timedelta(minutes=5))
        if await pg.evaluate("__masei.state.routes.length"):
            rid = await pg.evaluate("__masei.state.routes[0].id")
            await pg.evaluate(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.clock.run_for(1500); await pg.wait_for_timeout(700)
            await pg.evaluate("document.querySelector('[data-act=\"demo\"]').click()"); await pg.clock.run_for(3000); await pg.wait_for_timeout(500)
            await pg.clock.fast_forward(8 * 60000); await pg.wait_for_timeout(900); a = await pg.evaluate(st)
            drive = await pg.evaluate("[!!__masei.state.nav, !!document.querySelector('#view [data-act=stop]')]")
            ok('a drive that began before the rest goes on through its start: no screen over it', a['open'] and drive == [True, True], (a, drive))
            await pg.evaluate("document.querySelector('[data-act=\"stop\"]').click()"); await pg.clock.run_for(2500); await pg.wait_for_timeout(700); z = await pg.evaluate(st)
            ok('and when the drive is ended, the Shabbat screen comes', not z['open'], z)
        await ctx.close()
        # a festival, and a festival next to Shabbat
        ctx, pg = await at(dt.datetime(2027, 4, 22, 11, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('the first day of Pesach (Thursday 22.4.2027): the rest screen greets the festival and opens that evening', (not a['open']) and a['t'] == 'חג שמח' and 'נחה בחג' in a['p'] and 'היום בשעה' in a['p'] and a['par'] == '', a); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 4, 23, 11, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('the day after, of the intermediate days: open', a['open'] and not a['cls'], a); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 6, 11, 11, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('Shavuot on a Friday (11.6.2027): one rest through Shabbat, opening tomorrow night', (not a['open']) and 'מחר בשעה' in a['p'] and 'נחה בשבת' in a['p'], a)
        ok('and on that Friday the screen greets the festival, not Shabbat, says "on Shabbat and the festival", and shows no weekly portion', a['t'] not in ('', 'שבת שלום') and 'נחה בשבת ובחג' in a['p'] and a['par'] == '', a); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 6, 12, 11, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('the Shabbat after it (12.6.2027): "Shabbat shalom", with the portion, opening today', (not a['open']) and a['t'] == 'שבת שלום' and 'היום בשעה' in a['p'] and a['par'].startswith('פרשת '), a); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 10, 2, 11, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('Rosh Hashana on Shabbat and Sunday (2 and 3.10.2027): one rest of two days', (not a['open']) and 'מחר בשעה' in a['p'], a)
        await pg.click('#btnEmg'); await pg.wait_for_timeout(600); v = await pg.evaluate("document.querySelector('#view').innerText")
        ok('its emergency board says a request waits for the end of the festival, which is when this rest ends', 'בצאת החג' in v and 'בצאת השבת' not in v, v[:260]); await ctx.close()
        ctx, pg = await at(dt.datetime(2027, 10, 3, 11, 0, tzinfo=IL)); a = await pg.evaluate(st)
        ok('its second day, a Sunday: the screen greets the festival and opens today', (not a['open']) and a['t'] not in ('', 'שבת שלום') and 'נחה בחג' in a['p'] and 'היום בשעה' in a['p'], a); await ctx.close()
        # a browser that cannot tell the Hebrew date: Shabbat still rests, and nothing breaks
        broken = INIT + "{ const F = Intl.DateTimeFormat; Intl.DateTimeFormat = function (l, o) { if (String(l).includes('hebrew')) throw new RangeError('no hebrew calendar'); return new F(l, o); }; Intl.DateTimeFormat.prototype = F.prototype; Intl.DateTimeFormat.supportedLocalesOf = F.supportedLocalesOf; }"
        ctx, pg = await at(dt.datetime(2027, 1, 2, 11, 0, tzinfo=IL), init=broken); a = await pg.evaluate(st)
        ctx2, pg2 = await at(dt.datetime(2027, 4, 22, 11, 0, tzinfo=IL), init=broken); a2 = await pg2.evaluate(st)
        ok('a browser with no Hebrew calendar: Shabbat still rests, a festival is not known and the app stays open, and no error', (not a['open']) and a2['open'] and not pg.logs and not pg2.logs, (a, a2, pg.logs[:2], pg2.logs[:2]))
        await ctx.close(); await ctx2.close()
        # the smallest and the lying phone
        for vw, vh in ((320, 568), (640, 360)):
            ctx, pg = await at(dt.datetime(2027, 1, 2, 11, 0, tzinfo=IL), vw, vh)
            f = await pg.evaluate("(() => { const b = document.querySelector('#btnEmg'); b.scrollIntoView({block: 'center'}); const r = b.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return [r.top >= 0 && r.bottom <= innerHeight, t === b, document.scrollingElement.scrollWidth <= innerWidth + 1]; })()")
            ok(f'the rest screen at {vw}x{vh}: the emergency door can be reached and pressed', f == [True, True, True], f); await ctx.close()
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:8]]
        if logs: bad.append('console')
        print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
        await b.close()
asyncio.run(main())
