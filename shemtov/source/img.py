# אייקונים: מהגופנים ומצילום הירח שלנו. תמונות השיתוף: imgst.py
from playwright.sync_api import sync_playwright
import re,glob
c=re.search(r'<style>(.*?)</style>',open('out/index.html').read(),re.S)[1]
ic='<style>%s body{margin:0;width:512px;height:512px;background:linear-gradient(#24477f,#0c1c3c);display:grid;place-content:center;overflow:hidden}.a{width:300px;height:372px;border-radius:150px 150px 22px 22px;background:radial-gradient(80%% 60%% at 50%% 75%%,#fff6cf,#efdf86 60%%,#c9a94a);display:grid;place-content:center;font:900 270px/1 "Frank Ruhl Libre";color:#132a55;padding-top:20px}</style><div class=a>ש</div>'%c
with sync_playwright() as p:
    b=p.chromium.launch();g=b.new_page(viewport={'width':512,'height':512});g.set_content(ic);g.wait_for_timeout(300);g.screenshot(path='img/icon-512.png')

from PIL import Image
i=Image.open('img/icon-512.png').convert('RGB')
for s in (192,180): i.resize((s,s),Image.LANCZOS).save(f'img/icon-{s}.png')
