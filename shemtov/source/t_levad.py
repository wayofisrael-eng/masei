# לומדים לבד: כל ארבעים הסיפורים, חמישה צעדים, חזרה, קישור ישר, קריאוּת, ומה נספר
import srv,json
from playwright.sync_api import sync_playwright
from t_eye import JS
import storypages as SP
U='http://localhost:8153';bad=[];eye={}
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
srv.start(8153)
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    def ph(w=390,h=844): g=b.new_context(viewport={'width':w,'height':h},has_touch=True).new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.add_init_script("window.__o=[];window.open=u=>{__o.push(u)}");g.set_default_timeout(6000);return g
    def look(g,n):
        g.wait_for_timeout(150)
        for r,x in g.evaluate(JS): eye.setdefault(x,(r,n))
        if not g.evaluate("document.documentElement.scrollWidth<=innerWidth&&document.querySelector('.lvd').scrollWidth<=innerWidth"): ok('wide '+n,0)
    for w,h in ((320,568),(390,844),(1300,800)):
        g=ph(w,h);g.goto(U+'/sipurim/regel/#levad');g.wait_for_selector('.lvd .go');look(g,f'read {w}');g.screenshot(path=f'lv_{w}_0.png')
        for i in range(4): g.click('.lvd .go')
        look(g,f'order {w}');g.screenshot(path=f'lv_{w}_1.png');ok('no way on before the order',g.locator('.lvd .go').is_hidden())
        n=0
        while g.locator('.lvd .go').is_hidden() and n<20: 
            for q in g.locator('.or button').all(): q.click()
            n+=1
        ok(f'ordered {w}',g.locator('.or [data-ok]').count()==4);g.click('.lvd .go');g.fill('.lvd textarea','סוד שלי');look(g,f'q {w}');g.click('.lvd .go');look(g,f'pick {w}');g.locator('.lvd .tk button').nth(2).click();look(g,f'end {w}');g.screenshot(path=f'lv_{w}_4.png')
        ok('the friend',g.locator('.lvd a.go').get_attribute('href')=='/heder/regel/');g.locator('.lvd button.q').click();t=g.evaluate("decodeURIComponent(__o[0])");ok('the message has the question, not the answer','סוד' not in t and '/sipurim/regel/#levad' in t and 'במשפט אחד' in t and '\\n' not in t and t.count('\n')>4,t)
        ok('nothing written is kept','סוד' not in g.evaluate("JSON.stringify(localStorage)"));g.go_back();g.wait_for_timeout(300);ok('back closes it, to the story',g.locator('.lvd').count()==0 and g.url.endswith('/sipurim/regel/'),g.url);g.click('text=לבד, צעד אחר צעד');ok('and opens again',g.locator('.lvd h2').inner_text()=='כל התורה על רגל אחת');g.keyboard.press('Escape');g.wait_for_timeout(300);ok('Escape',g.locator('.lvd').count()==0)
    print(t)
    import nachpages as NP
    g=ph()
    def run(u,L,a,rtl=''):
        g.goto(U+u);g.wait_for_selector('.lvd .go');tx=''
        while g.locator('.lvd .sg').count() and 'צעד 1 ' in g.locator('.lvd header span').inner_text(): tx+=''.join(g.locator('.lvd .sg').all_inner_texts());g.click('.lvd .go')
        full=''.join(c for y in L for c,_ in y['x']);same=lambda a:''.join(a.split());good=same(tx)==same(full);bt=g.locator('.lvd .bk',has_text='לדלג')
        bt.click() if bt.count() else g.click('.lvd .go')
        good=good and g.locator('.lvd h2').inner_text().replace('\n',' ')==a;g.click('.lvd .go');good=good and g.locator('.lvd .tk button').count()==len(L);g.locator('.lvd .tk button').first.click();good=good and g.locator('.lvd a.go').count()==1
        if not good: ok(u,0,(tx[:80],same(full)[:80]))
    for x in SP.I: d=SP.T[x['id']];run(f'/sipurim/{x["id"]}/#levad',d['z'] or d['o'],x['a'])
    for x in NP.I:
        m=len(x['w'])
        for k in sorted({0,m-1}): run(f'/nachman/{x["id"]}/#levad'+(f'-{k+1}' if k else ''),NP.T[x['id']]['p'][k],NP.NQ[k%3] if k<m-1 else x['a'])
    ok('all forty, and Rabbi Nachman, word for word',1);ok('remembered for the next offer',len(g.evaluate("JSON.parse(localStorage.st_sd)"))==62)
    ok('no errors',not errs,errs[:3])
for k,v in eye.items(): print('EYE',v,k)
print('RESULT',bad or 'all passed','| eye',len(eye))
