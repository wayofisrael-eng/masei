"""The panel follows the finger from anywhere on it, and stays where it is left (0.22).  sheet_test.py URL"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''): print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:300]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        c = await b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=1, service_workers='block'); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); ev = g.evaluate
        await g.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1')"); await g.goto(URL); await g.wait_for_timeout(5000); cdp = await c.new_cdp_session(g)
        vis = lambda: ev("Math.round(innerHeight - document.querySelector('#sheet').getBoundingClientRect().top)"); top = lambda: ev("Math.round(document.querySelector('#view').scrollTop)")
        async def T(k, x=0, y=0): await cdp.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [] if k in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y}]})
        async def drag(x, y0, y1, n=14, ms=16, hold=180, mid=None):
            await T('touchStart', x, y0); out = []
            for i in range(1, n + 1): await T('touchMove', x, y0 + (y1 - y0) * i / n); await g.wait_for_timeout(ms); out.append(await vis())
            if hold: await g.wait_for_timeout(hold)
            await T('touchEnd'); await g.wait_for_timeout(700); return out
        H = await ev("document.querySelector('#sheet').offsetHeight"); h0 = await vis(); y = 844 - h0 + 90
        o = await drag(200, y, y - 90); h1 = await vis(); ok('pulled up from the middle of the content, by the finger and no more', abs(h1 - h0 - 90) < 26, (h0, h1)); ok('it moved with the finger, step by step', all(b >= a - 1 for a, b in zip(o, o[1:])) and len(set(o)) > 7, o)
        await drag(200, 700, 640); h2 = await vis(); ok('one more touch goes on from there', abs(h2 - h1 - 60) < 26, (h1, h2)); await drag(200, 600, 720); h3 = await vis(); ok('and down again, in one touch', abs(h3 - h2 + 120) < 26, (h2, h3))
        await g.wait_for_timeout(2500); ok('left alone, it stays', await vis() == h3)
        await drag(200, 760, 120, 10, 12, 0); await g.wait_for_timeout(1300); s1 = await top(); ok('a quick swipe opens it to the top and goes on into the list', abs(await vis() - H) < 3 and s1 > 20, (await vis(), H, s1))
        await drag(200, 600, 300, 10, 14, 120); s2 = await top(); ok('open to the top, the list scrolls in one touch', s2 > s1 + 80 or s2 >= await ev("(v => v.scrollHeight - v.clientHeight - 4)(document.querySelector('#view'))"), (s1, s2)); 
        await ev("document.querySelector('#view').scrollTop = 0"); await g.wait_for_timeout(200); await drag(200, 300, 520); ok('from the top of the list, down closes it by the finger', abs(await vis() - (H - 220)) < 30, (await vis(), H))
        await drag(200, 500, 838, 6, 10, 0); await g.wait_for_timeout(900); v = await vis(); ok('swiped down: the low board, and not off the screen', 100 < v < 230, v)
        await g.touchscreen.tap(195, 844 - v + 12); await g.wait_for_timeout(600); ok('a tap on the handle opens it', abs(await vis() - H) < 3, await vis()); await g.touchscreen.tap(195, 844 - H + 12); await g.wait_for_timeout(600); ok('and closes it halfway', 200 < await vis() < H - 60, await vis())
        # a tap is still a tap; sideways is still sideways; a screen opened next has its own height
        await ev("__masei.openRoute ? __masei.openRoute('mashura-ramon-akev') : location.hash = '#t=mashura-ramon-akev'"); await g.wait_for_timeout(1800); r0 = await vis(); await drag(200, 760, 690); r1 = await vis(); ok('on a route too', abs(r1 - r0 - 70) < 26, (r0, r1)); await g.wait_for_timeout(1500); ok('and a screen that draws itself again does not move it', abs(await vis() - r1) < 2)
        await g.evaluate("history.back()"); await g.wait_for_timeout(1200); ok('the next screen opens at its own height', not await ev("document.querySelector('#sheet').classList.contains('free')"))
        ok('no errors', not errs, errs[:3]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
