#!/usr/bin/env python3
"""0.38: a possible stop up to 700 metres from the way, "for the next time", one question at the end of a drive, what is new around here and what happened after you, and the hour that was sent home.  usage: python3 tools/stops_test.py URL"""
import sys, asyncio, json, time
from playwright.async_api import async_playwright
URL = sys.argv[1]; API = 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'; bad = []; D = {'times': {}, 'notes': [], 'go': [], 'reps': [], 'calls': [], 'hid': [], 'rates': {}, 'passes': {}, 'pts': []}; CNT = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:600]}' if not c else ''), flush=True); None if c else bad.append(n)
async def handle(r):
    u = r.request.url; H = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    if r.request.method == 'OPTIONS': return await r.fulfill(status=204, headers=H)
    if u.endswith('/count') or u.endswith('/cnt'): CNT.append(r.request.post_data or '')
    await r.fulfill(status=200, headers=H, body=json.dumps(D if '/data' in u else {'ok': 1}))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); er = []
        c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, permissions=['geolocation'], geolocation={'longitude': 35.2, 'latitude': 31.4}, service_workers='block'); await c.route(API + '/**', handle); g = await c.new_page(); g.on('pageerror', lambda e: 'localStorage' in str(e) or er.append(str(e)))
        await g.add_init_script(f"try {{ localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.srv.test',JSON.stringify('{API}')); }} catch (e) {{}} window.__said=[]; Object.defineProperty(navigator,'share',{{value:async d=>{{(window.__sent=window.__sent||[]).push(d.text)}},configurable:true}});")
        ev = g.evaluate; act = lambda a, i=0: ev("([a, i]) => { const e = document.querySelectorAll(`[data-act=${a}]`)[i]; if (e) e.click(); return !!e; }", [a, i]); card = lambda: ev("(e => e.hidden ? '' : e.innerText)(document.querySelector('#navCard'))"); txt = lambda: ev("document.querySelector('#view').innerText"); ls = lambda k: ev(f"JSON.parse(localStorage['{k}'] || 'null')")
        async def go(q, w=250): await c.set_geolocation({'longitude': q[0], 'latitude': q[1], 'accuracy': 6}); await g.wait_for_timeout(w)
        await g.goto(URL + '#t=yair-plutit'); await g.wait_for_timeout(5000)
        F = await ev("(() => { const r = __masei.state.routes.find(x => x.id === 'yair-plutit'), o = []; for (let i = 0; i < r.flat.length; i++) if (!o.length || r.cum[i] - o[o.length - 1][2] > 60) o.push([r.flat[i][0], r.flat[i][1], r.cum[i]]); return o; })()")
        await go(F[0], 500); a = await act('go'); await g.wait_for_timeout(2500); ok('the drive began', await ev('!!__masei.state.nav'), [a, (await txt())[:600], await ev("document.querySelector('#toast').innerText"), er])
        for q in F[:6]: await go(q)
        await g.wait_for_timeout(6000); N = await ev("(__masei.state.nav.ns || []).map(o => [o.name, Math.round(o.d), Math.round(o.s), o.note])"); ok('places up to 700 metres were found', len(N) > 5 and max(x[1] for x in N) > 400 and max(x[1] for x in N) <= 700, N); ok('no nameless ones and no climbs', not any(x[0] in ('מצד', 'סביל') or x[0].startswith('מעלה ') for x in N), N)
        seen = None; await ev("__masei.state.nav.t0 -= 30000")
        for q in [f for f in F if 8400 < f[2] < 8700] + [f for f in F if 8900 < f[2] < 10100]:
            await act('tipx'); await go(q, 2600); t = await card()
            if 'עצירה אפשרית' in t: seen = t; break
        ok('a possible stop is told ahead', seen and 'בעוד' in seen, [seen, N]); print('   ', (seen or '').replace('\n', ' | ')); await g.screenshot(path='/tmp/rt/st1.png')
        ok('how far it is by road, and two answers', seen and 'לפעם הבאה' in seen and ('נסיעה לשם' in seen or 'ממש ליד הדרך' in seen or 'אין לשם דרך' in seen), seen); ok('never "recommended"', seen and 'מומלץ' not in seen); ok('the guidance is not covered', await ev("document.querySelector('#navCard').getBoundingClientRect().top >= document.querySelector('#navTop').getBoundingClientRect().bottom")); nm = await ev("document.querySelector('#navCard b').textContent")
        await act('nslater'); await g.wait_for_timeout(400); L = await ls('masei.later'); ok('kept for the next time', L and L[0]['name'] == nm, L); ok('not told again for two weeks', len(await ls('masei.nsold') or {}) == 1); at = await ev("__masei.state.nav.s")
        for q in [f for f in F if at < f[2] < at + 900]: await go(q, 250)
        ok('nothing more right after it', 'עצירה אפשרית' not in await card())
        # going there: the closest that a road leads to
        await ev("__masei.state.nav.nsAt = 0; __masei.state.nav.nsS = -1e6; document.querySelector('#toast').hidden = true"); got = False; far = [f for f in F if f[2] > 25000]
        for q in far[60:]:
            await go(q, 900); t = await card()
            if 'עצירה אפשרית' in t:
                print('   ', t.replace('\n', ' | '))
                if 'לנסוע לשם' in t: got = True; break
                await act('tipx'); await ev("__masei.state.nav.nsAt = 0; __masei.state.nav.nsS = -1e6")
            elif t: await act('tipx')
        ok('one that is off the way, with a way to it', got)
        if got:
            await act('nsgo'); await g.wait_for_timeout(5000); n = await ev("(() => { const n = __masei.state.nav; return n && { back: n.back, main: n.main && n.main.id, f: n.r.flat.map(q => [q[0], q[1]]) }; })()"); ok('it leads there, and the route waits', n and n['back'] == 'pt' and n['main'] == 'yair-plutit', n and [n['back'], n['main']])
            if n and n['back'] == 'pt':
                f = n['f']
                for q in f[::max(1, len(f) // 40)] + [f[-1]]: await go(q, 200)
                await go([f[-1][0] + 1e-6, f[-1][1]], 1500); m = await ev("(() => { const n = __masei.state.nav; return n && [n.r.id, !!n.main]; })()"); ok('there: back to the route by itself', m == ['yair-plutit', False], m)
        await act('stop'); await g.wait_for_timeout(600); await act('stop'); await g.wait_for_timeout(5000); t = await txt(); ok('at the end: what he wanted to see', 'רציתם לראות' in t and nm in t, t[:700]); ok('one question about what is missing on this way', 'צילמתם ליד' in t and t.count('צילמתם ליד') == 1, t[:900]); await g.screenshot(path='/tmp/rt/st2.png', full_page=False); await ev("document.querySelector('#tripAsk').scrollIntoView()"); await g.wait_for_timeout(300); await g.screenshot(path='/tmp/rt/st3.png')
        await act('home'); await g.wait_for_timeout(600); ok('the list is under "mine"', await ev("!!document.querySelector('#mp-mine [data-act=later]')")); await act('later'); await g.wait_for_timeout(400); ok('and it opens', nm in await txt()); await act('laterin'); await g.wait_for_timeout(500); ok('a place from it', nm in await txt())
        # a free drive
        await act('home'); await go([35.3510, 31.1300], 300); P = await ev("(() => { const r = __masei.state.routes.find(x => x.id === 'eshtaol-einkarem'), o = []; for (let i = 0; i < r.flat.length; i++) if (!o.length || r.cum[i] - o[o.length - 1][2] > 60) o.push([r.flat[i][0], r.flat[i][1], r.cum[i]]); return o; })()")
        await go(P[0], 500); await ev("localStorage.setItem('masei.recHow', '1')"); await g.goto('about:blank'); await g.goto(URL); await g.wait_for_timeout(4000); fr = await ev("(e => { if (e) e.click(); return !!e; })(document.querySelector('[data-act=freego], [data-act=free], [data-act=record]'))"); await g.wait_for_timeout(2500); ok('a drive with no route', await ev("!!__masei.state.rec"), fr); fs = None
        if await ev("!!__masei.state.rec"):
            await ev("__masei.state.rec.t0 -= 30000")
            for q in P[:90]:
                await act('tipx'); await go(q, 1500); t = await card()
                if 'עצירה אפשרית' in t: fs = t; break
            ok('a possible stop with no route too', fs and 'מכם' in fs, fs); print('   ', (fs or '').replace('\n', ' | ')); await g.screenshot(path='/tmp/rt/st4.png')
            if fs and 'לנסוע לשם' in fs: await act('nsgo'); await g.wait_for_timeout(4000); ok('a blue line to it', await ev("!!__masei.state.leg && !!__masei.state.rec.leg"))
            await act('recstop'); await g.wait_for_timeout(1500); ok('and no line is left after it', not await ev("!!__masei.state.leg"))
        # what is new, and what happened after you
        now = int(time.time()); mine = 'a1b2c3d4e5'; rep = 'b1b2c3d4e5'; here = P[0]
        await ev("([p, r, h]) => { localStorage.setItem('masei.pts', JSON.stringify([{id:'pz', name:'הבור שלי', note:'', p:h, t:Date.now(), media:[], pub:{id:p, tok:'x'.repeat(32), by:'בדיקה'}}])); localStorage.setItem('masei.reports', JSON.stringify([{id:r, tok:'0'.repeat(32), kind:'gate', p:h, t:Date.now() - 36e5, sh:1}])); }", [mine, rep, here[:2]])
        D['reps'] = [{'id': rep, 'k': 'gate', 'p': here[:2], 't': now - 3600, 'y': 0, 'u': now + 86400 * 5}]; await g.goto('about:blank'); await g.goto(URL); await g.wait_for_timeout(9000); ok('the first answer is only remembered: nothing is "new"', await ls('masei.news') is None and bool(await ls('masei.snap')), await ls('masei.news'))
        D['reps'][0]['y'] = 1; D['reps'].append({'id': 'c1b2c3d4e5', 'k': 'mud', 'p': [here[0] + .05, here[1]], 't': now, 'y': 0, 'u': now + 86400 * 5}); D['pts'] = [{'id': mine, 'name': 'הבור שלי', 'note': '', 'by': 'בדיקה', 'p': here[:2], 'm': '2026-12', 'med': []}, {'id': 'd1b2c3d4e5', 'name': 'תצפית חדשה', 'note': 'יפה', 'by': 'דנה', 'p': [here[0] + .1, here[1]], 'm': '2026-12', 'med': [{'n': '01234567', 'v': 0}]}, {'id': 'e1b2c3d4e5', 'name': 'רחוקה מאוד', 'note': '', 'by': '', 'p': [34.95, 29.6], 'm': '2026-12', 'med': []}]; D['passes'] = {'r:eshtaol-einkarem': [1, 1, '2026-12', 1, []]}
        await ev("(d => { d.t = 1; localStorage.setItem('masei.srv', JSON.stringify(d)); })(JSON.parse(localStorage['masei.srv']))"); await g.goto('about:blank'); await g.goto(URL); await g.wait_for_timeout(9000); W = await ls('masei.news') or []; ks = sorted(x['k'] for x in W); ok('what changed is told apart: mine and others', ks == ['me-pt', 'me-rep', 'pass', 'pt', 'rep'], W); ok('nothing from far away', not any('רחוקה' in x['n'] for x in W))
        h = await ev("(document.querySelector('#homeCard') || {}).innerText || ''"); ok('the home card says it, what happened after you first', 'מה קרה אחריכם' in h, h); await g.screenshot(path='/tmp/rt/st5.png'); await act('news'); await g.wait_for_timeout(2500); t = await txt(); ok('the screen of what is new', all(w in t for w in ['מה קרה אחריכם', 'הבור שלי', 'תצפית חדשה', 'לשלוח לחברים']), t[:900]); await g.screenshot(path='/tmp/rt/st6.png'); await act('newsshare'); s = (await ev("window.__sent || []") or [''])[-1]; ok('ready to send', 'מה חדש בשטח' in s and 'http' in s, s)
        i = await ev("[...document.querySelectorAll('[data-act=newsgo]')].findIndex(e => /תצפית חדשה/.test(e.textContent))"); await act('newsgo', i); await g.wait_for_timeout(700); t = await txt(); ok('one of them opens, and back to the list', 'תצפית חדשה' in t and 'חזרה לרשימה' in t, t[:300]); await act('news'); await g.wait_for_timeout(500); await act('home'); await g.wait_for_timeout(500); h = await ev("(document.querySelector('#homeCard') || {}).innerText || ''"); ok('once seen, the first card is as before', 'אחריכם' not in h and 'חדש באזור' not in h, h)
        # the hour that was sent home
        await ev("localStorage.setItem('masei.thsaid', JSON.stringify({ back: Date.now() + 6e5, t: Date.now() - 36e5, n: 'נחל עדשה' }))"); await g.goto('about:blank'); await g.goto(URL); await g.wait_for_timeout(3500); t = await txt(); ok('the hour that was promised at home', 'אמרתם בבית: עד' in t and 'חזרנו, להודיע' in t, t[:400]); await g.screenshot(path='/tmp/rt/st7.png'); await act('thmore'); await g.wait_for_timeout(500); s = (await ev("window.__sent || []") or [''])[-1]; ok('running late: a new hour is sent', 'מתעכבים' in s and 'מודיעים עד' in s, s); ok('and the reminder waits for it', 'אמרתם בבית' not in await txt())
        await ev("(x => { x.back = Date.now() - 6e4; localStorage.setItem('masei.thsaid', JSON.stringify(x)); })(JSON.parse(localStorage['masei.thsaid']))"); await g.goto('about:blank'); await g.goto(URL); await g.wait_for_timeout(3000); await act('backhome'); await g.wait_for_timeout(500); s = (await ev("window.__sent || []") or [''])[-1]; ok('we are back: said, and gone', 'סיימנו את הנסיעה והכול בסדר' in s and await ls('masei.thsaid') is None and 'אמרתם בבית' not in await txt(), s)
        ok('no errors', not er, er[:3]); await b.close(); print('RESULT', 'all passed' if not bad else bad)
asyncio.run(main())
