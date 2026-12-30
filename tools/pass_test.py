#!/usr/bin/env python3
"""0.28: the drives we put together, who drove here, one registration, the articles. usage: python3 tools/pass_test.py URL SERVER_DIR"""
import sys, asyncio, json, os, re
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print('PASS' if c else 'FAIL', n, '' if c else str(x)[:300]); c or bad.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        cx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', service_workers='block'); pg = await cx.new_page(); er, sent = [], []
        pg.on('pageerror', lambda e: er.append(str(e)) if 'localStorage' not in str(e) else None)
        async def srv(rt):
            q = rt.request; path = '/' + q.url.split('amazonaws.com/')[1].split('?')[0]; H = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*'}
            if q.method == 'OPTIONS': return await rt.fulfill(status=204, headers=H)
            if path == '/data': return await rt.fulfill(json={'times': {}, 'notes': [], 'pts': [], 'go': [], 'reps': [], 'calls': [], 'hid': [], 'rates': {}, 'passes': PS}, headers=H)
            if q.method == 'POST' and path not in ('/count', '/keep'): sent.append((path, json.loads(q.post_data or '{}')))
            return await rt.fulfill(json={'ok': 1, 'id': 'ab' * 6, 'tok': 'cd' * 16} if path == '/reg' else {'ok': 1}, headers=H)
        cat = json.load(open('web/app/catalog.json')); T = [x for x in cat['items'] if x['t'] == 'tour']; t = T[0]; PS = {'r:' + t['id']: [2, 3, '2026-11', 1, [[1, 2], [0, 1]]]}
        await cx.route(re.compile('amazonaws.com/'), srv)
        await pg.add_init_script("if(!localStorage.getItem('masei.terms')){localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true})}localStorage.setItem('masei.srv.test',JSON.stringify('https://2aej9317wf.execute-api.il-central-1.amazonaws.com'));")
        await pg.goto(URL + '#routes&t=tour'); await pg.wait_for_timeout(9000); tx = lambda: pg.inner_text('#view')
        v = await tx(); ok('the list opens from a link, at our own drives', 'מסלולים שבנינו' in v and await pg.locator('#view [data-cat-id^="to-"]').count() == len(T), await pg.locator('#view [data-cat-id^="to-"]').count()); await pg.screenshot(path='/tmp/rt/a1.png')
        await pg.goto('about:blank'); await pg.goto(URL + '#ln=' + t['id']); await pg.wait_for_timeout(3500); v = await tx()
        ok('a drive opens from its link', t['name'].split(': ')[0] in v and 'עוברים ליד' in v and 'עוד לא נסענו' in v, v[:200]); ok('who drove here: how many, the simplest car, the month, the reception, the obstacles', '2 נהגים סיפרו' in v and '4X4 עם הילוך כוח, מקורי' in v and '11.2026' in v and 'קליטה חלקית' in v and 'מדרגות סלע' in v and 'דרדרת' in v, v[v.find('מי כבר'):]); ok('no advice', not re.search('מומלץ|בטוח ל', v))
        await pg.locator('#passBox').scroll_into_view_if_needed(); await pg.screenshot(path='/tmp/rt/a2.png')
        await pg.click('[data-act=passopen]'); await pg.wait_for_timeout(300); v = await tx(); ok('telling asks for a name first', 'איך לקרוא לכם' in v and 'רוצה לשמוע מהעמותה' in v)
        await pg.fill('#regName', 'בודק'); await pg.click('[data-act=regnews]'); await pg.click('[data-act=regsend]'); await pg.wait_for_timeout(300); ok('a contact that was asked for and not written stops the sending', not sent and await pg.input_value('#regName') == 'בודק')
        await pg.screenshot(path='/tmp/rt/a3.png', full_page=False); await pg.fill('#regTel', '054-1234567'); await pg.click('[data-act=regsend]'); await pg.wait_for_timeout(600)
        ok('registered: the contact goes only with the consent', sent and sent[0][0] == '/reg' and sent[0][1].get('news') is True and sent[0][1]['tel'] == '054-1234567', sent); ls = await pg.evaluate("localStorage.getItem('masei.reg')"); ok('the phone number is not kept on the phone', '1234567' not in ls and '"news":1' in ls, ls)
        v = await tx(); ok('and straight to the four questions', 'עברתי כאן' in v and 'באיזה רכב' in v, v[:200]); await pg.click('[data-act=passsend]'); ok('no car: not sent', len(sent) == 1)
        await pg.click('[data-act=passset][data-k=lv][data-v="4"]'); await pg.click('[data-act=passset][data-k=c][data-v="2"]'); await pg.click('[data-act=passob][data-v="3"]'); await pg.click('[data-act=passob][data-v="6"]'); await pg.screenshot(path='/tmp/rt/a4.png'); await pg.click('[data-act=passsend]'); await pg.wait_for_timeout(600)
        q = sent[-1]; ok('sent: the drive, the car, the month, the reception, what was there. No place of the driver', q[0] == '/pass' and q[1]['r'] == t['id'] and q[1]['lv'] == 4 and q[1]['c'] == 2 and q[1]['o'] == [3, 6] and 'p' not in q[1] and re.fullmatch(r'20\d\d-\d\d', q[1]['m']), q); v = await tx(); ok('back at the drive, with what was told', 'סיפרתם שעברתם' in v)
        await pg.goto('about:blank'); await pg.goto(URL + '#reg'); await pg.wait_for_timeout(2500); v = await tx(); ok('the one door for registration, from any of our sites', 'שלום, בודק' in v and 'אתם רשומים' in v, v[:120]); await pg.click('[data-act=regnews]'); await pg.click('[data-act=regsend]'); await pg.wait_for_timeout(400); ok('no longer wants to hear: said to the server', sent[-1][0] == '/reg' and sent[-1][1].get('news') is False, sent[-1])
        await pg.goto('about:blank'); await pg.goto(URL + '#climbs'); await pg.wait_for_timeout(3000); v = await tx(); ok('the climbs open from a link', 'מעלות וצירים' in v and await pg.locator('#view [data-go]').count() > 20); await pg.locator('#view [data-go]', has_text='מעלה').first.click(); await pg.wait_for_timeout(1500); v = await tx(); ok('a climb has it too', 'מי כבר עבר כאן' in v, v[:300])
        CL = json.load(open('web/app/climbs.json'))['c']; await pg.goto('about:blank'); await pg.goto(URL + '#climbs'); await pg.wait_for_timeout(3000); await pg.click('[data-act=climbsours]'); await pg.wait_for_timeout(500); v = await tx(); miss = [k for k in CL if k not in v]; ok(f'all {len(CL)} climbs our people told about are in one list', len(CL) == 15 and 'מעלה פרס' not in CL and not miss, miss)
        for nm, cap in (('מעלה בוקר', 'ספטמבר 2025'), ('מעלה רמון', 'אוקטובר 2026')):
            await pg.goto('about:blank'); await pg.goto(URL + '#climbs'); await pg.wait_for_timeout(2500); await pg.click('[data-act=climbsours]'); await pg.wait_for_timeout(300); await pg.locator('#view [data-go]', has_text=nm).first.click(); await pg.wait_for_timeout(1800); v = await tx(); ok(nm + ': our photo, its month, and who told', cap in v and 'עידן פרי' in v and await pg.evaluate("(async () => { const i = document.querySelector('.ourpic img'); i.loading = 'eager'; await i.decode(); return i.naturalWidth > 300; })()"), v[:500]); ok('what we keep to ourselves is not there', 'מחלב' not in v and 'מתאים לטיולי' not in v)
        await pg.click('[data-act=passopen]'); await pg.wait_for_timeout(300); await pg.click('[data-act=passset][data-k=lv][data-v="5"]'); await pg.click('[data-act=passset][data-k=c][data-v="3"]'); await pg.click('[data-act=passsend]'); await pg.wait_for_timeout(400); ok('a climb is told by its place on the map', 'p' in sent[-1][1] and 'r' not in sent[-1][1], sent[-1])
        await pg.goto('about:blank'); await pg.goto(URL); await pg.wait_for_timeout(2500); await pg.evaluate("document.querySelector('[data-act=read]').click()"); await pg.wait_for_timeout(300); L = await pg.eval_on_selector_all('#view a.row', 'a=>a.map(x=>x.href)'); ok('our own articles', len(L) == 7 and all(x.startswith('https://www.wayofisrael.co.il/') for x in L), L); await pg.screenshot(path='/tmp/rt/a5.png')
        ok('no sideways scroll, no errors', await pg.evaluate('document.documentElement.scrollWidth') <= 390 and not er, er); await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
