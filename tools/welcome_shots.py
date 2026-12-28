#!/usr/bin/env python3
"""The real screens of the app for the introduction page. usage: python3 -I tools/welcome_shots.py URL OUT SEED_TRIP_JSON"""
import sys, json, asyncio
from playwright.async_api import async_playwright
URL, OUT, SEED = sys.argv[1:4]
t = json.load(open(SEED, encoding='utf-8')); crew = [{'id': 'd' * 12, 'trip': t, 'people': [], 'pts': [], 't': 0}]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for th in ('day', 'night'):
            c = await b.new_context(viewport={'width': 375, 'height': 760}, device_scale_factor=2, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation={'latitude': 30.61, 'longitude': 34.8}, permissions=['geolocation'])
            await c.add_init_script("for (const [k, v] of Object.entries(%s)) localStorage.setItem(k, JSON.stringify(v));" % json.dumps({'masei.terms': 2, 'masei.how': 1, 'masei.herHint': 1, 'masei.recHow': 1, 'masei.themePref': th, 'masei.crew': crew, 'masei.srv.test': 'https://masei.invalid'}))
            for u in ('**://api.open-meteo.com/**', '**://masei.invalid/**'): await c.route(u, lambda r: r.abort())
            pg = await c.new_page(); await pg.goto(URL)
            for _ in range(300):
                if await pg.evaluate("!!(window.__map && window.__masei && __masei.link)"): break
                await pg.wait_for_timeout(150)
            await pg.wait_for_timeout(6000)
            async def shot(n): await pg.evaluate("document.querySelector('#toast').hidden = true"); await pg.wait_for_timeout(300); await pg.screenshot(path=f'{OUT}/{n}_{th}.jpg', type='jpeg', quality=82)
            await shot('home')
            await pg.evaluate("document.querySelector('#view [data-act=crew]').click()"); await pg.wait_for_timeout(1500); await shot('trip')
            await pg.evaluate("location.hash='#t=saharonim-nekarot'"); await pg.wait_for_timeout(4000); await shot('route')
            await pg.evaluate("document.querySelector('#view [data-act=demo]').click()"); await pg.wait_for_timeout(9000); await shot('drive')
        await b.close()
asyncio.run(main())
