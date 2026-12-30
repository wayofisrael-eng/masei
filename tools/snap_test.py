#!/usr/bin/env python3
"""The route planner of 0.10 in the browser: a planned line follows the roads of the map between the taps.
Checked against the roads as the map builder wrote them (build/il/roads.geojsonl), which the planner never reads.
usage: python3 -I tools/snap_test.py URL build/il/roads.geojsonl build/il/oslo.geojsonl
"""
import sys, json, math, asyncio, random
import numpy as np, shapely
from shapely.geometry import LineString, Point, shape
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
URL, ROADS, OSLO = sys.argv[1:4]
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:600]) if (extra != '' and not cond) else ''), flush=True)
def hav(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1]); h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2
    return 12742000 * math.asin(math.sqrt(h))
geoms, props = [], []
with open(ROADS) as f:
    for line in f:
        o = json.loads(line)
        if o['properties'].get('kind') == 'path' or o['geometry']['type'] != 'LineString': continue
        geoms.append(LineString(o['geometry']['coordinates'])); props.append(o['properties'])
tree = shapely.STRtree(geoms)
area_a = next(shape(json.loads(l)['geometry']) for l in open(OSLO) if json.loads(l)['properties'].get('kind') == 'A')
def off_road(pts, step=25):
    dense = []
    for p, q in zip(pts, pts[1:]):
        n = int(hav(p, q) // step); dense.append(p); dense += [(p[0] + (q[0] - p[0]) * j / (n + 1), p[1] + (q[1] - p[1]) * j / (n + 1)) for j in range(1, n + 1)]
    dense.append(pts[-1]); _, d = tree.query_nearest(shapely.points(np.array(dense)), return_distance=True, all_matches=False)
    return float(d.max()) * 110540
def along(coords, f):
    seg = [hav(p, q) for p, q in zip(coords, coords[1:])]; s = f * sum(seg)
    for k, d in enumerate(seg):
        if s <= d or k == len(seg) - 1: t = s / d if d else 0; return [coords[k][0] + (coords[k + 1][0] - coords[k][0]) * t, coords[k][1] + (coords[k + 1][1] - coords[k][1]) * t]
        s -= d
random.seed(10)
# a dirt track of 2.5 to 5 km in the Negev, graded in the map, away from the edge between two regions
cand = [i for i, g in enumerate(geoms) if props[i].get('kind') == 'track' and props[i].get('g') and 34.75 < g.coords[0][0] < 35.3 and 30.45 < g.coords[0][1] < 31.2 and len(g.coords) > 12]
cand = [i for i in cand if 2500 < sum(hav(p, q) for p, q in zip(geoms[i].coords, list(geoms[i].coords)[1:])) < 5000]
TRACK = list(geoms[random.choice(cand)].coords); TLEN = sum(hav(p, q) for p, q in zip(TRACK, TRACK[1:]))
A, B = along(TRACK, 0.08), along(TRACK, 0.92)
# a spot at least 700 m from every road, near that track
far = None
for _ in range(4000):
    c = (A[0] + random.uniform(-.12, .12), A[1] + random.uniform(-.12, .12)); _, d = tree.query_nearest(Point(c), return_distance=True, all_matches=False)
    if d[0] * 110540 > 700: far = c; break
# a street inside Area A
shapely.prepare(area_a); ina = None
for i in random.sample(range(len(geoms)), len(geoms)):
    if props[i].get('kind') in ('street', 'tertiary') and area_a.contains(geoms[i]) and geoms[i].length > 0.003 and area_a.contains(geoms[i].centroid.buffer(0.01)): ina = along(list(geoms[i].coords), 0.5); break
# a road that crosses the line between the two southern regions
print('track of', round(TLEN), 'm; far spot', far and [round(x, 4) for x in far], '; in Area A', ina and [round(x, 4) for x in ina], flush=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def open_(vw=390, vh=844, init=INIT, ctx=None):
            ctx = ctx or await b.new_context(viewport={'width': vw, 'height': vh}, locale='he-IL', timezone_id='Asia/Jerusalem'); pg = await ctx.new_page(); pg.logs = []
            pg.on('console', lambda m: pg.logs.append(m.type + ': ' + m.text[:200]) if m.type == 'error' and 'GPU stall' not in m.text and 'Failed to load resource' not in m.text else None)
            pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR ' + str(e)[:300]))
            await pg.add_init_script(init); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei', timeout=60000); await pg.wait_for_timeout(2500)
            return ctx, pg
        async def tap(pg, ll, wait=700):
            xy = await pg.evaluate("ll => { const p = __map.project(ll); return [p.x, p.y]; }", ll); await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(wait)
        async def fit(pg, pts, zmax=15):
            await pg.evaluate("([pts, zmax]) => { const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]); __map.fitBounds([[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]], { padding: { top: 150, bottom: 260, left: 60, right: 60 }, duration: 0, maxZoom: zmax }); }", [pts, zmax]); await pg.wait_for_timeout(1800)
        PLAN = "(() => { const pl = __masei.state.plan; return pl && { n: pl.pts.length, pts: pl.pts, legs: pl.legs.map(l => ({ road: l.road, m: l.m, pts: l.pts })), snaps: pl.snaps.map(s => s && { d: s.d, cls: s.cls }), km: +document.querySelector('#planKm').textContent, hint: document.querySelector('#planHint').textContent, sw: (document.querySelector('.plsnap') || { getAttribute: () => null }).getAttribute('aria-checked'), toast: document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent, dots: document.querySelectorAll('.pdot.plan').length, feats: (__map.getSource('rec')._data.features || []).map(f => f.properties.st) }; })()"

        ctx, pg = await open_(); ev = pg.evaluate
        ok('the road network is known to the app', await ev("ROUTER.ready()") and await ev("__masei.state.manifest.graph.bands.length") == 5)
        ok('nothing of it is loaded before planning starts', await ev("[0,1,2,3,4].filter(i => ROUTER.has(i)).length") == 0)
        await fit(pg, [A, B]); await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(1500)
        ok('the planner opens with its switch on', (await ev(PLAN))['sw'] == 'true')
        await tap(pg, A); await tap(pg, B, 1200); s = await ev(PLAN)
        leg = s['legs'][0] if s and s['legs'] else None
        ok('two taps on a dirt track: one leg, along roads', bool(leg) and leg['road'] and s['n'] == 2 and s['dots'] == 2 and s['feats'] == [0], s and (s['n'], s['feats'], s['toast']))
        want = TLEN * 0.84
        ok(f'its length is the length along the track between the taps ({want:.0f} m), or a shorter way that the map has', leg and hav(A, B) - 5 <= leg['m'] <= want + 25, leg and (leg['m'], want, hav(A, B)))
        d = off_road(leg['pts']) if leg else 99
        ok('every 25 m of the line lies within 4 m of a road that the map builder wrote', d <= 4, d)
        ok('both ends were moved onto the road, by less than the reach of a tap', all(x and x['d'] < 120 for x in s['snaps']) and hav(s['pts'][0], A) < 30 and hav(s['pts'][1], B) < 30, s['snaps'])
        ok('the bar counts the kilometres of the line and says it follows the roads', abs(s['km'] - leg['m'] / 1000) < 0.06 and 'לאורך הדרכים שבמפה' in s['hint'], (s['km'], s['hint']))
        if far:
            await fit(pg, [A, B, far], 13); await tap(pg, far, 900); s = await ev(PLAN)
            ok('a tap far from every road: the point stays where it was tapped, the leg is straight and drawn dashed, and the app says so once', s['n'] == 3 and s['snaps'][2] is None and not s['legs'][1]['road'] and s['feats'] == [0, 1] and 'כאן אין דרך במפה' in s['toast'] and hav(s['pts'][2], far) < 15, (s['feats'], s['toast']))
            ok('the bar says how much of the line is straight', 'קו מקווקו' in s['hint'], s['hint'])
            await pg.click('#view [data-act=planundo]'); await pg.wait_for_timeout(400); s = await ev(PLAN)
            ok('undo takes the last point and its leg away', s['n'] == 2 and len(s['legs']) == 1 and s['dots'] == 2 and s['feats'] == [0], s['feats'])
        mid = along(TRACK, 0.5)
        await fit(pg, [A, B]); await pg.click('.plsnap'); await pg.wait_for_timeout(400); await tap(pg, mid); s = await ev(PLAN)
        ok('with the switch off a tap on the road is not moved, and the leg is straight', s['sw'] == 'false' and s['snaps'][-1] is None and not s['legs'][-1]['road'] and 'ישר בין נגיעה לנגיעה' in s['hint'], (s['sw'], s['hint']))
        await pg.click('.plsnap'); await pg.wait_for_timeout(400); await tap(pg, A, 1000); s = await ev(PLAN)
        ok('switched on again, the next tap is on the road; the leg from a free point to it is straight', s['sw'] == 'true' and s['snaps'][-1] is not None and not s['legs'][-1]['road'], s['sw'])
        await tap(pg, B, 1200); s = await ev(PLAN)
        ok('and the leg after it follows the road again', s['legs'][-1]['road'] and s['feats'][-1] == 0, s['feats'])
        total = sum(l['m'] for l in s['legs'])
        await pg.click('#view [data-act=plandone]'); await pg.wait_for_timeout(500)
        note = await ev("document.querySelector('#view .note').textContent")
        ok('the save screen says the line follows roads of the open map, that the map is no promise the road is open, and how much is straight', 'לאורך דרכים שבמפה הפתוחה' in note and 'אינה אישור' in note and 'בקו ישר' in note, note)
        await pg.fill('#planName', 'ניסיון הצמדה'); await pg.click('#view [data-act=plansave]'); await pg.wait_for_timeout(3000)
        r = await ev("(() => { const r = __masei.state.routes.find(x => x.mineKind === 'plan'); return r && { name: r.name, km: r.km, gaps: r.nGaps, kind: r.planKind, skm: r.straightKm, n: r.flat.length, flat: r.flat, step: Math.max(...r.flat.slice(1).map((q, i) => Math.hypot((q[0] - r.flat[i][0]) * 95000, (q[1] - r.flat[i][1]) * 110540))), zones: !!r.zones, gr: r.gr }; })()")
        ok('saved as a route of my own: its length is the length of the plan, no stretch reads as a hole, and it is studied like any route', bool(r) and abs(r['km'] - total / 1000) < 0.15 and r['gaps'] == 0 and r['step'] < 70 and r['zones'] and bool(r['gr']), r and (r['km'], total, r['gaps'], r['step']))
        chips = await ev("document.querySelector('#view .chips').innerText")
        ok('marked as a plan that is partly straight', r['kind'] == 3 and r['skm'] > 0 and 'תכנון שלי, חלקו בקו ישר' in chips, (r['kind'], r['skm'], chips))
        ok('the track is graded in the map, and the route screen counts kilometres by grade', isinstance(r['gr'], (dict, list)) and 'דירוג' in await ev("document.querySelector('#view').innerText"), r['gr'])
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei', timeout=60000); await pg.wait_for_timeout(3000)
        r2 = await ev("(() => { const r = __masei.state.routes.find(x => x.mineKind === 'plan'); return r && [r.planKind, r.straightKm, r.km]; })()")
        ok('after a reload it is still that kind of plan, with the same length', r2 and r2[0] == 3 and r2[1] == r['skm'] and abs(r2[2] - r['km']) < 0.11, r2)
        ok('no errors on the way', not pg.logs, pg.logs[:3])

        # ---- a plan wholly on roads, and a long one
        await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(800); await fit(pg, [A, B]); await tap(pg, A, 900); await tap(pg, mid, 900); await tap(pg, B, 900)
        await pg.click('#view [data-act=plandone]'); await pg.wait_for_timeout(400); await pg.click('#view [data-act=plansave]'); await pg.wait_for_timeout(2500)
        chips = await ev("document.querySelector('#view .chips').innerText")
        ok('a plan with every tap on a road is marked "along roads of the map"', 'תכנון שלי, לאורך דרכים שבמפה' in chips, chips)
        t = await ev("(async () => { await Promise.all([0,1,2,3,4].map(i => __masei.graph(i))); const a = ROUTER.snap([35.5735, 33.2076], 300), b = ROUTER.snap([34.9482, 29.5581], 300), t0 = performance.now(), r = ROUTER.route(a, b); return [r && r.m, r && r.pts.length, performance.now() - t0, [0,1,2,3,4].filter(i => ROUTER.has(i)).length]; })()")
        ok('from Kiryat Shmona to Eilat in one leg: found in under three seconds in the browser, through all five regions', t[0] and 400000 < t[0] < 520000 and t[2] < 3000 and t[3] == 5, t)
        print(f'NOTE the longest leg there is: {t[0] / 1000:.0f} km, {t[1]} points, {t[2]:.0f} ms in the browser')
        if ina:
            r = await ev("ll => ROUTER.snap(ll, 300)", ina)
            ok('a street inside Area A is not in the road network: a tap there is not moved onto it', r is None, r)
        await ctx.close()

        # ---- without the network
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
        await ctx.route('**/map/g*.bin*', lambda route: route.abort())
        ctx, pg = await open_(ctx=ctx); ev = pg.evaluate
        await fit(pg, [A, B]); await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(1200); await tap(pg, A, 1500); await tap(pg, B, 1500); s = await ev(PLAN)
        ok('when the road network cannot be fetched: the taps are kept, the leg is straight, and the app says why', s['n'] == 2 and not s['legs'][0]['road'] and 'רשת הדרכים של האזור לא ירדה' in s['toast'], (s['n'], s['toast']))
        ok('and nothing breaks', not pg.logs, pg.logs[:3]); await ctx.close()
        ctx, pg = await open_(); ev = pg.evaluate
        await fit(pg, [A, B]); await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(1500); await tap(pg, A, 1500); await pg.wait_for_timeout(1500)
        kept = await ev("(async () => (await (await caches.open('masei-maps-1')).keys()).map(k => k.url).filter(u => /\\/g\\d\\.bin/.test(u)).length)()")
        ok('the road network of a region that was fetched once is kept on the device', kept >= 1, kept)
        await ctx.set_offline(True); await pg.reload(); await wait_js(pg, 'window.__map && window.__masei', timeout=60000); await pg.wait_for_timeout(2500)
        await fit(pg, [A, B]); await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(1200); await tap(pg, A, 1500); await tap(pg, B, 1500); s = await ev(PLAN)
        ok('with no network at all, the planner still follows the roads there', s and s['n'] == 2 and s['legs'][0]['road'], s and (s['n'], s['toast']))
        await ctx.close()

        # ---- small and lying screens
        for vw, vh in ((320, 568), (844, 390), (1280, 800)):
            ctx, pg = await open_(vw, vh); ev = pg.evaluate
            await pg.evaluate("ll => __map.jumpTo({ center: ll, zoom: 14 })", mid); await pg.wait_for_timeout(1500)
            await pg.evaluate("document.querySelector('#view [data-act=plan]').click()"); await pg.wait_for_timeout(1200)
            xy = await ev("ll => { const p = __map.project(ll); return [p.x, p.y]; }", mid); await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(1200)
            f = await ev("(() => { const q = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return r.top >= 0 && r.bottom <= innerHeight + 1 && r.left >= 0 && r.right <= innerWidth + 1 && (t === e || e.contains(t)) && r.height >= 40; }; return [q('.plsnap'), q('[data-act=plandone]'), q('[data-act=planexit]'), q('[data-act=planundo]'), document.scrollingElement.scrollWidth <= innerWidth, __masei.state.plan.pts.length]; })()")
            ok(f'the planner at {vw}x{vh}: the switch and the three buttons are whole on the screen and can be pressed', f[:5] == [True, True, True, True, True] and f[5] >= 1, f); await ctx.close()
        print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
        await b.close()
asyncio.run(main())
