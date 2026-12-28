#!/usr/bin/env python3
"""The line of every named road and marked trail that the search knows, so that a result opens as a route: where it starts, where it ends, and its true length.
usage: python3 -I tools/lines.py OSM.pbf SEARCH_IN.json web/app/catalog.json web/app/lines.json web/app/search.json build/site_map
Reads route relations and named ways, joins them end to end, and says what each line is by its ways themselves:
 road : a vehicle may drive all of it, and at least 30% of it is dirt. Climbs (מעלה), axes (ציר) and scenic roads are kept when paved too (a1). Many 4x4 axes are mapped as marked walking trails that run on a track: they are roads.
 trail / bike : some of it is a footpath. Not for vehicles.
Other paved roads are left as points, as before. In the search file the rows of one line become one row, with its true length."""
import sys, os, json, re, math, collections, hashlib, subprocess
import osmium
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
from pyproj import Transformer
PBF, SIN, CATF, OUT, SOUT, MAPDIR = sys.argv[1:7]
FWD = Transformer.from_crs(4326, 2039, always_xy=True); BACK = Transformer.from_crs(2039, 4326, always_xy=True)
def hav(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0]); h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))
length = lambda cs: sum(hav(a, b) for a, b in zip(cs, cs[1:]))
key = lambda p: (round(p[0], 6), round(p[1], 6))
VEH = {'track', 'unclassified', 'residential', 'service', 'tertiary', 'secondary', 'primary', 'trunk', 'motorway', 'living_street', 'road', 'tertiary_link', 'secondary_link', 'primary_link', 'trunk_link', 'motorway_link'}
PAVED = re.compile('asphalt|paved$|concrete|paving'); S = json.load(open(SIN, encoding='utf-8')); K = S['k']; LK = {K.index(x): x for x in ('track', 'trail', 'bike')}
want = {r[0] for r in S['e'] if r[1] in LK}
names = lambda t: {v for v in (t.get('name:he'), t.get('name'), t.get('name:en')) if v and v.strip() in want}
rel = {}
for r in osmium.FileProcessor(PBF, osmium.osm.RELATION):
    if r.tags.get('type') in ('route', 'superroute'): rel[r.id] = (names(r.tags), r.tags.get('route'), [(m.type, m.ref) for m in r.members if not re.search('alternat|excursion|approach|connection', m.role or '')])
def ways_of(i, seen):
    if i in seen or i not in rel: return
    seen.add(i)
    for t, ref in rel[i][2]:
        if t == 'w': yield ref
        elif t == 'r': yield from ways_of(ref, seen)
by = collections.defaultdict(dict); geo = {}; big = []; need = collections.defaultdict(set)      # name -> {way id: 1}
for i, (ns, rt, _) in rel.items():
    if ns and rt in ('hiking', 'foot', 'mtb', 'bicycle', 'horse', '4wd', 'offroad', 'road'):
        for w in ways_of(i, set()):
            for n in ns: by[n][w] = max(by[n].get(w, 0), 1); need[w].add(n)
class H(osmium.SimpleHandler):
    def way(s, w):
        t = w.tags; hw = t.get('highway'); ns = names(t) if hw in VEH | {'path', 'footway', 'bridleway', 'cycleway', 'steps'} else set()
        num = re.search(r'\d+', t.get('ref') or '')
        if num and hw and re.match('motorway|trunk|primary|secondary|tertiary', hw) and not hw.endswith('_link'):
            try: big.append((LineString([FWD.transform(n.lon, n.lat) for n in w.nodes]), num.group()))
            except Exception: pass
        if not (ns or w.id in need) or not hw: return
        try: cs = [(n.lon, n.lat) for n in w.nodes]
        except osmium.InvalidLocationError: return
        if len(cs) < 2: return
        no = t.get('access') in ('no', 'private', 'military') or t.get('motor_vehicle') in ('no', 'private') or t.get('vehicle') in ('no', 'private')
        paved = hw != 'track' and hw in VEH and not (t.get('surface') and not PAVED.search(t.get('surface'))) or hw == 'track' and bool(PAVED.search(t.get('surface') or ''))
        gm = re.match(r'grade([1-5])$', t.get('tracktype') or ''); geo[w.id] = (cs, hw in VEH and t.get('motor_vehicle') != 'no', paved, no, int(gm.group(1)) if gm and hw == 'track' else 0)
        for n in ns: by[n][w.id] = 1
H().apply_file(PBF, locations=True)
src = open(re.sub('lines.py$', 'osm_routes.py', __file__), encoding='utf-8').read(); exec(src[src.index('def chains('):src.index('def simplify(')])           # the same joining as the catalogue
def simplify(cs, tol=3.0): return [BACK.transform(x, y) for x, y in LineString([FWD.transform(*q) for q in cs]).simplify(tol, preserve_topology=False).coords]
def enc(cs):
    o, px, py = [], 0, 0
    for lon, lat in cs:
        x, y = round(lon * 1e5), round(lat * 1e5)
        if o and x == px and y == py: continue
        o += [x - px, y - py]; px, py = x, y
    return o
def doubled(cs):                                         # does the line run back beside itself for a good part of its way? (hairpins do not)
    ln = LineString([FWD.transform(*q) for q in cs]); n = max(2, int(ln.length // 40)); P = [ln.interpolate(ln.length * i / n) for i in range(n + 1)]
    return sum(any(abs(i - j) * 40 > 240 and P[i].distance(P[j]) < 32 for j in range(n + 1)) for i in range(n + 1)) / (n + 1) > 0.35
CAT = json.load(open(CATF, encoding='utf-8'))['items']; out, stat, used, taken = [], collections.Counter(), {}, set()
for n in sorted(by):
    ids = [w for w in by[n] if w in geo]
    if not ids: continue
    lines = sorted(chains([geo[w][0] for w in ids]), key=length, reverse=True); groups = []
    for ln in lines:
        hit = [g for g in groups if any(min(hav(ln[0], q[0]), hav(ln[0], q[-1]), hav(ln[-1], q[0]), hav(ln[-1], q[-1])) < 3000 for q in g)]
        if hit:
            hit[0].append(ln)
            for g in hit[1:]: hit[0].extend(g); groups.remove(g)
        else: groups.append([ln])
    for g in groups:
        parts = order(g); pts = {key(q) for p in parts for q in p}; mine = [w for w in ids if key(geo[w][0][0]) in pts and key(geo[w][0][-1]) in pts]; tot = sum(length(geo[w][0]) for w in mine) or 1
        share = lambda f: sum(length(geo[w][0]) for w in mine if f(geo[w])) / tot
        km = sum(length(p) for p in parts) / 1000
        if km < 0.3: stat['short'] += 1; continue
        if share(lambda x: x[3]) > 0.3: stat['closed'] += 1; continue
        if share(lambda x: x[1]) > 0.97:
            paved = share(lambda x: not x[2]) < 0.3
            if paved and not (re.match(r'(מעלה|ציר|דרך נוף|דרך הנוף) ', n) and any(r[0] == n and LK.get(r[1]) == 'track' for r in S['e'])): stat['paved'] += 1; continue      # a paved climb or axis with a name is still a road to drive from end to end
            t = 'road'
        else: t, paved = 'trail', False
        flat = [q for p in parts for q in p]; half, acc, mid = km * 500, 0, flat[len(flat) // 2]
        for p in parts:
            for a, b in zip(p, p[1:]):
                acc += hav(a, b)
                if acc >= half: mid, half = b, 1e12
        box = (min(q[0] for q in flat) - .01, min(q[1] for q in flat) - .01, max(q[0] for q in flat) + .01, max(q[1] for q in flat) + .01)
        rows = [r for r in S['e'] if r[0] == n and id(r) not in taken and r[1] in LK and box[0] <= r[2] <= box[2] and box[1] <= r[3] <= box[3]]
        if paved and doubled(flat): stat['two carriageways'] += 1; continue      # a street mapped once for each direction: a point, as before
        if not rows:
            if t != 'road' or not any(r[0] == n and id(r) in taken for r in S['e']) or km < 1: stat['no row'] += 1; continue
            rows = [[n, K.index('track'), 0, 0]]; S['e'].append(rows[0]); stat['row added'] += 1
        if t == 'trail' and all(LK[r[1]] == 'bike' for r in rows): t = 'bike'
        cat = next((c for c in CAT if c['name'] == n and c['id'] not in used and hav(c['c'], mid) < 20000 and abs(c['km'] - km) < max(2, km * .25)), None)
        it = {'id': cat['id'] if cat else 'ln-' + hashlib.sha1(f'{n}{mid[0]:.3f}{mid[1]:.3f}'.encode()).hexdigest()[:9], 't': cat['t'] if cat else t, 'name': n, 'km': cat['km'] if cat else round(km, 1), 'c': [round(mid[0], 5), round(mid[1], 5)]}
        gmax = max([geo[w][4] for w in mine if length(geo[w][0]) > 60] or [0])
        if t == 'road' and gmax: it['gr'] = gmax                       # the hardest grade the map gives along it
        if paved: it['a1'] = 1; stat['paved, kept'] += 1
        if not cat: it['g'] = [p for p in parts if len(p) > 1]
        if cat: used[cat['id']] = 1
        out.append(it); stat[t + (' in catalogue' if cat else '')] += 1
        keep = rows[0]; taken.add(id(keep)); keep[1] = K.index({'road': 'track'}.get(t, t)); keep[2], keep[3] = it['c']; keep[4:] = [it['km']]; it['row'] = keep
        for r in rows[1:]: r[0] = None
rows = [x.pop('row') for x in out]
out = json.loads(subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lines_fill.js'), MAPDIR], input=json.dumps(out), capture_output=True, text=True, check=True).stdout)
def dec(a):
    o, x, y = [], 0, 0
    for i in range(0, len(a), 2): x += a[i]; y += a[i + 1]; o.append((x / 1e5, y / 1e5))
    return o
tree = STRtree([g for g, _ in big]); CATP = {c['id']: c for c in CAT}
def road_at(p):                                          # the nearest numbered road to an end of the line, in metres as the crow flies
    q = Point(*FWD.transform(*p)); i = tree.nearest(q); return [big[i][1], round(big[i][0].distance(q) / 10) * 10]
for x, r in zip(out, rows):
    g = x.pop('g', None); r[4:] = [x['km']]
    if g: x['p'] = [enc(simplify(p)) for p in g]; a, z = g[0][0], g[-1][-1]
    else: P = CATP[x['id']]['p']; a, z = dec(P[0])[0], dec(P[-1])[-1]
    x['e'] = [road_at(a), road_at(z)]
    if not x.get('fill'): x.pop('fill', None)
S['e'] = [r for r in S['e'] if r[0]]
json.dump({'v': 1, 'items': out}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); json.dump(S, open(SOUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(dict(stat), len(out)); print([(x['name'], x['t'], x['km'], len(x.get('p', []))) for x in out if 'מצלעות' in x['name'] or x['name'].startswith('מעלה')][:60])
