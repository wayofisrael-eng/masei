#!/usr/bin/env python3
"""What the nonprofit's people told us about climbs -> web/app/climbs.json. usage: python3 tools/climbs_make.py answers.json climbs_list.json web/app/climbs.json
answers.json: {"c12": {...}} as the questionnaire (artifact fbbb58c7) keeps it. Only a climb with a car goes in. 'grp' (fit for our own trips) and 'pic' stay with us, and so do the free words, except those in TX. PH: our photo of the climb itself."""
import sys, json
# what waits: x10 has no place in the open map; c17, by the map a footpath and not for cars. Idan, 30.12: he does not remember, so it stays out
HOLD = {'x10', 'c17'}
A = json.load(open(sys.argv[1])); L = {c['id']: c for c in json.load(open(sys.argv[2])) if c['id'] not in HOLD}; out = {}
OB = [0, 1, 2, 3, 4, 5, 6, 7, 8]                             # the same order as POB in app.js; 9 = nothing special
DIR = ['נוסעים בו בעלייה', 'נוסעים בו בירידה', 'נוסעים בו בשני הכיוונים']; BY = ['יש מעקף', 'אין מעקף', '']; TURN = ['אפשר להסתובב באמצע', 'אי אפשר להסתובב באמצע', 'אפשר להסתובב רק בהתחלה']; ALONE = ['נסע בו גם רכב אחד לבד', 'אנחנו נוסעים בו לפחות שני רכבים']; RAIN = ['נסענו בו גם אחרי גשם', 'אחרי גשם אנחנו מחכים שיתייבש', 'בחורף אנחנו לא נוסעים בו']; WHEN = ['2026', '2025 או 2024', 'לפני יותר משנתיים']
TX = {'c30': 'גם המעקף לא קל'}; PH = {}
g = lambda l, i: l[i] if isinstance(i, int) and 0 <= i < len(l) else ''
for k, a in A.items():
    c = L.get(k)
    if not c or a.get('did') != 1 or a.get('lv') is None: continue
    out[c['n']] = {x: y for x, y in dict(p=c['p'], who='עידן פרי', y=g(WHEN, a.get('when')), lv=a['lv'] + 1, o=[i for i in a.get('ob', []) if i in OB], dir=g(DIR, a.get('dir')), by=g(BY, a.get('by')), turn=g(TURN, a.get('turn')), alone=g(ALONE, a.get('alone')), rain=g(RAIN, a.get('rain')), cell=a.get('cell', 3), tx=TX.get(k, ''), ph=PH.get(c['n'], '')).items() if y != ''}
json.dump({'v': 1, 'c': out}, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(out), list(out))
