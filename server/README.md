# השרת של מסעי
חשבון AWS נפרד של העמותה, אזור תל אביב. עידן אישר את הרשימה הזאת ב-27.12.2026.

| מה | מה נשמר | מה לא |
|---|---|---|
| הצעת תיקון | מה שנכתב, על איזה מקום או מסלול, סוג התיקון, גרסת מסעי. נמחק אחרי שנה, אלא אם אושר | שם, טלפון או מיקום של השולח, אלא אם כתב אותם בעצמו |
| זמן נסיעה | מסלול, דקות בתנועה, סוג רכב, חודש. רק בלחיצה של הנהג | מיקום, שעה, מזהה |
| נקודה ששותפה | שם, הערה, המקום, כינוי אם נכתב, חודש, תמונות וסרטונים. של רשום: המילים מיד, תמונה וסרטון רק אחרי אישור. מי שהוסיף יכול לערוך ולמחוק | טלפון, מייל, מזהה, המיקום של המשתמש |
| הרשמה (0.20) | שם או כינוי, סוג רכב ואזור אם נבחרו, חודש ההרשמה, חודש הפעילות האחרון, וכמה דברים הוסיף. המפתח נשמר בטלפון, ובשרת רק טביעה שלו. נמחק בלחיצה, או לבד אחרי שנתיים בלי פעילות | טלפון, מייל, סיסמה, מיקום, מסלולים, מה חיפש |
| מי שלא נרשם (0.20) | נקודה או דיווח שלו מחכים לאישור, ואף משתמש לא רואה אותם לפני כן | |
| "זה לא נכון" על נקודה (0.20) | קוד מוצפן שלא ניתן לקשר לנקודות אחרות. אחרי שלושה רשומים הנקודה יורדת ומחכה לאישור | מי סימן |
| טיול | מה שהמארגן כתב, ומי שסימן את עצמו: שם, רכב, תפקיד, מוכן או לא. רואה כל מי שיש לו הקישור. שמות נמחקים כשבועיים אחרי הטיול, הטיול אחרי 60 יום | טלפון, מייל, מיקום |
| דף ציבורי של טיול | רק אם המארגן פתח: שם הטיול, תאריך, אזור, רכב, מארגן, וקישור לקבוצת וואטסאפ. ללוח נכנס רק אחרי אישור | שמות המשתתפים, נקודת המפגש |
| דיווח מהדרך | סוג (חסום, שער, בוץ, חול, מים, סחף, בור, גדר, עבודות, בעלי חיים, שריפה, סכנה), המקום, השעה בעיגול, וכמה אמרו "עדיין שם" או "כבר לא שם". המפתח למחיקה נשמר רק בטלפון של מי שדיווח. כדי שאדם אחד לא יצביע פעמיים נשמר ליד הדיווח קוד מוצפן שנגזר ממספר הרשום. אי אפשר לקשר את הקוד בין דיווחים, והוא נמחק יחד עם הדיווח. רק מי שהפעיל שיתוף. נמחק לבד אחרי יום עד שבוע | מי דיווח |
| ספירה | כמה פתיחות, נסיעות, האזנות ותקלות ביום | כל דבר שמזהה מישהו |

זמן מוצג רק משלוש נסיעות. תיקון מוצג רק אחרי אישור. כתובות IP לא נשמרות ולא נכתבות ליומן.

- 0.32: `COUNT` holds more anonymous totals (new, week, month, from-site, game, task, pic, sos and others). `USR` may hold `memo` and `step`, written by the administrator, only beside someone who asked to hear from the nonprofit; they go when he no longer wants to. `CALLOG` keeps the number, area and days of a rescue call for 400 days, without the car, the words or the caller.

- 0.34: a road report may be permanent (`fx`, set by the administrator, or 60 days once three people said it is still there; 365 days at most). People who pass say "still there", "there is a way round", "only a high vehicle passes", or write a short line, which is shown only after approval. `RIDE` counts numbers about the guidance (180 days, no position and no name). `RIDES` holds a drive that the driver chose to send for checking: the line without its first and last 300 metres, and the moments the guidance failed; 90 days, deleted at the driver's touch or with the registration.
- 0.35: `POST /grp` keeps one drive with one leader. The leader's key and every member's key are kept as hashes. An invitation has a role (vehicle, navigator, children, home) and can be replaced or cancelled. The exact position of a vehicle goes only to the vehicles, the leader and whoever navigates; home and the children get it rounded to about 100 metres; nothing is asked of a phone that only looks. All positions are wiped when the leader ends the drive, and the whole group is gone 24 hours after setting out, or 14 days after it was made. Caps a day: 200 new groups, 150,000 requests. Events counted without anybody's name: grp, join, free.
- 0.39: `POST /push`: a phone that asked for notices. Kept: the address its browser gave for them, whose registration it is, which of three things (a call near, what happened after him, "are you back?"), a place rounded to ten kilometres only for calls, and the hour of return until it passes. The message that leaves is empty; the phone asks us what it is. Never on Shabbat or a festival (rest.json), calls only 06:30-23:00, ten a day at most. The key of the notices is made from the secret of the server. An EventBridge rule, masei-tick, every five minutes.
- 0.39: `POST /reg` with `g`: the signed note of Google, checked here. Kept: a digest of the number of the account beside the registration. No mail, no name. Closed while GOOGLE is empty.
- 0.39: `POST /call` takes Liri's numbers also as text, a time in milliseconds or as a date, a place the other way round. 99999 is the test call.
