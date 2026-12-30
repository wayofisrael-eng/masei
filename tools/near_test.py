#!/usr/bin/env python3
"""0.13: "closest to you" on the home screen, moving time, the vehicle question and own times per route.
usage: python3 -I tools/near_test.py URL web/app/heritage.json web/app/routes.json"""
import sys, re, json, math, asyncio
from playwright.async_api import async_playwright
URL = sys.argv[1]; H = json.load(open(sys.argv[2], encoding='utf-8'))['places']
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:700]}' if not c else ''), flush=True)
def hav(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1]); return 12742000 * math.asin(math.sqrt(math.sin((p2-p1)/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(math.radians(b[0]-a[0])/2)**2))
async def wait(pg, js, ms=20000):
    for _ in range(ms // 150):
        if await pg.evaluate(js): return True
        await pg.wait_for_timeout(150)
    return False
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def start(pos, perm=True, extra='', w=390, go=True):
            kw = dict(geolocation={'latitude': pos[1], 'longitude': pos[0], 'accuracy': 8}) if pos else {}
            ctx = await b.new_context(viewport={'width': w, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', permissions=['geolocation'] if perm else [], **kw)
            await ctx.add_init_script(INIT + extra); pg = await ctx.new_page(); pg.errs = []; pg.reqs = []
            pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200])); pg.on('request', lambda r: pg.reqs.append(r.url) if not r.url.startswith((URL, 'data:', 'blob:')) else None)
            await pg.goto(URL); await wait(pg, "!!(window.__map && window.__masei && __masei.link)", 60000); return ctx, pg
        P = [34.8019, 30.6105]
        ctx, pg = await start(P); ev = pg.evaluate
        ok('the position was allowed before: the home screen fills by itself', await wait(pg, "document.querySelectorAll('#nearBox .near .row').length >= 2"), await ev("document.querySelector('#nearBox').innerText"))
        rows = await ev("[...document.querySelectorAll('#nearBox .near .row')].map(r => [r.dataset.her || r.dataset.hnear || r.dataset.route, r.querySelector('b').innerText, r.querySelector('.nd b').innerText, r.querySelector('.nd small').innerText])"); print('  ', rows)
        km = [float(re.search(r'[\d.]+', x[2])[0]) / (1000 if "מ'" in x[2] and 'ק' not in x[2] else 1) for x in rows]
        ok('sorted from the closest', km == sorted(km), km)
        near = min((h for h in H if h['c'] > 0 and h['t'] != 'r'), key=lambda h: hav(P, h['p']))
        her = [i for i, r in enumerate(rows) if r[0] == near['id']]
        ok('the place from the Bible is the closest one with an accepted identification, at the right distance', (hav(P, near['p']) > 25000 and not her) or (her and abs(km[her[0]] - hav(P, near['p'])/1000) <= max(.6, km[her[0]]*.05)), (near['id'], hav(P, near['p'])))
        ok('every row says which way', all(re.search('צפונה|דרומה|מזרחה|מערבה', r[3]) for r in rows), rows)
        ok('it is said to be information only; what one comes to do stands above the card', await ev("document.querySelector('#nearBox').innerText.includes('ולא המלצה להגיע') && !!(document.querySelector('#nearBox').compareDocumentPosition(document.querySelector('.actions')) & 2)"))
        ok('sun and moon are still there, below the actions', await ev("!!(document.querySelector('.actions').compareDocumentPosition(document.querySelector('.stats.sky')) & 4)"))
        ok('no dot and no tracking were started, nothing went out', await ev("!document.querySelector('.me') && !__masei.state.pos") and not pg.reqs, pg.reqs)
        await ev("document.querySelector('#nearBox [data-hnear]').click()"); await pg.wait_for_timeout(900)
        nm = [r[1] for r in rows if str(r[0]).isdigit()][0]
        ok('a tap opens the card of that place', nm in await ev("document.querySelector('#view h2').innerText"), nm)
        await ev("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
        ok('back home, the list is there at once', await ev("document.querySelectorAll('#nearBox .near .row').length") == len(rows))
        ok('no errors', not pg.errs, pg.errs); await ctx.close()
        ctx, pg = await start(None, False); await pg.wait_for_timeout(2500)
        ok('the position was never allowed: nobody is asked, there is one button', await pg.evaluate("!!document.querySelector('#nearBox [data-act=nearme]') && !document.querySelector('.near')"))
        await ctx.grant_permissions(['geolocation']); await ctx.set_geolocation({'latitude': 31.777, 'longitude': 34.992}); await pg.click('[data-act=nearme]')
        ok('one tap fills it', await wait(pg, "document.querySelectorAll('.near .row').length >= 3")); await ctx.close()
        ctx, pg = await start([2.35, 48.85]); await pg.wait_for_timeout(2500)
        ok('abroad: nothing is claimed to be close, no error', await pg.evaluate("!document.querySelector('.near')") and not pg.errs, pg.errs); await ctx.close()
        ctx, pg = await start(P, extra="localStorage.removeItem('masei.how');", w=320); await wait(pg, "!!document.querySelector('.near .row')")
        ok('a 320-pixel phone: nothing runs off the side; "start here" appears once', await pg.evaluate("(() => { const v = document.querySelector('#view'); return v.scrollWidth <= v.clientWidth + 1 && document.querySelectorAll('#view [data-act=start]').length === 1 })()")); await ctx.close()
        # ---- moving time and the vehicle
        ctx, pg = await start([34.99, 31.777]); ev = pg.evaluate
        await ev("location.hash = '#r=' + __masei.link.pack('קו קצר', [[34.99,31.777],[34.995,31.777],[35.0,31.777]], '000', 0, 12)"); await wait(pg, "!!document.querySelector('#view [data-act=go]')")
        rid = await ev("__masei.state.sel"); await ev("document.querySelector('#view [data-act=go]').click()"); await wait(pg, "!!(__masei.state.nav && __masei.state.nav.gps)")
        await ev("(() => { const real = Date.now; window.__off = 0; Date.now = () => real() + window.__off; })()")
        async def step(lon, secs):
            await ev(f"window.__off += {secs} * 1000"); await ctx.set_geolocation({'latitude': 31.777, 'longitude': lon, 'accuracy': 8}); await pg.wait_for_timeout(350)
        for k in range(1, 9): await step(34.99 + k * .0005, 60)      # 47 m a minute: a slow climb, eight minutes
        await step(34.99401, 600); await step(34.9945, 60)            # ten minutes standing, then on
        ms = await ev("__masei.state.nav.mv.ms")
        ok('a slow climb counts in full, a ten-minute stop does not', 8*60000 <= ms <= 10*60000, ms / 60000)
        for k in range(10, 20): await step(34.99 + k * .0005, 60)
        await pg.wait_for_timeout(500)
        if await ev("!!__masei.state.nav"): await ev("document.querySelector('[data-act=stop]').click()")
        await wait(pg, "!!document.querySelector('#vehBox')"); t = await ev("document.querySelector('#view').innerText")
        ok('the summary shows time on the move, time with stops, and asks which vehicle', 'שעות בתנועה' in t and 'עם העצירות' in t and 'באיזה רכב נסעתם?' in t and await ev("document.querySelectorAll('[data-tveh]').length === 3 && !document.querySelector('[data-tveh].on')"), t[:400])
        tr = json.loads(await ev("localStorage.getItem('masei.trips')"))[0]; ok('kept: moving minutes, the part of the route that was driven, no vehicle yet', 16 <= tr['mov'] <= 21 and tr['min'] >= tr['mov'] + 8 and tr['cov'] >= .95 and tr['veh'] == '', tr)
        await ev("document.querySelector('[data-tveh=\"4\"]').click()"); tr = json.loads(await ev("localStorage.getItem('masei.trips')"))[0]
        ok('one tap keeps the vehicle', tr['veh'] == '4' and await ev("document.querySelector('[data-tveh=\"4\"]').getAttribute('aria-pressed')") == 'true', tr)
        await ev("window.__sh = null; navigator.share = d => { window.__sh = d; return Promise.resolve() }; document.querySelector('[data-act=tripshare]').click()"); sh = await ev("window.__sh.text")
        ok('the shared text says the moving time and the vehicle', 'שעות בתנועה, עם הילוך כוח' in sh, sh)
        await ev(f"document.querySelector('#view [data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(900); t = await ev("document.querySelector('#view').innerText")
        ok('the route screen now tells how long it took in this vehicle', re.search(r'הנסיעות שלכם במסלול הזה: 0:\d\d שעות בתנועה, עם הילוך כוח \(נסיעה אחת\)', t), t[-900:])
        await ev("(() => { const a = JSON.parse(localStorage.getItem('masei.trips')), x = a[0]; a.push({ ...x, id: 'b', t0: x.t0 - 9e7, min: 90, mov: 60 }, { ...x, id: 'c', t0: x.t0 - 8e7, cov: .4, mov: 5 }, { ...x, id: 'd', t0: x.t0 - 7e7, veh: '<img src=x>', mov: 'abc', cov: 9 }); localStorage.setItem('masei.trips', JSON.stringify(a)); __masei.redrawCur() })()"); t = await ev("document.querySelector('#view').innerText")
        ok('two whole drives give a range; half a drive and a broken record are left out', re.search(r'בין 0:\d\d ל-1:00 שעות בתנועה, עם הילוך כוח \(2 נסיעות\)', t) and '0:05' not in t and not await ev("!!document.querySelector('#view img[src=x]')"), t[-900:])
        ok('no errors, nothing went out', not pg.errs and not pg.reqs, (pg.errs, pg.reqs)); await ctx.close(); await b.close()
    print('RESULT: ' + ('all passed' if not bad else f'{len(bad)} FAILED: ' + '; '.join(bad))); sys.exit(bool(bad))
asyncio.run(main())
