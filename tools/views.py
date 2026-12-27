# Screenshots of the map at a list of places: python3 tools/views.py out.png "lon,lat,zoom" ...   (day theme, phone width, sheet pushed down)
import sys, asyncio
from playwright.async_api import async_playwright
from PIL import Image
async def main():
    out, views = sys.argv[1], [v.split(',') for v in sys.argv[2:]]
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width': 420, 'height': 560})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' and '404' not in m.text else None)
        await pg.add_init_script("try{localStorage.setItem('masei.theme',JSON.stringify('day'));localStorage.setItem('masei.terms','1');localStorage.setItem('masei.tip','2')}catch(e){}")
        await pg.goto(__import__('os').environ.get('MASEI_URL', 'http://localhost:8765/index.html')); await pg.wait_for_timeout(2000)
        await pg.evaluate("localStorage.setItem('masei.terms','1'); localStorage.setItem('masei.tip','2'); document.querySelector('#first').hidden = true; document.querySelector('#sheet').className='gone'; document.querySelector('#top').style.display='none'; document.querySelector('#fabs').style.display='none'")
        shots = []
        for i, (lon, lat, z) in enumerate(views):
            await pg.evaluate(f"void __map.jumpTo({{center:[{lon},{lat}],zoom:{z}}})")
            for _ in range(40):                        # poll from Python: the page's own timers follow the fake clock
                await pg.wait_for_timeout(500)
                if await pg.evaluate("__map.areTilesLoaded() && !__map.isMoving()"): break
            await pg.wait_for_timeout(1200)
            print('view', i, 'polls', _, flush=True)
            f = f'/tmp/view{i}.png'; await pg.screenshot(path=f); shots.append(f); print('shot', i, flush=True)
        await b.close()
        cols = 4; rows = (len(shots) + cols - 1) // cols
        im = Image.new('RGB', (cols * 425, rows * 565), (90, 90, 90))
        for i, f in enumerate(shots): im.paste(Image.open(f), ((i % cols) * 425, (i // cols) * 565))
        im.save(out); print('saved', out, 'errors', errs[:5])
asyncio.run(main())
