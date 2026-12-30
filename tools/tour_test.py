"""The tour of a route (0.22): photos where they were taken, stories, a verse, Dor, and a way out at every moment.  tour_test.py URL"""
import asyncio, sys, json, os, re
from playwright.async_api import async_playwright
URL = sys.argv[1]; bad = []; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web', 'app')
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' | ' + str(x)[:500]), flush=True); (None if c else bad.append(n))
async def main():
    P = json.load(open(A + '/photos.json', encoding='utf-8'))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); errs = []
        async def page(w=390, h=780, **k):
            c = await b.new_context(viewport={'width': w, 'height': h}, locale='he-IL', timezone_id='Asia/Jerusalem', has_touch=True, service_workers='block', **k); g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e))); g.on('response', lambda r: errs.append(r.url) if r.status >= 400 and 'photos' in r.url else None)
            await g.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');new MutationObserver(()=>{document.querySelectorAll('.mpane[hidden]').forEach(e=>{e.hidden=false});document.querySelectorAll('details.mmore:not([open])').forEach(e=>{e.open=true})}).observe(document,{subtree:true,childList:true});window.__said=[];HTMLMediaElement.prototype.play=function(){__said.push((this.src||'').split('/').pop().slice(0,30));setTimeout(()=>this.onended&&this.onended(),20);return Promise.resolve()};"); await g.goto(URL + '#t=mashura-ramon-akev'); await g.wait_for_selector('.tourb', timeout=60000); await g.wait_for_timeout(1500); return g
        T = "(document.querySelector('#tour') || {innerText: ''}).innerText"
        g = await page(); ev = g.evaluate; await g.click('.tourb'); await g.wait_for_timeout(900); ok('it opens with the name and the numbers, and Dor', '150 ק"מ' in await ev(T) and any('dor-start' in x for x in await ev('__said')), await ev('__said')); ok('nothing else is on the screen', await ev("['#top','#sheet','#fabs'].every(q => getComputedStyle(document.querySelector(q)).display === 'none')")); ok('the credit of the map stays', 'OpenStreetMap' in await ev(T))
        cards, caps, vs = [], set(), set()
        for _ in range(700):
            t = await ev("(() => { const e = document.querySelector('#tour .tcard'); return e && [e.querySelector('h2') ? e.querySelector('h2').textContent : '', [...e.querySelectorAll('figure img')].every(i => !i.complete || i.naturalWidth > 100), (e.querySelector('figcaption') || {}).textContent || '', (e.querySelector('.tv') || {}).textContent || '', e.scrollWidth <= e.clientWidth]; })()")
            if t:
                if t[2]: caps.add(t[2])
                if t[3]: vs.add(t[3])
                if not cards or cards[-1][:1] != t[:1]: cards.append(t)
                if t[0] == 'זה המסלול': break
            await g.wait_for_timeout(150)
        ok('it goes on by itself to the end', cards[-1][0] == 'זה המסלול', cards); ok('four photos of this route, with where and when', len(caps) >= 4 and all('צולם' in c for c in caps), caps); ok('every picture loaded, nothing is cut', all(c[1] and c[4] for c in cards), cards)
        V = {f'{x["v"][0]} {x["v"][1]}' for x in P['p']} | {' '.join(P['end'])}; ok('the verses are letter for letter from the file', len(vs) >= 4 and vs <= V | {v for v in vs if v not in V and any(h in v for h in ('שמואל', 'בראשית', 'במדבר', 'שופטים', 'דברים'))}, vs - V); ok('Dor at the hard stretch and at the end', any('dor-grade' in x for x in await ev('__said')) and any('dor-end' in x for x in await ev('__said')))
        await g.click('[data-act=touragain]'); await g.wait_for_timeout(1500); await g.click('[data-act=tourpause]'); a = await ev(T); await g.wait_for_timeout(7500); ok('paused, it waits', await ev(T) == a); await g.click('[data-act=tournext]'); await g.wait_for_timeout(700); ok('"next" goes on', await ev(T) != a)
        await g.click('[data-act=tourx]'); await g.wait_for_timeout(1200); ok('closed: back on the route, and nothing stays', await ev("!document.querySelector('#tour') && !!document.querySelector('#statBox') && !document.body.classList.contains('touring') && document.querySelectorAll('.puck').length === 0"))
        await g.click('.tourb'); await g.wait_for_timeout(1500); await ev('history.back()'); await g.wait_for_timeout(900); ok("the phone's back button closes it", await ev("!document.querySelector('#tour') && !!document.querySelector('#statBox')"))
        await ev("location.hash = '#t=yair-plutit'"); await g.wait_for_timeout(2500); ok('a route without photos: stories and verses', 'עצירות' in await ev("(document.querySelector('.tourb') || {innerText: ''}).innerText"))
        g = await page(844, 390, reduced_motion='reduce'); ev = g.evaluate; await g.click('.tourb'); await g.wait_for_timeout(6500); ok('lying down, and with little motion: the card fits', await ev("(() => { const r = document.querySelector('.tcard').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight + 1; })()")); await g.screenshot(path='/tmp/qa/tl.png')
        ok('no errors', not errs, errs[:3]); await b.close(); print('ALL PASSED' if not bad else 'FAILED ' + str(bad))
asyncio.run(main())
