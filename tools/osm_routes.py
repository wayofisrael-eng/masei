#!/usr/bin/env python3
"""Routes that the open map itself holds, for the app's catalogue (web/app/catalog.json).
usage: python3 -I tools/osm_routes.py OSM.pbf build/il web/app/catalog.json
 - "road"  : a long dirt road with a name (ways of kind 'track' that share a name), from build/il/roads.geojsonl
 - "scenic": a scenic drive mapped as a route relation ("דרך נוף ...")
 - "trail" : a long-distance marked walking trail (national and regional networks). For walkers, not for vehicles.
Each item: id, t, name, km, c (middle point), b (bbox), p (parts: integers of 1e-5 degree, delta-encoded), n (how many gaps).
The attributes that the app filters by (grades, zones, what lies along the way) are added afterwards by tools/catalog_attrs.py,
which runs the app's own code, so the list and the route screen can never disagree.
"""
import sys, json, re, math, collections, datetime
import osmium
from shapely.geometry import LineString
from pyproj import Transformer

PBF, SRC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FWD = Transformer.from_crs(4326, 2039, always_xy=True)
BACK = Transformer.from_crs(2039, 4326, always_xy=True)
HEB = re.compile('[א-ת]')
ROAD_OK = re.compile(r'^(מעלה|ציר|דרך|נחל|שביל נחל|ראש) ?')
ROAD_NO = re.compile(r'ביטחון|בטחון|שירות|רכבת|צינור|הגז|המוביל|שפד|פטרול של|סינגל|גדר|צבאי')
MIN_ROAD_KM, MIN_TRAIL_KM = 3.0, 15.0

def hav(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0]); dp = p2 - p1
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))
length = lambda cs: sum(hav(a, b) for a, b in zip(cs, cs[1:]))
key = lambda p: (round(p[0], 6), round(p[1], 6))

def chains(ways):
    """ways (lists of lon/lat) -> continuous lines: ways are joined end to end wherever they share an end point"""
    ends = collections.defaultdict(list)
    for i, w in enumerate(ways): ends[key(w[0])].append(i); ends[key(w[-1])].append(i)
    unused, out = set(range(len(ways))), []
    def start():                                         # a way with a free end first, so a line is walked from its tip
        for i in sorted(unused):
            for e in (ways[i][0], ways[i][-1]):
                if sum(1 for j in ends[key(e)] if j in unused) == 1: return i, e
        i = min(unused); return i, ways[i][0]
    while unused:
        i, tip = start(); unused.discard(i)
        line = list(ways[i]) if key(ways[i][0]) == key(tip) else list(reversed(ways[i]))
        while True:
            nxt = [j for j in ends[key(line[-1])] if j in unused]
            if not nxt: break
            j = nxt[0]; unused.discard(j)
            w = ways[j] if key(ways[j][0]) == key(line[-1]) else list(reversed(ways[j]))
            line.extend(w[1:])
        out.append(line)
    return out

def order(parts, max_gap=3000, min_far=300):
    """lines -> one sequence: start from the longest, then keep attaching the nearest line to either end"""
    parts = sorted(parts, key=length, reverse=True); seq = [parts.pop(0)]
    while parts:
        best = None
        for i, p in enumerate(parts):
            for side, tip in (('end', seq[-1][-1]), ('start', seq[0][0])):
                for rev in (False, True):
                    q = list(reversed(p)) if rev else p
                    d = hav(tip, q[0]) if side == 'end' else hav(q[-1], tip)
                    if best is None or d < best[0]: best = (d, i, side, q)
        d, i, side, q = best; parts.pop(i)
        if d > max_gap or (d > 60 and length(q) < min_far): continue      # a far fragment, or a short spur, is left out
        if side == 'end': seq.append(q)
        else: seq.insert(0, q)
    merged = [seq[0]]
    for p in seq[1:]:
        if hav(merged[-1][-1], p[0]) < 25: merged[-1] = merged[-1] + p[1:]
        else: merged.append(p)
    return merged

def simplify(cs, tol):
    ln = LineString([FWD.transform(x, y) for x, y in cs]).simplify(tol, preserve_topology=False)
    return [BACK.transform(x, y) for x, y in ln.coords]

def enc(coords):
    out, px, py = [], 0, 0
    for lon, lat in coords:
        x, y = round(lon * 1e5), round(lat * 1e5)
        if out and x == px and y == py: continue
        out += [x - px, y - py]; px, py = x, y
    return out

def item(id_, t, name, parts, tol, extra=None):
    parts = [simplify(p, tol) for p in parts if len(p) > 1]
    parts = [p for p in parts if len(p) > 1]
    km = sum(length(p) for p in parts) / 1000
    flat = [q for p in parts for q in p]
    xs, ys = [q[0] for q in flat], [q[1] for q in flat]
    half, acc, mid = km * 500, 0.0, flat[len(flat) // 2]
    for a, b in zip(flat, flat[1:]):
        acc += hav(a, b)
        if acc >= half: mid = b; break
    row = {'id': id_, 't': t, 'name': name, 'km': round(km, 1), 'c': [round(mid[0], 5), round(mid[1], 5)],
           'b': [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)], 'n': len(parts) - 1, 'p': [enc(p) for p in parts]}
    if extra: row.update(extra)
    return row

items, stat = [], collections.Counter()

# ---------- long dirt roads with a name ----------
by = collections.defaultdict(list)
for line in open(f'{SRC}/roads.geojsonl', encoding='utf-8'):
    f = json.loads(line); p = f['properties']; n = p.get('name')
    if not n or p.get('kind') != 'track' or not HEB.search(n) or not ROAD_OK.match(n) or ROAD_NO.search(n): continue
    g = f['geometry']
    for cs in ([g['coordinates']] if g['type'] == 'LineString' else g['coordinates']):
        if len(cs) > 1: by[n].append(([tuple(q[:2]) for q in cs], bool(p.get('acc'))))
for n, segs in sorted(by.items()):
    lines = chains([s[0] for s in segs])
    groups = []                                           # the same name far away is another road
    for ln in sorted(lines, key=length, reverse=True):
        for gp in groups:
            if any(min(hav(ln[0], q[0]), hav(ln[0], q[-1]), hav(ln[-1], q[0]), hav(ln[-1], q[-1])) < 3000 for q in gp): gp.append(ln); break
        else: groups.append([ln])
    for k, gp in enumerate(groups):
        parts = order(gp)
        km = sum(length(p) for p in parts) / 1000
        if km < MIN_ROAD_KM: continue
        closed = sum(length(s[0]) for s in segs if s[1]) / 1000
        if closed > km * 0.3: stat['road skipped: access'] += 1; continue
        items.append(item(f'osm-r-{len(items)}', 'road', n, parts, 4.0)); stat['road'] += 1

# ---------- route relations: scenic drives and long walking trails ----------
class Rels(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.rel = {}
    def relation(s, r):
        t = r.tags
        if t.get('type') not in ('route', 'superroute'): return
        s.rel[r.id] = ({k: v for k, v in ((x.k, x.v) for x in t)}, [(m.type, m.ref, m.role) for m in r.members])
R = Rels(); R.apply_file(PBF)
def ways_of(rid, seen=None):
    seen = seen if seen is not None else set()
    if rid in seen or rid not in R.rel: return []
    seen.add(rid); out = []
    for typ, ref, role in R.rel[rid][1]:
        if re.search('alternat|excursion|approach|connection', role or ''): continue
        if typ == 'w': out.append(ref)
        elif typ == 'r': out.extend(ways_of(ref, seen))
    return out
want = {}
for rid, (t, _) in R.rel.items():
    name = t.get('name:he') or t.get('name') or ''
    if not HEB.search(name): continue
    rt = t.get('route')
    if rt in ('hiking', 'foot') and (t.get('network') in ('nwn', 'rwn') or 'דרך הבשמים' in name): want[rid] = ('trail', name, t.get('network', ''))
    elif rt == 'road' and 'דרך נוף' in name: want[rid] = ('scenic', name, '')
need = {}
for rid in want: need[rid] = ways_of(rid)
all_ways = {w for ws in need.values() for w in ws}
class Ways(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.geo = {}
    def way(s, w):
        if w.id in all_ways:
            try: s.geo[w.id] = [(n.lon, n.lat) for n in w.nodes]
            except Exception: pass
W = Ways(); W.apply_file(PBF, locations=True, idx='flex_mem')
seen_names = {}
for rid, (t, name, net) in sorted(want.items(), key=lambda x: x[1][1]):
    ws = [W.geo[w] for w in need[rid] if w in W.geo and len(W.geo[w]) > 1]
    if not ws: continue
    parts = order(chains(ws), max_gap=6000 if t == 'trail' else 3000)
    km = sum(length(p) for p in parts) / 1000
    if km < (MIN_TRAIL_KM if t == 'trail' else MIN_ROAD_KM): stat[t + ' skipped: short'] += 1; continue
    if name in seen_names and abs(seen_names[name] - km) < 2: continue          # the same trail mapped twice
    seen_names[name] = km
    items.append(item(f'osm-{"t" if t == "trail" else "s"}-{rid}', t, name, parts, 5.0 if t == 'trail' else 4.0, {'net': net} if net else None)); stat[t] += 1

scenic_names = {x['name'] for x in items if x['t'] == 'scenic'}
dup = [x for x in items if x['t'] == 'road' and x['name'] in scenic_names]
items = [x for x in items if x not in dup]            # a named dirt road that is also mapped as a scenic drive is listed once
for x in dup: stat['road'] -= 1
if dup: print('  dropped as duplicates of scenic drives:', ', '.join(f"{x['name']} {x['km']}" for x in dup))
doc = {'v': 1, 'built': datetime.date.today().isoformat(), 'items': items}
raw = json.dumps(doc, ensure_ascii=False, separators=(',', ':'))
open(OUT, 'w', encoding='utf-8').write(raw)
import gzip
print('catalog', OUT, f'{len(raw.encode()) / 1e6:.2f} MB, gzip {len(gzip.compress(raw.encode())) / 1e6:.2f} MB', dict(stat))
for t in ('road', 'scenic', 'trail'):
    rows = sorted((x for x in items if x['t'] == t), key=lambda x: -x['km'])
    print(f'  {t}: {len(rows)} |', ', '.join(f"{x['name']} {x['km']} ({x['n']} gaps)" for x in rows[:16]))
