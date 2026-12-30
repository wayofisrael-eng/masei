#!/usr/bin/env python3
"""0.10: a verse passed on as a picture, places from the Bible aloud, a voice of one's own for a place, and the summary of a drive.
usage: python3 -I tools/share_voice_test.py URL web/app/heritage.json web/app/routes.json     (a build with the team's routes)
"""
import sys, json, asyncio, base64, struct, math, urllib.parse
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
URL = sys.argv[1]; H = {p['id']: p for p in json.load(open(sys.argv[2]))['places']}
R = json.load(open(sys.argv[3])); ROUTES = R['routes'] if isinstance(R, dict) else R
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.recHow','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});"
SHARE = "window.__shared = []; navigator.share = d => { window.__shared.push({ title: d.title, text: d.text, files: (d.files || []).map(f => [f.name, f.type, f.size]) }); window.__file = (d.files || [])[0]; return Promise.resolve(); }; navigator.canShare = () => true;"
VOICE = """
  window.__said = []; window.__played = [];
  { const pl = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { const m = /dor-(\w+)/.exec(this.src); if (m) window.__said.push('דור:' + m[1]); return pl.call(this); }; }
  const v = { lang: 'he-IL', name: 'Test Hebrew', default: true, localService: true, voiceURI: 'test-he' };
  const ss = { getVoices: () => [v], speak: u => window.__said.push(u.text), cancel: () => {}, addEventListener: () => {}, removeEventListener: () => {}, speaking: false, pending: false };
  Object.defineProperty(window, 'speechSynthesis', { value: ss, configurable: true });
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  const play = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { window.__played.push(String(this.src).slice(0, 5)); { const m = /dor-(\w+)/.exec(this.src); if (m) window.__said.push('דור:' + m[1]); } setTimeout(() => this.onended && this.onended(), 200); return Promise.resolve(); };
"""
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:700]) if (extra != '' and not cond) else ''), flush=True)
DAN, ARAD, KEDESH = 'hab3fd96', 'habc358b', 'ha321cb8'
FILE = "(async () => { const f = window.__file; if (!f) return null; const b = new Uint8Array(await f.arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]); return btoa(s); })()"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
        async def open_(vw=390, vh=844, init=INIT + SHARE, **kw):
            ctx = await b.new_context(viewport={'width': vw, 'height': vh}, locale='he-IL', timezone_id='Asia/Jerusalem', **kw); pg = await ctx.new_page(); pg.logs = []
            pg.on('console', lambda m: pg.logs.append(m.type + ': ' + m.text[:200]) if m.type == 'error' and 'GPU stall' not in m.text else None); pg.on('pageerror', lambda e: pg.logs.append('PAGEERROR ' + str(e)[:300]))
            await pg.add_init_script(init); await pg.goto(URL); await wait_js(pg, 'window.__map && window.__masei && __masei.state.routes.length', timeout=60000); await pg.wait_for_timeout(2500)
            return ctx, pg
        async def card(pg, hid):
            await pg.evaluate(f"location.hash = ''; location.hash = '#h={hid}'"); await wait_js(pg, f"__masei.state.her === '{hid}' && !!document.querySelector('[data-act=hershare]')", timeout=15000); await pg.wait_for_timeout(1200)

        # ---- a link to a place, and the verse passed on
        ctx, pg = await open_(permissions=['microphone']); ev = pg.evaluate
        await card(pg, DAN)
        ok('a link with #h= opens the card of that place from the Bible', await ev("document.querySelector('#view h2').textContent") == H[DAN]['h'])
        await pg.click('[data-act=hershare]'); await pg.wait_for_timeout(1200); sh = (await ev("window.__shared"))[-1]
        want = f"{H[DAN]['h']}, מקום מהמקרא\n{H[DAN]['w']}\n\"{H[DAN]['x']}\"\n{H[DAN]['r']}\n\nמסעי · ניווט השטח של עמותת ידיעת דרך ישראל\nhttps://wayofisrael-eng.github.io/masei/#h={DAN}"
        ok('"pass the verse on" shares the name, the verse letter for letter as in the file, its source, and a link back to the place', sh['text'] == want, sh['text'])
        png = base64.b64decode(await ev(FILE)); w, h = struct.unpack('>II', png[16:24])
        ok('with a picture: a PNG of 1080 by 1350, named for the place', png[:8] == b'\x89PNG\r\n\x1a\n' and (w, h) == (1080, 1350) and sh['files'][0][0] == f'masei-{DAN}.png' and sh['files'][0][2] > 30000, (w, h, sh['files']))
        ok('it does not say "we passed by" when the phone is not there', 'עברנו ליד' not in sh['text'])
        await card(pg, ARAD); await pg.click('[data-act=hershare]'); await pg.wait_for_timeout(1200); sh = (await ev("window.__shared"))[-1]
        ok('a place whose identification is not certain says so in what is shared', '(זיהוי לא ודאי)' in sh['text'] and H[ARAD]['x'] in sh['text'], sh['text'][:120])
        await card(pg, KEDESH); await pg.click('[data-act=hershare]'); await pg.wait_for_timeout(1200); sh = (await ev("window.__shared"))[-1]
        ok('a long verse is shared whole', H[KEDESH]['x'] in sh['text'] and sh['files'][0][2] > 30000, len(sh['text']))
        await ev("location.hash = '#h=hzzzzzz'"); await pg.wait_for_timeout(1200)
        ok('a link to a place that is not there changes nothing, and breaks nothing', await ev("__masei.state.her") == KEDESH and not pg.logs, pg.logs[:2])

        # ---- a voice of one's own
        await card(pg, DAN); box = await ev("document.querySelector('#voiceBox').innerText")
        ok('the card offers to record a voice of one\u2019s own for the place, kept on the device', 'הקול שלכם למקום הזה' in box and 'נשארת במכשיר' in box and await ev("!!document.querySelector('[data-act=voicerec]')"), box)
        await pg.click('[data-act=voicerec]'); await pg.wait_for_timeout(2400); rec = await ev("document.querySelector('#voiceBox').innerText")
        ok('recording shows a running clock, and buttons to end or to cancel', 'מקליט…' in rec and '0:0' in rec and await ev("!!document.querySelector('[data-act=voicestop]') && !!document.querySelector('[data-act=voicecancel]')"), rec)
        await pg.click('[data-act=voicestop]'); await wait_js(pg, "!!document.querySelector('#voiceBox audio')", timeout=8000)
        kept = await ev("(async () => { const r = await (await caches.open('masei-media-1')).match(new URL('voice/hab3fd96', location.href).href); return r ? (await r.blob()).size : 0; })()")
        ok('ending it keeps the recording on the device, and the card shows a player', kept > 800 and json.loads(await ev("localStorage.getItem('masei.voices')")) == [DAN], kept)
        await pg.click('[data-act=voiceshare]'); await pg.wait_for_timeout(600); sh = (await ev("window.__shared"))[-1]
        ok('"send the recording" shares the sound file with the name of the place and its verse', sh['files'] and sh['files'][0][0].startswith(f'masei-{DAN}.') and sh['files'][0][1].startswith('audio/') and H[DAN]['n'] in sh['text'] and H[DAN]['r'] in sh['text'], sh)
        await pg.reload(); await wait_js(pg, 'window.__map && window.__masei', timeout=60000); await pg.wait_for_timeout(2000); await card(pg, DAN)
        ok('after a reload the recording is still there', await ev("!!document.querySelector('#voiceBox audio')"))
        await pg.click('[data-act=voicerec]'); await pg.wait_for_timeout(1200); await pg.click('[data-act=voicecancel]'); await pg.wait_for_timeout(900)
        ok('recording again and cancelling leaves the earlier recording as it was', await ev("!!document.querySelector('#voiceBox audio')") and abs(await ev("(async () => (await (await (await caches.open('masei-media-1')).match(new URL('voice/hab3fd96', location.href).href)).blob()).size)()") - kept) < 2)
        await pg.click('[data-act=voicedel]'); await pg.wait_for_timeout(900)
        ok('deleting removes it from the device', await ev("!document.querySelector('#voiceBox audio')") and json.loads(await ev("localStorage.getItem('masei.voices')")) == [] and await ev("(async () => !(await (await caches.open('masei-media-1')).match(new URL('voice/hab3fd96', location.href).href)))()"))
        ok('no errors so far', not pg.logs, pg.logs[:3]); await ctx.close()
        ctx, pg = await open_(init=INIT + SHARE + "navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('Permission denied', 'NotAllowedError'));"); ev = pg.evaluate      # this browser allows every microphone, so the refusal is set here
        await card(pg, DAN); await pg.click('[data-act=voicerec]'); await pg.wait_for_timeout(1500)
        t = await ev("document.querySelector('#toast').hidden ? '' : document.querySelector('#toast').textContent")
        ok('when the microphone is refused the app says so, and nothing is recorded', 'המיקרופון חסום' in t and await ev("!!document.querySelector('[data-act=voicerec]')"), t); await ctx.close()

        # ---- aloud, in a real drive along the route from Eshtaol: the route begins beside Machane Dan
        r = next(x for x in ROUTES if 'אשתאול' in x['name']); flat = [q for part in r['parts'] for q in part]
        def hav(a, c):
            la1, la2 = math.radians(a[1]), math.radians(c[1]); hh = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(c[0] - a[0]) / 2) ** 2
            return 12742000 * math.asin(math.sqrt(hh))
        async def drive(pg, ctx, upto_m, step=35, from_m=0):       # a fix every 35 m: the line of places is looked at every two seconds, and a real car does not cover 550 m in that time
            d = 0
            for a, c in zip(flat, flat[1:]):
                seg = hav(a, c); n = max(1, int(seg // step))
                for k in range(1, n + 1):
                    if d + seg * k / n < from_m: continue
                    f = k / n; await ctx.set_geolocation({'longitude': a[0] + (c[0] - a[0]) * f, 'latitude': a[1] + (c[1] - a[1]) * f, 'accuracy': 8}); await pg.wait_for_timeout(230)
                d += seg
                if d >= upto_m: return d
            return d
        async def start(init_extra='', **kw):
            ctx, pg = await open_(init=INIT + SHARE + VOICE + init_extra, permissions=['geolocation'], geolocation={'longitude': flat[0][0], 'latitude': flat[0][1], 'accuracy': 8}, **kw)
            await pg.evaluate(f"document.querySelector('[data-route=\"{r['id']}\"]').click()"); await pg.wait_for_timeout(1500)
            await pg.evaluate("document.querySelector('[data-act=go]').click()"); await wait_js(pg, "!!(__masei.state.nav && __masei.state.nav.gps)", timeout=15000); await pg.wait_for_timeout(2600)
            return ctx, pg
        ctx, pg = await start(); ev = pg.evaluate
        await drive(pg, ctx, 900); await pg.wait_for_timeout(2600); said = await ev("window.__said.slice()")
        story = [x for x in said if 'שמשון' in x]
        ok('at the start of the drive, beside Machane Dan, the phone\u2019s voice says its name and the one sentence about it, once', len(story) == 1 and story[0] == H[DAN]['h'].replace('־', ' ') + '. לפי ספר שופטים, כאן, בין צרעה לאשתאול, התחילה רוח השם לפעם בשמשון.', said)
        ok('nothing that is not a letter, a mark or a full stop goes to the voice: no "ה\u05f3" with an apostrophe', "ה'" not in story[0] if story else False, story)
        await drive(pg, ctx, 2700, from_m=900); await pg.wait_for_timeout(2600); said = await ev("window.__said.slice()")
        etam = [x for x in said if x.startswith(H['hae05348']['h'].replace('־', ' '))]
        ok('farther on, beside Etam, it says that place, once', len(etam) == 1 and 'סעיף סלע עיטם' in etam[0], said)
        await pg.evaluate("(() => { const q = () => document.querySelector('#view [data-act=stop]'); q().click(); if (q()) q().click(); })()"); await pg.wait_for_timeout(1500)
        v = await ev("document.querySelector('#view').innerText"); tr = json.loads(await ev("localStorage.getItem('masei.trips')") or '[]')
        ok('ending a drive of more than half a kilometre opens its summary: kilometres, time and the places from the Bible that were passed', 'סיכום הנסיעה' in v and r['name'] in v and 'בדרך עברתם ליד' in v and H[DAN]['h'] in v and H['hae05348']['h'] in v, v[:300])
        ok('and it is kept in the log on the device', len(tr) == 1 and tr[0]['rid'] == r['id'] and 2.0 <= tr[0]['km'] <= 3.4 and DAN in tr[0]['her'] and 'hae05348' in tr[0]['her'] and 'ha42c452' not in tr[0]['her'], tr)
        await pg.click('[data-act=tripshare]'); await pg.wait_for_timeout(500); sh = (await ev("window.__shared"))[-1]
        ok('sharing the summary sends the route, the distance and the names of the places, with a link to Masei', r['name'] in sh['text'] and H[DAN]['h'] in sh['text'] and 'ק"מ' in sh['text'] and sh['text'].endswith('https://wayofisrael-eng.github.io/masei/'), sh['text'])
        await pg.evaluate(f"document.querySelector('#view [data-her=\"{DAN}\"]').click()"); await pg.wait_for_timeout(1200)
        ok('a place in the summary opens its card, and "back" returns to the summary', 'חזרה לסיכום' in await ev("document.querySelector('#view .back').textContent"))
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(600)
        ok('back in the summary', 'סיכום הנסיעה' in await ev("document.querySelector('#view h2').textContent"))
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(800)
        ok('the home screen now has "the log of drives"', await ev("!!document.querySelector('#view [data-act=triplog]')"))
        await pg.evaluate("document.querySelector('#view [data-act=triplog]').click()"); await pg.wait_for_timeout(600); await pg.evaluate("document.querySelector('#view [data-act=tripopen]').click()"); await pg.wait_for_timeout(600)
        ok('the log lists the drive, and opens its summary again', 'סיכום הנסיעה' in await ev("document.querySelector('#view h2').textContent") and 'יומן המסע' in await ev("document.querySelector('#view .back').textContent"))
        ok('no errors in the drive', not pg.logs, pg.logs[:3]); await ctx.close()

        ctx, pg = await start(); ev = pg.evaluate
        await drive(pg, ctx, 250); await pg.evaluate("(() => { const q = () => document.querySelector('#view [data-act=stop]'); q().click(); if (q()) q().click(); })()"); await pg.wait_for_timeout(1500)
        ok('a drive of a few hundred metres ends on the route screen, with no summary and nothing in the log', 'סיכום הנסיעה' not in await ev("document.querySelector('#view').innerText") and not json.loads(await ev("localStorage.getItem('masei.trips')") or '[]')); await ctx.close()

        ctx, pg = await start("localStorage.setItem('masei.opts', JSON.stringify({ herVoice: false }));"); ev = pg.evaluate
        await drive(pg, ctx, 900); await pg.wait_for_timeout(2600); said = await ev("window.__said.slice()")
        ok('with "places from the Bible aloud" switched off, the place is not spoken; the turns still are, and the quiet line stays', not [x for x in said if 'שמשון' in x] and any('דרך צלחה' in x or x == 'דור:start' for x in said) and 'ליד' in await ev("(document.querySelector('#navHer') || {}).innerText || ''"), (said, await ev("(document.querySelector('#navHer') || {}).innerText || ''"))); await ctx.close()

        # a recording of one's own is played in place of the phone's voice
        ctx, pg = await open_(init=INIT + SHARE + VOICE, permissions=['geolocation', 'microphone'], geolocation={'longitude': flat[0][0], 'latitude': flat[0][1], 'accuracy': 8}); ev = pg.evaluate
        await card(pg, DAN); await pg.click('[data-act=voicerec]'); await pg.wait_for_timeout(1800); await pg.click('[data-act=voicestop]'); await wait_js(pg, "!!document.querySelector('#voiceBox audio')", timeout=8000)
        await pg.evaluate("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(500)
        await pg.evaluate(f"document.querySelector('[data-route=\"{r['id']}\"]').click()"); await pg.wait_for_timeout(1500); await ev("window.__played.length = 0; window.__said.length = 0")
        await pg.evaluate("document.querySelector('[data-act=go]').click()"); await wait_js(pg, "!!(__masei.state.nav && __masei.state.nav.gps)", timeout=15000); await pg.wait_for_timeout(2600)
        await drive(pg, ctx, 600); await pg.wait_for_timeout(2600); played = await ev("window.__played.slice()"); said = await ev("window.__said.slice()")
        ok('where there is a recording of one\u2019s own for the place, it is played, and the phone\u2019s voice does not speak the place', 'blob:' in played and not [x for x in said if 'שמשון' in x], (played, said)); await ctx.close()

        # ---- settings, and small screens
        ctx, pg = await open_(init=INIT + SHARE + VOICE); ev = pg.evaluate
        await pg.evaluate("document.querySelector('#btnLayers').click()"); await pg.wait_for_timeout(700)
        sw = await ev("(() => { const s = document.querySelector('[data-opt=herVoice]'); return s && [s.getAttribute('aria-checked'), s.disabled, s.innerText.replace(/\\n/g, ' | ')]; })()")
        ok('the settings have a switch "places from the Bible aloud", on to begin with', sw and sw[0] == 'true' and not sw[1] and 'מקומות מהמקרא בקול' in sw[2], sw)
        await pg.evaluate("document.querySelector('[data-act=voicetry]').click()"); await pg.wait_for_timeout(500); said = await ev("window.__said.slice()")
        ok('"play a sample" speaks one place with its sentence', len(said) == 1 and 'שמשון' in said[0], said)
        await pg.evaluate("document.querySelector('[data-opt=herVoice]').click()"); await pg.wait_for_timeout(400)
        ok('the switch turns off, and stays off after a reload', await ev("document.querySelector('[data-opt=herVoice]').getAttribute('aria-checked')") == 'false' and json.loads(await ev("localStorage.getItem('masei.opts')")).get('herVoice') is False); await ctx.close()
        for vw, vh in ((320, 568), (844, 390)):
            ctx, pg = await open_(vw, vh, permissions=['microphone']); ev = pg.evaluate
            await card(pg, KEDESH)
            f = await ev("(() => { const v = document.querySelector('#view').getBoundingClientRect(); return [[...document.querySelectorAll('#view button, #view .voicebox, #view .pasuk')].every(e => { const r = e.getBoundingClientRect(); return r.width === 0 || (r.left >= v.left - 1 && r.right <= v.right + 1); }), document.scrollingElement.scrollWidth <= innerWidth, !!document.querySelector('[data-act=hershare]'), !!document.querySelector('[data-act=voicerec]')]; })()")
            ok(f'at {vw}x{vh} the card with its new buttons stays inside the board', f == [True, True, True, True], f); await ctx.close()
        print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
        await b.close()
asyncio.run(main())
