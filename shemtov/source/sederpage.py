# "אזכרה, שלב אחרי שלב": מה עושים, מה אומרים, מי קורא מה, והמשפחה ביחד. מנהג = מקור וקישור. הצעה שלנו = כתוב שהיא שלנו
import json,html
Y='https://www.yeshiva.org.il/ask/';HD='https://www.hidabroot.org/';CH='https://he.chabad.org/library/article_cdo/aid/'
S=lambda u,t:f'<a class="mk" href="{u}" target="_blank" rel="noopener">{t}</a>'
CSS='''.sdr{--gap:14px}.sdr [hidden]{display:none!important}.sdr .bx{background:var(--klaf);color:var(--ink);border-radius:22px;padding:20px 18px;margin-top:18px}.sdr .bx h2{margin:0 0 6px}.sdr .bx h3{margin:18px 0 6px}.sdr .bx p{max-width:none}
.sdr .g2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:12px}.sdr .w{grid-column:1/-1}.sdr .bx label{font-size:16px;color:#3f4d68}.sdr .bx label small{display:block;color:#53607a}
.sdr .nk{display:inline-block;font-size:14px;line-height:1.35;border-radius:99px;padding:5px 12px;margin:0 0 8px;background:#16233f12;color:#16233f}.sdr .mk{font-size:15px;color:#2f4470}.sdr .lt .mk,.sdr>p .mk,.sdr details .mk,.sdr .stq .mk{color:var(--oil)}
.sdr .ppl{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.sdr .ppl button{min-height:44px;padding:8px 16px;border-radius:99px;font-weight:500;background:#16233f12;color:var(--ink)}.sdr .ppl button[aria-pressed=true]{background:var(--ink);color:#fff}
.sdr .add{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;margin-top:8px}
.sdr .who{list-style:none;padding:0;margin:12px 0 0}.sdr .who li{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,11em);gap:10px;align-items:center;padding:8px 0;border-top:1px solid #16233f22}.sdr .who select{min-height:44px}
.sdr .hi2{background:#ffe9a8;color:#16233f;border-radius:16px;padding:14px 16px;margin-top:14px}.sdr .hi2 b{font-size:19px}
.sdr .bar{position:sticky;top:53px;z-index:6;background:var(--sky);padding:10px 0;display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:22px}.sdr .bar progress{flex:1;height:12px;accent-color:#ffd257;min-width:80px}.sdr .bar button{min-height:44px;padding:6px 14px}
.sdr .s{scroll-margin-top:130px;background:var(--klaf);color:var(--ink);border-radius:22px;padding:18px;margin-top:16px}.sdr .s h3{font-size:clamp(25px,6.6vw,31px);font-weight:900}.sdr .s p{max-width:none;margin-top:8px}.sdr .s.dn{opacity:.72}.sdr .s.me{box-shadow:0 0 0 4px var(--oil)}
.sdr .rd{display:inline-block;background:#16233f;color:#fff;border-radius:99px;padding:5px 14px;font-weight:600;font-size:16px;margin-bottom:8px}.sdr .s.me .rd{background:var(--oil);color:var(--ink)}
.sdr.per>h1,.sdr.per>.lead,.sdr.per>.noprint{display:none}.sdr .pm{font-size:clamp(25px,7vw,34px)!important;line-height:1.5!important;white-space:pre-line}.sdr .pw{font-size:19px;white-space:pre-line}.sdr .pvw{border:2px dashed #16233f66;border-radius:18px;padding:16px;margin-top:16px;scroll-margin-top:70px}.sdr textarea{width:100%}.sdr #p_er{color:#8a1f11;font-weight:600}
.sdr .ps{font:500 calc(clamp(22px,6vw,26px)*var(--z,1))/1.8 "Frank Ruhl Libre",David,serif;margin:12px 0}.sdr .ps sup{font:400 12px Rubik,Arial;color:#6a6250;margin-inline-end:3px;vertical-align:.5em;line-height:0}.sdr .ps .nm{background:#ffe9a8;border-radius:6px;padding:0 5px}
.sdr .ot{display:grid;grid-template-columns:56px minmax(0,1fr);gap:12px;align-items:start}.sdr .ot>b{font:900 50px/1 "Frank Ruhl Libre",serif;color:#8a6a00;text-align:center;padding-top:10px}
.sdr .kd{list-style:none;padding:0;margin:12px 0}.sdr .kd li{padding:8px 0;border-top:1px solid #16233f1c}.sdr .kd .ps{margin:0}.sdr .kd i{font:600 16px Rubik,Arial;font-style:normal;color:#0d6847;display:block}
.sdr .ask{font:700 clamp(23px,6.2vw,29px)/1.35 "Frank Ruhl Libre",David,serif;margin:10px 0!important}.sdr .ck2{list-style:none;padding:0;margin:8px 0}.sdr .ck2 label{display:flex;gap:12px;align-items:flex-start;padding:9px 0;font-size:17px;color:var(--ink);line-height:1.45}.sdr .ck2 input{width:26px;height:26px;min-height:26px;flex:none;margin-top:1px;accent-color:#16233f;color-scheme:light}
.sdr .qs button{background:#16233f12;color:var(--ink);font-weight:500;min-height:44px;text-align:start;justify-content:flex-start;border-radius:14px}.sdr .qs button[aria-pressed=true]{background:var(--ink);color:#fff}.sdr .qs{display:grid;gap:8px;margin:10px 0}
.sdr canvas{width:100%;max-width:340px;height:auto;border-radius:16px;display:block;margin:14px 0}.sdr .stq{margin-top:12px}.sdr #fam{margin-top:22px}.sdr .bar progress{appearance:none;border:0;background:#ffffff2e;border-radius:9px;overflow:hidden}.sdr .bar progress::-webkit-progress-bar{background:#ffffff2e}.sdr .bar progress::-webkit-progress-value{background:#ffd257}.sdr .bar progress::-moz-progress-bar{background:#ffd257}.sdr .hi2 .src{color:#4d4632}.sdr .ps .nm{box-decoration-break:clone;-webkit-box-decoration-break:clone}.sdr .s .btn.q,.sdr .bx .btn.q,.sdr .bx button.q,.sdr .s button.q{color:var(--ink);box-shadow:inset 0 0 0 1.5px #16233f77}.sdr .s summary,.sdr .bx summary{color:var(--ink)}.sdr .s details,.sdr .bx details{border-color:#16233f22}.sdr .s summary::after,.sdr .bx summary::after{color:#8a6a00}.sdr details .mk{white-space:normal}.sdr .s .mk,.sdr .bx .mk,.sdr .s details .mk{color:#2f4470}
@media(max-width:430px){.sdr .who li{grid-template-columns:minmax(0,1fr) minmax(0,8.5em)}}
@media print{.sdr .noprint,.sdr .bar,.cvr,.sdr h1+p{display:none!important}.sdr .s{break-inside:avoid-page;border-top:1px solid #000!important;border-radius:0;padding:8px 0;margin:0;opacity:1!important}.sdr .s.lg{break-inside:auto}.sdr .ps{font-size:15pt;line-height:1.6}.sdr .rd{padding:0;border:1px solid #000;padding:0 8px}.sp{max-width:none;padding:0}}'''
FAQ=[
('מתי עושים אזכרה?',f'<p>ביום הפטירה לפי הלוח העברי, בכל שנה. היום מתחיל בערב שלפניו. <a href="/azkara/">כותבים כאן תאריך לועזי, ומקבלים את עשר השנים הבאות עם תזכורת</a>. בשנה הראשונה, אם הקבורה הייתה כמה ימים אחרי הפטירה, יש מנהגים שונים, ושואלים רב. {S(Y+"?id=109561","הרב נועם דביר מייזלס, אתר ישיבה")}</p>'),
('אי אפשר באותו יום. מותר ביום אחר?',f'<p>כן. רצוי ביום עצמו, ואם אי אפשר, עולים לפניו או אחריו. {S(Y+"32825","אתר ישיבה")} מי ששכח יכול לעשות את האזכרה למחרת, או ביום אחר שירצה. {S(HD+"article/231036","הידברות")}</p>'),
('יוצא בשבת. מה עושים?',f'<p>בשבת לא עולים לבית העלמין. מקדימים ליום שישי או דוחים ליום ראשון. את נר הנשמה מדליקים לפני כניסת השבת. {S(Y+"55631","אתר ישיבה")} {S(CH+"3414884","חב״ד")}</p>'),
('באילו ימים לא עולים לקבר?',f'<p>בשבת ובחג לא עולים. גם בחול המועד נוהגים שלא לעלות, ויש שנמנעים גם בראש חודש ובחודש ניסן. בחנוכה ובפורים יש מנהגים שונים. אז מקדימים או דוחים. {S(HD+"question/272776","הידברות")} {S(Y+"63737","אתר ישיבה")}</p>'),
('חייבים לעלות לקבר?',f'<p>לא. הרב יעקב אריאל כותב שאין חובה לעלות לבית הקברות, ושעיקר האזכרה הוא בלימוד, בצדקה ובאמירת קדיש בבית הכנסת. אפשר לקרוא הכול מהבית. {S(Y+"24756","אתר ישיבה")}</p>'),
('אין עשרה גברים. זה נחשב?',f'<p>כן. לא חייבים מניין כדי לעלות לקבר. קוראים תהילים ואת תפילת האשכבה, ורק את הקדיש לא אומרים. קדיש אפשר לומר באותו יום בבית הכנסת, או לבקש ממישהו שיאמר. {S(Y+"60043","אתר ישיבה")} {S(HD+"question/303726","הידברות")}</p>'),
('מספיק שאחד קורא, או שכולם צריכים?','<p>לא מצאנו כלל שקובע. אפשר שאחד קורא בקול וכולם מקשיבים, ואפשר להתחלק. כאן אנחנו מציעים להתחלק, כדי שלכל אחד יהיה חלק.</p>'),
('נשים ובנות משתתפות?',f'<p>קוראות תהילים ומדליקות נר כמו כולם. על אמירת קדיש של בת על אביה או אמה יש דעות שונות, ולכן שואלים את הרב שלכם. {S("https://www.ynet.co.il/article/4231877","הרב שמואל שפירא, ynet")}</p>'),
('להביא ילדים?',f'<p>אין איסור. יש שנוהגים לא להביא ילדים קטנים לבית העלמין, וכדאי לחשוב אם זה יפחיד אותם. {S(Y+"?id=144168","אתר ישיבה")} ילד שנשאר בבית יכול לקרוא אות אחת משם, או לספר מה הוא זוכר.</p>'),
('כהן במשפחה',f'<p>כהן לא מתקרב לקבר פחות מארבע אמות, בערך שני מטרים, גם לא של הוריו, ולא עומד מתחת לעץ שמעל קבר. יש בתי עלמין עם שביל לכוהנים. אם אין, קורא מבחוץ או מהבית. בת כהן ואשת כהן נכנסות. {S(Y+"6663","אתר ישיבה")} {S(Y+"1608","ועוד תשובה")}</p>'),
('לא כולם במשפחה מדברים',f'<p>זה קורה. הרב אריאל כותב שאין חובה לעלות יחד, ושכבוד הנפטר הוא שהמשפחה תתכנס כולה. {S(Y+"24756","אתר ישיבה")} אפשר להתחיל קטן. מתחת לטופס למעלה יש ״הזמנה אישית״: קישור לאדם אחד, שנפתח בזיכרון טוב, ושכל תשובה עליו טובה.</p>'),
('קבורים שם שניים, למשל סבא וסבתא',f'<p>ראוי לקרוא כמה פרקי תהילים גם ליד השני, ולהניח אבן על כל קבר. {S(Y+"69920","אתר ישיבה")}</p>'),
('למה שמים אבן?',f'<p>״משום כבוד המת, להראות שהוא היה על קברו.״ {S("https://he.wikisource.org/wiki/שולחן_ערוך_אורח_חיים_רכד_יב","באר היטב, אורח חיים רכד")} פרחים? מי שרוצה לתת משהו לזכרו, נותן במקומם צדקה. {S(CH+"1935872","חב״ד")}</p>'),
('לא יודעים את שם האם או האב',f'<p>אצל רוב הספרדים מזכירים את שם האם, ואצל אשכנזים ויוצאי תימן את שם האב. אלה מנהגים, וזה לא מעכב. לא ידוע שם האם? נהוג לומר ״בן שרה״ או ״בת שרה״. {S(Y+"140877","אתר ישיבה")} {S(Y+"49456","ועוד תשובה")}</p>'),
('שבעה, שלושים וגילוי מצבה',f'<p>גם שם קוראים את אותם פרקים ואת אותיות השם, כך שהדף מתאים. {S(Y+"70796","אתר ישיבה")}</p>')]
def body(host):
    sd=json.dumps(json.load(open('seder.json')),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    short=''.join(f'<li><div>{x}</div></li>' for x in [
     f'<b>ערב לפני: נר נשמה</b>מדליקים עם השקיעה, והוא דולק עד הערב שאחרי. {S("https://he.chabad.org/4725369","חב״ד")}',
     f'<b>בקבר: תהילים</b>שבעה פרקים: ל״ג, ט״ז, י״ז, ע״ב, צ״א, ק״ד, ק״ל. {S(Y+"69920","אתר ישיבה")}',
     f'<b>אותיות השם</b>בתהילים קי״ט יש שמונה פסוקים לכל אות. קוראים את האותיות של השם, ואחריהן נ, ש, מ, ה: ״נשמה״. {S(Y+"70796","אתר ישיבה")}',
     '<b>קדיש</b>רק כשיש עשרה. אין? ממשיכים בלעדיו.',
     f'<b>אל מלא רחמים, או השכבה</b>אשכנזים אומרים את הראשון, ספרדים את השנייה. אפשר גם בלי מניין. {S(Y+"45957","אתר ישיבה")}',
     '<b>אבן על הקבר, ומים לידיים ביציאה</b>'+S(CH+'4474530','חב״ד'),
     f'<b>אחר כך, ביחד</b>משהו קטן לאכול, עם ברכות בקול, וסיפורים. {S(HD+"article/231029","הידברות")}'])
    return f'''<div class="sdr" id="az"><h1>אזכרה, שלב אחרי שלב</h1><p class="lead">לא צריך לדעת ולא צריך להיות דתיים. כותבים את השם, והדף מוביל: מה מביאים, מה קוראים, מי קורא, ואיך עושים מזה רגע של כל המשפחה. יש כאן גם מקום לכם: למילה, לזיכרון, ולנשום.</p>
<noscript><p class="lead">כדי לקבל את הפסוקים לפי השם צריך JavaScript. הסדר הקצר והתשובות כאן למטה עובדים גם בלי.</p></noscript>
<div id="inv" class="bx klaf" hidden></div>
<form id="fm" class="bx klaf noprint" hidden autocomplete="off"><h2>את מי זוכרים?</h2>
<div class="g2"><label class="w">מי זה בשבילכם? (לא חובה)<select id="rl"><option value="">בוחרים</option><option>אבא</option><option>אמא</option><option>סבא</option><option>סבתא</option><option>בעלי</option><option>אשתי</option><option>אח</option><option>אחות</option><option>בן</option><option>בת</option><option>דוד</option><option>דודה</option><option value="">אחר</option></select></label><label>השם, בעברית<input id="n" maxlength="30" placeholder="למשל: אברהם"></label><label>הוא או היא<select id="g"><option value="z">הוא</option><option value="n">היא</option></select></label>
<label class="w">מה המנהג במשפחה<select id="u"><option value="m">ספרדים ועדות המזרח</option><option value="a">אשכנזים</option><option value="s">אשכנזים, נוסח ספרד (חסידי)</option><option value="x">לא יודעים</option></select></label>
<label class="w"><span id="pl">שם האם</span><input id="p" maxlength="30" placeholder="אפשר להשאיר ריק"></label>
<label>יש עשרה גברים?<select id="m"><option value="1">כן</option><option value="0">לא, או לא בטוח</option></select></label><label>כמה זמן יש<select id="l"><option value="1">הסדר המלא</option><option value="0">קצר: אותיות השם</option></select></label></div>
<p class="src" id="tm" role="status"></p>
<div class="row"><button type="button" class="go" id="go">לסדר המלא, לפי השם</button><button type="button" class="q" id="nw">אזכרה של מישהו אחר</button></div>
<details id="fam"><summary>להזמין את המשפחה, עם חלק לכל אחד</summary>
<span class="nk">הצעה שלנו, לא חלק מהסדר</span><p>כותבים מי משתתף, גם מי שרחוק ויקרא מהבית. כל אחד מקבל חלק, ובקישור הוא רואה מה שלו.</p>
<div class="add"><input id="r" maxlength="20" aria-label="שם פרטי של משתתף" placeholder="שם פרטי, למשל: דנה"><button type="button" id="ra">להוסיף</button></div><div class="ppl" id="rs"></div>
<ul class="who" id="wh"></ul>
<div class="g2"><label>תאריך<input id="d" type="date"></label><label>שעה<input id="h" type="time"></label><label class="w">איפה נפגשים<input id="w" maxlength="60" placeholder="למשל: בית העלמין ירקון, שער 2"></label></div><p id="dw" role="status"></p>
<div class="row"><a class="btn go" id="iv" target="_blank" rel="noopener">לשלוח למשפחה בוואטסאפ</a><button type="button" class="q" id="ic">להעתיק את הקישור</button></div><p class="src">השמות נמצאים רק בקישור ובטלפון שלכם. הם לא נשמרים אצלנו. מי שיש לו הקישור רואה אותם.</p></details>
<details id="per"><summary>הזמנה אישית, למי שקשה לו לבוא</summary>
<span class="nk">הצעה שלנו, לא חלק מהסדר</span><p>יש מי שמעדיף לבוא לבד, ויש מי שהתרחק. זה קישור לאדם אחד. הוא נפתח בזיכרון טוב, והתשובה יכולה להיות כל דבר: לבוא ביחד, לבוא לבד, לקרוא מהבית, לכתוב זיכרון, או לא הפעם.</p>
<ol class="stq"><li><div>כותבים דבר אחד טוב שזכור לכם.</div></li><li><div>בוחרים משפט מוכן, או כותבים לבד.</div></li><li><div>רואים מה יופיע אצל מי שמקבל, ואז שולחים.</div></li></ol>
<div class="g2"><label>למי<input id="p_to" maxlength="20" placeholder="שם פרטי"></label><label>הפנייה<select id="p_tg"><option value="z">לגבר</option><option value="n">לאישה</option></select></label><label>ממי<input id="p_fr" maxlength="20" placeholder="השם שלכם"></label><label>השולח או השולחת<select id="p_sg"><option value="z">גבר</option><option value="n">אישה</option></select></label>
<label class="w"><span id="p_ml">דבר אחד טוב שזכור לכם</span><textarea id="p_me" rows="3" maxlength="220" placeholder="למשל: בכל יום שישי היה מתקשר לשאול אם אכלנו"></textarea></label></div>
<h3>למה זה חשוב לי</h3><div class="qs" id="p_ch"></div><label>אפשר לשנות, או לכתוב לבד<textarea id="p_wy" rows="3" maxlength="260"></textarea></label>
<p id="p_er" role="status"></p><div class="row"><button type="button" id="p_see">לראות מה יופיע</button><a class="btn go" id="p_go" href="#" target="_blank" rel="noopener">לשלוח בוואטסאפ</a><button type="button" class="q" id="p_cp">להעתיק את ההודעה</button></div>
<p>כדאי לשלוח פעם אחת, בלי תזכורות, ועדיף שישלח מי שהקשר איתו הכי רגוע. התאריך והמקום נלקחים מ״להזמין את המשפחה״, אם מילאתם.</p><p class="src">מה שכתבתם נמצא רק בקישור ובטלפון שלכם, ולא נשמר אצלנו. לא תקבלו סימן שהקישור נפתח.</p>
<div id="p_v" class="pvw" hidden></div></details></form>
<div id="sd"></div>
<div class="noprint"><div class="lt"><h2>הסדר בקצרה</h2><ol class="stq">{short}</ol></div>
<h2>שאלות שכולם שואלים</h2>{''.join(f'<details><summary>{q}</summary>{a}</details>' for q,a in FAQ)}
<p class="src" style="margin-top:24px">המנהגים כאן הובאו מתשובות של רבנים ומספרי הלכה, עם קישור לכל דבר. הם משתנים בין עדות ובין משפחות, ומנהג המשפחה שלכם קודם. בשאלה למעשה שואלים רב. התהילים: כתב יד לנינגרד, בהשוואה לספריא. הקדיש, אל מלא רחמים, ההשכבה וברכת בית העלמין: הסידור בוויקיטקסט. שם ה׳ נכתב יְיָ. הדף לא מיועד לשימוש בשבת ובחג.</p></div></div>
<script>self.SD={sd};self.HST={json.dumps(host)}</script>'''
