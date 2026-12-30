"""0.20: two lines for vehicles, one for walkers, in the colour of the marking.  trail_test.py URL [picdir]"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; PIC = sys.argv[2] if len(sys.argv) > 2 else None; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:500]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', geolocation={'longitude': 34.9, 'latitude': 31.5}, permissions=['geolocation']); g = await c.new_page()
        g.on('pageerror', lambda e: errs.append(str(e))); g.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'ERR_' not in m.text and '403' not in m.text else None)
        await g.add_init_script("localStorage.setItem('masei.terms','2'); localStorage.setItem('masei.how','1'); localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true}); if (!localStorage.getItem('masei.theme')) localStorage.setItem('masei.theme','\"day\"')"); await g.goto(URL); ev = g.evaluate
        async def up():
            for _ in range(80):
                if await ev("!!(window.__masei && window.__map && __map.isStyleLoaded())"): break
                await g.wait_for_timeout(500)
            await g.wait_for_timeout(2500)
        async def at(x, y, z):
            await ev("([x, y, z]) => __map.jumpTo({ center: [x, y], zoom: z, pitch: 0 })", [x, y, z])
            for _ in range(40):
                await g.wait_for_timeout(300)
                if await ev("__map.areTilesLoaded()"): break
            await g.wait_for_timeout(500)
        Q = "re => __map.queryRenderedFeatures({ layers: __map.getStyle().layers.map(l => l.id).filter(i => new RegExp(re).test(i)) }).map(f => [f.layer.id.split('@')[0], f.properties.kind, f.properties.g, f.properties.mk || ''])"
        await up(); await at(35.171, 30.913, 13.2)
        f = await ev(Q, '^rd-track-m2'); ok('a marked vehicle track is two lines in the colour of its marking', any(x[3] == 'blue' for x in f) and any(x[3] == 'red' for x in f) and all(x[1] == 'track' for x in f), f[:6])
        ok('they are truly two lines', await ev("__map.getStyle().layers.filter(l => /^rd-track-(2|m2)d?@/.test(l.id)).every(l => l.paint['line-gap-width'])"))
        ok('broken when a 4X4 is needed or nothing is known, full for any vehicle', all((x[2] in (1, 2)) != x[0].endswith('d') for x in f), f[:6])
        f = await ev(Q, '^mk@'); ok('a marked footpath is one line', len(f) > 0 and all(x[1] == 'path' for x in f) and await ev("__map.getStyle().layers.filter(l => /^mk@/.test(l.id)).every(l => !l.paint['line-gap-width'])"), f[:4])
        ok('the painted sign and the number of the grade are drawn', len(await ev(Q, '^mk-sign@')) > 0 and len(await ev(Q, '^rd-gnum@')) > 0)
        await at(35.0, 31.76, 13); ok('a good dirt road: full lines', any(not x[0].endswith('d') for x in await ev(Q, '^rd-track-(2|m2)')))
        await at(35.171, 30.913, 11); ok('from afar: one line, not two', not await ev(Q, '^rd-track-(2|m2)') and len(await ev(Q, '^rd-track-g')) > 0)
        await at(35.171, 30.913, 13.2)
        async def tap(kind):
            q = await ev("k => { const L = __map.getStyle().layers.map(l => l.id), near = (p, re) => __map.queryRenderedFeatures([[p.x - 13, p.y - 13], [p.x + 13, p.y + 13]], { layers: L.filter(i => re.test(i)) }).length; for (const f of __map.queryRenderedFeatures({ layers: L.filter(i => (k === 'path' ? /^mk@/ : /^rd-track-m2/).test(i)) })) for (const l of f.geometry.type === 'LineString' ? [f.geometry.coordinates] : f.geometry.coordinates) for (const c of l) { const p = __map.project(c); if (p.x > 60 && p.x < 300 && p.y > 100 && p.y < Math.min(380, document.querySelector('#sheet').getBoundingClientRect().top - 60) && !near(p, /^(poi|place|area|her|rt-hit|reports)/) && (k !== 'path' || !near(p, /^rd-track/))) return [p.x, p.y]; } return null; }", kind)
            if not q: return 'no free spot'
            await g.mouse.click(*q); await g.wait_for_timeout(2500); return await g.inner_text('#view')
        t = await tap('path'); ok('a touch on a footpath says: on foot, not for a vehicle, and its colour', 'להולכי רגל, לא לרכב' in t and 'סימון שבילים' in t, t[:300]); (await g.screenshot(path=PIC + '/tr1.png')) if PIC else None
        await ev("document.querySelector('#view .back') && document.querySelector('#view .back').click()"); await g.wait_for_timeout(500)
        await ev("location.hash = '#p=30.9086,35.1705'"); await g.wait_for_timeout(500)
        # ---- switches
        await g.click('#btnLayers'); await g.wait_for_timeout(500); await g.click('#view [data-opt=hike]'); await g.wait_for_timeout(1200); ok('footpaths off: only ways for vehicles stay, with their colours', not await ev("__map.getStyle().layers.some(l => /^mk@/.test(l.id))") and await ev("__map.getStyle().layers.some(l => /^rd-track-m2@/.test(l.id))")); await g.click('#view [data-opt=hike]')
        await g.click('#view [data-act=legend]'); await g.wait_for_timeout(400); t = await g.inner_text('#view'); ok('the legend explains it', all(w in t for w in ('שני קווים מלאים', 'שני קווים מקווקווים', 'קו אחד מקווקו', 'צבע הסימון שעל הסלעים'))); await ev("[...document.querySelectorAll('#view h3')].find(h => /לרכב או ברגל/.test(h.textContent)).scrollIntoView()"); await g.wait_for_timeout(300); (await g.screenshot(path=PIC + '/tr2.png')) if PIC else None
        # ---- the named road, and a drive on it
        await ev("location.hash = ''"); await g.goto(URL); await up(); await g.fill('#q', 'ציר המצלעות'); await g.wait_for_timeout(1800); await g.locator('#view button.row', has_text='ציר המצלעות').first.click(); await g.wait_for_timeout(4000); t = await g.inner_text('#view')
        ok('the road’s own screen says which marking to look for', 'הסימון שמחפשים בשטח' in t and 'כחול' in t, t[:300])
        q = await ev("(() => { const r = __masei.state.routes.find(r => r.id === __masei.state.sel), n = r.flat.length; return [r.flat[Math.floor(n * .3)], r.flat[Math.floor(n * .3) + 1]]; })()")
        await c.set_geolocation({'longitude': q[0][0], 'latitude': q[0][1]}); await g.wait_for_timeout(600); await g.click('#view [data-act=go]'); await g.wait_for_timeout(5000)
        for k in range(6): await c.set_geolocation({'longitude': q[k % 2][0], 'latitude': q[k % 2][1]}); await g.wait_for_timeout(2700)
        ok('in the drive: the marking that the vehicle follows, by its sign and its name', not await ev("document.querySelector('#navMk').hidden") and 'כחול' in await g.inner_text('#navMk'), await ev("[document.querySelector('#navMk').hidden, document.querySelector('#navMk').textContent]")); (await g.screenshot(path=PIC + '/tr3.png')) if PIC else None
        ok('it covers nothing', await ev("(() => { const a = document.querySelector('#navMk').getBoundingClientRect(); return a.left >= 0 && a.right <= innerWidth && [...document.querySelectorAll('.navacts button,#navFabs button,#btnPin,#navTop')].every(e => { const b = e.getBoundingClientRect(); return !b.width || b.right <= a.left || b.left >= a.right || b.bottom <= a.top || b.top >= a.bottom; }); })()"))
        ok('no errors on the page', not errs, errs[:4]); await b.close()
    print('FAILED ' + str(len(bad)) if bad else 'ALL PASSED')
asyncio.run(main())
