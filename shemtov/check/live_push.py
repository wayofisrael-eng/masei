"""A real Chrome, the real site and a real push service: does a reminder arrive? Run by .github/workflows/shemtov-push.yml. The room is deleted at the end."""
import datetime, re, sys, tempfile, time, urllib.request
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
U = 'https://shemtov.wayofisrael.co.il'; IL = ZoneInfo('Asia/Jerusalem'); bad = []
def ok(n, c, x=''):
    print('::%s title=%s::%s %s' % ('notice' if c else 'error', 'push', ('PASS ' if c else 'FAIL ') + n, str(x)[:400]), flush=True); c or bad.append(n)
# the upload of the site runs at the same time as this check: wait until the room there is the one that is here
want = re.search(r'/a/heder\.\w+\.js', open('shemtov/site/heder/index.html', encoding='utf-8').read())[0]; t = time.time(); here = False
while not here and time.time() - t < 420:
    try: here = want in urllib.request.urlopen(U + '/heder/', timeout=20).read().decode()
    except Exception: pass
    here or time.sleep(8)
ok('this version is on the site', here, '%s, %d sec' % (want, time.time() - t))
with sync_playwright() as p:
    def phone():
        c = p.chromium.launch_persistent_context(tempfile.mkdtemp(), channel='chrome', headless=False, viewport={'width': 390, 'height': 844}, permissions=['notifications'],
            ignore_default_args=['--disable-background-networking', '--disable-component-update', '--disable-default-apps', '--disable-sync'], args=['--no-first-run'])
        c.grant_permissions(['notifications'], origin=U); c.add_init_script('window.open=u=>{(window.__o=window.__o||[]).push(u);return null}'); return c, c.pages[0]
    def until(g, js, t=20000):
        try: g.wait_for_function(js, timeout=t); return True
        except Exception: return False
    B = lambda g, t, w='#shb': g.locator(f'{w} button', has_text=t).first
    N = "navigator.serviceWorker.ready.then(r=>r.getNotifications()).then(l=>l.map(n=>n.title+' | '+n.body))"
    def wait(g, word, sec):
        t = time.time(); l = []; seen = []
        while time.time() - t < sec:
            l = g.evaluate(N); seen += [x for x in l if x not in seen]
            if any(word in x for x in l): return int(time.time() - t), l
            time.sleep(1)
        return None, seen
    C, a = phone(); D, b = phone()
    # ״now?״: a friend who was here, and asked for reminders, hears at once that somebody waits
    a.goto(U + '/heder/'); q = a.locator('#dc .go').bounding_box(); ok('the button is on the first screen', q['y'] + q['height'] <= 664, q); a.fill('#dc input', 'בדיקה א'); a.click('#dc .go'); until(a, "!document.querySelector('#room').hidden&&document.querySelectorAll('.pk').length>1"); L = a.url
    b.goto(L); until(b, "document.querySelector('#dc > .go')"); b.fill('#dc input', 'בדיקה ב'); b.click('#dc > .go'); ok('two in the room', until(a, "/בדיקה ב/.test(document.querySelector('#stat').textContent)", 40000), a.inner_text('#stat')); time.sleep(3)
    b.keyboard.press('Escape'); b.click('#kmore'); B(b, 'תזכורות לטלפון').click(); B(b, 'להפעיל בטלפון הזה').click(); until(b, "/שלחנו הודעת ניסיון/.test(document.querySelector('#shb').textContent)", 40000); wait(b, 'זה עובד', 60); time.sleep(2); b.goto(U + '/odot/')
    until(a, "/מחכים לחבר/.test(document.querySelector('#stat').textContent)", 60000); a.reload(); until(a, "document.querySelector('#dc > .go')"); a.click('#dc > .go'); until(a, "!document.querySelector('#room').hidden&&!document.querySelector('#wait').hidden"); ok('who waits sees the question on the screen', B(a, 'לשאול אם אפשר עכשיו', '#wait').is_visible(), a.inner_text('#wait')); B(a, 'לשאול אם אפשר עכשיו', '#wait').click()
    s, l = wait(b, 'אפשר ללמוד עכשיו', 60); ok('the phone of the friend heard', s is not None, '%s sec %s' % (s, l)); b.goto(L); until(b, "document.querySelector('#dc > .go')"); time.sleep(1); ok('the door: first of all, to enter', b.locator('.dl').count() == 0, b.inner_text('#dc h1')); b.click('#dc > .go'); ok('and they met', until(a, "/בדיקה ב/.test(document.querySelector('#stat').textContent)", 40000), a.inner_text('#stat')); time.sleep(3); b.goto(U + '/odot/'); time.sleep(2)
    a.goto(U + '/heder/'); a.fill('#dc input', 'בדיקה א'); B(a, 'לקבוע לזמן אחר', '#dc').click(); until(a, "document.querySelector('#shb input[type=time]')")
    z = datetime.datetime.now(IL) + datetime.timedelta(minutes=18); a.fill('#shb input[type=date]', z.strftime('%Y-%m-%d')); a.fill('#shb input[type=time]', z.strftime('%H:%M')); B(a, 'להציע לחברים').click()
    ok('offered', until(a, "/להודיע לי בטלפון כשיענו/.test(document.querySelector('#shb').textContent)")); L = a.url
    B(a, 'להודיע לי בטלפון').click(); B(a, 'להפעיל בטלפון הזה').click(); ok('turned on', until(a, "/שלחנו הודעת ניסיון/.test(document.querySelector('#shb').textContent)", 40000), a.inner_text('#shb'))
    s, l = wait(a, 'זה עובד', 60); ok('the try arrived', s is not None, '%s sec %s' % (s, l)); time.sleep(3); a.goto(U + '/odot/')
    b.goto(L); until(b, "document.querySelector('.dl .acts')"); b.fill('#dc input', 'בדיקה ב'); B(b, 'מתאים לי', '.dl').click()
    s, l = wait(a, 'מתאים לי', 60); ok('the answer of the friend arrived, with his words', s is not None, '%s sec %s' % (s, l))
    s, l = wait(a, 'לומדים עם בדיקה ב', 330); ok('the reminder arrived', s is not None, '%s sec, at %s for %s, %s' % (s, datetime.datetime.now(IL).strftime('%H:%M:%S'), z.strftime('%H:%M'), l))
    a.goto(U + '/heder/')
    for n in (1, 0):
        a.locator('.rw button').first.click(); until(a, "/לגמרי/.test(document.querySelector('#shb').textContent)"); B(a, 'לגמרי').click(); B(a, 'בטוח').click(); ok('a room is deleted', until(a, "document.querySelectorAll('.rw').length===%d" % n), n)
    C.close(); D.close()
sys.exit(bool(bad))
