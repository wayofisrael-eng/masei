"""Other ways, the way back to a route, and a detour round a hard stretch (0.22).  ways_test.py URL"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''): print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:400]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(lon, lat):
            c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', has_touch=True, service_workers='block', permissions=['geolocation'], geolocation={'longitude': lon, 'latitude': lat, 'accuracy': 8}); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
            await g.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true})"); return c, g
        V = "document.querySelector('#view').innerText"
        async def until(g, js, s=60):
            for _ in range(s * 4):
                if await g.evaluate(js): return True
                await g.wait_for_timeout(250)
            return False
        # 1. other ways to a place, before the drive and in it
        c, g = await page(34.8330, 31.9430); ev = g.evaluate; await g.goto(URL + '#p=31.6126,34.8940&n=בית_גוברין'); await g.wait_for_timeout(6000); await g.click('[data-act=route-to],[data-act=routeto],[data-act=goto],[data-act=toroute],[data-act=go]')
        ok('the way to the place is worked out', await until(g, "!!document.querySelector('#altWays')")); k = await until(g, "!!document.querySelector('#altWays .row')", 40); ok('and under it other ways, with time, length and dirt', k and 'ק"מ' in await ev("document.querySelector('#altWays').innerText"), await ev(V)); print('  ', (await ev("(document.querySelector('#altWays') || {innerText: ''}).innerText")).replace(chr(10), ' | '))
        ok('they are drawn on the map', await ev("!!(__masei.state.leg && __masei.state.leg.alts && __masei.state.leg.alts.length)")); await g.screenshot(path='/tmp/qa/w1.png')
        if k:
            km = await ev("__masei.state.routes.find(r => r.temp).km"); await g.click('#altWays .row'); await g.wait_for_timeout(1500); km2 = await ev("__masei.state.routes.find(r => r.temp).km"); ok('one touch changes to it', km != km2, (km, km2)); ok('and the first one is still offered', await until(g, "!!document.querySelector('#altWays .row')", 20))
        await ev("[...document.querySelectorAll('#view [data-act]')].find(e => /יוצאים|מתחילים/.test(e.textContent)).click()"); ok('the drive begins', await until(g, "!!__masei.state.nav", 20)); await g.wait_for_timeout(1500); await ev("document.querySelector('[data-act=altsnav]').click()"); ok('in the drive: "other ways", and staying', await until(g, "!!document.querySelector('[data-act=altstay]')", 60), await ev(V))
        if await ev("!!document.querySelector('[data-act=altstay]')"):
            await g.screenshot(path='/tmp/qa/w2.png'); a = await ev("__masei.state.nav.r.id"); await g.click('[data-act=altgo]'); await g.wait_for_timeout(1200); ok('the drive goes on along the other way', await ev("!!__masei.state.nav && !!document.querySelector('.navbar')") and a != await ev("__masei.state.nav.r.id"))
        await c.close()
        # 2. off a planned route: the way back is offered, driven, and handed over
        c, g = await page(34.80, 30.60); ev = g.evaluate; await g.goto(URL); await g.wait_for_timeout(5000)
        P = await ev("(() => { const out = []; for (const r of __masei.state.routes) { for (let f = 0.1; f < 0.8; f += 0.1) { const s = r.cum[r.cum.length - 1] * f; let i = 0; while (r.cum[i + 1] < s) i++; out.push([r.id, r.flat[i][0], r.flat[i][1], i]); } } return out; })()"); q = next(x for x in P if x[0] == 'mashura-ramon-akev'); await c.set_geolocation({'longitude': q[1], 'latitude': q[2], 'accuracy': 8})
        await ev("location.hash = '#t=mashura-ramon-akev'"); await g.wait_for_timeout(1500); await ev("[...document.querySelectorAll('#view [data-act]')].find(e => /יוצאים לדרך/.test(e.textContent)).click()"); await until(g, "!!__masei.state.nav", 20); await g.wait_for_timeout(1200)
        found = False
        for dx, dy in ((0.012, 0), (-0.012, 0), (0, 0.012), (0.02, 0.01)):
            for k in range(9): await c.set_geolocation({'longitude': q[1] + dx + k * 2e-5, 'latitude': q[2] + dy, 'accuracy': 8}); await g.wait_for_timeout(700)
            found = await until(g, "!!(__masei.state.strip && __masei.state.strip.t === 'join') || !!(__masei.state.nav && (__masei.state.nav.main || __masei.state.nav.wild))", 25)
            print('   off:', dx, dy, found, await ev("JSON.stringify([__masei.state.strip, !!__masei.state.nav.main, __masei.state.nav.wild, document.querySelector('#navText').innerText])"))
            if found: break
            await ev("__masei.state.nav.reT = 0")
        ok('off the route: a way back is offered', found, await ev(V)); await g.screenshot(path='/tmp/qa/w3.png')
        if found and not await ev("!!__masei.state.nav.wild"):      # on open ground there is no way to lead along: tools/away_test.py checks that case to its end
            await ev("(document.querySelector('[data-act=offgo]') || {click(){}}).click()"); await until(g, "!!(__masei.state.nav && __masei.state.nav.main)", 25); ok('one touch, and the drive leads back to it', 'חזרה למסלול' in await ev(V) and await ev("!!__masei.state.nav.main")); L = await ev("__masei.state.nav.r.flat.map(p => [p[0], p[1]])")
            for z in L[::max(1, len(L) // 25)] + [L[-1]] * 3: await c.set_geolocation({'longitude': z[0], 'latitude': z[1], 'accuracy': 8}); await g.wait_for_timeout(500)
            ok('on the route again: the drive goes on along it', await until(g, "!!__masei.state.nav && !__masei.state.nav.main && __masei.state.nav.r.id === 'mashura-ramon-akev'", 8))
        # 3. a hard stretch ahead: where the map has a way round it, it is offered
        got = None
        for i, x in enumerate([x for x in P if x[0] != 'adasha'][:60]):
            r = await ev("""([id, i]) => { const r = __masei.state.routes.find(q => q.id === id), g = (r.gr && r.gr.runs || []).filter(x => x[2] >= 4 && x[0] > 1500); return g.map(x => { const s = x[0] - 1200; let i = 0; while (r.cum[i + 1] < s) i++; return [r.flat[i][0], r.flat[i][1]]; }); }""", [x[0], x[3]]) if x[0] not in [y[0] for y in P[:i]] else []
            for z in r[:6]:
                await ev("__masei.state.nav && document.querySelector('.stop') && (document.querySelector('.stop').click(), document.querySelector('.stop') && document.querySelector('.stop').click())"); await g.wait_for_timeout(300); await c.set_geolocation({'longitude': z[0], 'latitude': z[1], 'accuracy': 8}); await ev(f"location.hash = '#t={x[0]}'"); await g.wait_for_timeout(900)
                await ev("(e => e && e.click())([...document.querySelectorAll('#view [data-act]')].find(e => /יוצאים לדרך/.test(e.textContent)))"); await g.wait_for_timeout(1200)
                for k in range(3): await c.set_geolocation({'longitude': z[0] + k * 1e-5, 'latitude': z[1], 'accuracy': 8}); await g.wait_for_timeout(900)
                if await until(g, "!!(__masei.state.strip && __masei.state.strip.t === 'byp')", 5): got = x[0]; break
            if got: break
        ok('a way round a hard stretch is offered', bool(got)); print('  ', got, (await ev(V)).replace(chr(10), ' | ')[:200]); await g.screenshot(path='/tmp/qa/w4.png')
        if got:
            await ev("(document.querySelector('[data-act=offgo]') || {click(){}}).click()"); await until(g, "!!(__masei.state.nav && __masei.state.nav.main)", 25); ok('one touch, and it leads round', 'מעקף' in await ev(V)); ok('with no hard stretch in it', await ev("!__masei.state.nav.r.wk.parts.some(q => q[1] === 0 && q[2] >= 4 && q[0] > 60)"))
        ok('no errors', not errs, errs[:3]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
