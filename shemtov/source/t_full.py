# מה שנוסף ב-28.12.2026 אחרי "תתחיל לחשוב מהתחלה": חיפוש, אודות ותקלות, חזרה, קישור חדש, שעון אחר, אפליקציה בתוך אפליקציה, אותיות
import srv,re,json
from playwright.sync_api import sync_playwright
exec(open('tm.py').read().split("words=")[0])
F=[0]
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);F[0]+=not c
srv.start(8133);U='http://localhost:8133'
with sync_playwright() as p:
    br=p.chromium.launch(args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
    er=[]
    def ctx(**k):
        c=br.new_context(**{'viewport':{'width':390,'height':780},'has_touch':True,'timezone_id':'Asia/Jerusalem','locale':'he-IL',**k});c.route('https://www.sefaria.org.il/**',mock)
        c.on('page',lambda g:(g.on('pageerror',lambda e:er.append(str(e))),g.on('console',lambda m:er.append(m.text) if m.type=='error' and 'net::' not in m.text and 'Failed to load' not in m.text else 0)));return c
    c=ctx();g=c.new_page();g.goto(U+'/hipus/')
    def q(t):
        g.fill('#hq',t);g.press('#hq','Enter');g.wait_for_function("t=>document.querySelector('#hst').textContent.includes(t)",arg=t,timeout=9000);return g.inner_text('#hst'),[x.inner_text() for x in g.query_selector_all('.vr .r')],[x.inner_text() for x in g.query_selector_all('.vr mark')],g.query_selector_all('#hr .sl a')
    a=q('ואהבת לרעך כמוך');ok('exact verse',a[1]==['ויקרא יט, יח'],a[:3])
    a=q('כל הנשמה תהלל');ok('psalm 150',a[1]==['תהילים קנ, ו'],a[:2])
    a=q('חנני אלהים כחסדך');ok('psalm numbering is the Hebrew one',a[1]==['תהילים נא, ג'],a[:2])
    a=q('הנה אנכי שלח לכם את אליה');ok('Malachi numbering',a[1]==['מלאכי ג, כג'],a[:2])
    a=q('שמחה');n=int(re.search(r'([\d,]+) פסוקים',a[0])[1].replace(',',''));ok('one word',n>60 and len(a[1])==20 and set(re.sub('[ושהבכלמ]','',m) for m in a[2])<={re.sub('[ושהבכלמ]','','שמחה'),'ח'},(a[0],a[2][:9]))
    g.click('#hr button:has-text("עוד פסוקים")');ok('more verses',len(g.query_selector_all('.vr'))==40)
    g.click('#hk button:has-text("תורה")');g.wait_for_function("document.querySelector('#hst').textContent.includes('בתורה')");ok('Torah only',all(x.inner_text().split()[0] in 'בראשית שמות ויקרא במדבר דברים' for x in g.query_selector_all('.vr .r')));g.click('#hk button:has-text("הכול")')
    a=q('שלוש שנים');ok('other spelling',len(a[1])>=15 and 'כתיב אחר' in a[0],a[0])
    a=q('לב טוב');ok('two words',len(a[1])>=2,a[:2])
    a=q('ה׳ רעי');ok('the Name',a[1][0]=='תהילים כג, א',a[:2])
    a=q('חרוב');ok('stories too',len(a[3])>=1,a[0])
    a=q('אבגדה');ok('nothing found says so','לא מצאנו' in a[0],a[0])
    a=q('חֶסֶד');ok('typed with vowels',len(a[1])==20,a[0])
    g.fill('#hq','hello');g.press('#hq','Enter');g.wait_for_timeout(300);ok('English letters',' בעברית' in g.inner_text('#hst'),g.inner_text('#hst'))
    g.click('summary:has-text("פחד")');g.click('details[open] .btn');g.wait_for_function("document.querySelector('#hst').textContent.includes('אל תירא')");ok('topic word',len(g.query_selector_all('.vr'))==20)
    h=g.query_selector('.vr a.r').get_attribute('href');ok('source link',h.startswith('https://www.sefaria.org.il/Genesis.15.1?'),h)
    g2=c.new_page();g2.goto(U+'/hipus/#q=%D7%A0%D7%97%D7%9E%D7%95%20%D7%A0%D7%97%D7%9E%D7%95');g2.wait_for_selector('.vr');ok('shared search link',g2.inner_text('.vr .r')=='ישעיהו מ, א');g2.close()
    c.set_offline(True);g3=c.new_page();
    try:g3.goto(U+'/hipus/')
    except Exception:pass
    c.set_offline(False);g3.goto(U+'/hipus/');c.set_offline(True);g3.fill('#hq','אור');g3.press('#hq','Enter');g3.wait_for_function("/לא נטען|אור/.test(document.querySelector('#hst').textContent)");c.set_offline(False);g3.wait_for_timeout(100);g3.press('#hq','Enter');g3.wait_for_selector('.vr',timeout=9000);ok('recovers after no reception',1);g3.close()
    # אודות ותקלה
    g.goto(U+'/odot/#takala');g.fill('#tx','הכתב לבן ולא רואים');g.click('#tf button');g.wait_for_function("document.querySelector('#ts').textContent.includes('תודה')");ok('a fault reaches the nonprofit',any('הכתב לבן' in m['Message'] for m in srv.MAIL))
    # אותיות בסיפור
    g.goto(U+'/sipurim/regel/');f=lambda:g.evaluate("parseFloat(getComputedStyle(document.querySelector('.txt p:not(.lgd)')).fontSize)");a=f();g.click('[data-z="1"]');g.click('[data-z="1"]');b=f();g.reload();ok('bigger letters, and remembered',b>a*1.2 and abs(f()-b)<.1,(a,b,f()))
    # שני טלפונים
    A=ctx();B=ctx(timezone_id='America/New_York');a=A.new_page();b=B.new_page();a.goto(U+'/heder/regel/');a.fill('#dc input','אבי');a.click('#dc .go');a.wait_for_selector('#room:not([hidden])');a.wait_for_selector('.pk')
    L=a.url if '#r=' in a.url else a.evaluate('location.href');b.goto(L);b.fill('#dc input','נועה');b.click('#dc .go');b.wait_for_selector('.pk');a.wait_for_function("document.querySelectorAll('#faces .fc').length>1&&!document.querySelector('#faces .none')",timeout=20000)
    a.click('#kmore');ok('sheet is open',a.is_visible('#sheet'));a.go_back();a.wait_for_timeout(200);ok('back closes the sheet and stays in the room',not a.is_visible('#sheet') and a.is_visible('#room'))
    a.click('#kmore');a.click('#shx');a.wait_for_timeout(200);ok('closing leaves no extra step',a.evaluate('!history.state?.sh') and a.is_visible('#room'))
    a.click('#kchat');a.keyboard.press('Escape');a.wait_for_timeout(100);ok('Escape',not a.is_visible('#sheet'));ok('focus returns',a.evaluate("document.activeElement.id")=='kchat',a.evaluate("document.activeElement.id"))
    # מחוץ לישראל
    t=b.evaluate("_t.away(HC=_t.HC.rd(2027,1,6),20*60+30)");ok('time abroad','לפי שעון ישראל (אצלכם 13:30)' in t,t);ok('no note in Israel',a.evaluate("_t.away(_t.HC.rd(2027,1,6),1230)")=='')
    t=b.evaluate("_t.away(_t.HC.rd(2027,1,6),5*60)");ok('another day there','יום שלישי 22:00' in t,t)
    # קישור חדש
    a.click('#kmore');a.click('#shb button:has-text("קישור חדש לחדר")');a.click('#shb .go');b.wait_for_function("document.querySelector('#dc h1')?.textContent==='החדר עבר לקישור חדש'",timeout=15000);ok('the other phone is out, with an explanation','אבי' in b.inner_text('#dc'))
    a.wait_for_selector('#dc .go',state='visible',timeout=15000);N=a.evaluate('location.href');a.click('#dc .go');a.wait_for_selector('.pk');ok('same study in the new room','רגל אחת' in a.inner_text('#bk')+a.inner_text('#page'))
    b.goto('about:blank');b.goto(L);b.wait_for_selector('#dc h1');b.wait_for_timeout(700);ok('the old link shows nothing of it','רגל' not in b.inner_text('#dc p') ,b.inner_text('#dc'))
    # בתוך אינסטגרם
    I=ctx(user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 340.0');i=I.new_page();i.goto(N);i.wait_for_selector('.tip');ok('tip inside Instagram','פתיחה בדפדפן' in i.inner_text('.tip'));ok('no tip in a browser',not a.query_selector('.tip'))
    ok('no errors',not er,er[:4])
print('RESULT','all passed' if not F[0] else f'{F[0]} failed')
