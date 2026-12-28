# עשרה דפי חלומות: רק מה שכתוב, עם מקור וקישור. הטקסטים מגיעים מ-dream_v4.json, שאומת מול ספריא
import json,re,html
H=json.loads(re.sub('יְהֹ?וָה','יְיָ',json.dumps(json.load(open('dream_v4.json')),ensure_ascii=False)))
SY={x[0]:x for x in H['sym']};PV={x[0]:x for x in H['pv']}
SEF='https://www.sefaria.org.il/'
def num(n):
    s=''
    if n>=100: s+='קרש'[n//100-1];n%=100
    if n in(15,16): return s+('טו' if n==15 else 'טז')
    if n>=10: s+='יכלמנסעפצ'[n//10-1];n%=10
    return s+('אבגדהוזחט'[n-1] if n else '')
E=html.escape
# כתובת, כותרת, "חלמתם על", נושא בפסוקים, סימן בגמרא (או כמה), מילה לכלי
P=[('shinayim','שיניים','חלמתם על שיניים?','שיניים',[],'שיניים'),
('nachash','נחש','חלמתם על נחש?',None,['נחש'],'נחש'),
('mayim','מים','חלמתם על מים?','מים',['נהר','באר'],'מים'),
('nefila','נפילה','חלמתם שאתם נופלים?','נפילה',[],'נפלתי'),
('teufa','תעופה','חלמתם שאתם עפים?','תעופה',[],'עפתי'),
('chatuna','חתונה','חלמתם על חתונה?','חתונה ואירוסין',[],'חתונה'),
('tinok','תינוק','חלמתם על תינוק?','תינוק ולידה',[],'תינוק'),
('niftar','מי שנפטר','חלמתם על מי שנפטר?','מת וקרוב שנפטר',['מת שמופיע בבית'],'סבא שנפטר'),
('redifa','רדיפה','חלמתם שרודפים אחריכם?','רדיפה ובריחה',[],'רדפו אחריי'),
('kelev','כלב','חלמתם על כלב?',None,['כלב'],'כלב')]
EXTRA={'nachash':[['כִּי מַלְאָכָיו יְצַוֶּה־לָּךְ לִשְׁמָרְךָ בְּכָל־דְּרָכֶיךָ','תהילים',91,11,'Psalms.91.11']]}
NOTE={'niftar':'ובהמשך, בתרגום: ״'+H['tr']['מת שמופיע בבית'].replace('בתרגום: ','').rstrip('.')+'״.'}
def q(t,l,u): return f'<blockquote><p>{E(t)}</p><cite><a href="{u}" target="_blank" rel="noopener">{E(l)}</a></cite></blockquote>'
def verse(v): return q(v[0],f'{v[1]} {num(v[2])}, {num(v[3])}',f'{SEF}{v[4]}?lang=he')
def body(p):
    slug,he,h1,pv,sy,w=p;o=[f'<h1>{h1}</h1>']
    if sy:
        o.append('<h2>מה כתוב בגמרא</h2>')
        if slug=='mayim': o.append('<p>על נהר ועל באר יש בגמרא דברים מפורשים:</p>')
        for s in sy:
            for t in SY[s][2]:
                x=t[0]
                if slug=='niftar': x=x.split(' נטל כלים')[0]+' […]'
                o.append(q(x,t[1],t[2]))
        if slug in NOTE: o.append(f'<p>{NOTE[slug]}</p>')
    else: o.append(f'<p class="lead">על {he} לא הבאנו כאן ציטוט מהגמרא. מה שהגמרא מציעה לומר אחרי חלום הוא פסוק טוב, לפני שעולה פסוק אחר.</p>')
    vs=PV[pv][2] if pv else EXTRA.get(slug,[])
    if slug=='shinayim': vs=vs[:1]
    if vs: o.append('<h2>פסוק טוב להגיד בבוקר</h2>'+''.join(verse(v) for v in vs))
    a=H['gen']['pasuk'];o.append(q(a[0],a[1],a[2]))
    t=H['voc'];b=H['gen']
    o.append('<h2>החלום הטריד אתכם?</h2><p>הגמרא לא מציעה לפתור אותו, אלא להיטיב אותו: מביאים שלושה אנשים שאוהבים אותך, והם אומרים ״חלום טוב ראית״.</p>'+q(t['agum'][0],t['agum'][1],t['agum'][2])+f'<div class="row"><a class="btn" href="/halom/#d={w}">לכתוב את כל החלום, ולבקש מחברים</a></div>')
    o.append('<h2>האם כל חלום אומר משהו?</h2>'+q(b['teven'][0],b['teven'][1],b['teven'][2])+q(b['peh'][0],b['peh'][1],b['peh'][2])+'<p class="src">אנחנו לא פותרים חלומות ולא מנבאים. רק מה שכתוב, עם קישור למקור. חלום שחוזר ומפריע לישון? מדברים עם אדם קרוב, ואם זה נמשך, גם עם איש מקצוע.</p>')
    o.append('<h2>עוד חלומות</h2><div class="row chip">'+''.join(f'<a class="btn q" href="/halom/{x[0]}/">{x[1]}</a>' for x in P if x[0]!=slug)+'</div>')
    return '\n'.join(o)
def meta(p):
    slug,he,h1,pv,sy,w=p
    return (f'חלום על {he}: מה כתוב בגמרא, ואיזה פסוק אומרים | שם טוב' if sy else f'חלום על {he}: איזה פסוק טוב אומרים בבוקר | שם טוב', f'{h1} '+('מה כתוב בגמרא במסכת ברכות, ' if sy else 'מה עושים לפי הגמרא, ')+'פסוק טוב לומר בבוקר, ומה עושים כשהחלום מטריד. ציטוטים עם מקור, בלי ניבוי.')
if __name__=='__main__':
    for p in P: print(meta(p)[0]);print(re.sub('<[^>]+>',' ',body(p))[:900]);print('=====')
