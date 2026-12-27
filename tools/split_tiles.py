"""Split one PMTiles into a base file (z<=BASE_MAX) and latitude bands for higher zooms, each under LIMIT bytes.
Usage: python3 -I split_tiles.py full.pmtiles outdir [limitMB]"""
import sys, os, json, math
from pmtiles.reader import Reader, MmapSource, all_tiles
from pmtiles.writer import Writer
from pmtiles.tile import zxy_to_tileid
SRC, OUT = sys.argv[1], sys.argv[2]; LIMIT = float(sys.argv[3]) * 1e6 if len(sys.argv) > 3 else 29e6
BASE_MAX, ROWZ = 10, 11
os.makedirs(OUT, exist_ok=True)
f = open(SRC, 'rb'); src = MmapSource(f); rd = Reader(src); H = rd.header(); META = rd.metadata()
def lat_of(y, z): return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / 2 ** z))))
rows = {}; base = []; total = 0
for (z, x, y), data in all_tiles(src):
    total += len(data)
    if z <= BASE_MAX: base.append((z, x, y, data))
    else: rows.setdefault(y >> (z - ROWZ), []).append((z, x, y, data))
W, S, E, N = H['min_lon_e7'] / 1e7, H['min_lat_e7'] / 1e7, H['max_lon_e7'] / 1e7, H['max_lat_e7'] / 1e7
def write(name, tiles, minz, maxz, bounds):
    path = os.path.join(OUT, name + '.pmtiles')
    with open(path, 'wb') as o:
        w = Writer(o)
        for z, x, y, d in sorted(tiles, key=lambda t: zxy_to_tileid(t[0], t[1], t[2])): w.write_tile(zxy_to_tileid(z, x, y), d)
        h = dict(H); h.update(min_zoom=minz, max_zoom=maxz, min_lon_e7=int(bounds[0] * 1e7), min_lat_e7=int(bounds[1] * 1e7), max_lon_e7=int(bounds[2] * 1e7), max_lat_e7=int(bounds[3] * 1e7),
                         center_zoom=minz, center_lon_e7=int((bounds[0] + bounds[2]) / 2 * 1e7), center_lat_e7=int((bounds[1] + bounds[3]) / 2 * 1e7))
        w.finalize(h, META)
    return os.path.getsize(path)
sources = []
sz = write('base', base, H['min_zoom'], BASE_MAX, [W, S, E, N])
sources.append(dict(id='base', url='map/base.pmtiles', minzoom=H['min_zoom'], maxzoom=BASE_MAX, bounds=[W, S, E, N], bytes=sz))
band, bsize, first = [], 0, None; k = 0
ys = sorted(rows)                                   # north to south
def flush(y0, y1):
    global k
    k += 1; name = 'r%d' % k
    b = [W, round(lat_of(y1 + 1, ROWZ), 5), E, round(lat_of(y0, ROWZ), 5)]
    sz = write(name, band, ROWZ, H['max_zoom'], b)
    sources.append(dict(id=name, url='map/%s.pmtiles' % name, minzoom=ROWZ, maxzoom=H['max_zoom'], bounds=b, bytes=sz))
for i, y in enumerate(ys):
    rsize = sum(len(t[3]) for t in rows[y])
    if band and bsize + rsize > LIMIT: flush(first, ys[i - 1]); band, bsize, first = [], 0, None
    if first is None: first = y
    band += rows[y]; bsize += rsize
if band: flush(first, ys[-1])
json.dump(dict(sources=sources, built=sys.argv[4] if len(sys.argv) > 4 else ''), open(os.path.join(OUT, 'manifest.json'), 'w'), separators=(',', ':'))
print('tiles bytes', total, '->', [(s['id'], round(s['bytes'] / 1e6, 1), s['bounds'][1], s['bounds'][3]) for s in sources])
