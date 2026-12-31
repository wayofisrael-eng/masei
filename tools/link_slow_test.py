"""0.36: a link opens also when the map is slow: the tiles never come, and still whoever got a link sees what was sent. link_slow_test.py URL"""
import sys, asyncio, json, time
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print('PASS' if c else 'FAIL', n, '' if c else str(x)[:400], flush=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for h, want in (('#t=mashura-ramon-akev', 'משורה'), ('#duel=4821', '4821'), ('#ln=to-961dca19', ''), ('#p=30.61,34.80&n=נקודה', 'נקודה'), ('#routes&t=tour', 'מסלולים שבנינו'), ('#climbs', 'מעלות'), ('#g=0123456789ab.01234567', 'ההזמנה|כבר סגור|פותחים את ההזמנה')):
            c = await b.new_context(viewport={'width': 390, 'height': 800}, locale='he-IL', timezone_id='Asia/Jerusalem', service_workers='block'); g = await c.new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
            async def hang(rt): await asyncio.sleep(60)
            await c.route(lambda u: '.pmtiles' in u, hang); await g.add_init_script("if(!localStorage.getItem('masei.terms')){localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1')}localStorage.setItem('masei.srv.test','https://masei.srv.test')")
            t0 = time.time(); await g.goto(URL + h, wait_until='commit'); T = ''
            while time.time() - t0 < 25:
                try: T = await g.evaluate("document.querySelector('#view').innerText")
                except Exception: T = ''
                if (any(w in T for w in want.split('|')) if want else 'ק"מ' in T and 'בוקר' not in T[:9]) and 'מה ששלחו' not in T: break
                await g.wait_for_timeout(200)
            else: T = '!! ' + T
            ok(f'{h[:24]} opens with no map at all, after {time.time() - t0:.1f} s', not T.startswith('!!') and not errs, (T[:200], errs)); await c.close()
        await b.close()
    print('RESULT', bad or 'all passed'); sys.exit(1 if bad else 0)
asyncio.run(main())
