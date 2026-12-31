"""The children's game when the leader drives with no route (0.44).  masa_open_test.py URL SERVER_DIR MASA_DIR"""
import os, sys, functools, threading, http.server
MD = sys.argv[3]; SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crew_test.py'), encoding='utf-8').read(); exec(SRC[:SRC.index('async def store(route)')])
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8791), functools.partial(Q, directory=MD)); threading.Thread(target=srv.serve_forever, daemon=True).start(); MU = 'http://127.0.0.1:8791/index.html'
def grp(b): x = app.handler({'requestContext': {'http': {'method': 'POST'}}, 'rawPath': '/grp', 'body': json.dumps(b)}, None); assert x['statusCode'] == 200, x; return json.loads(x['body'])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        G = grp({'new': 1, 'by': 'עידן', 'n': ''}); K = {'id': G['id'], 'key': G['key']}; j = grp({**K, 'do': 'inv', 'r': 'kid'}); I = j['inv'][-1]['i']
        P = lambda i: (34.79 + i * .0045, 31.70 + i * .0008)
        async def ctx(geo=True):
            c = await b.new_context(viewport={'width': 390, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', **({'geolocation': {'longitude': P(0)[0], 'latitude': P(0)[1], 'accuracy': 9}, 'permissions': ['geolocation']} if geo else {})); await c.route(API + '/**', handle); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); return c, g
        c, k = await ctx(); await k.goto(MU + f"#g={G['id']}.{I}"); await k.wait_for_timeout(2500); T = lambda: k.evaluate('document.body.innerText'); t = await T(); ok('the journey, and not another game', 'המסע שלנו' in t and 'מהדרך האמיתית שלכם' in t and 'מטמון הדרך: 12' not in t, t[:400]); await k.screenshot(path='/tmp/rt/mo0.png')
        await k.evaluate("document.querySelector('[data-w=\"2\"]').click()"); await k.evaluate("document.querySelector('[data-a=car]').click()"); await k.wait_for_timeout(1500); seen = []
        for i in range(1, 22):
            await c.set_geolocation({'longitude': P(i)[0], 'latitude': P(i)[1], 'accuracy': 9}); await k.wait_for_timeout(9500 if i < 3 else 9000)
            if await k.evaluate("!!document.querySelector('.turn')"):
                h = await k.evaluate("document.querySelector('.pop h2').innerText"); seen.append(h)
                if len(seen) == 1: await k.screenshot(path='/tmp/rt/mo1.png')
                await k.evaluate("(() => { const o = [...document.querySelectorAll('.op')]; if (o.length) o.forEach(x => x.click()); else (document.querySelector('[data-a=ok]') || document.querySelector('[data-a=speed]') || document.querySelector('[data-a=skip]')).click(); })()"); await k.wait_for_timeout(900); await k.evaluate("(document.querySelector('[data-a=next]') || {click(){}}).click()")
            if len(seen) >= 3: break
        t = await T(); ok('stops come up on the real way', len(seen) >= 3, seen); print(seen); o = await k.evaluate(f"JSON.parse(localStorage['masa.o.{G['id']}{I}'])"); ok('the line is the way that was driven', len(o['L']) > 8 and abs(o['L'][-1][0] - P(i)[0]) < .001, len(o['L'])); await k.wait_for_timeout(1200); await k.screenshot(path='/tmp/rt/mo2.png')
        n = len(o['st']); await k.reload(); await k.wait_for_timeout(1500); t = await T(); ok('opened again: all is there', 'עד עכשיו' in t, t[:300]); await k.evaluate("document.querySelector('[data-a=car]').click()"); await k.wait_for_timeout(1500); await k.evaluate("document.querySelector('[data-a=fin]').click()"); await k.wait_for_timeout(1200); await k.screenshot(path='/tmp/rt/mo3.png'); ok('the picture at the end', 'איזה מסע' in await T())
        # children who stayed at home: the jeep is where the leader really is
        c2, h = await ctx(False); await h.goto(MU + f"#g={G['id']}.{I}"); await h.wait_for_timeout(2500); await h.evaluate("document.querySelector('[data-a=home]').click()"); await h.wait_for_timeout(1200); t = await h.evaluate('document.body.innerText'); ok('at home, before he set out', 'מחכים למיקום מהנהג' in t, t[:300])
        grp({**K, 'go': 1, 'p': list(P(3)), 'on': 1} if False else {**K, 'do': 'go'}); grp({**K, 'p': list(P(3))}); await h.wait_for_timeout(31000); t = await h.evaluate('document.body.innerText'); ok('the jeep is in its real place', 'במקום האמיתי' in t, t[:300]); await h.screenshot(path='/tmp/rt/mo4.png')
        ok('no errors', not errs, errs[:3]); await b.close(); print('RESULT', bad or 'all passed')
asyncio.run(main())
