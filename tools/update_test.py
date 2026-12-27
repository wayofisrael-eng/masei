import asyncio, subprocess, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844})
        pg = await ctx.new_page()
        logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');")
        await pg.goto('http://127.0.0.1:8768/'); await pg.wait_for_timeout(5000)
        v1 = await pg.evaluate("caches.keys()"); n1 = await pg.evaluate("__masei.state.routes.length")
        print('first load: caches', v1, '| routes', n1)
        out = subprocess.run('cd /home/claude/navapp && python3 tools/make_site.py web/app build/site_map build/upd web/app/routes.json | tail -1', shell=True, capture_output=True, text=True).stdout.strip()
        print('rebuilt:', out)
        await pg.close()                                   # the user closes the app...
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        await pg.goto('http://127.0.0.1:8768/')             # ...and opens it again
        for i in range(12):
            await pg.wait_for_timeout(1500)
            try:
                st = await pg.evaluate("({n: window.__masei ? __masei.state.routes.length : -1, c: null})")
                ks = await pg.evaluate("caches.keys()")
            except Exception as e:
                st, ks = {'n': 'reloading'}, []
            print(f'  t+{(i + 1) * 1.5:.1f}s routes {st["n"]} caches {[k[-12:] for k in ks if "shell" in k]}')
            if st['n'] == 8 and len([k for k in ks if 'shell' in k]) == 1: break
        ok = st['n'] == 8
        print('RESULT', 'new version taken by itself on the next opening' if ok else 'NOT updated', '| errors', logs)
        # and a second opening does not reload again
        await pg.reload(); await pg.wait_for_timeout(3000)
        print('after another reload: routes', await pg.evaluate("__masei.state.routes.length"), '| flag', await pg.evaluate("sessionStorage.getItem('masei.upd')"))
        await b.close()
asyncio.run(main())
