# ״אפשר עכשיו?״: מסך ההמתנה, השאלה, הדלת של החבר, התשובה, ומה שקורה כשהטלפון עובר לוואטסאפ באמצע
import srv,re,time,json,urllib.parse
from playwright.sync_api import sync_playwright
from t_eye import JS
U='http://localhost:8139';bad=[];eye={}
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
srv.start(8139)
with sync_playwright() as p:
    br=p.chromium.launch(args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']);errs=[]
    def phone(w=384,h=832):
        c=br.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Jerusalem',has_touch=True,permissions=['clipboard-write']);g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.route('https://www.sefaria.org.il/**',lambda r:r.fulfill(json={'versions':[]},headers={'access-control-allow-origin':'*'}));g.add_init_script("window.__o=[];window.open=u=>{__o.push(u)}");return g
    st=lambda g:g.evaluate("JSON.parse(JSON.stringify(_t.state()))")
    def until(g,js,t=14000):
        try: g.wait_for_function(js,timeout=t);return True
        except Exception: return False
    B=lambda g,t,w='#shb':g.locator(f'{w} button',has_text=t).first
    def look(g,n):
        g.wait_for_timeout(300)
        for r,x in g.evaluate(JS): eye.setdefault(x,(r,n))
        for w in (320,g.viewport_size['width']):
            g.set_viewport_size({'width':w,'height':832});g.wait_for_timeout(80);ok(f'fits {n} {w}',g.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        g.screenshot(path=f'o_{n}.png',full_page=True)
    def card(g):                                     # הכותרת, הכפתור הצהוב, והשקטים. אף פעם לא שני צהובים
        l=g.evaluate("[...document.querySelectorAll('#wait button')].map(b=>[b.textContent,getComputedStyle(b).backgroundColor])");y=[t for t,c in l if c=='rgb(231, 220, 122)'];len(y)<2 or bad.append('two yellow '+str(l));return g.locator('#wait h2').inner_text(),y[0] if y else '',[t for t,_ in l if t not in y]
    def room(name,path='/heder/'):
        g=phone();g.goto(U+path);g.fill('#dc input',name);g.click('#dc .go');until(g,"!document.querySelector('#room').hidden&&document.querySelectorAll('.pk').length>1");return g,g.url
    def enter(g,L,name=None):
        g.goto('about:blank');g.goto(L);until(g,"document.querySelector('#dc > .go')");name and g.fill('#dc input >> nth=0',name);g.click('#dc > .go');until(g,"!document.querySelector('#room').hidden")
    def leave(g): g.click('#leave');g.wait_for_timeout(400);x=B(g,'לצאת');x.count() and x.is_visible() and x.click();g.wait_for_timeout(700);g.goto('about:blank')
    def listens(L,e):                                # הטלפון הזה ביקש תזכורות בחדר הזה
        i,k=L.split('#r=')[1].split('.');a=br.contexts[0].pages[0].evaluate("async k=>{const h=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('auth'+k));return btoa(String.fromCharCode(...new Uint8Array(h))).replace(/\\+/g,'-').replace(/\\//g,'_').slice(0,22)}",k);r=srv.app.handler({'body':json.dumps({'id':i,'a':a,'e':'https://fcm.googleapis.com/fcm/send/'+e,'on':True}),'rawPath':'/api/push'},None);ok('listens',r['statusCode']==200,r)
    kept=lambda L:srv.app.T.get_item(Key={'pk':'R#'+L.split('#r=')[1].split('.')[0],'sk':'meta'})['Item']['sv']
    cnt=lambda k:int(srv.app.T.get_item(Key={'pk':'COUNT','sk':srv.app.day()}).get('Item',{}).get(k,0))
    said=lambda g:urllib.parse.unquote(g.evaluate("__o.at(-1)||''")).split('text=')[-1]

    # חדר חדש: עוד אין את מי לשאול. אחרי ההזמנה חוזרים למסך שמחכה, ולא לטופס
    a,L=room('דנה');ok('a new room: first of all, to invite',card(a)==('את מי מזמינים?','להזמין בוואטסאפ',['לקבוע מועד','להעתיק קישור']),card(a));look(a,'new')
    B(a,'להזמין','#wait').click();B(a,'לשלוח בוואטסאפ').click();a.wait_for_timeout(500);ok('invited: the form is closed, and the question is there',a.locator('#sheet').is_hidden() and card(a)==('מחכים לחבר','לשאול אם אפשר עכשיו',['לקבוע מועד','להזמין שוב']) and a.url==L,(card(a),a.url));look(a,'invited')
    c,_=room('גיל');B(c,'להעתיק קישור','#wait').click();ok('it says that it was copied',until(c,"/הועתק/.test(document.querySelector('#wait').textContent)",1500));ok('a copied link is an invitation too',until(c,"/אפשר עכשיו/.test(document.querySelector('#wait').textContent)",4000),card(c));c.reload();until(c,"document.querySelector('#dc > .go')");c.click('#dc > .go');until(c,"!document.querySelector('#room').hidden");ok('and it is remembered',card(c)[1]=='לשאול אם אפשר עכשיו',card(c));c.context.close()

    # שואלים. החבר עוד לא היה כאן
    n0,n1=cnt('n0'),cnt('n1');a.evaluate('__o.length=0');B(a,'לשאול אם אפשר עכשיו','#wait').dblclick();ok('a double tap asks once',a.evaluate('__o.length')==1 and [e['k'] for e in st(a)['S']['th']]==['h'],st(a)['S']['th']);ok('a ready message with the link',said(a).startswith('אפשר ללמוד עכשיו? אני בחדר') and said(a).endswith(L.split('/heder/')[1]) and 'נכנסים מכאן' in said(a),said(a));a.wait_for_timeout(500);t=a.locator('#wait').inner_text();ok('it says when, and nothing pushes to ask again',re.search(r'שאלתם אם אפשר עכשיו, בשעה \d\d:\d\d',t) and card(a)==('מחכים לחבר','',['לשאול שוב','לקבוע מועד','להזמין שוב']),(t,card(a)));look(a,'asked')
    b=phone(390,844);b.goto(L);until(b,"document.querySelector('#dc > .go')");ok('the friend: who waits, and what it is','דנה מחכה לך בפנים' in b.locator('#dc h1').inner_text() and b.locator('.how').is_visible());ok('to enter comes before any other answer',b.evaluate("document.querySelector('#dc > .go').compareDocumentPosition([...document.querySelectorAll('#dc button')].find(x=>/לא מתאים עכשיו/.test(x.textContent)))&4")==4 and not b.locator('.dl').count(),b.locator('#dc').inner_text());look(b,'door')
    # לא יכול עכשיו: תשובה אחת בנגיעה, והיא מגיעה למי שמחכה
    B(b,'לא מתאים עכשיו','#dc').click();B(b,'עוד רבע שעה','.qk').click();B(b,'','.dl .say').click();ok('needs a name first','קודם כותבים שם' in b.locator('.dl').inner_text());b.fill('#dc input >> nth=0','יעל');B(b,'','.dl .say').click();ok('the answer is on the waiting screen',until(a,"/יעל: עוד רבע שעה/.test(document.querySelector('#wait').textContent)"),a.locator('#wait').inner_text());ok('now the one thing to do is to answer',card(a)==('מחכים ליעל','לענות',['לשאול אם אפשר עכשיו','לקבוע מועד','להזמין שוב']),card(a));look(a,'answer')
    # נכנסת: לומדים, בלי חלון של מועדים באמצע
    b.click('#dc > .go');ok('both are in, and the screens are gone',until(a,"document.querySelector('#wait').hidden&&/יעל/.test(document.querySelector('#stat').textContent)") and until(b,"document.querySelector('#wait').hidden&&!document.querySelector('#room').hidden&&/דנה/.test(document.querySelector('#stat').textContent)"));ok('nothing over the page',b.locator('#sheet').is_hidden());a.wait_for_timeout(400);ok('asked once and met, counted without a name',(cnt('n0')-n0,cnt('n1')-n1)==(1,1),(cnt('n0')-n0,cnt('n1')-n1))

    # החברה יצאה. מי שנשאר לבד שואל מתוך ״עוד״, וההודעה מגיעה גם לטלפון שלה, אפילו אם הדף נעצר באותו רגע
    b.wait_for_timeout(1200);listens(L,'yael-phone');leave(b);ok('alone again',until(a,"/מחכים לחבר/.test(document.querySelector('#stat').textContent)"));a.wait_for_timeout(1200);a.click('#kmore');srv.KNOCK.clear();s=a.context.new_cdp_session(a);v=kept(L);q=B(a,'לשאול אם אפשר עכשיו');ok('in the menu, when the card is not there',q.count()==1);q.click();s.send('Debugger.enable');s.send('Debugger.pause');time.sleep(4);ok('the page stopped at once: the question is kept',kept(L)>v);ok('and her phone was told, once, for half an hour',[(e[-10:],x) for e,x in srv.KNOCK]==[('yael-phone',1800)],srv.KNOCK);s.send('Debugger.disable');s.detach()
    ok('and here it says so',until(a,"/שאלתם אם אפשר עכשיו/.test(document.querySelector('#wait').textContent)"),a.locator('#wait').inner_text())
    # היא חוזרת, והדף של השואלת כבר ישן
    a.wait_for_timeout(2600);s=a.context.new_cdp_session(a);s.send('Debugger.enable');s.send('Debugger.pause');b.goto(L);until(b,"document.querySelector('#dc > .go')");ok('known, and first of all to enter',b.locator('.dl').count()==0 and b.locator('#dc > .go').is_visible(),b.locator('#dc').inner_text());srv.app.ALIVE=1;time.sleep(1.5);b.reload();until(b,"document.querySelector('#dc > .go')");ok('she sees who asked, and what',b.locator('#dc h1').inner_text()=='דנה: אפשר ללמוד עכשיו?',b.locator('#dc h1').inner_text());srv.app.ALIVE=45;b.reload();until(b,"document.querySelector('#dc > .go')");b.click('#dc > .go');until(b,"!document.querySelector('#room').hidden");b.wait_for_timeout(1500);ok('no card for a moment: maybe the friend answers',b.locator('#wait').is_hidden());ok('then: tell her that you are here',until(b,"!document.querySelector('#wait').hidden",9000) and card(b)==('מחכים לדנה','להודיע שאני בחדר',['לקבוע מועד','להזמין שוב']) and 'הדף של דנה נסגר' in b.locator('#wait').inner_text() and b.locator('#pln').is_hidden(),card(b));look(b,'back')
    B(b,'להודיע שאני בחדר','#wait').click();ok('the message says it',said(b).startswith('אני בחדר') and said(b).endswith(L.split('/heder/')[1]) ,said(b));ok('and so does the card','הודעתם שאתם בחדר' in b.locator('#wait').inner_text());s.send('Debugger.disable');s.detach();ok('she wakes up, and they meet',until(a,"/יעל/.test(document.querySelector('#stat').textContent)") and until(b,"/דנה/.test(document.querySelector('#stat').textContent)"));a.wait_for_timeout(800);ok('and no window about times opens over the page',a.locator('#sheet').is_hidden() and b.locator('#sheet').is_hidden(),a.locator('#shb').inner_text()[:200]);ok('a meeting after a question is counted once',(cnt('n0')-n0,cnt('n1')-n1)==(2,2),(cnt('n0')-n0,cnt('n1')-n1))
    # אחרי שנפגשו, השאלה כבר לא שאלה
    a.wait_for_timeout(1500);leave(b);b.goto(L);until(b,"document.querySelector('#dc > .go')");ok('it was answered: the door does not ask again','אפשר ללמוד עכשיו' not in b.locator('#dc h1').inner_text(),b.locator('#dc h1').inner_text());leave(a);b.click('#dc > .go');until(b,"!document.querySelector('#wait').hidden",9000);ok('nor on the waiting screen','אפשר עכשיו?' not in b.locator('#wait').inner_text() and card(b)[1]=='לשאול אם אפשר עכשיו',(card(b),b.locator('#wait').inner_text()));leave(b)

    # שאלה ישנה
    d,L2=room('אבי');enter(b,L2,'יעל');until(d,"/יעל/.test(document.querySelector('#stat').textContent)");b.wait_for_timeout(1500);leave(b);leave(d);enter(d,L2);ok('a friend who was here: ask right away',card(d)==('מחכים ליעל','לשאול אם אפשר עכשיו',['לקבוע מועד','להזמין שוב']),card(d));B(d,'לשאול אם','#wait').click();d.wait_for_timeout(900);leave(d)
    b.goto(U+'/heder/');ok('in the list of rooms',until(b,"/אבי: אפשר עכשיו/.test(document.querySelector('.back').textContent)"),b.locator('.back').inner_text());b.clock.install();b.clock.set_system_time(time.time()+31*60);b.goto('about:blank');b.goto(U+'/heder/');b.wait_for_timeout(1500);ok('half an hour later it is not news',b.locator('.back').count() and 'אפשר עכשיו' not in b.locator('.back').inner_text(),b.locator('.back').inner_text());b.goto(L2);until(b,"document.querySelector('#dc > .go')");ok('nor a question at the door','אפשר ללמוד' not in b.locator('#dc h1').inner_text(),b.locator('#dc h1').inner_text());b.click('#dc > .go');until(b,"!document.querySelector('#wait').hidden",9000);ok('a question that was missed has its hour',re.search(r'אבי, ב-\d\d:\d\d: אפשר עכשיו\?',b.locator('#wait').inner_text()) and card(b)[1]=='לשאול אם אפשר עכשיו',(card(b),b.locator('#wait').inner_text()));look(b,'missed')

    # הצעת מועד שמחכה לתשובה היא קודמת, והשאלה לידה
    e,L3=room('רון');B(e,'לקבוע מועד','#wait').click();B(e,'להציע לחברים').click();until(e,"/מחכה לתשובה/.test(document.querySelector('#shb').textContent)");e.keyboard.press('Escape');ok('an offer waits: it comes first, the question next to it',card(e)==('מחכים לחבר','המועד שלכם',['לשאול אם אפשר עכשיו','להזמין שוב']),card(e));look(e,'offer')
    f=phone();f.goto(L3);until(f,"document.querySelector('.dl .acts')");ok('an offer without a question: the answers are first, as before',B(f,'מתאים לי','.dl').is_visible());f.close();B(e,'לשאול אם','#wait').click();e.wait_for_timeout(1200);f=phone();f.goto(L3);until(f,"document.querySelector('#dc > .go')");ok('offer and question: enter, or answer about the time',not f.locator('.dl').count() and B(f,'לענות על המועד שהוצע','#dc').is_visible(),f.locator('#dc').inner_text());B(f,'לענות על המועד','#dc').click();ok('and the answers are there',B(f,'מתאים לי','.dl').is_visible() and B(f,'להציע זמן אחר','.dl').is_visible())

    # רשת איטית: מה שמשתנה בזמן ששומרים לא נעלם
    e.keyboard.press('Escape');e.wait_for_timeout(2500);h=srv.app.handler;srv.app.handler=lambda ev,c:(time.sleep(.7),h(ev,c))[1];m=lambda n:(e.locator('.pk').nth(n).click(),e.locator('.pn button',has_text='לא הבנתי').click());m(0);e.wait_for_timeout(1300);m(1);e.wait_for_timeout(6000);srv.app.handler=h;e.wait_for_timeout(800);g=phone();g.goto(L3);until(g,"document.querySelector('#dc > .go')");ok('two marks, one of them during a save: both are kept',len(st(g)['S']['mk'])==2,st(g)['S']['mk'])
    ok('no errors',not errs,errs[:4]);ok('eye',not eye,list(eye.items())[:8])
print('RESULT','all passed' if not bad else bad)
