# Full click-through of the prototype at one screen size; prints every step's screen title and all console/page errors.
# usage: python3 tools/regress.py W H [clock=ISO]
import sys, asyncio, datetime
from playwright.async_api import async_playwright
W, H = int(sys.argv[1]), int(sys.argv[2]); CLOCK = next((a[6:] for a in sys.argv[3:] if a.startswith('clock=')), None)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width': W, 'height': H})
        logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.on('requestfailed', lambda r: logs.append('REQFAIL: ' + r.url[-80:] + ' ' + str(r.failure)) if 'ERR_ABORTED' not in str(r.failure) else None)   # a tile request the map itself cancelled is not a failure
        pg.on('response', lambda r: logs.append(f'HTTP {r.status}: ' + r.url[-70:]) if r.status >= 400 else None)
        if CLOCK: await pg.clock.install(time=datetime.datetime.fromisoformat(CLOCK))
        await pg.goto(__import__('os').environ.get('MASEI_URL', 'http://localhost:8765/index.html')); await pg.wait_for_timeout(2500)
        open('/tmp/first.txt', 'w', encoding='utf-8').write(await pg.evaluate("document.querySelector('#first').innerText"))
        title = lambda: pg.evaluate("(() => { const h = document.querySelector('#view h2') || document.querySelector('#view h3') || document.querySelector('#view b'); return (h ? h.textContent : '(no title)').slice(0, 46) + ' | sheet ' + document.querySelector('#sheet').className; })()")
        n = [0]; dump = open('/tmp/screens.txt', 'w', encoding='utf-8')
        async def step(name, fn, wait=450):
            n[0] += 1
            try:
                await fn(); await pg.wait_for_timeout(wait); print(f'{n[0]:2} {name:28} -> {await title()}', flush=True)
                dump.write(f'\n===== {n[0]} {name} =====\n' + await pg.evaluate("(document.querySelector('#first').hidden ? '' : '[FIRST] ' + document.querySelector('#first').innerText + '\\n') + '[NAV] ' + document.querySelector('#navTop').innerText + '\\n' + document.querySelector('#view').innerText") + '\n')
            except Exception as e:
                print(f'{n[0]:2} {name:28} !! {type(e).__name__}: {str(e)[:150]}', flush=True); logs.append('STEPFAIL: ' + name)
        async def search(q):
            await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', q); await pg.wait_for_timeout(250)
        click = lambda sel: (lambda: pg.click(sel, timeout=4000))
        await step('agree terms', click('#btnAgree'), 900)
        print('   home:', (await pg.evaluate("document.querySelector('#view').innerText.replace(/\\n+/g,' / ').slice(0, 230)")))
        await step('search נחל צין', lambda: search('נחל צין'))
        await step('first result', click('#view [data-go="0"]'), 1500)
        print('   card:', (await pg.evaluate("document.querySelector('#view').innerText.replace(/\\n+/g,' / ').slice(0, 260)")))
        await step('copy grid ref', click('#view [data-act=copy]'))
        await step('back to results', click('#view [data-act=results]'))
        await step('search ITM coords', lambda: search('195068 502351'))
        await step('coords result', click('#view [data-go="0"]'), 1300)
        await step('search lat,lon', lambda: search('31.25, 35.21'))
        await step('latlon result', click('#view [data-go="0"]'), 1300)
        await step('typo: מכתש רמן', lambda: search('מכתש רמן'))
        await step('clear search', click('#qx'))
        await step('focus search (chips)', click('#q'))
        await step('category chip', click('#view [data-cat="0"]'), 900)
        await step('nearest result', click('#view [data-go="0"]'), 1300)
        await step('back to results', click('#view [data-act=results]'))
        await step('close search (x)', click('#qx'), 900)
        for rid in ('adasha', 'mashura-ramon-akev', 'saharonim-nekarot'):
            if await pg.locator(f'#view [data-route="{rid}"]').count():
                await step('route ' + rid[:14], click(f'#view [data-route="{rid}"]'), 1600)
                break
        print('   route:', (await pg.evaluate("document.querySelector('#view').innerText.replace(/\\n+/g,' / ').slice(0, 420)")))
        if await pg.locator('#view [data-poi="0"]').count():
            await step('poi along the route', click('#view [data-poi="0"]'), 1300)
            await step('back to route', click('#view [data-act=route]'), 900)
        if await pg.locator('#view [data-fuel]').count():
            await step('fuel near the route', lambda: pg.locator('#view [data-fuel]').first.click(timeout=4000), 1300)
            await step('back to route', click('#view [data-act=route]'), 900)
        await step('theme toggle 1', lambda: pg.evaluate('__masei.flip()'), 1800)
        await step('right-click (point card)', lambda: pg.mouse.click(W * (0.3 if W > 900 else 0.5), 230, button='right'), 900)
        await step('theme toggle 2 on card', lambda: pg.evaluate('__masei.flip()'), 1800)
        print('   point card:', (await pg.evaluate("document.querySelector('#view').innerText.replace(/\\n+/g,' / ').slice(0, 200)")))
        await step('back to route', click('#view .back'), 900)
        await step('demo drive', click('#view [data-act=demo]'), 2500)
        await step('report while driving', click('#view [data-act=report]'), 600)
        await step('pick a report', lambda: pg.locator('#view [data-rep]').first.click(timeout=4000), 700)
        await step('theme toggle while driving', lambda: pg.evaluate('__masei.flip()'), 1800)
        await step('stop drive', click('#view [data-act=stop]'), 900)
        await step('home', click('#view .back'), 700)
        await step('rescue', click('#view [data-act=rescue]'), 600)
        print('   rescue:', (await pg.evaluate("document.querySelector('#view').innerText.replace(/\\n+/g,' / ').slice(0, 520)")))
        await step('rescue: what', lambda: pg.locator('#rWhat [data-what]').first.click(timeout=4000))
        await step('rescue: people', lambda: pg.locator('#rPpl [data-ppl]').nth(1).click(timeout=4000))
        print('   rescue link:', (await pg.evaluate("(() => { const a = document.querySelector('#rSend'); return a ? decodeURIComponent(a.href || '').slice(0, 330) : 'none'; })()")))
        await step('home', click('#view [data-act=home]'), 700)
        await step('record', click('#view [data-act=record]'), 900)
        print('   toast:', await pg.evaluate("document.querySelector('#toast').textContent"))
        if await pg.locator('#view [data-act=recstop]').count(): await step('stop recording', click('#view [data-act=recstop]'), 900)
        if await pg.locator('#view [data-act=home]').count(): await step('home', click('#view [data-act=home]'), 700)
        for act in ('guide', 'legend', 'about'):
            if await pg.locator(f'#view [data-act={act}]').count():
                await step(act, click(f'#view [data-act={act}]'), 600)
                if act == 'guide' and await pg.locator('#view .check').count(): await step('tick a checklist row', lambda: pg.locator('#view .check').first.click(timeout=4000))
                await step('home', click('#view [data-act=home]'), 600)
        await step('about (brand)', click('#btnAbout'), 600)
        await step('close about', click('#view .back'), 600)
        await step('about again', click('#btnAbout'), 600)
        print('   about:', (await pg.evaluate("document.querySelector('#view').innerText.replace(/\\n+/g,' / ').slice(0, 520)")))
        await step('close about', click('#view .back'), 600)
        await step('locate button', click('#btnLocate'), 900)
        print('   toast:', await pg.evaluate("document.querySelector('#toast').textContent"))
        await step('zoom in', click('#btnZoomIn'), 500); await step('zoom out', click('#btnZoomOut'), 500); await step('north', click('#btnNorth'), 500)
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:20]]
        await b.close()
asyncio.run(main())
