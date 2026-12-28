# Building a route from existing ones, changing a stretch, cutting, stops with hours; and nothing that is kept is ever lost.
# usage: python3 tools/edit_test.py URL [SHOTS_DIR]
import sys, asyncio, json
from playwright.async_api import async_playwright
URL = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(x)[:300] if x != '' else ''), flush=True)
    if not c: bad.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def phone(kv=None):
            c = await b.new_context(viewport={'width': 360, 'height': 700}, locale='he-IL', timezone_id='Asia/Jerusalem', service_workers='block'); g = await c.new_page(); g.logs = []
            g.on('pageerror', lambda e: g.logs.append(str(e)[:300])); g.on('console', lambda m: g.logs.append(m.text[:300]) if 'MASEIERR' in m.text or 'MAPERR' in m.text else None)
            await g.add_init_script("if (!localStorage.getItem('masei.terms')) { localStorage.setItem('masei.terms','2');" + ''.join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(json.dumps(v))});" for k, v in (kv or {}).items()) + "}"); await g.goto(URL); await g.wait_for_timeout(4500); return c, g
        async def until(g, js, ms=30000):
            for _ in range(ms // 150):
                if await g.evaluate(js): return True
                await g.wait_for_timeout(150)
            return False
        async def shot(g, n):
            if OUT: await g.wait_for_timeout(900); await g.screenshot(path=f'{OUT}/{n}.png')
        text = lambda g: g.evaluate("document.querySelector('#view').innerText"); km = lambda g: g.evaluate("+document.querySelector('#edKm').textContent"); ED = "__masei.state.plan.ed"
        async def at(g, s): return await g.evaluate(f"(() => {{ const r = {ED}.r; let i = 0; while (i < r.cum.length - 2 && r.cum[i + 1] < {s}) i++; return r.flat[i]; }})()")
        async def tap(g, ll, z=14.5): await g.evaluate(f"__map.jumpTo({{center: {json.dumps(ll)}, zoom: {z}, padding: {{top: 0, bottom: 200, left: 0, right: 0}}}})"); await g.wait_for_timeout(700); q = await g.evaluate(f"(() => {{ const p = __map.project({json.dumps(ll)}); return [p.x, p.y]; }})()"); await g.mouse.click(*q); await g.wait_for_timeout(700)
        c, g = await phone(); ev = g.evaluate
        await g.click('#view [data-act=plan]'); await g.click('#view [data-act=edpick]'); await g.fill('#edQ', 'ציר המצלעות'); await g.wait_for_timeout(1500); await shot(g, 'e1'); await g.click('#edList [data-edk]'); ok('starting from a road of the map', await until(g, "!!document.querySelector('#edKm')") and abs(await km(g) - 11.1) < .2, await km(g))
        await g.click('#view [data-act=edadd]'); await g.fill('#edQ', 'מעלה עקרבים'); await g.wait_for_timeout(700); await g.click('#edList [data-edk]'); ok('another is joined', await until(g, f"{ED}.segs.length === 2 && !{ED}.busy", 40000)); k2 = await km(g); await g.wait_for_timeout(1500); parts = await ev(f"{ED}.parts.length"); ok('with the way between them along the roads, in one line', 13 < k2 < 17 and parts == 1, [k2, parts]); await shot(g, 'e2')
        ok('the line is on the map', await ev("__map.queryRenderedFeatures({layers: ['rec-line']}).length") > 0)
        e0 = await ev(f"{ED}.r.flat[0]"); await g.click('#view [data-act=edflip]'); await until(g, f"JSON.stringify({ED}.r.flat[0]) !== '{json.dumps(e0, separators=(',', ':'))}'", 30000); ok('the joined piece can be turned around', await ev(f"{ED}.segs.length") == 2 and await ev(f"{ED}.r.flat[0]") != e0)
        await g.click('#view [data-act=edundo]'); await g.wait_for_timeout(300); ok('undo returns to one road', abs(await km(g) - 11.1) < .2, await km(g))
        await g.click('#view [data-act=edcut1]'); await tap(g, await at(g, 6000)); ok('the end is cut where it was touched', abs(await km(g) - 6) < .3, await km(g)); await g.click('#view [data-act=edcut0]'); await tap(g, await at(g, 1000)); ok('and the beginning', abs(await km(g) - 5) < .4, await km(g))
        await g.click('#view [data-act=edcut0]'); await tap(g, [35.3, 31.3]); ok('a touch away from the line changes nothing', 'קו המסלול' in await ev("document.querySelector('#toast').textContent")); await g.click('#view [data-act=edcancel]')
        await g.click('#view [data-act=edrev]'); await g.wait_for_timeout(300); await g.click('#view [data-act=edundo]'); await g.click('#view [data-act=edundo]'); await g.click('#view [data-act=edundo]'); ok('each step can be undone', abs(await km(g) - 11.1) < .2, await km(g))
        # another way for a stretch: leave, pass through a place that is on another road, return
        A = await at(g, 300); B = await at(g, 5200); via = await ev(f"(() => {{ const a = {json.dumps(A)}, b = {json.dumps(B)}; return [(a[0] + b[0]) / 2, 30.8955]; }})()"); await g.click('#view [data-act=edalt]'); await tap(g, A); ok('the change begins on the line', await ev(f"{ED}.taps.length") == 1); await tap(g, via); await tap(g, B); done = await until(g, f"!{ED}.busy && !{ED}.mode", 30000); t = await ev("document.querySelector('#toast').textContent"); ok('a stretch goes another way, or the app says that there is none and changes nothing', done and ('הוחלף' in t or 'לא השתנה' in t), t); await shot(g, 'e3')
        while await ev(f"{ED}.hist.length"): await g.click('#view [data-act=edundo]'); await g.wait_for_timeout(100)
        n0 = await ev("__masei.state.routes.length"); await g.click('#view [data-act=edadd]'); await g.fill('#edQ', 'מעלה עקרבים'); await g.wait_for_timeout(500); await g.click('#edList [data-edk]'); await until(g, f"{ED}.segs.length === 2 && !{ED}.busy", 40000); await g.click('#view [data-act=edsave]'); await g.fill('#edName', 'מסלול הבדיקה'); await g.click('#view [data-act=eddone]'); await g.wait_for_timeout(1500)
        ok('saved as a new route of mine, and drawn', await ev("document.querySelector('#view h2').textContent") == 'מסלול הבדיקה' and await ev("__masei.state.routes.length") == n0 + 1 and await ev("!__masei.state.plan") and await ev("__map.queryRenderedFeatures({layers: ['rt-sel']}).length") > 0)
        # stops
        await g.click('#view [data-stadd=coffee]'); await g.wait_for_timeout(300); mid = await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return r.flat[Math.floor(r.flat.length / 3)]; })()"); await tap(g, mid); ok('a coffee stop: the form knows what it is', await ev("document.querySelector('#view [data-st].on').dataset.st") == 'coffee' and await ev("document.querySelector('#ptMin').value") == '20'); await shot(g, 'e4')
        await g.fill('#ptNote', 'גל מביא גזייה'); await g.click('#view [data-act=ptsave]'); await g.wait_for_timeout(600); t = await text(g); ok('it stands in the timetable, with an hour', 'עצירות ולוח זמנים' in t and 'עצירת קפה' in t and 'גל מביא' in t, t[t.find('עצירות ולוח'):][:200].replace('\n', ' / '))
        end = lambda: ev("/סיום משוער: (\\d\\d:\\d\\d)/.exec(document.querySelector('#view').innerText)[1]"); a = await end(); await g.click('#view [data-stadd=food]'); mid = await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return r.flat[Math.floor(r.flat.length * 2 / 3)]; })()"); await tap(g, mid); await g.fill('#ptMin', '90'); await g.click('#view [data-act=ptsave]'); await g.wait_for_timeout(600); z = await end(); m = lambda s: int(s[:2]) * 60 + int(s[3:]); ok('ninety minutes of food move the end by ninety minutes', m(z) - m(a) == 90, [a, z])
        await ev("(() => { const e = document.querySelector('#depIn'); e.value = '07:00'; e.dispatchEvent(new Event('change', {bubbles: true})); })()"); await g.wait_for_timeout(500); ok('leaving an hour earlier moves everything', m(z) - m(await end()) == 60); await ev("document.querySelector('.deprow').scrollIntoView()"); await shot(g, 'e5')
        await ev("window.open = u => { window.__u = u; }; navigator.share = undefined"); await g.click('#view [data-act=stsend]'); u = await ev("decodeURIComponent(window.__u)"); ok('the timetable goes out as text, with the responsibility line', '☕' in u and '🍖' in u and '07:00' in u and 'באחריות המשתתף בלבד' in u, u[27:260].replace('\n', ' / '))
        # a copy keeps the stops, and the source stays as it was
        src = await ev("JSON.stringify(__masei.state.routes.find(x => x.id === __masei.state.sel).parts)"); sid = await ev("__masei.state.sel"); await g.click('#view [data-act=edit]'); await g.wait_for_timeout(900); await g.click('#view [data-act=edrev]'); await g.click('#view [data-act=edsave]'); await g.click('#view [data-act=eddone]'); await g.wait_for_timeout(1200); t = await text(g); ok('a changed copy takes the stops along, in their new order', 'עצירת קפה' in t and t.find('אוכל\n') < t.find('עצירת קפה\n') and await ev("__masei.state.sel") != sid); ok('and the source did not change', await ev(f"JSON.stringify(__masei.state.routes.find(x => x.id === '{sid}').parts)") == src)
        await g.reload(); await g.wait_for_timeout(4500); ok('all of it is there after a restart', await ev("__masei.state.routes.filter(r => r.mine).length") == 2 and await ev("__masei.state.pts.filter(x => x.st === 'coffee' && x.min === 20).length") == 2); ok('no errors', not g.logs, g.logs[:3]); await c.close()
        # what cannot be read stays where it is
        good = {'id': 'g1', 'name': 'טוב', 'rec': False, 'pts': [[35.2, 30.9, None], [35.21, 30.91, None], [35.22, 30.92, None]]}; odd = {'id': 'x9', 'name': 'ישן', 'pts': 'from another version'}
        c, g = await phone({'masei.mine': [good, odd]}); await g.click('#view [data-route=g1]'); await g.wait_for_timeout(700); await g.click('#view [data-act=edit]'); await g.wait_for_timeout(500); await g.click('#view [data-act=edrev]'); await g.click('#view [data-act=edsave]'); await g.click('#view [data-act=eddone]'); await g.wait_for_timeout(700)
        ids = await g.evaluate("JSON.parse(localStorage.getItem('masei.mine')).map(x => x.id)"); ok('a saved route that cannot be read is never written over', 'x9' in ids and 'g1' in ids and len(ids) == 3, ids); await c.close(); await b.close()
    print('FAILED: ' + ', '.join(bad) if bad else 'ALL PASSED'); sys.exit(bool(bad))
asyncio.run(main())
