"""A file or a recording: the turns by slip lanes and forks are told on it too, and our own routes have them.  gpx_turn_test.py URL GPX lonF latF"""
import asyncio, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(HERE + '/exits_test.py', encoding='utf-8').read(); FAKE = SRC[SRC.index('FAKE = """') + 10:SRC.index('})()"""', SRC.index('FAKE = """')) + 4]
URL, GPX, X, Y = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:700]), flush=True); (None if c else bad.append(n))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        c = await b.new_context(viewport={'width': 390, 'height': 800}, locale='he-IL', timezone_id='Asia/Jerusalem', service_workers='block'); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); ev = g.evaluate
        await g.add_init_script(FAKE + ";localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');window.__last={coords:{longitude:34.80689,latitude:31.91784,accuracy:6,altitude:40,heading:null,speed:0},timestamp:Date.now()};")
        await g.goto(URL); await g.wait_for_timeout(7000); await g.set_input_files('input[type=file][accept*=gpx]', GPX); await g.wait_for_timeout(2500)
        r = "__masei.state.routes.find(r => r.mine)"; ok('the file is in', await ev(f"!!{r}")); await ev(f"(() => {{ const r = {r}; __masei.state.sel === r.id; location.hash = ''; }})()"); await ev("(document.querySelector('#view [data-act=go]') || {click(){}}).click()"); await g.wait_for_timeout(9000)
        t = await ev("(() => { const n = __masei.state.nav; if (!n) return null; const r = n.main || n.r; return [r.mine, (r.fk || []).length, r.turns.filter(t => t.fk).map(t => { let i = 0; while (r.cum[i + 1] < t.s) i++; return [r.flat[i][0], r.flat[i][1], t.d]; })]; })()"); ok('a turn by a slip lane is on it', bool(t) and any(abs(q[0] - X) < .0008 and abs(q[1] - Y) < .0008 and q[2] > 40 for q in t[2]), t)
        ok('no errors', not errs, errs[:3]); await b.close(); print('RESULT', 'all passed' if not bad else bad)
asyncio.run(main())
