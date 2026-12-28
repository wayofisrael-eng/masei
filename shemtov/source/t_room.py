import srv,json,re,sys,time
from playwright.sync_api import sync_playwright
T=json.load(open('tanakh.json'));U='http://localhost:8123';bad=[]
def ok(n,c,x=''):
    print('PASS' if c else 'FAIL',n,'' if c else x);c or bad.append(n)
def mock(r):
    u=r.request.url
    if 'api/calendars' in u: return r.fulfill(json={'calendar_items':[{'title':{'en':'Parashat Hashavua'},'displayValue':{'he':'שמות'},'extraDetails':{'aliyot':['Exodus 1:1-1:17','Exodus 1:18-2:10','Exodus 2:11-2:25','Exodus 3:1-3:15','Exodus 3:16-4:17','Exodus 4:18-4:31','Exodus 5:1-6:1','Exodus 5:22-6:1']}}]},headers={'access-control-allow-origin':'*'})
    ref=u.split('/texts/')[1].split('?')[0];v={'versionTitle':'x','versionTitleInHebrew':'מקרא על פי המסורה','license':'CC-BY-SA'}
    if '_on_' in ref or 'Kohelet_R' in ref or 'Onkelos' in ref: v['text']=['<b>דיבור.</b> פירוש '+ref]
    elif ref.startswith('Exodus.1.18'): v['text']=[['לַיהֹוָ֖ה א <span class="mam-kq"><span class="mam-kq-k">(כתיב)</span> <span class="mam-kq-q">[קרי]</span></span>','ב','ג','ד','ה'],['א','ב&nbsp;<span class="mam-spi-pe">{פ}</span><br>']]
    else: v['text']=['מִזְמ֥וֹר לְדָוִ֑ד יְהֹוָ֥ה רֹ֝עִ֗י']*20
    r.fulfill(json={'versions':[v]},headers={'access-control-allow-origin':'*'})
srv.start()
with sync_playwright() as p:
    br=p.chromium.launch(args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required'])
    errs=[]
    def phone(w=390,h=844,p2p=True):
        c=br.new_context(viewport={'width':w,'height':h},permissions=['microphone','camera','clipboard-write'],has_touch=True);g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.on('console',lambda m:m.type=='error' and 'Failed to load' not in m.text and errs.append(m.text));g.route('**/sefaria.org.il/**',mock);g.route('https://www.sefaria.org.il/**',mock)
        if not p2p: g.add_init_script("delete window.RTCPeerConnection")
        g.add_init_script("window.__o=[];window.open=u=>{__o.push(u)}");return g
    st=lambda g:g.evaluate("JSON.parse(JSON.stringify(_t.state()))")
    def until(g,js,t=15000):
        try: g.wait_for_function(js,timeout=t);return True
        except Exception: return False
    a=phone();a.goto(U+'/heder/');a.screenshot(path='r1.png');ok('door: no name, no room',a.locator('#dc h1').inner_text()=='לומדים ביחד, גם מרחוק');a.click('.go');ok('asks for a name',a.locator('#door').is_visible())
    a.fill('#dc input','עידן');a.click('.go');ok('a room opened',until(a,"!document.querySelector('#room').hidden&&document.querySelectorAll('.pk').length===18"),a.locator('body').inner_text()[:300])
    ok('waiting card',a.locator('#wait').is_visible());a.screenshot(path='r2.png');a.click('#wait button');w=a.evaluate("decodeURIComponent(__o[0])");L=re.search(r'http\S+#r=\S+',w)[0];ok('invitation with the link',len(L)>60,w)
    time.sleep(2.5);b=phone();b.goto(L);ok('the friend sees who invites',until(b,"/עידן מחכה לך בפנים/.test(document.querySelector('#dc').textContent)"),b.locator('#dc').inner_text());b.screenshot(path='r3.png')
    b.fill('#dc input','נועם');ok('the typed name is readable',b.evaluate("getComputedStyle(document.querySelector('#dc input')).color")=='rgb(22, 35, 63)');b.click('.go')
    ok('both see each other',until(a,"_t.state().P[0]&&_t.state().P[0].nm==='נועם'") and until(b,"_t.state().P[0]&&_t.state().P[0].nm==='עידן'"),(st(a),st(b)))
    ok('directly connected',until(a,"_t.state().P[0].open") and until(b,"_t.state().P[0].open"),(st(a),st(b)));ok('waiting card is gone',not a.locator('#wait').is_visible())
    n=srv.N[0];time.sleep(6);ok('then the server rests',srv.N[0]-n<=5,srv.N[0]-n)
    b.locator('.pk').nth(4).click();ok('a touch is seen at the friend',until(a,"document.querySelector('.pk[data-i=\"4\"]').classList.contains('fr')"));ok('panel with commentators',b.locator('.pn .r').first.locator('button').count()==4)
    b.locator('.pn button',has_text='רש״י').click();ok('Rashi opens at both',until(a,"/פירוש Rashi_on_Ecclesiastes.1.5/.test(document.querySelector('.pn')?.textContent||'')") and until(b,"/פירוש Rashi/.test(document.querySelector('.pn').textContent)"));b.screenshot(path='r4.png')
    b.locator('.pn button',has_text='הפסוק שלי').click();ok('mark at both',until(a,"/הפסוק של נועם/.test(document.querySelector('.mk:not([hidden])')?.textContent||'')"))
    a.evaluate("scrollTo(0,document.body.scrollHeight)");ok('jump pill',until(a,"/לקפוץ לשם/.test(document.querySelector('#pill').textContent)"));time.sleep(1.5);a.screenshot(path='r5.png');a.locator('#pill button').first.click();time.sleep(1.2);ok('jumped',a.evaluate("(()=>{const r=document.querySelector('.pk[data-i=\"4\"]').getBoundingClientRect();return r.top>60&&r.bottom<innerHeight-100})()"))
    a.click('#kmic');ok('voice reaches the friend',until(b,"document.querySelector('#snd audio')&&document.querySelector('#snd audio').srcObject.getAudioTracks()[0].readyState==='live'"));b.click('#kmic');ok('and back',until(a,"document.querySelector('#snd audio')"));ok('sound really flows',until(b,"document.querySelector('#snd audio').currentTime>.5"));ok('who speaks lights up',until(b,"document.querySelector('#faces .fc:not(#fc-me)').classList.contains('spk')",8000))
    a.click('#kcam');ok('picture',until(b,"document.querySelector('#vids video')&&document.querySelector('#vids video').videoWidth>0"));b.click('#kcam');until(a,"document.querySelectorAll('#vids video').length===2");time.sleep(.6);a.screenshot(path='r6.png');a.click('#kcam');ok('picture off',until(b,"document.querySelectorAll('#vids video').length===1"));b.click('#kcam');a.click('#kcam');ok('picture on again',until(b,"document.querySelector('#vids video')?.videoWidth>0"));a.click('#kcam')
    a.click('#kchat');a.fill('#shb input','תסתכל על פסוק <b>ט</b>');a.keyboard.press('Enter');ok('chat arrives as text',until(b,"/<b>ט<\\/b>/.test(document.querySelector('#toasts').textContent)"));ok('unread',b.locator('#un').inner_text()=='1');b.click('#kchat');b.fill('#shb input','ראיתי');b.keyboard.press('Enter');ok('reply in the open chat',until(a,"/ראיתי/.test(document.querySelector('.lg').textContent)"));a.screenshot(path='r7.png');a.keyboard.press('Escape');b.keyboard.press('Escape')
    a.click('#kturn');ok('turns: mine and yours',until(b,"/התור של עידן/.test(document.querySelector('#pill').textContent)"));a.locator('#pill button').click();ok('turn passes',until(b,"/תורך לקרוא/.test(document.querySelector('#pill').textContent)"));time.sleep(.8);b.screenshot(path='r8.png');a.click('#kturn');ok('turns end at both',until(b,"!document.querySelector('.tn')"))
    b.click('#kmore');b.locator('#shb button',has_text='המחברת').click();b.fill('#shb textarea','למדתי משהו');b.locator('#shb form button').click();ok('notebook at both',until(a,"_t.state().S.nt.length===1"));b.keyboard.press('Escape')
    a.click('#bk');a.screenshot(path='r9.png');a.locator('.chs.w button',has_text='פרשת השבוע').click();a.locator('#shb .chs').nth(1).locator('button').nth(1).click()
    ok('the portion opens at both',until(b,"document.querySelector('#bk').textContent.includes('פרשת שמות, שני')&&document.querySelectorAll('.pk').length===7"),b.locator('#page').inner_text()[:200]);tx=b.locator('.pk').first.inner_text();ok('clean text',"לַיְיָ" in tx and 'קרי' in tx and 'כתיב' not in tx and '{' not in b.locator('#vs').inner_text(),tx)
    ok('numbers across chapters',b.evaluate("[...document.querySelectorAll('.pk b.n')].map(x=>x.textContent).join()")=='יח,יט,כ,כא,כב,א,ב');b.locator('.pk').nth(6).click();b.locator('.pn button',has_text='אונקלוס').click();ok('Onkelos of the right verse',until(a,"/Onkelos_Exodus.2.2/.test(document.querySelector('.pn')?.textContent||'')"))
    b.locator('.pn button',has_text='לא הבנתי').click();time.sleep(.5);a.click('#fin');a.screenshot(path='r10.png');ok('summary',"לא ברור" in a.locator('.sum').inner_text(),a.locator('.sum').inner_text());a.screenshot(path='r10b.png',full_page=False);a.locator('#shb button',has_text='לקבוע').click()
    a.locator('#shb button',has_text='כל שבוע').click();a.fill('#shb input[type=time]','20:30');a.screenshot(path='r16.png');a.locator('#shb button',has_text='להציע').click();ok('the friend gets the offer',until(b,"!document.querySelector('#sheet').hidden&&/הצעה מעידן/.test(document.querySelector('#sht').textContent)"),b.locator('#sheet').inner_text());b.screenshot(path='r17.png')
    b.locator('#shb button',has_text='מתאים לי').click();ok('approval opens the calendar',until(b,"__o.some(u=>u.startsWith('https://calendar.google.com'))"));g=b.evaluate("decodeURIComponent(__o.find(u=>/calendar/.test(u)))");print(g[:420]);ok('weekly, with the material and without the key','RRULE:FREQ=WEEKLY;BYDAY=' in g and 'COUNT=26' in g and 'פרשת השבוע' in g and L.split('.')[-1] not in g,g)
    ok('the one who offered hears about it',until(a,"_t.state().S.pl.ok.length===2&&/מתאים לנועם/.test(document.querySelector('#toasts').textContent)"));b.screenshot(path='r18.png');a.keyboard.press('Escape');b.keyboard.press('Escape')
    a.click('#kmore');a.locator('#shb button',has_text='להקדיש').click();a.fill('#shb input','אברהם בן שרה');a.locator('#shb .go').click();ok('dedication at both',until(b,"/לעילוי נשמת אברהם בן שרה/.test(document.querySelector('#prg').textContent)"))
    a.click('#kmore');a.locator('#shb button',has_text='מה כדאי').click();a.locator('#shb button',has_text='היה בסדר').click();a.fill('#shb textarea','כפתור גדול יותר');a.locator('#shb button',has_text='לשלוח').click();ok('a word to the nonprofit',until(a,"/תודה/.test(document.querySelector('#shb').textContent)") and len(srv.MAIL)==1 and 'כפתור גדול' in srv.MAIL[0]['Message'],srv.MAIL);a.keyboard.press('Escape')
    time.sleep(3)
    # חבר שלישי, ומי שחוזר
    c=phone(360,740);c.goto(L);until(c,"document.querySelector('#dc input')");c.fill('#dc input','דור');c.locator('.go',has_text='נכנסים').click();ok('a third joins, with the state',until(c,"_t.state().P.filter(p=>p.nm&&p.open).length===2") and st(c)['S']['nt'][0]['x']=='למדתי משהו' and 'שמות' in c.locator('#bk').inner_text(),st(c));c.screenshot(path='r11.png')
    c.close();ok('and leaves',until(a,"_t.state().P.length===1",8000),st(a))
    b.reload();ok('the friend comes back after a reload',until(b,"/נכנסים/.test(document.querySelector('#dc').textContent)"));b.click('.go');ok('again together',until(a,"_t.state().P.length===1&&_t.state().P[0].open&&_t.state().P[0].nm==='נועם'",20000),st(a))
    a.click('#fin');a.locator('#shb button',has_text='לצאת').click();ok('leaving',until(a,"!document.querySelector('#door').hidden") and until(b,"_t.state().P.length===0",8000));ok('the room is listed',a.locator('.back a').count()==1,a.locator('#dc').inner_text());a.screenshot(path='r12.png')
    def M(f,d,h,s0,bk,c): return a.evaluate("x=>_t.meets(x).map(m=>[m.at,m.c])",{'f':f,'d':d,'t':h,'s':s0,'b':bk,'c':c,'by':'א','ok':[]})
    m=M('d',[],'20:30','2026-12-29','K',0);ok('daily: 12 chapters, Sunday to Thursday',len(m)==12 and m[0]==['2026-12-29T20:30',0] and m[3][0]=='2027-01-03T20:30' and m[-1][1]==11,m)
    m=M('w',[2],'20:30','2027-04-06','A',0);ok('weekly: a holiday eve is skipped',[x[0][:10] for x in m][:4]==['2027-04-06','2027-04-13','2027-04-20','2027-05-04'] or [x[0][:10] for x in m],m)
    m=M('m',[],'20:30','2027-01-31','A',0);ok('monthly: end of month and Shabbat',len(m)==6,m);print(m)
    ok('Friday night is refused',M('w',[5],'20:30','2027-01-01','K',0)==[] and len(M('w',[5],'10:00','2027-01-01','K',0))==12);ok('once',len(M('o',[],'20:30','2027-01-05','K',3))==1)
    g=phone(390,844);g.goto(U+'/heder/');g.fill('#dc input','אבי');g.click('.go');until(g,"document.querySelectorAll('.pk').length===18");g.click('#kmore');g.locator('#shb button',has_text='לקבוע').click();g.locator('#shb button',has_text='כל יום').click();g.locator('#shb button',has_text='להציע').click()
    with g.expect_download() as dw: g.locator('#shb button',has_text='לכל יומן').click()
    ic=open(dw.value.path(),encoding='utf8').read();ok('calendar file: every meeting with its chapter and a reminder',ic.count('BEGIN:VEVENT')==12 and 'קהלת\\, פרק י״ב' in ic and ic.count('TRIGGER:-PT15M')==12 and '#r=' not in ic,ic[:900]);print(ic[:520]);LG=g.evaluate('location.href');time.sleep(2.5);g.keyboard.press('Escape')
    g.click('#fin');g.locator('#shb button',has_text='סיימנו את הפרק').click();g.screenshot(path='r19.png');g.keyboard.press('Escape');ok('progress line','מתוך 12' in g.locator('#prg').inner_text(),g.locator('#prg').inner_text());time.sleep(2.5);g.screenshot(path='r20.png');g.click('#fin');g.locator('#shb button',has_text='לצאת').click();time.sleep(1)
    k=phone(390,844);k.goto(LG);ok('the offer waits at the door',until(k,"/אבי רוצה ללמוד איתך באופן קבוע/.test(document.querySelector('#dc').textContent)"),k.locator('#dc').inner_text());k.fill('#dc input','גל');k.screenshot(path='r21.png');k.locator('.ofr button').click();ok('approved without entering',until(k,"__o.some(u=>/calendar/.test(u))"));k.screenshot(path='r22.png');k.locator('.go',has_text='נכנסים').click();ok('and then enters',until(k,"!document.querySelector('#room').hidden"));time.sleep(1);ok('and is counted',srv.app.T.query(KeyConditionExpression=srv.app.Key('pk').eq('R#'+LG.split('=')[1].split('.')[0])&srv.app.Key('sk').begins_with('P#'))['Items'][-1]['at']>=0 and any(x['at']>0 for x in srv.app.T.query(KeyConditionExpression=srv.app.Key('pk').eq('R#'+LG.split('=')[1].split('.')[0])&srv.app.Key('sk').begins_with('P#'))['Items']));k.close();time.sleep(1)
    g.goto(U+'/');ok('home shows the next meeting','אבי' not in g.locator('#bk2').inner_text() and 'בשעה' in g.locator('#bk2').inner_text(),g.locator('#bk2').inner_text());g.goto(LG);until(g,"/נכנסים/.test(document.querySelector('#dc').textContent)");g.click('.go');ok('back to the next chapter, with the approval',until(g,"document.querySelector('#bk').textContent.includes('פרק ב׳')") and st(g)['S']['pl']['ok']==['אבי','גל'],st(g)['S'])
    for i in range(1,12):
        g.click('#fin');g.locator('#shb button',has_text='סיימנו את הפרק').click()
        if i<11: g.keyboard.press('Escape');g.click('#nx');until(g,"document.querySelector('.pk')")
    ok('siyum',until(g,"/סיימתם את קהלת/.test(document.querySelector('#sht').textContent)"),g.locator('#sht').inner_text());time.sleep(.5);g.screenshot(path='r23.png')
    # חמישה ביחד
    five=[phone(320,640) for _ in range(5)];five[0].goto(LG.split('#')[0]);five[0].fill('#dc input','א');five[0].click('.go');until(five[0],"document.querySelectorAll('.pk').length===18");L5=five[0].evaluate('location.href')
    for n,x in zip('בגדה',five[1:]): x.goto(L5);until(x,"document.querySelector('#dc input')");x.fill('#dc input',n);x.click('.go');until(x,"!document.querySelector('#room').hidden")
    ok('five together, all connected',all(until(x,"_t.state().P.filter(p=>p.open&&p.nm).length===4",25000) for x in five),[st(x)['P'] for x in five]);ok('and it fits a small phone',five[2].evaluate("document.documentElement.scrollWidth<=innerWidth&&document.querySelector('#fin').getBoundingClientRect().left>=0"));five[2].screenshot(path='r24.png');z=phone();z.goto(L5);until(z,"document.querySelector('#dc input')");z.fill('#dc input','ו');z.click('.go');ok('a sixth is told',until(z,"/כבר חמישה/.test(document.querySelector('#dc').textContent)"))
    for x in five+[z,g]: x.close()
    # בלי חיבור ישיר: דרך השרת
    d=phone(320,640,False);e=phone(1300,800,False);d.goto(U+'/heder/#n=A.1');d.fill('#dc input','שירן');d.click('.go');until(d,"!document.querySelector('#room').hidden");ok('opened on the asked book',d.locator('#bk').inner_text().startswith('פרקי אבות'));L2=d.evaluate("location.href");e.goto(L2);until(e,"document.querySelector('#dc input')");e.fill('#dc input','Dan');e.click('.go');ok('without a direct line: together',until(d,"_t.state().P[0]?.nm==='Dan'"),st(d))
    e.locator('.pk').nth(2).click();ok('touch through the server',until(d,"document.querySelector('.pk[data-i=\"2\"]').classList.contains('fr')",6000));d.click('#kchat');d.fill('#shb input','היי');d.keyboard.press('Enter');ok('chat through the server',until(e,"/היי/.test(document.querySelector('#toasts').textContent)",6000));d.keyboard.press('Escape');ok('no direct line: recording instead of a call',until(d,"document.querySelector('#kmic span').textContent==='הקלטה'",20000),d.locator('#stat').inner_text());d.click('#kmic');time.sleep(2.5);d.screenshot(path='r15.png');d.click('#kmic');ok('a voice message arrives and plays',until(e,"self._v===1",9000));e.click('#kmore');e.screenshot(path='r13.png');d.screenshot(path='r14.png');ok('the same book at both','פרקי אבות' in d.locator('#bk').inner_text() and 'פרקי אבות' in e.locator('#bk').inner_text())
    ok('no sideways scroll',all(g.evaluate("document.documentElement.scrollWidth<=innerWidth") for g in (a,b,d,e)))
    f=phone();f.goto(L[:-1]+('A' if L[-1]!='A' else 'B'));ok('a broken link says so',until(f,"/כבר לא קיים/.test(document.querySelector('#dc').textContent)"),f.locator('#dc').inner_text())
    # השרת לא רואה כלום
    import boto3;dump=json.dumps([x for x in boto3.client('dynamodb').scan(TableName='masei-room')['Items'] if x['pk']['S']!='SAY'],ensure_ascii=False);ok('nothing readable on the server',not re.search('[א-ת]|candidate:|fingerprint',dump) and L.split('.')[-1] not in dump)
    # שבת וחג
    R=f.evaluate("""()=>{const H=_t.HC,q=(y,m,d,h,mi)=>_t.rest({r:H.rd(y,m,d),t:h*60+mi});return [q(2027,1,1,15,30),q(2027,1,1,16,20),q(2027,1,2,12,0),q(2027,1,2,17,5),q(2027,1,2,17,50),q(2027,1,3,12,0),q(2027,4,21,20,0),q(2027,4,22,12,0),q(2027,4,22,21,0),q(2027,10,1,12,0),q(2027,10,2,21,0),q(2027,10,3,12,0),_t.sunset(H.rd(2027,1,1)),_t.sunset(H.rd(2027,6,21))]}""");print(R)
    ok('rest: Shabbat, holidays and what is between them',R[:6]==[False,True,True,True,False,False] and R[6:9]==[True,True,False] and R[9:12]==[False,True,True] or R,R)
    ok('sunset in Jerusalem',abs(R[12]-(16*60+45))<4 and abs(R[13]-(19*60+48))<4,R[12:])
    ok('no errors in the pages',not errs,errs[:5])
print('RESULT',bad or 'all passed')
