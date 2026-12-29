# חדרים: להסיר, להחזיר, למחוק לכולם. מועד גלוי. הדרכה
import srv
from playwright.sync_api import sync_playwright
from t_eye import JS
U='http://localhost:8136';bad=[];eye={}
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
srv.start(8136)
with sync_playwright() as p:
    br=p.chromium.launch();errs=[]
    def phone(w=390):
        c=br.new_context(viewport={'width':w,'height':844},has_touch=True);g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.route('https://www.sefaria.org.il/**',lambda r:r.fulfill(json={'versions':[]}));g.add_init_script("window.open=(...a)=>{(window.__o=window.__o||[]).push(a[0]);return null}");return g
    def until(g,js,t=12000):
        try: g.wait_for_function(js,timeout=t);return True
        except Exception: return False
    def B(g,t,w='#shb'): return g.locator(f'{w} button',has_text=t).first
    def look(g,n):
        g.wait_for_timeout(300)
        for r,x in g.evaluate(JS): eye.setdefault(x,(r,n))
        ok('fits '+n,g.evaluate('document.documentElement.scrollWidth<=innerWidth'));g.screenshot(path=f'v_{n}.png',full_page=True)
    def leave(g): g.click('#fin');B(g,'לצאת').click();until(g,"!document.querySelector('#door').hidden&&document.querySelector('.back')")
    a=phone();L=[]
    a.goto(U+'/heder/');look(a,'lobby');B(a,'איך זה עובד','#dc').click();a.locator('.hw summary',has_text='קובעים מועד').click();look(a,'how');a.keyboard.press('Escape')
    a.fill('#dc input','עידן');B(a,'לקבוע לזמן אחר','#dc').click();ok('straight to a time',until(a,"document.querySelector('#shb input[type=time]')"));look(a,'when');B(a,'להציע לחברים').click();until(a,"/מחכה לתשובה/.test(document.querySelector('#shb').textContent)");L.append(a.url);a.keyboard.press('Escape');a.wait_for_timeout(1800);look(a,'wait')
    b=phone();b.goto(L[0]);until(b,"document.querySelector('.dl .acts')");b.fill('#dc input','אור');b.click('#dc > .go');until(b,"!document.querySelector('#sheet').hidden&&!document.querySelector('#room').hidden");b.wait_for_timeout(400);b.keyboard.press('Escape');ok('the time is on the page',until(b,"/עידן מציע מועד/.test(document.querySelector('#pln').textContent)") and until(a,"/הצעתם/.test(document.querySelector('#pln').textContent)&&!document.querySelector('#pln').hidden"),(b.locator('#pln').inner_text(),a.locator('#pln').inner_text()));look(b,'pln');a.click('#kmore');B(a,'איך זה עובד').click();ok('guide can act',B(a,'לקבוע מועד').count()>0);a.keyboard.press('Escape');a.wait_for_timeout(300);leave(a)
    for i in range(5):
        a.click('#dc .go');until(a,"!document.querySelector('#room').hidden&&document.querySelectorAll('.pk').length>1");L.append(a.url);a.wait_for_timeout(700);leave(a)
    ok('four, and the rest',a.locator('.rw').count()==4 and 'עוד 2 חדרים' in a.locator('.back').inner_text(),a.locator('.back').inner_text());look(a,'list');B(a,'עוד 2','.back').click();ok('all six',a.locator('.rw').count()==6)
    a.locator('.rw button').first.click();ok('may delete what I opened',until(a,"/למחוק את החדר לגמרי/.test(document.querySelector('#shb').textContent)"));look(a,'rm');B(a,'להסיר מהרשימה').click();ok('removed',a.locator('.rw').count()==5);look(a,'undo');B(a,'להחזיר','.back').click();ok('and back',a.locator('.rw').count()==6)
    # חבר עדיין בפנים: לא מוחקים לו
    a.locator('.rw',has_text='עם אור').locator('button').click();until(a,"/יימחק גם אצל אור/.test(document.querySelector('#shb').textContent)");look(a,'rmall');B(a,'לגמרי').click();B(a,'בטוח').click();ok('not while the friend is inside',until(a,"/מישהו נמצא בחדר/.test(document.querySelector('#shb').textContent)"),a.locator('#shb').inner_text());leave(b)
    b.locator('.rw button').first.click();b.wait_for_timeout(900);ok('a guest removes only for himself','לגמרי' not in b.locator('#shb').inner_text());b.keyboard.press('Escape')
    B(a,'בטוח').click();ok('deleted',until(a,"!/עם אור/.test(document.querySelector('.back').textContent)"),a.locator('#shb').inner_text())
    b.goto('about:blank');b.goto(L[0]);ok('the link says so',until(b,"/החדר נמחק/.test(document.querySelector('#dc').textContent)"),b.locator('#dc').inner_text());look(b,'gone');b.goto(U+'/heder/');b.wait_for_timeout(500);ok('and is off his list',b.locator('.rw').count()==0)
    k=phone();k.goto(U+'/heder/');k.fill('#dc input','רון');k.click('#dc .go');until(k,"!document.querySelector('#room').hidden&&document.querySelectorAll('.pk').length>1");k.wait_for_timeout(2500);u=k.url;k2=k.context.new_page();k2.goto(U+'/heder/');k.context.set_offline(False);k.route('**/api/room',lambda r:r.abort());k.evaluate("()=>{const d=Date.now;Date.now=()=>d()+60000}");k.click('#kmore');k.locator('#shb button',has_text='המחברת').click();k.fill('#shb textarea','ישן');k.locator('#shb form button').click();k.wait_for_timeout(1500);k2.wait_for_timeout(47000);k2.reload();k2.wait_for_timeout(600);k2.locator('.rw button').first.click();until(k2,"/לגמרי/.test(document.querySelector('#shb').textContent)");k2.locator('#shb button',has_text='לגמרי').click();k2.locator('#shb button',has_text='בטוח').click();until(k2,"document.querySelector('#sheet').hidden");k.unroute('**/api/room');ok('an old tab cannot bring it back',until(k,"/החדר נמחק/.test(document.querySelector('#dc').textContent)",20000),k.locator('#dc').inner_text());k2.goto('about:blank');k2.goto(u);ok('it stays deleted',until(k2,"/החדר נמחק/.test(document.querySelector('#dc').textContent)"))
    a.goto('about:blank');a.goto(L[1]);until(a,"document.querySelector('#dc > .go')");ok('others are fine',B(a,'לקבוע או להציע מועד','#dc').is_visible(),a.locator('#dc').inner_text());look(a,'mydoor')
    q=phone();q.goto(U+'/');q.goto(U+'/heder/regel/');q.fill('#dc input','נועה');q.click('#dc .go');until(q,"!document.querySelector('#room').hidden&&document.querySelectorAll('.pk').length>1");q.wait_for_timeout(2500);q.goto(U+'/');q.goto(U+'/heder/');q.locator('.rw a').first.click();until(q,"document.querySelector('#dc .up1')");look(q,'one room');q.go_back();ok('back from a room of mine: the list again',until(q,"document.querySelector('.rw a')&&!document.querySelector('#dc .up1')") and q.url.endswith('/heder/'),q.url)
    q.locator('.rw a').first.click();until(q,"document.querySelector('#dc .up1')");q.click('#dc .up1');ok('and by the link',until(q,"document.querySelector('.rw a')&&!document.querySelector('#dc .up1')"));q.locator('.rw a').first.click();until(q,"document.querySelector('#dc > .go')");q.click('#dc > .go');until(q,"!document.querySelector('#room').hidden");q.wait_for_timeout(1500);q.go_back();ok('back from inside: out of the room, to the list',until(q,"document.querySelector('#room').hidden&&document.querySelector('.rw a')"),q.url)
    g=phone(320);g.goto(U+'/heder/');look(g,'320');B(g,'איך זה עובד','#dc').click();look(g,'how320')
    ok('no errors',not errs,errs[:4]);ok('eye',not eye,list(eye.items())[:8])
print('RESULT','all passed' if not bad else bad)
