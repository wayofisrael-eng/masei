"""The message for home (0.20.1): it leaves now, not at an hour that nobody chose; the hours can be changed; past midnight is said; and taps in towns are not on the map.  home_msg_test.py URL"""
import asyncio, sys, re, datetime
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:600]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(iso, dep=None):
            c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block'); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
            await g.clock.install(time=datetime.datetime.fromisoformat(iso))
            pts = str([[35.2 + i / 1000, 31.3, 100 + i] for i in range(120)])
            await g.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.mine', JSON.stringify([{id:'m1',name:'נחל א',rec:true,pts:" + pts + "}]));" + (f"localStorage.setItem('masei.dep', JSON.stringify({{m1:'{dep}'}}));" if dep else '') + "window.__sent=[];navigator.share=async d=>{__sent.push(d)};")
            await g.goto(URL)
            for _ in range(80):
                if await g.evaluate("!!(window.__masei && __masei.flip)"): break
                await g.wait_for_timeout(500)
            await g.wait_for_timeout(3000); await g.evaluate("document.querySelector('[data-route=m1]').click()"); await g.wait_for_timeout(1200); return g
        async def act(g, a): await g.evaluate(f"document.querySelector('#view [data-act={a}]').click()"); await g.wait_for_timeout(500)
        msg = lambda g: g.evaluate("document.querySelector('#thMsg').textContent")
        g = await page('2026-12-29T18:44:00+02:00'); await act(g, 'tellhome'); m = await msg(g); print(m)
        ok('at 18:44 it leaves at 18:45 today, not at 08:00', 'יוצאים היום ב-18:45' in m and '08:' not in m, m)
        h = re.findall(r'(היום|מחר) ב-(\d\d):(\d\d)', m); t = [(1440 if a == 'מחר' else 0) + int(x) * 60 + int(y) for a, x, y in h]; ok('leaving, end and call-me hour are in order, an hour to three apart', len(t) == 3 and t[0] < t[1] < t[2] and 60 <= t[2] - t[1] <= 180, h)
        ok('the safety line comes before the link', 0 < m.index('משטרה 100') < m.index('https://'), m); ok('nothing was sent yet', await g.evaluate('__sent.length') == 0)
        await g.fill('#thBack', '2026-12-30T01:30'); await g.dispatch_event('#thBack', 'change'); await g.wait_for_timeout(300); m = await msg(g); ok('the hour can be changed, and past midnight is said', 'עד מחר ב-01:30' in m, m)
        await g.fill('#thDep', '2026-12-29T20:45'); await g.dispatch_event('#thDep', 'change'); await g.wait_for_timeout(300); m = await msg(g); ok('leaving later moves the call-me hour with it', 'היום ב-20:45' in m and 'מחר ב-03:30' in m, m)
        await act(g, 'thsend'); s = await g.evaluate('__sent'); ok('what is seen is what is sent', len(s) == 1 and s[0]['text'].strip() == m.strip(), s)
        await g.fill('#thBack', '2026-12-29T19:00'); await g.dispatch_event('#thBack', 'change'); await g.wait_for_timeout(300); ok('an hour before leaving is not sent', await g.evaluate("document.querySelector('[data-act=thsend]').disabled")); await g.screenshot(path='/tmp/qa/home_bad.png')
        await act(g, 'route'); await act(g, 'tellhome'); await g.screenshot(path='/tmp/qa/home.png'); ok('no sideways scroll', await g.evaluate("document.querySelector('#view').scrollWidth <= document.querySelector('#view').clientWidth"))
        g = await page('2026-12-29T23:50:00+02:00'); await act(g, 'tellhome'); m = await msg(g); ok('leaving before midnight, back tomorrow', 'היום ב-23:55' in m and m.count('מחר') >= 1, m)
        g = await page('2026-12-29T18:44:00+02:00', '07:30'); await act(g, 'tellhome'); m = await msg(g); ok('an hour he chose himself is kept: tomorrow at 07:30', 'מחר ב-07:30' in m, m)
        w = await g.evaluate("fetch('openwater.json').then(r => r.json()).then(d => [d.features.length, d.features.filter(f => Math.abs(f.geometry.coordinates[0] - 34.835) < .025 && Math.abs(f.geometry.coordinates[1] - 31.942) < .02).length])"); ok("no nameless tap in Be'er Ya'akov, others stay in the open", w[0] > 500 and w[1] == 0, w)
        f = await g.evaluate("JSON.stringify(__map.getStyle().layers.filter(l => /^poi/.test(l.id)).map(l => [l.id, l.filter || 0]))"); ok('the city taps are out of the map layer', 'water' in str(f), f)
        H = await g.evaluate("fetch('heritage.json').then(r => r.json())"); W = [x for x in H['places'] if x.get('w')]; ok('48 places tell what happened there, each with its name marked in the verse', len(W) == 48 and all(0 <= x['k'][0] < x['k'][1] <= len(x['x']) for x in W), len(W))
        v = await g.evaluate("(() => { const b = document.querySelector('#backHome'); })()"); await g.evaluate("location.hash = ''"); await g.reload(); await g.wait_for_timeout(9000)
        t_ = await g.evaluate("(() => { const c = document.querySelector('.vcard'); return c && [c.dataset.her, c.querySelector('.vx').textContent, c.querySelector('.vr').textContent]; })()"); h = next((x for x in H['places'] if t_ and x['id'] == t_[0]), None); ok('the first screen opens with a verse, letter for letter as in the file, with its source', bool(h) and t_[1] == h['x'] and h['r'] in t_[2], t_)
        await g.click('.vcard'); await g.wait_for_timeout(1500); ok('a tap opens the place', await g.evaluate("document.querySelector('#view .pasuk p').textContent") == h['x'])
        ok('no errors', not errs, errs); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
