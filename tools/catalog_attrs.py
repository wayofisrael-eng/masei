#!/usr/bin/env python3
"""Adds to web/app/catalog.json what the app filters by (grades, zones, what lies along the way),
worked out by the app's own code in a headless browser, so the list and the route screen agree.
usage: python3 tools/catalog_attrs.py URL web/app/catalog.json     (URL = a locally served build that holds the same catalog.json)"""
import sys, json, asyncio
from playwright.async_api import async_playwright
URL, PATH = sys.argv[1], sys.argv[2]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width': 390, 'height': 844})
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');")
        await pg.goto(URL); await pg.wait_for_timeout(4000)
        rows = await pg.evaluate("(async () => { const t = performance.now(); const r = await __masei.catAttrs(); return { r, ms: Math.round(performance.now() - t) }; })()")
        await b.close()
    doc = json.load(open(PATH, encoding='utf-8')); by = {x['id']: x['a'] for x in rows['r']}
    for it in doc['items']: it['a'] = by.get(it['id'], {})
    open(PATH, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print('attributes for', len(by), 'routes in', rows['ms'], 'ms')
    for it in doc['items']:
        a = it['a']; print(f"  {it['t']:6} {it['km']:7.1f} km  max {a.get('max')}  graded {a.get('graded')}  mil {a.get('mil')} res {a.get('res')}  near {a.get('near')}  has {a.get('has')}  {it['name']}")
asyncio.run(main())
