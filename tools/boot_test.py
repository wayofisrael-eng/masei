# The app must open whatever is kept on the phone: everything that the app itself saves, all at once, and broken values too.
# usage: python3 tools/boot_test.py URL
import sys, asyncio, json, time
from playwright.async_api import async_playwright
ONLY = sys.argv[2] if len(sys.argv) > 2 else ''; URL = sys.argv[1]; now = int(time.time()); bad = []
P = [35.2, 30.92]
FULL = {'masei.reports': [{'kind': k, 'p': P, 't': now * 1000} for k in ('blocked', 'mud', 'water', 'gate', 'danger', 'ranger')],
        'masei.srv': {'t': now * 1000, 'times': {}, 'notes': [{'t': 'x', 'name': 'y', 'p': P}], 'pts': [], 'go': [], 'reps': [{'k': 'mud', 'p': P, 't': now}, {'k': 'blocked', 'p': [35.1, 31], 't': now}]},
        'masei.recent': [{'name': 'ציר המצלעות', 'kind': 'track', 'p': P, 'x': 4.5}], 'masei.pts': [{'id': 'a1', 'name': 'נקודה', 'p': P, 't': now * 1000}],
        'masei.mine': [{'id': 'm1', 'name': 'שלי', 'rec': False, 'pts': [[35.2, 30.9, None], [35.21, 30.91, None], [35.22, 30.92, None]]}],
        'masei.recdraft': {'t0': now * 1000, 'pts': [[35.2, 30.9, 100], [35.201, 30.901, 101]]}, 'masei.home': {'name': 'הבית', 'kind': 'point', 'p': P}, 'masei.me': {'exp': '1', 'veh': '4', 'len': '45', 'likes': ['water']}, 'masei.themePref': 'night', 'masei.opts': {'users': True, 'her': True},
        'masei.repgone': ['ab12cd34ef'], 'masei.repdel': [{'id': 'ab12cd34ee', 'tok': 'x'}], 'masei.repvote': {'ab12cd34ef': 1}, 'masei.booterr': 1, 'masei.out': [{'path': '/rep', 'body': {'k': 'mud'}, 't': 1}], 'masei.cnt': {'open': '2026-12-28'}, 'masei.crew': [], 'masei.trips': [{'id': 't1', 't0': now * 1000, 'min': 5, 'km': 3, 'name': 'x', 'her': []}]}
import random, copy
JUNK = [None, 0, -1, 1e99, '', 'x', [], {}, [None], [[]], {'p': None}, True, 'NaN', [1, 2], {'k': 'mud', 'p': [35, 31]}]
def spoil(v, r, depth=0):
    if r.random() < 0.16 + 0.05 * depth: return r.choice(JUNK)
    if isinstance(v, dict): return {k: spoil(x, r, depth + 1) for k, x in v.items() if r.random() > 0.06}
    if isinstance(v, list): return [spoil(x, r, depth + 1) for x in v]
    return v
def srv(v): return {'masei.srv': dict(FULL['masei.srv'], **v)}
CASES = {'nothing kept': {}, 'everything kept': FULL, 'only a shared report from the server': {'masei.srv': FULL['masei.srv']}, 'only a report of my own': {'masei.reports': FULL['masei.reports']},
         'wrong shapes': {k: v for k, v in zip(FULL, [5, 'x', [], {}, [None, 3], 7, [], 'z', None, {'grades': 'no'}])}, 'broken server data': srv({'reps': [None, 4, {'k': 'mud'}, {'k': 'mud', 'p': ['a', 2], 't': 'x'}], 'notes': 4, 'go': 'x', 'pts': [None]})}
for seed in range(60): CASES[f'spoiled at random, {seed}'] = {k: spoil(copy.deepcopy(v), random.Random(seed * 1000 + i)) for i, (k, v) in enumerate(FULL.items())}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for name, kv in [x for x in CASES.items() if ONLY in x[0]]:
            c = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem'); g = await c.new_page(); logs = []
            g.on('pageerror', lambda e: logs.append('PAGEERROR ' + (e.stack or str(e))[:520])); g.on('console', lambda m: logs.append(m.text[:300]) if 'MAPERR' in m.text or 'MASEIERR' in m.text else None)
            await g.add_init_script("localStorage.setItem('masei.terms','2');" + ''.join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(json.dumps(v, ensure_ascii=False))});" for k, v in kv.items()))
            await g.goto(URL); await g.wait_for_timeout(4500)
            ok = await g.evaluate("!!window.__map && !/המפה לא נפתחה/.test(document.querySelector('#view').innerText) && document.querySelector('#view').innerText.length > 40")
            if ok:                                      # and the screens that read what was kept
                for a in ('report', 'climbs', 'routes', 'settings', 'offline'):
                    await g.evaluate(f"(() => {{ const e = document.querySelector('#view [data-act={a}]'); if (e) e.click(); }})()"); await g.wait_for_timeout(250); await g.evaluate("(() => { const e = document.querySelector('#view .back'); if (e) e.click(); })()"); await g.wait_for_timeout(150)
            good = ok and not logs; print(('PASS ' if good else 'FAIL ') + 'opens with: ' + name, logs[:3] or '', flush=True)
            if not good: bad.append(name)
            await c.close()
        await b.close()
    print('FAILED: ' + ', '.join(bad) if bad else 'ALL PASSED'); sys.exit(bool(bad))
asyncio.run(main())
