#!/usr/bin/env python3
"""The boundaries of reserves and national parks as the Nature and Parks Authority publishes them (detailed plans, file of 11.1.2026), beside the map's other layers.
usage: python3 tools/parks.py data/parks/L1.shp build/il/zones.osm.ndjson build/site_map build/il/zones.ndjson web/app/search.json web/app/routes.json
 - parks-260111.pmtiles: layer "rtg" = the Authority's shapes, as given (names, kind, status); layer "osm" = reserves of the open map that the Authority's file does not hold (West Bank, sea, others)
 - zones.ndjson : what terrain.py gives to the phone. 'res' = declared (and the open map's own); 'rsa' = approved in a plan, not declared yet
Shapes are not edited: coordinates are turned from the Israeli grid to longitude and latitude, and drawn on the tile grid (about a metre at close zoom, coarser when zoomed out)."""
import sys, json, subprocess, os, collections, warnings
import geopandas as gpd, shapely
from shapely.geometry import shape, LineString, mapping
warnings.filterwarnings('ignore'); SHP, OSM, MAPDIR, ZOUT, SEARCH, ROUTES = sys.argv[1:7]
g = gpd.read_file(SHP, encoding='utf-8'); ST = {'מוכרז': 1, 'מוכרז יו"ש עם צו אלוף': 1, 'מאושר': 2, 'מאושר יו"ש': 2, 'מופקד': 3, 'מופקד יו"ש': 3, 'החלטה להפקדה': 3}
g['st'] = g.STATUS_DES.map(ST); print('left out:', int(g.st.isna().sum())); g = g[g.st.notna()].copy(); g['st'] = g.st.astype(int)
g['n'] = [str(a if isinstance(a, str) and a.strip() else b).strip().strip("'").strip() for a, b in zip(g.PARK_HEB_1, g.PARK_HEB_N)]; g['t'] = (g.PARK_TYPE_ == 'גן').map({True: 'park', False: 'reserve'})
itm = g.geometry.make_valid(); g = g.to_crs(4326); kinds = lambda q: q if q.geom_type.endswith('Polygon') else shapely.union_all([x for x in getattr(q, 'geoms', []) if x.geom_type.endswith('Polygon')])
itm = itm.map(kinds); wgs = g.geometry.make_valid().map(kinds); off = itm[g.st < 3].union_all(); offdec = itm[g.st == 1].union_all()
rows = [json.loads(l) for l in open(OSM, encoding='utf-8')]; res = [r for r in rows if r['t'] == 'res']; rest = [r for r in rows if r['t'] != 'res']
o = gpd.GeoSeries([shape(r['g']) for r in res], crs=4326).to_crs(2039).make_valid(); keep = [i for i, q in enumerate(o) if q.area and q.intersection(off).area / q.area < 0.5]
print('official', len(g), collections.Counter(g.st), '| of the open map kept', len(keep), 'of', len(res), '|', [res[i].get('name') for i in sorted(keep, key=lambda i: -o.iloc[i].area)[:12]])
tmp = '/tmp/parks'; os.makedirs(tmp, exist_ok=True)
def put(path, it):
    with open(path, 'w', encoding='utf-8') as f:
        for q, p in it: f.write(json.dumps({'type': 'Feature', 'properties': p, 'geometry': mapping(q)}, ensure_ascii=False) + '\n')
put(tmp + '/rtg.geojsonl', ((q, {'n': n, 't': t, 's': s}) for q, n, t, s in zip(wgs, g.n, g.t, g.st))); put(tmp + '/osm.geojsonl', ((shape(res[i]['g']), {'n': res[i].get('name') or '', 't': 'reserve', 's': 0}) for i in keep))
out = os.path.join(MAPDIR, 'parks-260111.pmtiles')
subprocess.run(['tippecanoe', '-q', '--force', '-o', out, '-Z5', '-z13', '--no-tile-size-limit', '--no-feature-limit', '--no-tiny-polygon-reduction', '--detect-shared-borders', '--simplify-only-low-zooms', '-L', 'rtg:' + tmp + '/rtg.geojsonl', '-L', 'osm:' + tmp + '/osm.geojsonl'], check=True)
man = json.load(open(MAPDIR + '/manifest.json')); man['sources'] = [s for s in man['sources'] if s['id'] != 'parks'] + [{'id': 'parks', 'kind': 'parks', 'url': 'map/parks-260111.pmtiles', 'minzoom': 5, 'maxzoom': 13, 'bounds': [33.0, 28.61346, 35.994247, 33.57801], 'bytes': os.path.getsize(out)}]; json.dump(man, open(MAPDIR + '/manifest.json', 'w'), separators=(',', ':')); print('parks-260111.pmtiles', round(os.path.getsize(out) / 1e6, 2), 'MB')
with open(ZOUT, 'w', encoding='utf-8') as f:
    for r in rest + [res[i] for i in keep]: f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
    for q, n, t, s in zip(wgs, g.n, g.t, g.st): f.write(json.dumps({'t': {1: 'res', 2: 'rsa', 3: 'rsd'}[s], 'kind': t, 'name': n, 'g': mapping(q)}, ensure_ascii=False, separators=(',', ':')) + '\n')
S = json.load(open(SEARCH, encoding='utf-8')); k = S['k'].index('reserve'); norm = lambda x: ''.join(c for c in x.replace('שמורת טבע', '').replace('שמורת', '').replace('גן לאומי', '').replace('הרחבה', '') if c.isalpha()); have = {norm(e[0]) for e in S['e'] if e[1] == k}; add = {}
for q, qi, n, t, s in zip(wgs, itm, g.n, g.t, g.st):
    if s == 3: continue                              # a plan that was only deposited is drawn, and is not a place to look for
    if norm(n) and norm(n) not in have and qi.area > 2e4 and (norm(n) not in add or add[norm(n)][1] < qi.area): c = q.representative_point(); add[norm(n)] = ([n if n.startswith(('גן', 'שמור')) else ('גן לאומי ' if t == 'park' else 'שמורת ') + n, k, round(c.x, 5), round(c.y, 5), round(qi.area / 1e6, 1)], qi.area)
S['e'] += [v[0] for v in add.values()]; json.dump(S, open(SEARCH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('new names in the search', len(add))
R = json.load(open(ROUTES, encoding='utf-8')); keptu = o.iloc[keep].union_all(); decl = shapely.union_all([offdec, keptu]); appr = itm[g.st == 2].union_all().difference(decl); km = lambda ln, u: round(ln.intersection(u).length / 1000, 1)
for r in R:
    ln = gpd.GeoSeries([LineString([q[:2] for q in p]) for p in r['parts'] if len(p) > 1], crs=4326).to_crs(2039).union_all(); was = r['zones']['res']; c = collections.Counter()
    for q, n in list(zip(itm[g.st == 1], g.n[g.st == 1])) + [(o.iloc[i], res[i].get('name')) for i in keep]:
        if n and q.intersects(ln): c[n] += ln.intersection(q).length / 1000
    a = collections.Counter()
    for q, n in zip(itm[g.st == 2], g.n[g.st == 2]):
        if q.intersects(ln): a[n] += ln.intersection(q).length / 1000
    r['zones'].update(res=km(ln, decl), resNames=[[n, round(v, 1)] for n, v in c.most_common(4) if v >= .05], rsa=km(ln, appr), rsaNames=[[n, round(v, 1)] for n, v in a.most_common(3) if v >= .05]); print(' ', r['id'], was, '->', r['zones']['res'], 'approved', r['zones']['rsa'])
json.dump(R, open(ROUTES, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
