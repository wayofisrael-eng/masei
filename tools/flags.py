#!/usr/bin/env python3
"""What the search can be filtered by: for every entry of search.json, may a vehicle get near it, is it on army ground or in a reserve, and what is known about it.
usage: python3 -I tools/flags.py build/site_map build/il/zones.ndjson web/app      -> web/app/flags.json
{v, n, a, b}: a = one character per entry: way (0 none within 250 m, 1 any car, 2 a 4X4 track) + 3 * army + 6 * reserve; b = bits: 1 words about it, 2 no charge, 4 drinking water, 8 a story of ours. Run after search.json, details.json, stories.json or the zones change."""
import sys, json, subprocess, os, math, collections, tempfile
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
MAP, ZON, APP = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(APP + '/search.json')); E = S['e']; K = S['k']
js = """const fs=require('fs'),path=require('path'),R=require(process.argv[1]),dir=process.argv[2],Q=JSON.parse(fs.readFileSync(process.argv[3]));const m=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json')));R.init(m.graph);
m.graph.bands.forEach((b,i)=>{const f=fs.readFileSync(path.join(dir,path.basename(b.url)));R.add(i,f.buffer.slice(f.byteOffset,f.byteOffset+f.byteLength));});
process.stdout.write(JSON.stringify(Q.map(p=>{const s=R.snap(p,250);return !s?0:s.cls||s.grade===1||s.grade===2?1:2;})));"""
with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f: json.dump([[e[2], e[3]] for e in E], f)
way = json.loads(subprocess.run(['node', '-e', js, os.path.abspath(APP + '/router.js'), os.path.abspath(MAP), f.name], capture_output=True, check=True, text=True).stdout); os.unlink(f.name)
Z = [json.loads(l) for l in open(ZON)]
def inside(kinds):
    g = [shape(z['g']) for z in Z if z['t'] in kinds]; g = [x if x.is_valid else x.buffer(0) for x in g]; t = STRtree(g); r = [0] * len(E)
    for i, j in zip(*t.query([Point(e[2], e[3]) for e in E], predicate='within')): r[i] = 1
    return r
mil, res = inside({'mil'}), inside({'res', 'rsa'})
D = json.load(open(APP + '/details.json'))['r']; by = collections.defaultdict(list)
for r in D: by[r[2]].append(r)
ST = json.load(open(APP + '/stories.json'))['s'] if os.path.exists(APP + '/stories.json') else []
def d(a, b): return math.hypot((a[0] - b[0]) * math.cos(math.radians(b[1])) * 111320, (a[1] - b[1]) * 110574)
B = '0123456789abcdefghijklmnopqrstuvwxyz'; a = b = ''; c = collections.Counter()
for i, e in enumerate(E):
    far = 6000 if K[e[1]] in ('lake', 'reserve', 'forest', 'land', 'beach') else 250; bits = 0
    for r in by.get(e[0], []) if e[0] else []:
        if d((r[0] / 1e5, r[1] / 1e5), (e[2], e[3])) < far:
            x = r[3]; bits |= (1 if x.get('d') else 0) | (2 if x.get('f') == 0 else 0) | (4 if x.get('w') == 1 else 0)
    if any(e[0] in s['on'] and d(s['p'], (e[2], e[3])) < 900 for s in ST): bits |= 9
    n = way[i] + 3 * mil[i] + 6 * res[i]; a += B[n]; b += B[bits]; c[f'way{way[i]}'] += 1; c['mil'] += mil[i]; c['res'] += res[i]
    for k, t in ((1, 'text'), (2, 'free'), (4, 'water'), (8, 'story')): c[t] += bool(bits & k)
json.dump({'v': 1, 'n': len(E), 'a': a, 'b': b}, open(APP + '/flags.json', 'w')); print(len(E), dict(c))
