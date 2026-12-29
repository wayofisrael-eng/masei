"""What was meant, not only what was written (0.22).  smart_test.py URL"""
import asyncio, sys
from playwright.async_api import async_playwright
T = [("ארז ארבע על ארבע", "ארז 4 על 4", 1), ("ארז 4X4", "ארז 4 על 4", 1), ("ארז פור ביי פור", "ארז 4 על 4", 1), ("מוסך ארז חולון", "ארז 4 על 4", 1), ("trz 4x4", "ארז 4 על 4", 1), ("rnui", "רמון", 1), ("באר 7", "באר שבע", 1), ("באר ש", "באר שבע", 1), ("29 בנובמבר", 'כ"ט בנובמבר', 1), ("הרצל עשרים ראשון לציון", "הרצל 20", 1), ("חצב עשרים באר יעקב", "החצב 20", 1), ("עין אקב", "עין עקב", 3), ("עיןעקב", "עין עקב", 1), ("מכתש רמןו", "מכתש רמון", 1), ("מיצפה רמון", "מצפה רמון", 1), ("תל עזיקה", "תל עזקה", 1), ("עין סהרנים", "עין סהרונים", 3), ("נחל אורבים", "נחל עורבים", 1), ("אשתעול", "אשתאול", 3), ("פיצה בחולון", "פיצה", 1), ("מוסך בחולון", "מוסך", 1), ("דלק ירוחם", "סונול", 2), ("קרית ארבע", "קרית ארבע", 1), ("ארבל", "ארבל", 1), ("מצפה רמון", "מצפה רמון", 1), ("דיזנגוף 100 תל אביב", "דיזנגוף 100", 1)]
async def main():
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); c = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); g = await c.new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
        await g.add_init_script("localStorage.setItem('masei.terms','2')"); await g.goto(sys.argv[1]); await g.wait_for_timeout(5000); await g.fill('#q', 'הרצל 5'); await g.wait_for_timeout(2500)
        async def rows(q): await g.fill('#q', q); await g.wait_for_timeout(700); return await g.evaluate("[...document.querySelectorAll('#view .row b')].map(e => e.textContent)")
        for q, want, n in T:
            r = await rows(q); k = any(want in x for x in r[:n]); bad += not k; print(('PASS ' if k else 'FAIL ') + q + ' -> ' + (want if k else str(r[:4])), flush=True)
        for q in ("כביש תשעים", "זזזזזזז", "ארבע"):
            r = await rows(q); k = not any('ארבל' == x or 'טייס' in x for x in r); bad += not k; print(('PASS ' if k else 'FAIL ') + q + ' offers no nonsense' + ('' if k else str(r[:4])))
        await rows("מכתש רמןו"); t = await g.evaluate("document.querySelector('#view').innerText"); k = 'הכי קרוב' in t; bad += not k; print(('PASS ' if k else 'FAIL ') + 'it says that this is the closest, not what was written')
        k = not errs; bad += not k; print(('PASS ' if k else 'FAIL ') + 'no errors', errs[:2]); await b.close(); print('ALL PASSED' if not bad else 'FAILED %d' % bad)
asyncio.run(main())
