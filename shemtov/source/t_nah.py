# רבי נחמן: הנוסח בדפים ובחדר מול המקור, החדר, הבחירה, ספרי המוסר
import srv,json,re,sys,html
sys.path.insert(0,'nah')
from playwright.sync_api import sync_playwright
import shorts,glob
from t_eye import JS
U='http://localhost:8131';bad=[];eye={}
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
NK=re.compile('[\u0591-\u05bd\u05bf-\u05c7]');W=lambda s:re.sub('[^א-ת]+',' ',re.sub('["\'׳״]','',NK.sub('',s).replace('־',' ').replace('-',' '))).split()
J=json.load(open('nachman.json'));V=json.load(open('nah/voc.json'))
import nachman as M
def orig(i):
    if i in M.VI: return V[2*M.VI[i]-1][1]
    return re.sub(r'\{\{ב\|(.*?)\|(.*?)\}\}',r'\1',shorts.X[i])
FX={'פאטשיילעא':'פאטשיילע','הפאטרעטיג':'הפאטרעט','ספרד':'ספר','כז':None,'המינסטר':'המיניסטר','פעת':'פעם','הברגיר':'הבערגיר'}
tot=0
for x in J['i']:
    i=x['id'];h=open(f'../masei/shemtov/site/nachman/{i}/index.html').read();m=h[h.index('<div class="txt">'):h.index('<div class="ask">')]
    m=re.sub(r'<div class="hd">.*?</div></div>','',m);m=re.sub(r'<h2 id.*?</h2>|<p class="ln">.*?</p>|<summary>.*?</summary>|<span class="h">.*?</span>','',m);got=W(html.unescape(re.sub('<[^>]+>',' ',m)))
    src=[FX.get(w,w) if (i,w) not in (('kabtzanim','x'),) else w for w in W(orig(i))]
    if i!='soharim': src=[a if b is None or not(a=='ספר' and b=='ספרד') else b for a,b in zip([FX.get(w,w) for w in W(orig(i))],W(orig(i)))]
    src=[w for w in src if w];tot+=len(got);d=[(a,b) for a,b in zip(src,got) if a!=b];ok('text '+i,len(src)==len(got) and not d,(len(src),len(got),d[:3]))
    f=json.load(open(glob.glob(f'../masei/shemtov/site/a/n-{i}.*.json')[0]));r=W(' '.join(c for p in f for q in p for c,k in q['x'] if not k));ok('room '+i,r==got[:len(r)] and len(f)==len(x['w']),i)
print('words',tot)
def mock(r):
    u=r.request.url
    if '%25' in u: return r.fulfill(status=404,json={},headers={'access-control-allow-origin':'*'})
    ref=u.split('/texts/')[1].split('?')[0];r.fulfill(json={'versions':[{'versionTitle':'x','versionTitleInHebrew':'מהדורה','license':'Public Domain','text':['טקסט '+ref+'. ']*6}]},headers={'access-control-allow-origin':'*'})
srv.start(8131)
with sync_playwright() as p:
    br=p.chromium.launch();errs=[]
    def phone(w=390,h=844):
        c=br.new_context(viewport={'width':w,'height':h},has_touch=True);g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.route('https://www.sefaria.org.il/**',mock);g.add_init_script("window.__o=[];window.open=u=>{__o.push(u)}");return g
    def until(g,js,t=9000):
        try: g.wait_for_function(js,timeout=t);return True
        except Exception: return False
    def look(g,n):
        g.wait_for_timeout(300)
        for r,x in g.evaluate(JS): eye.setdefault(x,(r,n))
        if not g.evaluate("document.documentElement.scrollWidth<=innerWidth"): ok('wide '+n,0)
    a=phone();a.goto(U+'/nachman/');ok('22 in the list',a.locator('.toc li').count()==22);look(a,'index');a.screenshot(path='m1.png',full_page=True)
    a.goto(U+'/nachman/hindik/');look(a,'hindik');a.screenshot(path='m2.png',full_page=True);a.goto(U+'/nachman/kabtzanim/');ok('seven parts',a.locator('.pts a').count()==7 and a.locator('.ln a').count()==7);look(a,'kabtzanim');a.screenshot(path='m3.png')
    a.locator('.ln a').nth(1).click();a.wait_for_load_state();ok('the first day opens in the room','היום הראשון' in a.locator('#dc').inner_text(),a.locator('#dc').inner_text()[:200]);look(a,'door');a.screenshot(path='m4.png',full_page=True)
    a.fill('#dc input','עידן');a.click('#dc .go');ok('the room',until(a,"document.querySelectorAll('.pk').length>5"));ok('source and progress',"חלק ב" in a.locator('#prg').inner_text() and 'ויקיטקסט' in a.locator('#att').inner_text(),a.locator('#prg').inner_text());look(a,'room');a.screenshot(path='m5.png')
    a.click('#wait button');t=a.input_value('#shb textarea');ok('invite',"שבעת הקבצנים" in t and '/heder/kabtzanim/#r=' in t,t);a.keyboard.press('Escape');a.wait_for_timeout(300)
    a.click('#nx');ok('next part',until(a,"/היום השני/.test(document.querySelector('#bk').textContent)"));a.click('#bk');ok('picker lists the tales',a.locator('#shb .big.st').count()==22,a.locator('#shb .big.st').count());look(a,'picker');a.screenshot(path='m6.png');a.locator('#shb .big.st',has_text='בעל התפילה').click();ok('parts',a.locator('#shb div:not(.chs)>.chs button').count()==12);look(a,'parts');a.locator('#shb div:not(.chs)>.chs button').nth(11).click();ok('last part',until(a,"/חלק י״ב/.test(document.querySelector('#bk').textContent)"),a.locator('#bk').inner_text())
    a.click('#fin');a.locator('#shb button',has_text='סיימנו את החלק הזה').click();ok('done',a.locator('#shb button',has_text='החלק הזה הושלם').count()==1);look(a,'fin');a.keyboard.press('Escape');a.wait_for_timeout(300)
    a.click('#bk');a.locator('#shb select').select_option('lm');a.locator('#shb div:not(.chs)>.chs button').nth(1).click();a.locator('#shb div:not(.chs)>.chs button').nth(23).click();ok('Likutei Moharan II 24',until(a,"/Part_II.24/.test(document.querySelector('#vs').textContent)"),a.locator('#vs').inner_text()[:100]);ok('its name','חלק ב׳, תורה כ״ד' in a.locator('#bk').inner_text(),a.locator('#bk').inner_text());look(a,'lm')
    a.click('#bk');a.locator('#shb select').select_option('ir');a.locator('#shb div:not(.chs)>.chs button').first.click();ok('the letter',until(a,"/Iggeret_HaRamban\\.(?!\\d)/.test(document.querySelector('#vs').textContent)"),a.locator('#vs').inner_text()[:100]);a.click('#bk');a.locator('#shb select').select_option('tan');a.locator('#shb div:not(.chs)>.chs button').first.click();a.locator('#shb div:not(.chs)>.chs button').first.click();ok('Tanchuma, comma in the name',until(a,"/Tanchuma,_Bereshit.1/.test(document.querySelector('#vs').textContent)"),a.locator('#vs').inner_text()[:100])
    a.goto(U+'/nachman/');a.locator('.qt a').first.click();a.wait_for_load_state();ok('quote opens its place','חלק ב׳, תורה כ״ד' in a.locator('#dc').inner_text(),a.locator('#dc').inner_text()[:150])
    a.goto(U+'/hipus/#q=הינדיק');ok('search finds the tale',until(a,"/תרנגול הודו/.test(document.querySelector('#hr').textContent)"));ok('and links right',a.locator('#hr a[href="/nachman/hindik/"]').count()==1)
    d=phone(1280,900)
    for u,n in (('/nachman/','m7'),('/nachman/bat-melech/','m8'),('/heder/nachman/','m9'),('/heder/musar/','m10'),('/sipurim/','m11')): d.goto(U+u);look(d,n);d.screenshot(path=n+'.png',full_page=n in('m7','m11'))
    s=phone(320,568)
    for u in ('/nachman/','/nachman/baal-tefila/','/heder/tit/'): s.goto(U+u);look(s,'320'+u)
    ok('no errors',not errs,errs[:4]);ok('seen by eye rules',not eye,list(eye.items())[:8])
print('RESULT','all passed' if not bad else bad)
