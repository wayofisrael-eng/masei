#!/usr/bin/env python3
"""What the app needs to judge a route on the device itself, without the network: one compact file.
usage: python3 -I tools/terrain.py build/il web/app/terrain.json
 - zones : military areas, reserves and Areas A/B, as simplified rings
 - tracks: dirt roads that the map grades 1-5 (or tags 4wd_only), with the grade and the name
 - fords, gates: points
Coordinates are integers (degrees * 1e5), delta-encoded inside each ring or line.
"""
import json, sys, collections
from shapely.geometry import shape, LineString
from shapely.ops import transform as shp_transform
from pyproj import Transformer

SRC, OUT = sys.argv[1], sys.argv[2]
FWD = Transformer.from_crs(4326, 2039, always_xy=True)
BACK = Transformer.from_crs(2039, 4326, always_xy=True)
ZONE_TOL, TRACK_TOL, MIN_AREA = 8.0, 3.0, 2500.0          # metres, metres, square metres

def enc(coords):
    """[(lon, lat), ...] -> [x0, y0, dx1, dy1, ...] as integers of 1e-5 degree"""
    out, px, py = [], 0, 0
    for lon, lat in coords:
        x, y = round(lon * 1e5), round(lat * 1e5)
        if out and x == px and y == py: continue
        out += [x - px, y - py]; px, py = x, y
    return out

def polys_of(g):
    """a (multi)polygon in ITM -> one list of rings per polygon (outer first, then its holes), in lon/lat, closing point dropped.
    Each polygon is a row of its own: the app tests a point with the even-odd rule, which is right inside one polygon and wrong across two that overlap."""
    polys = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g] if g.geom_type == 'Polygon' else []
    out = []
    for p in polys:
        if p.area < MIN_AREA: continue
        rs = []
        for ring in [p.exterior] + [i for i in p.interiors if abs(LineString(i.coords).length) > 150]:
            cs = [BACK.transform(x, y) for x, y in ring.coords][:-1]
            if len(cs) >= 3: rs.append(enc(cs))
        if rs: out.append(rs)
    return out

zones, stat = [], collections.Counter()
for line in open(f'{SRC}/zones.ndjson', encoding='utf-8'):
    z = json.loads(line)
    try:
        g = shp_transform(FWD.transform, shape(z['g']))
        if not g.is_valid: g = g.buffer(0)
        g = g.simplify(ZONE_TOL, preserve_topology=True)
        if not g.is_valid: g = g.buffer(0)
    except Exception:
        stat['zone skipped'] += 1; continue
    ps = polys_of(g)
    if not ps: stat['zone too small'] += 1; continue
    for rs in ps:
        row = {'t': z['t'], 'p': rs}
        if z.get('name'): row['n'] = z['name']
        zones.append(row); stat['zone ' + z['t']] += 1; stat['zone vertices'] += sum(len(r) for r in rs) // 2

names, name_ix, tracks, km = [], {}, [], collections.Counter()
for line in open(f'{SRC}/roads.geojsonl', encoding='utf-8'):
    f = json.loads(line); p = f['properties']
    if p.get('kind') != 'track': continue
    g = p.get('g') or 0
    if p.get('fwd') and g < 4: g = 4                         # "4wd_only" with no grade reads as grade 4
    if g < 1: continue
    geo = f['geometry']
    for cs in ([geo['coordinates']] if geo['type'] == 'LineString' else geo['coordinates']):
        if len(cs) < 2: continue
        ln = LineString([FWD.transform(x, y) for x, y in cs])
        km[g] += ln.length / 1000
        s = ln.simplify(TRACK_TOL, preserve_topology=False)
        e = enc([BACK.transform(x, y) for x, y in s.coords])
        if len(e) < 4: continue
        n = p.get('name') or ''
        if n and n not in name_ix: name_ix[n] = len(names); names.append(n)
        tracks.append([g, name_ix[n] if n else -1, e]); stat['track vertices'] += len(e) // 2

def points(kind):
    pts = []
    for line in open(f'{SRC}/pois.geojsonl', encoding='utf-8'):
        f = json.loads(line)
        if f['properties'].get('kind') == kind: pts.append(tuple(f['geometry']['coordinates'][:2]))
    pts.sort()
    return enc(pts)

built = json.load(open(f'{SRC}/stats.json', encoding='utf-8')).get('built', '') if True else ''
doc = {'v': 1, 'built': built, 'zones': zones, 'names': names, 'tracks': tracks, 'fords': points('ford'), 'gates': points('gate')}
raw = json.dumps(doc, ensure_ascii=False, separators=(',', ':'))
open(OUT, 'w', encoding='utf-8').write(raw)
import gzip
print('terrain', OUT, f'{len(raw.encode()) / 1e6:.2f} MB, gzip {len(gzip.compress(raw.encode())) / 1e6:.2f} MB')
print(' ', dict(stat)); print('  graded km', {k: round(v) for k, v in sorted(km.items())}, '| tracks', len(tracks), '| names', len(names), '| fords', len(doc['fords']) // 2, '| gates', len(doc['gates']) // 2)
