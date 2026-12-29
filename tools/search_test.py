# Types a list of queries into the app's search box and prints the top results. usage: python3 tools/search_test.py "q1" "q2" ...
import sys, asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width': 390, 'height': 844})
        await pg.goto(__import__('os').environ.get('MASEI_URL', 'http://localhost:8765/index.html')); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.setItem('masei.terms','2'); document.querySelector('#first').hidden = true")
        await pg.wait_for_timeout(2500)
        for q in sys.argv[1:]:
            await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', q); await pg.wait_for_timeout(120)
            rows = await pg.evaluate("[...document.querySelectorAll('#view .row')].slice(0,3).map(r => r.querySelector('b').textContent + ' [' + (r.querySelector('small').textContent.split(' · ')[0]) + ']')")
            print(q.ljust(16), '->', ' | '.join(rows) if rows else '(אין תוצאות)')
        await b.close()
asyncio.run(main())
