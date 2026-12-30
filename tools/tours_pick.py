#!/usr/bin/env python3
"""Step 3 of 3: the drives that stay. No fire zone, nothing near a border or in the areas of Judea and Samaria, no two that share a third of their way.
usage: python3 tools/tours_pick.py /tmp/rt N"""
import sys, json, pickle, collections
from shapely.geometry import LineString
from shapely.prepared import prep
T, N = sys.argv[1], int(sys.argv[2])
B = pickle.load(open(T + '/bad.pickle', 'rb')); C = json.load(open(T + '/cand.json')); km = .0095
REG = lambda p: 'צפון' if p[1] >= 32.55 else 'מרכז' if p[1] >= 31.9 else 'שפלה' if p[1] >= 31.5 else 'נגב צפוני' if p[1] >= 31.0 else 'הר הנגב' if p[1] >= 30.4 else 'ערבה'
pm, pb = prep(B['mil']), prep(B['bad']); ok = []
for c in C:
    l = LineString(c['pts'])
    if pm.intersects(l) or pb.intersects(l): continue
    c['line'] = l; c['reg'] = REG(c['pts'][0]); ok.append(c)
lc = json.loads
from shapely.geometry import shape
from shapely import STRtree
G, KD = [], []
for l in open('build/il/landcover.geojsonl'):
    j = json.loads(l); k = j['properties'].get('kind') or j['properties'].get('k'); g = shape(j['geometry']); G.append(g if g.is_valid else g.buffer(0)); KD.append(k)
tree = STRtree(G); FARM, WILD, TOWN = {'farm', 'farmland', 'orchard', 'vineyard', 'crop'}, {'forest', 'wood', 'scrub', 'grass', 'heath', 'park', 'bare', 'sand'}, {'residential', 'urban', 'industrial', 'built'}
def share(l):
    t = collections.Counter()
    n = 60
    for i in range(n):
        p = l.interpolate((i + .5) / n, normalized=True)
        ks = {KD[j] for j in tree.query(p, predicate='within')}
        t['farm'] += bool(ks & FARM); t['wild'] += bool(ks & WILD); t['town'] += bool(ks & TOWN)
    return {k: round(v / n, 2) for k, v in t.items()}
PR = [shape(json.loads(l)['geometry']) for l in open('build/il/protected.geojsonl')]; PR = [g if g.is_valid else g.buffer(0) for g in PR]; ptree = STRtree(PR)
from shapely.geometry import Point, box
NEAR = [box(34.2, 31.2, 34.62, 31.62)]                     # by the Gaza border
NORTH = lambda p: p[1] > 33.02 and p[0] < 35.62             # by the Lebanon border
keep = []
for c in ok:
    c['lc'] = share(c['line']); f, w, u = (c['lc'].get(k, 0) for k in ('farm', 'wild', 'town'))
    if f > .4 or u > .08: continue
    if any(g.intersects(c['line']) for g in NEAR) or any(NORTH(p) for p in c['pts']): continue
    c['res'] = round(sum(bool(len(ptree.query(c['line'].interpolate((i + .5) / 60, normalized=True), predicate='within'))) for i in range(60)) / 60, 2)
    if c['res'] > (.3 if c['pts'][0][1] > 31.2 else .45): continue
    c['score'] += w * 6 - f * 6 - u * 20; keep.append(c)
ok = keep
print('clear of zones', len(ok), collections.Counter(c['reg'] for c in ok))
ok.sort(key=lambda c: -c['score']); pick = []; used = collections.Counter(); perreg = collections.Counter()
for c in ok:
    if len({s[0] for s in c['stops']} & {s[0] for q in pick for s in q['stops']}) > 1: continue
    if any(used[s[0]] >= 2 for s in c['stops']): continue
    if any(q['line'].distance(c['line']) < .02 and c['line'].intersection(q['line'].buffer(.0006)).length / c['line'].length > .3 for q in pick): continue
    if perreg[c['reg']] >= N / 4: continue
    pick.append(c); perreg[c['reg']] += 1
    for s in c['stops']: used[s[0]] += 1
    if len(pick) >= N: break
print(len(pick), perreg)
for c in pick: c.pop('line')
json.dump(pick, open(T + '/pick.json', 'w'), ensure_ascii=False)
for i, c in enumerate(sorted(pick, key=lambda c: -c['pts'][0][1])): print(i, c['reg'], c['s'], '→', c['e'], 'מעגלי' if c['loop'] else '', c['km'], 'dirt', c['dirt'], 'rep', c['rep'], 'res', c['res'], 'g', c['g'][:6], '|', ' ; '.join(f"{s[0]}({s[1]},{s[3]})" for s in c['stops']))
