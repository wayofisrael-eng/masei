"""A real Chrome, the real site and a real push service: does a reminder arrive? Run by .github/workflows/shemtov-push.yml. The room is deleted at the end."""
import datetime, sys, tempfile, time
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
U = 'https://shemtov.wayofisrael.co.il'; IL = ZoneInfo('Asia/Jerusalem'); bad = []
def ok(n, c, x=''):
    print('::%s title=%s::%s %s' % ('notice' if c else 'error', 'push', ('PASS ' if c else 'FAIL ') + n, str(x)[:400]), flush=True); c or bad.append(n)
with sync_playwright() as p:
    def phone():
        c = p.chromium.launch_persistent_context(tempfile.mkdtemp(), channel='chrome', headless=False, viewport={'width': 390, 'height': 844}, permissions=['notifications'],
            ignore_default_args=['--disable-background-networking', '--disable-component-update', '--disable-default-apps', '--disable-sync'], args=['--no-first-run'])
        c.grant_permissions(['notifications'], origin=U); return c, c.pages[0]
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
    a.goto(U + '/heder/'); a.fill('#dc input', 'בדיקה א'); B(a, 'לקבוע לזמן אחר', '#dc').click(); until(a, "document.querySelector('#shb input[type=time]')")
    z = datetime.datetime.now(IL) + datetime.timedelta(minutes=18); a.fill('#shb input[type=date]', z.strftime('%Y-%m-%d')); a.fill('#shb input[type=time]', z.strftime('%H:%M')); B(a, 'להציע לחברים').click()
    ok('offered', until(a, "/להודיע לי בטלפון כשיענו/.test(document.querySelector('#shb').textContent)")); L = a.url
    B(a, 'להודיע לי בטלפון').click(); B(a, 'להפעיל בטלפון הזה').click(); ok('turned on', until(a, "/שלחנו הודעת ניסיון/.test(document.querySelector('#shb').textContent)", 40000), a.inner_text('#shb'))
    s, l = wait(a, 'זה עובד', 60); ok('the try arrived', s is not None, '%s sec %s' % (s, l)); time.sleep(3); a.goto(U + '/odot/')
    b.goto(L); until(b, "document.querySelector('.dl .acts')"); b.fill('#dc input', 'בדיקה ב'); B(b, 'מתאים לי', '.dl').click()
    s, l = wait(a, 'מתאים לי', 60); ok('the answer of the friend arrived, with his words', s is not None, '%s sec %s' % (s, l))
    s, l = wait(a, 'לומדים עם בדיקה ב', 330); ok('the reminder arrived', s is not None, '%s sec, at %s for %s, %s' % (s, datetime.datetime.now(IL).strftime('%H:%M:%S'), z.strftime('%H:%M'), l))
    a.goto(U + '/heder/'); a.locator('.rw button').first.click(); until(a, "/לגמרי/.test(document.querySelector('#shb').textContent)"); B(a, 'לגמרי').click(); B(a, 'בטוח').click(); ok('the room is deleted', until(a, "!document.querySelector('.rw')"))
    C.close(); D.close()
sys.exit(bool(bad))
