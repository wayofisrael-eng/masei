"""A route that passes where cars were pulled out of mud (0.25).  mud_test.py URL"""
import sys, json, asyncio, os, datetime
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright
URL = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); bad = []; T0 = datetime.datetime.now(ZoneInfo('Asia/Jerusalem')).date()
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + ((' | ' + str(x)[:500]) if not c else ''), flush=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        D = json.load(open(HERE + '/../web/app/rescues.json', encoding='utf-8')); c = await b.new_context(viewport={'width': 360, 'height': 740}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block'); await c.route('https://*/**', lambda r: r.abort())
        g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); await g.add_init_script(INIT); await g.goto(URL); await g.wait_for_timeout(8000)
        ids = await g.evaluate("window.__masei.state.routes.filter(r => r.cat !== 'trail').map(r => [r.id, r.parts ? 1 : 0])"); rid = ids[0][0]
        start = await g.evaluate("id => { const r = window.__masei.state.routes.find(x => x.id === id); return [(r.bbox[0][0] + r.bbox[1][0]) / 2, (r.bbox[0][1] + r.bbox[1][1]) / 2, JSON.stringify(r.parts || '').slice(0, 80)]; }", rid); print(rid, start)
        P = await g.evaluate("id => { const r = window.__masei.state.routes.find(x => x.id === id), f = v => Array.isArray(v) && typeof v[0] === 'number' && v[0] > 34 && v[0] < 36 && v[1] > 29 && v[1] < 34 ? v : Array.isArray(v) ? v.map(f).find(Boolean) : null; return f(r.parts) || f(r.pts) || f(r.line); }", rid); print(P)
        async def shown(near, days):
            d = json.loads(json.dumps(D)); [x.update(p=[round(P[0], 2), round(P[1], 2)]) for x in d['s'] if near and x['id'] == near]
            await c.unroute('**/rescues.json*'); await c.route('**/rescues.json*', lambda r: r.fulfill(json=d)); await g.reload(); await g.wait_for_timeout(7000)
            await g.evaluate("([id, mm]) => { const a = JSON.parse(localStorage.getItem('masei.wx') || '{}'); if (a[id]) delete a[id]; localStorage.setItem('masei.wx', JSON.stringify(a)); }", [rid, days]); await g.evaluate("id => document.querySelector(`[data-route=\"${id}\"]`) ? document.querySelector(`[data-route=\"${id}\"]`).click() : document.querySelector('[data-act=routes]').click()", rid); await g.wait_for_timeout(1200)
            await g.evaluate("id => { const e = document.querySelector(`[data-route=\"${id}\"]`); if (e) e.click(); }", rid); await g.wait_for_timeout(1800)
            if days is not None:
                await c.route('https://api.open-meteo.com/**', lambda r: r.fulfill(json=[{'daily': {'time': [(T0 + datetime.timedelta(days=k)).isoformat() for k in (-1, 0, 1)], **{f: [5, 5, 5] for f in ('temperature_2m_max', 'temperature_2m_min', 'precipitation_probability_max', 'wind_speed_10m_max', 'wind_gusts_10m_max')}, 'precipitation_sum': days}, 'elevation': 100}] * 3)); await g.evaluate("(document.querySelector('[data-act=wxget]') || {click(){}}).click()"); await g.wait_for_timeout(2500)
            return await g.evaluate("[(document.querySelector('#mudBox') || {}).innerText || '', !!document.querySelector('.mudbox.wet'), !!document.querySelector('#mudBox')]")
        r = await shown('', None); ok('a route far from any mud: nothing is said', r[2] and r[0] == '', r)
        r = await shown('ashdod', None); ok('a route that passes there: said quietly', 'כבר חילצנו רכבים מבוץ' in r[0] and 'אזור אשדוד' in r[0] and not r[1], r)
        r = await shown('rosh', None); ok('mud in a town car park does not count', r[0] == '', r)
        r = await shown('ashdod', [0, 0, 6]); ok('rain tomorrow: louder, by itself when the forecast comes', r[1] and 'גשם' in r[0], r); await g.evaluate("document.querySelector('#mudBox').scrollIntoView({block: 'center'})"); await g.wait_for_timeout(400); await g.screenshot(path='/tmp/qa/mud.png')
        r = await shown('ashdod', [0, 0, 0]); ok('dry days: quiet', r[0] and not r[1], r)
        z = await g.evaluate("(() => { const q = document.querySelector('#mudBox .lnk').getBoundingClientRect(), v = document.querySelector('#view'); return [q.height >= 43.5, v.scrollWidth <= v.clientWidth + 1]; })()"); ok('it can be touched, and nothing is cut', z == [True, True], z)
        await g.evaluate("document.querySelector('#mudBox [data-act=rescues]').click()"); await g.wait_for_timeout(900); ok('it opens the stories', 'המחלצים שלנו' in await g.evaluate("document.querySelector('#view').innerText"))
        ok('no errors', not errs, errs[:3]); await b.close(); print('RESULT all passed' if not bad else 'RESULT FAILED ' + str(bad))
asyncio.run(main())
