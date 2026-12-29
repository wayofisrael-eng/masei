#!/usr/bin/env python3
"""Water points without a name (taps, cisterns, wells) that stand in the open. In towns they are drinking taps of parks, tanks and the like: the map does not show them (Idan, 29.12.2026).
usage: python3 tools/openwater.py build/il web/app      -> web/app/openwater.json. Run after build_map.py"""
import sys, json, collections
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from shapely.ops import transform
from pyproj import Transformer
IL, A = sys.argv[1:3]; T = Transformer.from_crs(4326, 2039, always_xy=True).transform
B = [transform(T, shape(json.loads(l)['geometry'])).buffer(350) for l in open(IL + '/landcover.geojsonl') if '"built"' in l[:80]]; tree = STRtree(B)
TOWN = [(Point(T(*f['geometry']['coordinates'])), {'city': 3500, 'town': 1800, 'village': 700}[f['properties']['kind']]) for f in map(json.loads, open(IL + '/places.geojsonl')) if f['properties'].get('kind') in ('city', 'town', 'village')]; tt = STRtree([p for p, _ in TOWN])
out, c = [], collections.Counter()
for f in map(json.loads, open(IL + '/pois.geojsonl')):
    p = f['properties']
    if p.get('kind') not in ('water', 'well') or p.get('name'): continue
    q = Point(T(*f['geometry']['coordinates'])); town = any(B[i].contains(q) for i in tree.query(q)) or any(TOWN[i][0].distance(q) < TOWN[i][1] for i in tt.query(q.buffer(3500)))
    c[p['kind'], 'town' if town else 'open'] += 1
    if not town: out.append({'type': 'Feature', 'properties': p, 'geometry': {'type': 'Point', 'coordinates': [round(x, 5) for x in f['geometry']['coordinates']]}})
json.dump({'type': 'FeatureCollection', 'features': out}, open(A + '/openwater.json', 'w'), separators=(',', ':')); print(dict(c), len(out))
