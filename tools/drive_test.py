# A whole drive as on a phone: address -> way -> drive -> off the way -> worked out again; and reports from beginning to end, against a server that behaves like the real one.
# usage: python3 tools/drive_test.py URL [SHOTS_DIR]
import sys, asyncio, json, re, time
from playwright.async_api import async_playwright
URL = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None; bad = []; SRV = 'http://127.0.0.1:8799'
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(x)[:300] if x != '' else ''), flush=True)
    if not c: bad.append(n)
class Server:                                          # the rules of server/app.py for reports, in short
    def __init__(s): s.r, s.calls, s.down = {}, [], False
    async def __call__(s, route):
        q = route.request; path = q.url.split('8799')[1]; H = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
        if q.method == 'OPTIONS': return await route.fulfill(status=204, headers=H)
        if s.down: return await route.abort()
        b = json.loads(q.post_data or '{}'); s.calls.append((path, b)); code = 200
        if path == '/rep':
            o = s.r.get(b.get('id'))
            if 'v' in b: o and o['v'].append(b['v'])
            elif o and o['tok'] != b.get('tok'): code = 403
            elif b.get('del'): s.r.pop(b['id'], None)
            else: s.r[b['id']] = {**b, 'v': []}
        data = {'times': {}, 'notes': [], 'pts': [], 'go': [], 'reps': [{'id': i, 'k': x['k'], 'p': x['p'], 't': x['t'], 'y': sum(x['v'])} for i, x in s.r.items()]} if path == '/data' else {'ok': 1}
        await route.fulfill(status=code, headers=H, body=json.dumps(data))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def phone(srv, geo, w=360, h=660, store=None):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', geolocation=geo, permissions=['geolocation'] if geo else [], bypass_csp=True, service_workers='block')
            await c.route(SRV + '/**', srv); g = await c.new_page(); g.logs = []
            g.on('pageerror', lambda e: g.logs.append(str(e)[:300])); g.on('console', lambda m: g.logs.append(m.text[:300]) if 'MASEIERR' in m.text or 'MAPERR' in m.text else None)
            await g.add_init_script("if (!localStorage.getItem('masei.terms')) { localStorage.setItem('masei.reg', JSON.stringify({id:'aaaaaaaaaaaa',tok:'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',name:'x',t:4e12}));localStorage.setItem('masei.terms','2'); localStorage.setItem('masei.how','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true}); localStorage.setItem('masei.srv.test', JSON.stringify('" + SRV + "')); " + ''.join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(json.dumps(v))});" for k, v in (store or {}).items()) + " }")
            await g.goto(URL); await g.wait_for_timeout(4500); return c, g
        async def shot(g, n):
            if OUT: await g.wait_for_timeout(700); await g.screenshot(path=f'{OUT}/{n}.png')
        async def until(g, js, ms=30000):
            for _ in range(ms // 150):
                if await g.evaluate(js): return True
                await g.wait_for_timeout(150)
            return False
        text = lambda g: g.evaluate("document.querySelector('#view').innerText"); drawn = lambda g, l='rt-sel': g.evaluate(f"__map.queryRenderedFeatures({{layers: ['{l}']}}).length")
        S = Server(); A = {'latitude': 31.9417, 'longitude': 34.8432}; c, g = await phone(S, A); ev = g.evaluate
        # ---- the way, with no press on the location button first
        await ev("location.hash = '#p=31.9290,34.8600&n=יעד'"); await g.wait_for_timeout(1500); await shot(g, 'd1'); await g.click('#view [data-act=routeto]')
        ok('the way is worked out though the location button was never pressed', await until(g, "__masei.state.routes.some(r => r.temp)")); await g.wait_for_timeout(2200); ok('its line is on the map', await drawn(g) > 0); await shot(g, 'd2')
        await g.click('#view [data-act=go]'); await g.wait_for_timeout(3000); ok('and in the drive, with arrows along it', await drawn(g, 'ah') > 0 and await drawn(g, 'ah-arrow') > 0, [await drawn(g, 'ah'), await drawn(g, 'ah-arrow')])
        eta = await ev("[document.querySelector('#navEta').textContent, document.querySelector('#navMin').textContent]"); ok('the hour of arrival and the minutes left', bool(re.match(r'\d\d:\d\d$', eta[0])) and 'עוד' in eta[1], eta)
        ok('no talk of a file without heights', 'בקובץ' not in await text(g) and await ev("document.querySelector('#ride').hidden")); await shot(g, 'd3')
        for f in (0.1, 0.2): q = await ev(f"(() => {{ const r = __masei.state.nav.r, s = r.cum[r.cum.length - 1] * {f}; let i = 0; while (r.cum[i + 1] < s) i++; return r.flat[i]; }})()"); await c.set_geolocation({'longitude': q[0], 'latitude': q[1]}); await g.wait_for_timeout(1900)
        ok('what is behind turns grey', await drawn(g, 'rt-done') > 0); await shot(g, 'd4')
        # ---- a report in the drive
        await g.click('#view [data-act=report]'); await g.wait_for_timeout(500); n = await ev("document.querySelectorAll('#view .reps [data-rep]').length"); ok('twelve kinds to choose from', n == 12, n); await shot(g, 'd5')
        await g.click('#view [data-rep=slide]'); await g.wait_for_timeout(900); here = await ev("__masei.state.reports[0].p"); ok('it is marked where the vehicle is', abs(here[0] - q[0]) < 1e-4 and abs(here[1] - q[1]) < 1e-4, [here, q])
        ok('the report is on the map, above the vehicle', await drawn(g, 'reports') == 1); t = await text(g); ok('with a line that says so, to undo or to change', 'סומן: סחף או מפולת' in t and 'ביטול' in t and 'שינוי' in t); await shot(g, 'd6')
        ok('the line of the way is still there', await drawn(g, 'ah') > 0); await g.click('#navStrip [data-act=stripfix]'); await g.wait_for_timeout(300); await g.click('#view [data-repto=gate]'); await g.wait_for_timeout(500); ok('changed to another kind', await ev("__masei.state.reports.map(x => x.kind).join()") == 'gate' and await ev("!!document.querySelector('#navLeft')"))
        ok('nothing was sent, since sharing is off', not [x for x in S.calls if x[0] == '/rep'])
        xy = await ev("(() => { const p = __map.project(__masei.state.reports[0].p); return [p.x, p.y - 26]; })()"); await g.mouse.click(*xy); await g.wait_for_timeout(700); ok('a touch on it, in the drive, opens it', 'שער סגור' in await text(g) and 'מחיקת הדיווח' in await text(g), (await text(g))[:90]); await shot(g, 'd7')
        await g.click('#view [data-act=repdel]'); await g.wait_for_timeout(700); ok('deleted: from the list and from the map, and the drive goes on', await ev("__masei.state.reports.length") == 0 and await drawn(g, 'reports') == 0 and await ev("!!document.querySelector('#navLeft')"))
        # ---- off the way
        old = await ev("__masei.state.nav.r.id"); off = {'longitude': q[0] + 0.004, 'latitude': q[1] - 0.004}
        for k in range(6): await c.set_geolocation({'longitude': off['longitude'] + k * 2e-5, 'latitude': off['latitude']}); await g.wait_for_timeout(1300)
        ok('off the way: worked out again by itself', await until(g, f"__masei.state.nav && __masei.state.nav.r.id !== '{old}'", 15000)); await g.wait_for_timeout(1500); ok('the new line is drawn, the vehicle is on it, one way only', await drawn(g, 'ah') > 0 and await ev("__masei.state.nav.off") < 60 and await ev("__masei.state.routes.filter(r => r.dest).length") == 1, await ev("__masei.state.nav.off")); await shot(g, 'd8')
        await g.click('#navFabs [data-act=navall]'); await g.wait_for_timeout(1200); ok('the whole way at one touch, and a button back to the vehicle', await ev("!document.querySelector('#navCtr').hidden")); await shot(g, 'd9'); await g.click('#navCtr'); await g.wait_for_timeout(1300); ok('back to the vehicle', await ev("document.querySelector('#navCtr').hidden && !__masei.state.nav.free"))
        for _ in range(2):
            if await ev("!!__masei.state.nav"): await g.click('[data-act=stop]'); await g.wait_for_timeout(500)
        ok('after the drive nothing of it stays on the map', await ev("document.querySelector('#navFabs').hidden") and await drawn(g, 'rt-done') == 0)
        # ---- reports at home, shared
        home = "(() => { for (let i = 0; i < 6 && !document.querySelector('#view [data-act=newpt]'); i++) { const e = document.querySelector('#view .back'); if (e) e.click(); } })()"
        await ev("""localStorage.setItem('masei.reg', JSON.stringify({id:'aaaaaaaaaaaa',tok:'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',name:'בודק',t:Date.now()}));"""); await ev(home); await g.click('#view [data-act=report]'); await g.click('#view [data-opt=repShare]'); await g.wait_for_timeout(300); await g.click('#view [data-rep=gate]'); await g.wait_for_timeout(1200); ok('shared: it is on the server', len(S.r) == 1 and list(S.r.values())[0]['k'] == 'gate'); await shot(g, 'd10')
        i = list(S.r)[0]; await g.click('#view [data-act=repkind]'); await g.click('#view [data-repto=fence]'); await g.wait_for_timeout(900); ok('a change of kind reaches everyone', S.r[i]['k'] == 'fence')
        await g.click('#view [data-act=repmove]'); await g.wait_for_timeout(700); await g.mouse.click(180, 250); await g.wait_for_timeout(900); ok('moved on the map, and for everyone', S.r[i]['p'] != [round(x, 5) for x in here] and 'גדר' in await text(g) and await ev("__masei.state.pick == null"))
        S.down = True; await g.click('#view [data-act=repdel]'); await g.wait_for_timeout(700); ok('deleted with no reception: gone here, waits for the server', await ev("__masei.state.reports.length") == 0 and len(S.r) == 1)
        await g.reload(); await g.wait_for_timeout(4500); S.down = False; await ev("window.dispatchEvent(new Event('online'))"); await g.wait_for_timeout(5500); ok('and it goes off for everyone when reception is back, also after a restart', len(S.r) == 0, S.calls[-3:]); ok('no errors on this phone', not g.logs, g.logs[:3]); await c.close()
        # ---- the one that broke the app: a shared report on another phone
        S.r = {'ab12cd34ef': {'k': 'gate', 'p': [34.8432, 31.9400], 't': int(time.time()), 'tok': 'x', 'v': []}}; c, g = await phone(S, A); ev = g.evaluate; await g.wait_for_timeout(5000); await g.reload(); await g.wait_for_timeout(4500)
        ok('another phone, with the shared report kept, opens again and again', await ev("!!window.__map") and 'לא נפתחה' not in await text(g)); await ev("__map.jumpTo({center: [34.8432, 31.9370], zoom: 15})"); await g.wait_for_timeout(2500); xy = await ev("(() => { const p = __map.project([34.8432, 31.9400]); return [p.x, p.y - 26]; })()"); await g.mouse.click(*xy); await g.wait_for_timeout(800)
        t = await text(g); ok('it says it is someone else\'s and asks if it is still there', 'דיווח של משתמש, לא נבדק' in t and ('עדיין שם' in t or 'עדיין חסום' in t) and 'מחיקת' not in t, t.replace(chr(10), ' | ')[:1200]); await shot(g, 'd11'); await g.click('#view [data-act=repno]'); await g.wait_for_timeout(2500); ok('"gone": told to the server once, and off this map', S.r['ab12cd34ef']['v'] == [0] and await drawn(g, 'reports') == 0, [S.r['ab12cd34ef']['v'], await drawn(g, 'reports'), await ev("localStorage.getItem('masei.repgone')")]); ok('no errors on the other phone', not g.logs, g.logs[:3]); await c.close()
        # ---- a road far away, and rescue with no position
        c, g = await phone(S, A); ev = g.evaluate; await ev("location.hash = '#ln=ln-6d0a5f26e&d=0'"); await g.wait_for_timeout(2500); await g.click('#view [data-act=go]'); await g.wait_for_timeout(2500); ok('a drive on a road that is far away offers the way to it', 'קודם מגיעים, ואז המסלול' in await text(g) and 'Waze' in await text(g), (await text(g))[:120]); await shot(g, 'd12')
        ok('and works it out', await until(g, "!!__masei.state.leg", 40000)); ok('no errors', not g.logs, g.logs[:3]); await c.close()
        c, g = await phone(S, None); ev = g.evaluate; await g.click('#view [data-act=rescue]'); await g.wait_for_timeout(1200); m = await ev("document.querySelector('#rMsg').textContent"); ok('rescue with no position never sends the middle of the map', 'maps.google' not in m and 'עוד לא ידוע' in m, m[:90]); await shot(g, 'd13'); await c.close()
        c, g = await phone(S, A); ev = g.evaluate; await g.click('#view [data-act=rescue]'); ok('rescue finds the position by itself', await until(g, "/31\\.9417\\d,34\\.843/.test(document.querySelector('#rMsg').textContent)", 8000), await ev("document.querySelector('#rMsg').textContent")); await c.close(); await b.close()
    print('FAILED: ' + ', '.join(bad) if bad else 'ALL PASSED'); sys.exit(bool(bad))
asyncio.run(main())
