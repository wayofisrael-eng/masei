# "איפה זה כתוב?" (חיפוש בכל התנ״ך ובסיפורים, ולפי נושא) והדף "אודות, פרטיות ונגישות"
import json,html,re
E=html.escape
J=json.load(open('stories.json'));I,T=J['i'],J['t'];ID={x['id']:x for x in I}
# הנושאים שלנו. הם רק דרך להגיע לסיפור; הסיפור עצמו כלשונו. לכל נושא גם מילה לחפש בתנ״ך
TOP=[('חברות','ilan reish rachel','רעהו'),('כעס וסבלנות','zuz uman reish','ארך אפים'),('פחד','adam gachelet meara','אל תירא'),('תקווה אחרי משבר','sachak adam even','תקוה'),('להתחיל מחדש','even rachel derech','חדש'),('להתמיד','arubba even choni','יום יום'),('הורים וילדים','dama hafuch munbaz','בנים'),('כסף ויושר','chamor shabat munbaz','ישר'),('לתת לאחרים','ukva munbaz choni','צדקה'),('איך רואים אדם','uman kli badchan','כבוד'),('כשמשהו משתבש','tav gamzu chometz','לטובה'),('אחריות אחד לשני','sira kamtza regel','אחיך'),('שמחה','badchan ilan chometz','שמחה'),('רחמים','egel gedi bruria','רחמים'),('שבת וחג','shabat chanuka chometz','שבת'),('אמונה ושאלות','bira tselamim moshe','אמונה'),('מחלוקת','achnai reish yareach','ריב'),('מה משאירים אחרינו','choni zaken munbaz','לדור')]
assert {y for _,s,_ in TOP for y in s.split()}<=set(ID),[y for _,s,_ in TOP for y in s.split() if y not in ID]
strip=lambda s:re.sub('[\u0591-\u05c7]','',s)
def sdata(): return [[x['id'],x['t'],x['q'],x['src'],strip(' '.join([x['t'],x['k'],x['q']]+[c for y in T[x['id']]['o'] for c,k in y['x']]))] for x in I]
CSS='''.hp form{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;margin-top:18px}.hp #hq{font-size:20px;min-height:56px;background:#fff;color:var(--ink);-webkit-text-fill-color:var(--ink);color-scheme:light;border-color:#fff}.hp #hq::placeholder{color:#5f6c85;-webkit-text-fill-color:#5f6c85}.hp form button{min-height:56px}
.hp .f{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}.hp .f button{min-height:44px;padding:6px 16px;border-radius:99px;font-weight:400}.hp .f button[aria-pressed=true]{background:var(--moon);color:var(--ink);font-weight:600}
.vr{background:var(--klaf);color:var(--ink);border-radius:18px;padding:14px 18px;margin-top:10px}.vr p{font:500 clamp(20px,5.4vw,23px)/1.65 "Frank Ruhl Libre",David,serif;margin:0;max-width:none}.vr mark{background:#f3e27a;color:var(--ink);border-radius:4px;padding:0 2px}.vr div{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:center;margin-top:6px}.vr a,.vr button{color:#2f4470;background:none;font:400 16px Rubik,Arial;padding:0;min-height:40px;display:inline-flex;align-items:center;text-decoration:underline;border-radius:4px}.vr .r{font-weight:600}
.tp details{margin-top:8px}.tp details .sl{margin:4px 0 12px}.tp .btn{margin-bottom:12px}#hst{min-height:1.6em;margin:16px 0 0}'''
def li(x): return f'<li><a href="/sipurim/{x["id"]}/"><b>{E(x["t"])}</b><span>{E(x["q"])}</span><small>{E(x["ss"])}</small></a></li>'
def search():
    b='<div class="hp"><h1>איפה זה כתוב?</h1><p class="lead">כותבים מילה או כמה מילים, ורואים איפה הן בתנ״ך ובסיפורי חז״ל.</p><form id="hf" role="search"><input id="hq" type="search" enterkeyhint="search" autocomplete="off" maxlength="60" aria-label="מה מחפשים בתנ״ך ובסיפורים" placeholder="למשל: לב טוב"><button>לחפש</button></form><div class="f" id="hk" role="group" aria-label="איפה מחפשים"></div><noscript><p>החיפוש צריך JavaScript. הנושאים והסיפורים כאן למטה עובדים גם בלי.</p></noscript><p id="hst" role="status"></p><div id="hr"></div></div>'
    b+='<div class="tp"><h2>לפי מה שמעסיק אתכם</h2><p>הנושאים הם שלנו, כדי לעזור למצוא. הסיפורים כלשונם, עם המקור.</p>'
    for t,s,w in TOP: b+=f'<details><summary>{t}</summary><ul class="sl">{"".join(li(ID[y]) for y in s.split())}</ul><a class="btn q" href="#q={w}" data-q="{w}">״{w}״ בתנ״ך</a></details>'
    return b+'</div><p class="src" style="margin-top:26px">נוסח התנ״ך: Tanach with Text Only, מתוך <a href="https://www.sefaria.org.il/texts/Tanakh?lang=he" target="_blank" rel="noopener" style="color:inherit">ספריא</a>, נחלת הכלל. 23,206 פסוקים, בכתיב של המקרא. מילה בסוגריים מרובעים היא הקרי. שם ה׳ נכתב יְיָ. החיפוש נעשה בטלפון שלכם, ומה שמחפשים לא נשלח אלינו.</p>'
def about():
    wa='https://wa.me/972535547113';lk='target="_blank" rel="noopener" style="color:var(--oil)"'
    b=f'''<h1>אודות, פרטיות ונגישות</h1><p class="lead">״שם טוב״ הוא כלי חינם של עמותת ידיעת דרך ישראל (ע״ר 580774503): טיולי שטח, מורשת וחילוץ בהתנדבות. לומדים כאן ביחד מרחוק, מוצאים פסוק לשם, תאריך עברי, ומה כתוב בגמרא על חלומות.</p>
<div class="row"><a class="btn" href="{wa}" target="_blank" rel="noopener">וואטסאפ של העמותה</a><a class="btn q" href="mailto:wayofisrael@gmail.com">מייל לעמותה</a><a class="btn q" href="https://www.wayofisrael.co.il" target="_blank" rel="noopener">לאתר העמותה</a></div>
<h2 id="takala">משהו לא עובד? לא רואים משהו?</h2><p>כותבים כאן מה קרה ובאיזה דף. זה מגיע לעמותה בלי שם, ולכן אי אפשר לענות מכאן. רוצים תשובה? בוואטסאפ או במייל.</p>
<form id="tf"><textarea id="tx" rows="4" maxlength="600" aria-label="מה לא עובד" placeholder="למשל: בחיפוש בקהלת לא רואים את מה שכתבתי"></textarea><div class="row"><button>לשלוח</button></div><p id="ts" role="status" class="src"></p></form>
<h2 id="pratiyut">מה נשמר, ואיפה</h2><ul class="ls">
<li><b>שמות, תאריכים וחלומות:</b> נשארים בטלפון שלכם. הם לא נשלחים אלינו. כששולחים קישור עם שם, השם נמצא בתוך הקישור.</li>
<li><b>חדר הלימוד:</b> קול ווידאו עוברים ישירות בין הטלפונים, ולא מוקלטים. צ׳אט לא נשמר אחרי שיוצאים. המחברת, הסימונים והתאריכים שקבעתם נשמרים בשרת שלנו מוצפנים, והמפתח נמצא רק בקישור שלכם. לכן גם אנחנו לא יכולים לקרוא אותם. חדר שלא נכנסו אליו 45 יום נמחק.</li>
<li><b>מי שיש לו הקישור נכנס.</b> שולחים אותו רק למי שלומד איתכם. הגיע בטעות למישהו אחר? בתוך החדר: ״עוד״, ואז ״קישור חדש לחדר״. הקישור הישן מתרוקן.</li>
<li><b>חיבור ישיר:</b> כדי ששני טלפונים ימצאו זה את זה, הם פונים לשרתים של Google ושל Cloudflare, ומעבירים זה לזה כתובת רשת (IP).</li>
<li><b>״מה כדאי לשפר״ ו״משהו לא עובד״:</b> מה שכתבתם נשמר אצלנו עד שנה, בלי שם. לא כותבים שם פרטים אישיים.</li>
<li><b>ספירה:</b> אנחנו סופרים כניסות ולחיצות עם Google Analytics, שמשתמש בעוגיות. בלי השמות שכתבתם ובלי מה שחיפשתם. בחדר הלימוד אין Google Analytics, ורק סופרים בשרת כמה חדרים נפתחו ולאיזה צעד הגיעו, בלי לדעת מי.</li>
<li><b>טקסטים מספריא:</b> פרשה, מפרשים וחלק מהפסוקים נטענים מהאתר של ספריא, והוא רואה איזה ספר ביקשתם.</li></ul>
<p>מדיניות הפרטיות של העמותה: <a href="https://www.wayofisrael.co.il/privacy" {lk}>באתר העמותה</a>.</p>
<h2 id="negishut">נגישות</h2><p>אנחנו רוצים שכל אחד יוכל ללמוד כאן, ובונים לפי ת״י 5568 והנחיות WCAG ברמה AA.</p><ul class="ls">
<li>כל טקסט, שדה וכפתור נבדקו מול הרקע שלהם, במצב בהיר ובמצב כהה.</li><li>אפשר להגיע לכל דבר במקלדת, ולהגדיל את התצוגה בדפדפן. בסיפורים, בקהלת ובחדר יש גם כפתורי א+ ו-א−.</li><li>מי שלא מדבר או לא שומע יכול ללמוד בחדר בכתב, בצ׳אט.</li><li>מי שביקש בטלפון פחות תנועה, לא רואה אנימציות.</li></ul>
<p><b>מה עוד חסר:</b> הדפים נבדקו בכלי אוטומטי (axe), ועוד לא עם אנשים שמשתמשים בקורא מסך. לשיחה חיה אין כתוביות. נתקלתם במשהו? נשמח לתקן.</p>
<p>רכז הנגישות של העמותה: עידן פרי, <a href="{wa}" {lk}>וואטסאפ 053-554-7113</a>, <a href="mailto:wayofisrael@gmail.com" style="color:var(--oil)">wayofisrael@gmail.com</a>. <a href="https://www.wayofisrael.co.il/הצהרת-נגישות" {lk}>הצהרת הנגישות של העמותה</a>. עודכן ב-28.12.2026.</p>
<h2 id="mekorot">מאיפה הטקסטים</h2><p>הפסוקים, הגמרא והמדרש מובאים כלשונם, ולכל אחד יש מקור וקישור. הכותרות, שאלות הדיון והצעדים בחדר הם שלנו, וכתוב לידם.</p><ul class="ls">
<li>נוסח המקרא המנוקד: כתב יד לנינגרד (Westminster Leningrad Codex, Open Scriptures Hebrew Bible, CC BY 4.0), בהשוואה ל״מקרא על פי המסורה״.</li><li>התלמוד, עם ניקוד וביאור הרב עדין שטיינזלץ: מהדורת ויליאם דוידסון, ספריא (CC BY-NC).</li><li>מדרש: Midrash Rabbah, Torat Emet (CC BY-NC). רש״י על קהלת: מהדורת מצודה (CC BY).</li><li>הלוח העברי: Hebcal.</li></ul>
<p>כאן קוראים וחושבים. מה לעשות בפועל, בהלכה, בבחירת שם או באבל, שואלים רב.</p>'''
    return b
ACSS='.sp .ls{padding-inline-start:20px;margin:8px 0 14px}.sp .ls li{margin-top:10px;line-height:1.55;max-width:64ch}.sp form textarea{margin-top:8px}'
AJS='''document.getElementById('tf').onsubmit=async e=>{e.preventDefault();const t=document.getElementById('tx'),s=document.getElementById('ts'),b=e.target.querySelector('button');if(!t.value.trim())return t.focus();b.disabled=true;s.textContent='שולחים…';try{const r=await fetch('/api/say',{method:'POST',body:JSON.stringify({r:0,x:t.value.trim(),w:'תקלה, '+innerWidth+'px, '+(/iP(hone|ad)|Mac/.test(navigator.userAgent)?'אפל':'אחר')+', '+(document.referrer?new URL(document.referrer).pathname.slice(0,40):'')})});if(!r.ok)throw 0;t.value='';s.textContent='תודה. קוראים כל מילה.'}catch{s.textContent='לא נשלח. מנסים שוב עוד רגע, או כותבים בוואטסאפ.'}b.disabled=false};'''
