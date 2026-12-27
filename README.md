# מסעי (Masei)

ניווט שטח לרכבי 4X4, של עמותת ידיעת דרך ישראל (ע"ר 580774503). גרסת ניסוי.

- האפליקציה: https://wayofisrael-eng.github.io/masei/
- `web/app` — קוד האפליקציה (דף אחד, בלי שרת). קובצי המפה אינם כאן: הם נבנים ומוגשים מהענף `gh-pages`.
- `tools` — הכלים שבונים את המפה, את קובץ השטח (`terrain.json`), את האתר (`make_site.py`) ואת הבדיקות.
- נתוני המפה: © משתתפי OpenStreetMap, ברישיון ODbL. רכיבי קוד פתוח ורישיונותיהם: `web/app/licenses.txt`.

Masei is an off-road navigation web app for 4x4 drivers in Israel, by the nonprofit Yediat Derech Yisrael. Trial version.
The app is a static site: map tiles (PMTiles built from OpenStreetMap), a service worker for offline use, and everything else computed on the device.
