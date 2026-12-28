# טלפון אחד = משתתף אחד. וידאו לשני הכיוונים גם אחרי כפילות. בדיקת הציוד וההסברים
import srv,json,re,time
from playwright.sync_api import sync_playwright
from t_eye import JS
U='http://localhost:8135';bad=[];eye={}
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
srv.start(8135)
with sync_playwright() as p:
    br=p.chromium.launch(args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']);no=p.chromium.launch(args=['--use-fake-device-for-media-stream']);errs=[]
    def ctx(b=br,**k): c=b.new_context(viewport={'width':390,'height':844},has_touch=True,**k);return c
    def tab(c):
        g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.route('https://www.sefaria.org.il/**',lambda r:r.fulfill(json={'versions':[]}));return g
    def until(g,js,t=16000):
        try: g.wait_for_function(js,timeout=t);return True
        except Exception: return False
    st=lambda g:g.evaluate("JSON.parse(JSON.stringify(_t.state()))")
    def look(g,n):
        g.wait_for_timeout(300)
        for r,x in g.evaluate(JS): eye.setdefault(x,(r,n))
        g.screenshot(path=f'u_{n}.png',full_page=True)
    A=ctx(permissions=['microphone','camera']);a=tab(A);a.goto(U+'/heder/regel/');a.fill('#dc input','עידן');a.click('#dc .go');until(a,"document.querySelectorAll('.pk').length>1");L=a.url;a.wait_for_timeout(2500)
    B=ctx(permissions=['microphone','camera']);b=tab(B);b.goto(L);b.fill('#dc input','אור');b.click('#dc > .go');ok('two',until(a,"_t.state().P.length===1&&_t.state().P[0].open"))
    # אותו טלפון פותח שוב את הקישור
    a2=tab(A);a2.goto(L);until(a2,"document.querySelector('#dc > .go')");a2.click('#dc > .go');ok('the old tab steps down',until(a,"/עברתם לחלון אחר/.test(document.querySelector('#dc').textContent)"));look(a,'old');ok('the friend sees one',until(b,"_t.state().P.length===1&&_t.state().P[0].open&&_t.state().P[0].nm==='עידן'"),st(b)['P']);ok('and I do not see myself',until(a2,"_t.state().P.length===1&&_t.state().P[0].nm==='אור'"),st(a2)['P'])
    # רענון, וקריסה בלי יציאה מסודרת
    a2.reload();until(a2,"document.querySelector('#dc > .go')");a2.click('#dc > .go');until(a2,"_t.state().P.length===1&&_t.state().P[0].open");a2.wait_for_timeout(1500);ok('after a reload still one',len(st(b)['P'])==1 and len(st(a2)['P'])==1,(st(b)['P'],st(a2)['P']))
    a2.evaluate("navigator.sendBeacon=()=>false");a2.route('**/api/room',lambda r:r.abort());a2.close();a3=tab(A);a3.goto(L);until(a3,"document.querySelector('#dc > .go')");a3.click('#dc > .go');until(a3,"_t.state().P.length===1&&_t.state().P[0].open");b.wait_for_timeout(2500);ok('after a crash still one',[x['nm'] for x in st(b)['P']]==['עידן'] and [x['nm'] for x in st(a3)['P']]==['אור'],(st(b)['P'],st(a3)['P']));ok('two circles only',a3.locator('#faces .fc').count()==2,a3.locator('#faces').inner_text())
    # אותו אדם בדפדפן אחר, אותו שם
    C=ctx(permissions=['microphone','camera']);c=tab(C);c.goto(L);c.fill('#dc input','עידן');c.click('#dc > .go');ok('asks if it is you',c.locator('.sm').is_visible());look(c,'who');c.locator('.sm button',has_text='כן').click();ok('moves from the other browser',until(a3,"/עברתם לחלון אחר/.test(document.querySelector('#dc').textContent)") and until(b,"_t.state().P.length===1&&_t.state().P[0].nm==='עידן'&&_t.state().P[0].open"),st(b)['P'])
    # וידאו לשני הכיוונים
    c.click('#kcam');ok('the friend sees me',until(b,"[...document.querySelectorAll('#vids video:not(.me)')].some(v=>v.videoWidth>0&&!v.paused)"));t=b.locator('#toasts button',has_text='להפעיל וידאו');ok('and is offered to turn on',t.count()>0);t.first.click();ok('and I see the friend',until(c,"[...document.querySelectorAll('#vids video:not(.me)')].some(v=>v.videoWidth>0&&!v.paused)"))
    b.click('#kcam');until(c,"document.querySelectorAll('#vids video:not(.me)').length===0");b.click('#kcam');ok('off and on again',until(c,"[...document.querySelectorAll('#vids video:not(.me)')].some(v=>v.videoWidth>0&&!v.paused)"))
    c.click('#kmore');c.locator('#shb button',has_text='בדיקה').click();ok('the check knows',until(c,"/הווידאו מגיע/.test(document.querySelector('#shb').textContent)"),c.locator('#shb').inner_text());look(c,'chk');c.locator('#shb button',has_text='לבקש מיקרופון').click();ok('asks the friend',until(b,"/מבקש לשמוע אתכם/.test(document.querySelector('#toasts').textContent)"),b.locator('#toasts').inner_text());c.keyboard.press('Escape');ok('closing the check keeps my camera',c.evaluate("!!document.querySelector('#vids .me')"));b.close();c.close()
    # טלפון שלא הרשה
    for ua,want,n in (('Mozilla/5.0 (Linux; Android 14; SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36','הגדרות האתרים','and'),('Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1','יישומים','ios')):
        D=ctx(no,user_agent=ua);D.add_init_script("navigator.mediaDevices.getUserMedia=()=>Promise.reject(new DOMException('no','NotAllowedError'))");d=tab(D);d.goto(U+'/heder/regel/');d.fill('#dc input','דן');d.click('#dc .go');until(d,"document.querySelectorAll('.pk').length>1");d.click('#kcam');ok('explains, '+n,until(d,"!document.querySelector('#sheet').hidden") and want in d.locator('#shb').inner_text(),d.locator('#shb').inner_text());look(d,n)
    E=ctx(permissions=['microphone','camera']);e=tab(E);e.goto(L);until(e,"document.querySelector('#dc > .go')");e.locator('#dc button',has_text='לבדוק מיקרופון').click();e.locator('#shb button',has_text='לבדוק מיקרופון').click();e.locator('#shb button',has_text='לבדוק מצלמה').click();ok('check before going in',until(e,"document.querySelectorAll('.ckst.y').length===2"),e.locator('#shb').inner_text());look(e,'before')
    ok('no errors',not errs,errs[:4]);ok('eye',not eye,list(eye.items())[:8])
print('RESULT','all passed' if not bad else bad)
