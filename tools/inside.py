# The area the map serves, as one polygon: used to keep places that lie across a border off the heritage layer.
# Built from the administrative boundaries in the OpenStreetMap extract itself (ODbL), nothing drawn by hand.
# usage: python3 tools/inside.py EXTRACT.osm.pbf OUT.geojson
import sys, json, osmium, shapely, shapely.wkb
from shapely.ops import unary_union
SRC, OUT = sys.argv[1:3]
wkb = osmium.geom.WKBFactory()
flt = osmium.filter.TagFilter(('boundary', 'administrative'))
found = []
for o in osmium.FileProcessor(SRC).with_areas(flt).with_filter(flt):
    if not o.is_area(): continue
    t = o.tags
    lvl = t.get('admin_level', '')
    if lvl not in ('2', '3', '4'): continue
    try: g = shapely.wkb.loads(wkb.create_multipolygon(o), hex=True)
    except Exception as e:
        print('could not assemble:', lvl, t.get('name:en') or t.get('name'), type(e).__name__); continue
    found.append((lvl, t.get('name:en') or '', t.get('name') or '', o.orig_id(), g))
for lvl, en, nm, oid, g in sorted(found, key=lambda x: (x[0], -x[4].area)):
    b = g.bounds
    print(lvl, oid, repr(en), repr(nm), 'area(deg2)=%.3f' % g.area, 'bbox=%.2f,%.2f,%.2f,%.2f' % b, 'valid' if g.is_valid else 'INVALID')
import pickle
pickle.dump([(l, e, n, i, g.wkb) for l, e, n, i, g in found], open(OUT + '.all.pickle', 'wb'))
