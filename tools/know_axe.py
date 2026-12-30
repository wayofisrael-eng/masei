#!/usr/bin/env python3
"""Accessibility and layout of the 0.20 screens, by day and by night, on a small phone too. usage: python3 tools/know_axe.py URL"""
import asyncio, sys
from playwright.async_api import async_playwright
AXE = open('/home/claude/navapp/build/heb/node_modules/axe-core/axe.min.js', encoding='utf-8').read(); URL = sys.argv[1]; bad = []
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for w, h, th in ((390, 844, 'day'), (320, 568, 'night'), (844, 390, 'day')):
            g = await (await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL')).new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
            await g.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');localStorage.setItem('masei.herHint','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});localStorage.setItem('masei.srv.test', JSON.stringify('https://x.invalid'));localStorage.setItem('masei.theme', JSON.stringify('%s'))" % th)
            ev = g.evaluate; tap = lambda s: ev("s => { const e = document.querySelector(s); if (!e) throw new Error('no ' + s); e.click(); }", s)
            async def audit(n):
                await g.wait_for_timeout(500); await ev(AXE); r = await ev("axe.run(document, {resultTypes: ['violations']}).then(r => r.violations.map(v => v.id + ': ' + v.nodes[0].html.slice(0, 160)))"); o = await ev("document.documentElement.scrollWidth > innerWidth + 1 || [...document.querySelectorAll('#view *')].some(e => { const q = e.getBoundingClientRect(); return q.width && !e.closest('.cats:not(.fixk)') && !e.closest('svg') && (q.left < -2 || q.right > innerWidth + 2); })")
                if r or o: bad.append((w, th, n, r, o))
                print('PASS' if not r and not o else 'FAIL', w, th, n, r or '', 'too wide' if o else '', flush=True)
            await g.goto(URL + '#p=30.81436,34.81341&n=%D7%A2%D7%99%D7%9F%20%D7%A2%D7%A7%D7%91'); await g.wait_for_timeout(5000)
            if th == 'night': await ev("document.body.classList.contains('night') || __masei.flip()"); await g.wait_for_timeout(800)
            await ev("document.querySelector('#view [data-act=home]')?.click()"); await g.wait_for_timeout(600); await tap('[data-act=stories]'); await g.wait_for_timeout(1500); await audit('stories'); await tap('[data-act=sttrail]'); await audit('trail'); await tap('[data-act=stgo][data-v=saharonim]'); await g.wait_for_timeout(1500); await audit('story'); await tap('[data-act=reg]'); await audit('registration'); await tap('[data-act=regback]')
            await ev("document.querySelector('#q').focus()"); await g.wait_for_timeout(900); await tap('[data-act=flt]'); await g.wait_for_timeout(900); await tap('[data-act=fltk]'); await audit('filter'); await tap('[data-act=fltgo]'); await audit('filtered list'); await tap('#qx')
            await ev("location.hash = '#t=adasha'"); await g.wait_for_timeout(2500); await tap('[data-act=sipur]'); await g.wait_for_timeout(2000); await audit('story of the way')
            if errs: bad.append(errs); print('FAIL errors', errs)
        await b.close()
asyncio.run(main()); print('RESULT', 'all passed' if not bad else len(bad)); sys.exit(bool(bad))
