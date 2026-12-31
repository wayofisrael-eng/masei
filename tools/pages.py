"""The public pages that stand beside the app: privacy, accessibility, deleting a registration. make_site.py calls build(src, out, server).
The words about privacy come from terms.js itself, so that the page and the app always say the same."""
import json, subprocess, os, html
CSS = "html,body{height:auto;overflow:auto}body{background:#EEF1F7;color:#101B3D;font-family:Rubik,system-ui,sans-serif;font-size:17px;line-height:1.65}main{max-width:680px;margin:0 auto;padding:24px 18px 70px}h1{font-size:27px;line-height:1.25;margin:12px 0 6px}h2{font-size:20px;margin:30px 0 8px}p,li{margin:0 0 12px}ul{padding-inline-start:20px}a{color:#13409A}.s{color:#565F7C;font-size:15px}.c{background:#fff;border:1px solid #E3E6EF;border-radius:16px;padding:16px;margin:14px 0}.bt{display:block;width:100%;min-height:50px;border-radius:14px;border:1px solid #C9CFDF;background:#fff;color:#101B3D;font:inherit;font-weight:700;margin:8px 0;cursor:pointer;text-align:center;text-decoration:none;line-height:48px}.bt.r{color:#A82A21}:focus-visible{outline:3px solid #1E6FE0;outline-offset:2px}"
MAIL = 'info@wayofisrael.co.il'
def page(title, body, server='', script=''):
    csp = f"default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'; font-src 'self'; script-src {chr(39)+'self'+chr(39) if script else chr(39)+'none'+chr(39)}; " + (f"connect-src {server}; " if script else '') + "base-uri 'none'; form-action 'none'"
    return f'''<!DOCTYPE html>
<html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}"><meta name="referrer" content="no-referrer">
<title>{title} · מסעי</title><link rel="icon" href="logo.svg"><link rel="stylesheet" href="app.css"><style>{CSS}</style></head>
<body><main><p class="s"><a href="./">מסעי</a> · ניווט השטח של עמותת ידיעת דרך ישראל</p><h1>{title}</h1>
{body}
<p class="s">עמותת ידיעת דרך ישראל (ע"ר 580774503) · <a href="mailto:{MAIL}">{MAIL}</a> · וואטסאפ <a href="https://wa.me/972535547113" dir="ltr">053-554-7113</a></p>
<p class="s"><a href="privacy.html">פרטיות</a> · <a href="accessibility.html">הצהרת נגישות</a> · <a href="delete.html">מחיקת הרשמה</a></p></main>{f'<script src="{script}"></script>' if script else ''}</body></html>
'''
def terms(src): return json.loads(subprocess.run(['node', '-e', "global.window={};require(process.argv[1]);process.stdout.write(JSON.stringify(window.MASEI_TERMS))", os.path.abspath(os.path.join(src, 'terms.js'))], capture_output=True, text=True, check=True).stdout)
def build(src, out, server):
    T = terms(src); S = {s[0]: s[1] for s in T['sections']}; P = lambda L: '\n'.join(f'<p>{html.escape(x, quote=False)}</p>' for x in L)
    W = lambda n, b: open(os.path.join(out, n), 'w', encoding='utf-8').write(b)
    W('privacy.html', page('מדיניות הפרטיות', f'''<p class="s">עודכן: {T['date']}</p>
<div class="c"><p><b>בקצרה:</b></p><ul><li>משתמשים במסעי בלי הרשמה, בלי פרסומות ובלי מכירת מידע.</li><li>המיקום שלכם נשאר בטלפון. הוא נשלח רק כשאתם בוחרים בזה.</li><li>מי שנרשם מוסר שם או כינוי, ויכול למחוק הכול בלחיצה.</li></ul></div>
<h2>הנוסח המלא</h2>{P(S['פרטיות'])}
<h2>דיווחים ותוכן של משתמשים</h2>{P(S['דיווחים ותוכן של משתמשים'])}
<h2>למחוק הרשמה</h2><p>במסעי: תפריט, הרשמה, "מחיקת ההרשמה". בלי האפליקציה: <a href="delete.html">דף מחיקת ההרשמה</a>.</p>'''))
    W('delete.html', page('מחיקת הרשמה למסעי', f'''<p>כאן מוחקים את ההרשמה למסעי ואת המידע שנשמר איתה, גם בלי האפליקציה.</p>
<div class="c" id="here" hidden><p>בטלפון הזה רשום: <b id="who"></b></p><div id="acts"><button class="bt r" id="d0" type="button">מחיקת ההרשמה. מה שהוספתי למפה נשאר, בלי השם</button><button class="bt r" id="d1" type="button">מחיקת ההרשמה וכל מה שהוספתי</button></div><p id="res" role="status"></p></div>
<div class="c" id="nohere"><p><b>הדפדפן הזה לא רשום.</b> כותבים לנו, ואנחנו מוחקים:</p>
<a class="bt" href="mailto:{MAIL}?subject=%D7%9E%D7%97%D7%99%D7%A7%D7%AA%20%D7%94%D7%A8%D7%A9%D7%9E%D7%94%20%D7%9C%D7%9E%D7%A1%D7%A2%D7%99&amp;body=%D7%94%D7%A9%D7%9D%20%D7%90%D7%95%20%D7%94%D7%9B%D7%99%D7%A0%D7%95%D7%99%20%D7%A9%D7%A0%D7%A8%D7%A9%D7%9E%D7%AA%D7%99%20%D7%91%D7%95%3A%20">מייל אל {MAIL}</a>
<p>כותבים את השם או הכינוי שנרשמתם בו. השארתם בהרשמה נייד או מייל? כותבים מהם, וכך נדע שזה אתם. לא השארתם? מוסיפים את חודש ההרשמה ואת האזור שבחרתם. נטפל בבקשה תוך 30 יום.</p></div>
<h2>מה נמחק</h2><ul><li>השם, הרכב, האזור, הנייד והמייל.</li><li>העותק הפרטי של המסלולים, הנקודות והנסיעות.</li><li>הדירוגים, "עברתי כאן", ונסיעות ששלחתם לבדיקה עם השם.</li><li>נקודות ותמונות שהוספתם למפה: נשארות בלי השם, או נמחקות גם הן, לפי מה שתבחרו.</li></ul>
<h2>מה נשאר</h2><p>מספרים כוללים שאין בהם שם, למשל כמה נסיעות היו ביום. מה ששמור בטלפון עצמו נמחק עם מחיקת האפליקציה או נתוני האתר בדפדפן.</p>
<p>הרשמה בלי פעילות נמחקת לבד אחרי שנתיים.</p>''', server, 'delete.js'))
    W('accessibility.html', page('הצהרת נגישות', f'''<p class="s">עודכן: 31.12.2026</p>
<p>אנחנו רוצים שכל אדם יוכל להשתמש במסעי, גם אנשים עם מוגבלות. מסעי נבנית לפי הנחיות WCAG 2.0 ברמה AA, שעליהן מבוסס התקן הישראלי 5568.</p>
<h2>מה נעשה</h2><ul><li>הכפתורים והשדות מתויגים לקורא מסך, ומופעלים גם מהמקלדת.</li><li>ניגודיות של טקסט, ומצב יום ומצב לילה.</li><li>הנחיות בקול בזמן נסיעה, לצד הטקסט והחץ.</li><li>מי שביקש בטלפון פחות תנועה מקבל מסכים בלי הנפשות.</li><li>מסלולים, מקומות, דיווחים והוראות נסיעה מוצגים גם כרשימות של טקסט, ולא רק על המפה.</li><li>מסכים מרכזיים נבדקים בכלי בדיקה אוטומטי (axe).</li></ul>
<h2>מה עוד לא נגיש</h2><ul><li><b>המפה עצמה</b> היא תמונה חיה, וקורא מסך לא מקריא אותה. מה שאפשר במקום: חיפוש, רשימת המסלולים, "איפה אני" עם נקודת ציון בטקסט, ורשימת הצעדים של הנסיעה.</li><li><b>תמונות וסרטונים של משתמשים</b> מוצגים בלי תיאור מפורט.</li><li>האפליקציה עוד לא נבדקה בידי מורשה נגישות שירות.</li></ul>
<h2>נתקלתם בבעיה?</h2><p>כותבים לנו מה ניסיתם לעשות, באיזה מסך ובאיזה טלפון: <a href="mailto:{MAIL}">{MAIL}</a> או וואטסאפ <a href="https://wa.me/972535547113" dir="ltr">053-554-7113</a>. מה שלא נגיש באפליקציה נשתדל למסור לכם בדרך אחרת.</p>
<p>הצהרת הנגישות של אתר העמותה: <a href="https://www.wayofisrael.co.il/%D7%94%D7%A6%D7%94%D7%A8%D7%AA-%D7%A0%D7%92%D7%99%D7%A9%D7%95%D7%AA">באתר</a>.</p>'''))
