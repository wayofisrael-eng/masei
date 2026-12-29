#!/usr/bin/env python3
"""What the open map says about a point, beyond its name and kind: the words travellers wrote in Hebrew, fee, water, hours, phone, site, Wikipedia, and the year it was last edited.
usage: python3 -I tools/details.py extract.osm.pbf web/app/details.json
Everything is as the map has it (ODbL). Left out: text with a mobile number or a mail address (someone's own), and text that is not Hebrew."""
import osmium, json, re, sys, collections
PBF, OUT = sys.argv[1:3]
HE = re.compile('[\u05d0-\u05ea]'); PRIV = re.compile(r'(?:\+?972|0)[- ]?5\d[- ]?\d{3}[- ]?\d|@|facebook|wa\.me|t\.me', re.I)
def kind(t):
    n, tm, h, am = t.get('natural'), t.get('tourism'), t.get('historic'), t.get('amenity')
    if n in ('spring', 'cave_entrance', 'peak', 'saddle') or t.get('waterway') == 'waterfall' or t.get('man_made') in ('water_well', 'cistern', 'water_tap'): return 1
    if am in ('drinking_water', 'fuel', 'shelter') or tm in ('camp_site', 'viewpoint', 'picnic_site', 'wilderness_hut', 'camp_pitch', 'attraction', 'museum') or h or t.get('ford') in ('yes', 'intermittent'): return 1
    if t.get('leisure') in ('nature_reserve', 'park') or t.get('boundary') in ('protected_area', 'national_park'): return 2
def name_of(t):                                            # the kind, in the words of the app's own map
    n, tm, h, am, mm = t.get('natural'), t.get('tourism'), t.get('historic'), t.get('amenity'), t.get('man_made')
    return ('spring' if n == 'spring' else 'cave' if n == 'cave_entrance' else 'peak' if n == 'peak' else 'pass' if n == 'saddle' else 'waterfall' if t.get('waterway') == 'waterfall' else 'well' if mm in ('water_well', 'cistern') else 'water' if mm == 'water_tap' or am == 'drinking_water'
        else 'fuel' if am == 'fuel' else 'camp' if tm in ('camp_site', 'camp_pitch') else 'view' if tm == 'viewpoint' else 'picnic' if tm == 'picnic_site' else 'hut' if tm == 'wilderness_hut' or am == 'shelter' else 'ford' if t.get('ford') else 'fort' if h in ('fort', 'castle') else 'tomb' if h == 'tomb' else 'memorial' if h in ('memorial', 'monument') else 'ruins' if h else '')
# Left out by the check of 29.12.2026: text that was carried over from an encyclopedia or another site, placeholders, shelters, disputed history; and links that are not to a public body or a nature-information site.
COPIED = re.compile(r'\[\d+\]|ויקיפדי|חקחפדיה|מתוך האתר|לקוח מ|©|כל הזכויות|https?:|www\.'); EMPTY = re.compile('הוסיפו תיאור|שתוסיפו תיאור|כפתור העריכה|^מקלט( ציבורי)?$'); DISPUTED = re.compile('פלסטינ|בדואי|ערבי|נכבה|גורש|מחבל')
SITES = re.compile(r'^https?://(?:[\w-]+\.)*(?:parks\.org\.il|kkl\.org\.il|kkl-jnf\.org|antiquities\.org\.il|iaa\.org\.il|hadashot-esi\.org\.il|shimur\.org|malham\.info|inature\.info|gov\.il|muni\.il)(?:/|$)', re.I)
def clean(s): return re.sub(r'\s+', ' ', re.sub(r'https?://\S+', '', s)).strip()
def pick(t, ts, k):
    d = {}
    for c in ('description:he', 'description', 'note:he'):
        s = clean(t.get(c, ''))
        if len(s) >= 8 and HE.search(s) and len(s) <= 300 and not any(q.search(t[c]) for q in (PRIV, COPIED, EMPTY, DISPUTED)): d['d'] = s; break
    if k == 1:
        for a, b in (('fee', 'f'), ('drinking_water', 'w'), ('toilets', 't')):
            if t.get(a) in ('yes', 'no'): d[b] = 1 if t[a] == 'yes' else 0
        if t.get('intermittent') == 'yes' or t.get('seasonal') not in (None, 'no'): d['s'] = 1
        if t.get('access') in ('private', 'no', 'military', 'permit', 'customers'): d['a'] = t['access']
        if t.get('opening_hours') and len(t['opening_hours']) <= 60: d['h'] = t['opening_hours']
    p = (t.get('phone') or t.get('contact:phone') or '').split(';')[0].strip()
    p = re.sub(r'^\+972[- ]?\(?0?\)?[- ]?', '0', p)
    if re.fullmatch(r'(0[2-489]|07\d|1[- ]?[78]00)[- ]?[\d -]{6,10}|\*\d{4}', p): d['p'] = p          # a line of the place, not a person's mobile
    u = (t.get('website') or t.get('contact:website') or t.get('url') or '').split(';')[0].strip()
    if len(u) <= 190 and SITES.match(u) and not re.search(r'[\s"<>]', u): d['u'] = u
    w = t.get('wikipedia:he') or (t.get('wikipedia', '')[3:] if t.get('wikipedia', '').startswith('he:') else '')
    if w: d['k'] = w
    if set(d) - {'t'}:
        d['y'] = ts.year; c = name_of(t)
        if c and k == 1: d['c'] = c
        return d
seen, rows, st = set(), [], collections.Counter()
fp = osmium.FileProcessor(PBF).with_locations().with_areas(osmium.filter.KeyFilter('natural', 'tourism', 'historic', 'leisure', 'boundary', 'amenity', 'man_made'))
for o in fp:
    if o.is_way() and o.is_closed(): continue                # comes again as an area
    if not (o.is_node() or o.is_way() or o.is_area()): continue
    if not o.tags: continue
    t = {x.k: x.v for x in o.tags}; k = kind(t)
    if not k: continue
    d = pick(t, o.timestamp, k)
    if not d or (k == 2 and not t.get('name')): continue
    try:
        if o.is_node(): x, y = o.location.lon, o.location.lat
        else:
            ns = [n.location for n in (next(iter(o.outer_rings())) if o.is_area() else o.nodes) if n.location.valid()]; x = sum(n.lon for n in ns) / len(ns); y = sum(n.lat for n in ns) / len(ns)
    except Exception: st['no place'] += 1; continue
    n = t.get('name:he') or t.get('name') or ''
    rows.append([round(x * 1e5), round(y * 1e5), n, d]); st.update(d.keys())
rows.sort(key=lambda r: (r[0], r[1])); json.dump({'v': 1, 'r': rows}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
import gzip; raw = open(OUT, 'rb').read(); print(len(rows), 'points', dict(st), f'{len(raw) / 1e6:.2f} MB, gzip {len(gzip.compress(raw)) / 1e6:.2f} MB'); print(collections.Counter(r[3]['y'] for r in rows).most_common(12))
