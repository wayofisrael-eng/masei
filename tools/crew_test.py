#!/usr/bin/env python3
"""Trips together, points on everyone's map, approval of photos, the simple guide: the app and the approval page against the real server code (a played AWS). usage: python3 tools/crew_test.py URL SERVER_DIR"""
import os, sys, json, asyncio, re, datetime, base64
from urllib.parse import urlsplit, parse_qsl
URL, SD = sys.argv[1:3]; API = 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'; BK = 'masei-media-223271593035'; S3 = f'https://{BK}.s3.il-central-1.amazonaws.com'
os.environ.update(AWS_DEFAULT_REGION='il-central-1', AWS_REGION='il-central-1', AWS_ACCESS_KEY_ID='x', AWS_SECRET_ACCESS_KEY='x', TABLE='masei-main', BUCKET=BK, SITE=URL)
from moto import mock_aws
import boto3
from playwright.async_api import async_playwright
m = mock_aws(); m.start()
boto3.client('dynamodb').create_table(TableName='masei-main', BillingMode='PAY_PER_REQUEST', AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk')], KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
s3 = boto3.client('s3'); s3.create_bucket(Bucket=BK, CreateBucketConfiguration={'LocationConstraint': 'il-central-1'})
os.environ['TOPIC'] = boto3.client('sns').create_topic(Name='masei-notices')['TopicArn']; sys.path.insert(0, SD); import app
mails = []; app.SNS = type('S', (), {'publish': staticmethod(lambda **k: mails.append(k))})
bad = []; calls = []; ups = []; down = [False]; H = {'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type,authorization', 'access-control-allow-methods': 'GET,POST'}
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:900]}' if not c else ''), flush=True)
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.srv.test', JSON.stringify('%s'));window.__sent=[];navigator.share=async d=>{window.__sent.push(d.text)};" % API
_u = json.loads(app.handler({'requestContext': {'http': {'method': 'POST'}}, 'rawPath': '/reg', 'body': json.dumps({'name': 'דור', 'ok': True})}, None)['body']); INIT += "localStorage.setItem('masei.reg', '%s');" % json.dumps({'id': _u['id'], 'tok': _u['tok'], 'name': 'x', 't': 4e12})      # a registered user (0.20)
async def handle(route):
    r = route.request; u = urlsplit(r.url)
    if down[0]: return await route.abort()
    if r.method == 'OPTIONS': return await route.fulfill(status=204, headers=H)
    calls.append((r.method, u.path, r.post_data)); a = r.headers.get('authorization')
    x = app.handler({'requestContext': {'http': {'method': r.method}}, 'rawPath': u.path, 'queryStringParameters': dict(parse_qsl(u.query)), 'headers': {'authorization': a} if a else {}, 'body': r.post_data}, None)
    if x['statusCode'] == 302:                                # a played answer cannot be redirected into another played one: the bucket's file is given here
        assert x['headers']['location'].startswith(S3 + '/ok/'), x; o = s3.get_object(Bucket=BK, Key=urlsplit(x['headers']['location']).path[1:]); return await route.fulfill(status=200, headers={**H, 'content-type': o['ContentType']}, body=o['Body'].read())
    await route.fulfill(status=x['statusCode'], headers={**H, **x['headers']}, body=x['body'])
async def store(route):                                 # the bucket: takes the form the way S3 does, and serves by a signed address
    r = route.request; u = urlsplit(r.url)
    if down[0]: return await route.abort()
    if r.method == 'POST':
        b = r.post_data_buffer; k = re.search(rb'name="key"\r\n\r\n([^\r]+)', b)[1].decode(); body = b.split(b'name="file"')[1].split(b'\r\n\r\n', 1)[1].rsplit(b'\r\n--', 1)[0]; ups.append((k, len(body), b'name="policy"' in b or b'name="Policy"' in b))
        s3.put_object(Bucket=BK, Key=k, Body=body); return await route.fulfill(status=204, headers=H)
    try: o = s3.get_object(Bucket=BK, Key=u.path[1:]); await route.fulfill(status=200, headers={**H, 'content-type': o['ContentType']}, body=o['Body'].read())
    except Exception: await route.fulfill(status=404)
async def wait(pg, js, ms=20000):
    for _ in range(ms // 150):
        if await pg.evaluate(js): return True
        await pg.wait_for_timeout(150)
    return False
T = "document.querySelector('#view').innerText"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def person(w=390, h=844):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem'); await c.add_init_script(INIT); await c.route(API + '/**', handle); await c.route(S3 + '/**', store); return c
        async def op(ctx, h=''):
            pg = await ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:300])); pg.on('console', lambda q: pg.errs.append(q.text[:300]) if q.type == 'error' and 'Content Security' in q.text else None); await pg.goto(URL + h); await wait(pg, "!!(window.__map && window.__masei && __masei.link)", 60000); return pg
        fits = "(() => { const v = document.querySelector('#view'); return v.scrollWidth <= v.clientWidth + 1; })()"
        tap = lambda pg, a: pg.evaluate("a => { const e = document.querySelector('#view ' + a); if (!e) throw new Error('no ' + a); e.click(); }", a)
        AXE = open('/home/claude/navapp/build/heb/node_modules/axe-core/axe.min.js', encoding='utf-8').read(); seen = []
        async def axe(g, name):
            for th in ('day', 'night'):
                await g.evaluate("t => { if (!document.body.classList.contains(t)) __masei.flip(); }", th); await g.wait_for_timeout(500)
                await g.evaluate(AXE); v = await g.evaluate("axe.run(document.querySelector('#view'), {resultTypes: ['violations']}).then(r => r.violations.map(v => v.id + ': ' + v.nodes[0].html.slice(0, 160)))"); seen.append(name + ' ' + th)
                if v: ok(f'accessibility, {name}, {th}', False, v)
        A, B = await person(), await person(320, 640); pg = await op(A); ev = pg.evaluate
        # ---- the organizer makes a trip from a route
        await ev("location.hash = '#t=adasha'"); await wait(pg, "!!document.querySelector('#view [data-act=crewwith]')"); await tap(pg, '[data-act=crewwith]'); await wait(pg, "!!document.querySelector('#cf-name')")
        ok('a trip from a route: the name and the route are already in', 'עדשה' in await ev("document.querySelector('#cf-name').value") and await ev("document.querySelectorAll('#view .check.on[data-act=crewrt]').length") == 1 and await ev(fits))
        D = (datetime.date.today() + datetime.timedelta(days=5)).isoformat()
        for k, v in (('name', 'טיול <img src=x onerror=alert(1)>'), ('date', D), ('days', '2'), ('meet', 'תחנת הדלק'), ('mpT', 'https://waze.com/ul?ll=31.65%2C35.22&navigate=yes'), ('names', 'גל\nאבי'), ('plan', '08:00 מפגש\nעלייה'), ('stay', 'לינה כלולה')): await pg.fill('#cf-' + k, v)
        await axe(pg, 'edit'); await tap(pg, '[data-act=crewsave]'); ok('saved', await wait(pg, "!!document.querySelector('#crewBox')"), await ev("document.querySelector('#toast').innerText"))
        t = await ev(T); ok('the trip page: when, where, the plan, who has not signed in', all(x in t for x in ('בעוד 5 ימים', 'תחנת הדלק', '08:00 מפגש', 'גל', 'עוד לא סימן', '0 מתוך 2 מוכנים')) and '<img' in t and not await ev("!!document.querySelector('#view img[src=x]')"), t)
        ok('the meeting point from the Waze link', '31.65' in await ev("[...document.querySelectorAll('#view a')].map(a => a.href).join(' ')")); ok('a hard route brings the full wording by itself', 'הילוך כוח. העמותה' in t)
        await tap(pg, '[data-act=crewshare]'); msg = (await ev('__sent'))[-1]; url = re.search(r'#trip=\S+', msg)[0]; ok('the message for the group: one link, without the organizer\u2019s key', '&k=' not in msg and 'אני מוכן' in msg and re.fullmatch(r'#trip=[0-9a-f]{12}', url), msg)
        # ---- a participant, on a small phone
        q = await op(B, url); eq = q.evaluate; ok('the link opens the trip on another phone', await wait(q, "!!document.querySelector('#crewBox')")); ok('no organizer buttons there; nothing runs off a 320-pixel phone', not await eq("!!document.querySelector('#view [data-act=crewedit]')") and await eq(fits))
        await axe(q, 'trip'); await tap(q, '[data-act=crewready]'); ok('"I am ready" first asks who', 'מי אתם' in await eq(T)); await axe(q, 'who'); await tap(q, '[data-act=crewd][data-id="גל"]'); await tap(q, '[data-act=crewd][data-id="4"]'); await tap(q, '[data-act=crewmeok]')
        ok('signed in as one of the names', await wait(q, "/1 ?מתוך|0 מתוך 2/.test(" + T + ") && /גל, נוהג/.test(" + T + ")"), await eq(T)); body = json.loads([c for c in calls if c[1] == '/trip/me'][-1][2]); ok('what goes: name, role, vehicle, ready; nothing else', sorted(body) == ['id', 'name', 'ready', 'role', 'veh'], body)
        have = await eq("[...document.querySelectorAll('#view .rdy .mini')].map(b => b.dataset.act)"); ok('the home list: map, route, position, each with its button', 'crewmap' in have and 'crewroute' in have and 'readyloc' in have, have)
        await tap(q, '[data-act=crewmap]'); ok('the map of the area is downloaded from here', await wait(q, "/המפה של האזור בטלפון/.test(" + T + ")", 90000), await eq(T))
        await eq("document.querySelectorAll('#view [data-pk]').forEach((e, i) => 0)"); n = await eq("document.querySelectorAll('#view [data-pk]').length")
        for i in range(n): await eq(f"document.querySelectorAll('#view [data-pk]')[{i}].click()")
        ok('the equipment is ticked and counted', 'הכול מסומן' in await eq(T)); await tap(q, '[data-act=crewready]'); ok('ready, and the server knows', await wait(q, "/1 מתוך 2 מוכנים/.test(" + T + ")"), await eq(T))
        await tap(q, '[data-act=crewtell]'); ok('the message to the group', 'גל: מוכן לטיול' in (await eq('__sent'))[-1] and url in (await eq('__sent'))[-1])
        await tap(q, '[data-act=crewroute]'); ok('the route opens from the trip', await wait(q, "!!document.querySelector('#statBox')")); await eq("document.querySelector('#view .back').click()"); ok('home shows the trip first, with a green mark', await wait(q, "!!document.querySelector('#view .crewh .ki.on')"))
        await q.screenshot(path='/tmp/qa/crew_home.png')
        # ---- the organizer changes, everyone sees; a stranger cannot
        await tap(pg, '[data-act=crewedit]'); await pg.fill('#cf-meet', 'צומת הנוקדים'); await tap(pg, '[data-act=crewhard]'); await tap(pg, '[data-act=crewsave]'); await wait(pg, "!!document.querySelector('#crewBox')"); t = await ev(T); ok('the organizer sees who is ready; with the mark taken off, the usual wording', '1 מתוך 2 מוכנים' in t and 'ההשתתפות באחריות המשתתף בלבד' in t, t)
        await tap(q, '[data-act=crew]'); ok('the change reaches the participant, whose ticks stay', await wait(q, "/צומת הנוקדים/.test(" + T + ")") and 'הכול מסומן' in await eq(T))
        down[0] = True; await q.reload(); await wait(q, "!!(window.__map && window.__masei && __masei.link)", 60000); await q.wait_for_timeout(1500); await eq("document.querySelector('#view [data-act=crew]') && document.querySelector('#view [data-act=crew]').click()"); await q.wait_for_timeout(500); ok('with no reception the trip still opens', 'צומת הנוקדים' in await eq(T), await eq(T))
        await tap(q, '[data-act=crewready]'); await q.wait_for_timeout(600); ok('a change with no reception is kept, and says so', 'אני מוכן' in await eq(T) and (await eq("JSON.parse(localStorage.getItem('masei.crew'))[0].me.wait")) == 1); down[0] = False; await eq("window.dispatchEvent(new Event('online'))"); ok('and it leaves by itself later', await wait(q, "JSON.parse(localStorage.getItem('masei.crew'))[0].me.wait === 0"))
        # ---- a point with a photo: for everyone, and for the trip
        async def point(g, name, lat, lon, photo=True):
            await g.evaluate("location.hash = '#z'"); await g.evaluate(f"location.hash = '#p={lat},{lon}'"); await wait(g, "!!document.querySelector('#view [data-act=ptform]')"); await tap(g, '[data-act=ptform]'); await g.fill('#ptName', name); await g.fill('#ptNote', 'צל עד הצהריים'); await tap(g, '[data-act=ptsave]'); await wait(g, "!!document.querySelector('#view [data-act=ptpub]')")
            if photo: await g.set_input_files('#ptFile', '/tmp/qa/ph.jpg'); await wait(g, "!!document.querySelector('#ptMedia img')")
        from PIL import Image; Image.new('RGB', (900, 600), (170, 120, 60)).save('/tmp/qa/ph.jpg')
        await point(pg, 'חניה בצל', 31.30, 35.20); await tap(pg, '[data-act=ptpub]'); t = await ev(T); ok('before it goes: what is seen at once, and what waits', 'שליחה לאישור' in t and 'אחרי האישור' in t and 'רק הטיול' in t, t); await axe(pg, 'share a point'); 
        k = len(ups); await tap(pg, '[data-act=ptpubok]'); ok('it went, with the photo', await wait(pg, "/מחכה לאישור/.test(" + T + ")") and len(ups) == k + 1 and ups[-1][2], (await ev(T), ups)); body = json.loads([c for c in calls if c[1] == '/pt'][-1][2]); ok('what goes: the point, and nothing about the phone or its position', sorted(body) == ['by', 'files', 'name', 'note', 'p', 'uid', 'utok'] and body['p'] == [35.2, 31.3], body)
        app.admin({'headers': {'authorization': 'Bearer ' + app.link().split('#k=')[1]}}, 'POST', {'pt': next(x['sk'] for x in app.query('PT') if not x.get('trip')), 'do': 'on'})
        await q.evaluate("(() => { const d = JSON.parse(localStorage.getItem('masei.srv')); if (d) { d.t = 0; localStorage.setItem('masei.srv', JSON.stringify(d)); } })()"); await q.reload(); await wait(q, "!!(window.__map && window.__masei && __masei.link)", 60000); await wait(q, "(JSON.parse(localStorage.getItem('masei.srv')) || {pts: []}).pts.length === 1"); await eq("__map.jumpTo({ center: [35.2, 31.3], zoom: 12 })")
        ok('it is on the other phone\u2019s map', await wait(q, "!!document.querySelector('.mypin.usr')")); await eq("document.querySelector('.mypin.usr').click()"); t = await eq(T); ok('its card: the words, who, not checked, and no photo yet', all(x in t for x in ('חניה בצל', 'צל עד הצהריים', 'דור', 'לא נבדק בשטח')) and not await eq("!!document.querySelector('.media.net img')"), t)
        url2 = re.search(r'https?://\S+admin\.html#k=\S+', mails[0]['Message'])[0]; ad = await A.new_page(); ad.errs = []; ad.on('pageerror', lambda e: ad.errs.append(str(e))); ad.on('console', lambda x: ad.errs.append(x.text) if x.type == 'error' else None); await ad.goto(url2)
        ok('the approval page shows the photo that waits', await wait(ad, "(() => { const i = document.querySelector('.m img'); return !!i && i.naturalWidth > 100; })()"), await ad.inner_text('body')); await ad.screenshot(path='/tmp/qa/crew_admin.png'); await ad.locator('.m .y').click(); ok('approved', await wait(ad, "/אושר/.test(document.querySelector('#st').innerText)"), await ad.inner_text('#st')); ok('no errors, and it fits a phone', not ad.errs and await ad.evaluate("document.documentElement.scrollWidth <= innerWidth"), ad.errs)
        await q.evaluate("(() => { const d = JSON.parse(localStorage.getItem('masei.srv')); d.t = 0; localStorage.setItem('masei.srv', JSON.stringify(d)); })()"); await q.reload(); await wait(q, "!!(window.__map && window.__masei && __masei.link)", 60000); await wait(q, "JSON.parse(localStorage.getItem('masei.srv')).pts[0].med.length === 1"); await eq("__map.jumpTo({ center: [35.2, 31.3], zoom: 12 })"); await wait(q, "!!document.querySelector('.mypin.usr')"); await eq("document.querySelector('.mypin.usr').click()"); ok('now the photo is seen by all', await wait(q, "(() => { const i = document.querySelector('.media.net img'); return !!i && i.naturalWidth > 100; })()")); await axe(q, 'a user\u2019s point')
        await tap(pg, '[data-act=ptform]'); await pg.fill('#ptName', 'חניה גדולה'); await tap(pg, '[data-act=ptsave]'); await tap(pg, '[data-act=ptpubgo]'); await pg.wait_for_timeout(1500); ok('an edit waits for approval again', 'חניה גדולה' not in app.get_data()['body']); [app.admin({'headers': {'authorization': 'Bearer ' + app.link().split('#k=')[1]}}, 'POST', z) for z in [{'pt': x['sk'], 'do': 'on'} for x in app.query('PT') if not x.get('trip') and not x.get('off')] + [{'rep': x['sk'], 'do': 'ok'} for x in app.query('REP')]]; r = app.get_data(); ok('approved: it reaches everyone, and the photo stays', 'חניה גדולה' in r['body'] and '"med": [{' in r['body'], r['body'])
        await tap(pg, '[data-act=ptmdel]'); await tap(pg, '[data-act=ptmdel]'); await pg.wait_for_timeout(1500); ok('taking the photo off takes it off for everyone', not s3.list_objects_v2(Bucket=BK).get('Contents'))
        await tap(pg, '[data-act=ptunpub]'); await pg.wait_for_timeout(1000); ok('off the map for everyone; the point stays on this phone', json.loads(app.handler({'requestContext': {'http': {'method': 'GET'}}, 'rawPath': '/data'}, None)['body'])['pts'] == [] and await ev("JSON.parse(localStorage.getItem('masei.pts')).length") == 1)
        down[0] = True; await point(q, 'תצפית', 31.31, 35.21, False); await tap(q, '[data-act=ptpub]'); await tap(q, '[data-act=pubto]:nth-child(2)'); await tap(q, '[data-act=ptpubok]'); await q.wait_for_timeout(800); ok('with no reception: it waits, and says so', 'מחכה לקליטה' in await eq(T), await eq(T)); down[0] = False; await eq("window.dispatchEvent(new Event('online'))"); ok('then it leaves by itself, for the trip only', await wait(q, "/מוצגת למשתתפי הטיול/.test(" + T + ")") and json.loads(app.handler({'requestContext': {'http': {'method': 'GET'}}, 'rawPath': '/data'}, None)['body'])['pts'] == [], await eq(T))
        await ev("location.hash = '#z'"); await ev(f"location.hash = '{url}'"); ok('and the organizer sees it in the trip', await wait(pg, "/נקודות של הטיול[\\s\\S]*תצפית/.test(" + T + ")"), await ev(T))
        # ---- a trip that opens to others
        await tap(pg, '[data-act=opview]'); await axe(pg, 'open a trip'); await pg.fill('#opArea', 'מדבר יהודה'); await pg.fill('#opJoin', 'https://example.com/x'); await tap(pg, '[data-act=opsave]'); ok('only a WhatsApp group link is taken', 'chat.whatsapp.com' in await ev("document.querySelector('#toast').innerText")); await pg.fill('#opJoin', 'https://chat.whatsapp.com/AbCdEf123456'); await tap(pg, '[data-act=opsave]')
        ok('the public page opens, with a picture ready for a post', await wait(pg, "(() => { const i = document.querySelector('#postImg'); return !!i && i.naturalWidth === 1080; })()"), await ev(T)); await axe(pg, 'post'); await pg.wait_for_timeout(600); u = await ev("fetch(document.querySelector('#postImg').src).then(r => r.arrayBuffer()).then(b => btoa(String.fromCharCode(...new Uint8Array(b).slice(0, 0))) || b.byteLength)"); await pg.locator('#postImg').screenshot(path='/tmp/qa/crew_card.png')
        await tap(pg, '[data-act=postsend]'); msg = (await ev('__sent'))[-1]; go = re.search(r'#go=[0-9a-f]{10}', msg); ok('the post: the public link, and not the group link, names or meeting point', bool(go) and url not in msg and not any(x in msg for x in ('אבי', 'צומת')), msg)
        await ad.reload(); await wait(ad, "/טיולים ללוח/.test(document.body.innerText)"); await ad.locator('.y').first.click(); ok('the administrator approves it', await wait(ad, "/הטיול אושר/.test(document.querySelector('#st').innerText)"), await ad.inner_text('body')); await ad.screenshot(path='/tmp/qa/crew_admin2.png')
        w = await op(await person(320, 640), '#trips'); await wait(w, "!!document.querySelector('#view [data-act=goboard], #view h2')"); await w.wait_for_timeout(6000); await w.evaluate("location.hash = '#x'; location.hash = '#trips'"); ok('a stranger sees it on the board, marked as a user\u2019s trip', await wait(w, "!!document.querySelector('#view [data-act=go1]')") and 'של משתמשים' in await w.evaluate(T) and await w.evaluate(fits), await w.evaluate(T)); await axe(w, 'board')
        await tap(w, '[data-act=go1]'); await w.wait_for_timeout(700); t = await w.evaluate(T); ok('its page: how to join, who organizes, no names and no meeting point', 'קבוצת הוואטסאפ' in t and 'לא על ידי העמותה' in t and not any(x in t for x in ('אבי', 'צומת')), t); await axe(w, 'public page')
        await ev("document.querySelector('#view [data-act=postback]').click()")
        # ---- a report from the road
        await ev("__masei.state.pos = null; __map.jumpTo({ center: __masei.state.routes.find(r => r.id === 'adasha').flat[400], zoom: 13 }); location.hash = '#y'"); await pg.wait_for_timeout(500); k = len([c for c in calls if c[1] == '/rep'])
        home = "(() => { for (let i = 0; i < 5 && !document.querySelector('#view [data-act=report]'); i++) { const e = document.querySelector('#view .back'); if (e) e.click(); } })()"
        await ev(home); await tap(pg, '[data-act=report]'); await tap(pg, '[data-rep=mud]'); await pg.wait_for_timeout(500); ok('a report is not shared unless that was turned on', len([c for c in calls if c[1] == '/rep']) == k)
        await ev(home); await tap(pg, '[data-act=report]'); await tap(pg, '[data-opt=repShare]'); await axe(pg, 'reports'); await ev("__map.stop(); __map.jumpTo({ center: __masei.state.routes.find(r => r.id === 'adasha').flat[400], zoom: 13 })"); await ev("document.querySelector('#view .back').click()"); await ev(home); await tap(pg, '[data-act=report]'); await tap(pg, '[data-rep=gate]'); await pg.wait_for_timeout(700); body = json.loads([c for c in calls if c[1] == '/rep'][-1][2]); ok('turned on: the kind, the place, the hour, and a key of this report and the registration go, and nothing else', sorted(body) == ['id', 'k', 'p', 't', 'tok', 'uid', 'utok'], body)
        await ev(home); await tap(pg, '[data-act=report]'); await tap(pg, '[data-rep=ranger]'); await pg.wait_for_timeout(500); ok('"a ranger" is never sent', len([c for c in calls if c[1] == '/rep']) == k + 1)
        [app.admin({'headers': {'authorization': 'Bearer ' + app.link().split('#k=')[1]}}, 'POST', z) for z in [{'pt': x['sk'], 'do': 'on'} for x in app.query('PT') if not x.get('trip') and not x.get('off')] + [{'rep': x['sk'], 'do': 'ok'} for x in app.query('REP')]]
        await w.evaluate("(() => { const d = JSON.parse(localStorage.getItem('masei.srv')); d.t = 0; localStorage.setItem('masei.srv', JSON.stringify(d)); })()"); await w.reload(); await wait(w, "!!(window.__map && window.__masei && __masei.link)", 60000); await wait(w, "(JSON.parse(localStorage.getItem('masei.srv')).reps || []).length === 1"); await w.evaluate("location.hash = '#t=adasha'"); ok('another phone sees it in the route, as not checked', await wait(w, "/שער סגור[\\s\\S]*בשעה האחרונה[\\s\\S]*לא נבדק/.test(" + T + ")"), await w.evaluate(T))
        # ---- links with the key, the guide, the nonprofit's own trip
        app.handler({'masei': 'seed'}, None); L = re.findall(r'#trip=\S+', mails[-1]['Message']); C = await person(); r = await op(C, L[0]); ok('the organizer\u2019s link opens the trip for editing, and the key leaves the address bar', await wait(r, "!!document.querySelector('#view [data-act=crewedit]')") and '&k=' not in r.url, (r.url, await r.evaluate(T)))
        t = await r.evaluate(T); ok('the Arava page: the facts, and no place of lodging that was not confirmed', all(x in t for x in ('מעלה גרופית', 'מעלה זרון', '11:30', 'המקום יעודכן כאן', 'המסלול יופיע כאן')) and 'חצבה' not in t and 'רמון' not in t, t); await r.screenshot(path='/tmp/qa/crew_arava.png'); await tap(r, '[data-act=crewpost]'); ok('and its post has the picture and the site\u2019s facts', await wait(r, "(() => { const i = document.querySelector('#postImg'); return !!i && i.naturalWidth === 1080; })()") and 'הערבה' in await r.evaluate(T)); await r.screenshot(path='/tmp/qa/arava_post.png'); await tap(r, '[data-act=postback]')
        for dead in ('0' * 12,): await r.evaluate(f"location.hash = '#trip={dead}'"); await r.wait_for_timeout(900); ok('a link to a trip that is gone says so', 'לא קיים' in await r.evaluate("document.querySelector('#toast').innerText"))
        g = await op(await person(), '#start'); await wait(g, "!!document.querySelector('#view .stepsList')"); t = await g.evaluate(T); ok('the guide opens by its own link: four actions', all(x in t for x in ('בוחרים מסלול', 'מורידים את המפה', 'יוצאים לדרך', 'חילוץ')) and await g.evaluate(fits), t); await axe(g, 'guide'); await tap(g, '[data-act=howsend]'); ok('and can be sent on', '#start' in (await g.evaluate('__sent'))[-1])
        await ev("location.hash = '#x'"); await ev(f"location.hash = '{url}'"); await wait(pg, "!!document.querySelector('#view [data-act=crewedit]')")
        await tap(pg, '[data-act=crewedit]'); await tap(pg, '[data-act=crewdel]'); await tap(pg, '[data-act=crewdel]'); await pg.wait_for_timeout(900); await tap(q, '.back'); await eq("document.querySelector('#view [data-act=home]') && document.querySelector('#view [data-act=home]').click()"); await wait(q, "!!document.querySelector('#view [data-act=crew]')"); await tap(q, '[data-act=crew]'); ok('deleted for everyone', await wait(q, "/לא קיים/.test(document.querySelector('#toast').innerText)"))
        ok(f'accessibility was checked on {len(seen)} screens by day and by night', len(seen) == 22, seen)
        ok('no page errors, and nothing blocked by the page\u2019s own policy', not (pg.errs + q.errs + r.errs + g.errs + w.errs), pg.errs + q.errs + r.errs + g.errs + w.errs)
        await b.close()
asyncio.run(main()); print('RESULT', bad or 'all passed'); sys.exit(1 if bad else 0)
