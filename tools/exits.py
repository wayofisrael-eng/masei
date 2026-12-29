#!/usr/bin/env python3
"""Where a road divides: exits of highways and forks between ramps, with the words of the sign, and roundabouts. From OpenStreetMap (ODbL).
For each exit: the point where it leaves, a point some way along it, and a point as far along the road that goes on: a route that passes nearer to the first of the two takes the exit.
usage: python3 tools/exits.py MAP.osm.pbf web/app/exits.json"""
import sys, json, math, re, collections, osmium
PBF, OUT = sys.argv[1:3]
MAJ = {'motorway', 'trunk', 'primary', 'secondary'}; LINK = {k + '_link' for k in MAJ}
ways, rnd, jn, loc = [], [], {}, {}
class H(osmium.SimpleHandler):
    def node(s, o):
        if o.tags.get('highway') == 'motorway_junction': jn[o.id] = o.tags.get('name:he') or o.tags.get('name') or ''
    def way(s, o):
        t = o.tags; h = t.get('highway')
        if not h: return
        N = [n.ref for n in o.nodes]
        if t.get('junction') in ('roundabout', 'circular') and N[0] == N[-1] or t.get('junction') in ('roundabout', 'circular'):
            rnd.append([(n.ref, n.lon, n.lat) for n in o.nodes])
        if h in MAJ or h in LINK:
            for n in o.nodes: loc[n.ref] = (n.lon, n.lat)
            one = t.get('oneway') in ('yes', '1', 'true') or h.startswith('motorway') or t.get('junction') == 'roundabout'
            ways.append((N, h, one, t.get('destination:he') or t.get('destination') or '', t.get('destination:ref') or t.get('ref') or '', t.get('junction') == 'roundabout'))
H().apply_file(PBF, locations=True)
def hav(a, b): return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110574)
out = collections.defaultdict(list)                       # node -> the directed ways that leave it: (way, index)
for k, (N, h, one, d, r, rb) in enumerate(ways):
    for i in range(len(N) - 1): out[N[i]].append((k, i, 1))
    if not one:
        for i in range(1, len(N)): out[N[i]].append((k, i, -1))
def walk(k, i, dr, far):                                  # the point `far` metres on from there, along the same way and then the straightest next one
    N = ways[k][0]; p = loc[N[i]]; left = far
    while True:
        j = i + dr
        if 0 <= j < len(N):
            q = loc[N[j]]; d = hav(p, q)
            if d >= left: f = left / d; return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f), far
            left -= d; prev, p, i = p, q, j; continue
        nx = [(a, b, c) for a, b, c in out[N[i]] if a != k]
        if len(nx) != 1: return p, far - left
        k, i, dr = nx[0]; N = ways[k][0]
def words(d):
    L = [x.strip() for x in re.split(r'[;/]', d) if re.search('[\u05d0-\u05ea]', x) and not re.search('[A-Za-z]', x)]; L = [x.replace('תל אביא', 'תל אביב') for x in L]; return ', '.join(L[:2])[:60]
E, seen = [], set()
for n, L in list(out.items()):
    if len(L) < 2 or not any(ways[k][1] in LINK for k, i, d in L): continue
    for k, i, dr in L:
        N, h, one, dest, ref, rb = ways[k]
        if h not in LINK or i != 0 and dr == 1 or dr == -1 or rb: continue            # an exit begins where its own way begins
        w, r = words(dest), re.sub(r'\s', '', ref.split(';')[0]); r = r if re.fullmatch(r'\d{1,4}', r) else ''
        if h in ('primary_link', 'secondary_link') and not w: continue
        others = [(a, b, c) for a, b, c in L if (a, b, c) != (k, i, dr)]
        others.sort(key=lambda x: (ways[x[0]][1] in LINK, ways[x[0]][1] != 'motorway')); p = loc[n]
        for far in (160, 260, 400, 600):                       # far enough for the two roads to stand apart
            q, dq = walk(k, i, dr, far); m, dm = walk(*others[0], max(dq, 30))
            if hav(q, m) >= 28 or dq < far - 1: break
        if dq < 25 or hav(q, m) < 14: continue
        cx = math.cos(math.radians(p[1])); side = (m[0] - p[0]) * cx * (q[1] - p[1]) - (m[1] - p[1]) * (q[0] - p[0]) * cx
        fork = 1 if ways[others[0][0]][1] in LINK else 0
        e = {'p': [round(x, 5) for x in p], 'q': [round(x, 5) for x in q], 'm': [round(x, 5) for x in m], 'd': 1 if side < 0 else -1}
        if w: e['t'] = w
        if r: e['r'] = r
        if fork: e['f'] = 1
        if jn.get(n) and re.search('[\u05d0-\u05ea]', jn[n]) and not re.search('[A-Za-z]', jn[n]): e['j'] = jn[n][:40]
        key = json.dumps([e['p'], e['q']])
        if key not in seen: seen.add(key); E.append(e)
# roundabouts: pieces that touch are one circle
par = {}
def find(x):
    while par.setdefault(x, x) != x: x = par[x]
    return x
for w in rnd:
    for a in w: par[find(a[0])] = find(w[0][0])
G = collections.defaultdict(dict)
for w in rnd:
    for a in w: G[find(a[0])][a[0]] = a[1:]
R = []
for g in G.values():
    P = list(g.values()); x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); c = ((x0 + x1) / 2, (y0 + y1) / 2); rad = max(hav(c, p) for p in P)
    if len(P) >= 4 and 4 <= rad <= 90: R.append([round(c[0], 5), round(c[1], 5), round(rad)])
json.dump({'v': 1, 'e': E, 'c': R}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(E), 'exits', sum('t' in e for e in E), 'with a sign', sum(e['d'] == 1 for e in E), 'to the right |', len(R), 'roundabouts')
