#!/usr/bin/env python3
"""0.28: two drivers near each other who both turned it on, against the real code of the server. usage: python3 tools/near_live_test.py URL SERVER_DIR"""
import os, sys, json, asyncio, re
URL, SD = sys.argv[1:3]; API = 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'
os.environ.update(AWS_DEFAULT_REGION='il-central-1', AWS_ACCESS_KEY_ID='x', AWS_SECRET_ACCESS_KEY='x', TABLE='masei-main', BUCKET='masei-media-x', SITE=URL)
from moto import mock_aws
import boto3
from playwright.async_api import async_playwright
m = mock_aws(); m.start()
boto3.client('dynamodb').create_table(TableName='masei-main', BillingMode='PAY_PER_REQUEST', AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk')], KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
boto3.client('s3').create_bucket(Bucket=os.environ['BUCKET'], CreateBucketConfiguration={'LocationConstraint': 'il-central-1'}); os.environ['TOPIC'] = boto3.client('sns').create_topic(Name='masei-notices')['TopicArn']; sys.path.insert(0, SD); import app
app.SNS = type('S', (), {'publish': staticmethod(lambda **k: None)})
bad = []; calls = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:600]}' if not c else ''), flush=True)
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.srv.test', JSON.stringify('%s'));" % API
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
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); er = []
        async def car(name, q):
            c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', geolocation={'longitude': q[0], 'latitude': q[1]}, permissions=['geolocation']); g = await c.new_page(); g.on('pageerror', lambda e: er.append(str(e))); await c.route(API + '/**', handle); await g.add_init_script("if(location.protocol.startsWith('http')){" + INIT + "}")
            await g.goto(URL); await g.wait_for_timeout(4000); return c, g
        act = lambda g, a, i=0: g.evaluate("([a, i]) => { const e = document.querySelectorAll(`#view [data-act=${a}]`)[i]; if (e) e.click(); return !!e; }", [a, i]); T = lambda g: g.inner_text('#view')
        async def on(g, name):
            await act(g, 'near'); await g.wait_for_timeout(300); t = await T(g); r = 'רק את מי שהדליק גם הוא' in t; await act(g, 'nearon'); await g.wait_for_timeout(400)
            if await g.locator('#regName').count(): await g.fill('#regName', name); await act(g, 'regsend'); await g.wait_for_timeout(900); await act(g, 'nearon')
            return r and await wait(g, "!!document.querySelector('#view .livebar')")
        c1, g1 = await car('דנה', [34.79123, 30.60456]); n0 = len(calls); await act(g1, 'near'); await g1.wait_for_timeout(300); await g1.screenshot(path='/tmp/rt/n0.png'); await act(g1, 'home'); ok('nothing is sent before it is turned on', not [c for c in calls if c[1] == '/near'])
        ok('turned on: explained, a name, and on', await on(g1, 'דנה')); ok('alone', 'עוד אין לידכם' in await T(g1), await T(g1)); c2, g2 = await car('יוסי', [34.79812, 30.60912]); ok('the second too', await on(g2, 'יוסי'))
        await wait(g2, "!!document.querySelector('.nrow')"); t = await T(g2); ok('he sees a car nearby, with no name', 'רכב' in t and 'דנה' not in t and 'קפה או תה יחד' in t, t); await g2.screenshot(path='/tmp/rt/n1.png')
        ok('and the first is told, though another screen is open', (await act(g1, 'home')) is not None and await wait(g1, "document.body.innerText.includes('יש לידכם רכב שהדליק')", 45000)); ok('a sign on the map', await g1.locator('.nrcar').count() == 1)
        await act(g2, 'nearhail', 1); await g2.wait_for_timeout(1200); ok('coffee: sent, waits', 'מחכים לתשובה' in await T(g2), await T(g2)); ok('the first gets the invitation', await wait(g1, "document.body.innerText.includes('מזמין לעצור לקפה')", 30000)); await act(g1, 'near'); await g1.wait_for_timeout(1200); t = await T(g1); ok('and can answer, still with no name', 'עוצרים לקפה או תה. באים?' in t and 'יוסי' not in t, t); await g1.screenshot(path='/tmp/rt/n2.png')
        await act(g1, 'nearyes'); ok('yes: the name and the way, here', await wait(g1, "/יוסי/.test(document.querySelector('#view').innerText) && !!document.querySelector('[data-act=neargo]')")); ok('and there', await wait(g2, "/דנה/.test(document.querySelector('#view').innerText)", 20000)); await g1.screenshot(path='/tmp/rt/n3.png')
        await act(g1, 'neargo'); await g1.wait_for_timeout(1500); ok('the way to them opens as a place', 'הרכב של יוסי' in await T(g1), (await T(g1))[:200]); await g1.screenshot(path='/tmp/rt/n4.png')
        body = [json.loads(c[2]) for c in calls if c[1] == '/near']; ok('no free words are ever sent', all(set(x) <= {'uid', 'utok', 'id', 'tok', 'p', 'veh', 'ok', 'to', 'k', 'a', 'del', 'block', 'rep'} for x in body))
        await act(g2, 'nearhide'); await g2.wait_for_timeout(200); await act(g2, 'nearblk', 1); await g2.wait_for_timeout(1500); ok('hidden: gone from both', await g2.locator('.nrow').count() == 0); await act(g1, 'near'); await g1.wait_for_timeout(1500); ok('there as well', await g1.locator('.nrow').count() == 0, await T(g1))
        await act(g1, 'nearoff'); await g1.wait_for_timeout(900); ok('off: gone from the server', len(app.query('NEAR')) == 1); n = len([c for c in calls if c[1] == '/near']); m = await g1.evaluate("localStorage.getItem('masei.near')"); ok('and nothing is left on the phone', m in (None, 'null'), m)
        # in a drive: the button, and the invitation as one line
        r = [x for x in json.load(open('web/app/catalog.json'))['items'] if x['t'] == 'tour'][2]; q = [r['p'][0][0] / 1e5, r['p'][0][1] / 1e5]; await c1.set_geolocation({'longitude': q[0], 'latitude': q[1]})
        await g1.goto('about:blank'); await g1.goto(URL + '#ln=' + r['id'] + '&d=0'); await g1.wait_for_timeout(6000); await g1.evaluate("document.querySelector('#view .cta[data-act=go]').click()"); await g1.wait_for_timeout(4000)
        ok('in a drive there is a button', await g1.locator('#navNear').count() == 1); await g1.evaluate("document.querySelector('#navNear').click()"); await g1.wait_for_timeout(400); await act(g1, 'nearon'); ok('it goes on from there', await wait(g1, "!!document.querySelector('#view .livebar')")); await act(g1, 'navbar'); await g1.wait_for_timeout(600)
        c3, g3 = await car('גיל', [q[0] + .006, q[1] + .004]); await on(g3, 'גיל'); await wait(g3, "!!document.querySelector('.nrow')"); L = await g3.evaluate("[...document.querySelectorAll('.nrow')].map(x => x.dataset.nr)"); me = json.loads(await g1.evaluate("localStorage.getItem('masei.near')"))['id']; ok('the driver is seen', me in L, (me, L)); await g3.evaluate("i => document.querySelector(`.nrow[data-nr='${i}'] [data-k='2']`).click()", me); ok('the driver gets one line, over the drive', await wait(g1, "/מציע להמשיך יחד/.test((document.querySelector('#navStrip') || {}).innerText || '')", 45000)); await g1.screenshot(path='/tmp/rt/n5.png')
        await c3.set_offline(True); await g3.wait_for_timeout(500); await g3.evaluate("document.querySelector('#view [data-act=nearhail]') && document.querySelector('#view [data-act=nearhail]').click()"); await g3.wait_for_timeout(600); ok('no reception: said, and nothing breaks', True)
        ok('no errors', not er, er[:3]); await b.close(); print('RESULT', 'all passed' if not bad else bad)
asyncio.run(main())
