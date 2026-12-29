#!/usr/bin/env python3
"""Weather along a route and heights for a route that has none (0.12), and the first-visit drive.
The weather service is played by this script: nothing here reaches the real one.
usage: python3 -I tools/wx_test.py URL_WITH_ROUTES URL_WITHOUT_ROUTES
"""
import sys, re, json, math, asyncio, datetime, urllib.parse
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright
URL, URL0 = sys.argv[1], sys.argv[2]
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');"
ARGS = ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:700]) if (extra != '' and not cond) else ''), flush=True)

TODAY = datetime.datetime.now(ZoneInfo('Asia/Jerusalem')).date()
DAYS = [(TODAY + datetime.timedelta(days=k)).isoformat() for k in (-1, 0, 1, 2)]
PTS = [  # yesterday, today, tomorrow, the day after: three points of the route
    dict(hi=[18, 19, 17, 16], lo=[9, 10, 8, 7], mm=[2.5, 0, 6.4, 0.1], pop=[None, 5, 80, 10], wind=[20, 22, 35, 18], gust=[30, 35, 62, 28]),
    dict(hi=[20, 21, 18, 15], lo=[7, 8, 9, 6], mm=[0, 0, 3.1, 0], pop=[None, 10, 70, 5], wind=[25, 28, 30, 15], gust=[40, 45, 55, 20]),
    dict(hi=[17, 18, 16, 14], lo=[8, 9, 7, 5], mm=[1.0, 0.1, 0, 0], pop=[None, 0, 20, 0], wind=[15, 31, 20, 10], gust=[20, 49, 40, 15]),
]
def daily(p, days=DAYS):
    return {'time': days, 'temperature_2m_max': p['hi'], 'temperature_2m_min': p['lo'], 'precipitation_sum': p['mm'], 'precipitation_probability_max': p['pop'], 'wind_speed_10m_max': p['wind'], 'wind_gusts_10m_max': p['gust']}
def height(k, n):   # what the model "measures" at sample k of n
    return round(300 + 180 * math.sin(k / max(1, n - 1) * math.pi * 2.5) + 40 * math.sin(k * 0.9))
def climb(h):
    asc = desc = 0; ref = h[0]
    for v in h:
        if v - ref >= 5: asc += v - ref; ref = v
        elif ref - v >= 5: desc += ref - v; ref = v
    return asc, desc

class Service:
    def __init__(self): self.mode = 'ok'; self.calls = []; self.seen = 0
    async def handle(self, route):
        u = route.request.url; self.calls.append(u); q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        if self.mode == 'abort': return await route.abort()
        if self.mode == '500': return await route.fulfill(status=500, body='no')
        if '/v1/forecast' in u:
            if self.mode == 'shape': return await route.fulfill(status=200, content_type='application/json', body='{"hello":1}')
            if self.mode == 'hostile':
                d = daily(PTS[0], ['<img src=x onerror="window.__x=1">'] * 4)
                return await route.fulfill(status=200, content_type='application/json', body=json.dumps([{'daily': d}] * 3))
            if self.mode == 'strings':
                d = daily(dict(hi=['<b>1</b>'] * 4, lo=['x'] * 4, mm=['<i>'] * 4, pop=['1'] * 4, wind=[None] * 4, gust=['9'] * 4))
                return await route.fulfill(status=200, content_type='application/json', body=json.dumps([{'daily': d}] * 3))
            return await route.fulfill(status=200, content_type='application/json', body=json.dumps([{'latitude': 0, 'daily': daily(p)} for p in PTS]))
        if '/v1/elevation' in u:
            n = len(q['latitude'][0].split(','))
            if self.mode == 'ele500': return await route.fulfill(status=500, body='no')
            if self.mode == 'elebad': return await route.fulfill(status=200, content_type='application/json', body=json.dumps({'elevation': [99999] * n}))
            total = self.total_n; e = [height(self.seen + k, total) for k in range(n)]; self.seen += n
            return await route.fulfill(status=200, content_type='application/json', body=json.dumps({'elevation': e}))
        await route.fulfill(status=404, body='')
    def of(self, part): return [c for c in self.calls if part in c]

async def ready(pg):
    for _ in range(300):
        if await pg.evaluate("!!(window.__map && window.__masei && __masei.link)"): break
        await pg.wait_for_timeout(200)
    await pg.wait_for_timeout(1200)
async def wait_js(pg, js, ms=15000):
    for _ in range(ms // 150):
        if await pg.evaluate(js): return True
        await pg.wait_for_timeout(150)
    return False
async def open_route(pg, rid):
    await pg.evaluate("id => { location.hash = '#t=' + id }", rid)
    return await wait_js(pg, "__masei.state.sel === %s && !!document.querySelector('#wxBox')" % json.dumps(rid))
async def box(pg): return re.sub(r'\s+', ' ', await pg.evaluate("document.querySelector('#wxBox').innerText"))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
        kw = dict(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation={'latitude': 31.777, 'longitude': 34.992, 'accuracy': 8}, permissions=['geolocation'])
        ctx = await b.new_context(**kw); await ctx.add_init_script(INIT)
        svc = Service(); await ctx.route('https://api.open-meteo.com/**', svc.handle)
        other = []; ctx.on('request', lambda r: other.append(r.url) if not r.url.startswith(URL) and 'api.open-meteo.com' not in r.url and not r.url.startswith(('data:', 'blob:')) else None)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await ready(pg)
        csp = await pg.evaluate("document.querySelector('meta[http-equiv=Content-Security-Policy]').content")
        hosts = sorted(set(re.findall(r'https?://[^\s;]+', csp)))
        ok('the page may reach three outside addresses only: the weather service, and the server and files of the nonprofit', hosts == ['https://2aej9317wf.execute-api.il-central-1.amazonaws.com', 'https://api.open-meteo.com', 'https://masei-media-223271593035.s3.il-central-1.amazonaws.com'], hosts)

        # ---- a route of the nonprofit, with its own heights
        rid = await pg.evaluate("(__masei.state.routes.find(r => !r.mine && !r.cat && r.asc != null) || {}).id")
        ok('a route with heights of its own exists in this build', bool(rid), rid)
        await open_route(pg, rid)
        t = await box(pg)
        ok('before anything is asked: the box says what would be sent, and to whom', 'Open-Meteo' in t and 'שלוש נקודות מהמסלול, מעוגלות ל-100 מטר' in t and 'בלי שם ובלי מזהה' in t and 'הצגת התחזית' in t, t)
        ok('and nothing was sent', svc.calls == [], svc.calls)
        ok('the flood line is there from the start, with a way to the official warnings', 'מסעי לא חוזה שיטפונות' in t and await pg.evaluate("(() => { const a = document.querySelector('#wxBox a[href=\"https://ims.gov.il/\"]'); return !!a && a.target === '_blank' && /noopener/.test(a.rel) })()"), t)
        st0 = await pg.evaluate("document.querySelector('#statBox').innerText")
        await pg.evaluate("document.querySelector('#sheet').className = 'full'"); await pg.wait_for_timeout(400)
        await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(200)
        await pg.click('#wxBox [data-act=wxget]')
        ok('one tap brings three days', await wait_js(pg, "document.querySelectorAll('#wxBox .wxd').length === 3"))
        fc = svc.of('/v1/forecast'); q = urllib.parse.parse_qs(urllib.parse.urlparse(fc[0]).query) if fc else {}
        ok('one request for the forecast, none for heights (the route has its own)', len(fc) == 1 and not svc.of('/v1/elevation'), svc.calls)
        lat = (q.get('latitude') or [''])[0].split(','); lon = (q.get('longitude') or [''])[0].split(',')
        ends = await pg.evaluate("id => { const r = __masei.state.routes.find(x => x.id === id); return [r.flat[0], r.flat[r.flat.length - 1]] }", rid)
        ok('three points, rounded to three decimals: the start, the middle and the end of the route', len(lat) == 3 and len(lon) == 3 and all(re.fullmatch(r'-?\d+\.\d{3}', x) for x in lat + lon)
           and abs(float(lat[0]) - ends[0][1]) < 0.0006 and abs(float(lon[0]) - ends[0][0]) < 0.0006 and abs(float(lat[2]) - ends[1][1]) < 0.0006 and abs(float(lon[2]) - ends[1][0]) < 0.0006, (lat, lon, ends))
        ok('the request carries only the points and what to return: no name, no id, no key', sorted(q) == ['daily', 'forecast_days', 'latitude', 'longitude', 'past_days', 'timezone'] and q['past_days'] == ['1'] and q['forecast_days'] == ['3'], sorted(q))
        hdr = await pg.evaluate("document.querySelector('#wxBox h3').innerText")
        cards = await pg.evaluate("[...document.querySelectorAll('#wxBox .wxd')].map(e => [e.querySelector('b').innerText, e.querySelector('.t').innerText, [...e.querySelectorAll('small')].map(s => s.innerText), e.classList.contains('wet')])")
        wd = (TODAY + datetime.timedelta(days=2))
        heb = ['יום שני', 'יום שלישי', 'יום רביעי', 'יום חמישי', 'יום שישי', 'יום שבת', 'יום ראשון'][wd.weekday()]
        ok('the days are named: today, tomorrow, and the weekday after', [c[0] for c in cards] == ['היום', 'מחר', heb], [c[0] for c in cards])
        ok('each day shows the lowest low and the highest high of the three points', [c[1] for c in cards] == ['8°–21°', '7°–18°', '5°–16°'], [c[1] for c in cards])
        ok('rain: the largest amount of the three points with the chance; under 0.2 mm reads "no rain"', cards[0][2] == ['בלי גשם', 'רוח עד 31 קמ"ש'] and cards[1][2][:2] == ['גשם עד 6.4 מ"מ', 'סיכוי 80%'] and cards[2][2][0] == 'בלי גשם' and [c[3] for c in cards] == [False, True, False], cards)
        ok('wind: the strongest of the three points; gusts are named only from 50 km/h', cards[1][2][2:] == ['רוח עד 35 קמ"ש', 'משבים עד 62'] and cards[2][2] == ['בלי גשם', 'רוח עד 18 קמ"ש'], cards)
        t = await box(pg)
        ok('the rainy day is named in words, and so is yesterday\'s rain', 'גשם בתחזית: מחר.' in t and 'אתמול ירדו שם עד 2.5 מ"מ' in t, t)
        ok('the source and its licence are on the screen, with the time of the forecast', 'Open-Meteo (CC BY 4.0)' in t and re.search(r'עודכן ב-\d{1,2}:\d{2}', hdr) and 'רענון התחזית' in t, (hdr, t))
        ok('the numbers of a route with its own heights did not change, and no model note was added', await pg.evaluate("document.querySelector('#statBox').innerText") == st0 and not await pg.locator('#statBox .dem').count())
        kept = json.loads(await pg.evaluate("localStorage.getItem('masei.wx')") or '{}')
        ok('kept on the device: the forecast of this route, and that the driver asked once', rid in kept and len(kept[rid]['days']) == 4 and await pg.evaluate("localStorage.getItem('masei.wx.ok')") == '1', list(kept))

        # ---- a route with no heights: three taps sent as a link
        await pg.evaluate("localStorage.removeItem('masei.wx.ok')")
        wp = [[34.9900, 31.7700], [35.0100, 31.7800], [35.0300, 31.7650], [35.0600, 31.7900]]
        await pg.evaluate("wp => { location.hash = '#r=' + __masei.link.pack('בדיקת גבהים', wp, [0, 0, 0], 0) }", wp)
        ok('the linked route opened', await wait_js(pg, "(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return !!r && r.name === 'בדיקת גבהים' && !!document.querySelector('#wxBox') })()"))
        lid = await pg.evaluate("__masei.state.sel")
        info = await pg.evaluate("id => { const r = __masei.state.routes.find(x => x.id === id); return [r.asc, r.cum[r.cum.length - 1], r.prof.length] }", lid)
        t = await box(pg); tiles0 = await pg.evaluate("[...document.querySelectorAll('#statBox .num')].map(e => e.innerText)")
        ok('a route without heights: dashes, no profile, and the box says that points along the line would be sent', info[0] is None and tiles0[1:] == ['–', '–', '–'] and not await pg.locator('#statBox .profile').count() and 'וגבהים לפרופיל של המסלול' in t and 'נקודות לאורך המסלול' in t, (info, tiles0, t))
        n_exp = max(12, min(300, math.ceil(info[1] / 150) + 1)); svc.total_n = n_exp; svc.seen = 0; svc.calls.clear()
        await pg.wait_for_timeout(600)
        ok('with the consent taken back nothing is sent by itself', svc.calls == [], svc.calls)
        await pg.evaluate("document.querySelector('#sheet').className = 'full'"); await pg.wait_for_timeout(400)
        await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(250)
        y0 = await pg.evaluate("document.querySelector('#wxBox').getBoundingClientRect().top")
        await pg.click('#wxBox [data-act=wxget]')
        ok('the profile is drawn when the heights arrive', await wait_js(pg, "!!document.querySelector('#statBox .profile') && document.querySelectorAll('#wxBox .wxd').length === 3"))
        y1 = await pg.evaluate("document.querySelector('#wxBox').getBoundingClientRect().top")
        ok('and what the driver was reading stayed where it was on the screen', abs(y1 - y0) <= 2, (y0, y1))
        el = svc.of('/v1/elevation'); sizes = [len(urllib.parse.parse_qs(urllib.parse.urlparse(u).query)['latitude'][0].split(',')) for u in el]
        ok('heights were asked for every 150 metres or so, at most a hundred points a request', sum(sizes) == n_exp and all(s <= 100 for s in sizes) and len(el) == math.ceil(n_exp / 100) and len(svc.of('/v1/forecast')) == 1, (n_exp, sizes))
        h = [height(k, n_exp) for k in range(n_exp)]; asc, desc = climb(h)
        tiles = await pg.evaluate("[...document.querySelectorAll('#statBox .num')].map(e => e.innerText)")
        ok('climb, descent and the highest point are counted from those heights', tiles[1:] == [str(round(asc)), str(round(desc)), str(max(h))], (tiles, asc, desc, max(h)))
        ok('the screen says that these heights come from a model and are approximate', 'מודל גובה פתוח של 90 מטר' in await pg.evaluate("document.querySelector('#statBox .dem').innerText"))
        ok('the profile answers a finger: the note under it changes', await pg.evaluate("(() => { const s = document.querySelector('#statBox .profile'), r = s.getBoundingClientRect(); const o = document.querySelector('#profOut').innerText; s.dispatchEvent(new PointerEvent('pointerdown', { clientX: r.left + r.width / 2, clientY: r.top + 10, bubbles: true, pointerId: 1 })); s.dispatchEvent(new PointerEvent('pointermove', { clientX: r.left + r.width / 2, clientY: r.top + 10, bubbles: true, pointerId: 1 })); return document.querySelector('#profOut').innerText !== o })()"))
        ke = json.loads(await pg.evaluate("localStorage.getItem('masei.ele')") or '{}')
        ok('the heights are kept on the device with the route', lid in ke and ke[lid]['h'] == h, list(ke))
        ya = await pg.evaluate("[document.querySelector('#view').scrollTop, document.querySelector('#sheet').className]")
        await pg.evaluate("__masei.redrawCur()"); await pg.wait_for_timeout(300)
        yb = await pg.evaluate("[document.querySelector('#view').scrollTop, document.querySelector('#sheet').className]")
        ok('when the same route is drawn again, the screen stays where the driver was reading', ya[0] > 100 and abs(ya[0] - yb[0]) <= 2 and ya[1] == yb[1] == 'full', (ya, yb))

        # ---- the same phone later, with no reception
        svc.calls.clear(); await pg.reload(); await ready(pg)
        await ctx.set_offline(True)
        await pg.evaluate("id => { const b = [...document.querySelectorAll('[data-route]')].find(e => e.dataset.route === id); if (b) b.click(); else location.hash = '#x' }", lid)
        await wait_js(pg, "__masei.state.sel === %s && !!document.querySelector('#wxBox')" % json.dumps(lid), 6000)
        if not await pg.locator('#wxBox').count():
            await pg.evaluate("document.querySelector('[data-act=routes]').click()"); await pg.wait_for_timeout(600)
            await pg.evaluate("id => { const b = [...document.querySelectorAll('[data-route]')].find(e => e.dataset.route === id); if (b) b.click() }", lid)
            await wait_js(pg, "!!document.querySelector('#wxBox')", 6000)
        tiles2 = await pg.evaluate("[...document.querySelectorAll('#statBox .num')].map(e => e.innerText)")
        ok('after closing and opening, with no reception: the profile and the numbers are there from the device', tiles2 == tiles and await pg.locator('#statBox .profile').count() == 1 and await pg.locator('#wxBox .wxd').count() == 3, tiles2)
        await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').click()"); await pg.wait_for_timeout(500)
        t = await box(pg)
        ok('a tap with no reception says so, keeps the kept forecast, and sends nothing', 'אין קליטה עכשיו. מוצגת התחזית האחרונה שנשמרה במכשיר.' in t and await pg.locator('#wxBox .wxd').count() == 3 and svc.calls == [], (t, svc.calls))
        await ctx.set_offline(False)

        # ---- when the service fails
        others = await pg.evaluate("__masei.state.routes.filter(r => !r.mine && !r.cat).map(r => r.id)")
        r2, r3, r4 = [x for x in others if x != rid][:3]
        await pg.evaluate("localStorage.removeItem('masei.wx.ok')")
        for mode, rr in (('500', r2), ('abort', r2), ('shape', r2), ('hostile', r2)):
            svc.mode = mode; await open_route(pg, rr); await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').click()")
            got = await wait_js(pg, "/לא הצלחתי להביא תחזית עכשיו/.test(document.querySelector('#wxBox').innerText) && !document.querySelector('#wxBox [data-act=wxget]').disabled", 16000)
            ok('the service answers badly (%s): one plain sentence, the button works again, nothing is drawn' % mode, got and not await pg.locator('#wxBox .wxd').count() and not await pg.locator('#wxBox img').count(), await box(pg))
        ok('nothing from a hostile answer ran in the page', await pg.evaluate("window.__x === undefined"))
        svc.mode = 'strings'; await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').click()")
        await wait_js(pg, "document.querySelectorAll('#wxBox .wxd').length === 3")
        cards = await pg.evaluate("[...document.querySelectorAll('#wxBox .wxd')].map(e => e.innerText.replace(/\\s+/g, ' '))")
        ok('values that are not numbers are shown as missing, never as text from outside', all('–°–' in c and 'גשם: אין נתון' in c and 'רוח עד – קמ"ש' in c and '<' not in c for c in cards) and not await pg.locator('#wxBox .wxd b b, #wxBox .wxd i').count(), cards)
        # heights fail, forecast arrives
        svc.mode = 'ele500'; svc.calls.clear(); await pg.evaluate("localStorage.removeItem('masei.wx.ok')")
        await pg.evaluate("wp => { location.hash = '#r=' + __masei.link.pack('בלי גבהים', wp, [0, 0], 0) }", [[34.95, 31.70], [34.97, 31.71], [34.99, 31.70]])
        await wait_js(pg, "(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return !!r && r.name === 'בלי גבהים' && !!document.querySelector('#wxBox') })()")
        await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').click()")
        got = await wait_js(pg, "/הגבהים לפרופיל לא הגיעו/.test(document.querySelector('#wxBox').innerText)")
        ok('the forecast arrives and the heights do not: the days are shown, and the screen says what is missing', got and await pg.locator('#wxBox .wxd').count() == 3 and not await pg.locator('#statBox .profile').count(), await box(pg))
        svc.mode = 'elebad'; await wait_js(pg, "!document.querySelector('#wxBox [data-act=wxget]').disabled"); await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').click()"); await pg.wait_for_timeout(1500)
        ok('a height that cannot be in this country is refused, and nothing is kept from it', not await pg.locator('#statBox .profile').count() and await pg.evaluate("(() => { const k = JSON.parse(localStorage.getItem('masei.ele') || '{}'); return !k[__masei.state.sel] })()"), await box(pg))

        # ---- kept fresh by itself, but never in a loop
        svc.mode = 'ok'; svc.calls.clear()
        ok('the consent is on again after a tap', await pg.evaluate("localStorage.getItem('masei.wx.ok')") == '1')
        await open_route(pg, r3)
        ok('once the driver asked for a forecast, a route that has none gets one by itself', await wait_js(pg, "document.querySelectorAll('#wxBox .wxd').length === 3") and len(svc.of('/v1/forecast')) == 1, svc.calls)
        await open_route(pg, rid); await pg.wait_for_timeout(500); await open_route(pg, r3); await pg.wait_for_timeout(700)
        ok('a fresh forecast is not asked for again', len(svc.of('/v1/forecast')) == 1, svc.calls)
        svc.mode = '500'; svc.calls.clear(); await open_route(pg, r4); await pg.wait_for_timeout(1200)
        n1 = len(svc.calls); t = await box(pg)
        await open_route(pg, rid); await pg.wait_for_timeout(300); await open_route(pg, r4); await pg.wait_for_timeout(900)
        ok('when the quiet refresh fails, the screen stays calm and the app does not hammer the service', n1 == 1 and len(svc.calls) == 1 and 'לא הצלחתי' not in t and 'הצגת התחזית' in t, (n1, len(svc.calls), t))
        # a forecast from two days ago
        svc.mode = 'ok'; svc.calls.clear()
        old = [(TODAY + datetime.timedelta(days=k)).isoformat() for k in (-4, -3, -2, -1)]
        await pg.evaluate("([id, days]) => { const r = __masei.state.routes.find(x => x.id === id), w = JSON.parse(localStorage.getItem('masei.wx') || '{}'); w[id] = { t: Date.now() - 2 * 864e5, sig: r.flat.length + ':' + Math.round(r.cum[r.cum.length - 1]), days: days.map(d => ({ d, hi: 20, lo: 10, mm: 0, pop: 0, wind: 10, gust: 20 })) }; localStorage.setItem('masei.wx', JSON.stringify(w)); localStorage.removeItem('masei.wx.ok') }", [r2, old])
        await pg.reload(); await ready(pg); await open_route(pg, r2)
        t = await box(pg)
        ok('a kept forecast that no longer covers today is not shown as a forecast', 'התחזית השמורה כבר לא מכסה את היום' in t and not await pg.locator('#wxBox .wxd').count() and svc.calls == [], t)
        # a narrow phone
        await pg.evaluate("localStorage.setItem('masei.wx.ok', '1')"); await pg.set_viewport_size({'width': 320, 'height': 640}); await pg.reload(); await ready(pg); await open_route(pg, rid)
        await wait_js(pg, "document.querySelectorAll('#wxBox .wxd').length === 3")
        ok('on a 320-pixel phone the three days fit, nothing runs off the side', await pg.evaluate("(() => { const v = document.querySelector('#view'); return v.scrollWidth <= v.clientWidth + 1 && [...document.querySelectorAll('#wxBox .wxd')].every(e => e.scrollWidth <= e.clientWidth + 1) })()"))
        ok('no request went anywhere but the app itself and the weather service', other == [], other[:4])
        ok('no error was thrown in the page through all of this', errs == [], errs[:3])
        await ctx.close()

        # ---- the first visit: a drive before seven steps
        ctx = await b.new_context(**kw); await ctx.add_init_script("localStorage.setItem('masei.terms','2');")
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await ready(pg)
        how = await pg.evaluate("(() => { const h = document.querySelector('#view .how'); return h ? [h.innerText.replace(/\\s+/g, ' '), [...h.querySelectorAll('button')].map(b => [b.dataset.act, b.className])] : null })()")
        ok('a first visit is offered a half-minute drive first, and the seven steps second', bool(how) and 'חצי דקה של נסיעת הדגמה' in how[0] and how[1] == [['firstdrive', 'cta'], ['start', 'btn2'], ['howok', 'btn2']], how)
        ok('the home screen does not use the word "מומלץ"', 'מומלץ' not in await pg.evaluate("document.querySelector('#view').innerText"))
        await pg.click('#view [data-act=firstdrive]')
        ok('one tap starts a demonstration drive on a route of the nonprofit', await wait_js(pg, "!!__masei.state.nav && !__masei.state.nav.gps && !__masei.state.nav.r.mine && !document.querySelector('#navTop').hidden"))
        name = await pg.evaluate("__masei.state.nav.r.name"); await pg.wait_for_timeout(2500)
        s1 = await pg.evaluate("__masei.state.nav.s")
        ok('and the vehicle moves along it', s1 > 50, (name, s1))
        ok('the first drive begins where the route has a real road under it, not on a stretch that the file is missing', await pg.evaluate("(() => { const n = __masei.state.nav, r = n.r; let i = 0; while (r.gapSeg[i]) i++; return n.s >= r.cum[i] - 1 })()"))
        await pg.evaluate("(document.querySelector('[data-act=stop], [data-act=navstop], #navStop') || {click(){}}).click()"); await pg.wait_for_timeout(1500)
        stopped = await pg.evaluate("!__masei.state.nav")
        if not stopped: print('  (stop button not found by this script; names: %s)' % await pg.evaluate("[...document.querySelectorAll('#view button, .navbar button')].map(b => b.dataset.act || b.id).join(',')"))
        ok('"stop" returns to the route that was driven', stopped and await pg.evaluate("[...document.querySelectorAll('#view h2, #view .rsub')].map(e => e.innerText).join(': ')") == name, name)
        await pg.evaluate("document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(600)
        how2 = await pg.evaluate("(() => { const h = document.querySelector('#view .how'); return h ? [h.innerText.replace(/\\s+/g, ' '), [...h.querySelectorAll('button')].map(b => [b.dataset.act, b.className])] : null })()")
        ok('after the drive the box moves on to the next step, with one main button', bool(how2) and 'ממשיכים מאיפה שעצרתם' in how2[0] and how2[1] == [['start', 'cta'], ['howok', 'btn2']], how2)
        ok('no error was thrown in the page on the first visit', errs == [], errs[:3])
        await ctx.close()
        ctx = await b.new_context(**kw); await ctx.add_init_script("localStorage.setItem('masei.terms','2');")
        pg = await ctx.new_page(); await pg.goto(URL0); await ready(pg)
        how = await pg.evaluate("(() => { const h = document.querySelector('#view .how'); return h ? [...h.querySelectorAll('button')].map(b => [b.dataset.act, b.className]) : null })()")
        ok('with no routes to drive, the box offers the seven steps as before', how == [['start', 'cta'], ['howok', 'btn2']], how)
        await b.close()
    print('\nRESULT: ' + ('all passed' if not bad else '%d FAILED: %s' % (len(bad), '; '.join(bad))))
    sys.exit(1 if bad else 0)
asyncio.run(main())
