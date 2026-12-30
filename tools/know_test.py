#!/usr/bin/env python3
"""Filters, our stories, "what is known and who says it", registration and who may change the map, against the real code of the server. usage: python3 tools/know_test.py URL SERVER_DIR"""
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
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def new():
            c = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='he-IL', timezone_id='Asia/Jerusalem'); await c.add_init_script(INIT); await c.route(API + '/**', handle); return c
        async def op(c, h=''):
            pg = await c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200])); await pg.goto(URL + h); await wait(pg, "!!(window.__map && window.__masei && __masei.link)", 60000); return pg
        ctx = await new(); pg = await op(ctx); ev = pg.evaluate; txt = lambda: ev("document.querySelector('#view').innerText"); act = lambda a, v='': ev(f"(() => {{ const e = [...document.querySelectorAll('#view [data-act={a}]')].find(x => !'{v}' || x.dataset.v === '{v}'); if (!e) return false; e.click(); return true; }})()")
        # ---- filters
        await pg.click('#q'); ok('"filter" stands first in the search', await wait(pg, "document.querySelector('#view .cats .opt')?.dataset.act === 'flt'")); await act('flt'); ok('it opens', await wait(pg, "/איזה רכב מגיע/.test(document.querySelector('#view').innerText)"))
        ok('it is one page wide, buttons big enough', await ev("document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('#view .opt')].every(x => x.getBoundingClientRect().height >= 34)"))
        await act('fltk', '0'); n1 = await ev("+/להציג ([\\d,]+)/.exec(document.querySelector('[data-act=fltgo]').innerText)[1].replace(',','')"); await act('fltw', '4x4'); await act('fltf', 'nomil'); n2 = await ev("+/להציג ([\\d,]+)/.exec(document.querySelector('[data-act=fltgo]').innerText)[1].replace(',','')"); ok('each choice narrows, and the number is said before one goes', 1500 > n1 > n2 > 50, (n1, n2))
        await pg.screenshot(path='/tmp/qa/k_filter.png'); await act('fltgo'); await pg.wait_for_timeout(300); t = await txt(); ok('the list: nearest first, and what it is filtered by', 'מסונן' in t and 'מעיינות' in t and await ev("document.querySelectorAll('#view .list .row').length") == 60, t[:300])
        d = await ev("[...document.querySelectorAll('#view .row small')].map(x => { const m = /([\\d.,]+) (ק\"מ|מ')/.exec(x.innerText); return m ? parseFloat(m[1].replace(',','')) * (m[2] === \"מ'\" ? .001 : 1) : 0; })"); ok('sorted', d == sorted(d), d[:8]); await pg.screenshot(path='/tmp/qa/k_list.png')
        await pg.fill('#q', 'עקב'); await pg.wait_for_timeout(500); r = await ev("[...document.querySelectorAll('#view .row')].map(x => x.innerText)"); ok('typing searches inside the filter', r and all(('מעיין' in x or 'באר' in x or 'מקור' in x or 'מפל' in x or 'אגם' in x or 'מים' in x) for x in r), r[:5])
        await pg.fill('#q', 'צומת השרון זזז'); await pg.wait_for_timeout(500); ok('nothing inside the filter: it says so, and one tap drops the filter', await act('fltclr')); await pg.fill('#q', 'עין עקב'); await pg.wait_for_timeout(500); ok('and the search is whole again', 'מסונן' not in await txt())
        # ---- a story, before registration
        await ev("[...document.querySelectorAll('#view [data-go]')].find(x => /^עין עקב\\n/.test(x.innerText)).click()"); ok('the story is on the card, in short', await wait(pg, "!!document.querySelector('.story')")); t = await txt()
        ok('its sources, and what is not agreed, with the name of who says it', 'שני מקורות לפחות' in t and 'מה ידוע, ומי אמר' in t and 'משרד החינוך' in t and 'ט.ל.ח' in t, t[:900]); ok('the rest begins, and goes on after a name', 'להמשך הסיפור' in t and await ev("document.querySelector('.tease').innerText.length") > 40 and 'כמעט לא נראים' not in t, t[-900:])
        ok('Google is named, and it is said that the ratings are Google\u2019s', await ev("(() => { const g = document.querySelector('#view .goog'); return !!g && /Google Maps/.test(g.innerText) && /של גוגל, לא של מסעי/.test(g.innerText) && /^https:\\/\\/www\\.google\\.com\\/maps/.test(g.href); })()")); await wait(pg, "document.querySelector('#sheet, #panel, #view')"); await pg.screenshot(path='/tmp/qa/k_story0.png')
        # ---- registration
        await act('reg'); await pg.wait_for_timeout(200); await pg.fill('#regName', 'נהג בדיקה'); await act('regset', '4'); ok('the name stays when a vehicle is chosen', await pg.input_value('#regName') == 'נהג בדיקה'); ok('what one agrees to is said by the button', 'בלחיצה אתם מסכימים' in await txt() and not [c for c in calls if c[1] == '/reg']); await pg.screenshot(path='/tmp/qa/k_reg.png')
        await act('regsend'); ok('registered, and back on the card with the whole story', await wait(pg, "/כמעט לא נראים/.test(document.querySelector('#view').innerText)"), await txt()); j = json.loads([c for c in calls if c[1] == '/reg'][0][2]); ok('only the name, the vehicle, the area and the consent were sent', sorted(j) == ['area', 'name', 'ok', 'veh'], j)
        await act('stbeen'); await pg.wait_for_timeout(100); ok('"I was here" is kept on the phone', await ev("JSON.parse(localStorage.getItem('masei.been'))") == ['akev']); await pg.screenshot(path='/tmp/qa/k_story1.png')
        await act('stgo', 'shaviv'); ok('on to the next place', await wait(pg, "/עין שביב/.test(document.querySelector('#view h2').innerText)"))
        await act('sttrail', 'mayim'); await pg.wait_for_timeout(300); t = await txt(); ok('the whole trail, and how much of it was done', 'הייתם ב-1 מתוך 4' in t and await ev("document.querySelectorAll('#view .list .row').length") == 4, t[:300]); await act('stmap'); await pg.wait_for_timeout(1800); ok('its stops are on the map, numbered', await ev("[...document.querySelectorAll('.stpin')].map(x => x.textContent).join('')") == '1234'); await pg.screenshot(path='/tmp/qa/k_trail.png')
        await act('stgo', 'tsfira'); await pg.wait_for_timeout(400); await act('stback'); await pg.wait_for_timeout(300); ok('"back" returns to the trail', 'מים במדבר' in await txt())
        # ---- a road that is disputed
        await ev("location.hash = '#x'"); await pg.click('#q'); await pg.fill('#q', 'ציר המצלעות'); await pg.wait_for_timeout(700); await ev("[...document.querySelectorAll('#view [data-go]')].find(x => /ציר המצלעות/.test(x.innerText)).click()"); ok('the axis: what is known, and who says it', await wait(pg, "/מנחל צין מערבה אסורה/.test(document.querySelector('#view').innerText) && /4x4/.test(document.querySelector('.known').innerText)"), (await txt())[:500]); await ev("document.querySelector('.known').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/qa/k_known.png')
        q = await op(ctx); await wait(q, "!!document.querySelector('#q')"); await q.click('#q'); await q.fill('#q', 'ציר המצלעות'); await q.wait_for_timeout(1500); await q.evaluate("[...document.querySelectorAll('#view [data-go]')].find(x => /ציר המצלעות/.test(x.innerText)).click()"); ok('on a fresh start too, and above the button that sets out', await wait(q, "(() => { const k = document.querySelector('#rKnown .known'), g = document.querySelector('#view [data-act=go]'); return !!k && !!g && !!(k.compareDocumentPosition(g) & 4); })()")); await q.close()
        # ---- a mistake: the open map first, and no customer service
        await ev("location.hash = '#p=30.81436,34.81341&n=x'"); await wait(pg, "!!document.querySelector('#view [data-act=fix]')"); await act('fix'); t = await txt(); ok('a mistake in the map goes to the open map, at the very place', await ev("/note\\/new#map=17\\/30\\.814\\d+\\/34\\.813/.test(document.querySelector('#view .how a').href)") and 'שירות לקוחות' in t, t[:400])
        # ---- the story of the way
        await ev("document.querySelector('[data-act=fixback]').click()"); await ev("location.hash = '#t=adasha'"); await wait(pg, "!!document.querySelector('#view [data-act=sipur]')"); await act('sipur'); await wait(pg, "document.querySelectorAll('#view .steplist li').length > 3"); t = await txt(); ok('the route in legs, with length, bearing and what is on the way', re.search(r'ואז [\d.,]+ (ק"מ|מ\'), אזימוט \d+° \((צפון|דרום|מזרח|מערב)', t) and 'בדרך:' in t and 'סוף המסלול' in t, t[:700])
        S_ = await ev("[...document.querySelectorAll('#view .steplist .km')].map(x => parseFloat(x.innerText))"); ok('its distances only grow', S_ == sorted(S_) and S_[0] == 0, S_[:20]); await pg.screenshot(path='/tmp/qa/k_sipur.png'); await ev("document.querySelectorAll('#view [data-act=sipgo]')[2].click()"); await pg.wait_for_timeout(300)
        await act('fix'); await ev("location.hash = '#p=30.81436,34.81341&n=x'"); await wait(pg, "!!document.querySelector('#view [data-act=fix]')"); await act('fix')
        # ---- who changes the map
        me = await ev("JSON.parse(localStorage.getItem('masei.reg'))"); c2 = await new(); g = await op(c2); e2 = g.evaluate
        await e2("document.querySelector('[data-act=report]').click()"); await g.wait_for_timeout(300); await e2("document.querySelector('[data-opt=repShare]').click()"); ok('a guest who wants to share is offered to register', await wait(g, "/איך לקרוא לכם/.test(document.querySelector('#view').innerText)")); await e2("document.querySelector('[data-act=regback]').click()"); await g.wait_for_timeout(200); ok('and without it nothing is shared', await e2("document.querySelector('[data-opt=repShare]').getAttribute('aria-checked')") == 'false')
        await e2("document.querySelector('[data-rep=gate]').click()"); await g.wait_for_timeout(500); ok('his report stays on his phone', not [c for c in calls if c[1] == '/rep'])
        await ev("document.querySelector('[data-act=fixback]').click()"); await ev("location.hash='#y'"); await ev("document.querySelector('#view [data-act=home]')?.click()"); await pg.wait_for_timeout(400); await ev("document.querySelector('[data-act=report]').click()"); await pg.wait_for_timeout(300); await ev("document.querySelector('[data-opt=repShare]').click()"); await ev("document.querySelector('[data-rep=gate]').click()"); await pg.wait_for_timeout(700); D = json.loads(app.get_data()['body']); R = app.query('REP'); ok('a registered one: waits for approval too', D['reps'] == [] and len(R) == 1, D)
        await g.click('#q'); await g.keyboard.press('Escape'); await e2("location.hash = '#p=31.3,35.2&n=x'"); await wait(g, "!!document.querySelector('#ptBox [data-act]')"); await e2("document.querySelector('#ptBox [data-act]').click()"); await g.wait_for_timeout(300); await e2("(document.querySelector('#view [data-act=ptsave]') || document.querySelector('#view .cta')).click()"); await g.wait_for_timeout(400); await e2("document.querySelector('[data-act=ptpub]').click()"); await g.wait_for_timeout(300); t = await e2("document.querySelector('#view').innerText"); ok('a guest with a point: sent for approval, and until then only his', 'שליחה לאישור' in t and 'רק אצלכם' in t, t[:500])
        await e2("document.querySelector('[data-act=ptpubok]').click()"); ok('sent without registration: it waits, he is told, and no one else sees it', await wait(g, "/מחכה לאישור/.test(document.querySelector('#view').innerText)") and json.loads(app.get_data()['body'])['pts'] == [] and len(app.query('PT')) == 1)
        # ---- the move to another phone, and leaving
        u = me['id'] + '.' + me['tok']; h = await op(c2, '#acc=' + u); ok('the link asks before it connects, and the key leaves the address', await wait(h, "/לחבר את הטלפון הזה/.test(document.querySelector('#view').innerText)") and me['tok'] not in h.url and not await h.evaluate("localStorage.getItem('masei.reg')")); await h.evaluate("document.querySelector('[data-act=reginok]').click()"); ok('connected', (await h.evaluate("JSON.parse(localStorage.getItem('masei.reg'))"))['id'] == me['id'])
        await h.evaluate("document.querySelector('#view [data-act=reg]').click()"); await h.wait_for_timeout(300); await h.screenshot(path='/tmp/qa/k_me.png')
        await h.evaluate("document.querySelector('[data-act=regdel][data-v=\"0\"]').click()"); await h.wait_for_timeout(200); ok('one tap does not delete', len(app.query('USR')) == 1); await h.evaluate("document.querySelector('[data-act=regdel][data-v=\"0\"]').click()"); ok('two do, on the server too', await wait(h, "!JSON.parse(localStorage.getItem('masei.reg'))") and app.query('USR') == [])
        ok('no errors', not pg.errs and not g.errs and not h.errs, (pg.errs, g.errs, h.errs)); await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
