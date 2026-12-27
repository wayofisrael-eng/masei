import sys, json, asyncio
from playwright.async_api import async_playwright
W, H = int(sys.argv[1]), int(sys.argv[2]); steps = sys.argv[3:]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:300]) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.on('requestfailed', lambda r: logs.append('REQFAIL: ' + r.url[-80:]))
        if steps and steps[0].startswith('clock='):
            import datetime
            await pg.clock.install(time=datetime.datetime.fromisoformat(steps.pop(0)[6:]))
        await pg.goto(__import__('os').environ.get('MASEI_URL', 'http://localhost:8765/index.html')); await pg.wait_for_timeout(2500)
        for st in steps:
            kind, _, arg = st.partition('=')
            if kind == 'click': await pg.click(arg)
            elif kind == 'wait': await pg.wait_for_timeout(int(arg))
            elif kind == 'type':
                sel, _, txt = arg.partition('|'); await pg.click(sel); await pg.keyboard.type(txt, delay=15)
            elif kind == 'press': await pg.keyboard.press(arg)
            elif kind == 'mclick':
                x, y = arg.split(','); await pg.mouse.click(float(x), float(y))
            elif kind in ('jsclick', 'jsrclick'):
                xy = await pg.evaluate(arg); print('XY', xy); await pg.mouse.click(xy[0], xy[1], button='right' if kind == 'jsrclick' else 'left')
            elif kind == 'drag':
                x0, y0, x1, y1 = map(float, arg.split(',')); await pg.mouse.move(x0, y0); await pg.mouse.down(); await pg.mouse.move((x0+x1)/2, (y0+y1)/2, steps=4); await pg.mouse.move(x1, y1, steps=4); await pg.mouse.up()
            elif kind == 'rclick':
                x, y = arg.split(','); await pg.mouse.click(float(x), float(y), button='right')
            elif kind == 'js':
                try: print('JS>', json.dumps(await pg.evaluate(arg), ensure_ascii=False)[:700])
                except Exception as e: print('JSERR', str(e)[:200])
            elif kind == 'shot': await pg.screenshot(path=arg)
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:12]]
        await b.close()
asyncio.run(main())
