#!/usr/bin/env python3
"""Street addresses, "a route from here to there" and "home" (0.11): what the search finds, what the card says and hands to Waze,
what the route from a point in the field to an address looks like, and what is kept on the device.
usage: python3 -I tools/addr_test.py URL web/app/streets.json web/app/houses.json
"""
import sys, re, json, asyncio, random, math, urllib.parse
from playwright.async_api import async_playwright
URL, F_STREETS, F_HOUSES = sys.argv[1:4]
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:700]) if (extra != '' and not cond) else ''), flush=True)
def hav(a, b):
    R = 6371000; p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0]); dp = p2 - p1
    return 2 * R * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))

# ---- the two files, read here
S = json.load(open(F_STREETS, encoding='utf-8')); HH = json.load(open(F_HOUSES, encoding='utf-8'))
towns, names = S['c'], S['n']; streets = []
for ti, cx, cy, flat in S['g']:
    for k in range(0, len(flat), 3): streets.append((names[flat[k]], towns[ti], (cx + flat[k + 1]) / 1e5, (cy + flat[k + 2]) / 1e5))
ok('the list of streets: more than 30,000 streets in more than 800 towns, all inside the map', len(streets) > 30000 and len(towns) > 800 and all(34.1 < s[2] < 36 and 29.3 < s[3] < 33.5 for s in streets), (len(streets), len(towns)))
ok('the house numbers belong to this list of streets: the same mark, one entry per street', S.get('hk') and S['hk'] == HH.get('hk') and len(HH['h']) == len(streets), (S.get('hk'), HH.get('hk'), len(HH['h'])))
n_h = sum(len(h) // 3 for h in HH['h'] if h); far_h = sum(1 for h in HH['h'] if h for k in range(0, len(h), 3) if math.hypot(h[k + 1] * 0.94, h[k + 2] * 1.105) > 3000)
ok('more than 150,000 house numbers; none is more than 12 km from the point of its street, and fewer than one in a thousand more than 3 km', n_h > 150000 and far_h < n_h / 1000 and all(math.hypot(h[k + 1] * 0.94, h[k + 2] * 1.105) < 12000 for h in HH['h'] if h for k in range(0, len(h), 3)), (n_h, far_h))
print('  %d streets in %d towns; %d house numbers on %d streets' % (len(streets), len(towns), n_h, sum(1 for h in HH['h'] if h)), flush=True)
nrm = lambda s: re.sub(r'\s+', ' ', re.sub(r'[-–־.,()/]', ' ', re.sub(r'[\u0591-\u05C7"\'`׳״]', '', s.lower()))).strip().replace('יי', 'י').replace('וו', 'ו')
random.seed(2712)
count = {}
for nm, tw, x, y in streets: count[(nrm(nm), nrm(tw))] = count.get((nrm(nm), nrm(tw)), 0) + 1
town_keys = {nrm(t) for t in towns}
def plain(i):                                           # a street that a person can ask for without a doubt: a name of its own in its town, no digits, and neither its name nor its town a part of the other
    nm, tw = nrm(streets[i][0]), nrm(streets[i][1])
    return count[(nm, tw)] == 1 and not re.search(r'\d', nm + tw) and len(nm) >= 3 and nm not in town_keys and tw not in nm and nm not in tw and not any(w in ('רחוב', 'רח', 'מספר', 'מס', 'דירה', 'קומה', 'כניסה') for w in (nm + ' ' + tw).split())
cand = [i for i in range(len(streets)) if plain(i)]
sample = random.sample(cand, 240); with_h = [i for i in cand if HH['h'][i]]; sample_h = random.sample(with_h, 120)

async def wait_js(pg, expr, timeout=30000):
    t = 0
    while t < timeout:
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(150); t += 150
    raise TimeoutError('waited for: ' + expr[:120])

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        async def page(geo=None, init=INIT, offline_after=False):
            kw = dict(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
            if geo: kw.update(geolocation={'latitude': geo[1], 'longitude': geo[0], 'accuracy': 8}, permissions=['geolocation'])
            ctx = await b.new_context(**kw); pg = await ctx.new_page(); pg.logs = []
            pg.on('console', lambda m: pg.logs.append(m.type + ': ' + m.text[:200]) if m.type == 'error' and 'GPU stall' not in m.text and 'Failed to load resource' not in m.text else None)
            pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR ' + str(e)[:300]))
            await pg.add_init_script(init); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && __masei.addr', 60000); await pg.wait_for_timeout(2500)
            return ctx, pg
        async def search(pg, q, wait=260):
            await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', q); await pg.wait_for_timeout(wait)
            return await pg.evaluate("[...document.querySelectorAll('#view .list .row')].slice(0, 4).map(r => [r.querySelector('b').textContent, r.querySelector('small').textContent])")

        # ---------------- the search
        ctx, pg = await page(); ev = pg.evaluate
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', 'הרצל 12 רחובות'); await wait_js(pg, '!!__masei.addr.streets() && !!__masei.addr.houses()', 30000); await pg.wait_for_timeout(500)
        ok('the streets are read on the first search, and the house numbers on the first search with a number', True)
        miss = []
        for i in sample:
            nm, tw, x, y = streets[i]; rows = await search(pg, nm + ' ' + tw, 60)
            if not rows or rows[0][0] != nm or tw not in rows[0][1] or 'כתובת' not in rows[0][1]: miss.append((nm, tw, rows[:2]))
        ok('240 streets taken at random, asked for as "street town": each one comes first', len(miss) <= 2, (len(miss), miss[:4]))
        print('  streets not first: %d of 240 %s' % (len(miss), miss[:3]), flush=True)
        miss = []; far = []
        for i in sample_h:
            nm, tw, x, y = streets[i]; h = HH['h'][i]; k = random.randrange(len(h) // 3) * 3; num = str(h[k]); hp = (x + h[k + 1] / 1e5, y + h[k + 2] / 1e5)
            form = random.choice(['{s} {n} {t}', 'רחוב {s} {n}, {t}', '{t} {s} {n}', '{s} {n}, {t}', "רח' {s} מספר {n} {t}"]).format(s=nm, n=num, t=tw)
            r = await ev("q => { const a = __masei.addr.find(q, [35, 31.5])[0]; return a ? { name: a.name, sub: a.sub, p: a.p, ex: a.addr.ex, st: a.addr.st } : null; }", form)
            if not r or r['st'] != nm or r['sub'] != tw or r['ex'] != 1: miss.append((form, r)); continue
            if hav(r['p'], hp) > 3: far.append((form, r['p'], hp))
        ok('120 addresses with a house number that the map holds, written in five ways (with "רחוב", with a comma, town first): each found with its number', len(miss) <= 1, (len(miss), miss[:3]))
        ok('and each is placed on the house itself, within 3 metres of where the map puts it', not far, far[:3])
        # a number the map does not hold
        i = next(i for i in with_h if len(HH['h'][i]) >= 12 and all(isinstance(v, int) for v in HH['h'][i][0::3])); nm, tw = streets[i][0], streets[i][1]; have = set(HH['h'][i][0::3]); lone = max(have) + 2
        r = await ev("q => { const a = __masei.addr.find(q, [35, 31.5])[0]; return a && a.addr; }", f'{nm} {lone} {tw}')
        ok('a number that the map does not hold on a street with other numbers: the nearest number is used, and named', bool(r) and r['ex'] == 2 and int(re.match(r'\d+', r['near']).group(0)) in have, r)
        j = next(i for i in cand if not HH['h'][i]); r = await ev("q => { const a = __masei.addr.find(q, [35, 31.5])[0]; return a && { ex: a.addr.ex, nh: a.addr.nh, p: a.p }; }", f'{streets[j][0]} 7 {streets[j][1]}')
        ok('a street with no numbers in the map: the middle of the street, said as such', bool(r) and r['ex'] == 0 and r['nh'] == 0 and hav(r['p'], streets[j][2:4]) < 3, r)
        # typing errors, and a town that is being typed
        rows = await search(pg, 'הרצל 12 רחובת'); ok('one wrong letter in the name of the town is forgiven', bool(rows) and rows[0][0] == 'הרצל 12' and 'רחובות' in rows[0][1], rows[:2])
        rows = await search(pg, 'הרצל 12 רחובו'); ok('a town that is still being typed is already understood', bool(rows) and rows[0][0] == 'הרצל 12' and 'רחובות' in rows[0][1], rows[:2])
        rows = await search(pg, 'דיזנגוף 99 תל אביב'); ok('"תל אביב" is enough for Tel Aviv-Yafo', bool(rows) and rows[0][0] == 'דיזנגוף 99' and 'תל אביב' in rows[0][1], rows[:2])
        rows = await search(pg, 'ירושלים 10 חולון'); ok('a street that carries the name of another city is found in the town that was asked for', bool(rows) and 'ירושלים 10' in rows[0][0] and 'חולון' in rows[0][1], rows[:2])
        rows = await search(pg, 'בן גוריון קרית גת'); rows2 = await search(pg, 'בן גוריון קריית גת'); ok('"קרית" and "קריית" are the same town', [r[1] for r in rows[:1]] == [r[1] for r in rows2[:1]] and bool(rows), (rows[:1], rows2[:1]))
        # no town: the nearest ones
        r = await ev("() => __masei.addr.find('הרצל 5', [34.8125, 31.8913]).slice(0, 3).map(a => [a.sub, Math.round(a.d)])")
        ok('a street with no town: the nearest streets of that name, nearest first', len(r) >= 2 and r[0][0] == 'רחובות' and r[0][1] <= r[1][1] + 12, r)
        # an address the open map does not hold
        rows = await search(pg, 'זזזקקקק 5 רחובות'); t = await ev("(document.querySelector('#view .sub') || {}).textContent || ''"); wz = await ev("(document.querySelector('#view a.btn2[href*=\"waze.com\"]') || {}).href || ''")
        ok('an address that the open map does not hold: the app says so, names the town, and offers the search in Waze first', 'לא נמצאת במפה הפתוחה של רחובות' in t and 'q=' in wz and urllib.parse.quote('זזזקקקק 5 רחובות') in wz and bool(rows) and rows[0][0] == 'רחובות' and 'מומלץ' not in t, (t, wz[:120], rows[:1]))
        # what was found before is found as before
        rows = await search(pg, 'מעלה עקרבים'); ok('a place of the field still comes before any street', bool(rows) and 'כתובת' not in rows[0][1] and 'עקרבים' in re.sub(r'[\u0591-\u05C7]', '', rows[0][0]), rows[:2])
        rows = await search(pg, '31.3078, 35.2558'); ok('a grid reference is still a grid reference', bool(rows) and 'נקודת ציון' in rows[0][1], rows[:1])
        rows = await search(pg, 'עין עקב'); ok('a spring is still found by its name', bool(rows) and 'עין עקב' in rows[0][0] and 'כתובת' not in rows[0][1], rows[:1])
        rows = await search(pg, 'הרצל 12 דירה 4 רחובות'); ok('"דירה 4" in an address is set aside, and the house number stays 12', bool(rows) and rows[0][0] == 'הרצל 12' and 'רחובות' in rows[0][1], rows[:1])
        rows = await search(pg, 'באר יעקב'); ok('a town alone is the town, not a street', bool(rows) and rows[0][0] == 'באר יעקב' and 'כתובת' not in rows[0][1], rows[:1])
        # the card
        await search(pg, 'הרצל 12 רחובות'); await ev("document.querySelector('#view .list .row').click()"); await pg.wait_for_timeout(1500)
        c = await ev("({ h: document.querySelector('#view h2').textContent, chips: [...document.querySelectorAll('#view .chip')].map(x => x.textContent), waze: document.querySelector('#view a.cta').href, wt: document.querySelector('#view a.cta').textContent, to: !!document.querySelector('#view [data-act=routeto]'), home: (document.querySelector('#view [data-act=sethome]') || {}).textContent || '' })")
        ok('the card of an address: street, number and town; a chip that says where the number came from', c['h'] == 'הרצל 12, רחובות' and 'כתובת' in c['chips'] and any('לפי המפה הפתוחה' in x or 'ליד מספר' in x or 'אמצע הרחוב' in x for x in c['chips']), c)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(c['waze']).query)
        ok('Waze gets the whole address in words, the point, and the order to navigate', c['waze'].startswith('https://waze.com/ul?') and q.get('q') == ['הרצל 12 רחובות'] and q.get('navigate') == ['yes'] and re.match(r'^31\.\d+,34\.\d+$', (q.get('ll') or [''])[0]) and 'Waze' in c['wt'], (c['waze'], q))
        ok('the card offers a route from here, and to make this place "home"', c['to'] and 'הביתה' in c['home'], c)
        # home
        await ev("document.querySelector('#view [data-act=sethome]').click()"); await pg.wait_for_timeout(500); t = await ev("document.querySelector('#toast').textContent")
        hm = json.loads(await ev("localStorage.getItem('masei.home')"))
        ok('"home" is kept on the device, and the app says that it stays on the device', bool(hm) and hm['name'] == 'הרצל 12' and hm['addr']['town'] == 'רחובות' and 'במכשיר הזה בלבד' in t, (hm, t))
        ok('the card now carries the chip "הבית", and offers to cancel', await ev("[...document.querySelectorAll('#view .chip')].some(x => x.textContent === 'הבית') && !!document.querySelector('#view [data-act=clearhome]')"))
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.addr', 60000); await pg.wait_for_timeout(2500)
        row = await ev("(document.querySelector('#view [data-act=gohome]') || {}).textContent || ''")
        ok('after closing and opening: a row "הביתה" on the home screen, with the address', 'הביתה' in row and 'הרצל 12, רחובות' in row, row)
        await ev("document.querySelector('#view [data-act=gohome]').click()"); await pg.wait_for_timeout(1500)
        c2 = await ev("({ h: document.querySelector('#view h2').textContent, waze: document.querySelector('#view a.cta').href })")
        ok('"הביתה" opens the address, with the same hand-over to Waze', c2['h'] == 'הרצל 12, רחובות' and urllib.parse.quote('הרצל 12 רחובות') in c2['waze'], c2)
        await ev("document.querySelector('#view [data-act=clearhome]').click()"); await pg.wait_for_timeout(400)
        await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(500)
        ok('cancelling removes it from the device and from the home screen', await ev("localStorage.getItem('masei.home')") == 'null' and not await ev("!!document.querySelector('#view [data-act=gohome]')"))
        ok('no errors in the search, the card and "home"', not pg.logs, pg.logs[:3]); await ctx.close()

        # ---------------- "found a mistake?"
        ctx, pg = await page(); ev = pg.evaluate
        await ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await search(pg, 'הרצל 12 רחובות', 2500); await search(pg, 'הרצל 12 רחובות ', 600); await ev("document.querySelector('#view .list .row').click()"); await pg.wait_for_timeout(1500)
        ok('the card of an address has "מצאתם טעות?"', await ev("!!document.querySelector('#view [data-act=fix]')"))
        await ev("document.querySelector('#view [data-act=fix]').click()"); await pg.wait_for_timeout(500)
        f = await ev("({ h: document.querySelector('#view h2').textContent, sub: document.querySelector('#view .sub').textContent, kinds: [...document.querySelectorAll('#view [data-act=fixk]')].map(x => x.textContent), on: document.querySelector('#view [data-act=fixk].on').textContent, note: [...document.querySelectorAll('#view .note')].map(x => x.textContent).join(' ') })")
        ok('the form names the item, asks what is wrong in five ways, and says who checks and when anything changes', f['h'] == 'מצאתם טעות?' and 'הרצל 12, רחובות' in f['sub'] and len(f['kinds']) == 5 and 'מנהל המערכת בודק ומאשר' in f['note'] and 'שום דבר לא משתנה' in f['note'], f)
        nav = []; pg.on('framenavigated', lambda fr: nav.append(fr.url))
        await ev("document.querySelector('#view [data-act=fixmail]').click()"); await pg.wait_for_timeout(400); t = await ev("document.querySelector('#toast').textContent"); href0 = await ev("document.querySelector('#view [data-act=fixmail]').getAttribute('href')")
        ok('an empty form is not sent: the app says what is missing', 'אין מה לבדוק' in t and href0 == 'mailto:wayofisrael@gmail.com', (t, href0))
        await ev("document.querySelectorAll('#view [data-act=fixk]')[1].click()"); await pg.wait_for_timeout(300)
        await pg.fill('#fixTo', 'הרצל 12א'); await pg.fill('#fixWhy', 'גר שם. הכניסה מהרחוב השני & "שלט" <b>כחול</b>')
        await ev("document.querySelectorAll('#view [data-act=fixk]')[0].click()"); await pg.wait_for_timeout(300)
        ok('changing what is wrong keeps what was typed', await ev("document.querySelector('#fixTo').value") == 'הרצל 12א' and 'שלט' in await ev("document.querySelector('#fixWhy').value") and await ev("document.querySelector('#view [data-act=fixk].on').textContent") == 'השם או הכיתוב')
        await ev("document.querySelector('#view [data-act=fixmail]').addEventListener('click', e => e.preventDefault())"); await ev("document.querySelector('#view [data-act=fixmail]').click()"); await pg.wait_for_timeout(300)
        href = await ev("document.querySelector('#view [data-act=fixmail]').getAttribute('href')"); u = urllib.parse.urlparse(href); qs = urllib.parse.parse_qs(u.query); body = (qs.get('body') or [''])[0]
        ok('the message goes to the mailbox of the nonprofit, with the item, what is wrong, the suggestion, the reason, the grid reference, a link and the version', u.scheme == 'mailto' and u.path == 'wayofisrael@gmail.com' and 'הצעת תיקון' in (qs.get('subject') or [''])[0] and all(x in body for x in ['כתובת: הרצל 12, רחובות', 'מה לא נכון: השם או הכיתוב', 'מה צריך להיות כתוב: הרצל 12א', 'גר שם', 'נ"צ: ', '#p=31.']) and re.search(r'גרסה \d+\.\d+(\.\d+)?, המפה מ-\d{4}-\d{2}-\d{2}', body) and len(href) < 4500, (href[:200], body))
        await ev("document.querySelector('#view [data-act=fixcopy]').click()"); await pg.wait_for_timeout(500); clip = await ev("navigator.clipboard.readText()"); t = await ev("document.querySelector('#toast').textContent")
        ok('"העתקת ההצעה" puts the same text on the clipboard, and says where to send it', clip == body and 'wayofisrael@gmail.com' in t, (clip[:80], t))
        await ev("document.querySelector('#view [data-act=fixback]').click()"); await pg.wait_for_timeout(600)
        ok('"חזרה" returns to the card', await ev("document.querySelector('#view h2').textContent") == 'הרצל 12, רחובות')
        # a search that found nothing, with markup in it
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.fill('#q', '<img src=x onerror=window.__pwn=9> זזזקקקק'); await pg.wait_for_timeout(500)
        ok('a search that found nothing offers to tell the administrator', await ev("!!document.querySelector('#view [data-act=fixmiss]')"))
        await ev("document.querySelector('#view [data-act=fixmiss]').click()"); await pg.wait_for_timeout(500)
        f2 = await ev("({ sub: document.querySelector('#view .sub').textContent, on: document.querySelector('#view [data-act=fixk].on').textContent, bad: !!(window.__pwn || document.querySelector('#view img[src=x]')) })")
        ok('the form opens on "חסר במפה" with what was searched for, as plain text', 'זזזקקקק' in f2['sub'] and f2['on'] == 'חסר במפה' and not f2['bad'], f2)
        await ev("document.querySelector('#view [data-act=fixback]').click()"); await pg.wait_for_timeout(500)
        # a place from the Bible, a route of the nonprofit, the About screen
        await ev("document.querySelector('#view [data-act=herlist]').click()"); await pg.wait_for_timeout(1200); await ev("document.querySelector('#view [data-her]').click()"); await pg.wait_for_timeout(1500)
        okh = await ev("!!document.querySelector('#view [data-act=fixher]')"); await ev("(document.querySelector('#view [data-act=fixher]') || {click(){}}).click()"); await pg.wait_for_timeout(500)
        ok('a place from the Bible has it too, and the form names the place and the source that is shown', okh and 'מקום מהמקרא' in await ev("document.querySelector('#view .sub').textContent"))
        await ev("document.querySelector('#view [data-act=fixback]').click()"); await pg.wait_for_timeout(500); await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(400); await ev("(document.querySelector('#view .back') || {click(){}}).click()"); await pg.wait_for_timeout(500)
        has_route = await ev("!!document.querySelector('#view [data-route]')")
        if has_route:
            await ev("document.querySelector('#view [data-route]').click()"); await pg.wait_for_timeout(1500)
            ok('a route of the nonprofit has "מצאתם טעות במסלול?"', await ev("!!document.querySelector('#view [data-act=fixroute]')"))
        ok('no errors in the form', not pg.logs, pg.logs[:3]); await ctx.close()

        # ---------------- saved data that was tampered with
        EVIL = INIT + """localStorage.setItem('masei.home', JSON.stringify({ name: '<img src=x onerror=window.__pwn=1>', kind: 'addr', p: [34.8, 31.9], addr: { st: '<b id=evil1>x</b>', town: '<img src=x onerror=window.__pwn=2>', num: '<i>', ex: 7, near: '"><svg onload=window.__pwn=3>' } }));
          localStorage.setItem('masei.recent', JSON.stringify([{ name: 'א', kind: 'addr', p: [34.8, 31.9], sub: '<img src=x onerror=window.__pwn=4><b id=evil2>', addr: { st: '<b id=evil3>y</b>', town: 'ת', num: '12<script>' } }]));"""
        ctx, pg = await page(init=EVIL); ev = pg.evaluate
        await ev("(document.querySelector('#view [data-act=gohome]') || {click(){}}).click()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await pg.wait_for_timeout(600); await ev("(document.querySelector('#view .list .row') || {click(){}}).click()"); await pg.wait_for_timeout(1200)
        ok('a tampered "home" and a tampered recent search: nothing of them runs, and none of their markup enters the page', not await ev("window.__pwn || document.querySelector('#evil1, #evil2, #evil3, #view img[src=x], #view svg[onload]')"), await ev("window.__pwn || 0"))
        ok('and the app stays whole', not [l for l in pg.logs if 'PAGEERROR' in l], pg.logs[:3]); await ctx.close()

        # ---------------- a route from a point in the field to an address
        FIELD = (34.992001, 31.777)                    # a dirt road in the forest near Eshtaol
        ctx, pg = await page(geo=FIELD); ev = pg.evaluate
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await search(pg, 'אהוד מנור 5 באר יעקב', 2500); await search(pg, 'אהוד מנור 5 באר יעקב ', 600); await ev("document.querySelector('#view .list .row').click()"); await pg.wait_for_timeout(1500)
        await ev("document.querySelector('#view [data-act=routeto]').click()"); await pg.wait_for_timeout(500); t = await ev("document.querySelector('#toast').textContent")
        ok('with no position yet, the app finds it by itself and then works out the way', await wait_js(pg, "__masei.state.routes.some(r => r.temp)", 60000) is not False, t); await ev("document.querySelector('#view [data-act=closeto]').click()"); await pg.wait_for_timeout(400)
        await pg.click('#btnLocate'); await wait_js(pg, '!!__masei.state.pos', 15000); await pg.wait_for_timeout(600)
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); await search(pg, 'אהוד מנור 5 באר יעקב', 500); await ev("document.querySelector('#view .list .row').click()"); await pg.wait_for_timeout(1200)
        t0 = await ev("performance.now()"); await ev("document.querySelector('#view [data-act=routeto]').click()"); await wait_js(pg, "__masei.state.routes.some(r => r.temp)", 40000); t1 = await ev("performance.now()"); await pg.wait_for_timeout(1200)
        r = await ev("(() => { const r = __masei.state.routes.find(x => x.temp); return { id: r.id, name: r.name, km: r.km, split: r.split, dest: r.dest, first: r.flat[0], last: r.flat[r.flat.length - 1], sel: __masei.state.sel === r.id, wp: !!r.wp, view: document.querySelector('#view').innerText, waze: (document.querySelector('#view a.btn2[href*=\"waze.com\"]') || {}).href || '', kept: localStorage.getItem('masei.mine') }; })()")
        sp = r['split']
        ok('from a dirt road in the forest to a street address: one route, from where the phone is to the address', r['sel'] and hav(r['first'], FIELD) < 30 and hav(r['last'], r['dest']['p']) < 30 and r['name'].startswith('אל: אהוד מנור 5'), (r['first'], r['last'], r['name']))
        ok('it starts on dirt and goes on by road: both lengths are counted, and where the last dirt road ends', sp['dirt'] > 300 and sp['road'] > 15000 and sp['entryAt'] == 0 and abs(sp['exitAt'] - sp['dirt']) < 5 and abs((sp['dirt'] + sp['road']) / 1000 - r['km']) < 0.2, (sp, r['km']))
        print('  from the forest to the address: %s km, of them %.1f on dirt and %.1f by road; worked out in %.1f s' % (r['km'], sp['dirt'] / 1000, sp['road'] / 1000, (t1 - t0) / 1000), flush=True)
        ok('its screen says how much is dirt and how much is road, that it was chosen by a rough driving time, and that on the road Waze is the tool', 'בדרכי עפר' in r['view'] and 'בכביש' in r['view'] and 'זמן נסיעה משוער' in r['view'] and 'Waze' in r['view'] and 'מסלול ליעד' in r['view'] and 'לא נבדק' in r['view'] and 'מומלץ' not in r['view'], r['view'][:400])
        ok('"ליעד ב-Waze" carries the address in words', urllib.parse.quote('אהוד מנור 5 באר יעקב') in r['waze'] and 'navigate=yes' in r['waze'], r['waze'])
        ok('a route worked out for the user has no "found a mistake" link: it is his own', not await ev("!!document.querySelector('#view [data-act=fixroute]')"))
        ok('it is not kept on the device until asked, and it is not a "planned by taps" route', not json.loads(r['kept'] or '[]') and not r['wp'], (r['kept'], r['wp']))
        ok('the route was worked out in under 5 seconds', t1 - t0 < 5000, t1 - t0)
        # the quickest way against the shortest one, counted here
        cmp_ = await ev("""(() => { const SP = [0, 35, 20, 55, 65, 75, 85, 100], TR = [22, 35, 30, 22, 15, 10, 22, 22], cost = x => x.parts.reduce((s, q) => s + q[0] * 100 / (q[1] ? SP[q[1]] : TR[q[2]]), 0);
          const a = ROUTER.snap([34.992001, 31.777], 500), b = ROUTER.snap(__masei.state.routes.find(x => x.temp).dest.p, 600), d = ROUTER.route(a, b), t = ROUTER.route(a, b, { time: true });
          const big = x => x.parts.reduce((s, q) => s + (q[1] >= 4 ? q[0] : 0), 0) / x.m;
          return { dm: d.m, tm: t.m, dc: cost(d), tc: cost(t), tcost: t.cost, dbig: big(d), tbig: big(t) }; })()""")
        ok('the quickest way is not shorter than the shortest one, costs no more time than it, and keeps more to main roads', cmp_['tm'] >= cmp_['dm'] - 1 and cmp_['tc'] <= cmp_['dc'] + 1 and abs(cmp_['tc'] - cmp_['tcost']) < 5 and cmp_['tbig'] >= cmp_['dbig'] - 0.02, cmp_)
        print('  shortest way %.1f km (%.0f%% on main roads); quickest way %.1f km (%.0f%% on main roads)' % (cmp_['dm'] / 1000, cmp_['dbig'] * 100, cmp_['tm'] / 1000, cmp_['tbig'] * 100), flush=True)
        # keeping it
        await ev("document.querySelector('#view [data-act=keeproute]').click()"); await pg.wait_for_timeout(500)
        mine = json.loads(await ev("localStorage.getItem('masei.mine')") or '[]')
        ok('"שמירה במסלולים שלי" keeps it, with its destination', len(mine) == 1 and mine[0]['dst']['q'] == 'אהוד מנור 5 באר יעקב' and mine[0]['sp']['dirt'] == sp['dirt'], [(m.get('name'), m.get('dst')) for m in mine])
        # the drive: at the end of the last dirt road the app offers Waze
        await ev("document.querySelector('#view [data-act=go]').click()"); await pg.wait_for_timeout(1500)
        for sel in ('[data-act=gostart]', '[data-act=gonow]', '[data-act=navgo]'):
            if await ev("s => !!document.querySelector('#view ' + s)", sel): await ev("s => document.querySelector('#view ' + s).click()", sel); await pg.wait_for_timeout(1200)
        nav = await ev("!!(__masei.state.nav && __masei.state.nav.gps)")
        ok('the drive starts on this route', nav, await ev("document.querySelector('#view').innerText.slice(0, 200)"))
        if nav:
            hid0 = await ev("(document.querySelector('#navWaze') || {}).hidden")
            ptx = await ev("(() => { const r = __masei.state.nav.r, at = s => { let i = 0; while (i < r.cum.length - 2 && r.cum[i + 1] < s) i++; const f = (s - r.cum[i]) / Math.max(1e-6, r.cum[i + 1] - r.cum[i]); return [r.flat[i][0] + (r.flat[i + 1][0] - r.flat[i][0]) * f, r.flat[i][1] + (r.flat[i + 1][1] - r.flat[i][1]) * f]; }; return [at(r.split.exitAt * 0.5), at(r.split.exitAt + 40)]; })()")
            await ctx.set_geolocation({'latitude': ptx[0][1], 'longitude': ptx[0][0], 'accuracy': 8}); await pg.wait_for_timeout(2500); hid1 = await ev("(document.querySelector('#navWaze') || {}).hidden")
            await ctx.set_geolocation({'latitude': ptx[1][1], 'longitude': ptx[1][0], 'accuracy': 8}); await pg.wait_for_timeout(3000)
            w = await ev("(() => { const a = document.querySelector('#navWaze'); return a ? { hidden: a.hidden, href: a.href, text: a.textContent, box: a.getBoundingClientRect().height } : null; })()")
            ok('on the dirt the button to Waze is hidden; past the end of the last dirt road it shows, with the address', hid0 is True and hid1 is True and bool(w) and w['hidden'] is False and w['box'] > 30 and urllib.parse.quote('אהוד מנור 5 באר יעקב') in w['href'] and 'Waze' in w['text'], (hid0, hid1, w))
            await ev("document.querySelector('#view [data-act=stop]').click()"); await pg.wait_for_timeout(1200)
        ok('no errors in the route and the drive', not pg.logs, pg.logs[:3])
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.addr', 60000); await pg.wait_for_timeout(2500)
        k = await ev("__masei.state.routes.filter(r => r.dest).map(r => [r.name, r.dest.q, r.split && r.split.dirt, !!r.temp])")
        ok('after closing and opening the kept route is there, with its destination and its split', len(k) == 1 and k[0][1] == 'אהוד מנור 5 באר יעקב' and k[0][2] == sp['dirt'] and not k[0][3], k)
        await ctx.close()

        # ---------------- the other way: from a town to a place in the field; and a long way
        ctx, pg = await page(geo=(34.84276, 31.94289)); ev = pg.evaluate
        await pg.click('#btnLocate'); await wait_js(pg, '!!__masei.state.pos', 15000)
        await ev("__masei.addr.load()"); await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); rows = await search(pg, 'מעלה עקרבים', 900)
        ok('the climb is found by its exact name', 'מעלה עקרבים' in str(rows[:2]), rows[:2]); await pg.keyboard.press('Escape'); await ev("location.hash = '#p=30.90736,35.13161'"); await pg.wait_for_timeout(1500)      # a climb opens as a route of its own: the way to a point is asked for from a point
        t0 = await ev("performance.now()"); await ev("document.querySelector('#view [data-act=routeto]').click()"); await wait_js(pg, "__masei.state.routes.some(r => r.temp)", 60000); t1 = await ev("performance.now()"); await pg.wait_for_timeout(1000)
        r2 = await ev("(() => { const r = __masei.state.routes.find(x => x.temp); return { km: r.km, split: r.split, view: document.querySelector('#view').innerText.slice(0, 500) }; })()")
        ok('from a street in a town to a dirt road in the Negev: a long way, by road first; worked out in under 8 seconds', r2['km'] > 100 and r2['split']['road'] > 90000 and r2['split']['entryAt'] is not None and t1 - t0 < 8000, (r2['km'], r2['split'], t1 - t0))
        print('  from the town to Maale Akrabim: %s km, of them %.1f by road; worked out in %.1f s' % (r2['km'], r2['split']['road'] / 1000, (t1 - t0) / 1000), flush=True)
        await ev("document.querySelector('#view [data-act=closeto]').click()"); await pg.wait_for_timeout(500)
        ok('"סגירת המסלול" removes it, and nothing of it is kept', not await ev("__masei.state.routes.some(r => r.temp || r.dest)") and not json.loads(await ev("localStorage.getItem('masei.mine')") or '[]'))
        ok('no errors on the long way', not pg.logs, pg.logs[:3]); await ctx.close()

        # ---------------- with no reception
        ctx, pg = await page(geo=FIELD); ev = pg.evaluate
        await pg.click('#btnLocate'); await wait_js(pg, '!!__masei.state.pos', 15000); await pg.wait_for_timeout(1500)
        sw = await ev("navigator.serviceWorker ? navigator.serviceWorker.ready.then(() => true) : false")
        await pg.wait_for_timeout(4000); await ctx.set_offline(True); await pg.reload(); await wait_js(pg, 'window.__map && window.__masei && __masei.addr', 60000); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.body.classList.contains('onroute') && document.querySelector('#rtBack').click()"); await pg.click('#q'); rows = await search(pg, 'הרצל רחובות', 2500); rows = await search(pg, 'הרצל רחובות ', 500)
        ok('with no reception, after the app was opened once: a street is found', bool(sw) and bool(rows) and rows[0][0] == 'הרצל' and 'רחובות' in rows[0][1], (sw, rows[:1]))
        rows = await search(pg, 'הרצל 12 רחובות', 1500); await ev("document.querySelector('#view .list .row').click()"); await pg.wait_for_timeout(1200)
        chips = await ev("[...document.querySelectorAll('#view .chip')].map(x => x.textContent)")
        ok('a house number, with no reception and before the numbers were ever read: the middle of the street, and the reason', any('נטענים כשיש קליטה' in x for x in chips), chips)
        await pg.click('#btnLocate'); await wait_js(pg, '!!__masei.state.pos', 15000); await pg.wait_for_timeout(500)
        await ev("document.querySelector('#view [data-act=routeto]').click()"); await pg.wait_for_timeout(2500); t = await ev("document.querySelector('#toast').textContent")
        ok('a route there with no reception and no saved region: the app says what is missing, and builds nothing', 'רשת הדרכים' in t and not await ev("__masei.state.routes.some(r => r.temp)"), t)
        ok('no errors with no reception', not [l for l in pg.logs if 'PAGEERROR' in l], pg.logs[:3]); await ctx.close()
        await b.close()
    print('RESULT:', 'all passed' if not bad else '%d FAILED: ' % len(bad) + '; '.join(bad))
asyncio.run(main())
