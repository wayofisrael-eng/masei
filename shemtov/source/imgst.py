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
('seder-azkara','מה קוראים, ומי קורא','אזכרה, שלב אחרי שלב','לפי השם, עם חלק לכל אחד במשפחה'),
('hipus','כל התנ״ך וסיפורי חז״ל','איפה זה כתוב?','כותבים מילה, ורואים איפה היא'),
('odot','עמותת ידיעת דרך ישראל','אודות ״שם טוב״','פרטיות, נגישות ומקורות'),
('kohelet-sefer','דברי קהלת בן דוד','ספר קהלת','מנוקד, עם רש״י ומפרשים')]
L+=[('halom-'+k,'מה חלמתם?','חלום על '+v,'איזה פסוק טוב אומרים בבוקר') for k,v in D.items()]
L+=[(x['id'],x['ss'],x['t'],'סיפור אחד. עשר דקות. ביחד.') for x in SP.I]+[(x['id'],'רבי נחמן מברסלב',x['t'],'סיפור אחד. ביחד.') for x in NP.I]+[('madrich','מדריך קצר','איך לומדים עם חבר, מרחוק','פותחים, מזמינים, קובעים. בלי הרשמה.'),('sipurei-nachman','מנוקדים וכלשונם','סיפורי רבי נחמן','13 סיפורי מעשיות, ו-9 משלים')]+[(i,'לומדים ביחד',n,'כל אחד מהבית שלו') for i,n,_,k in SP.BOOKS]+[('sipurim','גמרא ומדרש','סיפורי חז״ל','ארבעים סיפורים, כלשונם'),('hatchala','לא עליך המלאכה לגמור','אף פעם לא למדתי','מתחילים מסיפור אחד')]
import base64
INL=lambda h:re.sub(r'/ph1/([\w.-]+)',lambda m:'data:image/'+('webp' if m[1].endswith('webp') else 'jpeg')+';base64,'+base64.b64encode(open('img/ph/'+m[1],'rb').read()).decode(),h)
assert len({i for i,*_ in L})==len(L)
E='/usr/bin/google-chrome'
with sync_playwright() as p:
    g=p.chromium.launch(**({'executable_path':E} if os.path.exists(E) else {})).new_page(viewport={'width':1200,'height':630});g.set_content(CS);g.wait_for_timeout(400)
    for i,k,t,s in L:
        if i in ('home','heder','hatchala','madrich','parasha'):       # שני הבתים: התמונה הראשונה שאדם רואה בוואטסאפ
            g.evaluate("([h,t,s])=>{document.body.innerHTML=h;document.querySelector('h1').textContent=t;document.querySelector('p').textContent=s}",[INL('<style>'+SCN.CSS+'.bx{position:absolute;inset:0;text-align:center}.bx .sc{position:absolute;width:640px;left:280px;bottom:-14px}.bx h1{position:relative;font-size:92px;color:#fff;margin:22px 0 0;text-shadow:0 5px 0 #0c0d28}.bx p{position:relative;color:#ffe9b0;font-size:32px;margin:2px 0 0}</style><div class="bx scn">'+SCN.far()+'<h1></h1><p></p>'+SCN.scene()+'</div>'),t if len(t)<16 else 'לומדים ביחד','כל אחד מהבית שלו']);g.wait_for_timeout(1800);g.screenshot(path=f'img/og2/{i}.jpg',type='jpeg',quality=84);continue
        TP={'sipurim':'t-stories','sipurei-nachman':'t-nachman','shem':'t-shem','bohrim':'t-bohrim','shemot':'t-bohrim','mishpacha':'t-family','bracha':'t-bracha','halom':'t-dream','azkara':'t-azkara','seder-azkara':'t-azkara','kohelet-sefer':'t-kohelet','kohelet':'t-kohelet','hipus':'t-stories','odot':'t-odot','avot':'t-stories','tehilim':'t-dream','mishlei':'t-bracha','midrash':'chamor','nachman':'t-nachman','musar':'dama'};ph=i if PC.of(i) else 'd-'+i[6:] if i.startswith('halom-') else TP.get(i)
        if ph:
            g.evaluate("([h,t,k,b])=>{document.body.innerHTML=h;document.querySelector('h1').textContent=t;document.querySelector('.k').textContent=k;document.querySelector('p').textContent=b;const x=document.querySelector('h1');let z=112;do{z-=2;x.style.fontSize=z+'px'}while(z>44&&(x.scrollHeight>z*2.2||x.scrollWidth>x.clientWidth+1))}",[INL('<style>.bx{position:absolute;inset:0;background:#0e0e2a}.bx .pic{position:absolute;inset:0;width:1200px;height:675px;object-fit:cover}.bx::after{content:"";position:absolute;inset:0;background:linear-gradient(#0e0e2a00 20%,#0e0e2ae8 78%)}.tt{position:absolute;z-index:2;left:300px;width:600px;bottom:42px;text-align:center}.tt h1{color:#fff;margin:0;line-height:1.02;text-wrap:balance;max-width:none;text-shadow:0 3px 22px #000}.tt p{color:#fff;font-size:29px;margin:12px 0 0}.tt .k{color:#ffd98a;font:500 27px Rubik;margin-bottom:8px;max-width:none}</style><div class="bx">'+PC.im(ph)+'<div class="tt"><div class="k"></div><h1></h1><p></p></div></div>'),t,k,s]);g.wait_for_function("[...document.images].every(x=>x.complete&&x.naturalWidth)");g.wait_for_timeout(40);g.screenshot(path=f'img/og2/{i}.jpg',type='jpeg',quality=82);continue
        g.evaluate("([k,t,s])=>{document.body.innerHTML=`<div class=w><div class=k>${k}</div><h1>${t}</h1><p>${s}</p><div class=b>${t=='שם טוב'?'':'שם טוב'}</div></div>`;const h=document.querySelector('h1');let z=150;const over=()=>{const H=[...document.querySelectorAll('.w>*')].reduce((a,e)=>a+e.offsetHeight,0);return H>450||h.scrollWidth>h.clientWidth+1||h.getBoundingClientRect().width>540};do{z-=4;h.style.fontSize=z+'px'}while(z>56&&over())}",[k,t,s]);g.screenshot(path=f'img/og2/{i}.jpg',type='jpeg',quality=80)
        if g.evaluate("(()=>{const h=document.querySelector('h1'),r=document.querySelector('.b').getBoundingClientRect();return h.scrollWidth>h.clientWidth+1||r.bottom>626||parseFloat(h.style.fontSize)<62})()"): print('big',i)
print(len(L),sum(os.path.getsize('img/og2/'+f) for f in os.listdir('img/og2'))//1024,'KB')
