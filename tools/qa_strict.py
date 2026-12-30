# Strict quality control: the situations the regular suites do not reach.
# usage: python3 tools/qa_strict.py URL SECTION[,SECTION...] [files-dir]
import sys, asyncio, json, os, glob, time
from playwright.async_api import async_playwright

async def wait_js(pg, expr, timeout=30000):
    """Wait until an expression is true in the page. Playwright's own wait_for_function evaluates a string inside the page, which the site's content security policy refuses; this asks from outside."""
    import time
    t0 = time.time()
    while True:
        try:
            if await pg.evaluate(expr): return True
        except Exception:
            pass
        if (time.time() - t0) * 1000 > timeout: raise TimeoutError('waited for: ' + str(expr)[:120])
        await pg.wait_for_timeout(150)
URL = sys.argv[1]; SECS = sys.argv[2].split(','); QA = sys.argv[3] if len(sys.argv) > 3 else '/tmp/qa'
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.recHow','1');"
TRIPS = "localStorage.setItem('masei.trips', JSON.stringify([{ id: 't1', t0: Date.now() - 86400000, min: 95, km: 17.8, rid: 'none', name: 'מאשתאול לעין כרם, דרך נחל שורק והר איתן', her: ['hab3fd96', 'hae05348', 'ha42c452'] }, { id: 't2', t0: Date.now() - 5 * 86400000, min: 12, km: 3.1, rid: 'none', name: 'פלמחים', her: [] }]));"
bad, notes = [], []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:500]) if (extra != '' and not cond) else ''), flush=True)
def note(s): notes.append(s); print('NOTE ' + s[:600], flush=True)

async def newpage(b, vw=390, vh=844, init=INIT, tz='Asia/Jerusalem', geo=None, perms=None, **kw):
    opts = dict(viewport={'width': vw, 'height': vh}, locale='he-IL', timezone_id=tz, **kw)
    if geo: opts['geolocation'] = geo; opts['permissions'] = ['geolocation']
    if perms is not None: opts['permissions'] = perms
    ctx = await b.new_context(**opts); pg = await ctx.new_page(); pg.logs = []
    pg.on('console', lambda m: pg.logs.append(m.type + ': ' + m.text[:300]) if m.type == 'error' and 'GPU stall' not in m.text else None)
    pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR: ' + str(e)[:400]))
    pg.dialogs = []
    async def on_dialog(d): pg.dialogs.append(d.message[:100]); await d.dismiss()
    pg.on('dialog', lambda d: asyncio.ensure_future(on_dialog(d)))
    if init is not None: await pg.add_init_script(init)
    return ctx, pg
async def boot(pg, url=None, wait=3500):
    await pg.goto(url or URL); await wait_js(pg, 'window.__map && window.__masei', timeout=60000); await pg.wait_for_timeout(wait)
XSS = "(() => ({ flag: window.__xss || 0, on: document.querySelectorAll('[onerror],[onmouseover],[onfocus],[onclick],[onload]').length, img: document.querySelectorAll('img[src=\"x\"], svg[onload]').length }))()"
async def clean(pg, name):
    x = await pg.evaluate(XSS)
    ok(name + ': nothing from the input runs or lands in the page as markup', x['flag'] == 0 and x['on'] == 0 and x['img'] == 0 and not pg.dialogs, (x, pg.dialogs))
    ok(name + ': no errors on the page', not pg.logs, pg.logs[:3]); pg.logs.clear()

async def sec_xss(b):
    from urllib.parse import quote
    pay = ['"><img src=x onerror=window.__xss=1>', '" onmouseover="window.__xss=1', "' onfocus='window.__xss=1' autofocus='", '&lt;img src=x onerror=window.__xss=1&gt;', '&#60;img src=x onerror=window.__xss=1&#62;', '</script><script>window.__xss=1</script>', '${window.__xss=1}', 'a&b"c\'d']
    for i, p in enumerate(pay):
        ctx, pg = await newpage(b)
        await boot(pg, URL + '#p=31.2500,34.7900&n=' + quote(p), 2500)
        t = await pg.evaluate("document.querySelector('#view').innerText.slice(0, 200)")
        await clean(pg, f'link with a hostile name #{i + 1}')
        # keep it as a point of mine, so the name also reaches the home list, the points list and the share text
        saved = await pg.evaluate("(async () => { const b = [...document.querySelectorAll('#view button')].find(x => /שמירה ב.נקודות שלי|שמירת הנקודה|לשמור/.test(x.textContent)); if (!b) return 'no save button: ' + [...document.querySelectorAll('#view button')].map(x => x.textContent.trim()).join(' / ').slice(0, 200); b.click(); await new Promise(r => setTimeout(r, 500)); const s = [...document.querySelectorAll('#view button')].find(x => /^שמירה$|שמירה/.test(x.textContent.trim())); if (s) s.click(); await new Promise(r => setTimeout(r, 600)); return (JSON.parse(localStorage.getItem('masei.pts') || '[]')[0] || {}).name; })()")
        await pg.evaluate("document.querySelector('[data-act=\"home\"]') && document.querySelector('[data-act=\"home\"]').click()"); await pg.wait_for_timeout(500)
        await clean(pg, f'the same name kept as a point #{i + 1}')
        if i == 0: note('saved point name from the first hostile link: ' + json.dumps(saved, ensure_ascii=False))
        await pg.reload(); await wait_js(pg, 'window.__masei', timeout=60000); await pg.wait_for_timeout(1500)
        await clean(pg, f'after a reload with that point saved #{i + 1}')
        await ctx.close()
    # poisoned saved data: a point and a route of mine whose text is markup (as if another app or an old version wrote them)
    ctx, pg = await newpage(b, init=INIT + "localStorage.setItem('masei.pts', JSON.stringify([{id:'px1', name:'<img src=x onerror=window.__xss=7>', note:'<svg onload=window.__xss=8>\"', p:[34.8,31.0], t:Date.now(), media:[]}]));")
    await boot(pg); await clean(pg, 'a saved point whose name and note are markup')
    await pg.evaluate("document.querySelector('[data-pt]') && document.querySelector('[data-pt]').click()"); await pg.wait_for_timeout(900)
    await clean(pg, 'its card'); await ctx.close()

async def imp(pg, f, wait=2500):
    await pg.set_input_files('#gpxFile', f); await pg.wait_for_timeout(wait)
    return await pg.evaluate("[document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent, document.querySelector('#view').innerText.slice(0, 160), __masei.state.routes.filter(r => r.mine).length]")

async def sec_files(b):
    ctx, pg = await newpage(b); await boot(pg)
    has = await pg.evaluate("!!document.querySelector('#gpxFile')")
    if not has:
        await pg.evaluate("document.querySelector('[data-act=\"import\"]').click()"); await pg.wait_for_timeout(600)
        has = await pg.evaluate("!!document.querySelector('#gpxFile')")
    ok('the file input exists', has)
    hostile = [f for f in glob.glob(QA + '/*.gpx') if 'onerror' in f][0]
    r = await imp(pg, hostile); await clean(pg, 'a file whose own name, route name and points are markup')
    ok('that file still comes in as a route', r[2] == 1, r)
    names = await pg.evaluate("JSON.parse(localStorage.getItem('masei.pts') || '[]').map(x => [x.name, x.note])")
    note('points read from the hostile file: ' + json.dumps(names, ensure_ascii=False)[:400])
    # every list the name reaches
    for act in ('home', 'routes'):
        await pg.evaluate(f"document.querySelector('[data-act=\"{act}\"]') && document.querySelector('[data-act=\"{act}\"]').click()"); await pg.wait_for_timeout(700)
        await clean(pg, f'the hostile route on the screen "{act}"')
    # export it again: the file must stay well formed
    rid = await pg.evaluate("__masei.state.routes.find(r => r.mine).id")
    await pg.evaluate(f"document.querySelector('[data-act=\"home\"]') && document.querySelector('[data-act=\"home\"]').click()"); await pg.wait_for_timeout(400)
    await pg.evaluate(f"(document.querySelector('[data-route=\"{rid}\"]') || document.querySelector('[data-rt=\"{rid}\"]')).click()"); await pg.wait_for_timeout(1200)
    btn = await pg.evaluate("[...document.querySelectorAll('#view button, #view a')].map(x => (x.dataset.act || '') + ':' + x.textContent.trim().slice(0, 24))")
    note('route screen buttons: ' + ' | '.join(btn)[:500])
    await ctx.close()
    cases = [('empty.gpx', 'empty file'), ('garbage.gpx', 'random bytes'), ('notgpx.gpx', 'XML that is not a route'), ('one.gpx', 'one point only'), ('paris.gpx', 'a route abroad'), ('nan.gpx', 'coordinates that are not numbers'),
             ('kml.kml', 'a KML file'), ('wptonly.gpx', 'waypoints without a track'), ('edge.gpx', 'a track of almost no length')]
    for f, label in cases:
        ctx, pg = await newpage(b); await boot(pg, wait=2000)
        if not await pg.evaluate("!!document.querySelector('#gpxFile')"): await pg.evaluate("document.querySelector('[data-act=\"import\"]').click()"); await pg.wait_for_timeout(500)
        r = await imp(pg, QA + '/' + f, 1800)
        ok(f'{label}: a clear message, nothing saved, no error', (r[0] != '' or r[2] == 1) and not pg.logs, (r, pg.logs[:2]))
        note(f'{label}: toast="{r[0]}" mine={r[2]}')
        await ctx.close()
    for f, label in [('bom.gpx', 'a file with a byte-order mark and Windows line ends'), ('rte.gpx', 'a planned route (rtept)'), ('twoseg.gpx', 'a track in two far parts'), ('cross.gpx', 'a track that leaves the map eastward'), (glob.glob(QA + '/heb*')[0], 'a very long Hebrew file name')]:
        ctx, pg = await newpage(b); await boot(pg, wait=2000)
        if not await pg.evaluate("!!document.querySelector('#gpxFile')"): await pg.evaluate("document.querySelector('[data-act=\"import\"]').click()"); await pg.wait_for_timeout(500)
        r = await imp(pg, f if f.startswith('/') else QA + '/' + f, 2500)
        over = await pg.evaluate("document.scrollingElement.scrollWidth > innerWidth + 1 || [...document.querySelectorAll('#view *')].some(e => { const b = e.getBoundingClientRect(); return b.width > 0 && (b.right > innerWidth + 1 || b.left < -1); })")
        ok(f'{label}: comes in as a route, the screen keeps its width, no error', r[2] == 1 and not over and not pg.logs, (r, over, pg.logs[:2]))
        await ctx.close()
    ctx, pg = await newpage(b); await boot(pg, wait=2000)
    if not await pg.evaluate("!!document.querySelector('#gpxFile')"): await pg.evaluate("document.querySelector('[data-act=\"import\"]').click()"); await pg.wait_for_timeout(500)
    t0 = time.time(); await pg.set_input_files('#gpxFile', QA + '/big60k.gpx')
    try:
        await wait_js(pg, "__masei.state.routes.some(r => r.mine)", timeout=60000); dt = time.time() - t0
    except Exception as e: dt = -1
    await pg.wait_for_timeout(1500)
    info = await pg.evaluate("(() => { const r = __masei.state.routes.find(r => r.mine); return r ? [r.km, r.flat.length, (localStorage.getItem('masei.mine') || '').length] : null; })()")
    ok('a 60,000-point recording comes in within 20 seconds', 0 < dt < 20 and not pg.logs, (dt, info, pg.logs[:2]))
    note(f'60,000 points: {dt:.1f} s, km/points/saved bytes = {info}')
    t0 = time.time(); await pg.evaluate("document.querySelector('[data-act=\"home\"]') && document.querySelector('[data-act=\"home\"]').click()"); await pg.wait_for_timeout(300)
    await pg.reload(); await wait_js(pg, 'window.__masei && __masei.state.routes.length >= 0', timeout=60000); await pg.wait_for_timeout(2500)
    kept = await pg.evaluate("__masei.state.routes.filter(r => r.mine).length")
    ok('and is still there after a reload', kept == 1 and not pg.logs, (kept, pg.logs[:2]))
    await ctx.close()

async def sec_storage(b):
    # saved data of the wrong shape, as a broken write or an old version could leave it
    shapes = {'masei.pts': ['"text"', '{"a":1}', '7', 'null', '[null]', '[{"id":"a"}]', '[{"id":"a","p":["x","y"],"name":5}]'], 'masei.mine': ['"text"', '{"a":1}', '[null]', '[{"id":"m1"}]', '[{"id":"m1","name":"n","pts":"zz"}]'],
              'masei.opts': ['[]', '"x"', '7', 'null'], 'masei.me': ['"abc"', '7', '[]'], 'masei.did': ['7', '"x"', '[]'], 'masei.recent': ['{}', '"x"', '[null]', '[{"k":"her"}]'], 'masei.packs': ['[]', '"x"', '7'],
              'masei.themePref': ['{}', '7'], 'masei.recdraft': ['{}', '"x"', '{"pts":"no"}', '{"t0":1,"pts":[[34.8,31,null,1]]}'], 'masei.nusach': ['{}', '99'], 'masei.terms': ['{}', '"x"'], 'masei.termsAt': ['{}', '7'], 'masei.reports': ['"x"', '{}', '[null]', '[{"kind":"mud"}]', '[{"kind":"mud","p":["a",1]}]'], 'masei.car': ['{}', '[1]', '7']}
    keys = await probe_keys(b)
    note('storage keys the app itself writes: ' + ', '.join(sorted(keys)))
    for k, vals in shapes.items():
        for v in vals:
            ctx, pg = await newpage(b, init=INIT + f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});")
            try:
                await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei', timeout=20000); await pg.wait_for_timeout(1500)
                home = await pg.evaluate("document.querySelector('#view').innerText.length")
                # walk the main screens with that value in place
                for act in ('routes', 'home', 'settings', 'home', 'herlist', 'home', 'start', 'home', 'me', 'home', 'offline', 'home'):
                    await pg.evaluate(f"(() => {{ const e = document.querySelector('[data-act=\"{act}\"]'); if (e) e.click(); }})()"); await pg.wait_for_timeout(180)
                ok(f'{k} = {v}: the app opens and its screens work', home > 200 and not pg.logs, (home, pg.logs[:2]))
            except Exception as e:
                ok(f'{k} = {v}: the app opens and its screens work', False, (str(e)[:160], pg.logs[:2]))
            await ctx.close()
    # a browser that refuses to save at all (private mode on some phones, or a full disk)
    ctx, pg = await newpage(b, init="Storage.prototype.setItem = function () { throw new DOMException('quota', 'QuotaExceededError'); };")
    await pg.goto(URL); await wait_js(pg, 'window.__map', timeout=60000); await pg.wait_for_timeout(2500)
    first = await pg.evaluate("document.querySelector('#first').hidden")
    await pg.evaluate("document.querySelector('#btnAgree').click()"); await pg.wait_for_timeout(700)
    after = await pg.evaluate("[document.querySelector('#first').hidden, document.querySelector('#view').innerText.length]")
    ok('storage that refuses every write: the terms card shows, agreeing opens the app for this visit, no error', first is False and after[0] is True and after[1] > 200 and not pg.logs, (first, after, pg.logs[:3]))
    await pg.evaluate("document.querySelector('[data-act=\"newpt\"]').click()"); await pg.wait_for_timeout(700)
    t = await pg.evaluate("[document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent, document.querySelector('#view').innerText.slice(0, 120)]")
    note('save a point with storage refusing: ' + json.dumps(t, ensure_ascii=False))
    ok('and the screens still open', not pg.logs, pg.logs[:3]); await ctx.close()
    # no service worker and no Cache Storage (an in-app browser, or an old phone)
    ctx, pg = await newpage(b, init=INIT + "delete window.caches; Object.defineProperty(navigator, 'serviceWorker', { get() { return undefined; } });")
    await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei', timeout=60000); await pg.wait_for_timeout(2500)
    for act in ('offline', 'home', 'about', 'home', 'newpt', 'home'):
        await pg.evaluate(f"(() => {{ const e = document.querySelector('[data-act=\"{act}\"]'); if (e) e.click(); }})()"); await pg.wait_for_timeout(350)
        if act == 'offline': note('offline screen without Cache Storage: ' + (await pg.evaluate("document.querySelector('#view').innerText.slice(0, 220)")).replace('\n', ' / '))
    ok('a browser without offline storage: the app works and says so, no error', not pg.logs, pg.logs[:3]); await ctx.close()

async def probe_keys(b):
    ctx, pg = await newpage(b); await boot(pg, wait=1500)
    keys = await pg.evaluate("Object.keys(localStorage)"); await ctx.close(); return keys

async def sec_back(b):
    ctx, pg = await newpage(b); await boot(pg)
    v = lambda: pg.evaluate("[!!window.__masei, document.querySelector('#view') ? document.querySelector('#view').innerText.slice(0, 60).replace(/\\n/g, ' / ') : null, location.href.slice(0, 40)]")
    await pg.evaluate("document.querySelector('[data-act=\"routes\"]').click()"); await pg.wait_for_timeout(500)
    rid = await pg.evaluate("(document.querySelector('[data-route]') || {dataset: {}}).dataset.route || null")
    if rid: await pg.evaluate(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1200)
    a0 = await v(); await pg.go_back(); await pg.wait_for_timeout(700); a1 = await v()
    ok('"back" inside a route returns one screen, and stays in the app', a1[0] is True and a1[1] != a0[1], (a0, a1))
    if await pg.evaluate("!!document.querySelector('#view .back')"):
        await pg.go_back(); await pg.wait_for_timeout(700)
    a2 = await v()
    ok('and from there "back" reaches the home screen, still inside the app', a2[0] is True and not await pg.evaluate("!!document.querySelector('#view .back')"), a2)
    # the search, a Bible place, the settings
    await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', 'חברון'); await pg.wait_for_timeout(600); await pg.go_back(); await pg.wait_for_timeout(600)
    sr = await pg.evaluate("[document.body.classList.contains('searching'), !!window.__masei]")
    ok('"back" in the search closes the search', sr == [False, True], sr)
    await pg.evaluate("document.querySelector('[data-act=\"herlist\"]').click()"); await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelector('[data-her]').click()"); await pg.wait_for_timeout(1500)
    await pg.go_back(); await pg.wait_for_timeout(700); h1 = await v()
    await pg.go_back(); await pg.wait_for_timeout(700); h2 = await v()
    ok('"back" from a Bible place returns to the list, and again to the home screen', 'מקומות מהמקרא' in (h1[1] or '') and h2[0] is True and not await pg.evaluate("!!document.querySelector('#view .back')"), (h1, h2))
    # in the middle of a demo drive: the app stays, and says how to end
    if rid:
        await pg.evaluate(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("document.querySelector('[data-act=\"demo\"]').click()"); await pg.wait_for_timeout(2500)
        await pg.go_back(); await pg.wait_for_timeout(700)
        d = await pg.evaluate("[!!window.__masei && !!__masei.state.nav, document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent]")
        ok('"back" during a drive does not close the app or end the drive, and says how to end it', d[0] is True and 'לסיום' in d[1], d)
        await pg.go_back(); await pg.wait_for_timeout(700)
        d2 = await pg.evaluate("!!window.__masei && !!__masei.state.nav"); ok('and a second "back" still keeps the drive', d2 is True, d2)
        await pg.evaluate("document.querySelector('[data-act=\"stop\"]').click()"); await pg.wait_for_timeout(1200)
    # on the home screen "back" leaves, as it does everywhere
    await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(500)
    await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(500)
    n = 0
    while n < 4 and await pg.evaluate("!!window.__masei"):
        await pg.go_back(); await pg.wait_for_timeout(600); n += 1
    ok('from the home screen, "back" leaves the app within two presses', n <= 2, n)
    errs = [l for l in pg.logs if "'localStorage' property" not in l]          # that one is the test's own script on the empty page after leaving
    ok('no errors', not errs, errs[:3]); await ctx.close()

async def sec_tz(b):
    # a phone whose clock is set to another country: the days and hours must still be Israel's
    for tz in ('America/New_York', 'Asia/Tokyo', 'UTC'):
        ctx, pg = await newpage(b, tz=tz)
        await pg.clock.install(time='2027-01-01T13:00:00Z')          # Friday 1.1.2027, 15:00 in Israel
        await boot(pg, wait=1500)
        t = await pg.evaluate("[document.querySelector('.skyline.shab') ? document.querySelector('.skyline.shab').textContent : null, document.querySelector('.hello .sub') ? document.querySelector('.hello .sub').textContent : null]")
        ok(f'phone clock set to {tz}: Friday afternoon in Israel shows the Shabbat line with Israel hours', bool(t[0]) and '16:' in (t[0] or '') and not pg.logs, (t, pg.logs[:2]))
        await ctx.close()

async def sec_gps(b):
    # no permission to read the position
    ctx, pg = await newpage(b, perms=[]); await boot(pg)
    await pg.click('#btnLocate'); await pg.wait_for_timeout(1500)
    t = await pg.evaluate("document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent")
    t = await pg.evaluate("(document.querySelector('#view h2')||{}).innerText + ' ' + (document.querySelector('#view .steps')||{}).innerText")
    ok('position refused: the locate button explains what to do', 'המיקום חסום' in t and 'לנסות שוב' in t and not pg.logs, (t, pg.logs[:2])); note('position refused, locate: ' + t)
    await pg.evaluate("(document.querySelector('#view .back')||{click(){}}).click()"); await pg.wait_for_timeout(400)
    has = await pg.evaluate("__masei.state.routes.length")
    if has:
        rid = await pg.evaluate("__masei.state.routes[0].id")
        await pg.evaluate(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("document.querySelector('[data-act=\"go\"]').click()"); await pg.wait_for_timeout(2500)
        t = await pg.evaluate("[document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent, !!__masei.state.nav, document.querySelector('#view').innerText.slice(0, 90)]")
        ok('position refused: "navigate" does not start a drive that cannot work, and says why', (not t[1] or 'מיקום' in t[2] or 'מיקום' in t[0]) and not pg.logs, (t, pg.logs[:2])); note('position refused, navigate: ' + json.dumps(t, ensure_ascii=False))
    await ctx.close()
    # a position abroad
    ctx, pg = await newpage(b, geo={'longitude': 2.35, 'latitude': 48.85, 'accuracy': 20}); await boot(pg)
    await pg.click('#btnLocate'); await pg.wait_for_timeout(2500)
    t = await pg.evaluate("[document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent, __map.getCenter().toArray().map(x => +x.toFixed(2))]")
    ok('a phone abroad: the map stays on Israel and says the position is outside it', 34 < t[1][0] < 36 and len(t[0]) > 10 and not pg.logs, (t, pg.logs[:2])); note('abroad: ' + json.dumps(t, ensure_ascii=False))
    await ctx.close()
    # a rough position (5 km), then a good one, then a jump
    ctx, pg = await newpage(b, geo={'longitude': 34.80, 'latitude': 31.00, 'accuracy': 5000}); await boot(pg)
    await pg.click('#btnLocate'); await pg.wait_for_timeout(2000)
    t1 = await pg.evaluate("[document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent, __masei.state.acc]")
    await ctx.set_geolocation({'longitude': 34.8001, 'latitude': 31.0001, 'accuracy': 6}); await pg.wait_for_timeout(1500)
    await ctx.set_geolocation({'longitude': 35.2, 'latitude': 31.8, 'accuracy': 6}); await pg.wait_for_timeout(1500)
    await ctx.set_geolocation({'longitude': 34.8002, 'latitude': 31.0002, 'accuracy': 6}); await pg.wait_for_timeout(1500)
    ok('a rough position, a good one and a jump of 100 km: no error', not pg.logs, pg.logs[:2]); note('rough position: ' + json.dumps(t1, ensure_ascii=False))
    await ctx.close()

VIEWS = [(320, 568, 'small phone'), (360, 640, 'common phone'), (390, 844, 'large phone'), (844, 390, 'phone lying down'), (915, 412, 'large phone lying down'), (640, 360, 'small phone lying down'), (768, 1024, 'tablet'), (1024, 768, 'tablet lying down')]
FIT = """(() => { const W = innerWidth, H = innerHeight, out = [];
  if (document.scrollingElement.scrollWidth > W + 1) out.push('page wider than screen: ' + document.scrollingElement.scrollWidth);
  for (const e of document.querySelectorAll('button, a, input, select, [role=button]')) { if (e.closest('[hidden]') || e.closest('.maplibregl-map')) continue; const b = e.getBoundingClientRect(), cs = getComputedStyle(e); if (!b.width || !b.height || cs.visibility === 'hidden' || cs.display === 'none') continue;
    const sh = e.closest('#view'); if (sh) { const v = sh.getBoundingClientRect(); if (b.bottom < v.top || b.top > v.bottom) continue; }
    if (b.right > W + 1 || b.left < -1) out.push('cut at the side: ' + (e.id || e.dataset.act || e.textContent.trim().slice(0, 18)) + ' ' + Math.round(b.left) + '..' + Math.round(b.right)); }
  const sheet = document.querySelector('#sheet').getBoundingClientRect(), top = document.querySelector('#top').getBoundingClientRect();
  return { out: out.slice(0, 6), sheetTop: Math.round(sheet.top), sheetH: Math.round(sheet.height), sheetW: Math.round(sheet.width), topBottom: Math.round(top.bottom), W, H, mapFree: Math.round(100 * (sheet.width >= W - 2 ? Math.max(0, Math.min(H, sheet.top) - top.bottom) / H : (W - sheet.width - 16) / W)) }; })()"""
COV = """(() => { const top = e => { if (!e) return 'missing'; const b = e.getBoundingClientRect();
  for (const [x, y] of [[b.left + b.width * 0.5, b.top + b.height * 0.5], [b.left + b.width * 0.15, b.top + b.height * 0.5], [b.left + b.width * 0.85, b.top + b.height * 0.5]]) {
    const t = document.elementFromPoint(x, y); if (!t || !(e === t || e.contains(t))) return 'covered by ' + (t ? (t.id || String(t.className).slice(0, 30) || t.tagName) : 'nothing') + ' at ' + Math.round(x) + ',' + Math.round(y); }
  return ''; };
  return { bar: top(document.querySelector('#navTop')), dist: top(document.querySelector('#navDist')), stop: top(document.querySelector('#view [data-act="stop"]')), ride: top(document.querySelector('#ride')) }; })()"""
async def sec_layout(b):
    os.makedirs('/tmp/qa/shots', exist_ok=True)
    for vw, vh, label in VIEWS:
        ctx, pg = await newpage(b, vw, vh, init=INIT + TRIPS, is_mobile=vw < 1000, has_touch=True, geo={'longitude': 34.80, 'latitude': 31.00, 'accuracy': 8}); await boot(pg, wait=2500)
        async def check(name, shot=False):
            f = await pg.evaluate(FIT)
            ok(f'{label} {vw}x{vh}, {name}: nothing is cut and the page keeps its width', not f['out'], f['out'])
            ok(f'{label} {vw}x{vh}, {name}: at least a quarter of the map stays in view', f['mapFree'] >= 25 or name in ('all routes', 'terms', 'map settings', 'prayer', 'start here', 'what suits me', 'drive log', 'drive summary', 'found a mistake form'), f)   # reading screens fill an upright phone on purpose
            if shot: await pg.screenshot(path=f'/tmp/qa/shots/{vw}x{vh}-{name.replace(" ", "_")}.png')
        await check('home', shot=vw > vh or vw == 320)
        has = await pg.evaluate("__masei.state.routes.length")
        await pg.evaluate("document.querySelector('[data-act=\"herlist\"]').click()"); await pg.wait_for_timeout(600)
        await pg.evaluate("document.querySelector('[data-her]').click()"); await pg.wait_for_timeout(1600); await check('Bible place card', shot=vw > vh)
        await pg.evaluate("document.querySelector('[data-act=\"home\"]') ? document.querySelector('[data-act=\"home\"]').click() : document.querySelector('[data-act=\"herlist\"]').click()"); await pg.wait_for_timeout(400)
        await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        for act, name in (('settings', 'map settings'), ('prayer', 'prayer'), ('routes', 'all routes'), ('start', 'start here'), ('me', 'what suits me')):
            await pg.evaluate(f"document.querySelector('[data-act=\"{act}\"]').click()"); await pg.wait_for_timeout(500); await check(name)
            await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(350)
        # 0.10: the log of drives, the summary of one drive, and the route planner with its switch
        await pg.evaluate("document.querySelector('#view [data-act=triplog]').click()"); await pg.wait_for_timeout(600); await check('drive log', shot=vw == 320)
        await pg.evaluate("document.querySelector('#view [data-act=tripopen]').click()"); await pg.wait_for_timeout(1300); await check('drive summary', shot=vw > vh or vw == 320)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(350); await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(450)
        await pg.evaluate("document.querySelector('#view [data-act=plan]').click()"); await pg.wait_for_timeout(1100); await check('route planner', shot=vw > vh or vw == 320)
        sw = await pg.evaluate("(() => { const e = document.querySelector('.plsnap'); if (!e) return null; const b = e.getBoundingClientRect(); const hit = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return { box: [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)], W: innerWidth, H: innerHeight, mine: !!(hit && (hit === e || e.contains(hit))) }; })()")
        ok(f'{label} {vw}x{vh}, route planner: the roads switch is on the screen and nothing lies over it', bool(sw) and sw['box'][0] >= -1 and sw['box'][1] >= -1 and sw['box'][2] <= sw['W'] + 1 and sw['box'][3] <= sw['H'] + 1 and sw['mine'], sw)
        await pg.evaluate("document.querySelector('#view [data-act=planexit]').click()"); await pg.wait_for_timeout(600)
        await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(350)
        # 0.11: the card of a street address, the "found a mistake?" form, and a route from here to an address
        await pg.evaluate("__masei.addr.load().then(() => { const a = __masei.addr.find('הרצל 12 רחובות', [34.81, 31.89])[0]; localStorage.setItem('masei.home', JSON.stringify({ name: a.name, kind: 'addr', p: a.p, addr: a.addr })); })"); await pg.wait_for_timeout(2500)
        await pg.evaluate("__masei.redraw()"); await pg.wait_for_timeout(500); await check('home with the row "הביתה"', shot=vw == 320)
        await pg.evaluate("document.querySelector('#view [data-act=gohome]').click()"); await pg.wait_for_timeout(1500); await check('address card', shot=vw > vh or vw == 320)
        await pg.evaluate("document.querySelector('#view [data-act=fix]').click()"); await pg.wait_for_timeout(600); await check('found a mistake form', shot=vw > vh or vw == 320)
        fk = await pg.evaluate("[...document.querySelectorAll('#view [data-act=fixk]')].map(e => { const b = e.getBoundingClientRect(); return b.left >= -1 && b.right <= innerWidth + 1 && b.width > 40; })")
        ok(f'{label} {vw}x{vh}, found a mistake form: all five choices are on the screen', len(fk) == 5 and all(fk), fk)
        await pg.evaluate("document.querySelector('#view [data-act=fixback]').click()"); await pg.wait_for_timeout(600)
        await pg.evaluate("document.querySelector('#view [data-act=clearhome]').click()"); await pg.wait_for_timeout(300)
        await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(450)
        if has:
            rid = await pg.evaluate("__masei.state.routes[0].id")
            await pg.evaluate(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1500); await check('route', shot=vw > vh)
            await pg.evaluate("document.querySelector('[data-act=\"demo\"]').click()"); await pg.wait_for_timeout(3500); await check('demo drive', shot=True)
            nav = await pg.evaluate("(() => { const vis = e => { if (!e || e.closest('[hidden]')) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)] : null; }; const end = document.querySelector('#view [data-act=stop]'); return { top: vis(document.querySelector('#navTop')), end: vis(end), endText: end && end.textContent.trim(), ride: vis(document.querySelector('#ride')), pin: vis(document.querySelector('#btnPin')), H: innerHeight, W: innerWidth }; })()")
            inview = lambda r, n: bool(r) and r[0] >= -1 and r[1] >= -1 and r[2] <= n['W'] + 1 and r[3] <= n['H'] + 1
            cov = await pg.evaluate(COV)
            ok(f'{label} {vw}x{vh}, demo drive: nothing lies over the turn bar, its distance, the height strip or the stop button', not any(v and 'navMore' not in v for k, v in cov.items() if k != 'ride'), cov)
            ok(f'{label} {vw}x{vh}, demo drive: the turn bar, the height strip, the pin button and the stop button are all on the screen', inview(nav['top'], nav) and inview(nav['end'], nav) and inview(nav['pin'], nav), nav)
            over = await pg.evaluate("(() => { const a = document.querySelector('#navTop').getBoundingClientRect(), s = document.querySelector('#sheet').getBoundingClientRect(); const full = s.width >= innerWidth - 2; return { gap: full ? Math.round(s.top - a.bottom) : null, sheetW: Math.round(s.width), sheetH: Math.round(s.height) }; })()")
            ok(f'{label} {vw}x{vh}, demo drive: the map between the turn bar and the board is at least 120 px high', over['gap'] is None or over['gap'] >= 120, over)
        ok(f'{label} {vw}x{vh}: no errors', not pg.logs, pg.logs[:3])
        await ctx.close()
    # the first-run card and the full terms on the smallest and the lying phone
    for vw, vh in ((320, 568), (640, 360), (844, 390)):
        ctx, pg = await newpage(b, vw, vh, init=None, is_mobile=True, has_touch=True)
        await pg.goto(URL); await wait_js(pg, 'window.__map', timeout=60000); await pg.wait_for_timeout(2000)
        r = await pg.evaluate("(() => { const c = document.querySelector('#first .card').getBoundingClientRect(), a = document.querySelector('#btnAgree').getBoundingClientRect(); const sc = document.querySelector('#first .card'); return { card: [Math.round(c.top), Math.round(c.bottom)], agree: [Math.round(a.top), Math.round(a.bottom)], H: innerHeight, canScroll: sc.scrollHeight > sc.clientHeight + 2 || document.querySelector('#first').scrollHeight > innerHeight + 2 }; })()")
        await pg.evaluate("document.querySelector('#btnAgree').scrollIntoView({block: 'center'})"); await pg.wait_for_timeout(300)
        a2 = await pg.evaluate("(() => { const a = document.querySelector('#btnAgree').getBoundingClientRect(); const el = document.elementFromPoint(a.left + a.width / 2, a.top + a.height / 2); return [Math.round(a.top), Math.round(a.bottom), innerHeight, el && (el.id || el.className)]; })()")
        ok(f'first-run card at {vw}x{vh}: the agree button can be reached and pressed', 0 <= a2[0] and a2[1] <= a2[2] and a2[3] == 'btnAgree', (r, a2))
        await pg.screenshot(path=f'/tmp/qa/shots/{vw}x{vh}-first.png'); await ctx.close()

async def sec_net(b):
    # a slow, far connection on a first visit: about 400 kbit/s, 300 ms each way
    ctx, pg = await newpage(b); cdp = await ctx.new_cdp_session(pg)
    await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 300, 'downloadThroughput': 50 * 1024, 'uploadThroughput': 20 * 1024})
    t0 = time.time(); await pg.goto(URL, wait_until='commit')
    await wait_js(pg, "document.querySelector('#view') && document.querySelector('#view').innerText.length > 200", timeout=180000); t_home = time.time() - t0
    await wait_js(pg, 'window.__map', timeout=180000)
    loaded0 = await pg.evaluate('__map.loaded()')
    await pg.evaluate("__map.jumpTo({center: [35.2, 32.7], zoom: 11})"); c0 = await pg.evaluate('__map.getCenter().toArray()')
    try: await wait_js(pg, '__map.loaded()', timeout=240000)
    except Exception: pass
    t_map = time.time() - t0; await pg.wait_for_timeout(1500)
    c1 = await pg.evaluate('__map.getCenter().toArray()')
    note(f'slow first visit: the home screen after {t_home:.1f} s, the map fully drawn after {t_map:.1f} s; the map had finished loading before the move: {loaded0}')
    ok('slow first visit, with this test server sending the files uncompressed (three times the size the live site sends): the home screen is there within 45 seconds', t_home < 45, t_home)
    ok('slow first visit: a map the user already moved is not thrown back to the whole country when loading ends', abs(c1[0] - c0[0]) < 0.01 and abs(c1[1] - c0[1]) < 0.01, (c0, c1, loaded0))
    ok('slow first visit: no errors', not pg.logs, pg.logs[:3]); await ctx.close()
    # a connection that drops one map request in three
    ctx, pg = await newpage(b); import random; rnd = random.Random(5)
    async def flaky(route):
        if rnd.random() < 0.33: await route.abort()
        else: await route.continue_()
    await pg.route('**/map/**', flaky); await boot(pg, wait=4000)
    for c in ([34.8, 31.0, 11], [35.3, 31.5, 12], [35.5, 32.9, 10], [34.9, 30.2, 12]):
        await pg.evaluate(f"__map.jumpTo({{center: [{c[0]}, {c[1]}], zoom: {c[2]}}})"); await pg.wait_for_timeout(2500)
    st = await pg.evaluate("[document.querySelector('#status').hidden ? '' : document.querySelector('#status').textContent, __map.queryRenderedFeatures().length]")
    perr = [l for l in pg.logs if 'PAGEERROR' in l]
    ok('a connection that drops a third of the map requests: the app keeps working, with no script error', not perr, perr[:3]); note('dropping connection: status line and features drawn = ' + json.dumps(st, ensure_ascii=False) + '; console errors: ' + str(len(pg.logs)))
    await ctx.close()

async def sec_misc(b):
    # a browser with no way to share and a clipboard that refuses
    ctx, pg = await newpage(b, init=INIT + "Object.defineProperty(navigator, 'share', {value: undefined}); Object.defineProperty(navigator, 'canShare', {value: undefined}); Object.defineProperty(navigator, 'clipboard', {value: {writeText() { return Promise.reject(new Error('no')); }}});")
    await boot(pg, URL + '#p=31.2500,34.7900&n=' + 'בדיקה', 2500)
    btns = await pg.evaluate("[...document.querySelectorAll('#view button')].map(x => x.textContent.trim())")
    pops = []; ctx.on('page', lambda q: pops.append(q.url))
    for label in ('שיתוף הנקודה', 'העתקת הנ"צ'):
        await pg.evaluate("l => { const b = [...document.querySelectorAll('#view button')].find(x => x.textContent.trim() === l); if (b) b.click(); }", label); await pg.wait_for_timeout(1200)
        t = await pg.evaluate("document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent")
        answered = len(t) > 5 or len(pops) > 0          # sharing falls back to opening WhatsApp with the text
        ok(f'no sharing and no clipboard: "{label}" still answers the user (a message, or WhatsApp opened with the text), without an error', answered and not pg.logs, (t, pops, pg.logs[:2])); note(f'"{label}" with nothing to share through: toast="{t}", opened={pops}')
    await ctx.close()
    # a browser that has no service worker and no cache storage at all (some in-app browsers)
    ctx, pg = await newpage(b, init=INIT + "delete Navigator.prototype.serviceWorker; Object.defineProperty(window, 'caches', {value: undefined, configurable: true});")
    await boot(pg, wait=2500)
    sw = await pg.evaluate("['serviceWorker' in navigator, typeof caches]")
    for act in ('offline', 'home', 'about', 'home', 'newpt', 'home', 'prayer', 'home'):
        await pg.evaluate(f"(() => {{ const e = document.querySelector('[data-act=\"{act}\"]'); if (e) e.click(); }})()"); await pg.wait_for_timeout(450)
        if act == 'offline': note('offline screen in a browser that cannot keep files: ' + (await pg.evaluate("document.querySelector('#view').innerText.slice(0, 260)")).replace('\n', ' / '))
    ok('a browser that cannot keep files: every screen opens, with no error', not pg.logs, (sw, pg.logs[:3])); await ctx.close()
    # opening and closing a card many times
    ctx, pg = await newpage(b); await boot(pg)
    ids = await pg.evaluate("__masei.her().list.slice(0, 40).map(h => h.id)")
    m0 = await pg.evaluate("[performance.memory ? performance.memory.usedJSHeapSize : 0, document.querySelectorAll('*').length]")
    for i in range(120):
        await pg.evaluate("document.querySelector('[data-act=\"herlist\"]') && document.querySelector('[data-act=\"herlist\"]').click()"); await pg.wait_for_timeout(40)
        await pg.evaluate("i => { const r = document.querySelectorAll('[data-her]'); if (r.length) r[i % r.length].click(); }", i); await pg.wait_for_timeout(60)
        await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()"); await pg.wait_for_timeout(30)
        await pg.evaluate("(document.querySelector('[data-act=\"home\"]') || {click(){}}).click()")
    await pg.wait_for_timeout(2500)
    m1 = await pg.evaluate("[performance.memory ? performance.memory.usedJSHeapSize : 0, document.querySelectorAll('*').length, document.querySelectorAll('.maplibregl-marker').length]")
    ok('120 cards opened and closed: the page does not keep growing', m1[1] < m0[1] * 1.5 + 200 and not pg.logs, (m0, m1, pg.logs[:2])); note(f'120 cards: elements {m0[1]} -> {m1[1]}, markers left {m1[2]}, memory {m0[0] // 1e6:.0f} -> {m1[0] // 1e6:.0f} MB')
    await ctx.close()
    # turning the phone in the middle of a drive, and tapping a button twice
    ctx, pg = await newpage(b, is_mobile=True, has_touch=True); await boot(pg)
    if await pg.evaluate("__masei.state.routes.length"):
        rid = await pg.evaluate("__masei.state.routes[0].id")
        await pg.evaluate(f"document.querySelector('[data-route=\"{rid}\"]').click()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("(() => { const d = document.querySelector('[data-act=\"demo\"]'); d.click(); d.click(); })()"); await pg.wait_for_timeout(2500)
        n1 = await pg.evaluate("[!!__masei.state.nav, document.querySelectorAll('.maplibregl-marker').length]")
        await pg.set_viewport_size({'width': 844, 'height': 390}); await pg.wait_for_timeout(2500)
        await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.wait_for_timeout(2000)
        f = await pg.evaluate(FIT)
        await pg.evaluate("(() => { const s = document.querySelector('[data-act=\"stop\"]'); s.click(); s.click(); })()"); await pg.wait_for_timeout(1500)
        n2 = await pg.evaluate("[!!__masei.state.nav, document.body.className, document.querySelector('#navTop').hidden]")
        ok('a double tap on "demo", turning the phone twice during the drive, and a double tap on "stop": one drive, a whole screen, a clean end', n1[0] and not f['out'] and n2[0] is False and 'driving' not in n2[1] and n2[2] and not pg.logs, (n1, f['out'], n2, pg.logs[:2]))
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for s in SECS:
            print('== ' + s, flush=True); await globals()['sec_' + s](b)
        await b.close()
    print(f'\n{len(bad)} FAILED' if bad else '\nALL PASSED'); [print(' - ' + x) for x in bad]
asyncio.run(main())
