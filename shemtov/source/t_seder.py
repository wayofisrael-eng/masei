# אזכרה, שלב אחרי שלב: מהשם ועד המשפחה
import srv,json,re,urllib.parse
from playwright.sync_api import sync_playwright
srv.start(8131);U='http://localhost:8131/seder-azkara/';bad=[]
def ok(n,c,x=''): print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
W=lambda g,s:urllib.parse.parse_qs(urllib.parse.urlparse(g.get_attribute(s,'href')).query)['text'][0]
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in (320,390,1300):
        g=b.new_page(viewport={'width':w,'height':844});er=[];g.on('pageerror',lambda e:er.append(str(e)));g.on('response',lambda r:r.status>=400 and er.append(r.url))
        g.goto(U);ok(f'{w} form',g.locator('#fm').is_visible());g.click('#go');ok(f'{w} asks for a name','קודם' in g.inner_text('#tm'))
        g.select_option('#rl','סבא');g.fill('#n','אברהם');g.fill('#p','שרה');ok(f'{w} minutes','דקות' in g.inner_text('#tm'));g.click('#go');H=g.locator('#sd h3').all_inner_texts()
        ok(f'{w} order',H[5:12]==['תהילים '+x for x in ('ל״ג','ט״ז','י״ז','ע״ב','צ״א','ק״ד','ק״ל')] and H[12:17]==[f'האות {c} מהשם' for c in 'אברהם'] and H[17:21]==[f'האות {c} מ״נשמה״' for c in 'נשמה'] and H[21]=='קדיש' and H[22]=='השכבה',H)
        ok(f'{w} personal',H[0]=='סבא אברהם ז״ל',H[0]);H=H[2:];g.click('#sd .ppl >> text=כואב היום');ok(f'{w} comfort','1201' in g.inner_text('#sd .hi2'));t=g.inner_text('#sd');ok(f'{w} final letter and name','אהבתי תורתך' in re.sub('[\u0591-\u05bd\u05bf-\u05c7]','',t) and 'אברהם בן שרה' in t and 'תְּנִיחֶנּוּ' in t)
        g.select_option('#u','a');g.select_option('#g','n');g.select_option('#m','0');t=g.inner_text('#sd');ok(f'{w} woman, Ashkenaz, no ten','אברהם בת שרה' in t and 'שֶׁהָלְכָה' in t and 'יִתְגַּדַּל' not in t and 'בלי קדיש' in t)
        g.select_option('#u','x');g.select_option('#m','1');ok(f'{w} unknown custom',g.locator('#sd summary').count()>=7)
        g.select_option('#l','0');ok(f'{w} short',not any('תהילים' in x for x in g.locator('#sd h3').all_inner_texts()));g.select_option('#l','1');g.select_option('#g','z');g.select_option('#u','m')
        g.click('#fam summary');g.fill('#r','אמא, דנה');g.click('#ra');g.fill('#r','יונתן');g.press('#r','Enter');ok(f'{w} readers',g.locator('#rs button').count()==3 and g.locator('#wh li').count()==16)
        g.locator('#wh select').nth(0).select_option('2');g.fill('#d','2027-02-06');ok(f'{w} Shabbat note','בשבת' in g.inner_text('#dw'));g.fill('#d','2027-02-05');g.fill('#h','11:00');g.fill('#w','ירקון');ok(f'{w} no note',g.inner_text('#dw')=='')
        m=W(g,'#iv');L=re.search(r'https://\S+',m)[0];ok(f'{w} invite','יום שישי 5.2.2027, בשעה 11:00, ירקון' in m and 'דנה' not in m.split('https')[0],m)
        s=g.evaluate('[document.documentElement.scrollWidth,innerWidth]');ok(f'{w} width',s[0]<=s[1],s);g.screenshot(path=f's_seder_{w}.png',full_page=True)
        A=g.evaluate("[location.href,document.querySelector('link[rel=canonical]').href]");ok(f'{w} address and canonical carry it',A[0].split('#')[1]==L.split('#')[1]==A[1].split('#')[1],A);ok(f'{w} split in message','החלוקה:' in m and 'יונתן: תהילים ל״ג' in m,m)
        g.reload();ok(f'{w} owner reload',g.locator('#fm').is_visible() and not g.locator('#inv').is_visible() and g.locator('#rs button').count()==3 and g.input_value('#w')=='ירקון');g.fill('#r','רותי');g.evaluate("document.getElementById('iv').addEventListener('click',e=>e.preventDefault())");g.click('#iv');m2=W(g,'#iv');ok(f'{w} hand split kept','יונתן: תהילים ל״ג, תהילים י״ז' in m2,m2);ok(f'{w} unadded name goes too','רותי: ' in m2,m2);g.locator('#rs button').last.click()
        L=A[0];z=b.new_context(viewport={'width':w,'height':844});y=z.new_page();y.goto(L);y.click('#inv >> text=לשנות או להוסיף');y.click('#nw');ok(f'{w} one tap keeps',y.input_value('#n')!='');y.click('#nw');ok(f'{w} new one',y.input_value('#n')=='' and '#' not in y.url and '#s' not in y.evaluate("document.querySelector('link[rel=canonical]').href") and y.locator('#rs button').count()==0 and not y.locator('#sd .s').count());y.reload();ok(f'{w} stays new',y.input_value('#n')=='');z.close()
        c=b.new_context(viewport={'width':w,'height':844});h=c.new_page();h.on('pageerror',lambda e:er.append(str(e)));h.goto(U+'#'+L.split('#')[1]);ok(f'{w} guest',h.locator('#inv').is_visible() and not h.locator('#fm').is_visible() and h.locator('#inv .ppl button').count()==3 and 'ירקון' in h.inner_text('#inv') and 'שרה' in h.inner_text('#sd'))
        h.click('#inv .ppl >> text=יונתן');ok(f'{w} my part','תהילים ל״ג' in h.inner_text('.hi2') and h.locator('#sd .me').count()>=4,h.inner_text('.hi2'));a=W(h,'#sd .me .btn.q');ok(f'{w} read from far','קראתי את תהילים ל״ג לעילוי נשמת אברהם בן שרה' in a,a)
        h.screenshot(path=f's_guest_{w}.png');h.reload();ok(f'{w} remembers me',h.locator('#sd .me').count()>=4)
        for i in range(1,h.locator('#sd .s').count()-1): h.locator('#sd .s').nth(i).locator('> .row').last.locator('> button').first.click()
        ok(f'{w} progress',h.evaluate("(p=>p.value===p.max)(document.querySelector('#sd progress'))"))
        ok(f'{w} the end',h.locator('#sdz').is_visible());h.fill('#lt','השנה נולד לנו נין');h.wait_for_timeout(600);ok(f'{w} letter saved','נין' in h.evaluate("localStorage.sdl"));h.evaluate("localStorage.sdl=localStorage.sdl.replace(String(new Date().getFullYear()),'2025')");h.reload();ok(f'{w} last year letter','מה שכתבתם ב-2025' in h.inner_text('#sd'));h.fill('#bt','דנה');h.fill('#bx','הסבלנות שלו');z=W(h,'#sd a.btn:has-text("לשלוח את הברכה")');ok(f'{w} blessing','דנה, ביום האזכרה' in z and 'הסבלנות שלו' in z,z)
        h.click('#sd .qs button >> nth=0');ok(f'{w} deed','לזכרו של אברהם בחרתי' in W(h,'#sd a:has-text("לספר לקבוצה")'));h.fill('#ct','תמיד היה לו זמן בשבילנו, גם כשלא היה לו');h.set_input_files('#cf','img/ph/dama.jpg');h.wait_for_timeout(700);h.locator('#sd canvas').screenshot(path=f's_card_{w}.png')
        ok(f'{w} no errors',not er,er[:3]);c.close();g.close()
    for w in (320,390,1300):
        er=[];V={'width':w,'height':844};c=b.new_context(viewport=V);g=c.new_page();g.on('pageerror',lambda e:er.append(str(e)));g.goto(U);g.evaluate("document.addEventListener('click',e=>{const a=e.target.closest('a[target=_blank]');a&&setTimeout(()=>0);if(a&&a.href.startsWith('https://wa.me'))e.preventDefault()})")
        g.click('#per summary >> nth=0');g.click('#p_see');ok(f'{w} P asks',g.inner_text('#p_er')!='');g.fill('#n','אברהם');g.fill('#d','2027-02-05') if g.locator('#d').is_visible() else None
        g.fill('#p_to','דנה');g.select_option('#p_tg','n');g.fill('#p_fr','רות');g.select_option('#p_sg','n');g.fill('#p_me','בכל יום שישי היה <b>מתקשר</b>');g.locator('#p_ch button').nth(2).click();ok(f'{w} P gender','את זוכרת' in g.input_value('#p_wy') and 'הייתי שמחה' in g.input_value('#p_wy'))
        g.select_option('#p_tg','z');ok(f'{w} P regender','אתה זוכר' in g.input_value('#p_wy'));g.select_option('#p_tg','n');g.click('#p_see');ok(f'{w} P preview','<b>מתקשר</b>' in g.inner_text('#p_v') and 'תצוגה' not in g.inner_text('#p_v'));g.screenshot(path=f's_ps_{w}.png',full_page=True)
        g.click('#p_go');m=W(g,'#p_go');L=re.search(r'https://\S+',m)[0];ok(f'{w} P message','היי דנה' in m and m.endswith('רות') and '#i=' in L and L.endswith('&e'),m);ok(f'{w} P no names in clear','אברהם' not in urllib.parse.unquote(L))
        s=g.evaluate('[document.documentElement.scrollWidth,innerWidth]');ok(f'{w} P width',s[0]<=s[1],s);g.reload();ok(f'{w} P kept',g.input_value('#p_to')=='דנה' and g.input_value('#p_me')!='')
        k=b.new_context(viewport=V);h=k.new_page();h.on('pageerror',lambda e:er.append(str(e)));h.goto(U+'#'+L.split('#')[1]);h.evaluate("document.addEventListener('click',e=>{const a=e.target.closest('a');if(a&&a.href.startsWith('https://wa.me'))e.preventDefault()})");t=h.inner_text('#inv');ok(f'{w} P guest opens on the memory',t.index('מתקשר')<t.index('מה נוח לך') and not h.locator('#fm').is_visible() and not h.locator('h1').is_visible() and h.locator('#inv b').count()==0,t);ok(f'{w} P stores nothing',h.evaluate('localStorage.sdr||localStorage.sdp||""')=='')
        h.screenshot(path=f's_pg_{w}.png',full_page=True);B=h.locator('#inv .qs button');ok(f'{w} P five',B.count()==5)
        for i,x in enumerate(['אני באה איתכם','אלך אליו לבד','קראתי היום',None,'לא הפעם']):
            B.nth(i).click();q=h.locator('#inv .hi2 a.btn:has-text("לשלוח אל רות")')
            if x is None: q.click();ok(f'{w} P empty memory stays',q.get_attribute('href')=='#');h.fill('#inv textarea','היה שר בדרך');x='זיכרון על אברהם'
            if i==2: ok(f'{w} P verses',len(h.inner_text('#inv .hi2 .ps'))>200);h.screenshot(path=f's_pr_{w}.png',full_page=True)
            q.click();a=urllib.parse.parse_qs(urllib.parse.urlparse(q.get_attribute('href')).query)['text'][0];ok(f'{w} P answer {i}',x in a and a.count('http')==0,a)
        s=h.evaluate('[document.documentElement.scrollWidth,innerWidth]');ok(f'{w} P guest width',s[0]<=s[1],s);B.nth(1).click();h.click('#inv .hi2 >> text=מה עושים שם');h.wait_for_timeout(300);ok(f'{w} P short order',h.locator('#sd .s').count()>5 and h.locator('h1').is_visible() and not any('תהילים ל' in x for x in h.locator('#sd h3').all_inner_texts()))
        h.goto('about:blank');h.goto(U+'#i=zzz');ok(f'{w} P broken link is a clean page',h.locator('#fm').is_visible());k.close()
        g.click('#go');g.click('#sd summary:has-text("קיבלתם זיכרון")');g.fill('[aria-label="זיכרון שהתקבל"]','היה שר בדרך');g.click('text=להוסיף לסדר');ok(f'{w} P memory in the order',g.locator('#sd .hi2:has-text("היה שר בדרך")').count()==1);ok(f'{w} P not in family link','שר' not in W(g,'#iv'));ok(f'{w} P no errors',not er,er[:3]);c.close()
    g=b.new_page(viewport={'width':390,'height':844});g.goto('http://localhost:8131/azkara/');g.fill('#azn','אברהם');g.fill('#azg','2021-02-05');g.wait_for_timeout(200);g.click('#azsd a');g.wait_for_timeout(300);ok('from the date tool',g.input_value('#n')=='אברהם' and g.input_value('#d')>'2026',g.url)
    g.click('#go');g.emulate_media(media='print');g.pdf(path='s_seder.pdf',format='A4');b.close()
print('RESULT',bad or 'all passed')
