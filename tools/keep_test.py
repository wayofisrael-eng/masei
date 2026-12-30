#!/usr/bin/env python3
"""0.29: what is saved is private and kept, nothing is public before approval, the greeting over Bluetooth, the game between cars, and the four lists. Against the real code of the server. usage: python3 tools/keep_test.py URL SERVER_DIR"""
import os, sys, json, asyncio, re
URL, SD = sys.argv[1:3]; API = 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'
os.environ.update(AWS_DEFAULT_REGION='il-central-1', AWS_ACCESS_KEY_ID='x', AWS_SECRET_ACCESS_KEY='x', TABLE='masei-main', BUCKET='masei-media-x', SITE=URL)
from moto import mock_aws
import boto3
from playwright.async_api import async_playwright
m = mock_aws(); m.start()
boto3.client('dynamodb').create_table(TableName='masei-main', BillingMode='PAY_PER_REQUEST', AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk')], KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
boto3.client('s3').create_bucket(Bucket='masei-media-x', CreateBucketConfiguration={'LocationConstraint': 'il-central-1'}); os.environ['TOPIC'] = boto3.client('sns').create_topic(Name='masei-notices')['TopicArn']; sys.path.insert(0, SD); import app
app.SNS = type('S', (), {'publish': staticmethod(lambda **k: None)})
bad = []; calls = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:600]}' if not c else ''), flush=True)
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');localStorage.setItem('masei.srv.test', JSON.stringify('%s'));" % API
async def handle(route):
    r = route.request; path = r.url[len(API):]; h = {'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type,authorization', 'access-control-allow-methods': 'GET,POST'}
    if r.method == 'OPTIONS': return await route.fulfill(status=204, headers=h)
    calls.append((r.method, path, r.post_data)); a = r.headers.get('authorization')
    x = app.handler({'requestContext': {'http': {'method': r.method}}, 'rawPath': path, 'headers': {'authorization': a} if a else {}, 'body': r.post_data}, None)
    await route.fulfill(status=x['statusCode'], headers={**h, **x['headers']}, body=x['body'])
async def wait(pg, js, ms=20000):
    for _ in range(ms // 150):
        if await pg.evaluate(js): return True
        await pg.wait_for_timeout(150)
    return False

HOST = """window.MaseiHost = {car: false, android: true, bt: true, onBt: null, on() {}, post(m) { if (m.t === 'bt') window.air(JSON.stringify(m)); }};"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); er = []; pages = []
        async def phone(bt=False, extra='', url=URL):
            c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', geolocation={'longitude': 34.79, 'latitude': 30.6}, permissions=['geolocation']); g = await c.new_page(); g.on('pageerror', lambda e: er.append(str(e)))
            async def air(t):
                m = json.loads(t); g.said = m
                for q in pages:
                    if q is not g and m['on']: await q.evaluate("m => window.MaseiHost.onBt && window.MaseiHost.onBt(m)", {'k': 'bt', 'd': m['d'], 'n': m['n'], 'r': -60})
                    if q is not g and getattr(q, 'said', {}).get('on'): await g.evaluate("m => window.MaseiHost.onBt && window.MaseiHost.onBt(m)", {'k': 'bt', 'd': q.said['d'], 'n': q.said['n'], 'r': -60})
            if bt: await g.expose_function('air', lambda t: asyncio.create_task(air(t)) and None); pages.append(g)
            await c.route(API + '/**', handle); await c.route('**/api.open-meteo.com/**', lambda r: r.abort()); await g.add_init_script((HOST if bt else '') + INIT + extra); await g.goto(url); await g.wait_for_timeout(4500); return c, g
        act = lambda g, a, i=0: g.evaluate("([a, i]) => { const e = document.querySelectorAll(`#view [data-act=${a}]`)[i]; if (e) e.click(); return !!e; }", [a, i]); T = lambda g: g.inner_text('#view')
        LS = lambda g, k: g.evaluate("k => JSON.parse(localStorage.getItem(k))", k)
        async def reg(g, n): await act(g, 'reg'); await g.wait_for_timeout(300); await g.fill('#regName', n); await act(g, 'regsend'); await g.wait_for_timeout(1500)
        PT = "localStorage.getItem('masei.pts') || localStorage.setItem('masei.pts', JSON.stringify([{id:'aaa1',name:'עץ גדול',note:'צל',p:[34.8,30.6],t:1767000000000}]));localStorage.getItem('masei.mine') || localStorage.setItem('masei.mine', JSON.stringify([{id:'mine1',name:'הנחל שלי',rec:true,plan:0,pts:[[34.8,30.6,400],[34.81,30.61,410],[34.82,30.6,420]]}]));"
        # the four lists
        c, g = await phone(extra=PT); await g.evaluate("document.querySelector('#homeMore') && (document.querySelector('#sheet') || document.body)"); vis = lambda: g.evaluate("[...document.querySelectorAll('.mpane')].filter(x => !x.hidden).map(x => x.id + ':' + x.querySelectorAll('ul:not(details ul) .row').length)")
        ok('one list at a time, and short', (await vis())[0].startswith('mp-go') and all(int(x.split(':')[1]) <= 7 for x in await vis()), await vis()); n = []
        for k in ('see', 'us', 'mine', 'go'): await g.evaluate(f"document.querySelector('#mt-{k}').click()"); n += await vis()
        ok('each tab opens its own', [x.split(':')[0] for x in n] == ['mp-see', 'mp-us', 'mp-mine', 'mp-go'] and all(int(x.split(':')[1]) <= 9 for x in n), n)
        await g.evaluate("document.querySelector('#mt-mine').click()"); ok('not registered: said that it is on this phone only', 'שמור רק בטלפון הזה' in await T(g)); ok('and nothing went to the server', not [x for x in calls if x[1] in ('/keep', '/pt', '/rep')])
        # where I was: stays after closing
        await g.evaluate("location.hash='#t=adasha'"); await g.wait_for_timeout(1500); await g.evaluate("location.hash='#p=30.61,34.80&n=מצפה'"); await g.wait_for_timeout(900); r = [x for x in json.load(open('web/app/catalog.json'))['items'] if x['t'] == 'tour'][2]; await g.evaluate(f"location.hash='#ln={r['id']}&d=0'"); await g.wait_for_timeout(2500)
        await g.evaluate("localStorage.setItem('masei.recent', JSON.stringify([{name:'עין עקב',kind:'spring',p:[34.8,30.8]}])); history.replaceState(null,'',location.pathname)"); await g.goto('about:blank'); await g.goto(URL); await g.wait_for_timeout(4500); L = await g.evaluate("[...document.querySelectorAll('.hrow button b')].map(e => e.textContent)"); ok('closed and opened: the last things are there, the last first', len(L) == 3 and L[1] == 'מצפה' and 'עדשה' in L[2], L); await g.screenshot(path='/tmp/rt/hist.png')
        await act(g, 'hist', 0); await g.wait_for_timeout(1800); ok('one tap goes back to the route', await g.evaluate("!!document.querySelector('#statBox')") and L[0] in await T(g), (await T(g))[:200]); await act(g, 'home'); await g.wait_for_timeout(300); await g.evaluate("document.querySelector('#mt-mine').click()"); ok('the searches too, under mine', 'חיפושים אחרונים' in await T(g) and 'עין עקב' in await T(g))
        # registered: kept for good, in private
        await reg(g, 'נועה'); await g.wait_for_timeout(2500); k = [json.loads(x[2]) for x in calls if x[1] == '/keep' and '"put"' in x[2]]; d = json.loads(k[-1]['d']) if k else {}; ok('registered: a private copy went up', d and [x['name'] for x in d['pts']] == ['עץ גדול'] and [x['name'] for x in d['mine']] == ['הנחל שלי'], k)
        pub = lambda: json.loads(app.get_data()['body']); ok('and nothing of it is public', pub()['pts'] == [] and 'עץ גדול' not in json.dumps(pub(), ensure_ascii=False)); await act(g, 'home'); await g.wait_for_timeout(500); await g.evaluate("document.querySelector('#mt-mine').click()"); ok('said so', 'שמור קבוע, רק בשבילכם' in await T(g), (await T(g))[-420:])
        # sharing waits for approval
        await g.evaluate("document.querySelector('#view [data-pt=aaa1]').click()"); await g.wait_for_timeout(600); t = await T(g); ok('a point says it is only his', 'שמור רק אצלכם' in t, t); await act(g, 'ptpub'); await g.wait_for_timeout(300); ok('the screen promises approval first, not "at once"', 'שליחה לאישור' in await T(g) and 'מיד' not in await T(g)); await act(g, 'ptpubok'); await g.wait_for_timeout(1500)
        ok('sent, waits, and nobody sees it', 'מחכה לאישור' in await T(g) and pub()['pts'] == [], await T(g)); pid = app.query('PT')[0]['sk']; key = app.link().split('#k=')[1]
        app.admin({'headers': {'authorization': 'Bearer ' + key}}, 'POST', {'pt': pid, 'do': 'on'}); ok('after approval everyone does', [x['name'] for x in pub()['pts']] == ['עץ גדול'])
        # a second phone of the same person
        R = await LS(g, 'masei.reg'); c2, h = await phone(url=URL + f"#acc={R['id']}.{R['tok']}", extra="localStorage.getItem('masei.pts') || localStorage.setItem('masei.pts', JSON.stringify([{id:'bbb1',name:'מהטלפון החדש',note:'',p:[34.9,30.7],t:1767000000001}]));"); await h.wait_for_timeout(800); await act(h, 'reginok'); await h.wait_for_timeout(3500)
        ok('a new phone gets the points and the route, and keeps its own', sorted(x['name'] for x in await LS(h, 'masei.pts')) == ['מהטלפון החדש', 'עץ גדול'] and [x['name'] for x in await LS(h, 'masei.mine')] == ['הנחל שלי'] and len(await LS(h, 'masei.hist')) >= 3 and (await LS(h, 'masei.recent'))[0]['name'] == 'עין עקב', [await LS(h, 'masei.hist'), await LS(h, 'masei.pts'), await T(h)])
        await g.evaluate("window.dispatchEvent(new Event('online'))"); await g.evaluate("() => { const k = JSON.parse(localStorage['masei.keep']); k.t = 1; localStorage['masei.keep'] = JSON.stringify(k); }"); await g.reload(); await g.wait_for_timeout(16000)
        ok('and the first phone gets what the second had', 'מהטלפון החדש' in [x['name'] for x in await LS(g, 'masei.pts')], await LS(g, 'masei.pts'))
        await g.evaluate("document.querySelector('#mt-mine').click()"); await act(g, 'reg'); await g.wait_for_timeout(400); await act(g, 'keeptog'); await g.wait_for_timeout(1200); ok('turned off: the copy is gone, the phone keeps', not boto3.client('s3').list_objects_v2(Bucket='masei-media-x', Prefix='keep/').get('Contents') and len(await LS(g, 'masei.pts')) == 2)
        await c.close(); await c2.close()
        # Bluetooth, with no reception at all
        rg = lambda i, n: f"localStorage.setItem('masei.reg', JSON.stringify({{id:'{i*12}',tok:'{i*32}',name:'{n}',veh:'4',keep:0,t:{10**13}}}));"
        c1, x = await phone(True, rg('a', 'דנה לוי')); c2, y = await phone(True, rg('b', 'יוסי'))
        for q in (c1, c2): await q.set_offline(True)
        for q in (x, y): await act(q, 'near'); await q.wait_for_timeout(300); await act(q, 'nearon'); await q.wait_for_timeout(900)
        ok('no reception: they still find each other, without a name', 'קרובים ממש' in await T(x) and 'קרובים ממש' in await T(y) and 'דנה' not in await T(y) and x.said['n'] == '', [await T(x), await T(y)])
        await act(x, 'bthail', 4); await x.wait_for_timeout(500); ok('an invitation to a game arrives', 'משחק בדרך, בלי למהר' in await T(y), await T(y)); await y.screenshot(path='/tmp/rt/bt1.png'); await act(y, 'btyes'); await y.wait_for_timeout(900)
        ok('yes: a first name on both sides', 'יוסי' in await T(x) and 'דנה' in await T(y) and 'לוי' not in await T(y), [await T(x), await T(y)])
        await act(x, 'nearduel'); await act(y, 'nearduel'); await x.wait_for_timeout(300); A, B = await LS(x, 'masei.duel'), await LS(y, 'masei.duel'); g1, g2 = [await q.evaluate("[...document.querySelectorAll('.dgrid button')].map(e => e.textContent)") for q in (x, y)]; ok('the same game in both cars', A['c'] == B['c'] and g1 == g2 and len(set(g1)) == 9, [A, B])
        await act(x, 'duelg', 3); await act(x, 'duelgo'); await act(x, 'duelsee', 2); t = await T(x); ok('a guess, and the clock is hidden', 'ניחשתם 25 דקות' in t and '1 מתוך 9' in t, t); await x.screenshot(path='/tmp/rt/duel1.png'); await x.evaluate("() => { const d = JSON.parse(localStorage['masei.duel']); d.g0 -= 22 * 60000; localStorage['masei.duel'] = JSON.stringify(d); }"); await act(x, 'duelstop'); ok('the result is how close, not how fast', 'הפרש: 3 דקות' in await T(x), await T(x))
        await act(x, 'home'); await act(x, 'near'); await act(x, 'nearoff'); await x.wait_for_timeout(300); ok('off is off', x.said['on'] is False and await LS(x, 'masei.bt') is None); await y.evaluate("m => { for (const z of [null, {}, {k:'bt',d:'zz'}, {k:'bt',d:'ff',n:'q'}, {k:'bt',d:'1'.repeat(400)}, {k:'bt',d:'14ffffffffffffff',n:'<img>',r:'x'}]) try { window.MaseiHost.onBt(z || {}); } catch (e) { window.__bad = String(e); } }", 0); ok('broken words do no harm', await y.evaluate("window.__bad || ''") == '')
        await c1.close(); await c2.close(); c, g = await phone(url=URL + '#duel=4821'); ok('a link opens the game', '4821' in await T(g), await T(g)); await c.close()
        er = [x for x in er if 'localStorage' not in x]; ok('no errors', not er, er[:3]); await b.close(); print('RESULT', 'all passed' if not bad else bad)
asyncio.run(main())
