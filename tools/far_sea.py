# Sea and land beyond the map's own data, so the map has no straight edges where its OpenStreetMap extract ends.
# Natural Earth 1:10m land (public domain, via the world-atlas package) outside a "home" area; inside it the OpenStreetMap coastline rules.
# usage: python3 -I tools/far_sea.py build/far/land10m.geojson build/il/sea.geojsonl web/app/far.json
import sys, json
from shapely.geometry import shape, box, Polygon, mapping
from shapely.ops import unary_union
land_f, sea_f, out_f = sys.argv[1:4]
R = box(29.5, 26.5, 40.5, 36.5)                                   # wider than the app's maxBounds
g = json.load(open(land_f)); feats = g['features'] if g['type'] == 'FeatureCollection' else [g]
land = unary_union([shape(f['geometry']).buffer(0) for f in feats]).intersection(R)
osm = [shape(json.loads(l)['geometry']) for l in open(sea_f, encoding='utf-8')]
med = max(osm, key=lambda p: p.bounds[3]); gulf = min(osm, key=lambda p: p.bounds[1])
mw, ms, me, mn = med.bounds
home_med = box(mw, ms, 35.6, mn)                                   # the box the OpenStreetMap sea polygon was closed in
# the gulf polygon was closed with two vertical lines down to its lowest latitude: its true part is north of the chord between the coast's two ends
ring = list(gulf.exterior.coords); ylow = gulf.bounds[1]
ends = []
for i, (x, y) in enumerate(ring[:-1]):
    if abs(y - ylow) < 1e-9:
        for j in (i - 1, i + 1):
            q = ring[j % (len(ring) - 1)]
            if abs(q[1] - ylow) > 1e-9: ends.append(q)
ends.sort()
A, B = ends[0], ends[-1]                                           # west end and east end of the coast
top = gulf.bounds[3] + 0.2
home_gulf = Polygon([A, B, (B[0] + 0.2, B[1]), (B[0] + 0.2, top), (A[0] - 0.2, top), (A[0] - 0.2, A[1])]).buffer(0)
sea = R.difference(land).difference(home_med).difference(home_gulf)
strip = box(gulf.bounds[0] - 0.01, ylow - 0.01, gulf.bounds[2] + 0.01, gulf.bounds[3])
cover = land.intersection(strip).difference(home_gulf)             # land that hides the wrong lower part of the gulf polygon
def out(geom, tol):
    geom = geom.simplify(tol, preserve_topology=True)
    polys = [p for p in (geom.geoms if hasattr(geom, 'geoms') else [geom]) if p.geom_type == 'Polygon' and p.area > 1e-7]
    return [[[[round(x, 4), round(y, 4)] for x, y in r.coords] for r in [p.exterior] + list(p.interiors)] for p in polys]
fc = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {"k": "sea"}, "geometry": {"type": "MultiPolygon", "coordinates": out(sea, 0.0006)}},
    {"type": "Feature", "properties": {"k": "land"}, "geometry": {"type": "MultiPolygon", "coordinates": out(cover, 0.0003)}}]}
json.dump(fc, open(out_f, 'w'), separators=(',', ':'))
print('med box', [round(v, 4) for v in home_med.bounds], '| gulf ends', [round(v, 4) for v in A], [round(v, 4) for v in B], '| sea polys', len(fc['features'][0]['geometry']['coordinates']), 'cover polys', len(fc['features'][1]['geometry']['coordinates']), '| bytes', len(json.dumps(fc, separators=(',', ':'))))
