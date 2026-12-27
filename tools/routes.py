import sys, json, math, os
import xml.etree.ElementTree as ET
SRC, OUT = sys.argv[1], sys.argv[2]
ROADS = sys.argv[3] if len(sys.argv) > 3 else None        # the map's roads (build/il/roads.geojsonl): straight stretches are completed along them
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill as F
META = [  # (file index, id, name, note)
 (9, "mashura-ramon-akev", "משורה, מעלה 57, מעלה רמון, עין עקב", None),
 (7, "adasha", "נחל עדשה: מכפר הנוקדים ועד כביש 31", None),
 (1, "yair-plutit", "ממעלה יאיר לעין פלוטית", None),
 (2, "rahaf-yair", "מעלה רחף, וירידה במעלה יאיר", None),
 (3, "saharonim-nekarot", "מעין סהרונים לנקרות", None),
 (4, "mahshefot", "מעבר מכשפות", None),
 (8, "mahlav", "מסלול מותאם מחלב", None),
 (5, "eshtaol-einkarem", "מאשתאול לעין כרם: בעקבות הנביא יחזקאל חגי", None),
]
GAP = 300.0
def loc(t): return t.split('}')[-1]
def hav(a, b):
    R = 6371008.8; p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0]-a[0]); dp = p2-p1
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
def dp_simplify(pts, tol):
    if len(pts) < 3: return list(range(len(pts)))
    lat0 = math.radians(pts[0][1]); kx = 111320*math.cos(lat0); ky = 110540
    xy = [(p[0]*kx, p[1]*ky) for p in pts]
    keep = [False]*len(pts); keep[0] = keep[-1] = True; stack = [(0, len(pts)-1)]
    while stack:
        a, b = stack.pop()
        if b <= a+1: continue
        ax, ay = xy[a]; bx, by = xy[b]; dx, dy = bx-ax, by-ay; L = dx*dx+dy*dy
        md, mi = -1, -1
        for i in range(a+1, b):
            px, py = xy[i]
            if L == 0: d = math.hypot(px-ax, py-ay)
            else:
                t = max(0, min(1, ((px-ax)*dx+(py-ay)*dy)/L)); d = math.hypot(px-(ax+t*dx), py-(ay+t*dy))
            if d > md: md, mi = d, i
        if md > tol: keep[mi] = True; stack.append((a, mi)); stack.append((mi, b))
    return [i for i, k in enumerate(keep) if k]
def read(fi):
    root = ET.parse(os.path.join(SRC, f"r{fi}.gpx")).getroot(); pts = []
    for e in root.iter():
        if loc(e.tag) == 'trkpt':
            ele = None; tm = None
            for c in e:
                if loc(c.tag) == 'ele' and c.text: ele = float(c.text)
                if loc(c.tag) == 'time' and c.text: tm = c.text
            p = (float(e.attrib['lon']), float(e.attrib['lat']), ele, tm)
            if not pts or (p[0], p[1]) != (pts[-1][0], pts[-1][1]): pts.append(p)
    return pts
SRCPTS = {fi: read(fi) for fi, *_ in META}
roads = None
if ROADS:
    boxes = []
    for pts in SRCPTS.values():
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; boxes.append([min(xs) - 0.03, min(ys) - 0.03, max(xs) + 0.03, max(ys) + 0.03])
    roads = F.Roads(ROADS, boxes); print('roads for completing: ways', roads.ways, 'nodes', len(roads.adj))
routes = []
for fi, rid, name, note in META:
    src = SRCPTS[fi]; pts = [src[0]]; fills = []; fill_m = 0.0
    for a, b in zip(src, src[1:]):                    # a straight stretch in the file becomes the map's way between its two ends, when there is one
        r = F.fill(roads, a, b) if roads and hav(a, b) > GAP else None
        if r:
            mid, length, straight = r; line = [(a[0], a[1])] + mid + [(b[0], b[1])]; run = 0.0
            for q0, q1 in zip(line, line[1:-1]):
                run += hav(q0, q1)
                ele = None if a[2] is None or b[2] is None else a[2] + (b[2] - a[2]) * run / length      # no height data inside the stretch: a straight slope between its ends
                pts.append((q1[0], q1[1], ele, None))
            fills.append(line); fill_m += length
        pts.append(b)
    # split into solid parts at long straight gaps
    parts = [[pts[0]]]; gaps = []
    for a, b in zip(pts, pts[1:]):
        g = hav(a, b)
        if g > GAP:
            gaps.append([[round(a[0], 5), round(a[1], 5)], [round(b[0], 5), round(b[1], 5)], round(g)])
            parts.append([b])
        else: parts[-1].append(b)
    simp_parts = []
    for part in parts:
        idx = dp_simplify(part, 3.0)
        simp_parts.append([[round(part[i][0], 5), round(part[i][1], 5)] for i in idx])
    # stats
    dist = 0.0; prof = [[0.0, pts[0][2]]]; last_s = 0.0
    asc = desc = 0.0; ref = pts[0][2]
    for a, b in zip(pts, pts[1:]):
        dist += hav(a, b)
        if b[2] is not None and ref is not None:
            if b[2]-ref >= 5: asc += b[2]-ref; ref = b[2]
            elif ref-b[2] >= 5: desc += ref-b[2]; ref = b[2]
        if dist-last_s >= 150: prof.append([round(dist/1000, 2), b[2]]); last_s = dist
    prof.append([round(dist/1000, 2), pts[-1][2]])
    times = [p[3] for p in pts if p[3]]
    planned = True
    if len(times) > 10:
        import datetime
        f = lambda s: datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))
        dur = (f(times[-1])-f(times[0])).total_seconds()
        planned = dur < len(times)*1.2 or dist/max(dur, 1) > 40
    eles = [p[2] for p in pts if p[2] is not None]
    gap_km = sum(g[2] for g in gaps)/1000
    simp_fills = []
    for line in fills:
        idx = dp_simplify(line, 3.0); simp_fills.append([[round(line[i][0], 5), round(line[i][1], 5)] for i in idx])
    routes.append(dict(id=rid, name=name, km=round(dist/1000, 1), asc=round(asc), desc=round(desc), emin=round(min(eles)), emax=round(max(eles)),
                       planned=planned, gapKm=round(gap_km, 1), nGaps=len(gaps), fillKm=round(fill_m/1000, 1), nFills=len(fills), fills=simp_fills, parts=simp_parts, gaps=[[g[0], g[1]] for g in gaps],
                       prof=[[p[0], round(p[1]) if p[1] is not None else None] for p in prof[::max(1, len(prof)//240)]]))
    print(rid, round(dist/1000, 1), 'km', 'parts', len(parts), 'pts', len(pts), '->', sum(len(p) for p in simp_parts), 'gapKm', round(gap_km, 1), 'completed km', round(fill_m/1000, 1), 'in', len(fills), 'planned', planned)
json.dump(routes, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('bytes', os.path.getsize(OUT))
