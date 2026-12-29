# תזכורות: הפעלה, דפיקה, מה שהטלפון כותב, תזכורת לפני לימוד, כיבוי, מחיקה, אייפון וחסימה. הדפיקה מגיעה ל-sw.js האמיתי בכרום
import srv,time,json
from playwright.sync_api import sync_playwright
from t_eye import JS
P0=8137;U=f'http://localhost:{P0}';bad=[];eye={}
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
srv.start(P0)
MOCK="""(()=>{if(location.protocol==="about:")return;const E='https://fcm.googleapis.com/fcm/send/%s';let on=localStorage.getItem('fake')||'';const S=()=>({endpoint:E,options:{},unsubscribe:async()=>{localStorage.removeItem('fake');on='';return true}});PushManager.prototype.subscribe=async function(o){if(!o.userVisibleOnly||o.applicationServerKey.length!==65)throw 0;localStorage.setItem('fake','1');on='1';return S()};PushManager.prototype.getSubscription=async()=>on?S():null})()"""
with sync_playwright() as p:
    br=p.chromium.launch(channel='chromium');errs=[]
    def phone(n,perm=True,w=390,**k):
        c=br.new_context(viewport={'width':w,'height':844},has_touch=True,**k)
        if perm: c.grant_permissions(['notifications'],origin=U)
        c.add_init_script(MOCK%n);c.add_init_script("window.open=(...a)=>{(window.__o=window.__o||[]).push(a[0]);return null}")
        g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.route('https://www.sefaria.org.il/**',lambda r:r.fulfill(json={'versions':[]}));return g
    def until(g,js,t=12000):
        try: g.wait_for_function(js,timeout=t);return True
        except Exception: return False
    B=lambda g,t,w='#shb':g.locator(f'{w} button',has_text=t).first
    def look(g,n):
        g.wait_for_timeout(300)
        for r,x in g.evaluate(JS): eye.setdefault(x,(r,n))
        ok('fits '+n,g.evaluate('document.documentElement.scrollWidth<=innerWidth'));g.screenshot(path=f'w_{n}.png')
    notes=lambda g:g.evaluate("navigator.serviceWorker.ready.then(r=>r.getNotifications()).then(l=>l.map(n=>({t:n.title,b:n.body,u:n.data.url,tag:n.tag})))")
    clear=lambda g:g.evaluate("navigator.serviceWorker.ready.then(r=>r.getNotifications()).then(l=>l.forEach(n=>n.close()))")
    def push(g):
        s=br.new_browser_cdp_session() if False else g.context.new_cdp_session(g);R=[];s.on('ServiceWorker.workerRegistrationUpdated',lambda e:R.extend(e['registrations']));s.send('ServiceWorker.enable');g.wait_for_timeout(300);r=[x for x in R if not x['isDeleted']][-1]['registrationId'];s.send('ServiceWorker.deliverPushMessage',{'origin':U+'/','registrationId':r,'data':''});g.wait_for_timeout(1200);s.detach();return notes(g)
    rows=lambda pk:[x for x in srv.app.T.scan()['Items'] if x['pk']==pk or x['sk'].startswith(pk)]
    a=phone('aaaaaaaaaaaa');a.goto(U+'/heder/');look(a,'lobby');a.fill('#dc input','עידן');B(a,'לקבוע לזמן אחר','#dc').click();until(a,"document.querySelector('#shb input[type=time]')");B(a,'להציע לחברים').click();ok('offered in place',until(a,"/להודיע לי בטלפון כשיענו/.test(document.querySelector('#shb').textContent)"));look(a,'offer');L=a.url
    B(a,'להודיע לי בטלפון').click();look(a,'bell');B(a,'להפעיל בטלפון הזה').click();ok('on, and a try is sent',until(a,"/שלחנו הודעת ניסיון/.test(document.querySelector('#shb').textContent)"),a.locator('#shb').inner_text());ok('one listener, one try',len(rows('W#'))==1 and len(srv.KNOCK)==1,(rows('W#'),srv.KNOCK));look(a,'on');n=push(a);ok('the try is seen',[x['t'] for x in n]==['זה עובד'],n);clear(a)
    ok('no hours before it is agreed',not rows('DUE'));srv.KNOCK.clear();a.keyboard.press('Escape');a.wait_for_timeout(1500)
    # החבר עונה כשעידן לא בחדר
    a.goto(U+'/odot/');b=phone('bbbbbbbbbbbb');b.goto(L);until(b,"document.querySelector('.dl .acts')");b.fill('#dc input','אור');B(b,'מתאים לי','.dl').click();ok('answered at the door',until(b,"_t.state().S.pl&&_t.state().S.pl.ok.length===2"));b.wait_for_timeout(2500);ok('one knock, to him',[x[0][-12:] for x in srv.KNOCK]==['aaaaaaaaaaaa'],srv.KNOCK);ok('the hour is kept, once agreed',len(rows('DUE'))==1,rows('DUE'))
    n=push(a);ok('the phone writes the words',n and n[0]['t']=='אור' and 'מתאים לי' in n[0]['b'] and n[0]['u'] in L,n);clear(a);n=push(a);ok('nothing twice, never silent',len(n)==1 and n[0]['t']=='חדר הלימוד שלכם',n);clear(a)
    x=srv.app.T.scan()['Items'];D=json.dumps(x,default=str,ensure_ascii=False);ok('no name at the server','עידן' not in D and 'אור"' not in D)
    B(b,'להזכיר לי בטלפון','.dl').click();look(b,'belldoor');B(b,'להפעיל בטלפון הזה').click();ok('also from the door',until(b,"/שלחנו הודעת ניסיון/.test(document.querySelector('#shb').textContent)"));B(b,'לשלוח לי').click();b.wait_for_timeout(700);b.keyboard.press('Escape');b.wait_for_timeout(1500)
    # מגיעה השעה
    t=int(rows('DUE')[0]['sk'][:10]);pl=b.evaluate("_t.state().S.pl");import datetime;from zoneinfo import ZoneInfo;IL=ZoneInfo('Asia/Jerusalem');m=datetime.datetime.fromisoformat(pl['s']+'T'+pl['t']).replace(tzinfo=IL).timestamp();ok('a quarter of an hour before',m-t in (900,0),(m,t));srv.KNOCK.clear();srv.app.push.tick(t+5);ok('both are called, once',len(srv.KNOCK)==2 and not rows('DUE'),srv.KNOCK)
    # הטלפון, רבע שעה לפני: משנים את השעה בהצעה כך שהלימוד יתחיל עוד 15 דקות
    a.goto('about:blank');a.goto(L);until(a,"document.querySelector('#dc > .go')");a.click('#dc > .go');until(a,"!document.querySelector('#room').hidden");a.wait_for_timeout(1500);q=(datetime.datetime.now(IL)+datetime.timedelta(minutes=15)).strftime('%H:%M');a.evaluate("t=>{_t.state();}",q)
    a.evaluate("t=>_t.poke(t)",q);a.wait_for_timeout(200);a.evaluate("d=>_t.day(d)",datetime.datetime.now(IL).strftime('%Y-%m-%d'));a.wait_for_timeout(3500);clear(a);n=push(a);ok('the reminder',n and 'לומדים עם אור בעוד 1' in n[0]['t'] and q in n[0]['b'],n);a.screenshot(path='w_room.png')
    # ״אפשר עכשיו?״ מגיע לטלפון של החבר. שאלה בת שעה לא מופיעה שם, ולא מסתירה את התזכורת
    b.goto(U+'/odot/');push(b);srv.KNOCK.clear();B(a,'לשאול אם אפשר עכשיו','#wait').click();a.wait_for_timeout(700);ok('asked now: only her phone, for half an hour',[(e[-12:],s) for e,s in srv.KNOCK]==[('bbbbbbbbbbbb',1800)],srv.KNOCK)
    a.evaluate("()=>{const s=_t.state().S;s.th[s.th.length-1].t-=36e5;_t.poke(s.pl.t)}");a.wait_for_timeout(3500);clear(b);n=push(b);ok('an old question does not hide the reminder',n and 'לומדים עם עידן' in n[0]['t'] and 'אפשר ללמוד' not in json.dumps(n,ensure_ascii=False),n)
    B(a,'לשאול שוב','#wait').click();a.wait_for_timeout(700);clear(b);n=push(b);ok('a fresh one is told',n and n[0]['t']=='עידן' and n[0]['b']=='אפשר ללמוד עכשיו?' and '#r=' in n[0]['u'],n);clear(b)
    # תשובה שעוד לא נראתה ותזכורת שהגיע זמנה: שתיהן מופיעות
    b.evaluate("caches.open('st').then(c=>c.put('/_seen',new Response('{}')))");n=push(b);ok('an unseen answer does not hide the reminder',len(n)==2 and any('לומדים עם עידן' in x['t'] for x in n) and any('אפשר ללמוד' in x['b'] for x in n),n);clear(b);n=push(b);ok('and neither comes twice',not any('אפשר ללמוד' in x['b'] for x in n),n);clear(b)
    # כיבוי
    a.keyboard.press('Escape');a.click('#kmore');ok('the menu says so',B(a,'תזכורות לטלפון: פועל').is_visible());B(a,'תזכורות לטלפון').click();B(a,'לכבות').click();until(a,"/כבוי/.test(document.querySelector('#shb').textContent)");a.wait_for_timeout(500);ok('off',len(rows('W#'))==1,rows('W#'))
    # חדר שנמחק: לא נשאר כלום
    B(a,'להפעיל בטלפון הזה').click();until(a,"/שלחנו הודעת/.test(document.querySelector('#shb').textContent)");a.keyboard.press('Escape');a.wait_for_timeout(400);a.click('#fin');B(a,'לצאת').click();until(a,"document.querySelector('.rw')");a.locator('.rw button').first.click();until(a,"/לגמרי/.test(document.querySelector('#shb').textContent)");B(a,'לגמרי').click();B(a,'בטוח').click();until(a,"!document.querySelector('.rw')");a.wait_for_timeout(800);ok('deleted: no address, no hour',not rows('W#') and not rows('DUE') and not rows('T'),(rows('W#'),rows('DUE')))
    # הודעת ניסיון שלא יצאה בפעם הראשונה ובשנייה
    r=phone('rrrrrrrrrrrr');K=[]
    def fail(x):
        if '"test":true' in (x.request.post_data or ''):
            K.append(1)
            if len(K)<3: return x.fulfill(status=200,body='{"ok":0,"s":503}')
        x.continue_()
    r.route('**/api/push',fail);r.goto(U+'/heder/regel/');r.fill('#dc input','גיל');r.click('#dc .go');until(r,"document.querySelectorAll('.pk').length>1");r.wait_for_timeout(1500);r.click('#kmore');B(r,'תזכורות לטלפון').click();B(r,'להפעיל בטלפון הזה').click();ok('the try goes out the third time',until(r,"/שלחנו הודעת ניסיון/.test(document.querySelector('#shb').textContent)") and len(K)==3,(K,r.inner_text('#shb')))
    # אייפון, חסום, וקישור שמדביקים
    i=phone('iiiiiiiiiiii',user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1');i.goto(U+'/heder/regel/');i.fill('#dc input','דן');i.click('#dc .go');until(i,"document.querySelectorAll('.pk').length>1");i.wait_for_timeout(2500);L=i.url;i.click('#kmore');B(i,'תזכורות לטלפון').click();ok('iphone: the home screen first','מסך הבית' in i.locator('#shb').inner_text() and not i.locator('#shb button',has_text='להפעיל בטלפון').count());look(i,'ios')
    d=phone('dddddddddddd',user_agent='Mozilla/5.0 (Linux; Android 14; SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36');d.add_init_script("Object.defineProperty(Notification,'permission',{get:()=>'denied'})");d.goto(U+'/heder/');B(d,'קיבלתי קישור','#dc').click();d.fill('#shb input','שלום');B(d,'להיכנס').click();ok('not a link',"לא קישור" in d.locator('#shb').inner_text());look(d,'paste');d.fill('#shb input','בוא ללמוד איתי 📖 '+L.replace('/regel/','/')+' מחכה');ok('a pasted message opens the room',until(d,"/דן מחכה|דן רוצה/.test(document.querySelector('#dc').textContent)"),d.locator('#dc').inner_text());d.fill('#dc input','רון');d.click('#dc > .go');until(d,"!document.querySelector('#room').hidden");d.wait_for_timeout(600);d.click('#kmore');B(d,'תזכורות לטלפון').click();ok('blocked: how to allow','הגדרות האתרים' in d.locator('#shb').inner_text());look(d,'denied')
    ok('no errors',not errs,errs[:4]);ok('eye',not eye,list(eye.items())[:8])
print('RESULT','all passed' if not bad else bad)
