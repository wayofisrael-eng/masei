#!/usr/bin/env python3
"""Places to sleep, to eat, to buy, a pharmacy, tyres and garages, from the open map; and the Ministry of Energy's list of petrol stations (data.gov.il), set beside the stations of the map.
usage: python3 tools/services.py OSM.pbf data/gov build/il/zones.ndjson web/app     -> web/app/services.json
{v, d, k: kinds, e: [[name, kind, lon, lat, sort, phone, site, hours, bits(1 kosher, 2 from the Ministry's list)]], f: [[lon, lat, phone, name on the Ministry's list]]}"""
import sys, json, gzip, re, math, collections, osmium
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
PBF, GOV, ZON, A = sys.argv[1:5]; K = ['lodge', 'food', 'shop', 'pharm', 'garage', 'fuel', 'tree', 'biz', 'syn']; OLD = 2020       # a business whose record was last touched before 2020 is not shown at all
T = {('tourism', 'hotel'): (0, 'מלון'), ('tourism', 'guest_house'): (0, 'צימר או בית הארחה'), ('tourism', 'apartment'): (0, 'דירת נופש'), ('tourism', 'hostel'): (0, 'אכסניה'), ('tourism', 'motel'): (0, 'מוטל'), ('tourism', 'chalet'): (0, 'בקתה או צימר'),
     ('amenity', 'restaurant'): (1, 'מסעדה'), ('amenity', 'cafe'): (1, 'בית קפה'), ('amenity', 'fast_food'): (1, 'אוכל מהיר'), ('shop', 'supermarket'): (2, 'סופרמרקט'), ('shop', 'convenience'): (2, 'מכולת'), ('shop', 'bakery'): (2, 'מאפייה'), ('shop', 'butcher'): (2, 'אטליז'),
     ('shop', 'gas'): (2, 'גז'), ('shop', 'outdoor'): (2, 'ציוד מטיילים'), ('amenity', 'pharmacy'): (3, 'בית מרקחת'), ('shop', 'tyres'): (4, 'צמיגים'), ('shop', 'car_repair'): (4, 'מוסך'), ('shop', 'car_parts'): (4, 'חלקי חילוף')}
Z = [shape(z['g']).buffer(0) for z in map(json.loads, open(ZON)) if z['t'] in ('A', 'B')]; tree = STRtree(Z)
from shapely.geometry import Polygon
GAZA = Polygon([(34.20, 31.32), (34.27, 31.21), (34.375, 31.29), (34.375, 31.36), (34.52, 31.50), (34.565, 31.54), (34.49, 31.60), (34.20, 31.40)])
out = []; seen = set(); c = collections.Counter()
class H(osmium.SimpleHandler):
    def f(s, o, p):
        tree_ = o.tags.get('natural') == 'tree'
        g0 = o.tags.get
        if not tree_ and g0('amenity') == 'place_of_worship' and g0('religion') == 'jewish': t_ = (8, 'בית כנסת')
        elif not tree_ and (g0('shop') not in (None, 'vacant', 'no') or g0('craft') or g0('amenity') in ('bank', 'post_office', 'bar', 'pub', 'ice_cream', 'car_wash', 'car_rental', 'clinic', 'doctors', 'dentist', 'veterinary', 'library', 'community_centre', 'cinema', 'theatre', 'police', 'marketplace') or g0('leisure') in ('sports_centre', 'fitness_centre', 'swimming_pool', 'water_park', 'horse_riding') or g0('tourism') in ('museum', 'attraction', 'zoo', 'theme_park', 'gallery') or g0('office') in ('company', 'travel_agent', 'insurance', 'estate_agent', 'lawyer')): t_ = (7, {'bank': 'בנק', 'post_office': 'דואר', 'police': 'משטרה', 'clinic': 'מרפאה', 'veterinary': 'וטרינר', 'library': 'ספרייה', 'car_wash': 'שטיפת רכב', 'car_rental': 'השכרת רכב', 'museum': 'מוזיאון', 'attraction': 'אתר', 'zoo': 'גן חיות', 'cinema': 'קולנוע'}.get(g0('amenity') or g0('tourism'), 'עסק'))
        else: t_ = None
        t = (6, 'עץ') if tree_ else next((T[(k, o.tags.get(k))] for k in ('tourism', 'amenity', 'shop') if (k, o.tags.get(k)) in T), t_)
        if not t or o.tags.get('disused') == 'yes': return
        g = o.tags.get; n = (g('name:he') or g('name') or '').strip()[:60]
        if not n or (tree_ and (not re.search('[א-ת]', n) or re.search('קורבנות|נבי |תפוז|פטל|מטע', n) or o.tags.get('historic'))): return
        y = o.timestamp.year
        if y < OLD and not tree_ and t[0] != 8: c['too old'] += 1; return
        q = Point(p); 
        if GAZA.contains(q) or any(Z[i].contains(q) for i in tree.query(q)): c['outside'] += 1; return
        ph = (g('contact:phone') or g('phone') or g('contact:mobile') or '').split(';')[0].strip(); ph = re.sub(r'[^\d*+]', '', ph); ph = re.sub(r'^(\+|00)?972', '0', ph) if len(ph) > 9 else ph; ph = '' if not re.fullmatch(r'(\*\d{3,5}|0\d{8,9}|1\d{9})', ph) else ph
        w = (g('contact:website') or g('website') or '').strip(); w = w if re.fullmatch(r'https?://[^\s"<>]{4,140}', w) else ''
        kos = 1 if g('diet:kosher') in ('yes', 'only') or g('kosher') == 'yes' or g('cuisine') == 'kosher' else 0; k = (n, round(p[0], 3), round(p[1], 3))
        if k in seen: return
        seen.add(k); out.append([n, t[0], round(p[0], 5), round(p[1], 5), t[1], ph, w, (g('opening_hours') or '')[:90], kos, 0 if tree_ or t[0] == 8 else y]); c[t[1]] += 1
    def node(s, o): s.f(o, (o.location.lon, o.location.lat))
    def way(s, o):
        try: a = [(n.lon, n.lat) for n in o.nodes]
        except Exception: return
        if a: s.f(o, (sum(x for x, _ in a) / len(a), sum(y for _, y in a) / len(a)))
H().apply_file(PBF, locations=True, idx='flex_mem')
J = lambda f: json.loads(gzip.open(f'{GOV}/gov-{f}.json.gz', 'rt').read())['r']; S = json.load(open(A + '/search.json')); fi = S['k'].index('fuel'); osm = [(e[2], e[3]) for e in S['e'] if e[1] == fi]
tel = {str(r['station_number']): re.sub(r'[^\d*]', '', str(r['telephone'] or '')) for r in J('ff3b653c')}; d = lambda a, b: math.hypot((a[0] - b[0]) * 95000, (a[1] - b[1]) * 110574); F = {}; add = 0; off = []
for r in J('5537a0ef'):
    try: p = (float(r['נ.צ. אורך']), float(r['נ.צ. רוחב']))
    except (TypeError, ValueError): continue
    if not (34.2 < p[0] < 35.95 and 29.4 < p[1] < 33.4): continue
    st, co = (str(r['שם_תחנה'] or '').strip(), str(r['חברה'] or '').strip()); nm = st if co and co in st else (co + ' ' + st).strip(); ph = tel.get(str(r['מס_מינהל_הדלק']), ''); ph = ph if re.fullmatch(r'(\*\d{3,5}|0\d{8,9}|1\d{9})', ph) else ''
    off.append(p); b = min(osm, key=lambda q: d(q, p))
    if d(b, p) <= 250:
        if b not in F or d(b, p) < F[b][0]: F[b] = (d(b, p), ph, nm)
    elif nm: out.append([nm[:60], 5, round(p[0], 5), round(p[1], 5), 'תחנת דלק', ph, '', '', 2, 0]); add += 1
# ---- the Ministry of Transport's list of licensed garages (name, address, telephone, trades): set on the map by the open map's streets and house numbers; an address that is not found there is left out
STR, HOU = json.load(open(A + '/streets.json')), json.load(open(A + '/houses.json')); assert STR['hk'] == HOU['hk']
nr = lambda x: re.sub(r'\s+', ' ', re.sub(r'[-–.,()/]', ' ', re.sub(r'["\'`׳״]', '', str(x or '')))).strip().replace('יי', 'י').replace('וו', 'ו')
ix, k = {}, 0
for g in STR['g']:
    for q in range(0, len(g[3]), 3): ix.setdefault((nr(STR['c'][g[0]]), nr(STR['n'][g[3][q]])), ((g[1] + g[3][q + 1]) / 1e5, (g[2] + g[3][q + 2]) / 1e5, HOU['h'][k])); k += 1
GAR = {}
for q in J('bb68386a'): GAR.setdefault(q['mispar_mosah'], []).append(q)
gc = collections.Counter()
for rows in GAR.values():
    q = rows[0]; nm = re.sub(r'\s+(בע ?מ|בע"מ)$', '', re.sub(r'\s+', ' ', q['shem_mosah'] or '')).strip(); ad = re.sub(r'\s+', ' ', re.sub(r'ת\.? ?ד\.?.*|א\.? ?ת\.?.*|אזור תעש.*|רח(וב|\')? ', '', q['ktovet'] or '')).strip(' ,.')
    m = re.match(r'^(.*?[א-ת].*?)\s*(\d{1,4})?\b', ad) if not re.match(r'.*\d', ad) else re.match(r'^(.*?)\s+(\d{1,4})\b', ad)
    town = nr(re.sub(r'\s*-\s*יפו', ' יפו', q['yishuv'] or '')); hit = None
    if m and nm:
        st = nr(m.group(1)); hit = next((ix[(t, w)] for t in (town, town.replace(' יפו', ''), town + ' יפו') for w in (st, 'שדרות ' + st, 'דרך ' + st) if (t, w) in ix), None)
    if not hit: gc['no street'] += 1; continue
    x, y, hh = hit; pr = 0
    if m.group(2) and hh:
        n = int(m.group(2)); c_ = min(range(0, len(hh), 3), key=lambda i: abs(int(re.sub(r'\D', '', str(hh[i])) or 0) - n)); gap = abs(int(re.sub(r'\D', '', str(hh[c_])) or 0) - n)
        if gap <= 6: x, y, pr = x + hh[c_ + 1] / 1e5, y + hh[c_ + 2] / 1e5, 1 if gap == 0 else 0
    ph = re.sub(r'\D', '', q['telephone'] or ''); ph = ph if re.fullmatch(r'0\d{8,9}', ph) else ''; tr = ' '.join(z['miktzoa'] or '' for z in rows)
    kind = 'מכון רישוי' if any(z['sug_mosah'] == 'מכון רישוי' for z in rows) else 'צמיגים' if 'צמיג' in tr and len(rows) < 4 else 'מוסך, גם צמיגים' if 'צמיג' in tr else 'מוסך'
    if re.search('מלגז', tr) and len(rows) == 1: continue
    out.append([nm[:60], 4, round(x, 5), round(y, 5), kind, ph, '', '', 4 | (0 if pr else 8), 0, f"{(q['ktovet'] or '').strip()}, {(q['yishuv'] or '').strip()}"]); gc['set'] += 1
print('garages', dict(gc))
gone = [b for b in osm if b not in F and min(d(b, p) for p in off) > 400 and not GAZA.contains(Point(b)) and not any(Z[i].contains(Point(b)) for i in tree.query(Point(b)))]      # on the map, and not on the Ministry's list: said on the card
out.sort(key=lambda e: (e[1], e[0])); json.dump({'v': 1, 'd': '29.12.2026', 'k': K, 'e': out, 'f': [[*b, v[1], v[2]] for b, v in sorted(F.items())], 'g': [list(b) for b in gone]}, open(A + '/services.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(out), dict(c), '| fuel: matched', len(F), 'added', add, 'not on the list', len(gone), '| with a phone', sum(1 for e in out if e[5]), 'kosher', sum(e[8] & 1 for e in out))
