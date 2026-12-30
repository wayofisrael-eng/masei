"""0.19: setting out from somewhere else. The way to the start and the route are two lines and two stages.  leg_test.py URL [picdir]"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; PIC = sys.argv[2] if len(sys.argv) > 2 else None; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:500]), flush=True); (None if c else bad.append(n))
HOME = {'longitude': 34.8390, 'latitude': 31.9430}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(geo, h=844):
            c = await b.new_context(viewport={'width': 390, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', geolocation=geo, permissions=['geolocation'])
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); await g.add_init_script("localStorage.setItem('masei.terms','2'); localStorage.setItem('masei.how','1'); localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true}); localStorage.setItem('masei.theme','\"day\"')")
            await g.goto(URL + '#t=saharonim-nekarot')
            for _ in range(80):
                if await g.evaluate("!!(window.__masei && window.__map && document.querySelector('#view [data-act=go]'))"): break
                await g.wait_for_timeout(500)
            await g.wait_for_timeout(2500); return c, g
        async def until(g, js, ms=60000):
            for _ in range(ms // 400):
                if await g.evaluate(js): return True
                await g.wait_for_timeout(400)
            return False
        shot = lambda g, n: g.screenshot(path=f'{PIC}/{n}.png') if PIC else asyncio.sleep(0)
        async def move(c, g, q): await c.set_geolocation({'longitude': q[0], 'latitude': q[1]}); await g.wait_for_timeout(1400)
        c, g = await page(HOME); ev = g.evaluate; T = lambda: g.inner_text('#view')
        await g.click('#view [data-act=go]'); ok('far from the start: the drive does not begin blindly', await until(g, "document.querySelector('#view').innerText.includes('קודם מגיעים')", 15000) and not await ev("!!__masei.state.nav"))
        ok('the way to the start is worked out', await until(g, "!!document.querySelector('#view [data-act=leggo]')")); await g.wait_for_timeout(1800); t = await T()
        ok('two stages, each with its length and time', 'עד תחילת המסלול' in t and t.count('ק"מ') >= 3 and 'בתנועה' in t, t[:500])
        vis = "k => __map.queryRenderedFeatures({ layers: [k] }).length"
        ok('both lines are on the map, whole, over the board', await ev("(() => { const top = document.querySelector('#sheet').getBoundingClientRect().top, q = __masei.state.leg.flat, r = __masei.state.routes.find(r => r.id === __masei.state.sel).flat; return [q[0], q[q.length - 1], r[0], r[r.length - 1]].every(p => __map.project(p).y < top); })()") and await ev(vis, 'leg') > 0 and await ev(vis, 'rt-sel') > 0 and await ev("(() => { const b = __map.getBounds(), q = __masei.state.leg.flat, r = __masei.state.routes.find(r => r.id === __masei.state.sel).flat; return [q[0], q[q.length - 1], r[0], r[r.length - 1]].every(p => b.contains(p)); })()"))
        ok('and they differ', await ev("__map.getPaintProperty('leg', 'line-color') !== __map.getPaintProperty('rt-sel', 'line-color') && !!__map.getPaintProperty('leg', 'line-dasharray')"))
        ok('the way ends where the route begins', await ev("(() => { const q = __masei.state.leg.flat, r = __masei.state.routes.find(r => r.id === __masei.state.sel).flat, e = q[q.length - 1]; return Math.hypot(e[0] - r[0][0], e[1] - r[0][1]) < 0.001; })()")); await shot(g, 'leg1')
        await g.click('#view .back'); await g.wait_for_timeout(700); ok('back: the route screen, and the blue line is gone', await ev("!__masei.state.leg") and 'יוצאים לדרך' in await T())
        await g.click('#view [data-act=go]'); await until(g, "!!document.querySelector('#view [data-act=leggo]')"); await g.click('#view [data-act=leggo]'); await g.wait_for_timeout(2500); t = await T()
        ok('stage 1 of 2 is named, with what comes after', 'שלב 1 מתוך 2' in t and 'אחר כך' in t and 'ק"מ להתחלה' in t, t[:300]); ok('the buttons of the drive are on the screen', await ev("[...document.querySelectorAll('.navacts button')].every(e => { const r = e.getBoundingClientRect(); return r.bottom <= innerHeight && r.top > 0; })"))
        ok('the chosen route stays on the map in its own colour', await ev("__masei.state.sel") == 'saharonim-nekarot' and await ev("__map.queryRenderedFeatures().filter(f => f.source === 'ahead').length") > 0); await shot(g, 'leg2')
        left0 = await ev("+document.querySelector('#navLeft').textContent"); q = await ev("(() => { const f = __masei.state.leg.flat; return f[Math.floor(f.length * .3)]; })()"); await move(c, g, q); await move(c, g, q)
        ok('what is left to the start goes down', await ev("+document.querySelector('#navLeft').textContent") < left0)
        for k in range(8): await move(c, g, [q[0] + .012, q[1] + .012 + k * 3e-5])
        ok('off the way: worked out again, still stage 1, one blue line', await until(g, "__masei.state.nav && __masei.state.nav.off < 120", 30000) and 'שלב 1 מתוך 2' in await T() and await ev("__masei.state.leg === __masei.state.nav.r"), await ev("__masei.state.nav && __masei.state.nav.off"))
        await g.click('#navFabs [data-act=navall]'); await g.wait_for_timeout(1500); await shot(g, 'leg3')
        await g.reload(); await g.wait_for_timeout(6000); d = await ev("JSON.parse(localStorage.getItem('masei.navdraft') || 'null')"); ok('cut off on the way there: the route itself is what is offered to go on with', d and d['rid'] == 'saharonim-nekarot', d); await c.close()
        c, g = await page(HOME); ev = g.evaluate; await g.click('#view [data-act=go]'); await until(g, "!!document.querySelector('#view [data-act=leggo]')"); await g.click('#view [data-act=leggo]'); await g.wait_for_timeout(1500)
        L = await ev("(() => { const f = __masei.state.leg.flat, n = f.length; return [f[n - 60], f[n - 1]]; })()"); await move(c, g, L[0]); await move(c, g, L[1]); await move(c, g, L[1]); t = await g.inner_text('#view')
        ok('at the start stage 2 begins by itself, on the golden line', 'שלב 2 מתוך 2' in t and await ev("__masei.state.nav.r.id === 'saharonim-nekarot' && !__masei.state.nav.main && !__masei.state.leg"), t[:300]); await shot(g, 'leg4')
        r = await ev("(() => { const f = __masei.state.nav.r.flat; return [f[20], f[60]]; })()"); await move(c, g, r[0]); await move(c, g, r[1]); ok('and the drive goes on along it', await ev("__masei.state.nav.off < 60 && __masei.state.nav.s > 50"))
        for _ in range(3):
            if await ev("!!__masei.state.nav"): await g.click('[data-act=stop]'); await g.wait_for_timeout(500)
        ok('stopped cleanly', await ev("!__masei.state.nav && !__masei.state.leg")); await c.close()
        c, g = await page(HOME); ev = g.evaluate; await g.click('#view [data-act=go]'); await until(g, "!!document.querySelector('#view [data-act=legskip]')"); await g.click('#view [data-act=legskip]'); await g.wait_for_timeout(1800); ok('one can still start with the arrow alone', await ev("!!__masei.state.nav && !__masei.state.nav.main")); await c.close()
        m = None
        c, g = await page({'longitude': 34.92, 'latitude': 30.60}); m = await g.evaluate("(() => { const f = __masei.state.routes.find(r => r.id === 'saharonim-nekarot').flat; const D = p => Math.min(...f.map(q => Math.hypot((q[0] - p[0]) * 95000, (q[1] - p[1]) * 110600))), q = f[Math.floor(f.length / 2)]; for (const k of [.008, .012, .016, .02, .03]) for (const [a, e] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) { const p = [q[0] + a * k, q[1] + e * k]; if (D(p) > 500) return p; } return q; })()"); await c.set_geolocation({'longitude': m[0], 'latitude': m[1]}); await g.wait_for_timeout(800); await g.click('#view [data-act=go]'); await until(g, "!!document.querySelector('#view [data-act=leggo]')", 30000); await g.wait_for_timeout(800)
        ok('nearer to the middle: joining there is offered', await g.locator('#view [data-act=legjoin]').count() == 1, (await g.inner_text('#view'))[:400]); await g.click('#view [data-act=legjoin]'); await until(g, "!!document.querySelector('#view [data-act=leggo]')", 30000); t = await g.inner_text('#view'); ok('and worked out', 'של המסלול' in t and 'להגיע לתחילת המסלול' in t, t[:300]); await c.close()
        s = await page(HOME); c, g = s; f = await g.evaluate("__masei.state.routes.find(r => r.id === 'saharonim-nekarot').flat[3]"); await c.set_geolocation({'longitude': f[0], 'latitude': f[1]}); await g.wait_for_timeout(600); await g.click('#view [data-act=go]'); await g.wait_for_timeout(2500); ok('standing at the start: the drive begins at once, with no extra screen', await g.evaluate("!!__masei.state.nav && !__masei.state.nav.main && !__masei.state.nav.two")); await c.close()
        ok('no errors on the page', not errs, errs[:4]); await b.close()
    print('FAILED ' + str(len(bad)) if bad else 'ALL PASSED')
asyncio.run(main())
