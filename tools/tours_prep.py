#!/usr/bin/env python3
"""Step 1 of 3 of our own routes (tours): which places a route may pass, and where a route may not go at all.
usage: python3 tools/tours_prep.py build/il web/app OUT_DIR   -> pois.json, bad.pickle"""
import sys, json, pickle
from shapely.geometry import shape, Point, LineString
from shapely.ops import unary_union, polygonize
from shapely import STRtree
IL, APP, OUT = sys.argv[1:4]
geo = lambda f: [shape(json.loads(l)['geometry']).buffer(0) if 'Polygon' in l[:140] or True and json.loads(l)['geometry']['type'].endswith('Polygon') else shape(json.loads(l)['geometry']) for l in open(f'{IL}/{f}.geojsonl')]
km = 0.0095
mil = [g for g in geo('military')]
ab = [g.buffer(1.5 * km) for g in geo('oslo')]
lines = [shape(json.loads(l)['geometry']) for l in open(f'{IL}/bounds.geojsonl')]
border = unary_union(lines)
from shapely.geometry import box
wb = [unary_union([g.buffer(6 * km) for g in geo('oslo')]).buffer(-5 * km), box(35.2, 31.49, 35.6, 32.40)]        # Judea, Samaria and the valley: no route is built there by a machine
bad = unary_union(ab + wb + [border.buffer(2 * km)])
pickle.dump({'mil': unary_union(mil), 'bad': bad}, open(f'{OUT}/bad.pickle', 'wb'))
S = json.load(open(f'{APP}/search.json')); K = S['k']; D = json.load(open(f'{APP}/details.json'))['r']; H = json.load(open(f'{APP}/heritage.json'))['places']; ST = json.load(open(f'{APP}/stories.json'))['s']; W = json.load(open(f'{APP}/water.json'))
det = {(d[0], d[1]): d for d in D}
WT = dict(spring=2.4, waterfall=3, view=2.2, fort=3, cave=1.5, site=1, camp=.8, picnic=.5, water=1, ruins=.6, well=.8, **{'pass': 2.5, 'peak': .6})
import re
GEN = {'הבאר', 'קבר', 'מצפור', 'מצפה', 'תצפית', 'זולה', 'זולה ותצפית', 'הכסא', 'קפלה', 'מפלון', 'פילבוקס', 'מקווה', 'הזולה לסוסים', 'מערת קבורה', 'פרגולה ותצפית', 'בית משאבה', 'מגדל שמירה', 'מגדל תצפית', 'תצפית מצפור', 'בונקרים בריטיים', 'גת יין', 'אבן ים', 'קיר המכוניות', 'העץ הבודד'}
HURT = re.compile(r'אנדרט|לזכר|הנצחה|לחללי|קורבנות|זיכרון|מטווח|נקודת טריג|ספרי|בסיס|מבנה|תחנת|ז"ל|ספסל|אוטובוס|השמונה|יניב|תצפיתניות|מכוניות')       # places of mourning are not stops of a drive that a machine puts together
bad_name = lambda n: n in GEN or HURT.search(n) or not re.fullmatch(r"[א-ת\s'\"״׳()\-–־]{3,40}", n)
P = []; from shapely.prepared import prep; pb = prep(bad); pm = prep(unary_union(mil))
seen = set()
def add(n, k, p, w):
    q = Point(p); key = (n, round(p[0], 2), round(p[1], 2))
    if key in seen or pb.contains(q) or pm.contains(q): return
    seen.add(key); P.append([n, k, round(p[0], 5), round(p[1], 5), w])
sn = {n for s in ST for n in s['on']}
for h in H: add(h['n'], 'heritage', h['p'], 3)
for e in S['e']:
    k = K[e[1]]
    if k not in WT or not e[0] or bad_name(e[0]): continue
    d = (round(e[2] * 1e5), round(e[3] * 1e5)) in det
    add(e[0], k, e[2:4], WT[k] + (1.5 if d else 0) + (4 if e[0] in sn else 0))
starts = [[e[0], K[e[1]], e[2], e[3]] for e in S['e'] if K[e[1]] in ('village', 'hamlet', 'town', 'camp', 'picnic', 'view', 'site', 'spring', 'ruins', 'farm') and e[0] and not bad_name(e[0]) and not pb.contains(Point(e[2:4]))]
json.dump({'p': P, 's': starts}, open(f'{OUT}/pois.json', 'w'), ensure_ascii=False); print(len(P), len(starts))
