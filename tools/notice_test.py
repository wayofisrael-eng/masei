#!/usr/bin/env python3
"""Official notices, all the areas with their borders, and the filters of the routes. usage: python3 tools/notice_test.py URL SERVER_DIR"""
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
bad = []; calls = []; DEP, APP = (35.43097, 32.11427), (34.39709, 31.11343)   # inside a plan that was only deposited; inside one that was approved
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
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def new():
            c = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='he-IL', timezone_id='Asia/Jerusalem'); await c.add_init_script(INIT); await c.route(API + '/**', handle); return c
        async def op(c, h=''):
            pg = await c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200])); await pg.goto(URL + h); await wait(pg, "!!(window.__map && window.__masei && __masei.link)", 60000); return pg
        FEED = lambda n: ('<rss version="2.0"><channel><title>x</title>' + '<item><title>עודכן ב-29/12 09:33</title><description>אזהרה כתומה על שיטפונות בנחלי הדרום ומזרחה &lt;b&gt;x&lt;/b&gt;</description></item>' * n + '</channel></rss>').encode()
        F0 = '/sites/default/files/ims_data/rss/alert/'; files = {'/he/rss_data': json.dumps({'data': {'alert': {'south': {'flood': {'file_path': F0 + 'a.xml'}, 'general': {'file_path': F0 + 'g.xml'}}}}}).encode(), F0 + 'a.xml': FEED(1), F0 + 'g.xml': FEED(0)}
        def dead(u): raise OSError()
        back = lambda: app.T.update_item(Key={'pk': 'WARN', 'sk': 'ims'}, UpdateExpression='SET #y = :z', ExpressionAttributeNames={'#y': 'try'}, ExpressionAttributeValues={':z': 1})
        app.grab = dead; ctx = await new(); pg = await op(ctx); ev = pg.evaluate; txt = lambda: ev("document.querySelector('#view').innerText"); act = lambda a: ev(f"(() => {{ const e = document.querySelector('#view [data-act={a}]'); if (e) e.click(); return !!e; }})()")
        ok('the screen opens from home', await wait(pg, "!!document.querySelector('#view [data-act=alerts]')")); await act('alerts'); ok('no source: it says so, and never "no warnings"', await wait(pg, "/אין לנו כרגע את האזהרות/.test(document.querySelector('#wrnBox').innerText)"), await txt())
        await wait(pg, "document.querySelectorAll('#view [data-spot]').length > 0"); t = await txt(); ok('army notices: who, when, and that road 10 is over', 'דובר צה"ל, 3.12.2026' in t and 'הסתיים 12.12.2026' in t and t.index('שטחי האש') < t.index('כביש 10') and 'נבדק לאחרונה ב-29.12.2026' in t, t)
        ok('ordnance: 100', 'לא נוגעים' in t and await ev("!!document.querySelector('#view a[href=\"tel:100\"]')")); ok('dangerous places are listed', await ev("document.querySelectorAll('#view [data-spot]').length") == 4)
        await ev("document.querySelector('#view [data-spot=\"3\"]').click()"); await pg.wait_for_timeout(1500); t = await txt(); ok('one opens on the map', 'בולענים' in t and 'סכנה, לפי המפה הפתוחה' in t, t[:300]); await act('alerts'); ok('and back', 'אזהרות ועדכונים' in await txt())
        back(); app.grab = lambda u: files[u[len(app.IMS):]]; await ev("location.reload()"); await pg.wait_for_timeout(1500); await wait(pg, "!!(window.__map && window.__masei && __masei.link) && !!document.querySelector('#view [data-act=alerts]')", 60000); await act('alerts')
        ok('a flood warning is shown with its area and the credit', await wait(pg, "/שיטפונות · דרום/.test(document.querySelector('#wrnBox').innerText)") and 'השירות המטאורולוגי הישראלי' in await txt(), await txt()); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/qa/n_alerts.png')
        await ev("document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(300); await act('routes'); ok('the list of routes', await wait(pg, "!!document.querySelector('#view [data-rf=reg]')")); cnt = lambda: ev("document.querySelectorAll('#view [data-cat-id],#view [data-route]').length"); n0 = await cnt()
        async def pick(k, v): await pg.select_option(f'#view [data-rf={k}]', v); await pg.wait_for_timeout(250); return await cnt()
        a = await pick('reg', 's'); ok('by area', 0 < a < n0, (a, n0)); b2 = await pick('len', '10'); ok('and by length', b2 <= a and await ev("[...document.querySelectorAll('#view [data-cat-id] small,#view [data-route] small')].map(x => /([\\d.]+) ק\"מ/.exec(x.innerText)).filter(Boolean).every(m => +m[1] <= 10)"), b2); await pg.screenshot(path='/tmp/qa/n_routes.png')
        await act('rfclear'); await pg.wait_for_timeout(200); ok('cleared', await cnt() == n0); g = await pick('gr', '4'); ok('by grade', 0 < g < n0, g); await act('rfclear'); await pg.wait_for_timeout(200); await act('rfloop'); await pg.wait_for_timeout(200); l = await cnt(); print('loops', l, 'of', n0); ok('round ones only', l < n0); regs = [(await act('rfclear'), await pg.wait_for_timeout(150), await pick('reg', r))[2] for r in 'ncjds']; print('areas', regs); ok('every route is in one area', sum(regs) == n0, (regs, n0)); await act('rfclear')
        await pg.wait_for_timeout(200); await ev("document.querySelector('#view [data-route],#view [data-cat-id]').click()"); ok('the warning stands on a route, above the start', await wait(pg, "/אזהרת שיטפונות או הצפות: דרום/.test((document.querySelector('#rWarn')||{}).innerText||'')"), await txt()); await pg.screenshot(path='/tmp/qa/n_route.png')
        await ev("localStorage.setItem('masei.warn', JSON.stringify({ at: Date.now()/1000 - 5*3600, w: JSON.parse(localStorage.getItem('masei.warn')).w }))"); app.grab = dead; back(); await ctx.set_offline(True); await ev("document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(300); await act('alerts'); await pg.wait_for_timeout(400); t = await txt(); ok('an old answer is called old', 'זה לא עדכני' in t, t[:300]); await ctx.set_offline(False)
        # ---- areas
        for th in ('day', 'night'):
            await ev(f"document.querySelector('#view [data-act=home]') && document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(200); await ev(f"document.querySelector('#view [data-theme={th}]').click()"); await pg.wait_for_timeout(1500)
            for nm, sql in (('dep', 3), ('app', 2)):
                c = DEP if sql == 3 else APP; await ev(f"__map.jumpTo({{ center: [{c[0]}, {c[1]}], zoom: 12.6 }})"); await wait(pg, "__map.areTilesLoaded()"); await pg.wait_for_timeout(1200)
                n = await ev(f"__map.queryRenderedFeatures({{ layers: ['{'prot-dl@parks' if sql == 3 else 'prot-al@parks'}'] }}).length"); ok(f'{th}: areas of status {sql} are drawn', n > 0, n); nn = await ev("__map.queryRenderedFeatures({ layers: ['prot-n@parks'] }).map(f => f.properties.n + f.properties.s)"); ok(f'{th}: names along the borders', len(nn) > 0, nn); await pg.screenshot(path=f'/tmp/qa/n_{nm}_{th}.png')
        await ev("location.hash = '#p=%s,%s&n=x'" % (DEP[1], DEP[0])); ok('the card of a deposited plan says what it is', await wait(pg, "/תוכנית לשמורה או גן, עוד לא אושרה/.test(document.querySelector('#view').innerText)"), await txt())
        # ---- a recording of the team (a test file; the site itself names none until it is approved), and the question for the car
        c2 = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='he-IL', timezone_id='Asia/Jerusalem', service_workers='block'); await c2.add_init_script(INIT); await c2.route(API + '/**', handle); HD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build/voices_test/sand-dor.m4a')
        async def vj(route): await route.fulfill(content_type='application/json', body=json.dumps({'v': [{'k': 'sand', 'w': 'דור', 'h': 'נתקעתם בחול', 'f': 'sand-dor.m4a', 't': 'בדיקה', 's': 50}, {'k': 'bad', 'w': 'x', 'f': '../x.m4a', 's': 1}]}))
        async def vf(route): await route.fulfill(content_type='audio/mp4', body=open(HD, 'rb').read())
        await c2.route('**/voices.json', vj); await c2.route('**/voices/*', vf); q = await op(c2, '#p=30.82,34.81'); e2 = q.evaluate
        await e2("location.hash = '#x'"); await wait(q, "!!document.querySelector('[data-act=rescue]')"); await e2("(document.querySelector('#view [data-act=home]')||{click(){}}).click()"); await q.wait_for_timeout(300); await e2("document.querySelector('#view [data-act=rescue]').click()")
        ok('the recording stands on the rescue screen, with its words', await wait(q, "/דור מדבר/.test((document.querySelector('#view [data-act=vo]')||{}).innerText||'')") and await e2("/לקרוא במקום לשמוע/.test(document.querySelector('#view').innerText)")); await q.screenshot(path='/tmp/qa/n_vo.png')
        await q.click('#view [data-act=vo]'); await q.wait_for_timeout(700); ok('a tap plays it', await e2("/לעצור/.test(document.querySelector('#view [data-act=vo]').innerText)")); await q.click('#view [data-act=vo]'); await q.wait_for_timeout(200); ok('and a tap stops it', await e2("/מדבר/.test(document.querySelector('#view [data-act=vo]').innerText)")); ok('no errors there', q.errs == [], q.errs)
        await ev("document.querySelector('#view [data-act=home]') && document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(200); await act('rescue'); await pg.wait_for_timeout(200); ok('Dor is heard on the rescue screen: twice, each with its words', await ev("document.querySelectorAll('#view [data-act=vo]').length === 2 && document.querySelectorAll('#view .votx').length === 2")); vv = json.loads(await ev("fetch('voices.json').then(r => r.text())"))['v']; ok('every recording that is named is there', len(vv) == 34 and all([await ev(f"fetch('voices/{x['f']}').then(r => r.ok)") for x in vv]))
        await ev("document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(200); await act('stories'); await wait(pg, "!!document.querySelector('#view [data-act=sttrail]')"); await act('sttrail'); await wait(pg, "!!document.querySelector('#view [data-act=stgo]')"); await act('stgo'); await wait(pg, "!!document.querySelector('.ask')"); ok('the question waits for a tap', await ev("!document.querySelector('.ask').open && document.querySelector('.ask summary').getBoundingClientRect().height >= 44")); await pg.click('.ask summary'); ok('and then its answer', await ev("document.querySelector('.ask').open && document.querySelector('.ask p').innerText.length > 10")); await ev("document.querySelector('.ask').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/qa/n_ask.png')
        await ev("document.querySelector('#view [data-act=home]') && document.querySelector('#view [data-act=home]').click()"); await pg.wait_for_timeout(200); [await ev("(document.querySelector('#view .back')||{click(){}}).click()") or await pg.wait_for_timeout(250) for _ in range(3)]; await act('legend'); ok('and so does the legend', 'שהופקדה, ועוד לא אושרה' in await txt()); ok('no errors', pg.errs == [], pg.errs); await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
