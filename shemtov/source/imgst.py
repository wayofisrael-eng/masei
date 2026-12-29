# תמונות השיתוף של כל הדפים. וואטסאפ חותך את התמונה ומציג את האמצע שלה (לפעמים ריבוע), ולכן כל הטקסט יושב בריבוע האמצעי.
# אותיות על צילום הירח שלנו, בלי ציור. השמות ב-og2, כדי שאף שירות לא יציג תמונה ישנה מהזיכרון
from playwright.sync_api import sync_playwright
import re,os,shutil,pics as PC,scene as SCN,storypages as SP,nachpages as NP
c=re.search(r'<style>(.*?)</style>',open('out/index.html').read(),re.S)[1];shutil.rmtree('img/og2',ignore_errors=True);os.makedirs('img/og2')
CS='<style>%s body{margin:0;width:1200px;height:630px;background:linear-gradient(#0d1236,#2a2362 45%%,#7b3f73 78%%,#e58b5c);direction:rtl;overflow:hidden}.w{position:absolute;left:298px;top:20px;width:604px;height:640px;border-radius:290px 290px 0 0;background:radial-gradient(80%% 60%% at 50%% 72%%,#fff6cf,#f1e192 62%%,#d3b655);color:#132a55;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:76px 34px 40px;box-sizing:border-box;gap:18px;box-shadow:0 0 110px #e7dc7a44}h1{font:900 104px/.98 "Frank Ruhl Libre";margin:0;color:#132a55;text-wrap:balance;max-width:none}p{font:500 37px/1.3 Rubik;margin:0;max-width:none;color:#132a55;text-wrap:balance}.k{font:700 36px/1.2 "Frank Ruhl Libre";color:#5b4a12;max-width:330px}.b{font:700 36px/1.2 "Frank Ruhl Libre";color:#5b4a12}</style><body></body>'%c
# שם הקובץ, למעלה, כותרת, שורה
D={'chatuna':'חתונה','kelev':'כלב','mayim':'מים','nachash':'נחש','nefila':'נפילה','niftar':'מי שנפטר','redifa':'רדיפה','shinayim':'שיניים','teufa':'תעופה','tinok':'תינוק'}
L=[('home','טוב שם משמן טוב','שם טוב','לומדים ביחד, הפסוק של השם, ומה כתוב על החלום'),
('heder','וקנה לך חבר','בואו נלמד ביחד','כל אחד מהבית שלו. בלי הרשמה'),
('shem','מחפשים שם','הפסוק של השם שלכם','גימטריה ויום הולדת עברי'),
('bohrim','לבד או בזוג','בוחרים שם לתינוק','351 שמות, לכל אחד פסוק'),
('shemot','מהתנ״ך ומהיום','351 שמות','פסוק וגימטריה לכל שם'),
('mishpacha','לערב שבת','כל המשפחה בפסוק אחד','וברכת הילדים בשמות שלהם'),
('bracha','יום הולדת, חתונה, לידה','ברכה עם הפסוק של השם','מכינים ושולחים בוואטסאפ'),
('halom','מה חלמתם?','מה כתוב בגמרא על החלום','ופסוק טוב לבוקר'),
('azkara','לפי הלוח העברי','אזכרה ויום הולדת','עשר שנים קדימה, עם תזכורת ליומן'),
('hipus','כל התנ״ך וסיפורי חז״ל','איפה זה כתוב?','כותבים מילה, ורואים איפה היא'),
('odot','עמותת ידיעת דרך ישראל','אודות ״שם טוב״','פרטיות, נגישות ומקורות'),
('kohelet-sefer','דברי קהלת בן דוד','ספר קהלת','מנוקד, עם רש״י ומפרשים')]
L+=[('halom-'+k,'מה חלמתם?','חלום על '+v,'איזה פסוק טוב אומרים בבוקר') for k,v in D.items()]
L+=[(x['id'],x['ss'],x['t'],'סיפור אחד. עשר דקות. ביחד.') for x in SP.I]+[(x['id'],'רבי נחמן מברסלב',x['t'],'סיפור אחד. ביחד.') for x in NP.I]+[('madrich','מדריך קצר','איך לומדים עם חבר, מרחוק','פותחים, מזמינים, קובעים. בלי הרשמה.'),('sipurei-nachman','מנוקדים וכלשונם','סיפורי רבי נחמן','13 סיפורי מעשיות, ו-9 משלים')]+[(i,'לומדים ביחד',n,'כל אחד מהבית שלו') for i,n,_,k in SP.BOOKS]+[('sipurim','גמרא ומדרש','סיפורי חז״ל','ארבעים סיפורים, כלשונם'),('hatchala','לא עליך המלאכה לגמור','אף פעם לא למדתי','מתחילים מסיפור אחד')]
assert len({i for i,*_ in L})==len(L)
E='/usr/bin/google-chrome'
with sync_playwright() as p:
    g=p.chromium.launch(**({'executable_path':E} if os.path.exists(E) else {})).new_page(viewport={'width':1200,'height':630});g.set_content(CS);g.wait_for_timeout(400)
    for i,k,t,s in L:
        if i in ('home','heder','hatchala','madrich','parasha'):       # שני הבתים: התמונה הראשונה שאדם רואה בוואטסאפ
            g.evaluate("([h,t,s])=>{document.body.innerHTML=h;document.querySelector('h1').textContent=t;document.querySelector('p').textContent=s}",['<style>'+SCN.CSS+'.bx{position:absolute;inset:0;text-align:center}.bx .sc{position:absolute;width:640px;left:280px;bottom:-14px}.bx h1{position:relative;font-size:92px;color:#fff;margin:22px 0 0;text-shadow:0 5px 0 #0c0d28}.bx p{position:relative;color:#ffe9b0;font-size:32px;margin:2px 0 0}</style><div class="bx scn">'+SCN.far()+'<h1></h1><p></p>'+SCN.scene()+'</div>',t if len(t)<16 else 'לומדים ביחד','כל אחד מהבית שלו']);g.wait_for_timeout(1800);g.screenshot(path=f'img/og2/{i}.jpg',type='jpeg',quality=84);continue
        if PC.of(i):
            g.evaluate("([h,t,k])=>{document.body.innerHTML=h;document.querySelector('h1').textContent=t;document.querySelector('p').textContent=k;const x=document.querySelector('h1');let z=86;do{z-=2;x.style.fontSize=z+'px'}while(z>40&&x.scrollHeight>104)}",['<style>.bx{position:absolute;inset:0;text-align:center}.bx .pic{position:absolute;width:800px;left:200px;bottom:34px;border-radius:34px;border:7px solid #fbe9b5}.bx h1{position:relative;color:#fff;margin:16px auto 0;width:610px;height:100px;display:grid;place-content:center;line-height:1;text-shadow:0 4px 0 #0c0d28}.bx p{position:absolute;bottom:48px;left:420px;width:360px;color:#fff;background:#11122fdd;border-radius:14px;font-size:27px;padding:6px 0}</style><div class="bx"><h1></h1>'+PC.of(i)[0]+'<p></p></div>',t,'לומדים ביחד, בעשר דקות']);g.wait_for_timeout(60);g.screenshot(path=f'img/og2/{i}.jpg',type='jpeg',quality=84);continue
        g.evaluate("([k,t,s])=>{document.body.innerHTML=`<div class=w><div class=k>${k}</div><h1>${t}</h1><p>${s}</p><div class=b>${t=='שם טוב'?'':'שם טוב'}</div></div>`;const h=document.querySelector('h1');let z=150;const over=()=>{const H=[...document.querySelectorAll('.w>*')].reduce((a,e)=>a+e.offsetHeight,0);return H>450||h.scrollWidth>h.clientWidth+1||h.getBoundingClientRect().width>540};do{z-=4;h.style.fontSize=z+'px'}while(z>56&&over())}",[k,t,s]);g.screenshot(path=f'img/og2/{i}.jpg',type='jpeg',quality=80)
        if g.evaluate("(()=>{const h=document.querySelector('h1'),r=document.querySelector('.b').getBoundingClientRect();return h.scrollWidth>h.clientWidth+1||r.bottom>626||parseFloat(h.style.fontSize)<62})()"): print('big',i)
print(len(L),sum(os.path.getsize('img/og2/'+f) for f in os.listdir('img/og2'))//1024,'KB')
