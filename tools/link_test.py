#!/usr/bin/env python3
"""A link that carries a planned route (0.10.1): what the sender's phone writes, and what another phone makes of it.
usage: python3 -I tools/link_test.py URL GPX
"""
import sys, re, json, asyncio, random
import math, base64, os
from playwright.async_api import async_playwright
URL, GPX = sys.argv[1], sys.argv[2]
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});window.__shared = []; try { Object.defineProperty(navigator, 'share', { value: d => { window.__shared.push(d); return Promise.resolve(); }, configurable: true }); } catch (e) {}"
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:700]) if (extra != '' and not cond) else ''), flush=True)
async def wait_js(pg, expr, timeout=30000):
    import time
    t0 = time.time()
    while True:
        try:
            if await pg.evaluate(expr): return True
        except Exception:
            pass
        if (time.time() - t0) * 1000 > timeout: raise TimeoutError('waited for: ' + str(expr)[:120])
        await pg.wait_for_timeout(150)
def gpx_pts(path):
    s = open(path, encoding='utf-8', errors='replace').read(); out = []
    for m in re.finditer(r'<trkpt\b([^>]*)>', s):
        la, lo = re.search(r'lat="([-\d.]+)"', m.group(1)), re.search(r'lon="([-\d.]+)"', m.group(1))
        if la and lo: out.append((float(lo.group(1)), float(la.group(1))))
    return out
def far_from_line(pts, line):       # the largest distance (m) of a point of pts from the polyline
    kx = math.cos(math.radians(line[0][1])) * 111320; L = [(x * kx, y * 110540) for x, y in line]; worst = 0.0
    for x, y in pts:
        px, py = x * kx, y * 110540; best = 1e18
        for k in range(len(L) - 1):
            ax, ay = L[k]; bx, by = L[k + 1]
            if min(ax, bx) - best > px or max(ax, bx) + best < px or min(ay, by) - best > py or max(ay, by) + best < py: continue
            dx, dy = bx - ax, by - ay; q = dx * dx + dy * dy
            f = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / q)) if q else 0.0; d = math.hypot(px - ax - f * dx, py - ay - f * dy)
            if d < best: best = d
        worst = max(worst, best)
    return worst
def gpx_with_hole(src, dst, frac=0.5, hole_m=900):
    pts = gpx_pts(src); i = int(len(pts) * frac); j = i; d = 0.0
    while j + 1 < len(pts) and d < hole_m:
        d += math.hypot((pts[j + 1][0] - pts[j][0]) * 94000, (pts[j + 1][1] - pts[j][1]) * 110540); j += 1
    keep = pts[:i + 1] + pts[j + 3:]
    open(dst, 'w', encoding='utf-8').write('<?xml version="1.0"?><gpx version="1.1" creator="test"><trk><name>עם חור</name><trkseg>' + ''.join('<trkpt lat="%.6f" lon="%.6f"></trkpt>' % (la, lo) for lo, la in keep) + '</trkseg></trk></gpx>')
    return keep
def vblob(nums_and_bytes):          # a link body made by hand: ints become varints, bytes go in as they are
    out = bytearray()
    for v in nums_and_bytes:
        if isinstance(v, (bytes, bytearray)): out += v; continue
        while v > 127: out.append(v % 128 + 128); v //= 128
        out.append(v)
    return base64.urlsafe_b64encode(bytes(out)).decode().rstrip('=')
SPOTS = [[34.992001, 31.777], [35.012102, 31.767866], [35.029539, 31.774114]]
NAME = 'ערב ליד אשתאול "בדיקה" & עוד'

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def ctx_page(url=URL, init=INIT, ctx=None):
            ctx = ctx or await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx.new_page(); pg.logs = []
            pg.on('console', lambda m: pg.logs.append(m.type + ': ' + m.text[:200]) if m.type == 'error' and 'GPU stall' not in m.text and 'Failed to load resource' not in m.text else None)
            pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR ' + str(e)[:300]))
            await pg.add_init_script(init); await pg.goto(url); await wait_js(pg, 'window.__map && window.__masei && window.ROUTER && __masei.link', timeout=60000); await pg.wait_for_timeout(2500)
            return ctx, pg
        txt = lambda pg, sel: pg.evaluate("s => (document.querySelector(s) || {}).textContent || ''", sel)
        async def tap(pg, ll, wait=1300):
            xy = await pg.evaluate("ll => { const p = __map.project(ll); return [p.x, p.y]; }", ll); await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(wait)
        async def plan(pg, spots, name, snap=True):
            await pg.evaluate("([pts]) => { const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]); __map.fitBounds([[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]], { padding: { top: 160, bottom: 280, left: 90, right: 60 }, duration: 0, maxZoom: 15 }); }", [spots]); await pg.wait_for_timeout(1500)
            await pg.evaluate("document.querySelector('#view [data-act=plan]').click()"); await pg.wait_for_timeout(1200)
            on = await pg.evaluate("document.querySelector('.plsnap').getAttribute('aria-checked') === 'true'")
            if on != snap: await pg.evaluate("document.querySelector('.plsnap').click()"); await pg.wait_for_timeout(400)
            for s in spots: await tap(pg, s)
            await wait_js(pg, '!__masei.state.plan.wait && !__masei.state.plan.busy')
            await pg.evaluate("document.querySelector('#view [data-act=plandone]').click()"); await pg.wait_for_timeout(500)
            await pg.fill('#planName', name); await pg.evaluate("document.querySelector('#view [data-act=plansave]').click()"); await pg.wait_for_timeout(1500)
            return await pg.evaluate("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return r && { id: r.id, name: r.name, km: r.km, wp: r.wp, lg: r.lg, kind: r.planKind, n: r.flat.length }; })()")
        async def link_of(pg):
            await pg.evaluate("window.__shared.length = 0; document.querySelector('#view [data-act=rlink]').click()"); await pg.wait_for_timeout(400)
            sh = await pg.evaluate("window.__shared[0] || null"); return sh and sh['text']

        # ---------------- the sender
        ctx, pg = await ctx_page(); ev = pg.evaluate
        r1 = await plan(pg, SPOTS, NAME)
        ok('a planned route keeps its taps and which legs followed roads', bool(r1) and len(r1['wp']) == 3 and r1['lg'] == '11' and r1['kind'] == 2, r1 and (r1['wp'], r1['lg'], r1['kind']))
        ok('the route screen offers a link', await ev("!!document.querySelector('#view [data-act=rlink]')"))
        t1 = await link_of(pg); m = re.search(r'(https?://\S+#r=([A-Za-z0-9_-]+))', t1 or '')
        ok('the share text names the route, its length, whose it is, and ends with the link', bool(m) and NAME in t1 and 'לא נבדק' in t1 and 'האחריות על מי שנוסע' in t1 and 'מומלץ' not in t1, t1)
        blob1 = m.group(2) if m else ''; url1 = m.group(1) if m else ''
        print('  link of', len(url1), 'characters:', url1[:120], flush=True)
        ok('the link is short: under 200 characters for three taps and a Hebrew name', 0 < len(url1) < 200, len(url1))
        back = await ev("s => __masei.link.unpack(s)", blob1)
        ok('the link reads back to the same name, taps, legs and length', bool(back) and back['name'] == NAME and back['lg'] == '11' and all(abs(a[0] - c[0]) < 1.5e-5 and abs(a[1] - c[1]) < 1.5e-5 for a, c in zip(back['wp'], r1['wp'])) and abs(back['m'] - r1['km'] * 1000) < 60, back)
        mine = json.loads(await ev("localStorage.getItem('masei.mine')"))
        ok('the taps are kept on the device with the route', len(mine) == 1 and len(mine[0].get('wp') or []) == 3 and mine[0].get('lg') == '11' and 'lk' not in mine[0], {k: v for k, v in mine[0].items() if k != 'pts'})
        # after a reload the link is still offered, and is the same link
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.link', timeout=60000); await pg.wait_for_timeout(2500)
        await ev("id => document.querySelector('[data-route=\"' + id + '\"]').click()", r1['id']); await pg.wait_for_timeout(1500)
        t1b = await link_of(pg)
        ok('after closing and opening the app, the same route gives the same link', bool(t1b) and blob1 in t1b, t1b)
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(500)
        # a route with a stretch where the map has no road, and a route in straight lines
        await ev("Promise.all([__masei.graph(2), __masei.graph(3)])")
        far = await ev("""(() => { for (let k = 0; k < 4000; k++) { const c = [+(34.94 + (k % 80) * 0.002).toFixed(5), +(31.70 + Math.floor(k / 80) * 0.002).toFixed(5)]; if (ROUTER.has(2) && ROUTER.has(3) && !ROUTER.snap(c, 430)) return c; } return null; })()""")
        print('  a spot with no road within 430 m:', far, flush=True)
        r2 = await plan(pg, [SPOTS[0], SPOTS[1], far], 'עם קטע בלי דרך') if far else None
        ok('a route with a stretch off the roads: the last leg is marked straight', bool(r2) and r2['lg'] == '10' and r2['kind'] == 3, r2 and (r2['lg'], r2['kind'], far))
        t2 = await link_of(pg) if r2 else ''; blob2 = (re.search(r'#r=([A-Za-z0-9_-]+)', t2 or '') or [None, ''])[1]
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(500)
        r3 = await plan(pg, SPOTS, 'קווים ישרים', snap=False)
        ok('a route planned with the switch off: every leg straight', bool(r3) and r3['lg'] == '00' and r3['kind'] == 1, r3 and (r3['lg'], r3['kind']))
        t3 = await link_of(pg); blob3 = (re.search(r'#r=([A-Za-z0-9_-]+)', t3 or '') or [None, ''])[1]
        await ev("localStorage.setItem('masei.snap', '1')")
        # a route of the nonprofit: the link carries only its name
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(500)
        await ev("document.querySelector('[data-route=\"eshtaol-einkarem\"]').click()"); await pg.wait_for_timeout(1500)
        t4 = await link_of(pg)
        ok("a route of the nonprofit: the link is its name, with no 'of a user' line", bool(t4) and '#t=eshtaol-einkarem' in t4 and 'מסלול של משתמש' not in t4, t4)
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        # a route from a file (or a recording) has no taps: its link carries a thinned line, and says how far the line may stray
        await pg.set_input_files('#gpxFile', GPX); await pg.wait_for_timeout(2500)
        ok('a route that came from a file offers the file, and a link too', await ev("!!document.querySelector('#view [data-act=gpx]') && !!document.querySelector('#view [data-act=rlink]')"), (await txt(pg, '#view'))[:120])
        f1 = await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel), ln = __masei.link.line(r); return { name: r.name, km: r.km, gaps: r.nGaps, gapKm: r.gapKm, n: r.flat.length, ln: ln && { n: ln.wp.length, tol: ln.tol, lg1: (ln.lg.match(/1/g) || []).length } }; })()")
        t5 = await link_of(pg); m5 = re.search(r'(https?://\S+#r=([A-Za-z0-9_-]+))', t5 or ''); blob5 = m5.group(2) if m5 else ''
        ok('the link of a file: up to 300 points, thinned by 8 to 20 metres, and it says whose route it is', bool(m5) and f1['ln'] and 2 <= f1['ln']['n'] <= 300 and f1['ln']['tol'] in (8, 10, 12, 15, 20) and 'מסלול של משתמש' in t5 and 'האחריות על מי שנוסע' in t5, (f1, (t5 or '')[:160]))
        print('  the file: %s km, %d points on the map; in the link %d points, within %d m; the link is %d characters' % (f1['km'], f1['n'], f1['ln']['n'], f1['ln']['tol'], len(m5.group(1)) if m5 else 0), flush=True)
        d5 = await ev("b => __masei.link.unpack(b)", blob5)
        ok('the link reads back as the same thinned line', bool(d5) and d5['tol'] == f1['ln']['tol'] and len(d5['wp']) == f1['ln']['n'] and d5['name'] == f1['name'], d5 and (d5['tol'], len(d5['wp']), d5['name']))
        # a file with a hole in it: the hole travels in the link as a hole
        HOLE = '/tmp/qa/link_hole.gpx'; hole_pts = gpx_with_hole(GPX, HOLE)
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        await pg.set_input_files('#gpxFile', HOLE); await pg.wait_for_timeout(2500)
        f2 = await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel), ln = __masei.link.line(r); return { name: r.name, km: r.km, gaps: r.nGaps, gapKm: r.gapKm, ln: ln && { n: ln.wp.length, tol: ln.tol, lg1: (ln.lg.match(/1/g) || []).length } }; })()")
        t6 = await link_of(pg); blob6 = (re.search(r'#r=([A-Za-z0-9_-]+)', t6 or '') or [None, ''])[1]
        ok('a file with a hole: the thinned line marks the hole', f2['gaps'] == 1 and f2['ln'] and f2['ln']['lg1'] == 1 and bool(blob6), f2)
        # a very long and winding file does not fit a link, and the app says so
        LONG = os.path.join(os.path.dirname(GPX), 'r9.gpx')
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        await pg.set_input_files('#gpxFile', LONG); await pg.wait_for_timeout(4000)
        f3 = await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return { km: r.km, ln: __masei.link.line(r), text: __masei.link.text(r) }; })()")
        await ev("window.__shared.length = 0; document.querySelector('#view [data-act=rlink]').click()"); await pg.wait_for_timeout(400); t7 = await txt(pg, '#toast')
        ok('a file too long and winding for one link: nothing is shared, and the app points to the GPX file', f3['km'] > 100 and f3['ln'] is None and f3['text'] is None and 'ארוך ומפותל מדי לקישור' in t7 and 'GPX' in t7 and not await ev("window.__shared.length"), (f3['km'], t7))
        # packing and reading back, many times
        res = await ev("""(() => { let bad = 0, longest = 0; const R = (a, b) => a + Math.random() * (b - a);
          for (let t = 0; t < 400; t++) { const n = 2 + Math.floor(Math.random() * 149), wp = [], names = ['', 'א', 'מסלול הערבה 14-15.1', 'x'.repeat(60), 'נחל צין 🌄 "מעלה"'];
            for (let i = 0; i < n; i++) wp.push([+R(34.3, 35.8).toFixed(5), +R(29.6, 33.2).toFixed(5)]); let lg = ''; for (let i = 0; i < n - 1; i++) lg += Math.random() < 0.5 ? 1 : 0;
            const name = names[t % names.length], m = Math.round(R(0, 400000)), s = __masei.link.pack(name, wp, lg, m), d = s && __masei.link.unpack(s); longest = Math.max(longest, s ? s.length : 0);
            if (!d || d.lg !== lg || d.m !== m || d.wp.length !== n || d.wp.some((q, i) => Math.abs(q[0] - wp[i][0]) > 1e-9 + 1e-5 / 2 || Math.abs(q[1] - wp[i][1]) > 1e-9 + 1e-5 / 2) || d.name !== (name.trim() || 'מסלול מקישור')) bad++; }
          let badL = 0, longL = 0;
          for (let t = 0; t < 300; t++) { const n = 2 + Math.floor(Math.random() * 299), wp = [[+R(34.5, 35.5).toFixed(5), +R(30, 33).toFixed(5)]], tol = [8, 10, 12, 15, 20][t % 5];
            for (let i = 1; i < n; i++) wp.push([+Math.min(35.9, Math.max(34.1, wp[i - 1][0] + R(-0.004, 0.004))).toFixed(5), +Math.min(33.5, Math.max(29.1, wp[i - 1][1] + R(-0.004, 0.004))).toFixed(5)]);
            let lg = ''; for (let i = 0; i < n - 1; i++) lg += Math.random() < 0.03 ? 1 : 0;
            const m = Math.round(R(0, 200000)), s = __masei.link.pack('הקלטה ' + t, wp, lg, m, tol), d = s && __masei.link.unpack(s); longL = Math.max(longL, s ? s.length : 0);
            if (!d || d.tol !== tol || d.lg !== lg || d.m !== 0 || d.wp.length !== n || d.wp.some((q, i) => Math.abs(q[0] - wp[i][0]) > 1e-9 + 1e-5 / 2 || Math.abs(q[1] - wp[i][1]) > 1e-9 + 1e-5 / 2)) badL++; }
          const line = n => Array.from({ length: n }, (_, i) => [35 + i * 1e-4, 31]);
          const tooMany = __masei.link.pack('x', line(151), '', 0), tooManyL = __masei.link.pack('x', line(301), '', 0, 12), fits = !!__masei.link.pack('x', line(300), '', 0, 12), plain = __masei.link.unpack(__masei.link.pack('x', line(5), '0000', 9)).tol;
          return { bad, longest, tooMany, badL, longL, tooManyL, fits, plain }; })()""")
        ok('400 random routes of 2 to 150 taps pack and read back exactly; 151 taps are refused', res['bad'] == 0 and res['tooMany'] is None and res['longest'] < 2600, res)
        ok('300 random thinned lines of 2 to 300 points pack and read back exactly; 301 points are refused; a planned route carries no thinning', res['badL'] == 0 and res['tooManyL'] is None and res['fits'] and res['plain'] == 0 and res['longL'] <= 2600, res)
        bad_tol = await ev("b => __masei.link.unpack(b)", vblob([1, 61, 2, 0, b'\x00', 2 * 3500000, 2 * 3100000, 200, 200, 0]))
        ok_tol = await ev("b => __masei.link.unpack(b)", vblob([1, 20, 2, 0, b'\x00', 2 * 3500000, 2 * 3100000, 200, 200, 0]))
        ok('a link made by hand: thinning of 20 m reads, thinning of 61 m is refused', bad_tol is None and bool(ok_tol) and ok_tol['tol'] == 20 and len(ok_tol['wp']) == 2, (bad_tol, ok_tol))
        print('  longest link body among them:', res['longest'], 'characters', flush=True)
        ok('no errors on the sender', not pg.logs, pg.logs[:3])
        sender_mine = json.loads(await ev("localStorage.getItem('masei.mine')")); await ctx.close()

        # ---------------- another phone opens the link
        ctx, pg = await ctx_page(URL + '#r=' + blob1); ev = pg.evaluate
        await wait_js(pg, "__masei.state.routes.some(r => r.linked)", timeout=40000); await pg.wait_for_timeout(1500)
        g = await ev("(() => { const r = __masei.state.routes.find(x => x.linked); return { id: r.id, name: r.name, km: r.km, lg: r.lg, kind: r.planKind, n: r.flat.length, sel: __masei.state.sel, view: document.querySelector('#view').innerText.slice(0, 400), toast: document.querySelector('#toast').textContent }; })()")
        ok('the route arrives with its name, along the same roads and with the same length', g['name'] == NAME and g['lg'] == '11' and g['kind'] == 2 and abs(g['km'] - r1['km']) < 0.02 and abs(g['n'] - r1['n']) <= 2, (g['km'], r1['km'], g['n'], r1['n']))
        ok('it opens on its own screen, marked as received in a link and as not checked', g['sel'] == g['id'] and 'התקבל בקישור, לאורך דרכים שבמפה' in g['view'] and 'לא נבדק' in g['view'], g['view'])
        ok('the phone says whose route it is and whose responsibility', 'מהקישור נשמר במכשיר' in g['toast'] and 'האחריות על מי שנוסע' in g['toast'], g['toast'])
        mine = json.loads(await ev("localStorage.getItem('masei.mine')"))
        ok('it is kept on the device, once', len(mine) == 1 and mine[0].get('lk') == 1 and len(mine[0]['wp']) == 3, [(m.get('name'), m.get('lk')) for m in mine])
        ok('it can be driven, and sent on with the same link', await ev("!!document.querySelector('#view [data-act=go]') && !!document.querySelector('#view [data-act=rlink]')") and blob1 in (await link_of(pg) or ''))
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.link', timeout=60000); await pg.wait_for_timeout(3500)
        ok('opening the same link again adds nothing, and opens the route', len(json.loads(await ev("localStorage.getItem('masei.mine')"))) == 1 and await ev("__masei.state.sel") == g['id'])
        # the other two links, through a change of the address while the app is open
        await ev("b => { location.hash = '#r=' + b; }", blob2); await wait_js(pg, "__masei.state.routes.filter(r => r.linked).length === 2", timeout=30000); await pg.wait_for_timeout(1200)
        g2 = await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return { name: r.name, km: r.km, lg: r.lg, kind: r.planKind, view: document.querySelector('#view').innerText.slice(0, 300) }; })()")
        ok('a route with a straight stretch arrives with that stretch straight', bool(r2) and g2['lg'] == '10' and g2['kind'] == 3 and abs(g2['km'] - r2['km']) < 0.02 and 'חלקו בקו ישר' in g2['view'], (g2, r2 and r2['km']))
        ok('no errors on the receiving phone', not pg.logs, pg.logs[:3]); await ctx.close()

        # ---------------- another phone opens the link of a file: no reception is needed, the line is drawn as it came
        ctx, pg = await ctx_page(); ev = pg.evaluate
        await ctx.set_offline(True)
        await ev("b => { location.hash = '#r=' + b; }", blob5); await wait_js(pg, "__masei.state.routes.some(r => r.linked)", timeout=20000); await pg.wait_for_timeout(1500)
        h = await ev("(() => { const r = __masei.state.routes.find(x => x.linked); return { id: r.id, name: r.name, km: r.km, simp: r.simp, gaps: r.nGaps, kind: r.mineKind || null, flat: r.flat, sel: __masei.state.sel, view: document.querySelector('#view').innerText.slice(0, 600), toast: document.querySelector('#toast').textContent, go: !!document.querySelector('#view [data-act=go]') }; })()")
        orig = gpx_pts(GPX); worst = far_from_line(orig, [tuple(q) for q in h['flat']])
        ok('with no reception: the route of the file arrives, named, and can be driven', h['name'] == f1['name'] and h['sel'] == h['id'] and h['go'] and h['kind'] is None, (h['name'], h['kind']))
        ok('every point of the file is within the stated distance of the line that arrived', h['simp'] == f1['ln']['tol'] and worst <= h['simp'], (worst, h['simp']))
        ok('its length is within 3% of the file', abs(h['km'] - f1['km']) <= f1['km'] * 0.03, (h['km'], f1['km']))
        print('  farthest point of the file from the line that arrived: %.1f m (stated: up to %d m); length %s km against %s km' % (worst, h['simp'], h['km'], f1['km']), flush=True)
        ok('its screen says it came in a link, that the line is thinned and by how much, and that it was not checked', 'התקבל בקישור, קו מפושט' in h['view'] and ("עד %d מ' מההקלטה" % h['simp']) in h['view'] and 'קובץ ה-GPX' in h['view'] and 'לא נבדק' in h['view'] and 'בקווים ישרים' not in h['view'], h['view'][:300])
        ok('sent on from this phone, it is the same link', blob5 == (re.search(r'#r=([A-Za-z0-9_-]+)', await link_of(pg) or '') or [None, ''])[1])
        await ctx.set_offline(False); await pg.wait_for_timeout(800)
        await ev("b => { location.hash = '#r=' + b; }", blob6); await wait_js(pg, "__masei.state.routes.filter(r => r.linked).length === 2", timeout=20000); await pg.wait_for_timeout(600)
        t8 = await txt(pg, '#toast'); await pg.wait_for_timeout(600)
        ok('the phone says whose route it is and whose responsibility', 'מהקישור נשמר במכשיר' in t8 and 'האחריות על מי שנוסע' in t8, t8)
        h2 = await ev("(() => { const r = __masei.state.routes.find(x => x.id === __masei.state.sel); return { km: r.km, gaps: r.nGaps, gapKm: r.gapKm, simp: r.simp, flat: r.flat }; })()")
        ok('the hole in the file is a hole on this phone too, of the same length', h2['gaps'] == 1 and abs(h2['gapKm'] - f2['gapKm']) <= 0.1 and far_from_line(hole_pts, [tuple(q) for q in h2['flat']]) <= h2['simp'] + 0.5, (h2['gaps'], h2['gapKm'], f2['gapKm']))
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.link', timeout=60000); await pg.wait_for_timeout(3000)
        k = await ev("__masei.state.routes.filter(r => r.linked).map(r => [r.simp, r.nGaps, !!r.wp, r.mineKind || null])"); mine5 = json.loads(await ev("localStorage.getItem('masei.mine')"))
        ok('both are kept after closing and opening, as thinned lines received in a link', len(k) == 2 and all(x[0] in (8, 10, 12, 15, 20) and x[2] and x[3] is None for x in k) and sorted(x[1] for x in k) == [0, 1] and all(m.get('lk') == 1 and m.get('sm') for m in mine5), (k, [(m.get('lk'), m.get('sm')) for m in mine5]))
        ok('no errors on this phone', not pg.logs, pg.logs[:3]); await ctx.close()

        # ---------------- a first visit: the link waits for the terms
        NEW = "window.__shared = [];"
        ctx, pg = await ctx_page(URL + '#r=' + blob1, init=NEW); ev = pg.evaluate
        await pg.wait_for_timeout(6000)
        v0 = await ev("({ first: !document.querySelector('#first').hidden, linked: __masei.state.routes.filter(r => r.linked).length, kept: localStorage.getItem('masei.mine'), terms: localStorage.getItem('masei.terms') })")
        ok('a first visit from a link: the terms come first, and nothing from the link is opened or kept behind them', v0['first'] and v0['linked'] == 0 and not v0['kept'] and not v0['terms'], v0)
        await pg.click('#btnAgree'); await wait_js(pg, "__masei.state.routes.some(r => r.linked)", timeout=40000); await pg.wait_for_timeout(900)
        v1 = await ev("(() => { const r = __masei.state.routes.find(x => x.linked); return { name: r.name, km: r.km, sel: __masei.state.sel === r.id, toast: document.querySelector('#toast').textContent, first: !document.querySelector('#first').hidden }; })()")
        ok('after agreeing, the route from the link opens, and the phone says whose it is', v1['name'] == NAME and abs(v1['km'] - r1['km']) < 0.02 and v1['sel'] and not v1['first'] and 'האחריות על מי שנוסע' in v1['toast'], v1)
        ok('no errors on a first visit', not pg.logs, pg.logs[:3]); await ctx.close()

        # ---------------- pasting the link inside the app (on an iPhone a tapped link opens in Safari, not in the installed app)
        ctx, pg = await ctx_page(); ev = pg.evaluate
        await ev("document.querySelector('#view [data-act=routes]').click()"); await pg.wait_for_timeout(700)
        ok('the list of routes has a place to paste a link', await ev("!!document.querySelector('#linkIn') && !!document.querySelector('#view [data-act=linkopen]')"))
        await ev("document.querySelector('#view [data-act=linkopen]').click()"); await pg.wait_for_timeout(300); t_empty = await txt(pg, '#toast')
        await pg.fill('#linkIn', 'שלום, זה לא קישור https://example.com/x'); await ev("document.querySelector('#view [data-act=linkopen]').click()"); await pg.wait_for_timeout(300); t_bad = await txt(pg, '#toast')
        ok('an empty field and a text that is not a link of the app each get a plain line', 'מדביקים קודם' in t_empty and 'לא נמצא כאן קישור של מסעי' in t_bad and not await ev("__masei.state.routes.some(r => r.linked)"), (t_empty, t_bad))
        await pg.fill('#linkIn', 'היי, תפתח את זה: ' + url1 + ' '); await ev("document.querySelector('#view [data-act=linkopen]').click()")
        await wait_js(pg, "__masei.state.routes.some(r => r.linked)", timeout=40000); await pg.wait_for_timeout(1200)
        gp = await ev("(() => { const r = __masei.state.routes.find(x => x.linked); return { name: r.name, km: r.km, sel: __masei.state.sel === r.id, warn: !!document.querySelector('#view .warnbox') }; })()")
        ok('a whole message with the link in it, pasted: the route opens, same as from a tap', gp['name'] == NAME and abs(gp['km'] - r1['km']) < 0.02 and gp['sel'] and not gp['warn'], gp)
        ok('no errors with pasting', not pg.logs, pg.logs[:3]); await ctx.close()
        # an iPhone that opened the link in Safari is told where the route was kept
        ictx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem', user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.4 Mobile/15E148 Safari/604.1')
        ctx, pg = await ctx_page(URL + '#r=' + blob1, ctx=ictx); ev = pg.evaluate
        await wait_js(pg, "__masei.state.routes.some(r => r.linked)", timeout=40000); await pg.wait_for_timeout(1500)
        w = await txt(pg, '#view .warnbox')
        ok('an iPhone in Safari: the route screen says it was kept in Safari, and how to get it into the app on the home screen', 'נשמר בספארי' in w and 'מדביקים אותו' in w, w)
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(400); await ev("document.querySelector('#view [data-act=routes]').click()"); await pg.wait_for_timeout(700)
        ok('and the paste box explains the same on an iPhone', 'נפתח בספארי ולא במסעי שבמסך הבית' in await txt(pg, '#view'))
        await ctx.close()

        # ---------------- a phone with no reception and no saved map
        ctx, pg = await ctx_page(); ev = pg.evaluate
        await ev("navigator.serviceWorker.ready.then(r => !!r.active)"); await pg.wait_for_timeout(1500)
        await ctx.set_offline(True)
        await ev("b => { location.hash = '#r=' + b; }", blob1); await pg.wait_for_timeout(4000)
        t = await txt(pg, '#toast')
        ok('with no reception and no saved map the phone says what is needed, and keeps nothing', 'צריך קליטה פעם אחת' in t and not await ev("__masei.state.routes.some(r => r.linked)") and await ev("localStorage.getItem('masei.mine')") in (None, '[]'), t)
        await ev("b => { location.hash = '#r=' + b; }", blob3); await wait_js(pg, "__masei.state.routes.some(r => r.linked)", timeout=15000); await pg.wait_for_timeout(800)
        g3 = await ev("(() => { const r = __masei.state.routes.find(x => x.linked); return { name: r.name, lg: r.lg, kind: r.planKind, km: r.km }; })()")
        ok('a route in straight lines needs no road network: it opens with no reception', g3['lg'] == '00' and g3['kind'] == 1 and abs(g3['km'] - r3['km']) < 0.02, (g3, r3['km']))
        await ctx.set_offline(False)
        await ev("b => { location.hash = '#x'; location.hash = '#r=' + b; }", blob1); await wait_js(pg, "__masei.state.routes.filter(r => r.linked).length === 2", timeout=40000)
        ok('when reception is back, the same link opens', True)
        ok('no errors on that phone', not [l for l in pg.logs if 'ERR_INTERNET' not in l], pg.logs[:3]); await ctx.close()

        # ---------------- links that were cut, changed or written to do harm
        ctx, pg = await ctx_page(); ev = pg.evaluate
        evil = await ev("""(() => __masei.link.pack('<img src=x onerror="window.__xss=1"><script>window.__xss=2</scr' + 'ipt>שם', [[34.99, 31.77], [35.0, 31.78]], '0', 1200))()""")
        out = await ev("""([b1, evil]) => { const rnd = n => Array.from({ length: n }, () => 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'[Math.floor(Math.random() * 64)]).join('');
          const far = __masei.link.pack('x', [[10, 10], [11, 11]], '0', 100), flip = b1.slice(0, 20) + (b1[20] === 'A' ? 'B' : 'A') + b1.slice(21);
          const cases = { empty: '', short: 'AAAAAAAA', cut: b1.slice(0, b1.length - 7), tail: b1 + 'AAAA', outside: far, noise: rnd(300), long: rnd(5000), version: 'Ag' + b1.slice(2), notText: '!!!!####$$$$' };
          const res = {}; for (const k in cases) { let d; try { d = __masei.link.unpack(cases[k]); } catch (e) { d = 'THROWS'; } res[k] = d === null ? 'refused' : d === 'THROWS' ? 'THROWS' : 'read'; }
          for (let i = 0; i < 300; i++) { try { __masei.link.unpack(rnd(8 + Math.floor(Math.random() * 400))); } catch (e) { res.fuzz = 'THROWS'; } }
          let f = 0; try { f = __masei.link.unpack(flip); } catch (e) { f = 'THROWS'; } res.flip = f === 'THROWS' ? 'THROWS' : 'handled';
          const ev = __masei.link.unpack(evil); res.evilName = ev && ev.name; return res; }""", [blob1, evil])
        ok('cut, lengthened, foreign and random links are refused without an error', all(out[k] == 'refused' for k in ('empty', 'short', 'cut', 'tail', 'outside', 'long', 'version', 'notText')) and out.get('fuzz') != 'THROWS' and out['flip'] == 'handled' and out['noise'] in ('refused', 'read'), out)
        ok('a name written as markup loses its angle brackets', bool(out['evilName']) and '<' not in out['evilName'] and '>' not in out['evilName'], out['evilName'])
        for badlink in ('AAAAAAAA', blob1[:-7], 'x' * 3000):
            await ev("b => { location.hash = '#r=' + b; }", badlink); await pg.wait_for_timeout(900)
        t = await txt(pg, '#toast')
        ok('a broken link in the address: one plain line, and nothing is added', 'לא נקרא' in t and not await ev("__masei.state.routes.some(r => r.linked)"), t)
        await ev("b => { location.hash = '#r=' + b; }", evil); await wait_js(pg, "__masei.state.routes.some(r => r.linked)", timeout=15000); await pg.wait_for_timeout(1200)
        x = await ev("({ flag: window.__xss || 0, on: document.querySelectorAll('[onerror],[onload]').length, img: document.querySelectorAll('img[src=\"x\"]').length, h2: (document.querySelector('#view h2') || {}).textContent })")
        ok('a link whose name is markup: nothing runs, nothing lands in the page as markup', x['flag'] == 0 and x['on'] == 0 and x['img'] == 0 and 'onerror' in (x['h2'] or ''), x)
        sel0 = await ev("__masei.state.sel"); n0 = await ev("__masei.state.routes.length")
        await ev("location.hash = '#t=no-such-route'"); await pg.wait_for_timeout(600); await ev("location.hash = '#t=<img>'"); await pg.wait_for_timeout(600)
        ok('a link to a route that does not exist changes nothing', await ev("__masei.state.sel") == sel0 and await ev("__masei.state.routes.length") == n0)
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(400)
        await ev("location.hash = '#t=mahshefot'"); await pg.wait_for_timeout(1800)
        ok('a link to a route of the nonprofit opens that route', await ev("__masei.state.sel") == 'mahshefot' and await ev("!!document.querySelector('#view [data-act=go]')"))
        ok('no errors with the harmful links', not pg.logs, pg.logs[:3]); await ctx.close()
        await b.close()
    print('RESULT:', 'all passed' if not bad else f'{len(bad)} FAILED: ' + '; '.join(bad))
asyncio.run(main())
