"""Looks at the live Masei from outside, the way a phone does: the server answers, the site answers, and the app opens, twice, with what the server just gave it.
usage: python3 tools/watch.py   ->  exit 0 and "ok", or exit 1 and one line that says what is wrong"""
import sys, json, time, urllib.request
from playwright.sync_api import sync_playwright
SITE, API = 'https://wayofisrael-eng.github.io/masei/', 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'origin': 'https://wayofisrael-eng.github.io', 'user-agent': 'masei-watch'}), timeout=25) as r: return r.read()
def look():
    try: assert isinstance(json.loads(get(API + '/data')).get('reps'), list)
    except Exception as e: return f'השרת לא עונה כמו שצריך ({type(e).__name__})'
    try: assert b'APP_V' in get(SITE + 'app.js') and json.loads(get(SITE + 'map/manifest.json'))['sources']
    except Exception as e: return f'האתר לא עונה כמו שצריך ({type(e).__name__})'
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); c = b.new_context(viewport={'width': 390, 'height': 800}, locale='he-IL', timezone_id='Asia/Jerusalem'); g = c.new_page()
        g.add_init_script("localStorage.setItem('masei.terms','2')"); g.route('**/count', lambda r: r.abort())      # a visit of the watch is not a visit of a person
        try:
            for n in (1, 2):
                g.goto(SITE, wait_until='load', timeout=60000); ok = False
                for _ in range(60):
                    g.wait_for_timeout(500); ok = g.evaluate("!!window.__map && __map.loaded() !== undefined && !!document.querySelector('#view h2')")
                    if ok: break
                t = g.evaluate("document.querySelector('#view').innerText")
                if not ok or 'לא נפתחה' in t: return f'האפליקציה לא נפתחת (פתיחה {n})'
                g.wait_for_timeout(9000)           # the server's data arrives and is kept, and the second opening reads it
        except Exception as e: return f'האפליקציה לא נפתחת ({type(e).__name__})'
        finally: b.close()
    return ''
why = ''
for n in range(3):
    why = look()
    if not why: print('ok'); sys.exit(0)
    print('try', n + 1, why, flush=True); time.sleep(60 if n < 2 else 0)
open('/tmp/why', 'w', encoding='utf-8').write(why); sys.exit(1)
