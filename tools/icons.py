# App icons from the nonprofit's emblem (web/app/logo.svg), drawn by the browser. usage: python3 tools/icons.py web/app/logo.svg web/icons
import sys, asyncio, base64
from playwright.async_api import async_playwright
svg = base64.b64encode(open(sys.argv[1], 'rb').read()).decode(); out = sys.argv[2]
ICONS = [('icon-192.png', 192, 0.74), ('icon-512.png', 512, 0.74), ('icon-maskable-512.png', 512, 0.56), ('apple-touch-icon.png', 180, 0.70)]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox'])
        for name, n, k in ICONS:
            pg = await b.new_page(viewport={'width': n, 'height': n}, device_scale_factor=1)
            await pg.set_content(f'<body style="margin:0;background:#F3EFE6;display:grid;place-items:center;width:{n}px;height:{n}px"><img src="data:image/svg+xml;base64,{svg}" style="height:{round(n * k)}px"></body>')
            await pg.wait_for_timeout(300); await pg.screenshot(path=f'{out}/{name}'); await pg.close(); print(name)
        import os
        fonts = os.path.abspath(os.path.join(os.path.dirname(sys.argv[1]), 'fonts'))
        f64 = lambda n: base64.b64encode(open(os.path.join(fonts, n), 'rb').read()).decode()
        pg = await b.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=1)
        await pg.set_content(f'''<html dir="rtl"><style>
          @font-face{{font-family:K;src:url(data:font/woff2;base64,{f64('karantina-hebrew-700-normal.woff2')})}}
          @font-face{{font-family:R;font-weight:500;src:url(data:font/woff2;base64,{f64('rubik-hebrew-500-normal.woff2')})}}
          @font-face{{font-family:R;font-weight:700;src:url(data:font/woff2;base64,{f64('rubik-hebrew-700-normal.woff2')})}}
          @font-face{{font-family:RL;font-weight:700;src:url(data:font/woff2;base64,{f64('rubik-latin-700-normal.woff2')})}}
          body{{margin:0;width:1200px;height:630px;background:#F3EFE6;display:flex;align-items:center;justify-content:center;gap:70px;font-family:R,RL,sans-serif;color:#14110F}}
          h1{{font-family:K;font-size:250px;line-height:.8;margin:0 0 26px}} p{{margin:0;font-size:44px;font-weight:700}} small{{display:block;font-size:30px;font-weight:500;color:#6A635A;margin-top:14px}}
          .bar{{position:absolute;inset:auto 0 0 0;height:18px;background:#E3A612}}</style>
          <body><div><h1>מסעי</h1><p>ניווט שטח לרכבי <span style="font-family:RL,R">4X4</span></p><small>עמותת ידיעת דרך ישראל</small></div>
          <img src="data:image/svg+xml;base64,{svg}" style="height:420px"><div class="bar"></div></body></html>''')
        await pg.wait_for_timeout(700); await pg.screenshot(path=f'{out}/og.png'); await pg.close(); print('og.png')
        await b.close()
asyncio.run(main())
