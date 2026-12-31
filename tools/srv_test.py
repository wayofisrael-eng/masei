#!/usr/bin/env python3
"""The app and the approval page against the real code of the server (a played AWS). usage: python3 tools/srv_test.py URL SERVER_DIR"""
import os, sys, json, asyncio, time, re
URL, SD = sys.argv[1:3]; API = 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'
os.environ.update(AWS_DEFAULT_REGION='il-central-1', AWS_ACCESS_KEY_ID='x', AWS_SECRET_ACCESS_KEY='x', TABLE='masei-main', BUCKET='masei-media-x', SITE=URL)
from moto import mock_aws
import boto3
from playwright.async_api import async_playwright
m = mock_aws(); m.start()
boto3.client('dynamodb').create_table(TableName='masei-main', BillingMode='PAY_PER_REQUEST', AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk')], KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
boto3.client('s3').create_bucket(Bucket=os.environ['BUCKET'], CreateBucketConfiguration={'LocationConstraint': 'il-central-1'}); os.environ['TOPIC'] = boto3.client('sns').create_topic(Name='masei-notices')['TopicArn']; sys.path.insert(0, SD); import app
mails = []; app.SNS = type('S', (), {'publish': staticmethod(lambda **k: mails.append(k))})
bad = []; calls = []; down = [False]
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:700]}' if not c else ''), flush=True)
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.srv.test', JSON.stringify('%s'));" % API
async def handle(route):
    r = route.request; path = r.url[len(API):]; h = {'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type,authorization', 'access-control-allow-methods': 'GET,POST'}
    if down[0]: return await route.abort()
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
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); await ctx.add_init_script(INIT); await ctx.route(API + '/**', handle)
        async def op(h=''):
            pg = await ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200])); await pg.goto(URL + h); await wait(pg, "!!(window.__map && window.__masei && __masei.link)", 60000); return pg
        pg = await op(); ev = pg.evaluate; await pg.wait_for_timeout(6500)
        ok('at the start: the data is read once and one opening is counted', [c[:2] for c in calls].count(('GET', '/data')) == 1 and ('POST', '/count', '{"e":"open"}') in calls, calls)
        await pg.close(); n = len(calls); pg = await op(); ev = pg.evaluate; await pg.wait_for_timeout(6000); ok('a second start on the same day sends nothing', len(calls) == n, calls[n:])
        rid = 'eshtaol-einkarem'
        async def fix(to, why='הייתי שם'):
            await ev(f"location.hash = '#x'"); await ev(f"location.hash = '#t={rid}'"); await wait(pg, "!!document.querySelector('#view [data-act=fixroute]')"); await ev("document.querySelector('#view [data-act=fixroute]').click()"); await pg.wait_for_timeout(300)
            await pg.fill('#fixTo', to); await pg.fill('#fixWhy', why); await ev("document.querySelector('[data-act=fixsend]').click()"); await wait(pg, "/תודה/.test(document.querySelector('#view h2').innerText)")
            return await ev("document.querySelector('#view').innerText")
        t = await fix('השם הנכון <img src=x onerror=alert(1)>'); body = json.loads(calls[-1][2])
        ok('a suggestion goes with one tap and is thanked for', 'הגיעה לעמות' in t and calls[-1][1] == '/fix', (t, calls[-1]))
        ok('only the item and what was written go: no name, phone or position of the sender', sorted(body) == ['detail', 'k', 'name', 'p', 'rid', 'to', 'ver', 'what', 'why'] and body['rid'] == rid, body)
        await ev("document.querySelector('[data-act=fixback]').click()"); await pg.wait_for_timeout(500); ok('"back" returns to the route', await ev("!!document.querySelector('#statBox')"))
        down[0] = True; t = await fix('בלי קליטה'); ok('with no server: it is kept and says so', 'תישלח לבד' in t and len(json.loads(await ev("localStorage.getItem('masei.out')"))) == 1, t)
        down[0] = False; await ev("window.dispatchEvent(new Event('online'))"); ok('and it leaves by itself later', await wait(pg, "JSON.parse(localStorage.getItem('masei.out')).length === 0") and json.loads(calls[-1][2])['to'] == 'בלי קליטה', calls[-1:])
        ok('one mail to the administrator, with the link and without the users\u2019 words', len(mails) == 1 and 'admin.html#k=' in mails[0]['Message'] and 'קליטה' not in mails[0]['Message'], mails)
        # ---- the approval page
        url = re.search(r'https?://\S+admin\.html#k=\S+', mails[0]['Message'])[0]; ad = await ctx.new_page(); ad.errs = []; ad.on('pageerror', lambda e: ad.errs.append(str(e))); ad.on('dialog', lambda d: ad.errs.append('dialog'))
        await ad.goto(url); await wait(ad, "document.querySelectorAll('#p-ok .c').length === 2"); await ad.click('#tabs button:nth-child(3)')
        ok('the page opens beside the installed app, lists both, and the key left the address bar', '#' not in ad.url and '2 הצעות' in await ad.inner_text('#st'), (ad.url, await ad.inner_text('body')))
        ok('a script that a user wrote is shown as text', not await ad.evaluate("!!document.querySelector('main img')") and 'onerror' in await ad.inner_text('#v'))
        await ad.screenshot(path='/tmp/qa/admin.png')
        await ad.locator('#p-ok .c').nth(0).get_by_text('דחייה').click(); await wait(ad, "/נדחה/.test(document.querySelector('#st').innerText)")
        await ad.locator('#p-ok textarea').first.fill('השם הנכון: בעקבות יחזקאל'); await ad.locator('#p-ok .y').first.click(); ok('approved', await wait(ad, "/אושר/.test(document.querySelector('#st').innerText)"), await ad.inner_text('#st'))
        ok('it fits a phone, no errors', await ad.evaluate("document.documentElement.scrollWidth <= innerWidth") and not ad.errs, ad.errs)
        c2 = await b.new_context(); await c2.route(API + '/**', handle); a2 = await c2.new_page(); await a2.goto(URL + 'admin.html'); ok('without the link nothing opens', 'רק מהקישור האישי' in await a2.inner_text('body'))
        await a2.goto(URL + 'admin.html#k=' + '9' * 10 + '.' + 'a' * 64); await a2.reload(); await a2.wait_for_timeout(800); ok('with a made-up key nothing opens', 'לא תקף' in await a2.inner_text('body') and not await a2.locator('.c').count(), await a2.inner_text('body')); await c2.close()
        # ---- times
        mv = round(17.8 / 15 * 60)
        for d in (0, 20): app.handler({'requestContext': {'http': {'method': 'POST'}}, 'rawPath': '/time', 'body': json.dumps({'rid': rid, 'mov': mv + d, 'veh': '4'})}, None)
        await ev(f"localStorage.setItem('masei.trips', JSON.stringify([{{ id: 'a', t0: Date.now() - 9e6, min: 100, mov: {mv + 9}, cov: .97, km: 17.3, rid: '{rid}', name: 'x', her: [], veh: '' }}, {{ id: 'b', t0: Date.now() - 9e7, min: 50, mov: 40, cov: .5, km: 8, rid: '{rid}', name: 'half', her: [], veh: '4' }}]))"); n = len(calls)
        async def trip(i):
            await ev("location.hash = '#y'"); await pg.reload(); await wait(pg, "!!(window.__map && window.__masei && __masei.link)", 60000); await ev("document.querySelector('[data-act=triplog]').click()"); await pg.wait_for_timeout(300); await ev(f"document.querySelector('[data-act=tripopen][data-id={i}]').click()"); await pg.wait_for_timeout(300)
        await trip('b'); ok('half a route: sharing is not offered', not await ev("!!document.querySelector('[data-act=timesend]')"))
        await trip('a'); ok('no vehicle yet: sharing is not offered', not await ev("!!document.querySelector('[data-act=timesend]')")); await ev("document.querySelector('[data-tveh=\"4\"]').click()")
        ok('with a vehicle: a button, and what is sent is written; nothing was sent yet', await ev("!!document.querySelector('[data-act=timesend]')") and f'{mv + 9} דקות בתנועה' in await ev("document.querySelector('#vehBox').innerText") and not [c for c in calls[n:] if c[1] == '/time'])
        await ev("document.querySelector('[data-act=timesend]').click()"); await wait(pg, "/הזמן נשלח/.test(document.querySelector('#vehBox').innerText)"); await pg.wait_for_timeout(300); tc = [c for c in calls if c[1] == '/time']
        ok('sent once, only three things', len(tc) == 1 and json.loads(tc[0][2]) == {'rid': rid, 'mov': mv + 9, 'veh': '4'} and not await ev("!!document.querySelector('[data-act=timesend]')"), tc)
        await ev("localStorage.removeItem('masei.srv')"); await pg.reload(); await wait(pg, "!!(window.__map && window.__masei && __masei.link)", 60000); await wait(pg, "!!localStorage.getItem('masei.srv')"); await ev(f"location.hash = '#t={rid}'"); await wait(pg, "!!document.querySelector('#statBox')"); t = await ev("document.querySelector('#view').innerText")
        ok('three drives: everyone sees a range', re.search(r'נהגים שנסעו כאן עם מסעי: 1:11 עד 1:31 שעות בתנועה, עם הילוך כוח \(3 נסיעות\)', t), t[-1200:])
        ok('the approved words are on the route screen, the rejected ones are not', 'תיקון שאושר: השם הנכון: בעקבות יחזקאל' in t and 'בלי קליטה עכשיו' not in t and not await ev("!!document.querySelector('#view img[src=x]')"), t[:600])
        # ---- the count can be turned off
        await ev("document.querySelector('#view [data-act=home]').click()"); await ev("document.querySelector('[data-act=about]').click()"); await ev("document.querySelector('[data-act=cntoff]').click()"); await ev("localStorage.removeItem('masei.cnt')"); n = len(calls); await pg.reload(); await pg.wait_for_timeout(8000)
        ok('counting switched off: nothing is counted', not [c for c in calls[n:] if c[1] == '/count'], calls[n:]); ok('no errors in the app', not pg.errs, pg.errs)
        dump = json.dumps(boto3.client('dynamodb').scan(TableName='masei-main')['Items'], ensure_ascii=False); print('   kept:', len(dump)); await b.close()
        # a hostile answer
    print('RESULT: ' + ('all passed' if not bad else f'{len(bad)} FAILED: ' + '; '.join(bad))); sys.exit(bool(bad))
asyncio.run(main())
