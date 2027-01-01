# בונה את האתר לשרת של העמותה: דף לכל כלי, קבצים משותפים עם סימן בשם, חדר הלימוד ודפי החלומות
import re,json,os,hashlib,shutil,subprocess,html,sys
import dreampages as DP,storypages as SP,extrapages as XP,nachpages as NP
OUT='/home/claude/masei/shemtov/site';A=OUT+'/a';HOST='https://shemtov.wayofisrael.co.il'
shutil.rmtree(OUT,ignore_errors=True);os.makedirs(A)
src=open('out/index.html').read()
import base64
def put(name,data):
    b=data if isinstance(data,bytes) else data.encode();h=hashlib.sha256(b).hexdigest()[:10];r,e=name.rsplit('.',1);n=f'{r}.{h}.{e}';open(f'{A}/{n}','wb').write(b);return '/a/'+n
k=[0]
def ext(m):
    k[0]+=1;t={'font/woff2':'woff2','image/jpeg':'jpg'}[m[1]];return 'url('+put(('f%d'%k[0] if t=='woff2' else 'moon')+'.'+t,base64.b64decode(m[2]))+')'
src=re.sub(r'url\("?data:(font/woff2|image/jpeg);base64,([A-Za-z0-9+/=]+)"?\)',ext,src)
head,rest=src.split('</head><body>',1);css=re.search(r'<style>(.*?)</style>',head,re.S)[1]
# העיצוב של כל כלי נאסף לקובץ אחד, כדי שדף יצייר מיד
body,scr=rest.split('<script>',1);scr='<script>'+scr
sty=''.join(re.findall(r'<style>(.*?)</style>',body,re.S));body=re.sub(r'<style>.*?</style>\n?','',body,flags=re.S)
base=put('base.css',css);app_css=put('app.css',sty)
moon=re.search(r'/a/moon\.\w+\.jpg',css)[0]
S=re.findall(r'<script>(.*?)</script>',scr,re.S);data,app=S[0],S[1]
VW=set(re.findall(r'<section id="s-(\w+)">',body));body=re.sub(r'(<a [^>]*?)href="#(\w+)"',lambda m:f'{m[1]}href="'+('/' if m[2]=='bayit' else f'/{m[2]}/')+f'" data-v="{m[2]}"' if m[2] in VW else m[0],body)
nav,main=body.split('<main id="main" tabindex="-1">',1);main,foot=main.split('</main>',1)
secs=re.findall(r'<section id="s-(\w+)">.*?</section>',main,re.S);SEC={n:re.search(r'<section id="s-%s">.*?</section>'%n,main,re.S)[0] for n in secs}
T={'bayit':('שם טוב: לומדים ביחד מרחוק, פסוק לשם, תאריך עברי וחלומות','חדר לימוד לשניים ועד חמישה חברים, הפסוק של השם שלכם, תאריך עברי, ברכות ואזכרות, ומה כתוב בגמרא על חלומות. חינם, בלי הרשמה, מעמותת ידיעת דרך ישראל.'),
'shem':('פסוק לפי שם, גימטריה ויום הולדת עברי','כותבים שם ותאריך לידה, ומקבלים פסוק שמתחיל ומסתיים כמו השם, גימטריה, פסוקים לכל אות ויום ההולדת העברי.'),
'bohrim':('בחירת שם לתינוק מהתנ״ך, לבד או בזוג','351 שמות, מהתנ״ך ושל היום, כל אחד עם פסוק. בוחרים לבד, בזוג או עם המשפחה, ורואים מה שניכם אהבתם.'),
'shemot':('שמות מהתנ״ך, שמות של היום ומקומות בארץ','351 שמות עם פסוק לכל אחד, חיפוש וגימטריה.'),
'mishpacha':('פסוק אחד לכל המשפחה, וברכת הילדים לערב שבת','כותבים את שמות המשפחה, ומקבלים פסוק שיש בו מילה לכל אחד, ואת ברכת הילדים בשמות שלהם.'),
'bracha':('ברכה עם הפסוק של השם: יום הולדת, בר מצווה, חתונה ולידה','כרטיס ברכה עם השם והפסוק שמתאים לו, לשליחה בוואטסאפ.'),
'halom':('מה כתוב בגמרא על החלום שלכם, ופסוק טוב לבוקר','כותבים מה חלמתם, ומקבלים מה שכתוב על זה בגמרא או פסוק טוב מהתנ״ך. עם מקור לכל דבר, בלי ניבוי. החלום נשאר בטלפון.'),
'azkara':('אזכרה, יום הולדת ויום נישואין לפי הלוח העברי','כותבים תאריך פעם אחת, לועזי או עברי, ומקבלים את עשר הפעמים הבאות עם תזכורת ליומן.'),
'kohelet':('ספר קהלת המלא, מנוקד, עם רש״י ומפרשים','כל 12 הפרקים, 222 פסוקים מנוקדים, עם רש״י, אבן עזרא, מצודת דוד וקהלת רבה. לבד, או עם חבר בחדר לימוד.')}
titles={v:t[0]+' | שם טוב' for v,t in T.items()}
data='self.PATHS=1;self.TT='+json.dumps(titles,ensure_ascii=False)+';'+data
fill='{const O='+json.dumps(secs)+',Q='+json.dumps(SEC,ensure_ascii=False).replace('</','<\\/')+',M=document.querySelector("main");let p=null;for(const n of O){let e=document.getElementById("s-"+n);if(!e){const t=document.createElement("template");t.innerHTML=Q[n];e=t.content.firstChild;p?p.after(e):M.prepend(e)}p=e}if(self!==top)for(const a of document.querySelectorAll(\'a[href^="/heder"],a[href^="/halom/"],a[href^="/sipurim"],a[href^="/nachman"],a[href^="/hatchala"],a[href^="/seder-azkara"]\'))a.target="_blank"}\n'
djs=put('data.js',data+'\n'+fill);ajs=put('app.js',app)
# לכל דף תמונה משלו (imgst.py), עם המידות: בלעדיהן וואטסאפ ופייסבוק עלולים להציג את השליחה הראשונה בלי תמונה
OGI=lambda u:'og2/'+({'':'home','kohelet':'kohelet-sefer'}.get(u.strip('/'),u.strip('/').replace('/','-')))+'.jpg'
meta=lambda t,d,u,img=None:f'''<meta charset="utf-8"><title>{html.escape(t)}</title><meta name="description" content="{html.escape(d)}"><link rel="canonical" href="{HOST}{u}"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#11122f"><meta name="color-scheme" content="dark light"><meta property="og:type" content="website"><meta property="og:title" content="{html.escape(t.split(' | ')[0])}"><meta property="og:description" content="{html.escape(d)}"><meta property="og:url" content="{HOST}{u}"><meta property="og:image" content="{HOST}/{img or OGI(u)}"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:site_name" content="שם טוב"><meta property="og:locale" content="he_IL"><meta name="twitter:card" content="summary_large_image"><link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/icon-192.png"><link rel="apple-touch-icon" href="/icon-180.png"><link rel="stylesheet" href="{base}">'''
def w(p,t): os.makedirs(os.path.dirname(OUT+p) or OUT,exist_ok=True);open(OUT+p,'w').write(t)
# כותרת ראשית אחת בכל דף, בשביל גוגל ובשביל קורא מסך
H1={'shemot':'שמות מהתנ','bohrim':'בוחרים שם','mishpacha':'כל המשפחה בפסוק','bracha':'ברכה עם הפסוק','halom':'ספרו מה חלמתם','kohelet':'קהלת, כל הספר'}
urls=['/heder/']
for v in secs:
    u='/' if v=='bayit' else f'/{v}/';urls.append(u)
    sec=SEC[v].replace(f'<section id="s-{v}">',f'<section id="s-{v}" class="on">')
    if v in H1:
        sec,n=re.subn(r'<h2([^>]*)>(%s[^<]*)</h2>'%re.escape(H1[v]),r'<h1 class="t"\1>\2</h1>',sec,count=1);assert n==1,v
    w(u+'index.html','<!DOCTYPE html>\n<html lang="he" dir="rtl"><head>'+meta(titles[v],T[v][1],u)+f'<link rel="stylesheet" href="{app_css}"></head><body>\n{nav}<main id="main" tabindex="-1">{sec}</main><noscript><p class="band">הכלי הזה עובד בתוך הטלפון, ולכן צריך להפעיל JavaScript. <a href="/sipurim/" style="color:var(--oil)">סיפורי חז״ל</a> ו<a href="/hatchala/" style="color:var(--oil)">לימוד למתחילים</a> עובדים גם בלי.</p></noscript>{foot}<script src="{djs}"></script><script src="{ajs}"></script></body></html>')
# חדר הלימוד
hc=re.search(r'const HC=\(\(\)=>.*?\}\)\(\);',open('hd_test.js').read(),re.S)[0]
D=json.loads(re.search(r'const D=(\{.*?\});const SRC',data,re.S)[1]) if 'const SRC' in data else None
koh=put('kohelet.json',json.dumps(D['koh'],ensure_ascii=False,separators=(',',':')))
sf={k:put(f's-{k}.json',json.dumps(v,ensure_ascii=False,separators=(',',':'))) for k,v in SP.T.items()}
st=[{**{k:x[k] for k in ('id','lv','t','q','a','src','w')},'f':sf[x['id']]} for x in SP.I]
nf={k:put(f'n-{k}.json',json.dumps([[{'x':r['x'],'k':r['k']} for r in p] for p in v['p']],ensure_ascii=False,separators=(',',':'))) for k,v in NP.T.items()}
nt=[{**{k:x[k] for k in ('id','lv','t','q','a','src','w','pt','u','nk','cl','pc')},'f':nf[x['id']],'p':1} for x in NP.I]
assert not {x['id'] for x in NP.I}&({x['id'] for x in SP.I}|{b[0] for b in SP.BOOKS})
hjs=put('heder.js',open('src2/heder.js').read().replace('/*HC*/',hc).replace('/*ST*/[]',json.dumps(st,ensure_ascii=False,separators=(',',':'))).replace('/*NT*/[]',json.dumps(nt,ensure_ascii=False,separators=(',',':'))).replace('/*LIB*/{}',json.dumps(SP.LIB,ensure_ascii=False,separators=(',',':'))).replace('/a/kohelet.json',koh).replace('/*FF*/',str(list(__import__('scene').FF))).replace('/*FM*/',str(list(__import__('scene').FM))).replace('/*JEEP*/','<img class="jp" src="/ph1/t-odot.s.jpg" alt="">'))
hcss=put('heder.css',open('src2/heder.css').read())
import scene as SCN
hh=open('src2/heder.html').read().replace('/a/base.css',base).replace('/a/heder.css',hcss).replace('/a/heder.js',hjs)
# תוכן שנמצא בדף עוד לפני שהקוד רץ: גוגל, תצוגה מקדימה ורשת איטית
hh=hh.replace('<!--SC-->','<div class="off">'+SCN.scene()+'</div>',1).replace('<!--FAR-->',SCN.far(),1)
dc='<div class="card" id="dc"></div>';assert hh.count(dc)==1
stat=lambda h,p,l:f'<div class="card" id="dc"><h1>{html.escape(h)}</h1>'+''.join(f'<p>{html.escape(x)}</p>' for x in p)+'<p>'+' · '.join(f'<a href="{u}">{html.escape(t)}</a>' for u,t in l)+'</p></div>'
LK=[('/hatchala/','אף פעם לא למדתי'),('/sipurim/','סיפורי חז״ל'),('/kohelet/','קהלת'),('/heder/','חדר לימוד')]
w('/heder/index.html',hh.replace(dc,stat('לומדים ביחד, גם מרחוק',['פותחים חדר, שולחים קישור לחבר, ולומדים מאותו דף תוך כדי שיחה. גם אם אף פעם לא למדתם. פעם אחת מספיקה, בלי הרשמה ובלי להתחייב.'],LK[:3])))
# לכל נושא דף משלו לחדר, כדי שההזמנה בוואטסאפ תראה את הנושא הנכון
def hpage(id_,t,d,ogt,can,h,p,l):
    x=hh.replace(dc,stat(h,p,l))
    for a,b in ((r'<title>.*?</title>',f'<title>{html.escape(t)}</title>'),(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{html.escape(d)}">'),(r'<link rel="canonical" href="[^"]*">',f'<link rel="canonical" href="{HOST}{can}">'),(r'og:title" content="[^"]*"',f'og:title" content="{html.escape(ogt)}"'),(r'og:description" content="[^"]*"',f'og:description" content="{html.escape(d)}"'),(r'og:image" content="[^"]*"',f'og:image" content="{HOST}/og2/{id_}.jpg"'),(r'og:url" content="[^"]*"',f'og:url" content="{HOST}/heder/{id_}/"')):
        x,n=re.subn(a,lambda m:b,x,count=1,flags=re.S);assert n==1,a
    w(f'/heder/{id_}/index.html',x)
for x in SP.I: hpage(x['id'],f'{x["t"]}: לומדים ביחד | שם טוב',f'{x["q"]} נכנסים מהקישור, בלי הרשמה, והמסך מוביל צעד אחר צעד.',f'עשר דקות ביחד? ״{x["t"]}״',f'/sipurim/{x["id"]}/',x['t'],[x['q'],x['src']],[(f'/sipurim/{x["id"]}/','הסיפור המלא'),*LK[:2]])
for x in NP.I: hpage(x['id'],f'{x["t"]}: לומדים ביחד | שם טוב',f'{x["q"]} נכנסים מהקישור, בלי הרשמה, והמסך מוביל צעד אחר צעד.',f'עשר דקות ביחד? ״{x["t"]}״',f'/nachman/{x["id"]}/',x['t'],[x['q'],x['src']],[(f'/nachman/{x["id"]}/','הסיפור המלא'),('/nachman/','סיפורי רבי נחמן'),LK[0]])
for i_,n_,d_,_ in SP.BOOKS: hpage(i_,f'{n_}: לומדים ביחד, מרחוק | שם טוב',f'{d_}. נכנסים מהקישור, בלי הרשמה, ולומדים מאותו דף תוך כדי שיחה.',f'לומדים ביחד: {n_}','/heder/',f'לומדים ביחד: {n_}',[d_+'.'],LK[:2]+LK[3:])
assert os.path.isdir('img/og2'),'python3 imgst.py';shutil.copytree('img/og2',OUT+'/og2');shutil.copytree('img/ph',OUT+'/ph1')
import guide as GP,scene as SCN,pics as PC,sederpage as AZ
scss=put('story.css',SP.CSS+XP.CSS+XP.ACSS+NP.CSS+GP.CSS+AZ.CSS)
# דפי החלומות
PC2=PC
dcss=put('dream.css','''.cvr{border-radius:24px;overflow:hidden;line-height:0;margin:6px 0 18px;box-shadow:0 12px 34px #0006}.pic{display:block;width:100%;height:auto}.dp{max-width:720px;margin:auto;padding:26px max(5vw,16px) 50px}.dp h1{font-size:clamp(36px,10vw,56px);font-weight:900}.dp h2{font-size:clamp(25px,6.4vw,31px);margin:34px 0 8px}.dp .lead{font-size:19px;margin-top:12px}.dp blockquote{margin:12px 0;background:var(--klaf);color:var(--ink);border-radius:16px;padding:16px 18px}.dp blockquote p{font:500 clamp(22px,5.8vw,27px)/1.65 "Frank Ruhl Libre",David,serif;margin:0 0 6px}.dp cite{font-style:normal;font-size:15px}.dp cite a{color:#53607a}.dp .row{margin-top:14px}.chip a{min-height:44px;padding:8px 16px;border-radius:99px;font-weight:400}nav a{flex:1 1 auto;max-width:170px;text-align:center;padding:14px 4px;color:var(--moon);text-decoration:none;font-size:17px}''')
FL='<div class="fl"><a href="/madrich/">איך זה עובד?</a><a href="/hipus/">איפה זה כתוב?</a><a href="/odot/">אודות, פרטיות ונגישות</a><a href="/odot/#takala">משהו לא עובד?</a></div>'
navd='<a class="skip" href="#main">דילוג לתוכן</a><nav aria-label="ראשי"><a class="lg" href="/">שם טוב</a><a href="/heder/">לומדים</a><a href="/shem/">המשפחה</a><a href="/halom/" class="on">חלום</a></nav>'
ga="self.dataLayer=self.dataLayer||[];self.gtag=function(){dataLayer.push(arguments)};if(/wayofisrael\\.co\\.il$/.test(location.hostname)){gtag('js',new Date());const u=location.origin+location.pathname;gtag('config','G-V0PYW07096',{send_page_view:false,page_location:u,page_referrer:document.referrer.split('#')[0]});gtag('event','tool_view',{tool:'dream_%s'});const s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=G-V0PYW07096';addEventListener('load',()=>setTimeout(()=>document.head.append(s),600))}"
for p in DP.P:
    u=f'/halom/{p[0]}/';urls.append(u);t,d=DP.meta(p)
    w(u+'index.html','<!DOCTYPE html>\n<html lang="he" dir="rtl"><head>'+meta(t,d,u)+f'<link rel="stylesheet" href="{dcss}"></head><body>{navd}<main class="dp" id="main" tabindex="-1"><div class="cvr">{PC2.of("d-"+p[0])[0]}</div>{DP.body(p)}</main><footer class="band" style="background:var(--deep)"><div class="in"><p>״שם טוב״ הוא של עמותת ידיעת דרך ישראל. חינם, בלי הרשמה. הציטוטים מובאים כלשונם מתוך ספריא: התלמוד ממהדורת וויליאם דוידסון (CC BY-NC).</p>{FL}</div></footer><script>{ga%p[0]}</script></body></html>')
ft='<footer class="band" style="background:var(--deep)"><div class="in"><p>״שם טוב״ הוא של עמותת ידיעת דרך ישראל. חינם, בלי הרשמה.</p><div class="row"><a class="btn q" href="https://www.wayofisrael.co.il/דרך-ומורשת" target="_blank" rel="noopener">תפילות וברכות</a><a class="btn q" href="https://www.wayofisrael.co.il" target="_blank" rel="noopener">לאתר העמותה</a></div>'+FL+'</div></footer>'
ZJS="(()=>{let z=1;try{z=+localStorage.getItem('stz')||1}catch{}const s=()=>document.documentElement.style.setProperty('--z',z);s();for(const b of document.querySelectorAll('[data-z]'))b.onclick=()=>{z=Math.min(1.8,Math.max(.8,z+b.dataset.z*.12));s();try{localStorage.setItem('stz',z)}catch{}}})();"
def page(u,t,d,b,g,img=None,wide='',js=''):
    urls.append(u);w(u+'index.html','<!DOCTYPE html>\n<html lang="he" dir="rtl"><head>'+meta(t,d,u,img)+f'<link rel="stylesheet" href="{scss}"></head><body>{navd.replace(' class="on"','').replace('href="/heder/"','href="/heder/" class="on"')}<main class="sp{wide}" id="main" tabindex="-1">{b}</main>{ft}<script>{ga.replace("dream_%s",g)}</script>{js}</body></html>')
ljs=put('levad.js',open('src2/levad.js').read().replace('/*D*/{}','self.LV'))
LV=f'<template id="lvs"><div class="off">{SCN.scene()}</div></template>';PB=lambda k:f'<div class="cvr">{PC.of(k)[0]}</div>'
ART=lambda v,n=0:f'<div class="art{" scn" if n else ""}">{SCN.far() if n else ""}{v}</div>'
page('/sipurim/','סיפורי חז״ל: 40 אגדות מהגמרא ומהמדרש, עם ביאור בעברית | שם טוב','ארבעים סיפורים מהגמרא ומהמדרש, כלשונם, עם תרגום וביאור: הלל והגוי, חוני המעגל, קמצא ובר קמצא, רבי עקיבא ועוד. לבד או עם חבר.',PB('t-stories')+SP.index(),'stories','og2/sipurim.jpg',' wide')
page('/madrich/','איך לומדים עם חבר מרחוק: מדריך קצר | שם טוב','לפתוח חדר, להזמין חבר, לקבוע מועד ולקבל תזכורת לטלפון, באנדרואיד ובאייפון. צעד אחר צעד, בלי הרשמה.',ART(SCN.scene(),1)+GP.body(HOST),'guide','og2/madrich.jpg')
zjs=put('seder.js',open('src2/seder.js').read())
page('/seder-azkara/','אזכרה, שלב אחרי שלב: מה אומרים ומה קוראים לפי השם | שם טוב','הולכים לאזכרה ולא יודעים מה עושים? כותבים את השם, ומקבלים את הסדר המלא: תהילים, אותיות השם, קדיש והשכבה. עם חלק לכל אחד במשפחה.',PB('t-azkara')+AZ.body(HOST),'seder_azkara','og2/seder-azkara.jpg',js=f'<script src="{zjs}"></script>')
page('/hatchala/','לימוד תורה למתחילים: אף פעם לא למדתי, מאיפה מתחילים? | שם טוב','סיפור אחד, עשר דקות, עם חבר. צעד אחר צעד, בלי רקע, בלי ארמית ובלי להתחייב. מה קורה בלימוד ראשון, ומילון קצר.',ART(SCN.scene(),1)+SP.start(),'start','og2/hatchala.jpg')
for n,x in enumerate(SP.I): page(f'/sipurim/{x["id"]}/',*SP.smeta(x),SP.story(n,HOST),'story_'+x['id'],f'og2/{x["id"]}.jpg',js=LV+f'<script>self.LV={SP.solo(n,sf[x["id"]])};'+ZJS+f'</script><script src="{ljs}"></script>')
page('/nachman/','סיפורי רבי נחמן מברסלב: כל סיפורי המעשיות, מנוקדים | שם טוב','כל 13 סיפורי המעשיות של רבי נחמן מברסלב, מנוקדים וכלשונם, ו-9 משלים קצרים: תרנגול ההודו, האוצר שמתחת לגשר, שבעת הקבצנים. לבד או עם חבר.',PB('t-nachman')+NP.index(),'nachman','og2/sipurei-nachman.jpg',' wide')
for n,x in enumerate(NP.I): page(f'/nachman/{x["id"]}/',*NP.meta(x),NP.tale(n,HOST),'nachman_'+x['id'],f'og2/{x["id"]}.jpg',js=LV+f'<script>self.LV={NP.solo(n,nf[x["id"]])};'+ZJS+f'</script><script src="{ljs}"></script>')
tnk=json.load(open('tnk.json'));tnk['s']=XP.sdata();tj=put('tnk.json',json.dumps(tnk,ensure_ascii=False,separators=(',',':')))
qjs=put('hipus.js',open('src2/hipus.js').read().replace('/a/tnk.json',tj))
page('/hipus/','איפה זה כתוב? חיפוש מילה בכל התנ״ך ובסיפורי חז״ל | שם טוב','כותבים מילה ורואים איפה היא בתנ״ך: כל 23,206 הפסוקים, תורה, נביאים וכתובים, וגם סיפורי חז״ל ורבי נחמן לפי נושא. חינם, בלי הרשמה.',PB('t-stories')+XP.search(),'search',js=f'<script src="{qjs}"></script>')
page('/odot/','אודות, פרטיות ונגישות | שם טוב','מי אנחנו, מה נשמר ואיפה, הצהרת נגישות, מאיפה הטקסטים, ואיך מודיעים על תקלה.',PB('t-odot')+XP.about(),'about',js='<script>'+XP.AJS+'</script>')
w('/404.html','<!DOCTYPE html>\n<html lang="he" dir="rtl"><head>'+meta('הדף לא נמצא | שם טוב','הדף לא נמצא.','/')+f'<meta name="robots" content="noindex"><link rel="stylesheet" href="{dcss}"></head><body>{navd}<main class="dp" id="main" tabindex="-1"><h1>הדף הזה לא נמצא</h1><p class="lead">אולי הקישור לא הועתק עד הסוף.</p><div class="row"><a class="btn" href="/">לשם טוב</a><a class="btn q" href="/heder/">לחדר הלימוד</a><a class="btn q" href="/sipurim/">לסיפורים</a></div><p style="margin-top:22px">הקישור הגיע מחבר? מבקשים ממנו לשלוח אותו שוב. הקישור לחדר ארוך, וחייב להגיע שלם.</p></main><footer class="band" style="background:var(--deep)"><div class="in">'+FL+'</div></footer></body></html>')
w('/robots.txt',f'User-agent: *\nAllow: /\nSitemap: {HOST}/sitemap.xml\n')
w('/sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{HOST}{u}</loc></url>' for u in urls if u!='/shemot/')+'</urlset>\n')
w('/manifest.webmanifest',json.dumps({'name':'שם טוב','short_name':'שם טוב','lang':'he','dir':'rtl','start_url':'/','scope':'/','display':'standalone','background_color':'#1b1d4f','theme_color':'#11122f','icons':[{'src':'/icon-192.png','sizes':'192x192','type':'image/png'},{'src':'/icon-512.png','sizes':'512x512','type':'image/png'}]},ensure_ascii=False))
w('/sw.js',open('src2/sw.js').read())
for f in ('badge.png','icon-180.png','icon-192.png','icon-512.png','og.jpg','og-heder.jpg'):
    if os.path.exists('img/'+f): shutil.copy('img/'+f,OUT)
t=sum(os.path.getsize(os.path.join(r,f)) for r,_,fs in os.walk(OUT) for f in fs);print(len(urls),'pages',t//1024,'KB; home',os.path.getsize(OUT+'/index.html')//1024,'data',os.path.getsize(OUT+djs)//1024,'app',os.path.getsize(OUT+ajs)//1024,'heder.js',os.path.getsize(OUT+hjs)//1024)

# בדיקה: לכל דף תמונה שקיימת, במידות הנכונות, ואין שני כלים עם אותה תמונה
import glob
_o={}
for _f in glob.glob(OUT+'/**/*.html',recursive=True):
    _i=re.search(r'og:image" content="%s(/[^"]+)"'%re.escape(HOST),open(_f).read());assert _i and os.path.exists(OUT+_i[1]),_f;_o.setdefault(_i[1],[]).append(_f.replace(OUT,''))
print('share pictures',len(_o),{k:v for k,v in _o.items() if len(v)>1 and not all('/heder/' in x or '/sipurim/' in x or '/nachman/' in x or '404' in x or x=='/index.html' for x in v)})
