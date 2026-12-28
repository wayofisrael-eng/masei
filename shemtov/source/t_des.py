import srv
from playwright.sync_api import sync_playwright
srv.start(8177);U='http://localhost:8177'
with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h in ((320,640),(390,844),(768,1024),(1000,700),(1440,900)):
        g=b.new_context(viewport={'width':w,'height':h}).new_page()
        for u in ('/','/heder/','/sipurim/','/sipurim/gamzu/','/hipus/','/odot/','/halom/','/shem/'):
            g.goto(U+u);g.wait_for_timeout(350);o=g.evaluate('document.documentElement.scrollWidth-innerWidth')
            if o>0:print('overflow',w,u,o)
        if w in(320,768,1000):
            g.goto(U+'/heder/');g.wait_for_timeout(400);g.screenshot(path=f'w{w}.png')
    g.goto(U+'/');g.fill('#hsq','לב טוב');g.press('#hsq','Enter');g.wait_for_timeout(1500);print(g.url,g.locator('main,body').first.inner_text()[:260].replace('\n',' | '))
    g.goto(U+'/');g.screenshot(path='wh.png',full_page=True);g.goto(U+'/hipus/');g.locator('.tg summary').nth(4).click();g.wait_for_timeout(200);g.screenshot(path='wt.png')
