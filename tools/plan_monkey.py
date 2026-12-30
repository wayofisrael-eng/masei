#!/usr/bin/env python3
"""Random use of the route planner of 0.10, with checks after every action. usage: python3 -I tools/plan_monkey.py URL W H SEED N"""
import sys, asyncio, random
from playwright.async_api import async_playwright
URL, W, H, SEED, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
CHECK = """(() => { const out = [], pl = __masei.state.plan, v = document.querySelector('#view');
  if (/undefined|NaN|\\[object|null/.test(v.innerText)) out.push('bad text: ' + (v.innerText.match(/.{0,30}(undefined|NaN|\\[object|null).{0,30}/) || [''])[0]);
  if (pl) { if (!pl.busy && !pl.wait && pl.legs.length !== Math.max(0, pl.pts.length - 1)) out.push('legs ' + pl.legs.length + ' for ' + pl.pts.length + ' points');
    if (pl.snaps.length !== pl.pts.length && !pl.busy && !pl.wait) out.push('snaps ' + pl.snaps.length + ' for ' + pl.pts.length + ' points');
    const bar = !!document.querySelector('#view [data-act=planexit]'), km = document.querySelector('#planKm'); if (bar && (!km || !isFinite(+km.textContent))) out.push('distance not a number: ' + (km && km.textContent));
    for (const l of pl.legs) { if (!(l.m >= 0) || !l.pts || l.pts.length < 2 || l.pts.some(p => !isFinite(p[0]) || !isFinite(p[1]))) { out.push('a broken leg'); break; } }
    const f = __map.getSource('rec') && __map.getSource('rec')._data; if (f && f.features && f.features.length !== pl.legs.length && !pl.busy && !pl.wait) out.push('map shows ' + f.features.length + ' legs of ' + pl.legs.length);
    if (bar && (!document.querySelector('#planHint') || !document.querySelector('#planHint').textContent.trim())) out.push('no hint line'); }
  const c = __map.getCenter(); if (!(c.lng > 33 && c.lng < 37 && c.lat > 28.5 && c.lat < 34)) out.push('map left the country');
  return out; })()"""
async def main():
    rnd = random.Random(SEED); bad, logs, trail = [], [], []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': W, 'height': H}, locale='he-IL', timezone_id='Asia/Jerusalem', **({'is_mobile': True, 'has_touch': True} if W < 1000 else {}))
        pg = await ctx.new_page()
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200] + ' @ ' + (trail[-1] if trail else '')) if m.type == 'error' and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)[:300] + ' @ ' + (trail[-1] if trail else '')))
        await pg.add_init_script(INIT); await pg.goto(URL)
        for _ in range(400):
            try:
                if await pg.evaluate("!!(window.__map && window.__masei && window.ROUTER)"): break
            except Exception: pass
            await pg.wait_for_timeout(150)
        await pg.wait_for_timeout(2500)
        spots = [[34.99, 31.78, 13], [34.80, 30.61, 13], [35.21, 31.77, 14], [35.49, 32.96, 12.5], [34.76, 32.07, 14], [35.39, 31.46, 12], [34.95, 29.56, 13], [35.10, 32.50, 13]]
        tap = (lambda x, y: pg.touchscreen.tap(x, y)) if W < 1000 else (lambda x, y: pg.mouse.click(x, y))
        saved = 0
        for i in range(N):
            kind = rnd.choices(['tap', 'tap', 'tap', 'tap', 'undo', 'snap', 'jump', 'zoom', 'done', 'exit', 'theme', 'burst', 'back'], weights=[5, 5, 5, 5, 3, 2, 2, 2, 1, 1, 1, 2, 1])[0]; desc = kind
            try:
                if not await pg.evaluate("!!__masei.state.plan"):
                    if await pg.evaluate("!!document.querySelector('#view [data-act=plan]')"): await pg.evaluate("document.querySelector('#view [data-act=plan]').click()"); desc = 'open planner'
                    else: await pg.evaluate("(document.querySelector('#view .back') || document.querySelector('[data-act=home]') || {click(){}}).click()"); desc = 'back to find the planner'
                elif kind == 'tap': x, y = rnd.uniform(30, W - 30), rnd.uniform(120, H * 0.55); desc = f'tap {x:.0f},{y:.0f}'; await tap(x, y)
                elif kind == 'burst':
                    desc = 'four fast taps'
                    for _ in range(4): await tap(rnd.uniform(30, W - 30), rnd.uniform(120, H * 0.55)); await pg.wait_for_timeout(40)
                elif kind == 'undo': await pg.evaluate("(document.querySelector('#view [data-act=planundo]:not([disabled])') || {click(){}}).click()")
                elif kind == 'snap': await pg.evaluate("(document.querySelector('#view [data-act=plansnap]') || {click(){}}).click()")
                elif kind == 'jump': s = rnd.choice(spots); desc = f'jump {s}'; await pg.evaluate("s => __map.jumpTo({ center: [s[0], s[1]], zoom: s[2] })", s)
                elif kind == 'zoom': await pg.evaluate("z => __map.jumpTo({ zoom: Math.max(9, Math.min(16, __map.getZoom() + z)) })", rnd.choice([-1.5, -1, 1, 1.5]))
                elif kind == 'theme': await pg.evaluate("__masei.flip()")
                elif kind == 'back': await pg.go_back(); desc = 'the back button of the phone'
                elif kind == 'done':
                    if await pg.evaluate("!!document.querySelector('#view [data-act=plandone]:not([disabled])')"):
                        await pg.evaluate("document.querySelector('#view [data-act=plandone]').click()"); await pg.wait_for_timeout(700)
                        if await pg.evaluate("!!document.querySelector('#view [data-act=plansave]')"):
                            if rnd.random() < 0.7: await pg.evaluate("document.querySelector('#view [data-act=plansave]').click()"); saved += 1; desc = 'save the planned route'; await pg.wait_for_timeout(900)
                            else: await pg.evaluate("document.querySelector('#view [data-act=planback]').click()"); desc = 'back from the save screen to planning'
                elif kind == 'exit': await pg.evaluate("(document.querySelector('#view [data-act=planexit]') || {click(){}}).click()")
            except Exception as ex:
                desc += ' (!' + type(ex).__name__ + ')'
            trail.append(f'{i}:{desc}')
            await pg.wait_for_timeout(rnd.choice([80, 200, 500, 1100]))
            stuck = True
            for _ in range(80):
                try:
                    if not await pg.evaluate("!!(__masei.state.plan && (__masei.state.plan.busy || __masei.state.plan.wait))"): stuck = False; break
                except Exception: stuck = False; break
                await pg.wait_for_timeout(150)
            if stuck:
                st = await pg.evaluate("(() => { const pl = __masei.state.plan; return pl && { busy: pl.busy, wait: pl.wait, n: pl.pts.length, legs: pl.legs.length, toast: document.querySelector('#toast').textContent, url: location.href.slice(0, 60) }; })()")
                bad.append(f'the planner stayed busy for 12 seconds: {st}   after {" > ".join(trail[-4:])}')
            if '-v' in sys.argv: print(trail[-1], '| stuck' if stuck else '', '| logs', len(logs), (logs[-1][:160] if logs else ''), flush=True)
            if len(logs) > 300: print('STOPPED: more than 300 errors on the page', flush=True); break
            try:
                for msg in await pg.evaluate(CHECK): bad.append(f'{msg}   after {" > ".join(trail[-4:])}')
            except Exception as ex:
                bad.append('CHECK failed: ' + str(ex)[:200] + '   after ' + ' > '.join(trail[-3:]))
        kinds = {}
        for t in trail: k = t.split(':', 1)[1].split(' ')[0]; kinds[k] = kinds.get(k, 0) + 1
        mine = await pg.evaluate("(JSON.parse(localStorage.getItem('masei.mine') || '[]')).length")
        print(f'{W}x{H} seed {SEED}: {N} actions {kinds} | routes saved by the planner: {mine}')
        print('  problems:', len(bad)); [print('   ', x[:400]) for x in list(dict.fromkeys(bad))[:12]]
        print('  console/page errors:', len(logs)); [print('   ', x[:400]) for x in list(dict.fromkeys(logs))[:12]]
        await b.close()
asyncio.run(main())
