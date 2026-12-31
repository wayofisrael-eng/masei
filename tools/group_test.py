"""0.35: one drive, one leader: the leader's page, a link for each kind, who opened, who joined, the order of the vehicles, home and the children, and driving with no route.  group_test.py URL SERVER_DIR"""
import os, sys, time, subprocess, re
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(os.path.join(HERE, 'crew_test.py'), encoding='utf-8').read(); exec(SRC[:SRC.index('async def store(route)')])
subprocess.run([sys.executable, os.path.join(HERE, 'masa_build.py'), '/tmp/rt/masa.html'], check=True); MASA = open('/tmp/rt/masa.html', encoding='utf-8').read()
AXE = open('/home/claude/navapp/build/heb/node_modules/axe-core/axe.min.js', encoding='utf-8').read(); seen = []
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(who, at=(34.80, 30.60), init=INIT, w=390, h=800, scheme='light', go=''):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', color_scheme=scheme, geolocation={'longitude': at[0], 'latitude': at[1], 'accuracy': 9}, permissions=['geolocation'])
            async def masa(rt): await rt.fulfill(status=200, content_type='text/html; charset=utf-8', body=MASA)
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(who + ' ' + str(e))); await c.route(API + '/**', handle); await c.route('https://matmon.wayofisrael.co.il/masa/**', masa); await g.add_init_script(init + "Object.defineProperty(navigator,'share',{value:async d=>{(window.__sent=window.__sent||[]).push(d.text)},configurable:true});"); await g.goto(go or URL); await g.wait_for_timeout(6500 if not go or go.startswith(URL) else 2500); return g, c
        V = "document.querySelector('#view').innerText"; T = lambda g: g.evaluate(V)
        act = lambda g, a, v=None: g.evaluate("([a, v]) => { const e = [...document.querySelectorAll(`[data-act=${a}]`)].find(q => v == null || q.dataset.v === v); if (!e) throw new Error('no ' + a); e.click(); }", [a, v])
        async def until(g, e, s=20):
            for _ in range(int(s * 4)):
                try:
                    if await g.evaluate(e): return True
                except Exception: pass
                await g.wait_for_timeout(250)
            return False
        async def axe(z, name, sel='#view'):
            for th in (('day', 'night') if sel == '#view' else ('',)):
                if th: await z.evaluate("t => { if (!document.body.classList.contains(t)) __masei.flip(); }", th); await z.wait_for_timeout(450)
                await z.evaluate(AXE); v = await z.evaluate("s => axe.run(document.querySelector(s), {resultTypes: ['violations']}).then(r => r.violations.map(v => v.id + ': ' + v.nodes[0].html.slice(0, 200)))", sel); ok(f'accessibility, {name} {th}', not v, v)
        g, c = await page('leader'); t = await T(g); ok('home: driving with no route, and leading a group, are on the first screen', 'נוסעים עכשיו, בלי מסלול' in t and 'מובילים קבוצה' in t, t[:500]); await g.screenshot(path='/tmp/rt/g0.png')
        await g.evaluate("location.hash = '#t=mashura-ramon-akev'"); await g.wait_for_timeout(2500); ok('on a route: one door', 'לא נוסעים לבד?' in await T(g)); await g.evaluate("document.querySelector('#whoBox').scrollIntoView({block:'center'})"); await g.screenshot(path='/tmp/rt/g1.png')
        await act(g, 'grp'); await g.wait_for_timeout(400); t = await T(g); ok('who is with you: four kinds', all(x in t for x in ('עוד רכבים', 'מישהו מנווט לידי', 'ילדים ברכב', 'מחכים לנו בבית')), t); 
        for w in ('car', 'nav', 'kid', 'home'): await act(g, 'grpw', w)
        await axe(g, 'who is with you'); await g.fill('#gBy', 'עידן'); await g.screenshot(path='/tmp/rt/g2.png'); await act(g, 'grpnew'); ok('the page of the leader', await until(g, "/הקבוצה שלי/.test(document.querySelector('#view h2').innerText)")); await g.wait_for_timeout(600); t = await T(g)
        ok('four links wait to be sent, and it says so', t.count('עוד לא נשלח') == 4 and 'נשארו 4 קישורים לשלוח' in t, t); await g.screenshot(path='/tmp/rt/g3.png')
        L = {}
        for r in ('car', 'nav', 'kid', 'home'):
            i = await g.evaluate("r => JSON.parse(localStorage.getItem('masei.grpS')).inv.find(x => x.r === r).i", r); await act(g, 'grpsend', i); await g.wait_for_timeout(500); m = await g.evaluate("window.__sent.at(-1)"); L[r] = re.search(r'https://\S+#g=\S+', m)[0]; print('   ', r, '|', m.replace('\n', ' / '))
        ok('each one gets words and a link of his own kind', len(set(L.values())) == 4 and '/masei/' in L['car'] and '/masei/' in L['nav'] and '/masa/' in L['kid'] and '/masa/' in L['home'], L); t = await T(g); ok('sent, not opened yet, with a reminder', t.count('עוד לא נפתח') == 4 and t.count('תזכורת') == 4, t); await g.screenshot(path='/tmp/rt/g4.png')
        await act(g, 'grpcars', '1'); await g.wait_for_timeout(100); await act(g, 'grpcars', '1'); await g.wait_for_timeout(1500); ok('two vehicles are expected', 'חסרים 2 רכבים' in await T(g), await T(g))
        loc = lambda u: URL + '#' + u.split('#')[1]
        # ---- a vehicle, for the first time in the app
        d, dc = await page('dor', init=INIT.replace("localStorage.setItem('masei.terms'", "localStorage.setItem('masei.termsX'"), go=loc(L['car'])); f = await d.evaluate("document.querySelector('#first').hidden ? '' : document.querySelector('#first').innerText"); ok('a first visit: above the terms it says who invited and where to', 'עידן מזמין אתכם לנסוע יחד' in f, f[:200]); await d.screenshot(path='/tmp/rt/g5.png')
        if f: await d.click('#btnAgree'); await d.wait_for_timeout(2500)
        t = await T(d); ok('and then the invitation itself: who, where, what happens', 'עידן מזמין אתכם לנסוע יחד' in t and 'מצטרפים' in t and 'רק לרכבים של הקבוצה' in t, t); await d.screenshot(path='/tmp/rt/g6.png'); await axe(d, 'the invitation'); await d.fill('#gBy', 'דור'); await act(d, 'grpjoin'); ok('inside', await until(d, "/נוסעים עם עידן/.test(document.querySelector('#view').innerText)"), await T(d)); await d.wait_for_timeout(1500); await d.screenshot(path='/tmp/rt/g7.png')
        ok('the link is out of the address, so that a refresh does not ask again', await d.evaluate("location.hash") == ''); await axe(d, 'inside the group'); await act(d, 'grpopen'); await d.wait_for_timeout(2500); t = await T(d); ok('the route opens at a touch, and the group is on its screen', 'נוסעים עם עידן' in t and await d.evaluate("__masei.state.sel") == 'mashura-ramon-akev', t[:300]); await act(d, 'grpme'); await d.wait_for_timeout(500); await act(d, 'grprd'); await d.wait_for_timeout(900)
        a, ac = await page('avi', at=(34.79, 30.59), go=loc(L['car'])); await a.fill('#gBy', 'אבי'); await act(a, 'grpjoin'); await until(a, "/נוסעים עם עידן/.test(document.querySelector('#view').innerText)")
        n, nc = await page('nav', go=loc(L['nav'])); t = await T(n); ok('whoever navigates is told so', 'עידן מבקש שתנווטו' in t and 'המיקום שלכם לא נשלח' in t, t); await n.fill('#gBy', 'שירן'); await act(n, 'grpjoin'); await until(n, "/נוסעים עם עידן/.test(document.querySelector('#view').innerText)"); await n.wait_for_timeout(600); await n.screenshot(path='/tmp/rt/g8.png')
        # ---- home, and the children
        h, hc = await page('home', go=L['home']); await h.wait_for_timeout(1500); t = await h.inner_text('body'); ok('home: who, why, and that they have not left yet', 'עידן עוד לא יצא' in t and 'למה קיבלתם את זה' in t and 'אין הרשמה' in t, t[:400]); await h.screenshot(path='/tmp/rt/h0.png')
        k, kc = await page('kid', go=L['kid']); await k.wait_for_timeout(1500); t = await k.inner_text('body'); ok('the children: straight to the game', 'עידן שלח לכם משחק לדרך' in t and 'מי משחק' in t, t[:300]); await k.screenshot(path='/tmp/rt/k0.png')
        await g.wait_for_timeout(9000); t = await T(g); ok('the leader sees: two joined, one ready, home opened, the children opened', 'כולם הצטרפו: 2' in t and 'דור' in t and 'אבי' in t and 'מוכן' in t and t.count('עוד לא נפתח') == 0, t); await g.screenshot(path='/tmp/rt/g9.png', full_page=False); await g.evaluate("document.querySelector('#view').scrollTop = 420"); await g.wait_for_timeout(200); await g.screenshot(path='/tmp/rt/g10.png')
        await axe(g, 'the leader'); await axe(h, 'home', 'body'); s = await g.evaluate("JSON.parse(localStorage.getItem('masei.grpS')).m.find(x => x.n === 'אבי').id"); await act(g, 'grpsw', s); await g.wait_for_timeout(1200)
        # ---- on the way
        P = await g.evaluate("(() => { const r = __masei.state.routes.find(x => x.id === 'mashura-ramon-akev'), at = s => { let i = 0; while (r.cum[i + 1] < s) i++; return [r.flat[i][0], r.flat[i][1]]; }; return [0, 1, 2, 3, 4, 5, 6].map(k => at(3000 + k * 500)); })()")
        put = lambda cx, q: cx.set_geolocation({'longitude': q[0], 'latitude': q[1], 'accuracy': 8}); await put(c, P[4]); await put(dc, P[3]); await put(ac, P[0]); await g.wait_for_timeout(800)
        await act(g, 'grpgo'); ok('the leader sets out: the drive begins', await until(g, "!!__masei.state.nav")); await g.wait_for_timeout(1500); await d.wait_for_timeout(8500); t = await T(d); ok('the others hear that he left', 'הקבוצה בדרך' in t, t); 
        for z in (d, a): await act(z, 'grpride'); await until(z, "!!__masei.state.nav")
        for q in (0, 1):
            for z, cx, w in ((g, c, 4 + q), (d, dc, 3 + q), (a, ac, 0)): await put(cx, P[w])
            await g.wait_for_timeout(16500)
        t = await g.evaluate("(document.querySelector('#grpBar') || {innerText: ''}).innerText"); ok('over the figures: who is behind, and who is last', 'אחריכם: דור' in t and 'האחרון: אבי' in t, t); await g.screenshot(path='/tmp/rt/g11.png'); ok('the vehicles are on the map', await g.evaluate("document.querySelectorAll('.gcar').length") == 2)
        t = await a.evaluate("(document.querySelector('#grpBar') || {innerText: ''}).innerText"); ok('the last one is told he is last, and who is before him', 'אתם אחרונים' in t and 'דור' in t, t)
        await a.evaluate("[...document.querySelectorAll('[data-act=rescue]')][0].click()"); await a.wait_for_timeout(600); t = await T(a); ok('the rescue screen: the group first, and the request to Liri stays', 'הקבוצה שלכם קרובה יותר' in t and 'פתיחת וואטסאפ מול לירי' in t, t[:400]); await a.screenshot(path='/tmp/rt/g20.png'); await act(a, 'grphelp'); await a.wait_for_timeout(1200); ok('and it says that it was sent', 'נשלח לכל הרכבים' in await T(a)); await axe(a, 'rescue in a group')
        await g.wait_for_timeout(16500); t = await g.evaluate("document.body.innerText"); ok('the leader hears who needs help', 'צריך עזרה' in t, t[:300])
        await a.evaluate("document.querySelector('#view .back, #view [data-act=back], #view [data-act=home]').click()"); await a.wait_for_timeout(900)
        await act(a, 'grpin'); await a.wait_for_timeout(400); await a.screenshot(path='/tmp/rt/g12.png'); await axe(a, 'inside the drive'); await act(a, 'grpst', '3'); await a.wait_for_timeout(1000); ok('a word, and back to the road', await a.evaluate("!!document.querySelector('.navbar')")); ok('and it reaches the leader, over his drive', await until(g, "/חכו לנו/.test((document.querySelector('#navStrip') || {}).innerText || '')", 25), await T(g)); await g.screenshot(path='/tmp/rt/g13.png')
        await n.wait_for_timeout(1000); t = await T(n); ok('whoever navigates sees where all are', 'איפה כולם על המפה' in t and 'הודעה לכל הרכבים' in t, t); await n.evaluate("document.querySelector('#gX').value = 'עוצרים ליד העץ'"); await act(n, 'grpx'); await act(n, 'grpmap'); await n.wait_for_timeout(2500); await n.screenshot(path='/tmp/rt/g14.png')
        ok('home sees them on the way', await until(h, "/עידן בדרך/.test(document.body.innerText) && /ראינו את הרכב/.test(document.body.innerText)", 40), await h.inner_text('body')); await h.screenshot(path='/tmp/rt/h1.png'); t = await h.inner_text('body'); ok('and nothing about the others', 'דור' not in t and 'אבי' not in t); await h.set_viewport_size({'width': 320, 'height': 640}); ok('fits a small phone', await h.evaluate("document.documentElement.scrollWidth <= 320"))
        # ---- one stays behind
        await g.evaluate("(() => { const n = Date.now; Date.now = () => n() + 0; })()"); far = await until(g, "/רחוק מאחור|עומד/.test((document.querySelector('#navStrip') || {}).innerText || '')", 60); ok('a vehicle that stays behind is told to the leader by itself', far, await T(g)); await g.screenshot(path='/tmp/rt/g15.png')
        # ---- the end
        await act(g, 'grpin'); await g.wait_for_timeout(300); await act(g, 'grp'); await g.wait_for_timeout(600); await act(g, 'grpend'); await g.wait_for_timeout(1500); await until(d, "!document.querySelector('.gcar')", 25); ok('finished: nobody sees anybody', await d.evaluate("document.querySelectorAll('.gcar').length") == 0); ok('and home is told', await until(h, "/עידן סיים את הנסיעה/.test(document.body.innerText)", 40), await h.inner_text('body')); await h.screenshot(path='/tmp/rt/h2.png')
        # ---- with no route at all
        f, fc = await page('free', at=(34.95, 30.95), scheme='dark'); await act(f, 'freego'); await f.wait_for_timeout(2500); ok('one touch, and driving', await f.evaluate("!!(__masei.state.rec && __masei.state.rec.free) && !!document.querySelector('#recSpd')"), await T(f)); await f.screenshot(path='/tmp/rt/f1.png')
        for i in range(12): await fc.set_geolocation({'longitude': 34.95 + i * .0004, 'latitude': 30.95 + i * .0004, 'accuracy': 8}); await f.wait_for_timeout(350)
        await act(f, 'recstop'); await f.wait_for_timeout(1500); ok('at the end the way is kept, and can be driven again', 'נסיעה' in await f.evaluate("document.querySelector('#view h2').innerText"), await T(f))
        for z, nm in ((g, 'leader'), (d, 'member'), (f, 'free')): ok('nothing runs off the side: ' + nm, await z.evaluate("document.querySelector('#view').scrollWidth <= document.querySelector('#view').clientWidth + 1"))
        ok('no errors', not errs, errs); await b.close()
asyncio.run(main()); print('RESULT', bad or 'all passed'); sys.exit(1 if bad else 0)
