# Second click-through: the screens added in 0.5 (map settings, grades, prayer, how-to, sharing, links to a point).
# usage: MASEI_URL=... python3 tools/regress2.py W H
import sys, asyncio, os, json, urllib.parse
from playwright.async_api import async_playwright
W, H = int(sys.argv[1]), int(sys.argv[2])
URL = os.environ.get('MASEI_URL', 'http://localhost:8765/index.html')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width': W, 'height': H})
        logs, bad = [], []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.on('requestfailed', lambda r: logs.append('REQFAIL: ' + r.url[-80:] + ' ' + str(r.failure)) if 'ERR_ABORTED' not in str(r.failure) else None)
        pg.on('response', lambda r: logs.append(f'HTTP {r.status}: ' + r.url[-70:]) if r.status >= 400 else None)
        await pg.add_init_script("window.__opened = []; window.open = (u) => { window.__opened.push(String(u)); return null; };")
        await pg.goto(URL); await pg.wait_for_timeout(2500)
        ev = pg.evaluate
        def ok(name, cond, extra=''):
            print(('ok   ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:230] if extra != '' else ''), flush=True)
            if not cond: bad.append(name)
        title = lambda: ev("(document.querySelector('#view h2') || {textContent: ''}).textContent")
        layers = lambda: ev("__map.getStyle().layers.map(l => l.id)")
        has = lambda ids, pre: any(i.split('@')[0] == pre for i in ids)

        # first run: light background even at night, and the tips box on the home screen
        ok('first run opens by the hour', await ev("document.body.classList.contains(__masei.hour() === 'night' ? 'night' : 'day')"))
        await pg.click('#btnAgree'); await pg.wait_for_timeout(900)
        ok('tips box on first visit', await ev("!!document.querySelector('#view .how')"))
        ok('no pop-up over the map', (await ev("document.querySelector('#toast').textContent")) == '' or await ev("getComputedStyle(document.querySelector('#toast')).opacity === '0' || document.querySelector('#toast').hidden"))
        await pg.click('#view [data-act=howok]'); await pg.wait_for_timeout(300)
        ok('tips box goes after "הבנתי"', not await ev("!!document.querySelector('#view .how')"))

        # ---- map settings
        await pg.click('#btnLayers'); await pg.wait_for_timeout(500)
        ok('layers button opens settings', await title() == 'הגדרות מפה', await title())
        ids = await layers()
        ok('default: graded tracks drawn', has(ids, 'rd-track-g5') and has(ids, 'rd-track-g4') and has(ids, 'rd-track-g3'))
        ok('default: unmarked footpaths hidden', not has(ids, 'rd-path'))
        ok('default: marked trails shown', has(ids, 'mk'))
        for th in ('night', 'auto', 'day'):
            await pg.click(f'#view [data-theme={th}]'); await pg.wait_for_timeout(900)
            cls = await ev("document.body.className.split(' ')[0]"); pref = await ev("JSON.parse(localStorage.getItem('masei.themePref'))")
            ok(f'background: {th}', pref == th and (cls == th or th == 'auto'), f'body {cls}, saved {pref}')
        ok('settings stay open after theme change', await title() == 'הגדרות מפה')
        expect = {'grades': ('rd-track-tint', True), 'hike': ('mk', True), 'paths': ('rd-path', False), 'mil': ('mil-f', True), 'res': ('prot-f', True), 'oslo': ('oslo-f', True), 'poi': ('poi', True)}
        for k, (layer, on0) in expect.items():
            await pg.click(f'#view [data-opt={k}]'); await pg.wait_for_timeout(700)
            a = has(await layers(), layer)
            await pg.click(f'#view [data-opt={k}]'); await pg.wait_for_timeout(700)
            c = has(await layers(), layer)
            ok(f'switch {k}', a == (not on0) and c == on0, f'{layer}: after first tap {a}, after second {c}')
        await pg.click('#view [data-opt=bold]'); await pg.wait_for_timeout(500)
        ok('switch bold saved', (await ev("JSON.parse(localStorage.getItem('masei.opts')).bold")) is False)
        await pg.click('#view [data-opt=paths]'); await pg.wait_for_timeout(500)
        await pg.click('#view [data-act=optreset]'); await pg.wait_for_timeout(700)
        ids = await layers(); o = await ev("JSON.parse(localStorage.getItem('masei.opts'))")
        ok('reset to defaults', o['bold'] is True and o['paths'] is False and not has(ids, 'rd-path') and has(ids, 'rd-track-g5'), o)
        await pg.reload(); await pg.wait_for_timeout(2500)
        ok('settings survive a reload', (await ev("JSON.parse(localStorage.getItem('masei.themePref'))")) == 'day' and await ev("document.body.classList.contains('day')"))
        await pg.click('#btnLayers'); await pg.wait_for_timeout(400)
        await pg.click('#view [data-act=legend]'); await pg.wait_for_timeout(500)
        leg = await ev("document.querySelector('#view').innerText")
        ok('every line sample of the legend is really drawn', await ev("[...document.querySelectorAll('#view svg.sw')].every(e => { const s = getComputedStyle(e); return e.clientHeight - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom) >= 14; })"))
        ok('legend explains the five grades', all(s in leg for s in ('דירוג 1–2', 'דירוג 3', 'דירוג 4', 'דירוג 5', 'אינה בהכרח דרך קלה')))
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)

        # ---- how-to, prayer, guide, rescue tips
        await pg.click('#view [data-act=howto]'); await pg.wait_for_timeout(400)
        ok('how-to screen', await title() == 'איך משתמשים במסעי' and await ev("document.querySelectorAll('#view .facts li').length") == 6)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
        await pg.click('#view [data-act=prayer]'); await pg.wait_for_timeout(900)
        ok('prayer screen opens', await title() == 'תפילת הדרך')
        nus = await ev("[...document.querySelectorAll('#view [data-nusach]')].map(b => b.dataset.nusach)")
        ok('three versions offered', len(nus) == 3, nus)
        src = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'web', 'app', 'prayer.json'), encoding='utf-8'))['blocks']
        for n in nus:
            await pg.click(f'#view [data-nusach="{n}"]'); await pg.wait_for_timeout(350)
            shown = await ev("[...document.querySelectorAll('#view .tfila p')].map(p => p.textContent)")
            ok(f'version {n}: every paragraph is a block of the checked text, letter for letter', len(shown) > 0 and all(any(s == blk[1] for blk in src) for s in shown), f'{len(shown)} paragraphs, {sum(len(s) for s in shown)} chars')
        ok('chosen version is remembered', (await ev("JSON.parse(localStorage.getItem('masei.nusach'))")) == nus[-1])
        ok('no external link needed for the text', await ev("document.querySelectorAll('#view .tfila p').length") > 0)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(400)
        await pg.click('#view [data-act=guide]'); await pg.wait_for_timeout(500)
        g = await ev("document.querySelector('#view').innerText")
        ok('guide has no draft note', 'טיוטה' not in g and await ev("document.querySelectorAll('#view .check').length") >= 8, await ev("document.querySelectorAll('#view .check').length"))
        await pg.click('#view [data-act=rescue]'); await pg.wait_for_timeout(600)
        r = await ev("document.querySelector('#view').innerText")
        ok('rescue tips have no draft note', 'טיוטה' not in r and 'לפני שמבקשים חילוץ' in r)
        whole = await ev("document.documentElement.innerText")
        ok('the word "טיוטה" is nowhere on screen', 'טיוטה' not in whole)

        # ---- a link to a point, and sharing it
        await pg.goto(URL.split('#')[0] + '#p=31.5,35.2&n=' + urllib.parse.quote('עין "הניסוי" (א)')); await pg.reload(); await pg.wait_for_timeout(2500)
        ok('an encoded name in a link is read back', await title() == 'עין "הניסוי" (א)', await title())
        await pg.click('#view [data-act=share]'); await pg.wait_for_timeout(300)
        sh0 = urllib.parse.unquote((await ev("window.__opened"))[-1].split('text=')[1])
        link = [l for l in sh0.split('\n') if '#p=' in l][0]
        await pg.goto(URL.split('#')[0] + '#' + link.split('#')[1]); await pg.reload(); await pg.wait_for_timeout(2500)
        ok('the shared link opens the same name again', await title() == 'עין "הניסוי" (א)', link + ' -> ' + await title())
        await pg.goto(URL.split('#')[0] + '#p=31.21981,35.3546&n=מעלה_יאיר'); await pg.reload(); await pg.wait_for_timeout(4500)
        ok('a link to a point opens its card', await title() == 'מעלה יאיר', await title())
        txt = await ev("document.querySelector('#view').innerText")
        ok('the card shows the grid reference', '233764 / 569820' in txt, txt[:120].replace('\n', ' / '))
        await pg.wait_for_timeout(2500)
        gb = await ev("(document.querySelector('#gradeBox') || {innerText: ''}).innerText")
        ok('grade note under a point on a graded track', 'דירוג 5' in gb, gb[:120])
        await pg.click('#view [data-act=share]'); await pg.wait_for_timeout(400)
        opened = await ev("window.__opened")
        sh = urllib.parse.unquote(opened[-1].split('text=')[1]) if opened and 'text=' in opened[-1] else ''
        ok('share text carries the name, the grid reference, a Masei link and the brand line', all(s in sh for s in ('מעלה יאיר', 'נ"צ', '#p=31.21981,35.35460&n=מעלה_יאיר', 'מסעי · ניווט שטח של עמותת ידיעת דרך ישראל', 'waze.com')), sh.replace('\n', ' / ')[:300])
        await pg.goto(URL.split('#')[0] + '#p=48.85,2.35'); await pg.reload(); await pg.wait_for_timeout(2500)
        ok('a link outside the map is ignored', await title() != 'נקודה על המפה' and 'לילה' in (await title()) or 'בוקר' in (await title()) or 'צהריים' in (await title()) or 'ערב' in (await title()) or 'שבת' in (await title()) or 'שבוע' in (await title()), await title())
        await pg.goto(URL.split('#')[0] + '#p=31.5,35.1&n=' + urllib.parse.quote('<img src=x onerror=alert(1)>')); await pg.reload(); await pg.wait_for_timeout(2500)
        ok('a hostile name in a link stays text', await ev("document.querySelectorAll('#view img[src=x]').length") == 0, await title())

        # ---- a tap on a graded dirt road (only where no route lies on it)
        await pg.goto(URL.split('#')[0]); await pg.reload(); await pg.wait_for_timeout(2500)
        nroutes = await ev("document.querySelectorAll('#view [data-route]').length")
        await ev("__map.jumpTo({center:[35.3546,31.21981],zoom:14.5})"); await pg.wait_for_timeout(4500)
        xy = await ev("(() => { const fs = __map.queryRenderedFeatures().filter(f => /^rd-track-tint/.test(f.layer.id) && f.properties.g === 5 && f.properties.name === 'מעלה יאיר'); for (const f of fs) { const cs = f.geometry.type === 'LineString' ? f.geometry.coordinates : f.geometry.coordinates.flat(); for (const c of cs) { const p = __map.project(c); if (p.x > 70 && p.x < innerWidth - 20 && p.y > 80 && p.y < innerHeight * 0.45) return [p.x, p.y]; } } return fs.length ? [0, 0] : null; })()")
        ok('grade-5 road is drawn at Maale Yair', xy is not None, xy)
        if xy and 60 < xy[0] < W - 10 and 70 < xy[1] < H * 0.5:
            await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(2200)
            t = await title(); v = await ev("document.querySelector('#view').innerText")
            if nroutes: ok('tap on the road opens the route that runs on it', 'יאיר' in t, t)
            else: ok('tap on a graded road opens its card with the grade', t == 'מעלה יאיר' and 'עד דירוג 5 במפה' in v and 'הכניסה מ' in v, t + ' | ' + v[:160].replace('\n', ' / '))
        else: print('note tap test skipped: road not in the free part of the screen', xy)
        print('LOGS', len(logs)); [print('  ', l) for l in logs[:20]]
        print('RESULT', 'all passed' if not bad and not logs else f'{len(bad)} failed: {bad}')
        await b.close()
asyncio.run(main())
