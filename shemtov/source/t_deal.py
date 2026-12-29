# דו-שיח על המועד: בלי להיות ביחד בחדר, ובשידור חי
import srv,json,re,time
from playwright.sync_api import sync_playwright
from t_eye import JS
U='http://localhost:8133';bad=[];eye={}
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
srv.start(8133)
with sync_playwright() as p:
    br=p.chromium.launch(args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']);errs=[]
    def phone(w=390,h=844):
        c=br.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Jerusalem',has_touch=True);g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.route('https://www.sefaria.org.il/**',lambda r:r.fulfill(json={'versions':[{'versionTitle':'x','license':'PD','text':['טקסט. ']*5}]},headers={'access-control-allow-origin':'*'}));g.add_init_script("window.__o=[];window.open=u=>{__o.push(u)}");return g
    st=lambda g:g.evaluate("JSON.parse(JSON.stringify(_t.state()))")
    def until(g,js,t=14000):
        try: g.wait_for_function(js,timeout=t);return True
        except Exception: return False
    def look(g,n):
        g.wait_for_timeout(300)
        for r,x in g.evaluate(JS): eye.setdefault(x,(r,n))
        if not g.evaluate("document.documentElement.scrollWidth<=innerWidth"): ok('wide '+n,0)
        g.screenshot(path=f'd_{n}.png',full_page=True)
    def B(g,t,w='#shb'): return g.locator(f'{w} button',has_text=t).first
    def host(f='כל שבוע',name='אור'):
        a=phone();a.goto(U+'/heder/regel/');a.fill('#dc input',name);a.click('#dc .go');until(a,"document.querySelectorAll('.pk').length>1");L=a.url;a.click('#kmore');B(a,'לקבוע מתי').click();ok('starts as one time','on' in (B(a,'פעם אחת').get_attribute('class') or ''));look(a,'form');B(a,f).click();a.fill('#shb input[type=time]','21:30');a.fill('#shb input[maxlength="140"]','גמיש לי');B(a,'להציע לחברים').click();ok('offered',until(a,"_t.state().S.pl&&/מחכה לתשובה/.test(document.querySelector('#shb').textContent)"),a.locator('#shb').inner_text());look(a,'mine');time.sleep(2.5);return a,L
    a,L=host();a.keyboard.press('Escape');a.click('#leave');a.wait_for_timeout(800);a.goto('about:blank')
    # החבר לבד, המציע לא שם
    b=phone();b.goto(L);until(b,"document.querySelector('.dl .acts')");t=b.locator('.dl').inner_text();ok('all the answers are there',all(x in t for x in ('מתאים לי','קודם פעם אחת','להציע זמן אחר','ללמוד משהו אחר','לא מתאים לי','אפשר עכשיו','גמיש לי')),t);look(b,'door')
    B(b,'לא מתאים לי','.dl').click();ok('needs a name first','קודם כותבים שם' in b.locator('.dl').inner_text() and b.locator('#sheet').is_hidden())
    b.fill('#dc input >> nth=0','אור');B(b,'קודם פעם אחת','.dl').click();b.locator('.sm button',has_text='לא, יש לנו').click();ok('one time, agreed',until(b,"_t.state().S.pl.f==='o'&&_t.state().S.pl.ok.length===2&&/נשמר בחדר/.test(document.querySelector('.dl').textContent)"),b.locator('.dl').inner_text());ok('same name gets a number',st(b)['S']['pl']['ok']==['אור','אור 2'],st(b)['S']['pl']);look(b,'once');B(b,'לשלוח גם','.dl').click();w=b.evaluate("decodeURIComponent(__o.at(-1))");ok('whatsapp has the answer and link','מפעם אחת' in w and '#r=' in w,w)
    # המציע חוזר: רואה ברשימה, ואחר כך בחדר
    a.goto(U+'/heder/');ok('the answer is in the list of rooms',until(a,"/אור 2: קודם פעם אחת/.test(document.querySelector('.back').textContent)"),a.locator('.back').inner_text());look(a,'list');a.goto('about:blank');a.goto(L);until(a,"document.querySelector('.dl .th')");ok('and at the door','קודם פעם אחת' in a.locator('.dl').inner_text());a.click('#dc > .go');ok('and inside',until(a,"/קודם פעם אחת/.test(document.querySelector('#wait').textContent)"));look(a,'inside');B(a,'לענות','#wait').click()
    # עכשיו חי: אחד בחדר, השני בדלת
    ok('the door knows the friend is in',until(b,"/בחדר. נכנסים עכשיו/.test(document.querySelector('.dl').textContent)"),b.locator('.dl').inner_text())
    b.locator('.dl .say input').fill('מה נלמד קודם?');b.locator('.dl .say button').click();ok('a word from the door reaches the room, live',until(a,"/מה נלמד קודם/.test(document.querySelector('#shb').textContent)"),a.locator('#shb').inner_text());ok('without entering',st(a)['P']==[],st(a)['P'])
    a.locator('#shb .say input').fill('מה שבא לך');a.locator('#shb .say button').click();ok('and back',until(b,"/מה שבא לך/.test(document.querySelector('.dl').textContent)"));look(b,'dialog')
    B(a,'לשנות את המועד').click();B(a,'כל שבוע').click();B(a,'להציע לחברים').click();ok('a new offer arrives at the door',until(b,"/מציע ללמוד ביחד, באופן קבוע/.test(document.querySelector('.dl').textContent)"));ok('the old one stands until agreed','המועד הקודם בתוקף' in b.locator('.dl').inner_text());B(b,'לא מתאים לי','.dl').click();B(b,'לימוד קבוע זה הרבה').click();look(b,'nope');B(b,'לשלוח את התשובה').click();ok('declined, and the one time stays',until(a,"_t.state().S.pl&&_t.state().S.pl.f==='o'&&/כרגע לא מתאים/.test(document.querySelector('#shb').textContent)"),(st(a)['S']['pl'],a.locator('#shb').inner_text()))
    # שניהם בחדר
    b.click('#dc > .go');until(a,"_t.state().P.length===1");b.wait_for_timeout(1500);
    if b.locator('#sheet').is_visible(): b.keyboard.press('Escape')
    a.keyboard.press('Escape');a.wait_for_timeout(500);b.click('#kmore');B(b,'מתי לומדים').click();B(b,'לשנות את המועד').click();B(b,'להחליף').click();b.locator('#shb .big.st').nth(3).click();ok('another story in the offer','מי קודח' in b.locator('#shb').inner_text(),b.locator('#shb').inner_text());B(b,'כל שבוע').click();B(b,'להציע לחברים').click();ok('live offer',until(a,"/הצעה מאור 2/.test(document.querySelector('#sht').textContent)"));look(a,'live');B(a,'מתאים לי').click();ok('agreed by both, live',until(b,"_t.state().S.pl.ok.length===2&&_t.state().S.pl.f==='w'"));ok('calendar opened',a.evaluate("__o.some(u=>/calendar.google/.test(u))"));look(b,'agreed')
    B(b,'לא אוכל בפעם הקרובה').click();ok('skip one',until(a,"_t.state().S.pl.sk.length===1&&/לא אוכל בפעם הקרובה/.test(document.querySelector('#shb').textContent)"));q=B(b,'להפסיק');q.click();ok('asks twice','בטוח' in q.inner_text() if q.count() else b.locator('#shb button',has_text='בטוח').count()==1);b.locator('#shb button',has_text='בטוח').click();ok('stopped at both',until(a,"_t.state().S.pl===null&&/המועד בוטל/.test(document.querySelector('#shb').textContent)"))
    a.keyboard.press('Escape');b.keyboard.press('Escape');a.wait_for_timeout(400);a.click('#fin');ok('what next, after learning',B(a,'לקבוע אותו לפעם הבאה').is_visible() and B(a,'לקבוע לימוד קבוע').is_visible());look(a,'fin')
    # הזמנה רגילה, בלי מועד
    c=phone(320,568);c.goto(U+'/heder/regel/');c.fill('#dc input','נועם');c.click('#dc .go');until(c,"document.querySelectorAll('.pk').length>1");L2=c.url;c.wait_for_timeout(2500);e=phone(320,568);e.goto(L2);until(e,"document.querySelector('#dc .wide')");look(e,'plain');B(e,'לא מתאים עכשיו','#dc').click();look(e,'plain2');e.fill('#dc input >> nth=0','דן');B(e,'להציע','.dl').click();e.fill('#shb input[type=time]','19:15');look(e,'plain3');B(e,'להציע לחברים').click();ok('the guest offers a time, the host sees it live',until(c,"/הצעה מדן/.test(document.querySelector('#sht').textContent)&&/19:15/.test(document.querySelector('#shb').textContent)"),c.locator('#shb').inner_text() if c.locator('#sheet').is_visible() else 'no sheet')
    ok('no errors',not errs,errs[:4]);ok('eye',not eye,list(eye.items())[:8])
print('RESULT','all passed' if not bad else bad)
