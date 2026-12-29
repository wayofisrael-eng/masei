import json,re,base64,subprocess,datetime,os
b=lambda p:base64.b64encode(open(p,'rb').read()).decode()
R='node_modules/@fontsource-variable/rubik/files/rubik-';F='node_modules/@fontsource/frank-ruhl-libre/files/frank-ruhl-libre-'
os.makedirs('f',exist_ok=True)
def sub(src,out,u):
    if not os.path.exists(out): subprocess.check_call(['pyftsubset',src,'--unicodes='+u,'--flavor=woff2','--output-file='+out,'--layout-features=*'])
    return b(out)
css=''
for fam,w,src,rng in [('Rubik','300 900',R+'hebrew-wght-normal.woff2','U+0590-05FF,U+20AA,U+25CC,U+FB1D-FB4F'),('Rubik','300 900',sub(R+'latin-wght-normal.woff2','f/rl.woff2','U+20-7E,U+A0,U+B7,U+2013,U+2014,U+2018-201D,U+2026') and 'f/rl.woff2','U+0020-007E,U+00A0,U+00B7,U+2013-2026')]+[('Frank Ruhl Libre',w,F+f'hebrew-{w}-normal.woff2','U+0590-05FF,U+25CC,U+FB1D-FB4F') for w in (400,500,700,900)]+[('Frank Ruhl Libre',w,sub(F+f'latin-{w}-normal.woff2',f'f/fl{w}.woff2','U+20-3F,U+A0,U+B7,U+2013,U+2014,U+2018-201D,U+2026') and f'f/fl{w}.woff2','U+0020-003F,U+00A0,U+00B7,U+2013-2026') for w in (500,900)]:
    css+=f'@font-face{{font-family:"{fam}";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b(src)}) format("woff2");unicode-range:{rng}}}\n'
H={'Vayechi':'ויחי','Shemot':'שמות','Vaera':'וארא','Bo':'בא','Beshalach':'בשלח','Yitro':'יתרו','Mishpatim':'משפטים','Terumah':'תרומה','Tetzaveh':'תצוה','Ki Tisa':'כי תשא','Vayakhel':'ויקהל','Pekudei':'פקודי','Vayikra':'ויקרא','Tzav':'צו','Shmini':'שמיני','Tazria':'תזריע','Metzora':'מצורע','Achrei Mot':'אחרי מות','Kedoshim':'קדושים','Emor':'אמור','Behar':'בהר','Bechukotai':'בחוקותי','Bamidbar':'במדבר','Nasso':'נשא',"Beha'alotcha":'בהעלותך',"Sh'lach":'שלח','Korach':'קרח','Chukat':'חוקת','Balak':'בלק','Pinchas':'פינחס','Matot':'מטות','Masei':'מסעי','Devarim':'דברים','Vaetchanan':'ואתחנן','Eikev':'עקב',"Re'eh":'ראה','Shoftim':'שופטים','Ki Teitzei':'כי תצא','Ki Tavo':'כי תבוא','Nitzavim':'ניצבים','Vayeilech':'וילך',"Ha'azinu":'האזינו','Bereshit':'בראשית','Noach':'נח','Lech-Lecha':'לך לך','Vayera':'וירא','Chayei Sara':'חיי שרה','Toldot':'תולדות','Vayetzei':'ויצא','Vayishlach':'וישלח','Vayeshev':'וישב','Miketz':'מקץ','Vayigash':'ויגש'}
HO={'*Pesach':'שבת של פסח','*Sukkot Shabbat Chol ha-Moed':'שבת חול המועד סוכות','*Pesach Shabbat Chol ha-Moed':'שבת חול המועד פסח','*Rosh Hashana':'ראש השנה שחל בשבת','*Sukkot':'סוכות שחל בשבת','*Shmini Atzeret':'שמחת תורה שחלה בשבת','*Pesach VII':'שביעי של פסח שחל בשבת','*Yom Kippur':'יום כיפור שחל בשבת'}
p=json.load(open('par.json'));names=[HO[n] if n[0]=='*' else '־'.join(H[x] for x in n.split('|')) for n in p['names']]
st=datetime.date(1920,1,3).toordinal();assert datetime.date(1920,1,3).weekday()==5
js=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
D=json.load(open('data.json'));D['names']=[x[:8]+[x[9]]+([x[10]] if len(x)>10 else []) for x in json.load(open('names_v3.json'))];V3=json.load(open('v3.json'));D.update({k:V3[k] for k in ('ot','yr','cr','tm','top')});PUB=os.environ.get('PUB')=='1'
hc=re.search(r'const HC=\(\(\)=>.*?\}\)\(\);',open('hd_test.js').read(),re.S)[0]
t=open('src/app.html').read().replace('/*FONTS*/',css+':root{--mn:url("data:image/jpeg;base64,'+b('src/../moon.jpg')+'")}',1).replace('url(/*MOON*/)','var(--mn)')
app=open('src/app.js').read().replace('/*HC*/','\n'+hc+'\n').replace('/*MATCH*/',open('src/match.js').read())
SRC=json.load(open('src.json'));KQD=SRC.pop('KQ');FAM=json.load(open('fam.json'));PN=json.load(open('parnames_v3.json'));SRC['HL']=json.loads(re.sub('יְהֹ?וָה','יְיָ',json.dumps(json.load(open('dream_v4.json')),ensure_ascii=False)))
app=app.replace('/*PICK*/',open('src/pick.js').read()).replace('/*KOH*/',open('src/koh_app.js').read()).replace('/*V3*/',open('src/v3.js').read()+open('src/faces.js').read()+open('src/azk.js').read()+open('src/dream5.js').read())
t=t.replace('const D=/*DATA*/;','const D=/*DATA*/;const SRC='+js(SRC)+',FAM='+js(FAM)+',PN='+js(PN)+';')
for k,v in [('/*KQ*/',open('src/kohelet.js').read().replace('/*KQD*/',js(KQD))),('/*DATA*/',js(D)),('/*PAR*/',js({'names':names,'idx':''.join(chr(48+i) for i in p['lst']),'start':st})),('/*APP*/',app)]: t=t.replace(k,v,1)
import scene as SCN,pics as PC
LZ=lambda k:PC.of(k)[0].replace(' decoding',' loading="lazy" decoding')
for k,v in (('css',SCN.CSS+'.art{max-width:560px;border-radius:26px;overflow:hidden;margin:0 0 22px;box-shadow:0 14px 34px #0005}.art svg,.art img{display:block;width:100%;height:auto}'),('far',SCN.far()),('home',SCN.scene()),('stories',LZ('t-stories')),('family',LZ('t-family')),('dream',LZ('t-dream'))):
    assert '/*SC:%s*/'%k in t,k;t=t.replace('/*SC:%s*/'%k,v)
os.makedirs('out',exist_ok=True);open('out/pub.html' if PUB else 'out/index.html','w').write(t);print(len(t.encode())//1024,'KB')
