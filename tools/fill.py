# Completes the straight stretches of a route file along the roads and tracks of the map (OpenStreetMap), where a sensible way exists.
# A stretch is completed only when both ends sit near a vehicle way and the way between them is not a long detour; otherwise it stays a straight line.
# Footpaths are never used. The result is a guess from the map, not a checked route, and the app says so.
import json, math, heapq
VEHICLE = {'track': 1.0, 'minor': 1.0, 'service': 1.1, 'street': 1.1, 'tertiary': 1.05, 'secondary': 1.1, 'primary': 1.15, 'trunk': 1.2, 'motorway': 1.5}
SNAP_M, CAND = 150.0, 5
def hav(a, b):
    R = 6371008.8; p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0]); dp = p2 - p1
    return 2 * R * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
class Roads:
    def __init__(self, path, boxes):                 # boxes: [w, s, e, n] areas to keep, so the graph stays small
        self.adj = {}; self.cell = {}; n = 0
        inside = lambda x, y: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)
        for line in open(path, encoding='utf-8'):
            f = json.loads(line); p = f['properties']; k = p.get('kind')
            if k not in VEHICLE or p.get('acc') in ('no', 'mil'): continue      # ways the map marks closed are not offered
            cs = f['geometry']['coordinates']
            if not any(inside(c[0], c[1]) for c in (cs[0], cs[len(cs) // 2], cs[-1])): continue
            w = VEHICLE[k]; n += 1
            for a, b in zip(cs, cs[1:]):
                a = (a[0], a[1]); b = (b[0], b[1]); d = hav(a, b)
                self.adj.setdefault(a, []).append((b, d, d * w)); self.adj.setdefault(b, []).append((a, d, d * w))
        for node in self.adj: self.cell.setdefault((int(node[0] * 500), int(node[1] * 500)), []).append(node)       # cells of about 200 m
        self.ways = n
    def near(self, p):                               # up to CAND nodes within SNAP_M of p, nearest first
        cx, cy = int(p[0] * 500), int(p[1] * 500); out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for node in self.cell.get((cx + dx, cy + dy), ()):
                    d = hav(p, node)
                    if d <= SNAP_M: out.append((d, node))
        out.sort(); return out[:CAND]
    def path(self, a, b, limit):                     # the cheapest way from near a to near b, or None; `limit` caps the search in metres
        A, B = self.near(a), self.near(b)
        if not A or not B: return None
        goal = {node: d for d, node in B}; best = {}; prev = {}; heap = []
        for d, node in A: best[node] = d * 2; heapq.heappush(heap, (d * 2, node)); prev[node] = None     # leaving the track counts double, so the join is short
        end = None; endc = float('inf')
        while heap:
            c, u = heapq.heappop(heap)
            if c > best.get(u, float('inf')): continue
            if c >= endc or c > limit * 1.6: break
            if u in goal and c + goal[u] * 2 < endc: endc = c + goal[u] * 2; end = u
            for v, d, w in self.adj[u]:
                nc = c + w
                if nc < best.get(v, float('inf')): best[v] = nc; prev[v] = u; heapq.heappush(heap, (nc, v))
        if end is None: return None
        out = []; u = end
        while u is not None: out.append(u); u = prev[u]
        out.reverse(); return out
def dense(line, step=90.0):                          # no two points farther apart than `step`, so a completed stretch is not read as a gap again
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        d = hav(a, b); k = int(d // step)
        for i in range(1, k + 1): out.append((a[0] + (b[0] - a[0]) * i / (k + 1), a[1] + (b[1] - a[1]) * i / (k + 1)))
        out.append(b)
    return out
def fill(roads, a, b):                               # the points to put between a and b, with the length, or None when the stretch stays straight
    straight = hav(a, b)
    nodes = roads.path(a, b, max(straight * 2.2, straight + 600))
    if not nodes: return None
    line = dense([(a[0], a[1])] + nodes + [(b[0], b[1])])
    length = sum(hav(p, q) for p, q in zip(line, line[1:]))
    if length > max(straight * 2.2, straight + 600): return None
    return line[1:-1], length, straight
