#!/usr/bin/env python3
"""What the Water Authority measured in each spring (open data, data.gov.il: catalogue of springs, CC BY; measured flow, open), set beside the springs of the map.
usage: python3 tools/water.py data/dem web/app      -> web/app/water.json  {d, m: [[lon, lat, name, last date, litres a second, how many measurements, how many of them dry], ...]}"""
import sys, json, gzip, glob, math, collections, re, datetime
from pyproj import Transformer
D, A = sys.argv[1:3]; J = lambda f: json.loads(gzip.open(f).read())['result']['records']; TR = Transformer.from_crs(2039, 4326, always_xy=True)
M = collections.defaultdict(dict)
for f in glob.glob(D + '/flow-*.json.gz'):
    for r in J(f):
        v = r['ספיקה (ליטר/שניה)']; t = r['תאריך מדידת ספיקה']
        if v is None or not t: continue
        d = datetime.datetime.strptime(t[:10], '%d/%m/%Y').date()
        if float(v) >= 0: M[r['מספר זיהוי']][d] = float(v)
S = json.load(open(A + '/search.json')); K = S['k']; sp = [e for e in S['e'] if K[e[1]] in ('spring', 'waterfall', 'water')]
norm = lambda x: re.sub(r'[^א-ת]', '', re.sub(r'^(עין|עינות|מעיין|מעין|נביעת|עיינות)\s+', '', x or '')).replace('יי', 'י').replace('וו', 'ו')
dist = lambda a, b: math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110574); out, used = [], {}
for c in J(D + '/catalog.json.gz'):
    x, y, m = c['נביעה X .נ.צ'], c['נביעה Y .נ.צ'], M.get(c['מספר זיהוי'])
    if not m or not x or not y: continue
    last = max(m)
    if last.year < 2012: continue                                    # an old measurement says nothing about today
    p = TR.transform(x, y); n = norm(c['שם מעיין']); best = min(((dist(p, e[2:4]), e) for e in sp if e[0] and norm(e[0]) == n and n), default=None, key=lambda q: q[0])
    if not best or best[0] > 400: continue                            # the same name, close by: anything less is a guess
    e = best[1]; k = (e[2], e[3]); row = [e[2], e[3], c['שם מעיין'].strip(), last.isoformat(), round(m[last], 2), len(m), sum(v == 0 for v in m.values())]
    if k not in used or used[k][3] < row[3]: used[k] = row
out = sorted(used.values()); json.dump({'v': 1, 'd': '29.12.2026', 'm': out}, open(A + '/water.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('stations', len(M), '| on the map', len(out), '| last years', sorted(collections.Counter(r[3][:4] for r in out).items())); [print(r) for r in out[:4] + [r for r in out if 'נון' in r[2] or 'עקב' in r[2] or 'דוד' in r[2]]]
