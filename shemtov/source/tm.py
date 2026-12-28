from playwright.sync_api import sync_playwright
import pathlib,json
u=pathlib.Path('out/index.html').resolve().as_uri()
T=json.load(open('tanakh.json'))
def mock(route):
    b=route.request.url.split('/texts/')[1].split('?')[0].replace('_',' ')
    if '.' in b: return route.fulfill(json={'versions':[{'text':'פסוק לבדיקה '+b}]},headers={'access-control-allow-origin':'*'})
    route.fulfill(json={'versions':[{'text':T.get(b) or T.get(b.replace(' of ',' Of ')) or T.get({'Song of Songs':'Song of Solomon'}.get(b,b))}]},headers={'access-control-allow-origin':'*'})
words='ארמון מפתח דלת גשר חומה מגדל ספינה אוניה שלג רוח הר יער גן פרח עץ דבש חלב שמן זהב כסף טבעת מלך מלכה שר רופא ילד זקן שכן חבר אורח שוק עיר ירושלים מקדש מזבח שופר כינור תוף שיר ריקוד סעודה בשר דגים מלח תפוח תמר זרע שדה באר נחל אש נר שולחן כסא מיטה חלון גג סולם מראה ספר מכתב קול שינה פנים עיניים ידיים רגליים ראש לב שמלה נעליים כתר עטרה אריה נשר יונה דבורה איל צבי סוס חומוס טלוויזיה מעלית'.split()
with sync_playwright() as p:
    br=p.chromium.launch()
    for w in (320,390,1300):
        pg=br.new_page(viewport={'width':w,'height':844});err=[];pg.on('pageerror',lambda e:err.append(str(e)));pg.route('**/api/v3/texts/**',mock)
        pg.goto(u+'#halom');pg.wait_for_timeout(600)
        for t in ['ראיתי ארמון עם גשר וחומה ואחר כך עליתי בסולם וראיתי כוכבים','חלמתי שאני במעלית עם המנהל שלי ואז נפלתי','פרה אכלה תבואה']:
            pg.fill('#htx',t);pg.click('#hgo')
            try: pg.wait_for_function("!document.querySelector('#hres').textContent.includes('מחפשים בתנ')",timeout=20000)
            except Exception as e: print('timeout')
            pg.wait_for_timeout(300)
            print(w,pg.evaluate("JSON.stringify([document.querySelector('#hres p').textContent,[...document.querySelectorAll('#hres h3')].map(x=>x.textContent),document.documentElement.scrollWidth])"))
        print(err)
        if w==390:
            print('pick',pg.evaluate("(ws)=>ws.map(w=>{const e=_dream.dpick(w);return w+':'+(e?e[4]+e[2]+'.'+e[3]:'-')}).join(' | ')",words+'בבית במטוס ושיניים התינוקת הדלת מלח אחר שלח'.split()))
    br.close()
