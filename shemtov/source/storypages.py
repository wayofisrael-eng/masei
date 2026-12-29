# דפי הסיפורים, רשימת הסיפורים והדף "אף פעם לא למדתי". הסיפורים כלשונם; הכותרות, משפטי הפתיחה והשאלות שלנו
import json,html,urllib.parse
E=html.escape
J=json.load(open('stories.json'));I,T=J['i'],J['t'];LIB=json.load(open('lib.json'))
import pics as PC
# הסיפור הראשון מצויר: ארבע תמונות, ולכל אחת הקטע שלה. הנוסח מחולק, ולא משתנה: בדיקה בסוף
def cutat(l,marks):
    import re
    N='[\u0591-\u05c7]*';o=[]
    R=[re.compile(r'(?:^|(?<= ))(?='+''.join(c+N if c!=' ' else ' ' for c in m)+')') for m in marks]
    for n,y in enumerate(l):
        P=[[]]
        for c,k in y['x']:
            at=sorted({m.start() for r_ in R for m in r_.finditer(c) if n})+[len(c)];a=0
            for z in at:
                if c[a:z]: P[-1].append([c[a:z],k])
                if z<len(c): P.append([])
                a=z
        o+=[{'r':y['r'],'x':p,'k':str(n)+['','b','c'][q]} for q,p in enumerate(P)]
    assert ''.join(c for y in o for c,_ in y['x'])==''.join(c for y in l for c,_ in y['x']);return o
for z_ in 'zo': T['regel'][z_]=cutat(T['regel'][z_],['בא ','ואידך '])
assert [len(T['regel'][z]) for z in 'zo']==[4,4],T['regel']
for k_ in T:
    if PC.of(k_): T[k_]['p']=PC.of(k_)
DS={'regel':['אדם עומד על רגל אחת לפני שמאי','שמאי דוחף אותו באמת הבניין','הוא בא לפני הלל, והלל עונה לו','הוא יוצא ללמוד']}
def solo(n,f):
    x=I[n];nx=I[(n+1)%len(I)];return json.dumps({**{k:x[k] for k in ('id','t','q','a','src')},'f':f,'n':[nx['id'],nx['t']],**({'ds':DS[x['id']]} if x['id'] in DS else {})},ensure_ascii=False).replace('</','<\\/')
BOOKS=[('kohelet','קהלת','ספר קהלת, פרק אחד בכל פעם','תנ״ך'),('avot','פרקי אבות','משניות קצרות על איך לחיות עם אנשים','משנה'),('parasha','פרשת השבוע','הפרשה של השבוע, עלייה אחת בכל פעם','תורה'),('tehilim','תהילים','פרק אחד, עם רש״י ומפרשים','תנ״ך'),('mishlei','משלי','משפטים קצרים שאפשר לדבר עליהם שעה','תנ״ך'),('midrash','אגדה ומדרש','מדרש רבה, תנחומא, עין יעקב ועוד','ספרי האגדה'),('nachman','סיפורי רבי נחמן','סיפורי מעשיות ומשלים קצרים, כלשונם','ברסלב'),('musar','מוסר וחסידות','מסילת ישרים, ליקוטי מוהר״ן, אורחות צדיקים ועוד','ספרי מוסר')]
CSS='''.cvr{border-radius:24px;overflow:hidden;line-height:0;margin:6px 0 18px;box-shadow:0 12px 34px #0006}.pic{display:block;width:100%;height:auto}.pnl{border-radius:16px;overflow:hidden;line-height:0;margin:16px 0 8px}.sp .go:not(.q){background:linear-gradient(#ffe48c,#ffc633) #ffd257;color:#16163a;font-weight:700;border-radius:16px;box-shadow:0 5px 0 #b9780f}.toc li a.wp{grid-template-columns:104px minmax(0,1fr)}.toc .th{border-radius:12px;overflow:hidden;line-height:0;align-self:start}@media(min-width:760px){.toc li a.wp{grid-template-columns:150px minmax(0,1fr) 130px}}
.lvd{position:fixed;inset:0;z-index:50;overflow:auto;background:linear-gradient(#0d1236,#2a2362 45%,#4a2f68) #2a2362;color:var(--moon);display:flex;flex-direction:column}.lvd header{position:sticky;top:0;z-index:2;background:#0d1236;display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:10px;align-items:center;padding:calc(8px + env(safe-area-inset-top)) 12px 8px;font-size:14px}.lvd .x{background:none;color:var(--moon);width:44px;padding:0;font-size:20px}.dt{display:flex;gap:5px}.dt i{flex:1;height:6px;border-radius:9px;background:#ffffff30}.dt i.on{background:#ffd257}.dt i.at{background:#fff}
.lvd .m{flex:0 1 auto;width:min(100%,620px);margin:auto;padding:14px 16px 20px}.lvd h2{font-size:clamp(28px,7.6vw,38px);line-height:1.15;margin:4px 0 10px;outline:0}.lvd p{max-width:none}.lvd .pnl{margin:0 0 12px;border-radius:20px;box-shadow:0 10px 30px #0006}.lvd .c{background:var(--klaf);color:var(--ink);border-radius:20px;padding:14px 18px}.sg{font:500 calc(clamp(22px,6vw,27px)*var(--z,1))/1.6 "Frank Ruhl Libre",David,serif;margin:0}.sg .e,.lgd .e{color:#4a5873;font-weight:400}.sg .h,.lgd .h{color:#0d6847}.lvd .lgd{font-size:14px;color:#53607a;margin:10px 0 0;padding-top:8px;border-top:1px solid #16233f22}.lvd .c small{color:#53607a}.lvd .s{font-size:15px;margin:10px 0 0}.lvd .big{font:400 19px/1.5 Rubik,Arial;margin:14px 0 0}
.lvd footer{position:sticky;bottom:0;background:linear-gradient(#2a236200,#2a2362 30%);display:flex;gap:10px;justify-content:center;padding:22px 16px calc(14px + env(safe-area-inset-bottom));width:min(100%,620px);margin:auto}.lvd .go{flex:1;display:flex;align-items:center;justify-content:center;text-decoration:none;min-height:58px;border-radius:16px;font:700 20px Rubik,Arial;color:#16163a;background:linear-gradient(#ffe48c,#ffc633) #ffd257;box-shadow:0 5px 0 #b9780f}.lvd .go[hidden]{display:none}.lvd .bk{background:#ffffff1c;color:var(--moon);min-height:58px;border-radius:16px}
.or{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}.or button{position:relative;padding:0;border-radius:16px;overflow:hidden;line-height:0;background:#1b1a45;border:3px solid transparent}.or button[data-ok]{border-color:#ffd257}.or button b{position:absolute;top:6px;inset-inline-start:6px;width:32px;height:32px;border-radius:50%;background:#ffd257;color:#16163a;font:700 18px/32px Rubik}.or .no{animation:no .35s}@keyframes no{25%{transform:translateX(-7px)}75%{transform:translateX(7px)}}.lvd .st{font-size:19px;min-height:58px;margin-top:14px}.lvd textarea{width:100%;font:400 18px/1.5 Rubik,Arial;border-radius:16px;padding:14px;background:#fffdf4;color:#16233f;border:0;color-scheme:light}
.lvd textarea::placeholder{color:#53607a;opacity:1}.lvd .tk{display:grid;gap:10px}.lvd .tk button{background:var(--klaf);color:var(--ink);text-align:start;justify-content:start;border-radius:16px;padding:12px 16px;border:3px solid transparent}.lvd .tk button.on{border-color:#ffd257}.lvd .tk .sg{font-size:21px;line-height:1.5}.lvd .sc{margin-top:-46px;max-width:380px}.lvd .off{overflow:hidden}.lvd .r{display:grid;gap:12px;margin-top:16px}.lvd .r .q{display:flex;align-items:center;justify-content:center;text-align:center;min-height:54px;padding:8px 14px;border-radius:16px;background:#ffffff17;color:var(--moon);text-decoration:none;font:500 17px Rubik,Arial;box-shadow:inset 0 0 0 1.5px #ffffff40}.lvd .o{margin-top:20px;font-size:16px;line-height:1.5}.lvd .o a{color:var(--oil)}@media(min-width:760px){.lvd footer{background:none}}@media(prefers-reduced-motion:reduce){.or .no{animation:none}}
.sp{max-width:760px;margin:auto;padding:26px max(5vw,16px) 50px}.sp h1{font-size:clamp(38px,10.5vw,60px);font-weight:900}.sp h2{font-size:clamp(26px,6.6vw,32px);margin:36px 0 8px}.sp .lead{font-size:20px;line-height:1.55;margin-top:12px}.sp .up{display:inline-block;color:var(--oil);text-decoration:none;font-size:16px;padding:8px 0}
.sp .row{margin-top:16px}.sp .go{min-height:56px;font-size:18px}.sp .txt{background:var(--klaf);color:var(--ink);border-radius:20px;padding:18px 20px;margin-top:22px}.az{display:flex;gap:8px;margin-top:18px}.az button{min-height:44px;width:58px;padding:0}.sp .txt p{font:500 calc(clamp(21px,5.7vw,25px)*var(--z,1))/1.75 "Frank Ruhl Libre",David,serif;margin:0 0 12px;max-width:none}.sp .txt .e{color:#4a5873;font-weight:400}.sp .txt .h{color:#0d6847}.sp .txt .lgd{font:400 15px/1.6 Rubik,Arial;border-bottom:1px solid #16233f22;padding-bottom:10px;margin-bottom:14px;color:#53607a}.sp .txt .lgd b{color:var(--ink)}
.sp details{border-top:1px solid #ffffff30}.sp summary{min-height:56px;font-weight:600}.sp details .txt{margin:6px 0 16px}
.ask{background:#fbf0b4;color:var(--ink);border-radius:20px;padding:18px 20px;margin-top:20px}.ask b{font-size:15px;color:#6b5600}.ask p{font:500 clamp(23px,6vw,28px)/1.4 "Frank Ruhl Libre",serif;margin:4px 0 0}
.sl{margin:10px 0 0;padding:0;list-style:none}.sl a{display:block;color:var(--moon);text-decoration:none;padding:16px 0;border-top:1px solid #ffffff30}.sl a:hover b,.toc a:hover b{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:5px}.sl b{font:900 25px/1.2 "Frank Ruhl Libre",serif;display:block}.sl span{display:block;margin-top:4px;line-height:1.5}.sl small{display:block;margin-top:6px}@media(min-width:760px){.sl{display:grid;grid-template-columns:1fr 1fr;gap:0 34px}}
.toc{background:var(--klaf);color:var(--ink);margin:36px calc(50% - 50vw) 0;padding:14px calc(max(0px,50vw - 380px) + max(5vw,16px)) 44px}.toc h2{color:var(--ink)}.toc p{color:#53607a}.toc ul{list-style:none;margin:10px 0 0;padding:0}.toc li a{display:grid;grid-template-columns:46px minmax(0,1fr);gap:0 10px;padding:16px 0;border-top:1px solid #16233f26;color:var(--ink);text-decoration:none}.toc i{font:900 25px/1.15 "Frank Ruhl Libre",serif;color:#8a6a00}.toc b{font:900 25px/1.15 "Frank Ruhl Libre",serif;display:block}.toc span{display:block;margin-top:4px;line-height:1.5}.toc small{color:#53607a;grid-column:2;margin-top:6px}@media(min-width:760px){.toc li a{grid-template-columns:56px minmax(0,1fr) 130px;gap:0 18px}.toc small{grid-column:3;grid-row:1;margin:5px 0 0}}
.hd{display:flex;justify-content:space-between;align-items:flex-start;gap:14px;border-bottom:1px solid #16233f22;padding-bottom:12px;margin-bottom:14px}.sp .hd .lgd{border:0;padding:0;margin:0}.hd .az{margin:0;flex:none}.hd .az .q{color:var(--ink);box-shadow:inset 0 0 0 1.5px #16233f55;width:50px}
.wide{max-width:760px}.chip a{min-height:46px;padding:8px 16px;border-radius:99px;font-weight:400}.lvs{display:grid;gap:12px;margin-top:14px}@media(min-width:760px){.lvs{grid-template-columns:repeat(3,1fr)}}.lvs a{background:var(--klaf);color:var(--ink);text-decoration:none;border-radius:20px;padding:18px}.lvs b{font:900 25px/1.2 "Frank Ruhl Libre",serif;display:block}.lvs span{display:block;margin:6px 0 12px;line-height:1.5}.lvs i{font-style:normal;font-weight:600;border-bottom:3px solid #d9b935}
.stq{counter-reset:s;list-style:none;padding:0;margin:14px 0 0;display:grid;gap:14px}.stq li{counter-increment:s;display:grid;grid-template-columns:46px minmax(0,1fr);gap:12px;align-items:start}.stq li::before{content:counter(s);width:46px;height:46px;border-radius:23px 23px 6px 6px;background:var(--oil);color:var(--ink);font:900 25px/46px "Frank Ruhl Libre",serif;text-align:center}.stq b{display:block;font-size:19px}
dl{margin:12px 0 0}dt{font:900 23px "Frank Ruhl Libre",serif;color:var(--oil);margin-top:14px}dd{margin:0;line-height:1.55}.pv{background:var(--klaf);color:var(--ink);border-radius:20px;padding:18px 20px;margin:20px 0 0;text-align:center}.pv p{font:500 clamp(25px,6.6vw,34px)/1.45 "Frank Ruhl Libre",serif;margin:0 auto 4px}.pv a{color:#53607a;font-size:15px}
nav a{flex:1 1 auto;max-width:170px;text-align:center;padding:14px 4px;color:var(--moon);text-decoration:none;font-size:17px}'''
def rows(l,pc=()):
    o=[]
    for n,y in enumerate(l): o.append((f'<div class="pnl">{pc[n]}</div>' if n and len(pc)==len(l) else '')+'<p>'+''.join(E(c) if not k else f'<span class="{"h" if k==2 else "e"}">{E(c)}</span>' for c,k in y['x'])+'</p>')
    return ''.join(o)
LG='<p class="lgd"><b>לשון הגמרא</b> · <span class="h">[תרגום לעברית]</span> · <span class="e">ביאור הרב עדין שטיינזלץ</span></p>'
def mins(x): return 'כחמש דקות' if x['w']<130 else 'כעשר דקות'
wa=lambda t:'https://wa.me/?text='+urllib.parse.quote(t)
def story(n,HOST):
    x=I[n];d=T[x['id']];pv,nx=I[n-1],I[(n+1)%len(I)]
    lic='הנוסח המנוקד והביאור בעברית של הרב עדין שטיינזלץ: מהדורת ויליאם דוידסון, מתוך <a href="%s" target="_blank" rel="noopener" style="color:inherit">ספריא</a> (CC BY-NC).'%d['u'] if x['z'] else ('הנוסח: מהדורת וילנא' if x['id']=='even' else 'הנוסח: Midrash Rabbah, Torat Emet (CC BY-NC)')+', מתוך <a href="%s" target="_blank" rel="noopener" style="color:inherit">ספריא</a>.'%d['u']+(' זה קטע מתוך המדרש, כלשונו.' if d['cl'] else '')
    pc=PC.of(x['id']);b=f'<a class="up" href="/sipurim/">סיפורי חז״ל</a>'+(f'<div class="cvr">{pc[0]}</div>' if pc else '')+f'<h1>{E(x["t"])}</h1><p class="lead">{E(x["q"])}</p><p class="src">{E(x["src"])} · {mins(x)}</p><div class="row"><a class="btn go" href="/heder/{x["id"]}/">לומדים את זה עם חבר</a><a class="btn q go" href="#levad">לבד, צעד אחר צעד</a><a class="btn q go" href="{wa(chr(10).join([x["t"],x["q"],HOST+"/sipurim/"+x["id"]+"/"]))}" target="_blank" rel="noopener">לשלוח את הסיפור</a></div>'
    b+=f'<div class="txt"><div class="hd">{LG if x["z"] else "<span></span>"}<div class="az"><button class="q" type="button" data-z="-1" aria-label="א−, אותיות קטנות יותר">א−</button><button class="q" type="button" data-z="1" aria-label="א+, אותיות גדולות יותר">א+</button></div></div>{rows(d["z"] or d["o"],pc)}</div>'
    if x['z']: b+=f'<details><summary>לשון הגמרא בלבד, מנוקד</summary><div class="txt">{rows(d["o"])}</div></details>'
    b+=f'<div class="ask"><b>שאלה לדבר עליה (שלנו, לא מהמקור)</b><p>{E(x["a"])}</p></div><p class="src" style="margin-top:14px">{lic}</p>'
    b+=f'<h2>עוד סיפורים</h2><ul class="sl">{li(nx)}{li(pv)}</ul><div class="row chip"><a class="btn q" href="/sipurim/">כל הסיפורים</a><a class="btn q" href="/hatchala/">אף פעם לא למדתי</a><a class="btn q" href="/hipus/">לפי נושא</a></div>'
    return b
def num(n):
    s=''
    if n in (15,16): return 'ט'+'וז'[n-15]
    for v,c in ((30,'ל'),(20,'כ'),(10,'י')):
        if n>=v: s+=c;n-=v;break
    return ('מ' if n==40 else s+('אבגדהוזחט'[n-1] if n else ''))
def row(n,x): return f'<li><a href="/sipurim/{x["id"]}/"{' class="wp"' if PC.of(x["id"]) else ""}>{f'<span class="th">{PC.of(x["id"])[0]}</span>' if PC.of(x["id"]) else f'<i>{"מ" if n==40 else num(n)}</i>'}<div><b>{E(x["t"])}</b><span>{E(x["q"])}</span></div><small>{E(x["ss"])}<br>{mins(x)}</small></a></li>'
def li(x): return f'<li><a href="/sipurim/{x["id"]}/"><b>{E(x["t"])}</b><span>{E(x["q"])}</span><small>{E(x["ss"])}, {mins(x)}</small></a></li>'
def smeta(x): return (f'{x["t"]}: {x["k"]} | {x["ss"]}',f'{x["q"]} הסיפור המלא, {x["ss"]}'+(', עם תרגום וביאור בעברית' if x['z'] else '')+', ושאלה לדבר עליה. לבד או עם חבר.')
def index():
    b='<h1>סיפורי חז״ל</h1><p class="lead">ארבעים סיפורים מהגמרא ומהמדרש, כלשונם, עם תרגום וביאור בעברית לסיפורי הגמרא. קוראים לבד, או פותחים חדר ולומדים עם חבר מאותו דף.</p><div class="row"><a class="btn go" href="/heder/regel/">מתחילים מהראשון, עם חבר</a><a class="btn q go" href="/hipus/">לחפש לפי מילה או נושא</a></div>'
    b+='<div class="toc">';n=0
    for l,h,p in ((1,'מתחילים כאן','קצרים, ורובם בעברית.'),(2,'עם קצת ארמית','לכל משפט בארמית יש תרגום לידו.'),(3,'ארוכים ועמוקים','טובים לשניים שכבר למדו משהו ביחד.')):
        b+=f'<h2>{h}</h2><p>{p}</p><ul>'
        for x in I:
            if x['lv']==l: n+=1;b+=row(n,x)
        b+='</ul>'
    b+='</div>'
    b+='<h2>סיפורי רבי נחמן</h2><p>שלושה עשר ״סיפורי מעשיות״, מנוקדים, ותשעה משלים קצרים: תרנגול ההודו, האוצר שמתחת לגשר, שבעת הקבצנים ועוד.</p><div class="row"><a class="btn q" href="/nachman/">לסיפורי רבי נחמן</a></div>'
    ch=lambda g,p:'<div class="row chip">'+''.join(f'<a class="btn q" href="/heder/{p}/#n={k}.1">{E(v["he"])}</a>' for k,v in LIB.items() if bool(v.get('g'))==g)+'</div>'
    b+=f'<h2>כל ספרי האגדה והמדרש</h2><p>בחדר הלימוד פתוחים {len([1 for v in LIB.values() if not v.get("g")])} ספרי אגדה ומדרש, מהפרק הראשון ועד האחרון. נוגעים בספר, והחדר נפתח עליו.</p>{ch(False,"midrash")}<h2>ספרי מוסר וחסידות</h2><p>איך להיות בן אדם טוב יותר, צעד אחר צעד. גם הם פתוחים בחדר, מהפרק הראשון.</p>{ch(True,"musar")}'
    return b
def start():
    q=lambda t,s,u:f'<div class="pv"><p>{t}</p><a href="{u}" target="_blank" rel="noopener">{s}</a></div>'
    b='<h1>אף פעם לא למדתי. מאיפה מתחילים?</h1><p class="lead">מסיפור אחד. לא צריך רקע, לא צריך להתחייב, ולא צריך לעשות את זה לבד.</p>'+q('הֲפֹךְ בָּהּ וַהֲפֹךְ בָּהּ, דְּכֹלָּא בָהּ','פרקי אבות ה, כב','https://www.sefaria.org.il/Pirkei_Avot.5.22?lang=he')
    b+='<h2>איפה אתם היום?</h2><div class="lvs"><a href="/heder/#lv=1"><b>אף פעם לא למדתי</b><span>סיפור אחד קצר, עם ביאור בעברית. המסך מוביל צעד אחר צעד. בערך עשר דקות.</span><i>לסיפור הראשון</i></a><a href="/heder/#lv=2"><b>למדתי פה ושם</b><span>סיפור, פרק או פרשה, עם מפרש אחד שפותחים ביחד. בערך עשרים דקות.</span><i>לבחור מה לומדים</i></a><a href="/heder/#lv=3"><b>לומדים קבוע</b><span>כל הספרים והמדרשים, עם המפרשים, חזרה וקביעה ביומן.</span><i>לפתוח חדר</i></a></div>'
    b+='<h2>מה קורה בעשר הדקות הראשונות</h2><ol class="stq">'+''.join(f'<li><div><b>{t}</b>{x}</div></li>' for t,x in (('שולחים קישור','לחבר, לאח, לאמא. הוא נוגע בקישור ובפנים, בלי הרשמה.'),('אומרים שלום','מדברים מתוך הדף, ורואים איפה כל אחד נמצא.'),('קוראים בתורות','קטע אחד כל אחד. מילה לא ברורה? ממשיכים.'),('מספרים במילים שלכם','בלי להסתכל בדף. ככה מגלים מה באמת נשאר.'),('שואלים שאלה אחת','כל אחד עונה, ומותר לא להסכים.'),('לוקחים משפט אחד','הוא נשמר בסיכום. רוצים עוד פעם? קובעים. לא רוצים? גם זה בסדר.')))+'</ol><div class="row"><a class="btn go" href="/heder/#lv=1">לנסות עכשיו</a><a class="btn q go" href="/sipurim/regel/#levad">קודם לבד, צעד אחר צעד</a></div>'
    b+='<h2>למה דווקא בשניים?</h2><p>כי כשמסבירים למישהו, מבינים. ד״ר אורית קנט, חוקרת חינוך מאוניברסיטת ברנדייס, צילמה וניתחה זוגות לומדים, ומצאה שלימוד טוב בנוי משלושה זוגות של הרגלים: להקשיב ולהגיד, לשאול ולהתמקד, לתמוך ולהקשות. הצעדים בחדר שלנו בנויים לפי זה. <a href="https://scholarworks.brandeis.edu/esploro/outputs/journalArticle/A-Theory-of-Havruta-Learning/9924073016701921" target="_blank" rel="noopener" style="color:var(--oil)">למאמר (באנגלית)</a></p>'
    b+='<h2>מילון קצר</h2><dl>'+''.join(f'<dt>{t}</dt><dd>{x}</dd>' for t,x in (('חברותא','מילה ארמית שפירושה חברות. ככה קוראים לשניים שלומדים ביחד.'),('תנ״ך','תורה, נביאים וכתובים.'),('משנה','דברי החכמים שערך רבי יהודה הנשיא בארץ ישראל, לפני כ-1,800 שנה.'),('גמרא','הדיונים של החכמים על המשנה, בעברית ובארמית. המשנה והגמרא ביחד הן התלמוד.'),('אגדה','מה שאינו הלכה בדברי חז״ל: סיפורים, משלים ורעיונות.'),('מדרש','דברי חז״ל ששואלים על פסוקי התנ״ך ומרחיבים אותם.'),('רש״י','רבי שלמה יצחקי, צרפת, המאה ה-11. פירש את התנ״ך ואת רוב הגמרא.')))+'</dl>'
    b+='<h2>שאלות שכולם שואלים</h2>'+''.join(f'<details><summary>{t}</summary><p>{x}</p></details>' for t,x in (('צריך לדעת ארמית?','לא. בסיפורי הגמרא, ליד כל משפט בארמית יש תרגום לעברית וביאור של הרב עדין שטיינזלץ.'),('זה מתאים גם למי שלא דתי?','כן. החדר פתוח לכולם, ואף אחד לא שואל אתכם כלום.'),('מה עושים כשלא מבינים?','נוגעים במשפט ואז ב״לא הבנתי״. החבר רואה, פותחים ביחד מפרש, ומנסים שוב. שאלה שנשארה פתוחה אפשר לקחת לרב.'),('אפשר ללמוד מכאן הלכה למעשה?','לא. כאן קוראים וחושבים. מה לעשות בפועל שואלים רב.'),('מישהו שומע אותנו?','השיחה עוברת ישירות בין הטלפונים ולא מוקלטת. מה שכתבתם במחברת נשמר מוצפן, והמפתח נמצא רק בקישור שלכם.'),('כמה זה עולה?','כלום. זה של עמותת ידיעת דרך ישראל.')))
    b+=q('לֹא עָלֶיךָ הַמְּלָאכָה לִגְמֹר','פרקי אבות ב, טז','https://www.sefaria.org.il/Pirkei_Avot.2.16?lang=he')
    return b
