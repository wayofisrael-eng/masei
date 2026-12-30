"""0.19: while driving: cards for what is near, points on the map, the list of steps, remarks.  along_test.py URL [picdir]"""
import asyncio, sys, json, datetime as dt
from playwright.async_api import async_playwright
URL = sys.argv[1]; PIC = sys.argv[2] if len(sys.argv) > 2 else None; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:600]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def drive(rid, w=390, h=844, theme='day', opts='', frac=0.0):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', geolocation={'longitude': 34.9, 'latitude': 31.5}, permissions=['geolocation'])
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); await g.add_init_script("localStorage.setItem('masei.terms','2'); localStorage.setItem('masei.how','1'); localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true}); localStorage.setItem('masei.theme','\"%s\"');%s" % (theme, opts))
            await g.goto(URL + '#t=' + rid)
            for _ in range(80):
                if await g.evaluate("!!(window.__masei && window.__map && document.querySelector('#view [data-act=go]'))"): break
                await g.wait_for_timeout(500)
            await g.wait_for_timeout(1500); q = await g.evaluate("([id, f]) => { const r = __masei.state.routes.find(r => r.id === id), s = r.cum[r.cum.length - 1] * f; let i = 0; while (r.cum[i + 1] <= s) i++; return r.flat[i]; }", [rid, frac])
            await c.set_geolocation({'longitude': q[0], 'latitude': q[1]}); await g.wait_for_timeout(700); await g.click('#view [data-act=go]')
            for _ in range(60):
                if await g.evaluate("!!(__masei.state.nav && __masei.state.nav.way && __masei.state.nav.way.length)"): break
                await g.wait_for_timeout(400)
            return c, g
        shot = lambda g, n: g.screenshot(path=f'{PIC}/{n}.png') if PIC else asyncio.sleep(0)
        async def at(c, g, s, wait=1300):                  # the vehicle, at a distance along the route
            q = await g.evaluate("s => { const r = __masei.state.nav.r; let i = 0; while (i < r.cum.length - 2 && r.cum[i + 1] < s) i++; const f = (s - r.cum[i]) / ((r.cum[i + 1] - r.cum[i]) || 1), a = r.flat[i], b = r.flat[i + 1]; return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; }", s)
            await c.set_geolocation({'longitude': q[0], 'latitude': q[1]}); await g.wait_for_timeout(wait)
        for rid in ('adasha', 'yair-plutit', 'mahlav', 'mashura-ramon-akev', 'eshtaol-einkarem'):
            c, g = await drive(rid); w = await g.evaluate("__masei.state.nav.way.map(o => [o.t, o.k || '', o.n || '', Math.round(o.s), o.side || '', o.g || 0, o.i && o.i.d ? 1 : 0])"); print(rid, len(w), [x[:6] for x in w[:40]]); await c.close()
        c, g = await drive('eshtaol-einkarem'); ev = g.evaluate; await g.wait_for_timeout(8500)
        pts = await ev("__masei.state.nav.way.filter(o => o.t === 'poi').map(o => [o.s, o.n])"); ok('points beside the route are known', len(pts) >= 4, pts)
        far = next(x for x in pts if x[0] > 5000 and x[1]); await at(c, g, far[0] - 230); card = None
        for k in range(16):
            await at(c, g, far[0] - 230 + k * 12, 1100)
            if not await ev("document.querySelector('#navCard').hidden"): card = await g.inner_text('#navCard'); break
        ok('a card comes up a little before a point: how far, which side, what', card and 'בעוד' in card and ('מימין' in card or 'משמאל' in card or 'על הדרך' in card) and far[1] in card, card); await shot(g, 'way1')
        ok('the card hides no button of the drive, and not the instruction', await ev("(() => { const c = document.querySelector('#navCard').getBoundingClientRect(), n = document.querySelector('#navTop').getBoundingClientRect(), f = document.querySelector('#navFabs').getBoundingClientRect(); return c.top >= n.bottom - 1 && c.bottom < f.top && c.left >= 0 && c.right <= innerWidth; })()"))
        await g.click('#navCard .tb'); await g.wait_for_timeout(300); ok('a touch opens the whole text and it stays', await ev("document.querySelector('#navCard').classList.contains('open')")); await g.wait_for_timeout(11000); ok('it does not go by itself once opened', not await ev("document.querySelector('#navCard').hidden")); await g.click('#navCard .tx'); ok('closed by its button', await ev("document.querySelector('#navCard').hidden"))
        ok('the points are drawn on the map in the drive', await ev("(async () => { __map.jumpTo({ center: __masei.state.nav.wayF[0].geometry.coordinates, zoom: 14, pitch: 0 }); await new Promise(r => setTimeout(r, 1500)); return __map.queryRenderedFeatures({ layers: ['way'] }).length; })()") > 0); await at(c, g, far[0] - 100)
        # ---- the list of steps
        await g.click('#navTop'); await g.wait_for_timeout(700); t = await g.inner_text('#view'); ok('a touch on the instruction opens all the steps ahead', 'הצעדים הבאים' in t and 'פנייה' in t and 'סוף המסלול' in t, t[:300]); await shot(g, 'way2')
        d = await ev("[...document.querySelectorAll('[data-sd]')].map(e => +e.dataset.sd)"); ok('in order, all ahead', d == sorted(d) and len(d) > 5); k0 = await ev("document.querySelector('[data-sd]').textContent"); await at(c, g, far[0] - 40); ok('the distances run while the list is open', await ev("document.querySelector('[data-sd]').textContent") != k0, k0)
        ok('nothing wider than the screen', await ev("[...document.querySelectorAll('#view *')].every(e => { const r = e.getBoundingClientRect(); return !r.width || (r.left > -1 && r.right < innerWidth + 1); })"))
        await g.click('#view [data-act=stepk][data-k=see]'); await g.wait_for_timeout(300); ok('without the turns: only what there is to see and to mind', 'פנייה' not in await g.inner_text('#view .steplist')); await g.click('#view [data-act=stepk][data-k=all]')
        await g.locator('#view [data-act=stepgo]').nth(3).click(); await g.wait_for_timeout(1500); ok('a step is shown on the map, with a button back to the vehicle', await ev("__masei.state.nav.free && !document.querySelector('#navCtr').hidden") and await ev("(() => { const s = +0; return __map.getZoom() > 15; })()")); await shot(g, 'way3'); await g.click('#navCtr'); await g.wait_for_timeout(1300); ok('and back', await ev("!__masei.state.nav.free"))
        for _ in range(3):
            if await ev("!!__masei.state.nav"): await g.click('[data-act=stop]'); await g.wait_for_timeout(500)
        ok('after the drive nothing of it stays', await ev("document.querySelector('#navCard').hidden && !document.body.classList.contains('tip')")); await c.close()
        # ---- what matters for driving comes first; and it can be switched off
        c, g = await drive('mahlav', theme='night'); ev = g.evaluate; await g.wait_for_timeout(8000); hz = await ev("__masei.state.nav.way.filter(o => o.t !== 'poi' && o.t !== 'grade' && o.s > 500).map(o => [o.t, o.s])"); ok('fords, steep places and zones are known', len(hz) > 0, hz)
        if hz:
            await at(c, g, hz[0][1] - 300); card = ''
            for k in range(14):
                await at(c, g, hz[0][1] - 300 + k * 10, 1100)
                if not await ev("document.querySelector('#navCard').hidden"): card = await g.inner_text('#navCard'); break
            ok('and said before they come', bool(card), hz[:3]); await shot(g, 'way4'); print('   ', card.replace('\n', ' | '))
        await c.close()
        c, g = await drive('eshtaol-einkarem', opts="localStorage.setItem('masei.opts', JSON.stringify({ wayPts: false }));"); await g.wait_for_timeout(8000); await at(c, g, far[0] - 200); await at(c, g, far[0] - 150); await at(c, g, far[0] - 120); ok('switched off in the settings: no card', await g.evaluate("document.querySelector('#navCard').hidden")); await c.close()
        c, g = await drive('eshtaol-einkarem', 844, 390); await g.wait_for_timeout(8000); await at(c, g, far[0] - 230)
        for k in range(16):
            await at(c, g, far[0] - 230 + k * 12, 1100)
            if not await g.evaluate("document.querySelector('#navCard').hidden"): break
        await shot(g, 'way5'); ok('on its side: the card is on the screen, under the instruction', await g.evaluate("(() => { const c = document.querySelector('#navCard').getBoundingClientRect(), n = document.querySelector('#navTop').getBoundingClientRect(); return c.width > 0 && c.top >= n.bottom - 1 && c.bottom <= innerHeight; })()"), await g.evaluate("(() => { const q = s => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); return [s, e.hidden, r.left, r.top, r.width, r.height]; }; return JSON.stringify([q('#navCard'), q('#navTop'), q('#toast'), __masei.state.nav.s, __masei.state.nav.waySaid.size]); })()")); await c.close()
        ok('no errors on the page', not errs, errs[:4]); await b.close()
    print('FAILED ' + str(len(bad)) if bad else 'ALL PASSED')
asyncio.run(main())
