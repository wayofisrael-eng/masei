#!/usr/bin/env python3
"""The road network for "snap to roads" in the route planner: one compact file per map region, read by web/app/router.js.
usage: python3 -I tools/routing.py <israel-and-palestine.osm.pbf> build/site_map build/heritage/inside.geojson build/il/oslo.geojsonl [stats.json]

What goes in: every way a car may drive on in the open map (roads and dirt tracks), inside the area the map serves.
What stays out: footpaths and cycleways; ways closed to motor vehicles (access no/private/...); parking aisles and driveways;
everything inside Area A; everything outside the served area. A node with a blocking barrier (block, bollard, chain, a locked or
private gate...) stays in the file but is marked: a route may end there, and may not pass through it.

File (little endian), all coordinates integers of 1e-5 degree:
  'MSG1', u16 version, u32 nodes in this band, u32 id of its first node, u32 edges, u32 nodes in all bands
  nodes, in id order: zigzag varint dx, dy from the node before
  blocked nodes: varint count, then varint gaps between their local numbers
  edges, sorted by their first node: varint gap of the first node's local number from the edge before; zigzag varint (id of the
    last node - id of the first node); u8 flags (bits 0-2 class, 3-5 grade of a dirt track, 6-7 one way: 1 along, 2 against);
    varint length in decimetres; varint n; n times zigzag dx, dy from the point before (starting at the first node);
    and, when the last node is in another band, one more dx, dy: to that node.
An edge that crosses from one band to the next is written in both, the second time turned around.
"""
import sys, json, math, struct, collections, os
import numpy as np
import osmium
import shapely
from shapely.geometry import shape

PBF, MAPDIR, INSIDE, OSLO = sys.argv[1:5]
STATS = sys.argv[5] if len(sys.argv) > 5 else None
CLASS = {'track': 0, 'unclassified': 1, 'residential': 1, 'living_street': 1, 'service': 2,          # highway=road (a way nobody classified) stays out: the map does not draw it
         'tertiary': 3, 'tertiary_link': 3, 'secondary': 4, 'secondary_link': 4,
         'primary': 5, 'primary_link': 5, 'trunk': 6, 'trunk_link': 6, 'motorway': 7, 'motorway_link': 7}
NO = {'no', 'private', 'agricultural', 'forestry', 'delivery', 'customers', 'military', 'permit'}
YES = {'yes', 'permissive', 'designated', 'destination', 'official'}
BAD_SERVICE = {'parking_aisle', 'driveway', 'drive-through', 'emergency_access'}
BLOCKING = {'block', 'bollard', 'jersey_barrier', 'debris', 'log', 'chain', 'rope', 'spikes', 'cycle_barrier', 'stile', 'kissing_gate', 'turnstile', 'full-height_turnstile',
            'motorcycle_barrier', 'planter', 'wall', 'fence', 'guard_rail', 'yes', 'barrier_board', 'horse_stile', 'swing_gate_closed'}
TOL = 2e-5                 # line simplification, degrees (about 2 m)
MIN_ISLAND_M = 400         # a piece of road joined to nothing, shorter than this, is left out

def motor(tags):
    """True / False / None for 'may a car drive here', the most specific key first"""
    for k in ('motorcar', 'motor_vehicle', 'vehicle', 'access'):
        v = tags.get(k)
        if v in NO: return False
        if v in YES: return True
    return None

class Ways(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.ways = []; self.km_out = collections.Counter(); self.barriers = {}
    def node(self, n):
        b = n.tags.get('barrier')
        if b is None: return
        t = {x.k: x.v for x in n.tags}; m = motor(t)
        blocked = (b in BLOCKING and m is not True) or m is False or t.get('locked') == 'yes'
        if blocked: self.barriers[n.id] = b
    def way(self, w):
        hw = w.tags.get('highway')
        if hw not in CLASS: return
        t = {x.k: x.v for x in w.tags}
        why = None
        if t.get('area') == 'yes': why = 'area'
        elif hw == 'service' and t.get('service') in BAD_SERVICE: why = 'parking aisle or driveway'
        elif motor(t) is False: why = 'closed to cars'
        elif t.get('smoothness') == 'impassable' or t.get('impassable') == 'yes': why = 'impassable'
        pts = [(n.ref, n.location.lon, n.location.lat) if n.location.valid() else (n.ref, 999.0, 999.0) for n in w.nodes]      # a node beyond the edge of the file: outside
        if len(pts) < 2: return
        if why:
            self.km_out[why] += sum(hav(pts[i][1:], pts[i + 1][1:]) for i in range(len(pts) - 1) if pts[i][1] < 900 and pts[i + 1][1] < 900) / 1000; return
        ow = t.get('oneway')
        one = 1 if ow in ('yes', 'true', '1') else 2 if ow in ('-1', 'reverse') else 0
        if not one and ow != 'no' and (t.get('junction') in ('roundabout', 'circular') or hw == 'motorway'): one = 1
        g = t.get('tracktype', '')
        grade = int(g[5]) if hw == 'track' and len(g) == 6 and g.startswith('grade') and g[5] in '12345' else 0
        self.ways.append((CLASS[hw], grade, one, pts))

def hav(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2
    return 12742000 * math.asin(math.sqrt(h))

def vhav(lon1, lat1, lon2, lat2):
    la1, la2 = np.radians(lat1), np.radians(lat2)
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 12742000 * np.arcsin(np.sqrt(h))

print('reading', PBF, flush=True)
H = Ways(); H.apply_file(PBF, locations=True)
print('ways that a car may drive:', len(H.ways), '| blocking barriers:', len(H.barriers), '| left out, km:', {k: round(v) for k, v in H.km_out.items()}, flush=True)

# ---- which nodes are inside the served area and outside Area A
ids = np.fromiter((p[0] for w in H.ways for p in w[3]), dtype=np.int64)
lon = np.fromiter((p[1] for w in H.ways for p in w[3]), dtype=np.float64)
lat = np.fromiter((p[2] for w in H.ways for p in w[3]), dtype=np.float64)
uid, first = np.unique(ids, return_index=True)
ulon, ulat = lon[first], lat[first]
f = json.load(open(INSIDE)); inside = shape(f['features'][0]['geometry'] if 'features' in f else f.get('geometry', f))
area_a = None
for line in open(OSLO):
    o = json.loads(line)
    if o['properties'].get('kind') == 'A': area_a = shape(o['geometry'])
shapely.prepare(inside); shapely.prepare(area_a)
ok = shapely.contains_xy(inside, ulon, ulat) & ~shapely.contains_xy(area_a, ulon, ulat)
print('nodes on those ways:', len(uid), '| inside the served area and outside Area A:', int(ok.sum()), flush=True)
okset = set(uid[ok].tolist())
man = json.load(open(os.path.join(MAPDIR, 'manifest.json')))
regions = sorted([s for s in man['sources'] if s['id'] != 'base'], key=lambda s: -s['bounds'][1])      # north to south
cuts = [s['bounds'][1] for s in regions[:-1]]                                                         # the south edge of each band but the last
def band_of(la):
    for i, c in enumerate(cuts):
        if la >= c: return i
    return len(cuts)

# ---- cut every way to its runs of good nodes, then find the nodes of the network
runs = []; km_cut = 0.0
for cls, grade, one, pts in H.ways:
    cur = []
    for p in pts:
        if p[0] in okset: cur.append(p)
        else:
            if len(cur) > 1: runs.append((cls, grade, one, cur))
            cur = []
    if len(cur) > 1: runs.append((cls, grade, one, cur))
use = collections.Counter()
for cls, grade, one, pts in runs:
    for p in pts: use[p[0]] += 1
    use[pts[0][0]] += 1; use[pts[-1][0]] += 1
is_node = lambda i: use[i] > 1 or i in H.barriers
edges = []                                             # (cls, grade, one, a, b, [(lon, lat), ...] with both ends)
for cls, grade, one, pts in runs:
    s = 0
    for k in range(1, len(pts)):
        if is_node(pts[k][0]) or k == len(pts) - 1:
            seg = pts[s:k + 1]
            if seg[0][0] != seg[-1][0] or len(seg) > 2: edges.append((cls, grade, one, seg[0][0], seg[-1][0], [(q[1], q[2]) for q in seg]))
            s = k
print('edges:', len(edges), flush=True)

# ---- islands: pieces joined to nothing
parent = {}
def find(x):
    r = x
    while parent.get(r, r) != r: r = parent[r]
    while parent.get(x, x) != r: parent[x], x = r, parent[x]
    return r
elen = np.empty(len(edges))
for i, e in enumerate(edges):
    c = np.array(e[5]); elen[i] = vhav(c[:-1, 0], c[:-1, 1], c[1:, 0], c[1:, 1]).sum()
    a, b = find(e[3]), find(e[4])
    if a != b: parent[a] = b
comp_len = collections.Counter()
for i, e in enumerate(edges): comp_len[find(e[3])] += elen[i]
keep = [i for i, e in enumerate(edges) if comp_len[find(e[3])] >= MIN_ISLAND_M]
big = max(comp_len.values())
print('islands:', len(comp_len), '| the largest holds', round(100 * big / elen.sum(), 1), '% of the length | dropped as tiny:', len(edges) - len(keep), 'edges,', round((elen.sum() - elen[keep].sum()) / 1000, 1), 'km', flush=True)
edges = [edges[i] for i in keep]; elen = elen[keep]

# ---- simplify the lines (the ends stay), number the nodes band by band
lines = shapely.linestrings([c for e in edges for c in e[5]], indices=np.repeat(np.arange(len(edges)), [len(e[5]) for e in edges]))
simp = shapely.simplify(lines, TOL, preserve_topology=False)
coords, idx = shapely.get_coordinates(simp, return_index=True)
starts = np.r_[0, np.flatnonzero(np.diff(idx)) + 1, len(idx)]
q = lambda v: int(round(v * 1e5))
node_xy = {}
for e in edges:
    node_xy[e[3]] = e[5][0]; node_xy[e[4]] = e[5][-1]
def morton(x, y):
    x = (x - 3300000) >> 6; y = (y - 2800000) >> 6; m = 0
    for b in range(16): m |= ((x >> b) & 1) << (2 * b) | ((y >> b) & 1) << (2 * b + 1)
    return m
order = sorted(node_xy, key=lambda i: (band_of(node_xy[i][1]), morton(q(node_xy[i][0]), q(node_xy[i][1]))))
gid = {osm: k for k, osm in enumerate(order)}
nband = collections.Counter(band_of(node_xy[i][1]) for i in order)
base = [sum(nband[j] for j in range(b)) for b in range(len(regions))]
band_of_gid = lambda g: max(b for b in range(len(regions)) if base[b] <= g)

def uv(n):
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: out.append(b | 0x80)
        else: out.append(b); return bytes(out)
zz = lambda n: uv((n << 1) ^ (n >> 63))

per_band = [[] for _ in regions]                       # rows: (from gid, to gid, flags, length dm, [(x, y) from first to last, quantised])
km_cls = collections.Counter(); km_grade = collections.Counter(); n_cross = 0
for k, e in enumerate(edges):
    cls, grade, one, a, b, _ = e
    pts = [(q(x), q(y)) for x, y in coords[starts[k]:starts[k + 1]]]
    pts[0] = (q(node_xy[a][0]), q(node_xy[a][1])); pts[-1] = (q(node_xy[b][0]), q(node_xy[b][1]))
    pts = [pts[0]] + [p for j, p in enumerate(pts[1:-1], 1) if p != pts[j - 1] and p != pts[-1]] + [pts[-1]]          # rounding can make two points one
    dm = max(1, int(round(elen[k] * 10)))
    ga, gb = gid[a], gid[b]; ba, bb = band_of_gid(ga), band_of_gid(gb)
    per_band[ba].append((ga, gb, cls | grade << 3 | one << 6, dm, pts))
    if bb != ba:
        n_cross += 1; rev = {0: 0, 1: 2, 2: 1}[one]
        per_band[bb].append((gb, ga, cls | grade << 3 | rev << 6, dm, pts[::-1]))
    km_cls[cls] += elen[k] / 1000
    if cls == 0: km_grade[grade] += elen[k] / 1000
blocked = {gid[i] for i in H.barriers if i in gid}

out_bands = []; total = len(order)
for b, reg in enumerate(regions):
    rows = sorted(per_band[b], key=lambda r: (r[0], r[1]))
    buf = bytearray(b'MSG1' + struct.pack('<HIIII', 1, nband[b], base[b], len(rows), total))
    px = py = 0
    for osm in order[base[b]:base[b] + nband[b]]:
        x, y = q(node_xy[osm][0]), q(node_xy[osm][1]); buf += zz(x - px) + zz(y - py); px, py = x, y
    bl = sorted(g - base[b] for g in blocked if base[b] <= g < base[b] + nband[b])
    buf += uv(len(bl)); p = 0
    for v in bl: buf += uv(v - p); p = v
    pf = 0
    for ga, gb, flags, dm, pts in rows:
        foreign = not (base[b] <= gb < base[b] + nband[b])
        inter = pts[1:] if foreign else pts[1:-1]
        buf += uv(ga - base[b] - pf) + zz(gb - ga) + bytes([flags]) + uv(dm) + uv(len(pts) - 2); pf = ga - base[b]
        x0, y0 = pts[0]
        for x, y in inter: buf += zz(x - x0) + zz(y - y0); x0, y0 = x, y
    name = 'g' + reg['id'][1:] + '.bin'
    open(os.path.join(MAPDIR, name), 'wb').write(buf)
    out_bands.append({'id': reg['id'], 'url': 'map/' + name, 'bytes': len(buf), 'base': base[b], 'n': nband[b], 'edges': len(rows), 'south': reg['bounds'][1], 'north': reg['bounds'][3]})
    print(name, round(len(buf) / 1e6, 2), 'MB | nodes', nband[b], '| edges', len(rows), '| blocked', len(bl), flush=True)
man['graph'] = {'v': 1, 'nodes': total, 'bands': out_bands}
json.dump(man, open(os.path.join(MAPDIR, 'manifest.json'), 'w'), separators=(',', ':'))
names = {0: 'dirt track', 1: 'street or minor road', 2: 'service road', 3: 'tertiary', 4: 'secondary', 5: 'primary', 6: 'trunk', 7: 'motorway'}
st = {'km_by_class': {names[k]: round(v) for k, v in sorted(km_cls.items())}, 'track_km_by_grade': {str(k): round(v) for k, v in sorted(km_grade.items())},
      'km_left_out': {k: round(v) for k, v in H.km_out.items()}, 'nodes': total, 'edges': len(edges), 'edges_written_twice': n_cross, 'blocked_nodes': len(blocked),
      'bytes': sum(x['bytes'] for x in out_bands)}
print(json.dumps(st, ensure_ascii=False), flush=True)
if STATS: json.dump(st, open(STATS, 'w'), ensure_ascii=False, indent=1)
