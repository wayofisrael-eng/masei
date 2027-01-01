המקור של האתר. בונים: `npm i`, `python3 nachman.py && python3 stories.py && python3 assemble.py && python3 site.py` (הנתיב OUT ב-site.py). תמונות שיתוף: `python3 imgst.py` לפני `site.py`. כל הטקסט בריבוע האמצעי, כי וואטסאפ חותך את הצדדים. כלי חדש מקבל שורה ב-L. אייקונים: `python3 img.py`.
בודקים: `python3 t_room.py`, `t_new.py` (סיפורים, רמות, הובלה, הזמנה), `t_site.py` ו-`t_eye.py` (קריאות: כל טקסט ושדה מול הרקע שלו). ואז commit ו-push.
סיפור חדש: הטקסט מספריא נכנס ל-`st_raw.json`, ושורה ל-`S` ב-`stories.py`, תמיד בסוף הרשימה (המספר שלו שמור בחדרים).
`tnk.json`: כל התנ״ך לחיפוש, במספור הפסוקים העברי (23,206), עם הקרי בסוגריים. נבדק מול ספריא פסוק אחרי פסוק. קובץ `tanakh.json` הישן במספור הנוצרי: לא לקחת ממנו מראי מקום.
`t_now.py`: מסך ההמתנה ו״אפשר עכשיו?״, גם כשהטלפון עובר לוואטסאפ והדף נעצר באותו רגע.
הבדיקות צריכות `pip install 'moto[dynamodb]' boto3 playwright` ואת `tanakh.json`, שלא נמצא כאן. בונים אותו מהחבילה morphhb: `node -e "const b=require('morphhb'),o={};for(const k in b)o[k]=b[k].map(c=>c.map(v=>v.map(w=>w[0].replace(/\//g,'')).join(' ')));require('fs').writeFileSync('tanakh.json',JSON.stringify(o))"`.
עוד בדיקות: `t_full.py` (חיפוש, אודות, חזרה, קישור חדש לחדר, שעון בחו״ל), `t_base.py` (נגישות axe, גודל שדות ולחיצה, בלי JavaScript, טלפון שוכב), `t_refs.py` (כל מראה מקום מול הטקסט).

## `/seder-azkara/`: סדר האזכרה
`seder_data.py` בונה את `seder.json` (תהילים, קי״ט לפי אותיות, קדיש, השכבה, ברכות). `sederpage.py` הוא הדף, הטופס, השאלות והמקורות. `src2/seder.js` בונה את הסדר בטלפון. השם נמצא רק אחרי `#` בקישור. הקרבה, המכתב והתמונה נשארים בטלפון ולא נכנסים לקישור. בדיקה: `python3 t_seder.py`. מה ששלנו מסומן בדף "הצעה שלנו".
