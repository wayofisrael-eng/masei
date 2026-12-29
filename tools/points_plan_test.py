# my points (with a photo) and the first route planner
import sys, asyncio, os, base64, urllib.parse
from playwright.async_api import async_playwright
URL = sys.argv[1]
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mP8z8BQz0AEYBxVSF+FABJADveWkH6oAAAAAElFTkSuQmCC')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
        pg = await ctx.new_page(); logs, bad = [], []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1'); window.__opened = []; window.open = u => { window.__opened.push(String(u)); return null; };")
        await pg.goto(URL); await pg.wait_for_timeout(3500)
        ev = pg.evaluate
        def ok(name, cond, extra=''):
            print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:260] if extra != '' else ''), flush=True)
            if not cond: bad.append(name)
        title = lambda: ev("(document.querySelector('#view h2') || {textContent: ''}).textContent")
        acts = await ev("[...document.querySelectorAll('#view .act span')].map(x => x.textContent)")
        ok('home has four clear actions first, and three more in the menu', acts[:2] == ['מסלולים', 'תכנון'] and acts[3:] == ['חילוץ', 'דיווח מהשטח', 'הקלטת מסלול', 'שמירת נקודה'], acts)
        # ---- a point: long press, save with a name and a note
        await ev("__map.jumpTo({center:[35.30,31.20],zoom:13})"); await pg.wait_for_timeout(2500)
        await pg.mouse.click(200, 300, button='right'); await pg.wait_for_timeout(1200)
        ok('a long press opens a point card with a save button', await ev("!!document.querySelector('#view [data-act=ptform]')"), await title())
        await pg.click('#view [data-act=ptform]'); await pg.wait_for_timeout(400)
        await pg.fill('#ptName', 'חניה טובה <b>ללילה</b>'); await pg.fill('#ptNote', 'צל אחר הצהריים, מקום לשלושה רכבים')
        await pg.click('#view [data-act=ptsave]'); await pg.wait_for_timeout(600)
        st = await ev("JSON.parse(localStorage.getItem('masei.pts'))")
        ok('the point is saved on the device', len(st) == 1 and st[0]['name'].startswith('חניה טובה') and 'צל' in st[0]['note'], st[0]['name'])
        ok('a name with markup stays text', await ev("document.querySelectorAll('#view h2 b').length") == 0 and '<b>' in await title(), await title())
        ok('a pin for it is on the map', await ev("document.querySelectorAll('.mypin').length") == 1)
        # ---- a photo for the point
        await pg.set_input_files('#ptFile', {'name': 'x.png', 'mimeType': 'image/png', 'buffer': PNG}); await pg.wait_for_timeout(1500)
        m = await ev("JSON.parse(localStorage.getItem('masei.pts'))[0].media")
        shown = await ev("document.querySelectorAll('#ptMedia img').length")
        ctype = await ev("caches.open('masei-media-1').then(c => c.keys()).then(async ks => ks.length ? (await (await caches.open('masei-media-1')).match(ks[0])).headers.get('content-type') : 'none')")
        ok('a photo is kept with the point and shown on its card', len(m) == 1 and shown == 1, f'{len(m)} file, shown {shown}, kept as {ctype}')
        ok('the photo is re-encoded (camera details dropped)', ctype == 'image/jpeg', ctype)
        await pg.click('#view [data-act=share]'); await pg.wait_for_timeout(500)
        op = await ev("window.__opened"); sh = urllib.parse.unquote(op[-1].split('text=')[1]) if op else ''
        ok('sharing the point carries its name, its note and a Masei link', all(x in sh for x in ('חניה טובה', 'צל אחר הצהריים', '#p=')), sh.replace('\n', ' / ')[:200])
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        ok('home lists my points', 'הנקודות שלי' in await ev("document.querySelector('#view').innerText"))
        await pg.reload(); await pg.wait_for_timeout(3500)
        ok('the point and its pin are there after a reload', await ev("document.querySelectorAll('.mypin').length") == 1 and await ev("document.querySelectorAll('#view [data-pt]').length") == 1)
        await pg.click('#view [data-pt]'); await pg.wait_for_timeout(1500)
        ok('the saved photo opens again from the device', await ev("document.querySelectorAll('#ptMedia img').length") == 1, await title())
        # ---- planning a route
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
        await pg.click('#view [data-act=plan]'); await pg.wait_for_timeout(600)
        ok('planning opens with its bar', await ev("!!document.querySelector('#view [data-act=plandone]')") and await ev("document.querySelector('#view [data-act=plandone]').disabled"))
        await ev("__map.jumpTo({center:[35.345,31.262],zoom:13.5})"); await pg.wait_for_timeout(2500)
        for x, y in [(120, 200), (180, 260), (240, 330), (300, 380), (330, 440)]:
            await pg.mouse.click(x, y); await pg.wait_for_timeout(350)
        km = float(await ev("document.querySelector('#planKm').textContent")); n = await ev("__masei.state.plan.pts.length")
        ok('five taps make five points and a length', n == 5 and km > 0.5, f'{n} points, {km} km')
        ok('no place card opens while planning', await ev("!!document.querySelector('#view [data-act=plandone]')"))
        await pg.click('#view [data-act=planundo]'); await pg.wait_for_timeout(300)
        ok('undo removes the last point', await ev("__masei.state.plan.pts.length") == 4 and await ev("document.querySelectorAll('.pdot.plan').length") == 4)
        line = await ev("__map.getSource('rec')._data.features.length")
        ok('the planned line is drawn, a leg between every two points', line == 3, line)
        await pg.click('#view [data-act=plandone]'); await pg.wait_for_timeout(400)
        await pg.fill('#planName', 'ניסיון תכנון'); await pg.click('#view [data-act=plansave]'); await pg.wait_for_timeout(2500)
        r = await ev("(() => { const r = __masei.state.routes.find(x => x.mineKind === 'plan'); return r && { name: r.name, km: r.km, gaps: r.nGaps, zones: !!r.zones, gr: !!r.gr, pts: r.flat.length }; })()")
        ok('saved as a route of my own, studied like any other', bool(r) and r['name'] == 'ניסיון תכנון' and r['gaps'] == 0 and r['zones'] and r['gr'], r)
        ok('the route screen opens, marked as my plan', await title() == 'ניסיון תכנון' and 'תכנון שלי' in await ev("document.querySelector('#view').innerText"))
        ok('planning is over: markers gone', await ev("document.querySelectorAll('.pdot.plan').length") == 0 and await ev("__masei.state.plan") is None)
        await pg.reload(); await pg.wait_for_timeout(3500)
        row = await ev("[...document.querySelectorAll('#view [data-route]')].map(b => b.innerText.replace(/\\n+/g, ' | ')).find(t => t.includes('ניסיון תכנון')) || ''")
        ok('the planned route is there after a reload', 'תכנון שלי' in row, row)
        # delete the point
        await pg.click('#view [data-pt]'); await pg.wait_for_timeout(1200)
        await pg.click('#view [data-act=ptdel]'); await pg.wait_for_timeout(200); await pg.click('#view [data-act=ptdel]'); await pg.wait_for_timeout(700)
        left = await ev("caches.open('masei-media-1').then(c => c.keys()).then(k => k.length)")
        ok('deleting the point removes it, its pin and its photo', await ev("JSON.parse(localStorage.getItem('masei.pts')).length") == 0 and await ev("document.querySelectorAll('.mypin').length") == 0 and left == 0, f'{left} files left')
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:12]]
        print('RESULT', 'all passed' if not bad and not logs else f'{len(bad)} failed: {bad}')
        await b.close()
asyncio.run(main())
