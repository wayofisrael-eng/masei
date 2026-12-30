import asyncio, sys, json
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
AXE = open('/home/claude/navapp/build/heb/node_modules/axe-core/axe.min.js', encoding='utf-8').read()
URL = sys.argv[1]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width': 390, 'height': 844})
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','0');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});")
        await pg.goto(URL); await pg.wait_for_timeout(3500)
        total = 0
        async def audit(name):
            nonlocal total
            await pg.evaluate(AXE)
            res = await pg.evaluate("axe.run(document, {resultTypes: ['violations']}).then(r => r.violations.map(v => ({id: v.id, impact: v.impact, n: v.nodes.length, first: v.nodes[0].html.slice(0, 140), why: (v.nodes[0].any[0] || v.nodes[0].all[0] || v.nodes[0].none[0] || {}).message})))")
            total += len(res)
            print(f'{name}: {len(res)} violations' + ''.join(f'\n    {v["id"]} ({v["impact"]}, {v["n"]}): {v["first"]} | {v.get("why")}' for v in res), flush=True)
        for theme in ('day', 'night'):
            if theme == 'night': await pg.evaluate("__masei.flip()"); await pg.wait_for_timeout(900)
            await audit(f'[{theme}] home')
            await pg.click('#btnLayers'); await pg.wait_for_timeout(500); await audit(f'[{theme}] settings'); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
            await pg.click('#view [data-act=climbs]'); await pg.wait_for_timeout(1500); await audit(f'[{theme}] climbs'); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
            await pg.click('#view [data-act=herlist]'); await pg.wait_for_timeout(1200); await audit(f'[{theme}] places from the Bible, the list')
            await pg.click('#view [data-her]'); await pg.wait_for_timeout(1800); await audit(f'[{theme}] a place from the Bible, with its verse'); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
            await pg.click('#view [data-act=around]'); await pg.wait_for_timeout(1500); await audit(f'[{theme}] what is around us'); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
            await pg.click('#view [data-act=prayer]'); await pg.wait_for_timeout(900); await pg.click('#view [data-nusach]'); await pg.wait_for_timeout(300); await audit(f'[{theme}] prayer'); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
            await pg.click('#view [data-act=howto]'); await pg.wait_for_timeout(400); await audit(f'[{theme}] how-to'); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
            await pg.click('#view [data-act=newpt]'); await pg.wait_for_timeout(900); await audit(f'[{theme}] point form')
            await pg.fill('#ptName', 'בדיקה'); await pg.click('#view [data-act=ptsave]'); await pg.wait_for_timeout(500); await audit(f'[{theme}] saved point card')
            await pg.click('#view [data-act=ptdel]'); await pg.wait_for_timeout(150); await pg.click('#view [data-act=ptdel]'); await pg.wait_for_timeout(500)
            await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(500); await pg.mouse.click(200, 250); await pg.wait_for_timeout(300); await pg.mouse.click(260, 320); await pg.wait_for_timeout(300); await audit(f'[{theme}] planner bar')
            await pg.click('#view [data-act=plandone]'); await pg.wait_for_timeout(300); await audit(f'[{theme}] plan save form')
            await pg.click('#view [data-act=planback]'); await pg.wait_for_timeout(200); await pg.click('#view [data-act=planexit]'); await pg.wait_for_timeout(150)
            if await pg.locator('#view [data-act=planexit]').count(): await pg.click('#view [data-act=planexit]'); await pg.wait_for_timeout(300)
            await pg.click('#view [data-act=record]'); await pg.wait_for_timeout(400); await audit(f'[{theme}] recording explainer'); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300)
            # the beginner's guide, "what suits me", and the routes from the open map
            await pg.click('#view [data-act=start]'); await pg.wait_for_timeout(500); await audit(f'[{theme}] beginner guide')
            await pg.click('#view .step[data-act=me]'); await pg.wait_for_timeout(500)
            if theme == 'day':
                for sel in ('exp:2', 'veh:4', 'len:45', 'likes:view'):
                    await pg.click(f'#view [data-me="{sel}"]'); await pg.wait_for_timeout(150)
            await audit(f'[{theme}] what suits me')
            if not await pg.evaluate("document.querySelector('#view [data-act=mesave]').disabled"):
                await pg.click('#view [data-act=mesave]'); await pg.wait_for_timeout(1800)
            title = lambda: pg.evaluate("(document.querySelector('#view h2') || {textContent: ''}).textContent")
            for _ in range(3):
                if await title() == 'כל המסלולים': break
                if await pg.locator('#view .back').count(): await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
                if await pg.locator('#view [data-act=routes]').count(): await pg.click('#view [data-act=routes]'); await pg.wait_for_timeout(1500)
            await audit(f'[{theme}] all routes, filtered')
            await pg.click('#view [data-rt=road]'); await pg.wait_for_timeout(500); await pg.click('#view .list .row'); await pg.wait_for_timeout(1800); await audit(f'[{theme}] route from the open map')
            await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500); await pg.click('#view [data-act=routes]'); await pg.wait_for_timeout(900)
            await pg.click('#view [data-rt=trail]'); await pg.wait_for_timeout(500); await audit(f'[{theme}] walking trails tab')
            await pg.evaluate("[...document.querySelectorAll('#view .list .row')].find(b => b.querySelector('b').textContent === 'שביל ישראל').click()"); await pg.wait_for_timeout(2800); await audit(f'[{theme}] walking trail')
            await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(600); await audit(f'[{theme}] home with a profile')
            if await pg.locator('#view [data-route]').count():
                await pg.click('#view [data-route]'); await pg.wait_for_timeout(1200); await audit(f'[{theme}] route with grades')
                await pg.click('#view [data-act=rtpt]'); await pg.wait_for_timeout(600); await audit(f'[{theme}] choose a place for a route point'); await pg.click('#view [data-act=pickx]'); await pg.wait_for_timeout(700)
                await pg.click('#view [data-act=demo]'); await pg.wait_for_timeout(2500); await audit(f'[{theme}] demo drive with ride strip'); await pg.click('#view [data-act=stop]'); await pg.wait_for_timeout(600)
                await pg.evaluate("document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(400)
        # the Shabbat screen and the emergency board, on a Shabbat morning
        import datetime as dt
        from zoneinfo import ZoneInfo
        for theme in ('day', 'night'):
            ctx2 = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx2.new_page()
            await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.themePref', JSON.stringify('" + theme + "'));")
            await pg.clock.install(time=dt.datetime(2027, 1, 2, 11, 0, tzinfo=ZoneInfo('Asia/Jerusalem'))); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && !!__masei.rest', timeout=60000); await pg.clock.run_for(3000); await pg.wait_for_timeout(1500)
            await audit(f'[{theme}] the Shabbat screen')
            await pg.click('#btnEmg'); await pg.wait_for_timeout(600); await audit(f'[{theme}] the emergency board')
            await ctx2.close()
            # the home screen on a Friday at noon: the Shabbat hours, and the notice that the app is about to rest (0.9.1)
            ctx2 = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx2.new_page()
            await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.themePref', JSON.stringify('" + theme + "'));")
            await pg.clock.install(time=dt.datetime(2027, 1, 1, 13, 0, tzinfo=ZoneInfo('Asia/Jerusalem'))); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && !!__masei.rest', timeout=60000); await pg.clock.run_for(3000); await pg.wait_for_timeout(1500)
            assert await pg.evaluate("!!document.querySelector('.restnote')"), 'the notice is not on the home screen'
            await pg.evaluate("document.querySelector('#sheet').classList.contains('full') || (document.querySelector('.grab') && document.querySelector('.grab').click())"); await pg.wait_for_timeout(500)
            await audit(f'[{theme}] the home screen on a Friday, with the notice of the rest')
            await ctx2.close()
            # 0.10: the planner with its switch, the summary of a drive and the log of drives
            ctx2 = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx2.new_page()
            await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.themePref', JSON.stringify('" + theme + "'));localStorage.setItem('masei.trips', JSON.stringify([{ id: 't1', t0: Date.now() - 86400000, min: 95, km: 17.8, rid: 'none', name: 'מאשתאול לעין כרם', her: ['hab3fd96', 'hae05348'] }]));")
            await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && !!__masei.rest', timeout=60000); await pg.wait_for_timeout(2500)
            await pg.evaluate("document.querySelector('#view [data-act=triplog]').click()"); await pg.wait_for_timeout(700); await audit(f'[{theme}] the log of drives')
            await pg.evaluate("document.querySelector('#view [data-act=tripopen]').click()"); await pg.wait_for_timeout(1500); await audit(f'[{theme}] the summary of a drive')
            await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("document.querySelector('#view [data-act=plan]').click()"); await pg.wait_for_timeout(1200); await audit(f'[{theme}] the route planner with its switch')
            await pg.evaluate("document.querySelector('#view [data-act=planexit]').click()"); await pg.wait_for_timeout(600)
            await pg.evaluate("location.hash = '#r=' + __masei.link.pack('קו מפושט לבדיקה', [[34.99, 31.777], [35.0, 31.772], [35.01, 31.768], [35.02, 31.771]], '000', 0, 12)")
            await wait_js(pg, "__masei.state.routes.some(r => r.simp)", timeout=20000); await pg.wait_for_timeout(1500); await audit(f'[{theme}] a route received in a link, as a thinned line')
            await pg.evaluate("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("__masei.addr.load()"); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', 'הרצל 12 רחובות'); await wait_js(pg, "!!__masei.addr.houses() && [...document.querySelectorAll('#view .list .row small')].some(s => s.textContent.startsWith('כתובת'))", timeout=30000); await pg.wait_for_timeout(400)
            await audit(f'[{theme}] search results with a street address')
            await pg.evaluate("document.querySelector('#view .list .row').click()"); await pg.wait_for_timeout(1500); await audit(f'[{theme}] the card of a street address')
            await pg.evaluate("document.querySelector('#view [data-act=fix]').click()"); await pg.wait_for_timeout(600); await audit(f'[{theme}] the "found a mistake?" form')
            await pg.evaluate("document.querySelector('#view [data-act=fixback]').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', 'זזזקקקק 5 רחובות'); await pg.wait_for_timeout(700); await audit(f'[{theme}] an address that the map does not hold')
            # 0.12: the weather along a route, with a forecast from a played service; and a profile drawn from model heights
            import datetime as _dt, json as _js
            from zoneinfo import ZoneInfo as _Z
            _t = _dt.datetime.now(_Z('Asia/Jerusalem')).date(); _days = [(_t + _dt.timedelta(days=k)).isoformat() for k in (-1, 0, 1, 2)]
            async def _wx(route):
                u = route.request.url
                if 'elevation' in u:
                    n = len(u.split('latitude=')[1].split('&')[0].split(','))
                    return await route.fulfill(status=200, content_type='application/json', body=_js.dumps({'elevation': [300 + (k * 37) % 140 for k in range(n)]}))
                d = {'time': _days, 'temperature_2m_max': [18, 19, 17, 16], 'temperature_2m_min': [9, 10, 8, 7], 'precipitation_sum': [2.5, 0, 6.4, 0.1], 'precipitation_probability_max': [0, 5, 80, 10], 'wind_speed_10m_max': [20, 22, 35, 18], 'wind_gusts_10m_max': [30, 35, 62, 28]}
                await route.fulfill(status=200, content_type='application/json', body=_js.dumps([{'daily': d}] * 3))
            await ctx2.route('https://api.open-meteo.com/**', _wx)
            await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', ''); await pg.evaluate("(document.querySelector('#view .back') || document.querySelector('[data-act=home]') || {click(){}}).click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("location.hash = '#x'"); await pg.wait_for_timeout(300)
            await pg.evaluate("location.hash = '#r=' + __masei.link.pack('קו מפושט לבדיקה', [[34.99, 31.777], [35.0, 31.772], [35.01, 31.768], [35.02, 31.771]], '000', 0, 12)"); await wait_js(pg, "!!document.querySelector('#wxBox [data-act=wxget]')", timeout=20000)
            await audit(f'[{theme}] a route screen before a forecast was asked for')
            await pg.evaluate("document.querySelector('#wxBox [data-act=wxget]').click()"); await wait_js(pg, "document.querySelectorAll('#wxBox .wxd').length === 3 && !!document.querySelector('#statBox .profile')", timeout=20000); await pg.wait_for_timeout(300)
            await audit(f'[{theme}] a route screen with a three-day forecast and a profile from model heights')
            await ctx2.close()
        for theme in ('day', 'night'):
            ctx2 = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx2.new_page()
            await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.themePref', JSON.stringify('" + theme + "'));")
            await pg.goto(URL); await wait_js(pg, "!!(window.__map && window.__masei)", timeout=60000); await pg.wait_for_timeout(2500)
            await audit(f'[{theme}] the home screen of a first visit, with the half-minute drive')
            await ctx2.close()
        print('TOTAL VIOLATIONS', total)
        await b.close()
asyncio.run(main())
