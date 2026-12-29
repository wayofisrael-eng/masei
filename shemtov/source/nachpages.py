# דפי סיפורי רבי נחמן. הנוסח כלשונו; הכותרות, משפטי הפתיחה, השאלות והחלוקה לחלקים שלנו, וכתוב שהם שלנו
import json,html,urllib.parse
import pics as PC
E=html.escape
J=json.load(open('nachman.json'));I,T=J['i'],J['t'];OFF={};o=0
for x in I: OFF[x['id']]=o;o+=len(x['w'])
wa=lambda t:'https://wa.me/?text='+urllib.parse.quote(t)
HB='א׳ ב׳ ג׳ ד׳ ה׳ ו׳ ז׳ ח׳ ט׳ י׳ י״א י״ב י״ג'.split();BOOK=[x for x in I if x['nk']];SHORT=[x for x in I if not x['nk']]
def mins(w):
    m=max(2,round(w/110));return f'כ-{m} דקות' if m<50 else 'כשעה' if m<70 else 'כשעה וחצי' if m<100 else 'כשעתיים'
def seg(x): return ''.join(E(c) if not k else f'<span class="h">{E(c)}</span>' for c,k in x)
def paras(p):
    o=[];cur=None
    for r in p:
        if r['p']!=cur: o.append([]);cur=r['p']
        o[-1].append(seg(r['x']))
    return ''.join('<p>'+' '.join(q)+'</p>' for q in o)
def row(i,x): return f'<li><a class="wp" href="/nachman/{x["id"]}/"><span class="th">{PC.th(x["id"])}</span><div><b>{E(x["t"])}</b><span>{E(x["q"])}</span></div><small>{mins(sum(x["w"]))}{"<br>"+str(len(x["w"]))+" חלקים" if len(x["w"])>1 else ""}</small></a></li>'
NQ=['עוצרים באמצע. מה לדעתכם יקרה בחלק הבא?','מי בחלק הזה מזכיר לכם מישהו?','איזה פרט קטן כאן אולי עוד יחזור?']
def solo(n,f):
    x=I[n];nx=I[(n+1)%len(I)];return json.dumps({**{k:x[k] for k in ('id','t','q','a','src')},'f':f,'n':[nx['id'],nx['t']],'b':'nachman','pt':x.get('pt') or [''],'nq':NQ,'c':PC.of(x['id'])[0]},ensure_ascii=False).replace('</','<\\/')
def li(x): return f'<li><a href="/nachman/{x["id"]}/"><b>{E(x["t"])}</b><span>{E(x["q"])}</span><small>{mins(sum(x["w"]))}</small></a></li>'
CSS='''.sp .txt h2{color:var(--ink);font-size:25px;margin:26px 0 10px;scroll-margin-top:16px}.sp .txt h2:first-of-type{margin-top:4px}.pts{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}.pts a{color:var(--moon);min-height:44px;display:inline-flex;align-items:center;padding:0 14px;border-radius:99px;box-shadow:inset 0 0 0 1.5px #ffffff66;text-decoration:none}.pts a:hover{background:#ffffff1c}.sp .txt .ln{font:400 16px/1.5 Rubik,Arial;margin:4px 0 0}.ln a{color:#2f4470;display:inline-block;padding:9px 0}.sp .txt .us{font:400 15px/1.6 Rubik,Arial;color:#53607a;margin:0}
.qt{list-style:none;margin:14px 0 0;padding:0}.qt li{border-top:1px solid #ffffff30}.qt a{display:block;padding:16px 0;color:var(--moon);text-decoration:none}.qt a:hover p{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:7px}.qt p{font:500 clamp(23px,6vw,29px)/1.5 "Frank Ruhl Libre",David,serif;margin:0;max-width:none}.qt small{color:var(--oil);font-size:16px}'''
def lic(x):
    s=f'הנוסח{" המנוקד" if x["nk"] else ""}: <a href="{E(x["u"])}" target="_blank" rel="noopener" style="color:inherit">ויקיטקסט</a>, ברישיון <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.he" target="_blank" rel="noopener" style="color:inherit">CC BY-SA 4.0</a>.'
    if x['nk']: s+=' השווינו אותו מילה במילה לשני נוסחים נוספים, של ספריא ושל דפי הסיפורים בוויקיטקסט, ותיקנו רק טעויות הקלדה.'
    if x['cl']: s+=' זה קטע מתוך הסיפור, כלשונו.'
    if x['pc']: s+=' סימני הפיסוק שלנו. המילים כלשונן.'
    if len(x['w'])>1 and x['id']!='kabtzanim': s+=' החלוקה לחלקים שלנו.'
    return s
def tale(n,HOST):
    x=I[n];d=T[x['id']];m=len(x['w']);u=f'/heder/{x["id"]}/';gl=any(k for p in d['p'] for r in p for c,k in r['x'])
    b=f'<a class="up" href="/nachman/">סיפורי רבי נחמן</a><div class="cvr">{PC.of(x["id"])[0]}</div><h1>{E(x["t"])}</h1><p class="lead">{E(x["q"])}</p><p class="src">{E(x["k"])}. {E(x["src"])} · {mins(sum(x["w"]))}</p>'
    b+=f'<div class="row"><a class="btn go" href="{u}">לומדים את זה עם חבר</a><a class="btn q go" href="#levad">לבד, צעד אחר צעד</a><a class="btn q go" href="{wa(chr(10).join([x["t"],x["q"],HOST+"/nachman/"+x["id"]+"/"]))}" target="_blank" rel="noopener">לשלוח את הסיפור</a></div>'
    if m>1: b+='<div class="pts" role="navigation" aria-label="חלקי הסיפור">'+''.join(f'<a href="#h{i+1}">{E(t)}</a>' for i,t in enumerate(x['pt']))+'</div>'
    lg='<p class="us">[בסוגריים מרובעים ובירוק]: תרגום של מילה ביידיש או בלעז. הוא לא חלק מהסיפור.</p>' if gl else '<span></span>'
    b+=f'<div class="txt"><div class="hd">{lg}<div class="az"><button class="q" type="button" data-z="-1" aria-label="א−, אותיות קטנות יותר">א−</button><button class="q" type="button" data-z="1" aria-label="א+, אותיות גדולות יותר">א+</button></div></div>'
    for i,p in enumerate(d['p']):
        if m>1: b+=f'<h2 id="h{i+1}">{E(x["pt"][i])}</h2>'
        b+=paras(p)
        if m>1: b+=f'<p class="ln"><a href="{u}#n=N.{OFF[x["id"]]+i+1}">ללמוד את {"החלק הזה" if x["id"]!="kabtzanim" or not i else "היום הזה"} עם חבר</a></p>'
    b+='</div>'
    if d['nt']: b+='<details><summary>מה שכתוב בספר אחרי הסיפור</summary><div class="txt">'+''.join(f'<p>{E(y)}</p>' for y in d['nt'])+'</div></details>'
    b+=f'<div class="ask"><b>שאלה לדבר עליה (שלנו, לא מהמקור)</b><p>{E(x["a"])}</p></div><p class="src" style="margin-top:14px">{lic(x)}</p>'
    b+=f'<h2>עוד סיפורים</h2><ul class="sl">{li(I[(n+1)%len(I)])}{li(I[n-1])}</ul><div class="row chip"><a class="btn q" href="/nachman/">כל הסיפורים של רבי נחמן</a><a class="btn q" href="/sipurim/">סיפורי חז״ל</a></div>'
    return b
def meta(x):
    return (f'{x["t"]}: {x["k"]} | רבי נחמן מברסלב',f'{x["q"]} הסיפור המלא של רבי נחמן מברסלב, {"מנוקד, " if x["nk"] else ""}כלשונו, ושאלה לדבר עליה. לבד או עם חבר.' if not x['cl'] else f'{x["q"]} משל של רבי נחמן מברסלב, כלשונו, ושאלה לדבר עליה. לבד או עם חבר.')
# ציטוטים כלשונם מתוך ליקוטי מוהר״ן (ספריא, נחלת הכלל), נבדקו מול המקור ב-28.12.2026. (נוסח, חלק, תורה)
QT=[('מִצְוָה גְּדוֹלָה לִהְיוֹת בְּשִׂמְחָה תָּמִיד',2,24,'כ״ד'),('דַּע, כִּי צָרִיךְ לָדוּן אֶת כָּל אָדָם לְכַף זְכוּת',1,282,'רפ״ב'),('אִם אַתָּה מַאֲמִין, שֶׁיְּכוֹלִין לְקַלְקֵל, תַּאֲמִין שֶׁיְּכוֹלִין לְתַקֵּן',2,112,'קי״ב'),('וְדַע, שֶׁהָאָדָם צָרִיךְ לַעֲבֹר עַל גֶּשֶׁר צַר מְאֹד מְאֹד, וְהַכְּלָל וְהָעִקָּר – שֶׁלֹּא יִתְפַּחֵד כְּלָל',2,48,'מ״ח'),('אֵין שׁוּם יֵאוּשׁ בָּעוֹלָם כְּלָל',2,78,'ע״ח')]
def index():
    b='<h1>סיפורי רבי נחמן</h1><p class="lead">בני מלכים, קבצנים, אוצרות וים סוער. כל שלושה עשר ״סיפורי מעשיות״, מנוקדים וכלשונם, ותשעה משלים קצרים. קוראים לבד, או פותחים חדר ולומדים עם חבר.</p><div class="row"><a class="btn go" href="/heder/hindik/">מתחילים ממשל קצר, עם חבר</a><a class="btn q go" href="/nachman/bat-melech/">לסיפור הראשון בספר</a></div>'
    b+='<div class="toc"><h2>משלים קצרים</h2><p>טובים להתחלה. רובם לוקחים דקות ספורות. הם לא נדפסו בספר ״סיפורי מעשיות״, אלא נמסרו בספרי ברסלב אחרים.</p><ul>'+''.join(row(i+1,x) for i,x in enumerate(SHORT))+'</ul>'
    b+='<h2>סיפורי מעשיות</h2><p>שלושה עשר הסיפורים, לפי הסדר שבספר. את הארוכים חילקנו לחלקים, כדי ללמוד חלק אחד בכל פעם.</p><ul>'+''.join(row(HB[i],x) for i,x in enumerate(BOOK))+'</ul></div>'
    b+='<h2>מי סיפר, ומי כתב</h2><p>רבי נחמן מברסלב (1772 עד 1810) היה נין של הבעל שם טוב. הוא סיפר את הסיפורים לתלמידיו, ותלמידו רבי נתן כתב אותם. הספר נדפס לראשונה ב-1815, אחרי פטירתו.</p><p>בסוף חלק מהסיפורים כתובים רמזים ופסוקים. הם נמצאים אצלנו בסוף כל סיפור, מתחת ל״מה שכתוב בספר אחרי הסיפור״.</p>'
    b+='<h2>משפטים שאפשר ללמוד לפי המקור</h2><p>חמישה משפטים מתוך ״ליקוטי מוהר״ן״. נוגעים במשפט, והחדר נפתח על התורה שממנה הוא לקוח.</p><ul class="qt">'+''.join(f'<li><a href="/heder/#n=lm.{n+(286 if h==2 else 0)}"><p>{t}</p><small>ליקוטי מוהר״ן, חלק {"ב׳" if h==2 else "א׳"}, תורה {g}</small></a></li>' for t,h,n,g in QT)+'</ul>'
    b+='<div class="row chip"><a class="btn q" href="/sipurim/">סיפורי חז״ל</a><a class="btn q" href="/hipus/">לפי נושא</a><a class="btn q" href="/hatchala/">אף פעם לא למדתי</a></div>'
    return b
