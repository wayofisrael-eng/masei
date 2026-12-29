"""Stars for places, the filter by stars, and what the search shows before a word is written (0.21), against the real server code.  rate_test.py URL SERVER_DIR"""
import os, sys
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crew_test.py'), encoding='utf-8').read(); exec(SRC[:SRC.index('async def store(route)')])
def post(b, p='/rate'): x = app.handler({'requestContext': {'http': {'method': 'POST'}}, 'rawPath': p, 'body': json.dumps(b)}, None); return json.loads(x['body'])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(init):
            c = await b.new_context(viewport={'width': 390, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', geolocation={'latitude': 30.82, 'longitude': 34.78, 'accuracy': 9}, permissions=['geolocation']); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
            await c.route(API + '/**', handle); await g.add_init_script(init); await g.goto(URL); await g.wait_for_timeout(9000); return g
        g = await page(INIT); ev = g.evaluate; V = "document.querySelector('#view').innerText"
        await g.click('#q'); await g.wait_for_timeout(2500); t = await ev(V); ok('before a word is written: what is near, and ideas', 'קרוב אליכם' in t and 'רעיונות לחיפוש' in t and 'מכתש רמון' in t, t[:400]); await g.screenshot(path='/tmp/qa/r1.png')
        await g.fill('#q', 'מצפה רמון'); await g.wait_for_timeout(2500); t = await ev(V); ok('a town that is named exactly is no missing address', 'לא נמצאת' not in t and t.split('בית מרקחת')[1].strip().startswith('מצפה רמון'), t[:300])
        await g.fill('#q', 'עין עקב'); await g.wait_for_timeout(1800); await g.click('#view [data-go="0"]'); await g.wait_for_timeout(1800); ok('the card asks for stars', await ev("document.querySelectorAll('[data-act=rate]').length") == 5, (await ev(V))[:300])
        await g.click('[data-act=rate][data-v="4"]'); await g.wait_for_timeout(900); t = await ev(V); ok('a mark is kept, and arrives without an average', 'הדירוג שלכם: 4' in t and 'מתוך 5' not in t and any(c[1] == '/rate' for c in calls), t[:300]); await g.screenshot(path='/tmp/qa/r2.png')
        body = json.loads([c for c in calls if c[1] == '/rate'][0][2]); name = body['name']
        for k, v in ((1, 5), (2, 5)): u = post({'name': 'נהג %d' % k, 'ok': True}, '/reg'); post({'uid': u['id'], 'utok': u['tok'], 'p': body['p'], 'name': name, 'v': v})
        await ev("(() => { const d = JSON.parse(localStorage.getItem('masei.srv') || '{}'); d.t = 0; localStorage.setItem('masei.srv', JSON.stringify(d)); })()"); await g.reload(); await g.wait_for_timeout(9000)
        await g.click('#q'); await g.fill('#q', 'עין עקב'); await g.wait_for_timeout(1800); t = await ev(V); ok('the list shows the average', '★ 4.7' in t, t[:400]); await g.click('#view [data-go="0"]'); await g.wait_for_timeout(1500); t = await ev(V); ok('the card: the average, how many, and mine', '4.7 מתוך 5, לפי 3 מטיילים' in t and 'הדירוג שלכם: 4' in t, t[:300])
        await g.click('#q'); await g.fill('#q', ''); await g.wait_for_timeout(500); await g.click('#view [data-act=flt]'); await g.wait_for_timeout(4000); await g.click('[data-act=fltr][data-v="4"]'); await g.wait_for_timeout(600); await ev("document.querySelector('[data-act=fltr]').scrollIntoView({block:'center'})"); await g.screenshot(path='/tmp/qa/r3.png')
        await g.click('[data-act=fltgo]'); await g.wait_for_timeout(800); t = await ev(V); ok('the filter by stars finds it alone', name.split('(')[0].strip() in t and 'דירוג 4 ומעלה' in t and await ev("document.querySelectorAll('#view [data-go]').length") == 1, t[:400])
        g = await page(INIT + ";localStorage.removeItem('masei.reg');"); ev = g.evaluate; n = len([c for c in calls if c[1] == '/rate']); await g.click('#q'); await g.fill('#q', 'עין עקב'); await g.wait_for_timeout(1800); await g.click('#view [data-go="0"]'); await g.wait_for_timeout(1200); await g.click('[data-act=rate][data-v="1"]'); await g.wait_for_timeout(900)
        ok('not registered: asked to register, and nothing is sent', await ev("!!document.querySelector('#regName')") and len([c for c in calls if c[1] == '/rate']) == n)
        ok('no errors', not errs, errs[:3]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
