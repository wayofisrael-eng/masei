# אייקונים ותמונות לשיתוף: מהגופנים ומצילום הירח שלנו
from playwright.sync_api import sync_playwright
import re,glob
c=re.search(r'<style>(.*?)</style>',open('out/index.html').read(),re.S)[1]
ic='<style>%s body{margin:0;width:512px;height:512px;background:linear-gradient(#24477f,#0c1c3c);display:grid;place-content:center;overflow:hidden}.a{width:300px;height:372px;border-radius:150px 150px 22px 22px;background:radial-gradient(80%% 60%% at 50%% 75%%,#fff6cf,#efdf86 60%%,#c9a94a);display:grid;place-content:center;font:900 270px/1 "Frank Ruhl Libre";color:#132a55;padding-top:20px}</style><div class=a>ש</div>'%c
og=lambda t,s,x:'<style>%s body{margin:0;width:1200px;height:630px;background:linear-gradient(#0c1c3c55,#0c1c3cdd),var(--mn) 50%% 30%%/cover;display:grid;grid-template-columns:1fr 400px;align-items:center;direction:rtl;padding:0 80px;box-sizing:border-box;gap:50px}h1{font:900 118px/1 "Frank Ruhl Libre";margin:0}p{font:500 42px/1.4 Rubik;margin:24px 0 0;max-width:none}.w{width:330px;height:430px;border-radius:165px 165px 24px 24px;background:radial-gradient(80%% 60%% at 50%% 75%%,#fff6cf,#efdf86 60%%,#c9a94a);color:#2b2410;display:grid;place-content:center;text-align:center;font:700 46px/1.45 "Frank Ruhl Libre";padding:50px 20px 0;box-sizing:border-box;box-shadow:0 0 120px #e7dc7a55}</style><div><h1>%s</h1><p>%s</p></div><div class=w>%s</div>'%(c,t,s,x)
with sync_playwright() as p:
    b=p.chromium.launch();g=b.new_page(viewport={'width':512,'height':512});g.set_content(ic);g.wait_for_timeout(300);g.screenshot(path='img/icon-512.png')
    g=b.new_page(viewport={'width':1200,'height':630})
    for n,a in (('og',('שם טוב','לומדים ביחד. הפסוק של השם.<br>מה כתוב על החלום.','טוֹב שֵׁם<br>מִשֶּׁמֶן טוֹב')),('og-heder',('בואו נלמד ביחד','מדברים, ורואים את אותו דף.<br>בלי הרשמה.','עֲשֵׂה לְךָ רַב,<br>וּקְנֵה לְךָ<br>חָבֵר'))): g.set_content(og(*a));g.wait_for_timeout(300);g.screenshot(path=f'img/{n}.jpg',type='jpeg',quality=84)
from PIL import Image
i=Image.open('img/icon-512.png').convert('RGB')
for s in (192,180): i.resize((s,s),Image.LANCZOS).save(f'img/icon-{s}.png')
