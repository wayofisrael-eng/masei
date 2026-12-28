# תמונת שיתוף לכל סיפור ולכל ספר: אותיות על צילום הירח שלנו, בלי ציור
from playwright.sync_api import sync_playwright
import re,os,storypages as SP
c=re.search(r'<style>(.*?)</style>',open('out/index.html').read(),re.S)[1];os.makedirs('img/og',exist_ok=True)
CS='<style>%s body{margin:0;width:1200px;height:630px;background:linear-gradient(#0c1c3c66,#0c1c3cdd),var(--mn) 50%% 30%%/cover;display:grid;grid-template-columns:minmax(0,1fr) 330px;align-items:center;direction:rtl;padding:0 76px;box-sizing:border-box;gap:44px}h1{font:900 104px/1.02 "Frank Ruhl Libre";margin:16px 0 0;text-wrap:balance}h1.m{font-size:88px}h1.s{font-size:74px}p{font:500 40px/1.35 Rubik;margin:0;max-width:none;color:#e7dc7a}.w{width:320px;height:420px;border-radius:160px 160px 24px 24px;background:radial-gradient(80%% 60%% at 50%% 75%%,#fff6cf,#efdf86 60%%,#c9a94a);color:#2b2410;display:grid;place-content:center;text-align:center;font:700 44px/1.35 "Frank Ruhl Libre";padding:50px 26px 0;box-sizing:border-box}</style><body></body>'%c
L=[(x['id'],x['t'],'סיפור אחד. עשר דקות. ביחד.',x['ss'].replace('מסכת ','מסכת<br>').replace('מדרש ','מדרש<br>')) for x in SP.I]+[(i,n,'לומדים ביחד, כל אחד מהבית',k) for i,n,_,k in SP.BOOKS]+[('sipurim','סיפורי חז״ל','ארבעים סיפורים, כלשונם','גמרא<br>ומדרש'),('hatchala','אף פעם לא למדתי','מתחילים מסיפור אחד','לא עליך<br>המלאכה<br>לגמור')]
with sync_playwright() as p:
    g=p.chromium.launch().new_page(viewport={'width':1200,'height':630});g.set_content(CS);g.wait_for_timeout(400)
    for i,t,s,k in L:
        z='s' if len(t)>24 else 'm' if len(t)>16 else '';g.evaluate("([t,s,k,z])=>{document.body.innerHTML=`<div><p>${s}</p><h1 class='${z}'>${t}</h1></div><div class=w>${k}</div>`}",[t,s,k,z]);g.screenshot(path=f'img/og/{i}.jpg',type='jpeg',quality=78)
        if g.evaluate("document.querySelector('h1').getBoundingClientRect().height>470||document.documentElement.scrollHeight>630||document.querySelector('h1').scrollWidth>document.querySelector('h1').clientWidth"): print('big',i)
print(len(L),sum(os.path.getsize('img/og/'+f) for f in os.listdir('img/og'))//1024,'KB')
