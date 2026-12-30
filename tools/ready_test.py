#!/usr/bin/env python3
"""0.10: "is the phone ready for this route?" on the route screen. usage: python3 -I tools/ready_test.py URL   (a build with the team's routes)"""
import sys, asyncio, json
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
URL = sys.argv[1]
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:600]) if (extra != '' and not cond) else ''), flush=True)
ROWS = "[...document.querySelectorAll('#readyBox .row')].map(r => ({ on: r.querySelector('.ki').classList.contains('on'), t: r.querySelector('b').textContent, sub: r.querySelector('small').textContent, btn: (r.querySelector('button') || {}).textContent || '' }))"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def open_(vw=390, vh=844, **kw):
            ctx = await b.new_context(viewport={'width': vw, 'height': vh}, locale='he-IL', timezone_id='Asia/Jerusalem', **kw); pg = await ctx.new_page(); pg.logs = []
            pg.on('console', lambda m: pg.logs.append(m.type + ': ' + m.text[:200]) if m.type == 'error' and 'GPU stall' not in m.text else None); pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR ' + str(e)[:300]))
            await pg.add_init_script(INIT); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && __masei.state.routes.length', timeout=60000); await pg.wait_for_timeout(2500)
            return ctx, pg
        ctx, pg = await open_(); ev = pg.evaluate
        rid = await ev("__masei.state.routes.find(r => r.bbox[1][1] < 31.3).id"); man = await ev("__masei.state.manifest")
        await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1800)
        rows = await ev(ROWS); need = man['sources'][0]['bytes'] + sum(s['bytes'] for s in man['sources'] if s['id'] in ('r5', 'parks'))
        ok('the route screen asks "is the phone ready for this route?" and answers in three lines', await ev("(document.querySelector('#readyBox h3') || {}).textContent") == 'הטלפון מוכן למסלול הזה?' and len(rows) == 3, rows)
        ok('a fresh browser: the map is not saved, and the button says how much there is to download (the general map and the region of the route)', not rows[0]['on'] and 'עוד לא שמורה' in rows[0]['t'] and rows[0]['btn'] == 'הורדה · ' + ('%.1f' % (need / 1048576) if need < 10485760 else '%.0f' % (need / 1048576)) + ' MB', (rows[0], need))
        ok('it is open in a browser, not from the home screen, and it says how to add it', not rows[1]['on'] and 'מהדפדפן' in rows[1]['t'] and ('מסך הבית' in rows[1]['sub']), rows[1])
        ok('the position was not checked yet, with a button to check it now', not rows[2]['on'] and rows[2]['btn'] == 'בדיקה', rows[2])
        await pg.click('#readyBox [data-act=readymap]'); await pg.wait_for_timeout(400)
        mid = await ev(ROWS)
        await wait_js(pg, "document.querySelector('#readyBox .row .ki').classList.contains('on')", timeout=120000); await pg.wait_for_timeout(600); rows = await ev(ROWS)
        ok('the download shows that it is running, and ends with the map saved', ('מוריד' in mid[0]['sub'] or mid[0]['on']) and rows[0]['on'] and 'שמורה במכשיר' in rows[0]['t'] and rows[0]['btn'] == '', (mid[0], rows[0]))
        packs = await ev("Object.keys(__masei.state.packs).sort()")
        ok('what was saved: the general map, the reserves and the south, and nothing else', packs == ['base', 'parks', 'r5'], packs)
        await pg.wait_for_timeout(2500)
        kept = await ev("(async () => (await (await caches.open('masei-maps-1')).keys()).map(k => k.url.split('/map/')[1].split('?')[0]).sort())()")
        ok('with the region its road network was kept too, for planning without reception', kept == ['base.pmtiles', 'g5.bin', 'parks-260111.pmtiles', 'r5.pmtiles'], kept)
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.state.routes.length', timeout=60000); await pg.wait_for_timeout(2500)
        await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500); rows = await ev(ROWS)
        ok('after a reload the route still shows its map as saved', rows[0]['on'], rows[0])
        two = await ev("(() => { const r = __masei.state.routes.find(r => r.bbox[1][1] > 31.36 && r.bbox[0][1] < 31.35) || __masei.state.routes.find(r => r.bbox[0][1] > 31.4); return r && [r.id, r.bbox[0][1], r.bbox[1][1]]; })()")
        if two:
            await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400); await ev(f"document.querySelector('[data-route=\"{two[0]}\"]').click()"); await pg.wait_for_timeout(1500); rows = await ev(ROWS)
            ok('a route in another region still needs its own map, though the general map is there', not rows[0]['on'] and 'הורדה' in rows[0]['btn'], rows[0])
        ok('no errors', not pg.logs, pg.logs[:3]); await ctx.close()
        # the position allowed, and the app opened from the home screen
        ctx, pg = await open_(permissions=['geolocation'], geolocation={'longitude': 35.0, 'latitude': 30.6}); ev = pg.evaluate
        # a headless browser cannot be "installed": the answer to the one question the app asks about it is set here
        await pg.add_init_script("{ const mm = window.matchMedia.bind(window); window.matchMedia = q => /display-mode:\\s*standalone/.test(q) ? { matches: true, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} } : mm(q); }")
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.state.routes.length', timeout=60000); await pg.wait_for_timeout(2500)
        await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1800); rows = await ev(ROWS)
        ok('opened from the home screen: the line says so', rows[1]['on'] and 'ממסך הבית' in rows[1]['t'], rows[1])
        ok('the position is allowed: the line says so, with no button', rows[2]['on'] and 'מאושר' in rows[2]['t'] and rows[2]['btn'] == '', rows[2])
        await ctx.close()
        ctx, pg = await open_(); ev = pg.evaluate
        await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500)
        await pg.click('#readyBox [data-act=readyloc]'); await pg.wait_for_timeout(2500)
        asked = await ev("[document.querySelector('#btnLocate').classList.contains('on'), document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent, /המיקום חסום/.test(document.querySelector('#view').innerText)]")
        ok('"check" asks the browser for the position (here no one answers, and the app says what it got)', asked[0] or asked[1] != '' or asked[2], asked)
        await ev("(document.querySelector('#view .back')||{click(){}}).click()"); await pg.wait_for_timeout(400); await ev(f"(document.querySelector('[data-route=\"{rid}\"]')||{{click(){{}}}}).click()"); await pg.wait_for_timeout(1200)
        await ctx.grant_permissions(['geolocation']); await ctx.set_geolocation({'longitude': 35.0, 'latitude': 30.6}); await pg.wait_for_timeout(1500); rows = await ev(ROWS)
        ok('once the position is allowed in the browser, the line turns to allowed by itself', rows[2]['on'] and rows[2]['btn'] == '', rows[2]); await ctx.close()
        for vw, vh in ((320, 568), (844, 390)):
            ctx, pg = await open_(vw, vh); ev = pg.evaluate
            await ev(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500)
            f = await ev("(() => { const b = document.querySelector('#readyBox'); b.scrollIntoView({ block: 'center' }); const v = document.querySelector('#view').getBoundingClientRect(); return [[...b.querySelectorAll('.row, button')].every(e => { const r = e.getBoundingClientRect(); return r.left >= v.left - 1 && r.right <= v.right + 1; }), document.scrollingElement.scrollWidth <= innerWidth, [...b.querySelectorAll('button')].every(e => e.getBoundingClientRect().height >= 30)]; })()")
            ok(f'at {vw}x{vh} the three lines and their buttons stay inside the board', f == [True, True, True], f); await ctx.close()
        print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
        await b.close()
asyncio.run(main())
