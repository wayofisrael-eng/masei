# Phone-like checks with touch events, an accessibility audit (axe-core), a random-click run and a memory reading.
import sys, asyncio, json, random, time
from playwright.async_api import async_playwright
AXE = open('build/heb/node_modules/axe-core/axe.min.js', encoding='utf-8').read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-precise-memory-info'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36')
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:300])); pg.on('console', lambda m: errs.append('CONSOLE ' + m.text[:200]) if m.type == 'error' and '404' not in m.text else None)
        cdp = await ctx.new_cdp_session(pg)
        await pg.goto(__import__('os').environ.get('MASEI_URL', 'http://localhost:8765/index.html')); await pg.wait_for_timeout(2500)
        txt = lambda sel: pg.evaluate(f"(document.querySelector({json.dumps(sel)})||{{}}).textContent||''")
        async def touch(kind, x, y): await cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
        async def swipe2(x0, y0, x1, y1, n=12):          # a finger-like drag: many small moves
            await touch('touchStart', x0, y0)
            for i in range(1, n + 1): await pg.wait_for_timeout(16); await touch('touchMove', x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)
            await touch('touchEnd', x1, y1)
        async def swipe(x, y0, y1): await swipe2(x, y0, x, y1)
        # 1. taps
        await pg.tap('#btnAgree'); await pg.wait_for_timeout(800)
        await pg.tap('#q'); await pg.keyboard.type('סהרונים', delay=20); await pg.wait_for_timeout(500)
        await pg.tap('#view .row >> nth=1'); await pg.wait_for_timeout(3500)
        print('1 tap search result ->', await txt('#view h2'), '|', (await txt('.grid .num')).strip())
        # 2. long press on the map (600 ms timer in the app)
        await pg.tap('#qx'); await pg.wait_for_timeout(600)
        await touch('touchStart', 200, 250); await pg.wait_for_timeout(900); await touch('touchEnd', 200, 250); await pg.wait_for_timeout(1200)
        print('2 long press ->', await txt('#view h2'))
        # 2b. a short tap on empty map must not open a point card
        await pg.tap('[data-act=home]') if await pg.query_selector('[data-act=home]') else None; await pg.wait_for_timeout(500)
        await pg.touchscreen.tap(200, 250); await pg.wait_for_timeout(700)
        print('2b short tap ->', await txt('#view h2'))
        # 2c. a drag must not open a point card
        await swipe2(200, 250, 262, 300); await pg.wait_for_timeout(900)
        print('2c drag ->', await txt('#view h2'))
        # 3. sheet swipe by touch
        box = await pg.evaluate("(() => { const r = document.querySelector('#grab').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")
        await swipe(box[0], box[1], box[1] - 170); await pg.wait_for_timeout(700)
        print('3 swipe up ->', await pg.evaluate("document.querySelector('#sheet').className"))
        box = await pg.evaluate("(() => { const r = document.querySelector('#grab').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")
        await swipe(box[0], box[1], box[1] + 200); await pg.wait_for_timeout(700)
        print('3 swipe down ->', await pg.evaluate("document.querySelector('#sheet').className"))
        # 4. tap a point of interest on the map
        print('   before 4:', await txt('#view h2'), '| sheet', await pg.evaluate("document.querySelector('#sheet').className"), '| errs', errs[:3], flush=True)
        await pg.tap('[data-route=adasha]'); await pg.wait_for_timeout(3500)
        print('   after tap on route:', await txt('#view h2'), '| errs', errs[:3], flush=True)
        xy = await pg.evaluate("(async () => { const r = (await (await fetch('routes.json')).json()).find(x => x.id === 'adasha'), a = r.along.find(x => x[1] === 'camp'), p = __map.project([a[3], a[4]]); return [p.x, p.y]; })()")
        await pg.touchscreen.tap(xy[0], xy[1]); await pg.wait_for_timeout(2500)
        print('4 tap POI ->', await txt('#view h2'), '|', (await txt('.chips')).strip()[:60])
        # 5. accessibility audit on four screens
        await pg.add_script_tag(content=AXE)
        async def axe(label):
            r = await pg.evaluate("axe.run(document, { resultTypes: ['violations'] }).then(r => r.violations.map(v => [v.id, v.impact, v.nodes.length, (v.nodes[0].target || []).join(' ')]))")
            print('5 axe', label, '->', len(r), 'violation kinds', r[:8])
        await axe('place card')
        await pg.evaluate("(document.querySelector('[data-act=route]')||document.querySelector('[data-route=adasha]')).click()"); await pg.wait_for_timeout(900); await axe('route page')
        await pg.tap('[data-act=home]'); await pg.wait_for_timeout(600); await axe('home')
        await pg.tap('#q'); await pg.keyboard.type('עין', delay=20); await pg.wait_for_timeout(500); await axe('search results'); await pg.tap('#qx'); await pg.wait_for_timeout(400)
        await pg.evaluate("__masei.flip()"); await pg.wait_for_timeout(2500); await axe('home, other theme')
        # 6. memory after visiting every region
        for lon, lat in [(35.5, 33.0), (35.0, 32.4), (34.9, 31.95), (35.2, 31.6), (34.9, 30.5)]:
            await pg.evaluate(f"void __map.jumpTo({{center:[{lon},{lat}],zoom:12.5}})"); await pg.wait_for_timeout(7000)
        print('6 heap after five regions (MB):', await pg.evaluate("Math.round(performance.memory.usedJSHeapSize/1e6)"), '| tiles loaded:', await pg.evaluate("__map.areTilesLoaded()"))
        # 7. random taps
        random.seed(7); n = 0
        for i in range(90):
            els = await pg.query_selector_all('#view button:visible, #view a.row:visible, #top button:visible, #fabs button:visible')
            els = [e for e in els if (await e.get_attribute('href')) is None and (await e.get_attribute('data-act')) not in ('import', 'record')]
            if not els: break
            e = random.choice(els)
            try: await e.tap(timeout=1500); n += 1
            except Exception: pass
            await pg.wait_for_timeout(220)
            if i % 15 == 14: await pg.touchscreen.tap(random.randint(80, 310), random.randint(120, 330))
        print('7 random taps done:', n, '| last screen:', (await txt('#view h2'))[:40], '| body class:', await pg.evaluate('document.body.className'))
        print('ERRORS', len(errs), errs[:6])
        await b.close()
asyncio.run(main())
