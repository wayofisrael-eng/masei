# "איך זה עובד": מדריך קצר לחדר הלימוד, שאפשר גם לשלוח לחבר. כולל איך נראית הודעה בטלפון
import html,urllib.parse
CSS='''.md h2{margin:40px 0 6px;scroll-margin-top:76px}.md h3{font:600 19px Rubik,Arial;margin:22px 0 4px;color:var(--oil)}.md .stq{margin-top:12px}.md .stq+p{margin-top:18px}.md .toc2{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}.md .toc2 a{min-height:46px;padding:10px 16px;border-radius:99px;font-weight:400}
.ntf{display:grid;gap:10px;margin:16px 0 4px;padding:18px 14px;border-radius:20px;background:#0a1430;list-style:none}.ntf li{display:grid;grid-template-columns:44px minmax(0,1fr);gap:12px;align-items:center;background:#f3f4f7;color:#16233f;border-radius:18px;padding:12px 14px}.ntf img{width:44px;height:44px;border-radius:10px}.ntf small{display:block;font-size:14px;color:#53607a}.ntf b{display:block;font-size:17px;line-height:1.35}.ntf span{font-size:16px;line-height:1.4}
.md table{width:100%;border-collapse:collapse;margin-top:12px}.md th,.md td{text-align:right;vertical-align:top;padding:12px 0 12px 14px;border-top:1px solid #ffffff30;line-height:1.5}.md th{font-weight:600;width:40%}'''
def st(L): return '<ol class="stq">'+''.join(f'<li><div>{x}</div></li>' for x in L)+'</ol>'
def body(host):
    N=[('לומדים עם דוד בעוד 15 דקות','השעה שקבעתם: 20:30. נוגעים, ונכנסים ישר לחדר.'),('דוד','מתאים לי. המועד נקבע.')]
    t=urllib.parse.quote('איך לומדים ביחד מרחוק, צעד אחר צעד:\n'+host+'/madrich/')
    return f'''<div class="md"><h1>איך זה עובד?</h1><p class="lead">לומדים עם חבר מאותו דף, כל אחד מהטלפון שלו. בלי הרשמה, בלי להתקין כלום, ובחינם.</p>
<div class="toc2" role="navigation" aria-label="בדף הזה"><a class="btn q" href="#start">להתחיל</a><a class="btn q" href="#moed">לקבוע מועד</a><a class="btn q" href="#tizkoret">תזכורת לטלפון</a><a class="btn q" href="#efshar">מה עוד אפשר</a><a class="btn q" href="#baaya">משהו לא עובד</a></div>
<h2 id="start">להתחיל</h2>{st(['נכנסים ל״לומדים״, כותבים שם פרטי, ונוגעים ב״לפתוח חדר״.','נוגעים ב״להזמין בוואטסאפ״, ושולחים לחבר.','החבר נוגע בקישור, כותב שם, ונכנס. שניכם רואים אותו דף.','נוגעים ב״לדבר״, ואם רוצים גם ב״וידאו״. הטלפון שואל אם להרשות, ומאשרים.'])}
<div class="row"><a class="btn go" href="/heder/">לפתוח חדר</a></div>
<h2 id="moed">לקבוע מועד</h2><p>לא מתאים עכשיו? קובעים לזמן אחר.</p>{st(['נוגעים ב״לקבוע לזמן אחר״, ובוחרים יום ושעה. פעם אחת, או קבוע.','שולחים את ההצעה לחבר בוואטסאפ.','החבר עונה: מתאים לי, זמן אחר, או לא מתאים.','אחרי שהסכמתם, אפשר להוסיף ליומן ולהפעיל תזכורת.'])}
<h2 id="tizkoret">תזכורת לטלפון</h2><p>זו לא הודעת SMS. זו הודעה שקופצת על המסך, כמו של וואטסאפ, גם כשהדף סגור. בערך כך:</p>
<ul class="ntf">{''.join(f'<li><img src="/icon-192.png" alt="" width="44" height="44"><div><small>שם טוב, לדוגמה</small><b>{a}</b><span>{b}</span></div></li>' for a,b in N)}</ul>
<p><b>מתי היא מגיעה:</b> רבע שעה לפני הלימוד, וכשחבר שואל אם אפשר עכשיו, מציע מועד או עונה. נוגעים בה, ומגיעים לחדר. היא חינם, ולא צריך למסור מספר טלפון.</p>
<h3>באנדרואיד</h3>{st(['בתוך החדר: ״עוד״, ואז ״תזכורות לטלפון״.','״להפעיל בטלפון הזה״, ומאשרים.','מיד מגיעה הודעת ניסיון. ראיתם אותה? הכול מוכן.'])}
<h3>באייפון</h3><p>באייפון צריך קודם להוסיף את ״שם טוב״ למסך הבית. עושים את זה פעם אחת.</p>{st(['בתוך החדר: ״עוד״, ״תזכורות לטלפון״, ואז ״להעתיק את הקישור לחדר״.','בספארי נוגעים בכפתור השיתוף (ריבוע עם חץ למעלה), ואז ״הוסף למסך הבית״. לא רואים את הכפתור? הוא בתפריט שליד הכתובת.','פותחים את ״שם טוב״ מהסמל החדש במסך הבית. נוגעים ב״לומדים״, ואז ב״קיבלתי קישור לחדר״, ומדביקים.','בתוך החדר: ״עוד״, ״תזכורות לטלפון״, ״להפעיל בטלפון הזה״, ומאשרים.'])}
<p>התזכורת פועלת לכל חדר בנפרד, וכל אחד מפעיל אותה בטלפון שלו. מכבים באותו מקום.</p>
<h2 id="efshar">מה עוד אפשר בחדר</h2><table><tbody>
<tr><th scope="row">לראות איפה החבר</th><td>נוגעים במשפט, והחבר רואה שאתם שם.</td></tr>
<tr><th scope="row">לקרוא בתורות</th><td>״מתחילים לקרוא״ בתוך ההובלה, או ״בתורות״ למטה. המסך מראה של מי התור.</td></tr>
<tr><th scope="row">אין עכשיו עם מי</th><td>בכניסה: ״ללמוד לבד״. אותם צעדים, ובסוף מזמינים חבר.</td></tr>
<tr><th scope="row">ללמוד משהו אחר</th><td>נוגעים בשם הספר, למעלה.</td></tr>
<tr><th scope="row">לכתוב במקום לדבר</th><td>צ׳אט, למטה.</td></tr>
<tr><th scope="row">לצרף עוד חברים</th><td>עד חמישה בחדר, עם אותו קישור.</td></tr>
<tr><th scope="row">להמשיך פעם אחרת</th><td>״החדרים שלכם״, או אותו קישור. החדר נשמר 45 יום מהפעם האחרונה.</td></tr>
<tr><th scope="row">למחוק חדר</th><td>✕ ליד החדר, ב״החדרים שלכם״.</td></tr></tbody></table>
<h2 id="baaya">משהו לא עובד</h2><table><tbody>
<tr><th scope="row">החבר עוד לא נכנס</th><td>בחדר, למעלה: ״לשאול אם אפשר עכשיו״. נפתחת הודעה מוכנה בוואטסאפ, עם הקישור. אם החבר הפעיל תזכורות, היא מגיעה גם ישר לטלפון שלו.</td></tr>
<tr><th scope="row">לא שומעים או לא רואים</th><td>״עוד״, ואז ״לא שומעים או לא רואים? בדיקה״. המסך אומר מה חסר, ואיך מתקנים.</td></tr>
<tr><th scope="row">יש קול ואין וידאו</th><td>מנסים לעבור לרשת אחרת, למשל Wi-Fi במקום סלולר.</td></tr>
<tr><th scope="row">לא הגיעה הודעת ניסיון</th><td>בודקים שהטלפון לא על ״נא לא להפריע״, ושההתראות של הדפדפן מאושרות בהגדרות הטלפון.</td></tr>
<tr><th scope="row">החדר סגור</th><td>בשבת ובחג החדר נח.</td></tr>
<tr><th scope="row">משהו אחר</th><td><a href="/odot/#takala" style="color:var(--oil)">כותבים לנו</a>, ונתקן.</td></tr></tbody></table>
<div class="row"><a class="btn" href="https://wa.me/?text={t}" target="_blank" rel="noopener">לשלוח את המדריך לחבר</a></div></div>'''
