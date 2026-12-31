"""Who is in the car, the journey in the game, and those at home (0.26), with the real server code.  masa_test.py URL SERVER_DIR MASA_DIR"""
import os, sys, re, functools, threading, http.server
MD = sys.argv[3]; SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crew_test.py'), encoding='utf-8').read(); exec(SRC[:SRC.index('async def store(route)')])
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8790), functools.partial(Q, directory=MD)); threading.Thread(target=srv.serve_forever, daemon=True).start(); MU = 'http://127.0.0.1:8790/index.html'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def ctx(w=390, h=780, pos=None): 
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', **({'geolocation': {'latitude': pos[1], 'longitude': pos[0], 'accuracy': 9}, 'permissions': ['geolocation']} if pos else {})); await c.route(API + '/**', handle); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); return c, g
        rid = 'nekarot'; c, g = await ctx(pos=[34.69029, 30.95146]); await g.add_init_script(INIT + "window.__sent=[];navigator.share=async d=>{window.__sent.push(d.text||'file')};navigator.canShare=()=>true;"); await g.goto(URL); await g.wait_for_timeout(9000); ev = g.evaluate; V = "document.querySelector('#view').innerText"
        async def route():
            await ev("document.querySelector('[data-act=routes]').click()"); await g.wait_for_timeout(1000); await ev("document.querySelector('[data-route=\"mashura-ramon-akev\"]').click()"); await g.wait_for_timeout(1800)
        inj = lambda a: ev("a => { const b = document.createElement('button'); b.dataset.act = a; document.querySelector('#view').append(b); b.click(); }", a)      # since 0.35 the route shows one door to the group; the older kind of link still has to work for whoever holds one
        await route(); t = await ev(V); ok('on the route: one door, and the way out is still one touch', 'לא נוסעים לבד?' in t and await ev("!!document.querySelector('[data-act=go]')"))


        await inj('masa'); await g.wait_for_timeout(400); m = (await ev('window.__sent'))[-1]; U = re.search(r'https://matmon\S+', m).group(0); H = U[U.index('#'):]; ok('the link: short enough for WhatsApp, and says who holds the screen', len(U) < 1500 and 'לא אצל הנהג' in m, len(U)); print('link', len(U))
        await inj('live'); await g.wait_for_timeout(500); t = await ev(V); ok('before sharing: what it means and why', all(x in t for x in ('מה זה אומר', 'למה זה כדאי', '100 מטר', 'שש שעות')) and not app.query('LIVE')); await g.screenshot(path='/tmp/qa/w2.png')
        await ev("document.querySelector('[data-act=livego]').click()"); await g.wait_for_timeout(2500); L = app.query('LIVE'); m = (await ev('window.__sent'))[-1]; ok('it starts only now, and the link goes to whom he chooses', len(L) == 1 and '&v=' + L[0]['sk'] in m and 'השיתוף פועל' in await ev(V), m[:200]); HL = m[m.index('#r='):].split()[0]
        await ev("document.querySelector('[data-act=route]').click()"); await g.wait_for_timeout(700); await ev("document.querySelector('[data-act=go]').click()"); await g.wait_for_timeout(3500); ok('while driving he sees that home sees him', 'הבית רואה איפה אתם' in await ev(V)); await g.screenshot(path='/tmp/qa/w3.png')
        # the game, in the car
        P = await ev("(() => { const r = window.__masei.state.routes.find(x => x.id === 'mashura-ramon-akev'); return [r.flat[0], r.flat[Math.floor(r.flat.length * .12)], r.flat[Math.floor(r.flat.length * .5)]].map(q => [q[0], q[1]]); })()")
        c2, k = await ctx(pos=P[0]); await k.goto(MU + H); await k.wait_for_timeout(900); await k.screenshot(path='/tmp/qa/g1.png'); kv = k.evaluate; ok('the game opens on the same way', 'המסע שלנו' in await kv('document.body.innerText'))
        S = await kv('window.__masa.ST.map(q => q.k + Math.round(q.s) + (q.op ? q.op.map(o => o.n).join() : JSON.stringify(q.v)))'); c3, k2 = await ctx(360, 640, P[0]); await k2.goto(MU + H); await k2.wait_for_timeout(600); ok('two phones, the same journey, with no server', S == await k2.evaluate('window.__masa.ST.map(q => q.k + Math.round(q.s) + (q.op ? q.op.map(o => o.n).join() : JSON.stringify(q.v)))') and len(S) >= 8, S); print([x[:12] for x in S])
        await kv("document.querySelector('[data-w=\"0\"]').click(); document.querySelector('[data-w=\"2\"]').click(); document.querySelector('[data-a=car]').click()"); await k.wait_for_timeout(1500)
        got = {}
        for i in range(4000):
            t = await kv("(document.querySelector('#pan') || {}).innerText || ''")
            if await kv("!!document.querySelector('[data-a=next]')"): await kv("document.querySelector('[data-a=next]').click()"); continue
            for n, q in (('her', 'איזה מקום חסר'), ('spot', 'מי רואה ראשון'), ('far', 'כמה עוד נשאר'), ('eyes', 'חצי דקה'), ('speed', 'כמה מהר'), ('ask', 'שאלה לכל'), ('story', 'סיפור בהמשכים'), ('site', 'מקריא בקול')):
                if q in t and n not in got: got[n] = 1; await k.wait_for_timeout(600); await k.screenshot(path=f'/tmp/qa/g_{n}.png')
            if 'איזה מקום חסר' in t:
                await kv("(() => { const q = window.__masa.ST.find(q => !window.__masa.M.done.includes(q.i) && q.s <= window.__masa.M.s && q.k === 'her' && q.s > window.__masa.M.s - 1500) || {}; const b = [...document.querySelectorAll('.op')].find(b => q.x && b.textContent === q.x.h.n) || document.querySelector('.op:not([disabled])'); b.click(); })()"); await k.wait_for_timeout(650); continue
            if 'מי רואה' in t: await kv("[...document.querySelectorAll('.spot button')].slice(0, 3).forEach(b => b.click())"); await k.wait_for_timeout(500); continue
            if 'חצי דקה' in t: await kv("document.querySelector('[data-a=skip]').click()"); continue
            if await kv("!!document.querySelector('[data-a=far],[data-a=speed],[data-a=ok]')"): await kv("document.querySelector('[data-a=far],[data-a=speed],[data-a=ok]').click()"); continue
            s = await kv("(() => { const m = window.__masa, s = Math.min(m.TOT, m.M.s + 80); m.onPos(m.at(s), Date.now() + s * 60); return s / m.TOT; })()")
            if s >= 0.5 and 'mid' not in got: got['mid'] = 1; await k.wait_for_timeout(1100); await k.screenshot(path='/tmp/qa/g2.png')
            if s >= 1 and 'עברתם את כל' in await kv("(document.querySelector('#pan') || {}).innerText || ''"): break
        done = await kv('[window.__masa.M.done.length, window.__masa.ST.length]'); ok('the whole way: every stop opened by itself where it stands', done[0] == done[1], done + [i, await kv('JSON.stringify([window.__masa.M.s, window.__masa.TOT, window.__masa.ST.filter(q => !window.__masa.M.done.includes(q.i)).map(q => q.k + Math.round(q.s))])')]); print('kinds', sorted(got))
        await kv("document.querySelector('[data-a=fin]').click()"); await k.wait_for_timeout(500); await k.fill('#bst', 'העצירה על המעלה'); await k.wait_for_timeout(300); await k.screenshot(path='/tmp/qa/g3.png', full_page=True); open('/tmp/qa/g_pic.jpg', 'wb').write(__import__('base64').b64decode((await kv("document.querySelector('#pic').toDataURL('image/jpeg', .9)")).split(',')[1]))
        await k.reload(); await k.wait_for_timeout(500); ok('closed by mistake: the journey is kept', await kv('window.__masa.M.done.length') == done[0])
        # those at home
        c4, w = await ctx(360, 640); await w.goto(MU + HL); await w.wait_for_timeout(600); ok('the home link opens for home', 'מתחילים מהבית' in await w.evaluate('document.body.innerText')); lv = app.query('LIVE')[0]; app.T.update_item(Key={'pk': 'LIVE', 'sk': lv['sk']}, UpdateExpression='SET p = :p', ExpressionAttributeValues={':p': [app.Decimal('%.3f' % x) for x in P[2]]}); await w.evaluate("document.querySelector('[data-a=home]').click()"); await w.wait_for_timeout(5500); s = await w.evaluate('window.__masa.M.s / window.__masa.TOT'); t = await w.evaluate('document.body.innerText'); ok('the jeep at home stands where the real one is', 0.2 < s < 0.9 and 'במקום האמיתי' in t, [s, t[:200]]); await w.screenshot(path='/tmp/qa/g4.png')
        await ev("document.querySelector('[data-act=livestop]').click()"); await g.wait_for_timeout(1200); ok('stopped by the driver: nothing is left at the server', not app.query('LIVE') and 'הבית רואה' not in await ev(V))
        c5, z = await ctx(360, 640); await z.goto(MU + H); await z.wait_for_timeout(500); await z.evaluate("document.querySelector('[data-a=home]').click()"); await z.wait_for_timeout(500); await z.evaluate("document.querySelector('[data-a=step]').click()"); await z.wait_for_timeout(5000); ok('at home with no live place: a touch moves on to the next stop', await z.evaluate("!!document.querySelector('[data-a=skip]')"))
        await z.goto(MU + '?x#r=abc'); await z.wait_for_timeout(400); ok('a broken link says what to do', 'לא שלם' in await z.evaluate('document.body.innerText'))
        for a, bb in ((320, 568), (844, 390), (1024, 768)):
            c6, y = await ctx(a, bb); await y.goto(MU + H); await y.wait_for_timeout(500); r1 = await y.evaluate("document.documentElement.scrollWidth <= innerWidth"); await y.evaluate("document.querySelector('[data-a=home]').click()"); await y.wait_for_timeout(300); await y.evaluate("document.querySelector('[data-a=free]').click()"); await y.wait_for_timeout(400); r2 = await y.evaluate("[document.documentElement.scrollWidth <= innerWidth, [...document.querySelectorAll('button,a')].every(e => e.getBoundingClientRect().height >= 43.5), document.querySelector('#map').getBoundingClientRect().height > 90]"); ok(f'{a}x{bb}: fits, touchable, and the map is there', r1 and all(r2), [r1, r2]); await y.screenshot(path=f'/tmp/qa/g_{a}.png')
        ok('no errors', not errs, errs[:4]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
