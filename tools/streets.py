#!/usr/bin/env python3
"""Street addresses for the search box: the named streets of the open map, each with its town, and the house numbers the map holds.
usage: python3 -I tools/streets.py <israel-and-palestine.osm.pbf> web/app/search.json build/heritage/inside.geojson build/il/oslo.geojsonl web/app/streets.json web/app/houses.json [stats.json]

What goes in: every way with a street class and a Hebrew name, inside the area the map serves and outside Area A; and every
node or building with a house number and a street name. What stays out: motorways and service ways, names with no Hebrew letter.

Which town a street belongs to: the municipality whose boundary (admin_level 8, not a regional council) holds it; when none
does, the nearest settlement of the search index, within a distance that fits its kind. A house that names its own town
(addr:city) keeps that name.

streets.json  { v, date, hk, c: [town names], n: [street names], g: [[town, cx, cy, [name, dx, dy, ...]], ...] }
              coordinates are integers of 1e-5 degree; dx, dy are from the town's own point (cx, cy). Streets are numbered in
              the order they appear.
houses.json   { v, hk, h: [0 | [number, dx, dy, ...], ...] }   one entry per street, in the same order; dx, dy from the street's point.
              A number is an integer, or a string when it carries a letter ("12א").
"""
import sys, json, math, re, collections
import numpy as np
import osmium
import shapely
from shapely.geometry import shape

PBF, SEARCH, INSIDE, OSLO, OUT_S, OUT_H = sys.argv[1:7]
STATS = sys.argv[7] if len(sys.argv) > 7 else None
HEB = re.compile(r'[\u05D0-\u05EA]')
ST = {'residential', 'living_street', 'unclassified', 'tertiary', 'secondary', 'primary', 'trunk', 'pedestrian', 'tertiary_link', 'secondary_link', 'primary_link', 'road'}
RADIUS = {'city': 8000, 'town': 4500, 'village': 2500, 'hamlet': 1500}          # how far from its point a settlement may claim a street, metres

def clean(s):
    s = str(s or '').replace('־', '-').replace('–', '-').replace('—', '-').replace('״', '"').replace('׳', "'")       # the Hebrew hyphen sits inside the range of the vowel marks: it is turned first
    s = re.sub(r'[\u0591-\u05C7]', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return re.sub(r"^(רחוב|רח'|רח)\s+", '', s)
def letters(s): return re.sub(r'[^\u05D0-\u05EAa-zA-Z0-9]', '', clean(s))
def key(s): return re.sub(r'\s+', ' ', re.sub(r'["\'`.,()\-–/]', ' ', clean(s))).strip()
def number(s):
    m = re.match(r"^\s*(\d{1,4})\s*([א-ת])?['׳]?\s*$", str(s or ''))
    return (m.group(1) + (m.group(2) or '')) if m else None

class H(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.fab = osmium.geom.WKBFactory()
        self.towns = []          # (name, geometry)
        self.ways = []           # (name, [(lon, lat), ...])
        self.houses = []         # (number, street, town or None, lon, lat)
    def area(self, a):
        t = a.tags
        if t.get('boundary') != 'administrative' or t.get('admin_level') != '8': return
        nm = clean(t.get('name:he') or t.get('name'))
        if not nm or not HEB.search(nm) or nm.startswith('מועצה אזורית'): return
        try: self.towns.append((nm, shapely.from_wkb(self.fab.create_multipolygon(a), on_invalid='ignore')))
        except Exception: pass
    def node(self, n):
        t = n.tags
        if 'addr:housenumber' in t and 'addr:street' in t and n.location.valid():
            num = number(t['addr:housenumber']); st = clean(t['addr:street'])
            if num and HEB.search(st): self.houses.append((num, st, clean(t.get('addr:city')) or None, n.location.lon, n.location.lat))
    def way(self, w):
        t = w.tags
        hw = t.get('highway')
        if hw in ST:
            nm = clean(t.get('name:he') or t.get('name'))
            if nm and HEB.search(nm) and not re.fullmatch(r'(כביש|דרך)\s*\d+', nm):
                pts = [(n.location.lon, n.location.lat) for n in w.nodes if n.location.valid()]
                if len(pts) >= 2: self.ways.append((nm, pts))
        if 'addr:housenumber' in t and 'addr:street' in t:
            num = number(t['addr:housenumber']); st = clean(t['addr:street'])
            pts = [(n.location.lon, n.location.lat) for n in w.nodes if n.location.valid()]
            if num and pts and HEB.search(st): self.houses.append((num, st, clean(t.get('addr:city')) or None, sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))

h = H(); h.apply_file(PBF, locations=True, idx='flex_mem')
towns = [(n, g) for n, g in h.towns if g is not None and not g.is_empty]
print('street ways with a Hebrew name:', len(h.ways), '| houses with a number and a street:', len(h.houses), '| municipal boundaries:', len(towns), flush=True)

# ---- the served area
f = json.load(open(INSIDE)); inside = shape(f['features'][0]['geometry'] if 'features' in f else f.get('geometry', f))
a_polys = []
for line in open(OSLO, encoding='utf-8'):
    ft = json.loads(line); p = ft.get('properties', {})
    if str(p.get('area') or p.get('kind') or p.get('zone') or '').upper().endswith('A'): a_polys.append(shape(ft['geometry']))
area_a = shapely.union_all(a_polys) if a_polys else shapely.Polygon()
shapely.prepare(inside); shapely.prepare(area_a)
def served(lon, lat): return shapely.contains_xy(inside, lon, lat) & ~shapely.contains_xy(area_a, lon, lat)

# ---- towns: boundaries first, then the nearest settlement
tree = shapely.STRtree([g for _, g in towns]); t_area = np.array([g.area for _, g in towns])
S = json.load(open(SEARCH, encoding='utf-8')); KS = S['k']
places = [(e[0], KS[e[1]], e[2], e[3]) for e in S['e'] if KS[e[1]] in RADIUS and e[0] and HEB.search(e[0])]
# one spelling for every town: the one the search index uses for the same letters ("קריית גת" and "קרית גת" are one town)
fkey = lambda s: letters(s).replace('יי', 'י').replace('וו', 'ו')
SPELL = {}; CANON = {}
for p in sorted(places, key=lambda p: ['hamlet', 'village', 'town', 'city'].index(p[1])): SPELL[fkey(p[0])] = p[0]
def canon(name): k = fkey(name); return SPELL.get(k) or CANON.setdefault(k, name)
towns = [(canon(n), g) for n, g in towns]
places = [(canon(p[0]), p[1], p[2], p[3]) for p in places]
p_lon = np.array([p[2] for p in places]); p_lat = np.array([p[3] for p in places]); p_rad = np.array([RADIUS[p[1]] for p in places], dtype=float)
def town_of(lon, lat):
    """the town of each point: (names, how) where how is 1 boundary, 2 nearest settlement, 0 none"""
    lon = np.asarray(lon, dtype=float); lat = np.asarray(lat, dtype=float); names = [None] * len(lon); how = np.zeros(len(lon), dtype=np.int8)
    pi, ti = tree.query(shapely.points(lon, lat), predicate='within')
    best = {}
    for a, b in zip(pi.tolist(), ti.tolist()):
        if a not in best or t_area[b] < t_area[best[a]]: best[a] = b
    for a, b in best.items(): names[a] = towns[b][0]; how[a] = 1
    rest = np.nonzero(how == 0)[0]
    for s in range(0, len(rest), 4000):
        ix = rest[s:s + 4000]; kx = np.cos(np.radians(lat[ix]))[:, None] * 111320.0
        d = np.hypot((lon[ix][:, None] - p_lon[None, :]) * kx, (lat[ix][:, None] - p_lat[None, :]) * 110540.0) / p_rad[None, :]
        j = d.argmin(axis=1); okk = d[np.arange(len(ix)), j] < 1.0
        for a, b, o in zip(ix.tolist(), j.tolist(), okk.tolist()):
            if o: names[a] = places[b][0]; how[a] = 2
    return names, how

# ---- streets: the segments of one name in one town become one street, at the vertex nearest the middle of them all
mids = np.array([pts[len(pts) // 2] for _, pts in h.ways]); ok_w = served(mids[:, 0], mids[:, 1])
w_town, w_how = town_of(mids[:, 0], mids[:, 1])
groups = collections.OrderedDict(); out_area = no_town = 0
for (nm, pts), ok, tw in zip(h.ways, ok_w.tolist(), w_town):
    if not ok: out_area += 1; continue
    if not tw: no_town += 1; continue
    groups.setdefault((key(nm), tw), [nm, []])[1].extend(pts)
streets = {}                                           # (name key, town) -> [name, lon, lat, {number: (lon, lat)}]
for k, (nm, pts) in groups.items():
    a = np.array(pts); c = np.median(a, axis=0); i = int(np.hypot((a[:, 0] - c[0]) * 94000, (a[:, 1] - c[1]) * 110540).argmin())
    streets[k] = [nm, float(a[i, 0]), float(a[i, 1]), {}]

# ---- houses: onto their street; a street that the map names only on its houses is made from them
hl = np.array([[x[3], x[4]] for x in h.houses]) if h.houses else np.zeros((0, 2)); ok_h = served(hl[:, 0], hl[:, 1]) if len(hl) else []
h_town, h_how = town_of(hl[:, 0], hl[:, 1]) if len(hl) else ([], [])
placed = made = lost = 0; fresh = collections.OrderedDict()
for (num, st, city, lon, lat), ok, tw, how in zip(h.houses, ok_h.tolist() if len(hl) else [], h_town, h_how.tolist() if len(hl) else []):
    if not ok: continue
    town = tw if how == 1 else (canon(city) if city and HEB.search(city) else tw)          # inside a municipal boundary the boundary decides: one town, one spelling
    if not town: lost += 1; continue
    k = (key(st), town)
    if k not in streets and (key(st), tw) in streets: k = (key(st), tw)            # the house names a town that the boundary calls otherwise
    if k in streets:
        if num not in streets[k][3]: streets[k][3][num] = (lon, lat); placed += 1
    else: fresh.setdefault(k, [st, {}])[1].setdefault(num, (lon, lat))
for k, (st, nums) in fresh.items():
    a = np.array(list(nums.values())); c = np.median(a, axis=0); i = int(np.hypot((a[:, 0] - c[0]) * 94000, (a[:, 1] - c[1]) * 110540).argmin())
    streets[k] = [st, float(a[i, 0]), float(a[i, 1]), dict(nums)]; made += 1; placed += len(nums)

# ---- write
by_town = collections.OrderedDict()
for (kname, town), v in sorted(streets.items(), key=lambda kv: (kv[0][1], kv[0][0])): by_town.setdefault(town, []).append(v)
names = sorted({v[0] for v in streets.values()}); n_ix = {n: i for i, n in enumerate(names)}
towns_out = list(by_town.keys()); G = []; Hs = []; R = lambda v: int(round(v * 1e5))
for ti, town in enumerate(towns_out):
    rows = by_town[town]; cx = R(float(np.median([r[1] for r in rows]))); cy = R(float(np.median([r[2] for r in rows]))); flat = []
    for nm, lon, lat, nums in rows:
        sx, sy = R(lon), R(lat); flat += [n_ix[nm], sx - cx, sy - cy]
        if nums:
            hh = []
            for num, (hx, hy) in sorted(nums.items(), key=lambda kv: (int(re.match(r'\d+', kv[0]).group(0)), kv[0])): hh += [int(num) if num.isdigit() else num, R(hx) - sx, R(hy) - sy]
            Hs.append(hh)
        else: Hs.append(0)
    G.append([ti, cx, cy, flat])
date = (re.search(r'(\d{6})', PBF.split('/')[-1]) or [None, ''])[1]
import hashlib
hk = hashlib.md5(json.dumps([towns_out, names, G], ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()[:12]       # the two files belong together: the app checks that they carry the same mark
json.dump({'v': 1, 'date': date, 'hk': hk, 'c': towns_out, 'n': names, 'g': G}, open(OUT_S, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump({'v': 1, 'hk': hk, 'h': Hs}, open(OUT_H, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
import os, gzip
st = dict(street_ways=len(h.ways), outside_area=out_area, no_town=no_town, streets=len(streets), streets_from_houses_only=made, towns=len(towns_out), names=len(names),
          town_by_boundary=int((w_how == 1).sum()), town_by_nearest=int((w_how == 2).sum()), houses_in=len(h.houses), houses_placed=placed, houses_no_town=lost,
          streets_with_houses=sum(1 for x in Hs if x), bytes_streets=os.path.getsize(OUT_S), bytes_houses=os.path.getsize(OUT_H),
          gz_streets=len(gzip.compress(open(OUT_S, 'rb').read())), gz_houses=len(gzip.compress(open(OUT_H, 'rb').read())))
print(json.dumps(st, ensure_ascii=False, indent=1))
if STATS: json.dump(st, open(STATS, 'w'), indent=1)
