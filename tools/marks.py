#!/usr/bin/env python3
"""Which trail marking a route, a catalogue road or a named road follows, by the open map: mk = [[colour, km], ...], longest first.
usage: python3 tools/marks.py build/il/roads.geojsonl web/app/routes.json web/app/catalog.json web/app/lines.json"""
import json, sys, collections, shapely
from shapely import STRtree
from shapely.geometry import LineString, shape
from pyproj import Transformer
T = Transformer.from_crs(4326, 2039, always_xy=True).transform; ROADS, *OUT = sys.argv[1:]
G, M = [], []
for l in open(ROADS, encoding='utf-8'):
    if '"mk"' not in l: continue
    f = json.loads(l); p = f['properties']; g = shape(f['geometry'])
    for q in getattr(g, 'geoms', [g]): x, y = T(*zip(*[c[:2] for c in q.coords])); G.append(LineString(zip(x, y))); M.append({p['mk'], p.get('mk2')} - {None})
tree = STRtree(G); print(len(G), 'marked ways')
def dec(a):
    x, y = a[0], a[1]; o = [(x / 1e5, y / 1e5)]
    for i in range(2, len(a), 2): x += a[i]; y += a[i + 1]; o.append((x / 1e5, y / 1e5))
    return o
def marks(parts):
    ls = []
    for p in parts:
        if len(p) > 1: x, y = T(*zip(*[c[:2] for c in p])); ls.append(LineString(zip(x, y)))
    if not ls: return None
    ln = shapely.union_all(ls); by = collections.defaultdict(list)
    for i in tree.query(ln.buffer(15)):
        for c in M[i]: by[c].append(G[i])
    out = [[c, round(ln.intersection(shapely.union_all(v).buffer(15)).length / 1000, 1)] for c, v in by.items()]; out = [o for o in out if o[1] >= 0.4 and o[1] >= ln.length / 1000 * 0.08]      # crossings are not a marking that one follows
    return sorted(out, key=lambda o: -o[1])[:4] or None
for f in OUT:
    j = json.load(open(f, encoding='utf-8')); a = j['items'] if isinstance(j, dict) else j; n = 0
    for x in a:
        x.pop('mk', None); m = marks([p for p in x['parts']] if 'parts' in x else [dec(p) for p in x['p']] if 'p' in x else [])
        if m: x['mk'] = m; n += 1
    json.dump(j, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(f, n, 'of', len(a)); [print('  ', x['name'], x['km'], x.get('mk')) for x in a if 'routes' in f or 'מצלעות' in x['name']]
