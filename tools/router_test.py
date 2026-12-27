#!/usr/bin/env python3
"""The router (web/app/router.js, run under Node) against a second, separate reading of the same files and a plain Dijkstra written here,
and its lines against the roads of the map as tools/build_map.py wrote them (build/il/roads.geojsonl).
usage: python3 -I tools/router_test.py build/site_map build/il/roads.geojsonl [n]
"""
import sys, os, json, struct, math, random, heapq, subprocess, collections, time
MAPDIR, ROADS = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 400
bad = []
def ok(name, cond, extra=''):
    if not cond: bad.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ((' | ' + str(extra)[:600]) if (extra != '' and not cond) else ''), flush=True)

man = json.load(open(os.path.join(MAPDIR, 'manifest.json'))); G = man['graph']
def read_band(path):
    b = open(path, 'rb').read(); assert b[:4] == b'MSG1'
    ver, n, base, E, total = struct.unpack_from('<HIIII', b, 4); p = 22
    def uv():
        nonlocal p
        r = s = 0
        while True:
            c = b[p]; p += 1; r |= (c & 127) << s; s += 7
            if not c & 128: return r
    def zz():
        v = uv(); return -((v + 1) >> 1) if v & 1 else v >> 1
    xs, ys = [], []; x = y = 0
    for _ in range(n): x += zz(); y += zz(); xs.append(x); ys.append(y)
    blocked = set(); q = 0
    for _ in range(uv()): q += uv(); blocked.add(base + q)
    edges = []; f = 0
    for _ in range(E):
        f += uv(); to = base + f + zz(); flags = b[p]; p += 1; dm = uv(); cnt = uv(); foreign = not (base <= to < base + n)
        pts = [(xs[f], ys[f])]; cx, cy = pts[0]
        for _ in range(cnt + (1 if foreign else 0)): cx += zz(); cy += zz(); pts.append((cx, cy))
        if not foreign: pts.append((xs[to - base], ys[to - base]))
        edges.append((base + f, to, flags, dm / 10, pts, foreign))
    assert p == len(b), 'file is cut'
    return dict(n=n, base=base, total=total, xs=xs, ys=ys, blocked=blocked, edges=edges)
t0 = time.time(); bands = [read_band(os.path.join(MAPDIR, os.path.basename(x['url']))) for x in G['bands']]
print('read', len(bands), 'files here in', round(time.time() - t0, 1), 's', flush=True)
ok('the header of every file agrees with the manifest', all(b['n'] == m['n'] and b['base'] == m['base'] and len(b['edges']) == m['edges'] and b['total'] == G['nodes'] for b, m in zip(bands, G['bands'])))
ok('the node numbers of the files follow one another with no gap', all(bands[i]['base'] + bands[i]['n'] == (bands[i + 1]['base'] if i + 1 < len(bands) else G['nodes']) for i in range(len(bands))))
blocked = set().union(*[b['blocked'] for b in bands])
xy = {}
for b in bands:
    for k in range(b['n']): xy[b['base'] + k] = (b['xs'][k], b['ys'][k])
adj = collections.defaultdict(list); adjT = collections.defaultdict(list); n_edges = 0; twins = collections.Counter()
SPEED = [0, 35, 20, 55, 65, 75, 85, 100]; TRACK = [22, 35, 30, 22, 15, 10, 22, 22]             # the same table as web/app/router.js: "the quickest way"
def fac(flags): c = flags & 7; return 100 / (SPEED[c] if c else TRACK[flags >> 3 & 7])
canon = lambda u, v, foreign: not (foreign and u > v)
for bi, b in enumerate(bands):
    for ei, (u, v, flags, L, pts, foreign) in enumerate(b['edges']):
        if foreign: twins[(min(u, v), max(u, v), round(L, 1))] += 1
        if not canon(u, v, foreign): continue
        one = flags >> 6; n_edges += 1
        if one != 2: adj[u].append((v, L)); adjT[u].append((v, L * fac(flags)))
        if one != 1: adj[v].append((u, L)); adjT[v].append((u, L * fac(flags)))
ok('every edge between two regions is written exactly twice', all(c == 2 for c in twins.values()) and len(twins) > 100, [k for k, c in twins.items() if c != 2][:3])
ok('the last point of an edge that leaves its region is the node of the other region', all(xy[v] == pts[-1] for b in bands for (u, v, flags, L, pts, foreign) in b['edges'] if foreign))
def in_band(bi, y):
    la = y / 1e5; lo = G['bands'][bi]['south'] if bi < len(bands) - 1 else -99; hi = G['bands'][bi - 1]['south'] if bi else 99
    return lo - 1e-5 <= la < hi + 1e-5
ok('the nodes of each file lie in its band of latitude', all(in_band(bi, y) for bi, b in enumerate(bands) for y in b['ys']))

def hav(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1]); h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2
    return 12742000 * math.asin(math.sqrt(h))
short = [(bi, ei) for bi, b in enumerate(bands) for ei, e in enumerate(b['edges']) if sum(hav((p[0] / 1e5, p[1] / 1e5), (q[0] / 1e5, q[1] / 1e5)) for p, q in zip(e[4], e[4][1:])) > e[3] * 1.02 + 3]
ok('no line is longer than the length written for its edge (the lines are simplified, the length is of the full line)', not short, short[:3])

def point_at(pts, frac):
    seg = [hav((p[0] / 1e5, p[1] / 1e5), (q[0] / 1e5, q[1] / 1e5)) for p, q in zip(pts, pts[1:])]; tot = sum(seg) or 1; s = frac * tot
    for k, d in enumerate(seg):
        if s <= d or k == len(seg) - 1:
            f = s / d if d else 0; return (pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f) / 1e5, (pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f) / 1e5
        s -= d
def dijkstra(A, B, limit=float('inf'), T=False):
    """A, B: (band, edge, along). The length of the shortest allowed way, or None. With T: the cost of the quickest way."""
    ua, va, fa, La, _, _ = bands[A[0]]['edges'][A[1]]; ub, vb, fb, Lb, _, _ = bands[B[0]]['edges'][B[1]]
    oa, ob = fa >> 6, fb >> 6; best = float('inf'); ka = fac(fa) if T else 1; kb = fac(fb) if T else 1; G = adjT if T else adj
    if A[:2] == B[:2]:
        if B[2] >= A[2] and oa != 2: best = (B[2] - A[2]) * ka
        if B[2] < A[2] and oa != 1: best = (A[2] - B[2]) * ka
    dist = {}; h = []
    def seed(node, c):
        if node in blocked: return
        if c < dist.get(node, float('inf')): dist[node] = c; heapq.heappush(h, (c, node))
    if oa != 1: seed(ua, A[2] * ka)
    if oa != 2: seed(va, (La - A[2]) * ka)
    while h:
        d, u = heapq.heappop(h)
        if d >= best or d > limit: break
        if d > dist[u]: continue
        if u == ub and ob != 2: best = min(best, d + B[2] * kb)
        if u == vb and ob != 1: best = min(best, d + (Lb - B[2]) * kb)
        for v, L in G[u]:
            if v in blocked: continue
            nd = d + L
            if nd < dist.get(v, float('inf')): dist[v] = nd; heapq.heappush(h, (nd, v))
    return None if best == float('inf') else best

random.seed(27122026)
all_edges = [(bi, ei) for bi, b in enumerate(bands) for ei, e in enumerate(b['edges']) if canon(e[0], e[1], e[5]) and e[3] > 30]
by_cell = collections.defaultdict(list)
for bi, ei in all_edges:
    p = bands[bi]['edges'][ei][4][0]; by_cell[(p[0] // 20000, p[1] // 20000)].append((bi, ei))          # cells of 0.2 degree
def pick(): return random.choice(all_edges)
def near(e):
    p = bands[e[0]]['edges'][e[1]][4][0]; c = (p[0] // 20000 + random.choice((-1, 0, 0, 1)), p[1] // 20000 + random.choice((-1, 0, 0, 1)))
    return random.choice(by_cell[c]) if by_cell.get(c) else pick()
kinds = []; Q = []
def add(kind, ea, fa, eb, fb):
    a = point_at(bands[ea[0]]['edges'][ea[1]][4], fa); b = point_at(bands[eb[0]]['edges'][eb[1]][4], fb)
    Q.append([round(a[0], 7), round(a[1], 7), round(b[0], 7), round(b[1], 7), 25]); kinds.append((kind, ea, eb))
for _ in range(N): e = pick(); add('near', e, random.uniform(.2, .8), near(e), random.uniform(.2, .8))
for _ in range(30): add('far', pick(), random.uniform(.2, .8), pick(), random.uniform(.2, .8))
for _ in range(60): e = pick(); add('same edge', e, random.uniform(.1, .45), e, random.uniform(.55, .9))
oneways = [x for x in all_edges if bands[x[0]]['edges'][x[1]][2] >> 6]
for _ in range(60): e = random.choice(oneways); add('same one-way edge, backwards', e, random.uniform(.55, .9), e, random.uniform(.1, .45))
for _ in range(60): e = random.choice(oneways); add('from a one-way edge', e, random.uniform(.2, .8), near(e), random.uniform(.2, .8))
at_block = [x for x in all_edges if bands[x[0]]['edges'][x[1]][0] in blocked or bands[x[0]]['edges'][x[1]][1] in blocked]
for _ in range(60): e = random.choice(at_block); add('beside a blocked node', e, random.uniform(.2, .8), near(e), random.uniform(.2, .8))
cross = [x for x in all_edges if bands[x[0]]['edges'][x[1]][5]]
for _ in range(40): e = random.choice(cross); add('on an edge between two regions', e, random.uniform(.2, .8), near(e), random.uniform(.2, .8))
json.dump(Q, open('/tmp/qa/router_q.json', 'w'))
r = subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'router_node.js'), MAPDIR, '/tmp/qa/router_q.json', 'pts'], capture_output=True, text=True)
if r.returncode: print(r.stderr[:2000]); sys.exit(1)
R = json.loads(r.stdout); out = R['out']
print('node: the five files loaded in', R['loadMs'], 'ms, memory', R['mem'], 'MB', flush=True)

snap_bad = [(k, o['a'], o['b']) for (k, ea, eb), o in zip(kinds, out) if not o['a'] or not o['b'] or o['a']['d'] > 1.5 or o['b']['d'] > 1.5]
ok(f'{len(Q)} pairs of points placed on roads here: the app snaps every one to a road within 1.5 m', not snap_bad, snap_bad[:3])
moved = sum(1 for (k, ea, eb), o in zip(kinds, out) if o['a'] and (o['a']['b'], o['a']['e']) != ea) + sum(1 for (k, ea, eb), o in zip(kinds, out) if o['b'] and (o['b']['b'], o['b']['e']) != eb)
print(f'NOTE snapped to another edge than the one the point was placed on (two roads on the same line, or a point at a junction): {moved} of {2 * len(Q)}')
t0 = time.time(); diff = []; none_both = 0; worst = 0; per = collections.Counter(); perbad = collections.Counter()
for (k, ea, eb), o in zip(kinds, out):
    if not o['a'] or not o['b']: continue
    A = (o['a']['b'], o['a']['e'], o['a']['along']); B = (o['b']['b'], o['b']['e'], o['b']['along'])
    want = dijkstra(A, B); got = o['m']; per[k] += 1
    if want is None and got is None: none_both += 1; continue
    if want is None or got is None or abs(want - got) > 0.6 + 2e-6 * want: diff.append((k, A, B, want, got)); perbad[k] += 1
    else: worst = max(worst, abs(want - got))
print('the plain Dijkstra here took', round(time.time() - t0, 1), 's', flush=True)
for k in per: ok(f'{k}: the length of the way is the same as the plain Dijkstra finds, in all {per[k]} pairs', not perbad[k], [d for d in diff if d[0] == k][:2])
print(f'NOTE the largest difference in length: {worst:.3f} m; pairs with no way at all (both agree): {none_both}')
# ---- the quickest way (0.11): the same pairs, counted by the speed of each class of road
t0 = time.time(); tdiff = []; tworst = 0; tn = 0; order_bad = []; sum_bad = []
for (k, ea, eb), o in zip(kinds, out):
    if not o['a'] or not o['b']: continue
    A = (o['a']['b'], o['a']['e'], o['a']['along']); B = (o['b']['b'], o['b']['e'], o['b']['along'])
    want = dijkstra(A, B, T=True); got = o['tc']
    if want is None and got is None: continue
    tn += 1
    if want is None or got is None or abs(want - got) > 3 + 1e-5 * want: tdiff.append((k, A, B, want, got)); continue
    tworst = max(tworst, abs(want - got))
    if o['m'] is not None and (o['tm'] < o['m'] - 1 or o['tc'] > o['mc'] + 3 + 1e-5 * o['mc']): order_bad.append((k, o['m'], o['tm'], o['tc'], o['mc']))
    if abs(o['tsum'] - o['tc']) > 3 + 1e-5 * o['tc'] or (o['m'] is not None and abs(o['msum'] - o['m']) > 1 + 1e-5 * o['m']): sum_bad.append((k, o['tsum'], o['tc'], o['msum'], o['m']))
print('the plain Dijkstra by time took', round(time.time() - t0, 1), 's', flush=True)
ok(f'the quickest way: its cost is the same as a plain Dijkstra with the same speeds finds, in all {tn} pairs', not tdiff and tn > 300, tdiff[:2])
ok('the quickest way is never shorter than the shortest way, and never slower than it', not order_bad, order_bad[:3])
ok('the parts that a way reports (metres by class of road) add up to its length and to its cost', not sum_bad, sum_bad[:3])
differ = sum(1 for o in out if o['m'] and o['tm'] and o['tm'] > o['m'] * 1.01); tms = sorted(o['timeMs'] for o in out)
print(f'NOTE the largest difference in cost: {tworst:.3f}; pairs where the quickest way is more than 1% longer than the shortest: {differ} of {tn}; a quickest way takes {tms[len(tms) // 2]:.1f} ms in the middle case and {tms[-1]:.0f} ms at most')
back = [(k, o['m']) for (k, ea, eb), o in zip(kinds, out) if k == 'same one-way edge, backwards' and o['m'] is not None]
ok('going back along a one-way edge is never done on the edge itself: the way goes around, and is longer than the edge', all(m > 1 for k, m in back) and len(back) > 20, back[:3])

# ---- the lines, against the roads of the map as the map builder wrote them
import numpy as np, shapely
from shapely.geometry import LineString
t0 = time.time(); geoms = []
with open(ROADS) as f:
    for line in f:
        o = json.loads(line)
        if o['properties'].get('kind') == 'path' or o['geometry']['type'] != 'LineString': continue
        geoms.append(LineString(o['geometry']['coordinates']))
tree = shapely.STRtree(geoms); print('roads of the map:', len(geoms), 'read in', round(time.time() - t0, 1), 's', flush=True)
far_pts = 0; n_pts = 0; len_bad = []; worst_d = 0; far_where = []
for (k, ea, eb), o in zip(kinds, out):
    pts = o.get('pts')
    if not pts or o['m'] is None: continue
    dense = []
    for p, q in zip(pts, pts[1:]):
        d = hav(p, q); n = int(d // 25)
        dense.append(p); dense += [(p[0] + (q[0] - p[0]) * j / (n + 1), p[1] + (q[1] - p[1]) * j / (n + 1)) for j in range(1, n + 1)]
    dense.append(pts[-1])
    P = shapely.points(np.array(dense)); idx, dist = tree.query_nearest(P, return_distance=True, all_matches=False)
    dm = dist * 110540                                  # degrees to metres, on the safe side
    far_pts += int((dm > 4.0).sum()); n_pts += len(dense); worst_d = max(worst_d, float(dm.max()))
    if (dm > 4.0).any() and len(far_where) < 6: j = int(dm.argmax()); far_where.append((k, round(dense[j][0], 6), round(dense[j][1], 6), round(float(dm[j]), 1)))
    L = sum(hav(p, q) for p, q in zip(pts, pts[1:]))
    if abs(L - o['m']) > 3 + 0.012 * o['m']: len_bad.append((k, round(L, 1), o['m']))
ok(f'every way lies on roads of the map: {n_pts} points along the ways, each within 4 m of a road that the map builder wrote', far_pts == 0, (far_pts, round(worst_d, 1), far_where))
print(f'NOTE the farthest point of a way from a road of the map: {worst_d:.2f} m')
ok('the length of every line that is drawn matches the length that is reported, within 1.2 percent', not len_bad, len_bad[:3])
ms = sorted(o['routeMs'] for o in out); sn = sorted(o['snapMs'] for o in out)
print(f'NOTE under Node: a route takes {ms[len(ms) // 2]:.1f} ms in the middle case and {ms[-1]:.0f} ms at most; two snaps take {sn[len(sn) // 2]:.1f} ms in the middle case and {sn[-1]:.0f} ms at most')
print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
