#!/usr/bin/env python3
"""The introduction page on a phone that already keeps an older version of the app. usage: python3 -I tools/welcome_test.py URL SERVED_DIR NEW_SITE"""
import sys, asyncio, subprocess
from playwright.async_api import async_playwright
URL, D, NEW = sys.argv[1:4]; bad = []
def ok(n, c, x=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else x); c or bad.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); c = await b.new_context()
        g = await c.new_page(); await g.goto(URL); await g.evaluate("navigator.serviceWorker.ready.then(() => 1)"); await g.wait_for_timeout(4000); await g.reload(); ok('the older version is kept', await g.evaluate("!!navigator.serviceWorker.controller")); app = g; await app.evaluate('window.__same = 1'); await app.wait_for_timeout(32000)      # in its first half minute an open app takes a new version by itself
        subprocess.run(['cp', '-r', NEW + '/.', D], check=True); g = await c.new_page(); await g.goto(URL + 'welcome/'); print('first sight:', await g.title()); t = ''
        for _ in range(60):
            await g.wait_for_timeout(500)
            try: t = await g.evaluate("(document.querySelector('h1') || {}).innerText || ''")
            except Exception: t = ''
            if 'בלי קליטה' in t: break
        ok('the page repairs itself, with nothing to press', 'בלי קליטה' in t, t); ok('its pictures arrive', await g.evaluate("(async () => { const i = document.querySelector('.ph img'); await i.decode(); return i.naturalWidth; })()") == 750)
        await g.click('.btn'); await g.wait_for_timeout(4000); ok('its button opens the app', await g.evaluate("!!document.querySelector('#view')") and not g.url.endswith('welcome/')); ok('the app that was open beside it was not reloaded, and works', (st := await app.evaluate("[window.__same, document.querySelector('#view').innerText.length, document.querySelector('#view').children.length]"))[0] == 1 and st[2] > 0, st); await b.close()
asyncio.run(main()); print('RESULT', bad or 'all passed')
