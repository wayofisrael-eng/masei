#!/usr/bin/env python3
"""A blocked location is explained by the phone at hand, and "save as an app" is in plain sight. usage: python3 tools/install_test.py URL"""
import sys, asyncio
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print(('PASS ' if c else 'FAIL ') + n + (f' | {str(x)[:500]}' if not c else ''), flush=True)
IOSUA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'; AND = 'Mozilla/5.0 (Linux; Android 16; SM-S938B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Mobile Safari/537.36'
INIT = "localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true}); navigator.geolocation.watchPosition = (a, e) => { setTimeout(() => e({ code: 1 }), 50); return 1; }; navigator.geolocation.getCurrentPosition = (a, e) => setTimeout(() => e({ code: 1 }), 50);"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for nm, ua in (('iphone', IOSUA), ('android', AND)):
            c = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='he-IL', timezone_id='Asia/Jerusalem', user_agent=ua, has_touch=True, is_mobile=True); await c.add_init_script(INIT); pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); ev = pg.evaluate
            async def wait(js, ms=60000):
                for _ in range(ms // 150):
                    if await ev(js): return True
                    await pg.wait_for_timeout(150)
                return False
            await pg.goto(URL); await wait("!!(window.__map && window.__masei && __masei.link)"); await wait("!!document.querySelector('.instc')"); txt = lambda: ev("document.querySelector('#view').innerText")
            ok(nm + ': "save as an app" is seen at once, without scrolling', await ev("(r => r.top > 0 && r.bottom < innerHeight)(document.querySelector('.instc').getBoundingClientRect())")); await pg.screenshot(path=f'/tmp/qa/i_{nm}_home.png')
            await ev("document.querySelector('.instc button').click()"); await pg.wait_for_timeout(500); t = await txt(); ok(nm + ': the steps are of this phone', ('שיתוף' in t and 'הצגת עוד' in t) if nm == 'iphone' else ('שלוש הנקודות' in t or 'התקנה עכשיו' in t), t); await pg.screenshot(path=f'/tmp/qa/i_{nm}_inst.png')
            await ev("document.querySelector('#view .back').click()"); await pg.wait_for_timeout(300); await ev("document.querySelector('#btnLocate').click()"); ok(nm + ': a blocked location opens the way to fix it', await wait("/המיקום חסום בטלפון/.test(document.querySelector('#view').innerText)", 6000)); t = await txt(); ok(nm + ': the right names', ('אתרי Safari' in t and 'שירותי מיקום' in t and 'שתי הרשאות' in t) if nm == 'iphone' else 'רק בזמן השימוש' in t, t); await pg.screenshot(path=f'/tmp/qa/i_{nm}_loc.png')
            ok(nm + ': one page wide', await ev("document.documentElement.scrollWidth <= innerWidth")); await ev("document.querySelector('#view .back').click()"); await wait("!!document.querySelector('.instc')", 5000); await ev("document.querySelector('[data-act=instx]').click()"); ok(nm + ': it can be put aside', await ev("!document.querySelector('.instc')")); ok(nm + ': no errors', errs == [], errs); await c.close()
        await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
