"""What is behind and what is ahead are two lines; a road driven there and back shows the way back; the next turn is on the map (0.22).  ahead_test.py URL"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''): print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:400]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', has_touch=True, service_workers='block', permissions=['geolocation'], geolocation={'longitude': 34.7990, 'latitude': 32.0800, 'accuracy': 8}); g = await c.new_page(); g.on('pageerror', lambda e: 'localStorage' in str(e) or errs.append(str(e))); ev = g.evaluate
        await g.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1')")
        await g.goto(URL + '#p=30.61197,34.80121&n=מצפה_רמון'); await g.wait_for_timeout(8000); vis = lambda l: ev(f"window.__map.getLayoutProperty('{l}', 'visibility') || 'visible'")
        ok('a place is open: no golden lines of routes that were not chosen', await vis('rt-idle') == 'none'); await ev("document.querySelector('#view .back').click()"); await g.wait_for_timeout(900); ok('nor on the home screen', await vis('rt-idle') == 'none')
        await ev("__map.setZoom(8)"); await ev("document.querySelector('[data-act=routes]').click()"); await g.wait_for_timeout(1500); ok('beside the list of routes they are there', await vis('rt-idle') == 'visible')
        # a drive on the Ayalon
        await g.goto('about:blank'); await g.goto(URL + '#p=31.9430,34.8330&n=באר_יעקב'); await g.wait_for_timeout(6000); await g.click('[data-act=routeto]'); await g.wait_for_selector('#altWays', state='attached', timeout=60000); await g.wait_for_timeout(1500)
        await ev("[...document.querySelectorAll('#view [data-act]')].find(e => /יוצאים/.test(e.textContent)).click()"); await g.wait_for_timeout(2500); ok('the drive began', await ev("!!__masei.state.nav"))
        F = await ev("(r => { const o = [], T = r.cum[r.cum.length - 1]; for (let s = 0; s < Math.min(T, 5200); s += 110) { let i = 0; while (r.cum[i + 1] < s) i++; const t = (s - r.cum[i]) / (r.cum[i + 1] - r.cum[i]); o.push([r.flat[i][0] + (r.flat[i + 1][0] - r.flat[i][0]) * t, r.flat[i][1] + (r.flat[i + 1][1] - r.flat[i][1]) * t]); } return o; })(__masei.state.nav.r)")
        seen = 0
        for q in F: await c.set_geolocation({'longitude': q[0], 'latitude': q[1], 'accuracy': 8}); await g.wait_for_timeout(420); seen += await ev("!!document.querySelector('.turnmk')")
        await g.wait_for_timeout(2500); L = await ev("['done', 'ahead'].map(k => window.__map.getSource(k)._data).map(d => (d.geojson || d).features.length)"); ok('behind and ahead are drawn apart', L[0] == 1 and L[1] >= 1, L); ok('the one line of the whole way is off', await vis('rt-sel') == 'none' and await vis('ah') == 'visible'); ok('the marks of other trails are off while driving', await ev("(l => l.length > 0 && l.every(k => __map.getLayoutProperty(k, 'visibility') === 'none'))(__map.getLayersOrder().filter(k => k.includes('mk-sign')))")); ok('the next turn was on the map', seen > 5, seen); await g.screenshot(path='/tmp/qa/a1.png')
        O = await ev("(ls => ls.indexOf('ah') > ls.indexOf('rt-done'))(window.__map.getStyle().layers.map(l => l.id))"); ok('what is ahead lies over what is behind', O)
        await ev("(async () => { const b = () => document.querySelector('.stop'); b().click(); await new Promise(r => setTimeout(r, 300)); b() && b().click(); })()"); await g.wait_for_timeout(1500); ok('at the end everything goes back', await vis('rt-sel') == 'visible' and await ev("__map.getLayersOrder().filter(k => k.includes('mk-sign')).every(k => __map.getLayoutProperty(k, 'visibility') !== 'none')") and not await ev("!!document.querySelector('.turnmk')"))
        # there and back on one road
        await ev("location.hash = '#q=' + encodeURIComponent('ארז ארבע על ארבע')"); await g.wait_for_timeout(2500); ok('words from another app are searched for', 'מוסך ארז' in await ev("document.querySelector('#view').innerText"))
        ok('no errors', not errs, errs[:3]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
