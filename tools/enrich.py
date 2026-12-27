#!/usr/bin/env python3
"""Search index and route notes for Masei, from the layer files that build_map.py writes.
usage: python3 -I tools/enrich.py build/il web/app
 - web/app/search.json : places, named points, reserves, wadis and named tracks, as compact rows
 - web/app/routes.json : each route gains 'near', 'zones', 'along', 'fords', 'gates', 'fuel'
"""
import json, math, sys, collections, re, datetime, os
from shapely.geometry import shape, LineString, Point
from shapely.ops import transform as shp_transform
from shapely.strtree import STRtree
from pyproj import Transformer

SRC, APP = sys.argv[1], sys.argv[2]
T = Transformer.from_crs(4326, 2039, always_xy=True)
proj = lambda g: shp_transform(T.transform, g)

def rows(name):
    with open(f'{SRC}/{name}.geojsonl', encoding='utf-8') as f:
        for line in f:
            yield json.loads(line)

def hav(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0]); dp = p2 - p1
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))

# ---------- search index ----------
KINDS = ['city', 'town', 'village', 'hamlet', 'locality', 'region', 'farm', 'isolated_dwelling',
         'spring', 'waterfall', 'well', 'water', 'ford', 'camp', 'picnic', 'hut', 'view', 'cave', 'ruins', 'fort', 'tomb', 'memorial',
         'peak', 'pass', 'fuel', 'hospital', 'reserve', 'military', 'lake', 'wadi', 'river', 'track',
         'forest', 'beach', 'land', 'site', 'trail', 'bike']          # new kinds go at the end: the app keeps the first eight for places
KI = {k: i for i, k in enumerate(KINDS)}
ANON_OK = {'fuel', 'spring', 'camp', 'waterfall', 'cave', 'view'}        # worth finding by kind even with no name
ent, seen = [], set()
def add(name, kind, lon, lat, extra=None):
    key = (name, kind, round(lon, 3), round(lat, 3))
    if key in seen: return
    seen.add(key)
    row = [name or '', KI[kind], round(lon, 5), round(lat, 5)]
    if extra is not None: row.append(extra)
    ent.append(row)

places, pois = [], []
for f in rows('places'):
    p, c = f['properties'], f['geometry']['coordinates']
    if not p.get('name'): continue
    if p['kind'] == 'region':                      # OSM's "regions" are a mixed bag (council offices, foreign districts): keep the landscape ones only
        if p['name'] in ('הכרמל', 'רמות מנשה', 'בקעת הירדן'): add(p['name'], 'land', c[0], c[1])
        continue
    add(p['name'], p['kind'], c[0], c[1], p.get('pop') or 0)
    places.append((p['kind'], p['name'], c[0], c[1], p.get('pop') or 0))
for f in rows('pois'):
    p, c = f['properties'], f['geometry']['coordinates']
    pois.append((p['kind'], p.get('name'), c[0], c[1], p.get('ele')))
    if p['kind'] == 'gate' or p['kind'] not in KI: continue
    if p.get('name') or p['kind'] in ANON_OK: add(p.get('name'), p['kind'], c[0], c[1], p.get('ele'))
for f in rows('area_labels'):
    p, c = f['properties'], f['geometry']['coordinates']
    add(p['name'], {'water': 'lake'}.get(p['kind'], p['kind']), c[0], c[1], p.get('km2'))

def lines_by_name(layer, want):
    """Named lines, grouped by name and by place (the same name can exist in two regions)."""
    groups = collections.defaultdict(list)
    for f in rows(layer):
        p = f['properties']; n = p.get('name')
        if not n or not want(p): continue
        g = f['geometry']; cs = g['coordinates'] if g['type'] == 'LineString' else [q for part in g['coordinates'] for q in part]
        if len(cs) < 2: continue
        groups[(n, p['kind'])].append(cs)
    for (n, kind), segs in groups.items():
        clusters = []                                  # [sumx, sumy, count, points]
        for cs in segs:
            mx, my = sum(q[0] for q in cs) / len(cs), sum(q[1] for q in cs) / len(cs)
            for cl in clusters:
                if hav((cl[0] / cl[2], cl[1] / cl[2]), (mx, my)) < 25000:
                    cl[0] += mx; cl[1] += my; cl[2] += 1; cl[3].extend(cs); break
            else: clusters.append([mx, my, 1, list(cs)])
        for cl in clusters:
            pts = cl[3]; cx, cy = cl[0] / cl[2], cl[1] / cl[2]
            best = min(pts, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)      # a point that is on the line itself
            w, e = min(q[0] for q in pts), max(q[0] for q in pts); s, n_ = min(q[1] for q in pts), max(q[1] for q in pts)
            ext = max(hav((w, s), (e, s)), hav((w, s), (w, n_))) / 1000
            yield n, kind, best[0], best[1], round(ext, 1)
for n, kind, lon, lat, ext in lines_by_name('waterways', lambda p: True):
    add(n, 'river' if kind == 'river' else 'wadi', lon, lat, ext)
ROADNAME = re.compile(r'^(מעלה|ציר|דרך נוף|דרך ה) ?')          # named climbs and axes are worth finding whatever the road class
for n, kind, lon, lat, ext in lines_by_name('roads', lambda p: p['kind'] == 'track' or (p['kind'] not in ('street', 'service', 'path') and ROADNAME.match(p.get('name') or ''))):
    add(n, 'track', lon, lat, ext)
# forests, beaches, landforms, attractions and marked routes (names.ndjson from build_map.py); the same name twice within 4 km is one thing
near = collections.defaultdict(list)
extra = sorted((json.loads(l) for l in open(f'{SRC}/names.ndjson', encoding='utf-8')), key=lambda r: -(r['x'] or 0))
for r in extra:
    key = (r['n'], r['k'])
    if any(hav(r['p'], q) < 4000 for q in near[key]): continue
    near[key].append(r['p']); add(r['n'], r['k'], r['p'][0], r['p'][1], r['x'])
json.dump({'k': KINDS, 'e': ent}, open(f'{APP}/search.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
by = collections.Counter(KINDS[r[1]] for r in ent)
print('search rows', len(ent), dict(by))

# ---------- route notes ----------
from shapely.prepared import prep
from shapely.ops import unary_union
def km_inside(lines, geom):
    pg, tot = prep(geom), 0.0
    for ln in lines:
        cs = list(ln.coords)
        for a, b in zip(cs, cs[1:]):
            seg = LineString([a, b])
            if pg.contains(seg): tot += seg.length
            elif pg.intersects(seg): tot += seg.intersection(geom).length
    return tot / 1000
zones = [json.loads(l) for l in open(f'{SRC}/zones.ndjson', encoding='utf-8')]
zg = []
for zn in zones:
    try:
        g = proj(shape(zn['g']))
        if not g.is_valid: g = g.buffer(0)
        zg.append(g)
    except Exception:
        zg.append(None)
keep = [i for i, g in enumerate(zg) if g is not None and not g.is_empty]
tree = STRtree([zg[i] for i in keep])
poi_pt = [Point(*T.transform(p[2], p[3])) for p in pois]
ptree = STRtree(poi_pt)
ALONG = {'spring': 0, 'waterfall': 0, 'well': 1, 'water': 1, 'camp': 2, 'view': 3, 'cave': 4, 'fort': 5, 'ruins': 5, 'tomb': 6, 'memorial': 6, 'peak': 7, 'pass': 3, 'picnic': 8, 'hut': 2}
towns = [p for p in places if p[0] in ('city', 'town', 'village')]
def nearest_place(pt):
    best = min(towns, key=lambda p: hav(pt, (p[2], p[3])) / (1.6 if p[0] != 'village' else 1))       # a town is a better landmark than a nearer village
    return [best[1], round(hav(pt, (best[2], best[3])) / 1000, 1)]
fuels = [p for p in pois if p[0] == 'fuel']
def nearest_fuel(pt):
    b = min(fuels, key=lambda p: hav(pt, (p[2], p[3])))
    return [b[1] or '', round(hav(pt, (b[2], b[3])) / 1000, 1), round(b[2], 5), round(b[3], 5)]

RECORDED = {'adasha': 'data/gpx_in/r7.gpx'}
routes = json.load(open(f'{APP}/routes.json', encoding='utf-8'))
for r in routes:
    parts = [p for p in r['parts'] if len(p) > 1]
    lines = [proj(LineString(p)) for p in parts]
    start_km, km0 = [], 0.0                              # where each solid part starts along the whole route, gaps included
    flat = [q for p in r['parts'] for q in p]
    cum = [0.0]
    for i in range(1, len(flat)): cum.append(cum[-1] + hav(flat[i - 1], flat[i]))
    idx = 0
    for p in r['parts']:
        if len(p) > 1: start_km.append(cum[idx] / 1000)
        idx += len(p)
    mil, res = collections.Counter(), collections.Counter()
    cand = sorted({keep[int(j)] for ln in lines for j in tree.query(ln)})
    for i in cand:
        zn = zones[i]
        if zn['t'] not in ('mil', 'res') or not zn.get('name'): continue
        d = km_inside(lines, zg[i])
        if d >= 0.05: (mil if zn['t'] == 'mil' else res)[zn['name']] += d
    def top(c, n=4): return [[k, round(v, 1)] for k, v in c.most_common(n)]
    def union_km(kind):                                   # overlapping polygons are merged first, so no ground is counted twice
        gs = [zg[i] for i in cand if zones[i]['t'] == kind]
        return round(km_inside(lines, unary_union(gs)), 1) if gs else 0
    r['zones'] = {'mil': union_km('mil'), 'milNames': top(mil), 'res': union_km('res'), 'resNames': top(res), 'A': union_km('A'), 'B': union_km('B')}
    along, fords, gates, names = [], 0, 0, set()
    for k, ln in enumerate(lines):
        for j in ptree.query(ln.buffer(260)):
            j = int(j); kind, name, lon, lat, ele = pois[j]; d = ln.distance(poi_pt[j])
            if kind == 'ford' and d < 40: fords += 1
            elif kind == 'gate' and d < 30: gates += 1
            elif kind in ALONG and name and re.search('[א-ת]', name) and d < 250 and name not in names:
                names.add(name)
                along.append([round(start_km[k] + ln.project(poi_pt[j]) / 1000, 1), kind, name, round(lon, 5), round(lat, 5), ALONG[kind]])
    along.sort(key=lambda a: (a[5], a[0])); along = sorted(along[:14], key=lambda a: a[0])
    r['along'] = [a[:5] for a in along]; r['fords'] = fords; r['gates'] = gates
    r['near'] = nearest_place(flat[0]); r['nearEnd'] = nearest_place(flat[-1])
    if not r.get('planned') and r['id'] in RECORDED and os.path.exists(RECORDED[r['id']]):     # a real recording: how long it took
        raw = open(RECORDED[r['id']], encoding='utf-8', errors='replace').read()
        tp = []
        for la, lo, body in re.findall(r'<trkpt[^>]*lat="([\d.]+)"[^>]*lon="([\d.]+)"[^>]*>(.*?)</trkpt>', raw, flags=re.S):
            m = re.search(r'<time>([^<]+)</time>', body)
            if m: tp.append(((float(lo), float(la)), datetime.datetime.fromisoformat(m.group(1).replace('Z', '+00:00'))))
        if len(tp) > 10:
            mov = sum((b[1] - a[1]).total_seconds() for a, b in zip(tp, tp[1:]) if 0 < (b[1] - a[1]).total_seconds() < 120 and hav(a[0], b[0]) / (b[1] - a[1]).total_seconds() > 0.5)
            r['movH'] = round(mov / 3600, 2); r['totH'] = round((tp[-1][1] - tp[0][1]).total_seconds() / 3600, 2)
    r['fuel'] = {'s': nearest_fuel(flat[0]), 'e': nearest_fuel(flat[-1])}
    print(r['id'], r['km'], '| near', r['near'], '->', r['nearEnd'], '| zones', r['zones'], '| along', len(r['along']), [a[2] for a in r['along']][:6], '| fords', fords, 'gates', gates, '| fuel', r['fuel'])
json.dump(routes, open(f'{APP}/routes.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
