# Random use of the prototype with checks after every action. usage: python3 tools/monkey.py W H SEED N [touch]
import sys, asyncio, random, json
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
W, H, SEED, N = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); TOUCH = 'touch' in sys.argv
QUERIES = ['נחל צין', 'עין עקב', 'מכתש', '195068 502351', 'ערד', 'חניון', 'זזזז', 'מעלה', '31.3, 35.2', 'א', 'יער', "ג'בל", 'Ein', '  ', 'נחל עדשה', 'פארן', '224343/579567', '"><b>x', 'כביש 90']
async def main():
    rnd = random.Random(SEED)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': W, 'height': H}, **({'is_mobile': True, 'has_touch': True, 'device_scale_factor': 2} if TOUCH else {}))
        pg = await ctx.new_page(); logs = []; trail = []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text[:200]} @ {trail[-1] if trail else ""}') if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300] + ' @ ' + (trail[-1] if trail else '')))
        await pg.add_init_script("window.__ext = 0; window.open = () => { window.__ext++; return null; }; document.addEventListener('click', e => { const a = e.target.closest && e.target.closest('a[href]'); if (a && /^(https?:|waze:|whatsapp:|tel:|geo:)/.test(a.getAttribute('href'))) { e.preventDefault(); window.__ext++; } }, true);")
        if __import__('os').environ.get('MASEI_SEED'):       # 0.10: a log of drives and saved points, so that the random taps reach the summary and the log too
            await pg.add_init_script("if (!localStorage.getItem('masei.trips')) { localStorage.setItem('masei.trips', JSON.stringify([{ id: 't1', t0: Date.now() - 86400000, min: 95, km: 17.8, rid: 'none', name: 'מאשתאול לעין כרם', her: ['hab3fd96', 'hae05348'] }, { id: 't2', t0: Date.now() - 5 * 86400000, min: 12, km: 3.1, rid: 'none', name: 'פלמחים', her: [] }])); }")
        await pg.goto(__import__('os').environ.get('MASEI_URL', 'http://localhost:8765/index.html')); await pg.wait_for_timeout(2500)
        tap = (lambda x, y: pg.touchscreen.tap(x, y)) if TOUCH else (lambda x, y: pg.mouse.click(x, y))
        bad = []
        CHECK = """(() => { const nav = document.body.classList.contains('driving'), pd = __map.getPadding(), v = document.querySelector('#view'), sh = document.querySelector('#sheet');
          const out = [];
          if (!nav && (pd.top || pd.bottom || pd.left || pd.right)) out.push('padding left on the map: ' + JSON.stringify(pd));
          if (!nav && !__map.isMoving() && Math.abs(__map.getPitch()) > 1) out.push('pitch left at ' + __map.getPitch());
          if (document.querySelector('#navTop').hidden === nav) out.push('nav bar and driving state disagree');
          if (!v.innerText.trim()) out.push('empty sheet');
          if (!/peek|half|full|gone/.test(sh.className)) out.push('sheet class ' + sh.className);
          if (document.querySelector('#fabs').hidden !== nav) out.push('map buttons hidden=' + document.querySelector('#fabs').hidden + ' nav=' + nav);
          const c = __map.getCenter(); if (!(c.lng > 33 && c.lng < 37 && c.lat > 28.5 && c.lat < 34)) out.push('map left the country: ' + c.lng.toFixed(2) + ',' + c.lat.toFixed(2));
          if (/undefined|NaN|\\[object|null/.test(v.innerText)) out.push('bad text in sheet: ' + (v.innerText.match(/.{0,30}(undefined|NaN|\\[object|null).{0,30}/) || [''])[0]);
          return out; })()"""
        for i in range(N):
            kind = rnd.choices(['button', 'button', 'button', 'button', 'search', 'map', 'mapright', 'drag', 'theme', 'handle', 'key'], k=1)[0]
            desc = kind
            try:
                if not await pg.locator('#first').is_hidden():
                    await pg.locator('#btnAgree').click(timeout=3000); desc = 'agree'
                elif kind == 'button':
                    els = await pg.evaluate("""[...document.querySelectorAll('#view button, #view a, #view .check, #top button, #fabs button, #view [data-go], #view input[type=range]')].map((e, i) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); const top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return { i, x: r.x + r.width / 2, y: r.y + r.height / 2, ok: r.width > 4 && r.height > 4 && r.y > 0 && r.bottom < innerHeight && s.visibility !== 'hidden' && !!top && (e === top || e.contains(top)), t: (e.dataset.act || e.dataset.route || e.id || e.textContent.trim().slice(0, 18) || e.tagName), imp: e.dataset.act === 'import' }; }).filter(e => e.ok && !e.imp)""")
                    if els:
                        e = rnd.choice(els); desc = 'tap ' + e['t']; await tap(e['x'], e['y'])
                elif kind == 'search':
                    q = rnd.choice(QUERIES); desc = 'search ' + q; await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', q)
                elif kind == 'map':
                    x, y = rnd.uniform(20, (W - 460) if W > 900 else W - 20), rnd.uniform(110, H * 0.45); desc = f'map tap {x:.0f},{y:.0f}'; await tap(x, y)
                elif kind == 'mapright':
                    x, y = rnd.uniform(20, (W - 460) if W > 900 else W - 20), rnd.uniform(110, H * 0.45); desc = f'map long/right {x:.0f},{y:.0f}'
                    if TOUCH:
                        cdp = await ctx.new_cdp_session(pg)
                        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]}); await pg.wait_for_timeout(750)
                        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await cdp.detach()
                    else: await pg.mouse.click(x, y, button='right')
                elif kind == 'drag':
                    x, y = rnd.uniform(60, (W - 500) if W > 900 else W - 60), rnd.uniform(130, H * 0.4); dx, dy = rnd.uniform(-90, 90), rnd.uniform(-60, 60); desc = 'map drag'
                    if TOUCH:
                        cdp = await ctx.new_cdp_session(pg)
                        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
                        for k in range(1, 9): await pg.wait_for_timeout(16); await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x + dx * k / 8, 'y': y + dy * k / 8}]})
                        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await cdp.detach()
                    else:
                        await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x + dx, y + dy, steps=6); await pg.mouse.up()
                elif kind == 'theme': desc = 'theme'; await pg.evaluate("__masei.flip()")
                elif kind == 'handle':
                    r = await pg.evaluate("(() => { const r = document.querySelector('#grab').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width]; })()")
                    if r[2] > 0: desc = 'handle tap'; await tap(r[0], r[1])
                elif kind == 'key':
                    k = rnd.choice(['Escape', 'Enter', 'Tab']); desc = 'key ' + k; await pg.keyboard.press(k)
            except Exception as ex:
                desc += ' (!' + type(ex).__name__ + ')'
            trail.append(f'{i}:{desc}')
            await pg.wait_for_timeout(rnd.choice([120, 250, 600, 1300]))
            try:
                await wait_js(pg, "!__map.isMoving()", timeout=6000)
            except Exception: pass
            await pg.wait_for_timeout(120)
            try:
                for msg in await pg.evaluate(CHECK): bad.append(f'{msg}   after {" > ".join(trail[-4:])}')
            except Exception as ex:
                bad.append('CHECK failed: ' + str(ex)[:200] + '   after ' + ' > '.join(trail[-3:]))
        kinds = {}
        for t in trail: k = t.split(':', 1)[1].split(' ')[0]; kinds[k] = kinds.get(k, 0) + 1
        print(f'{W}x{H} seed {SEED} {"touch" if TOUCH else "mouse"}: {N} actions {kinds} | external links blocked: {await pg.evaluate("__ext")}')
        acts = {}
        for t in trail:
            d = t.split(':', 1)[1]
            if d.startswith('tap '): acts[d[4:]] = acts.get(d[4:], 0) + 1
        print('  taps:', ', '.join(f'{k}×{v}' for k, v in sorted(acts.items(), key=lambda kv: -kv[1])[:40]))
        print('  problems:', len(bad)); [print('   ', x[:330]) for x in list(dict.fromkeys(bad))[:12]]
        print('  console/page errors:', len(logs)); [print('   ', x[:330]) for x in list(dict.fromkeys(logs))[:12]]
        await b.close()
asyncio.run(main())
