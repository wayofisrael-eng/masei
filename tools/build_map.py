#!/usr/bin/env python3
"""Masei map build, step 1: OSM PBF -> GeoJSONSeq layers (one file per layer) + stats.
Usage: python3 -I build_map.py <israel-and-palestine.osm.pbf> <outdir>
Schema "masei-1": sea, water, landcover, protected, military, roads, waterways, lines, bounds, pois, places, area_labels
"""
import sys, os, json, math, re, time
import osmium
from shapely.geometry import shape, LineString, Polygon, MultiPolygon
from shapely.ops import linemerge, polylabel

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.0f}s]", *a, flush=True)

# ---------- names ----------
HEB = re.compile(r'[\u05d0-\u05ea]')
BAD = re.compile(r'[^\u0020-\u007e\u00a0-\u00ff\u0590-\u05ff\u2010-\u2027]')
def clean(s):
    if not s: return None
    s = s.replace('\u05f4', '"').replace('\u05f3', "'").strip()
    t = BAD.sub('', s).strip()
    if not t or len(t) < len(s) * 0.7: return None
    return t[:60]
def pick_name(tags):
    n = tags.get('name:he')
    if n: return clean(n)
    n = tags.get('name')
    if n and (HEB.search(n) or not BAD.search(n)): return clean(n)
    return clean(tags.get('name:en'))

def km_len(coords):
    d = 0.0
    for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
        k = math.cos(math.radians((y1 + y2) / 2))
        d += math.hypot((x2 - x1) * k, (y2 - y1)) * 111.32
    return d
def ring_km2(ring):
    a = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]): a += x1 * y2 - x2 * y1
    lat = sum(p[1] for p in ring) / len(ring)
    return abs(a) / 2 * 111.32 * 111.32 * math.cos(math.radians(lat))
def mp_km2(geom):
    return sum(ring_km2(poly[0]) for poly in geom['coordinates'])

class Sink:
    def __init__(self, name):
        self.f = open(os.path.join(OUT, name + '.geojsonl'), 'w', encoding='utf-8'); self.n = 0
    def put(self, geom, props, minzoom):
        props = {k: v for k, v in props.items() if v is not None}
        self.f.write(json.dumps({"type": "Feature", "properties": props, "geometry": geom,
                                 "tippecanoe": {"minzoom": minzoom}}, ensure_ascii=False, separators=(',', ':')) + "\n")
        self.n += 1
S = {n: Sink(n) for n in ["sea", "water", "landcover", "protected", "military", "roads", "waterways", "lines", "bounds", "pois", "places", "area_labels", "oslo"]}
ZONES = open(os.path.join(OUT, 'zones.ndjson'), 'w', encoding='utf-8')   # named polygons for route checks; not a map layer
NAMES = open(os.path.join(OUT, 'names.ndjson'), 'w', encoding='utf-8')   # more names for the search index; not a map layer
def put_name(kind, name, lon, lat, x=None):
    NAMES.write(json.dumps({'k': kind, 'n': name, 'p': [round(lon, 5), round(lat, 5)], 'x': x}, ensure_ascii=False, separators=(',', ':')) + '\n')
NATN = {'valley': 'land', 'ridge': 'land', 'cliff': 'land', 'gorge': 'land', 'plateau': 'land', 'hill': 'land', 'mountain_range': 'land', 'desert': 'land', 'rock': 'land',
        'arch': 'land', 'sand': 'land', 'dune': 'land', 'wetland': 'land', 'bay': 'land', 'cape': 'land', 'beach': 'beach', 'wood': 'forest'}
def extra_kind(tags, name):
    if not name: return None
    k = NATN.get(tags.get('natural'))
    if tags.get('landuse') == 'forest': k = 'forest'
    if not k and tags.get('tourism') == 'attraction': k = 'site'
    if not k and not any(x in tags for x in ('highway', 'amenity', 'railway', 'public_transport', 'place', 'shop')):
        if name.startswith('יער '): k = 'forest'
        elif name.startswith('חוף '): k = 'beach'
    return k
STATS = {"track_km": {}, "fwd_km": 0.0, "marked_km": {}, "path_km": 0.0, "paved_km": 0.0, "pois": {}, "places": {}, "protected": 0, "military": 0, "rel_bounds": {}}

# ---------- pass 1: relations ----------
COLORS = {"red", "blue", "green", "black", "orange", "purple", "yellow", "white", "brown"}
way_mk = {}        # way id -> set(colors)
way_bound = {}     # way id -> min admin level
rel_named, way_rel, rel_acc, rel_ways, rel_kids = {}, {}, {}, {}, {}   # named route relations: id -> (name, kind); way id -> [relation ids]; id -> running centre
oslo = []
green_ways = set()   # the 1949 armistice line around Judea and Samaria: kept out of the borders layer
for r in osmium.FileProcessor(SRC, osmium.osm.RELATION):
    t = r.tags
    typ = t.get('type')
    if 'Line of Control Between Israel and West Bank' in (t.get('name:en') or t.get('name') or ''):
        green_ways.update(m.ref for m in r.members if m.type == 'w')
    if typ == 'route' and t.get('route') in ('hiking', 'foot', 'mtb', 'bicycle', 'horse', '4wd', 'offroad', 'road'):
        col = None
        sym = t.get('osmc:symbol')
        if sym: col = sym.split(':')[0].strip().lower()
        if col not in COLORS:
            c2 = (t.get('colour') or t.get('color') or '').lower()
            col = c2 if c2 in COLORS else None
        rname = pick_name(t)
        if rname: rel_named[r.id] = (rname, {'hiking': 'trail', 'foot': 'trail', 'mtb': 'bike', 'bicycle': 'bike'}.get(t.get('route'), 'track'))
        rel_ways[r.id] = [m.ref for m in r.members if m.type == 'w']; rel_kids[r.id] = [m.ref for m in r.members if m.type == 'r']
        if t.get('route') in ('hiking', 'foot') and col:
            for m in r.members:
                if m.type == 'w': way_mk.setdefault(m.ref, set()).add(col)
    elif typ in ('boundary', 'multipolygon') and t.get('boundary') in ('administrative', 'political', 'disputed'):
        lvl = t.get('admin_level', '')
        key = t.get('boundary') + ':' + lvl
        STATS["rel_bounds"][key] = STATS["rel_bounds"].get(key, 0) + 1
        nm = (t.get('name:en') or t.get('name') or '')
        if re.search(r'\bArea [ABC]\b|שטח [ABC]|Oslo', nm): oslo.append((r.id, nm, key))
        if t.get('boundary') == 'administrative' and lvl == '2':
            for m in r.members:
                if m.type == 'w': way_bound[m.ref] = 2
for rid in rel_named:                      # a long trail is often a relation of section relations: walk down to the ways
    seen_r, stack = set(), [rid]
    while stack:
        x = stack.pop()
        if x in seen_r: continue
        seen_r.add(x)
        for w in rel_ways.get(x, ()): way_rel.setdefault(w, []).append(rid)
        stack.extend(rel_kids.get(x, ()))
log("relations: marked ways", len(way_mk), "boundary ways", len(way_bound), "oslo-like", oslo[:8])
STATS["oslo_like"] = oslo[:20]

# ---------- pass 2 ----------
KEYS = ['highway', 'waterway', 'natural', 'landuse', 'leisure', 'boundary', 'military', 'place', 'tourism', 'amenity',
        'historic', 'barrier', 'ford', 'man_made', 'power', 'railway', 'mountain_pass', 'water']
fab = osmium.geom.GeoJSONFactory()
ROAD = {'motorway': ('motorway', 5), 'motorway_link': ('motorway', 9), 'trunk': ('trunk', 6), 'trunk_link': ('trunk', 10),
        'primary': ('primary', 7), 'primary_link': ('primary', 10), 'secondary': ('secondary', 8), 'secondary_link': ('secondary', 11),
        'tertiary': ('tertiary', 10), 'tertiary_link': ('tertiary', 12), 'unclassified': ('minor', 11),
        'residential': ('street', 13), 'living_street': ('street', 13), 'pedestrian': ('street', 14), 'service': ('service', 14),
        'track': ('track', 12), 'path': ('path', 13), 'footway': ('path', 14), 'bridleway': ('path', 13), 'cycleway': ('path', 14), 'steps': ('path', 14)}
PAVED = {'asphalt', 'paved', 'concrete', 'concrete:plates', 'concrete:lanes', 'paving_stones', 'sett', 'cobblestone'}
UNPAVED = {'unpaved', 'gravel', 'dirt', 'ground', 'sand', 'compacted', 'fine_gravel', 'earth', 'mud', 'rock', 'pebblestone', 'grass'}
MKPRI = ['red', 'blue', 'green', 'black', 'orange', 'purple', 'yellow', 'brown', 'white']
LAND = {('natural', 'wood'): 'wood', ('landuse', 'forest'): 'wood', ('landuse', 'farmland'): 'farm', ('landuse', 'orchard'): 'farm',
        ('landuse', 'vineyard'): 'farm', ('landuse', 'greenhouse_horticulture'): 'farm', ('landuse', 'plant_nursery'): 'farm',
        ('landuse', 'residential'): 'built', ('landuse', 'commercial'): 'built', ('landuse', 'industrial'): 'built', ('landuse', 'retail'): 'built',
        ('natural', 'sand'): 'sand', ('natural', 'beach'): 'sand', ('natural', 'dune'): 'sand', ('natural', 'bare_rock'): 'rock',
        ('natural', 'scree'): 'rock', ('landuse', 'quarry'): 'quarry', ('leisure', 'park'): 'park', ('landuse', 'salt_pond'): 'salt'}
POI = {('natural', 'spring'): ('spring', 11), ('natural', 'peak'): ('peak', 11), ('natural', 'cave_entrance'): ('cave', 12),
       ('natural', 'saddle'): ('pass', 12), ('tourism', 'viewpoint'): ('view', 12), ('tourism', 'camp_site'): ('camp', 10),
       ('tourism', 'caravan_site'): ('camp', 11), ('tourism', 'picnic_site'): ('picnic', 13), ('tourism', 'wilderness_hut'): ('hut', 12),
       ('amenity', 'fuel'): ('fuel', 11), ('amenity', 'drinking_water'): ('water', 13), ('man_made', 'water_well'): ('well', 12),
       ('man_made', 'cistern'): ('well', 12), ('historic', 'archaeological_site'): ('ruins', 12), ('historic', 'ruins'): ('ruins', 13),
       ('historic', 'fort'): ('fort', 11), ('historic', 'castle'): ('fort', 11), ('historic', 'memorial'): ('memorial', 13),
       ('historic', 'monument'): ('memorial', 13), ('historic', 'tomb'): ('tomb', 13), ('waterway', 'waterfall'): ('waterfall', 12),
       ('amenity', 'hospital'): ('hospital', 10), ('barrier', 'gate'): ('gate', 14), ('barrier', 'lift_gate'): ('gate', 14),
       ('barrier', 'swing_gate'): ('gate', 14), ('barrier', 'chain'): ('gate', 14), ('barrier', 'block'): ('gate', 14),
       ('barrier', 'cattle_grid'): ('gate', 14)}
PLACE = {'city': 5, 'town': 7, 'village': 9, 'hamlet': 11, 'region': 7, 'locality': 12, 'isolated_dwelling': 13, 'farm': 13}
coast = []

def poi_of(tags):
    for (k, v), (kind, mz) in POI.items():
        if tags.get(k) == v: return kind, mz
    if tags.get('mountain_pass') == 'yes': return 'pass', 11
    if tags.get('ford') in ('yes', 'stepping_stones'): return 'ford', 13
    return None, None
def put_poi(lon, lat, tags):
    kind, mz = poi_of(tags)
    if not kind: return
    name = pick_name(tags)
    if kind in ('ruins', 'memorial', 'tomb', 'cave', 'well', 'view', 'picnic') and not name: mz = 14
    if kind == 'peak' and not name: return
    ele = None
    e = tags.get('ele')
    if e:
        try: ele = int(round(float(e.replace('m', '').strip())))
        except ValueError: pass
    S['pois'].put({"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]}, {"kind": kind, "name": name, "ele": ele}, mz)
    STATS["pois"][kind] = STATS["pois"].get(kind, 0) + 1

fp = osmium.FileProcessor(SRC).with_locations().with_areas().with_filter(osmium.filter.KeyFilter(*KEYS))
n_obj = 0
for o in fp:
    n_obj += 1
    if n_obj % 500000 == 0: log("objects", n_obj)
    tags = o.tags
    if o.is_node():
        if not o.location.valid(): continue
        lon, lat = o.location.lon, o.location.lat
        pl = tags.get('place')
        if pl in PLACE:
            name = pick_name(tags)
            if name:
                pop = None
                try: pop = int(tags.get('population', '').replace(',', '')) if tags.get('population') else None
                except ValueError: pop = None
                S['places'].put({"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]}, {"kind": pl, "name": name, "pop": pop}, PLACE[pl])
                STATS["places"][pl] = STATS["places"].get(pl, 0) + 1
        put_poi(lon, lat, tags)
        nm = pick_name(tags); ek = extra_kind(tags, nm)
        if ek:
            put_name(ek, nm, lon, lat)
            if ek in ('forest', 'land', 'beach'): S['area_labels'].put({"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]}, {"kind": ek, "name": nm}, 12)
        continue
    if o.is_way():
        try:
            coords = [[round(n.lon, 6), round(n.lat, 6)] for n in o.nodes if n.location.valid()]
        except Exception:
            continue
        if len(coords) < 2: continue
        geom = {"type": "LineString", "coordinates": coords}
        for rid in way_rel.get(o.id, ()):
            mid = coords[len(coords) // 2]; a = rel_acc.setdefault(rid, [0.0, 0.0, 0, 180.0, 90.0, -180.0, -90.0, []])
            a[0] += mid[0]; a[1] += mid[1]; a[2] += 1
            for q in (coords[0], mid, coords[-1]): a[3] = min(a[3], q[0]); a[4] = min(a[4], q[1]); a[5] = max(a[5], q[0]); a[6] = max(a[6], q[1])
            if len(a[7]) < 600: a[7].append(mid)
        if coords[0] != coords[-1] and tags.get('natural') in NATN:        # a ridge, valley or cliff drawn as a line
            nm = pick_name(tags); ek = extra_kind(tags, nm)
            if ek:
                put_name(ek, nm, coords[len(coords) // 2][0], coords[len(coords) // 2][1], round(km_len(coords), 1))
                S['area_labels'].put({"type": "Point", "coordinates": coords[len(coords) // 2]}, {"kind": ek, "name": nm}, 10 if km_len(coords) >= 15 else 11 if km_len(coords) >= 5 else 12)
        hw = tags.get('highway')
        if hw in ROAD and tags.get('area') != 'yes':
            kind, mz = ROAD[hw]
            if kind == 'service' and tags.get('service') in ('parking_aisle', 'driveway', 'drive-through'): continue
            L = km_len(coords)
            p = {"kind": kind}
            mks = way_mk.get(o.id)
            if mks:
                ordered = [c for c in MKPRI if c in mks]
                p["mk"] = ordered[0]
                if len(ordered) > 1: p["mk2"] = ordered[1]
                for c in ordered[:1]: STATS["marked_km"][c] = STATS["marked_km"].get(c, 0) + L
            if kind == 'track':
                g = tags.get('tracktype', '')
                gi = int(g[-1]) if g.startswith('grade') and g[-1].isdigit() else 0
                p["g"] = gi
                STATS["track_km"][gi] = STATS["track_km"].get(gi, 0) + L
                if gi in (1, 2): mz = 11
            fw = tags.get('4wd_only')
            if fw in ('yes', 'recommended'):
                p["fwd"] = 1; STATS["fwd_km"] += L
                mz = min(mz, 10)
            if mks: mz = min(mz, 10 if kind == 'track' else 12)
            if kind == 'path': STATS["path_km"] += L
            sf = tags.get('surface')
            if sf in PAVED: p["paved"] = 1
            elif sf in UNPAVED: p["paved"] = 0
            if kind not in ('track', 'path') : STATS["paved_km"] += L
            acc = tags.get('access'); mv = tags.get('motor_vehicle')
            if acc == 'military': p["acc"] = 'mil'
            elif acc in ('no', 'private') or mv in ('no', 'private'): p["acc"] = 'no'
            if tags.get('bridge') and tags.get('bridge') != 'no': p["br"] = 1
            if tags.get('tunnel') and tags.get('tunnel') != 'no': p["tn"] = 1
            if tags.get('ford') in ('yes',): p["ford"] = 1
            if kind not in ('street', 'service'):
                p["name"] = pick_name(tags)
                ref = tags.get('ref')
                if ref and kind in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary'): p["ref"] = ref[:6]
            S['roads'].put(geom, p, mz)
        ww = tags.get('waterway')
        if ww in ('river', 'stream', 'wadi', 'canal', 'drain'):
            name = pick_name(tags)
            kind = 'river' if ww == 'river' else ('canal' if ww in ('canal', 'drain') else 'stream')
            inter = 1 if (tags.get('intermittent') == 'yes' or ww == 'wadi' or tags.get('seasonal') == 'yes') else 0
            mz = 8 if kind == 'river' else (11 if name else 13)
            if kind == 'canal': mz = 12
            S['waterways'].put(geom, {"kind": kind, "i": inter, "name": name}, mz)
        nat = tags.get('natural')
        if nat == 'coastline': coast.append(coords)
        if nat == 'cliff': S['lines'].put(geom, {"kind": "cliff"}, 12)
        if tags.get('power') == 'line': S['lines'].put(geom, {"kind": "power"}, 12)
        rw = tags.get('railway')
        if rw == 'rail' and not tags.get('service'): S['lines'].put(geom, {"kind": "rail", "tn": 1 if tags.get('tunnel') == 'yes' else None}, 8)
        if o.id in way_bound and o.id not in green_ways and tags.get('maritime') != 'yes': S['bounds'].put(geom, {"lvl": 2}, 4)
        continue
    if o.is_area():
        try:
            geom = json.loads(fab.create_multipolygon(o))
        except Exception:
            continue
        a = mp_km2(geom)
        name = None
        nm = pick_name(tags); ek = extra_kind(tags, nm)
        if ek:
            try:
                g0 = shape(geom); big0 = max(g0.geoms, key=lambda q: q.area) if g0.geom_type == 'MultiPolygon' else g0
                if not big0.is_valid: big0 = big0.buffer(0)
                if big0.geom_type == 'MultiPolygon': big0 = max(big0.geoms, key=lambda q: q.area)
                pt0 = polylabel(big0, tolerance=0.002) if a >= 0.05 else big0.representative_point()
                put_name(ek, nm, pt0.x, pt0.y, round(a, 2))
                if ek in ('forest', 'land', 'beach') and not (tags.get('landuse') == 'military' or tags.get('military')):
                    S['area_labels'].put({"type": "Point", "coordinates": [round(pt0.x, 6), round(pt0.y, 6)]}, {"kind": ek, "name": nm, "km2": round(a, 1)},
                                         9 if a >= 30 else 10 if a >= 5 else 11 if a >= 1 else 12 if a >= 0.2 else 13)
            except Exception:
                pass
        if tags.get('boundary') == 'administrative' and tags.get('admin_level') == '6' and (tags.get('name:en') or tags.get('name')) in ('Area A', 'Area B'):
            S['oslo'].put(geom, {"kind": (tags.get('name:en') or tags.get('name'))[-1]}, 7)
            ZONES.write(json.dumps({'t': (tags.get('name:en') or tags.get('name'))[-1], 'kind': 'oslo', 'name': None, 'g': geom}, separators=(',', ':')) + '\n')
            continue
        lc = None
        for (k, v), kind in LAND.items():
            if tags.get(k) == v: lc = kind; break
        if lc:
            mz = 8 if a >= 2 else (10 if a >= 0.3 else 12)
            if lc in ('rock', 'quarry', 'park', 'salt'): mz = max(mz, 10)
            S['landcover'].put(geom, {"kind": lc}, mz)
        is_water = tags.get('natural') == 'water' or tags.get('landuse') in ('reservoir', 'basin') or tags.get('waterway') == 'riverbank'
        if is_water:
            name = pick_name(tags)
            mz = 5 if a >= 5 else (9 if a >= 0.2 else 12)
            S['water'].put(geom, {"i": 1 if tags.get('intermittent') == 'yes' else 0}, mz)
            lab_kind, lab_mz = 'water', (7 if a >= 20 else 10 if a >= 1 else 13)
        prot = tags.get('leisure') == 'nature_reserve' or tags.get('boundary') in ('protected_area', 'national_park')
        mil = tags.get('landuse') == 'military' or tags.get('military') in ('danger_area', 'training_area', 'range')
        if prot:
            name = pick_name(tags)
            kind = 'park' if tags.get('boundary') == 'national_park' else 'reserve'
            S['protected'].put(geom, {"kind": kind}, 8 if a >= 3 else 11)
            STATS["protected"] += 1
            lab_kind, lab_mz = 'reserve', (9 if a >= 30 else 11 if a >= 2 else 13)
        if mil:
            name = pick_name(tags)
            kind = 'fire' if tags.get('military') in ('danger_area', 'training_area', 'range') else 'base'
            S['military'].put(geom, {"kind": kind}, 8 if a >= 3 else 11)
            STATS["military"] += 1
            lab_kind, lab_mz = 'military', (9 if a >= 30 else 11 if a >= 2 else 13)
        if prot or mil:
            ZONES.write(json.dumps({'t': 'mil' if mil else 'res', 'kind': kind, 'name': None if mil else name, 'g': geom}, ensure_ascii=False, separators=(',', ':')) + '\n')
        if (is_water or prot) and not mil and name and a >= 0.05:
            try:
                g = shape(geom)
                big = max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
                if not big.is_valid: big = big.buffer(0)
                if big.geom_type == 'MultiPolygon': big = max(big.geoms, key=lambda q: q.area)
                pt = polylabel(big, tolerance=0.002)
                S['area_labels'].put({"type": "Point", "coordinates": [round(pt.x, 6), round(pt.y, 6)]},
                                     {"kind": lab_kind, "name": name, "km2": round(a, 1)}, lab_mz)
            except Exception:
                pass
        # area POIs -> centroid
        kind, _ = poi_of(tags)
        if kind:
            ring = geom['coordinates'][0][0]
            put_poi(sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring), tags)
log("pass2 done, objects", n_obj)

# ---------- sea from coastline ----------
try:
    merged = linemerge([LineString(c) for c in coast if len(c) > 1])
    lines = [g for g in (list(merged.geoms) if hasattr(merged, 'geoms') else [merged]) if g.geom_type == 'LineString' and not g.is_empty]
    lines.sort(key=lambda l: -l.length)
    for l in lines:
        cs = list(l.coords)
        if l.is_ring or l.length < 0.05: continue
        cy = sum(c[1] for c in cs) / len(cs); cx = sum(c[0] for c in cs) / len(cs)
        if cy > 31.0 and cx < 35.3:      # Mediterranean: close along the west
            xw = 33.0
            ring = cs + [(xw, cs[-1][1]), (xw, cs[0][1]), cs[0]]
        elif cy < 29.8:                   # Gulf of Eilat: close along the south
            ys = 28.8
            ring = cs + [(cs[-1][0], ys), (cs[0][0], ys), cs[0]]
        else: continue
        poly = Polygon(ring)
        if not poly.is_valid: poly = poly.buffer(0)
        gj = json.loads(json.dumps(poly.__geo_interface__))
        S['sea'].put(gj, {"kind": "sea"}, 0)
        log("sea polygon from coastline pts", len(cs), "center", round(cx, 2), round(cy, 2))
except Exception as e:
    log("sea failed", repr(e))

for rid, a in rel_acc.items():
    cx, cy = a[0] / a[2], a[1] / a[2]; best = min(a[7], key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
    ext = max(km_len([[a[3], a[4]], [a[5], a[4]]]), km_len([[a[3], a[4]], [a[3], a[6]]]))
    put_name(rel_named[rid][1], rel_named[rid][0], best[0], best[1], round(ext, 1))
NAMES.close()
for s in S.values(): s.f.close()
ZONES.close()
STATS["counts"] = {k: s.n for k, s in S.items()}
for k in ("track_km", "marked_km"): STATS[k] = {str(a): round(b) for a, b in STATS[k].items()}
for k in ("fwd_km", "path_km", "paved_km"): STATS[k] = round(STATS[k])
json.dump(STATS, open(os.path.join(OUT, "stats.json"), "w"), ensure_ascii=False, indent=1)
log("done", json.dumps(STATS["counts"]))
