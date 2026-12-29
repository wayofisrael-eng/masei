"""Search by voice (0.21), with a stand-in for the browser's dictation.  mic_test.py URL"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:400]), flush=True); (None if c else bad.append(n))
FAKE = "window.__say = ['תנווט לי למצפה רמון']; window.__err = null; window.__sr = []; window.SpeechRecognition = window.webkitSpeechRecognition = function () { __sr.push(this); this.start = () => { __starts = (window.__starts || 0) + 1; setTimeout(() => { if (__err) this.onerror({ error: __err }); else for (const t of __say) this.onresult({ results: [[{ transcript: t }]] }); this.onend(); }, 600); }; this.stop = () => {}; };"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(init):
            c = await b.new_context(viewport={'width': 390, 'height': 780}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block'); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
            await g.add_init_script(init + ";localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');"); await g.goto(URL); await g.wait_for_timeout(7000); return g
        g = await page(FAKE); ev = g.evaluate; await g.click('#qMic'); await g.wait_for_timeout(250); ok('it listens, and says so', await ev("document.querySelector('#qMic').classList.contains('on') && document.querySelector('#q').placeholder === 'מקשיבים…' && __sr[0].lang === 'he-IL'")); ok('the first time tells who recognises the words', 'גוגל או אפל' in await ev('document.body.innerText')); await g.screenshot(path='/tmp/qa/m1.png')
        await g.wait_for_timeout(2500); q = await ev("document.querySelector('#q').value"); t = await ev("document.querySelector('#view').innerText"); ok('the place is searched, without the words around it', q == 'מצפה רמון' and 'מצפה רמון' in t.split('ב-Waze')[0], (q, t[:200])); ok('it stopped listening', not await ev("document.querySelector('#qMic').classList.contains('on')")); await g.screenshot(path='/tmp/qa/m2.png')
        for s, want in (('באר יעקב', 'באר יעקב'), ('ארז', 'ארז'), ('נחל צין', 'צין')):
            await ev("document.querySelector('#qx').click()"); await ev(f"__say = ['{s}']"); await g.click('#qMic'); await g.wait_for_timeout(1800); ok('heard: ' + s, await ev("document.querySelector('#q').value") == s and await ev("document.querySelectorAll('#view .row').length") > 0 and want in await ev("document.querySelector('#view').innerText"))
        await ev("document.querySelector('#qx').click()"); await ev("__err = 'not-allowed'"); await g.click('#qMic'); await g.wait_for_timeout(900); ok('blocked: says what to do', 'המיקרופון חסום' in await ev('document.body.innerText'))
        g = await page("delete window.SpeechRecognition; delete window.webkitSpeechRecognition; Object.defineProperty(window,'webkitSpeechRecognition',{value:undefined}); Object.defineProperty(window,'SpeechRecognition',{value:undefined});"); ok('a browser without dictation: no button', await g.evaluate("document.querySelector('#qMic').hidden"))
        ok('no errors', not errs, errs); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
