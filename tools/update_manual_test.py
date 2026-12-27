import asyncio, subprocess
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844})
        pg = await ctx.new_page()
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');sessionStorage.setItem('masei.upd','1');")   # the automatic update is switched off: the manual way is under test
        await pg.goto('http://127.0.0.1:8768/'); await pg.wait_for_timeout(5000)
        print('v1 routes', await pg.evaluate("__masei.state.routes.length"), await pg.evaluate("caches.keys()"))
        subprocess.run('cd /home/claude/navapp && python3 tools/make_site.py web/app build/site_map build/upd web/app/routes.json | tail -1', shell=True, capture_output=True, text=True)
        await pg.reload(); await pg.wait_for_timeout(6000)
        print('after reload: routes', await pg.evaluate("__masei.state.routes.length"), '| toast:', await pg.evaluate("document.querySelector('#toast').textContent"), '| waiting', await pg.evaluate("navigator.serviceWorker.getRegistration().then(r => !!r.waiting)"))
        await pg.click('#btnAbout'); await pg.wait_for_timeout(500)
        print('button:', await pg.evaluate("document.querySelector('#view [data-act=update]').textContent"))
        await pg.click('#view [data-act=update]')
        for i in range(8):
            await pg.wait_for_timeout(1200)
            try: n = await pg.evaluate("window.__masei ? __masei.state.routes.length : -1")
            except Exception: n = 'reloading'
            print(f'  t+{(i + 1) * 1.2:.1f}s routes {n}')
            if n == 8: break
        print('RESULT', 'manual update reloads into the new version' if n == 8 else 'manual update did NOT reload')
        await b.close()
asyncio.run(main())
