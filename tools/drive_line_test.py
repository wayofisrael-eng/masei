# What the driver sees: the line of the way is on the map the moment it is worked out, and all through the drive. (Seen missing on a phone, 28.12.2026.)
# usage: python3 tools/drive_line_test.py URL
import sys, asyncio, json
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(x)[:260] if x != '' else ''), flush=True)
    if not c: bad.append(n)
LINE = "(() => { const c = __map.getContainer().getBoundingClientRect(); return __map.queryRenderedFeatures({ layers: ['rt-sel'] }).length; })()"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        c = await b.new_context(viewport={'width': 360, 'height': 660}, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation={'latitude': 31.9417, 'longitude': 34.8432}, permissions=['geolocation'])
        g = await c.new_page(); logs = []; g.on('pageerror', lambda e: logs.append(str(e)[:300])); ev = g.evaluate
        await g.add_init_script("localStorage.setItem('masei.terms','2');"); await g.goto(URL); await g.wait_for_timeout(4000)
        await g.click('#btnLocate'); await g.wait_for_timeout(2500); await ev("location.hash = '#p=31.94065,34.84093&n=יעד'"); await g.wait_for_timeout(1500)
        await g.click('#view [data-act=routeto]')
        for _ in range(200):
            if await ev("__masei.state.routes.some(r => r.temp)"): break
            await g.wait_for_timeout(150)
        await g.wait_for_timeout(2500); ok('the way to the address is drawn on the map at once', await ev(LINE) > 0, await ev(LINE))
        await g.click('#view [data-act=go]'); await g.wait_for_timeout(3500); ok('and it is there during the drive', await ev("!!__masei.state.nav") and await ev(LINE) > 0, await ev(LINE))
        ok('no errors', not logs, logs[:2]); await b.close()
    print('FAILED: ' + ', '.join(bad) if bad else 'ALL PASSED'); sys.exit(bool(bad))
asyncio.run(main())
