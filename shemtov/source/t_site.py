import srv,json,sys
from playwright.sync_api import sync_playwright
exec(open('tm.py').read().split("words=")[0]);srv.start(8124);U='http://localhost:8124';bad=[]
def ok(n,c,x=''): print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
pages=['/','/shem/','/bohrim/','/mishpacha/','/bracha/','/halom/','/azkara/','/seder-azkara/','/kohelet/','/shemot/','/halom/shinayim/','/halom/niftar/','/halom/mayim/','/heder/','/sipurim/','/sipurim/achnai/','/sipurim/sira/','/hatchala/','/madrich/','/heder/avot/','/heder/kamtza/','/404.html']
with sync_playwright() as p:
    br=p.chromium.launch()
    for w in (320,390,1300):
        g=br.new_page(viewport={'width':w,'height':844});er=[];g.on('pageerror',lambda e:er.append(str(e)));g.on('response',lambda r:r.status>=400 and er.append(r.url));g.route('https://www.sefaria.org.il/**',mock)
        for u in pages:
            g.goto(U+u);g.wait_for_timeout(350);n=u.strip('/').replace('/','-') or 'home'
            sw=g.evaluate("[document.documentElement.scrollWidth,innerWidth,document.title]");ok(f'{w} {u}',sw[0]<=sw[1],sw);g.screenshot(path=f's_{w}_{n}.png',full_page=(u in('/','/halom/shinayim/','/halom/')))
        ok(f'{w} no errors',not er,er[:4])
    g=br.new_page(viewport={'width':390,'height':844});er=[];g.on('pageerror',lambda e:er.append(str(e)));g.route('https://www.sefaria.org.il/**',mock)
    g.goto(U+'/');P=lambda:g.evaluate("location.pathname+location.hash")
    g.click('.dr >> text=שולחים ברכה');ok('a link changes the address',P()=='/bracha/',P());ok('and the title','ברכה' in g.title());g.go_back();g.wait_for_timeout(200);ok('back to home',P()=='/' and g.locator('#s-bayit').is_visible(),P())
    g.click('nav >> text=חלום');g.click('#hchips >> text=נחש');g.wait_for_timeout(1200);ok('dream chip',P()=='/halom/#d=%D7%A0%D7%97%D7%A9' and g.locator('#hres article').count()>=2,P())
    g.goto(U+'/halom/niftar/');g.click('text=לכתוב את כל החלום');g.wait_for_timeout(1500);ok('from a dream page to the tool',g.locator('#hres article').count()>=2,g.locator('#hres').inner_text()[:200])
    g.goto(U+'/#k7.1');g.wait_for_timeout(1000);ok('old Kohelet link',g.locator('#kpn').count()==1);g.goto('about:blank');g.goto(U+'/#halom');g.wait_for_timeout(300);ok('old tab link',g.locator('#s-halom').is_visible() and P()=='/halom/',P())
    g.goto(U+'/bracha/');g.fill('#bn','נועם');g.wait_for_timeout(300);L=g.evaluate("decodeURIComponent(document.querySelector('#wa').href)");l=[x for x in L.split() if '#b=' in x][0];ok('blessing link is from the root',l.startswith(U+'/#b='),l);g.goto('about:blank');g.goto(l);g.wait_for_timeout(900);ok('blessing opens',g.locator('#rv').is_visible())
    g.goto(U+'/kohelet/');g.click('#kinv');g.wait_for_timeout(700);ok('Kohelet to the room',g.locator('#door').is_visible() and 'קהלת, פרק' in g.locator('.stp').inner_text(),g.url);ok('no errors',not er,er)
    # בתוך מסגרת באתר העמותה
    g.set_content(f'<iframe src="{U}/" width=380 height=800></iframe>');g.wait_for_timeout(900);f=g.frames[1];ok('in a frame the room opens outside',f.evaluate("document.querySelector('.pn a.cta').target")=='_blank')
print('RESULT',bad or 'all passed')
