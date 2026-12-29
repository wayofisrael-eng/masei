#!/usr/bin/env python3
"""Relief for the map from the open Copernicus GLO-30 heights (30 metres): a hillshade as pictures, and contour lines every 20 metres.
usage: python3 tools/relief.py data/dem build/site_map      -> relief-261229.pmtiles (webp, z7-11), contours-261229.pmtiles (z11-13), manifest entries of kind "relief"
Credit that must stay on the map: (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"""
import sys, os, json, math, glob, io, subprocess
import numpy as np, rasterio, contourpy
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_bounds
from scipy.ndimage import gaussian_filter, zoom as nzoom
from PIL import Image
from pmtiles.writer import Writer
from pmtiles.tile import zxy_to_tileid, TileType, Compression
D, OUT = sys.argv[1:3]; W, S, E, N = 34.10, 29.35, 35.99, 33.50
a, tr = merge([rasterio.open(f) for f in sorted(glob.glob(D + '/N*.tif'))], bounds=(W, S, E, N), nodata=-32000); a = a[0].astype('float32'); a[a < -1000] = 0
print('grid', a.shape, a.min(), a.max()); R = 6378137.0; mx = lambda lo: math.radians(lo) * R; my = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2)) * R; half = math.pi * R
# ---- hillshade: transparent where the ground is flat, dark on the shaded side and light on the lit one, so that the colours of the map stay
Z1 = 12; T = 2 * half / 2 ** Z1; x0, x1 = int((mx(W) + half) // T), int((mx(E) + half) // T); y0, y1 = int((half - my(N)) // T), int((half - my(S)) // T); w, h = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
dst = np.zeros((h, w), 'float32'); b = (x0 * T - half, half - (y1 + 1) * T, (x1 + 1) * T - half, half - y0 * T)
reproject(a, dst, src_transform=tr, src_crs='EPSG:4326', dst_transform=from_bounds(*b, w, h), dst_crs='EPSG:3857', resampling=Resampling.bilinear)
tiles = {}
for z in range(Z1, 6, -1):
    k = Z1 - z; g = dst if not k else None
    if k: H = h // 2 ** k * 2 ** k; Wd = w // 2 ** k * 2 ** k; g = dst[:H, :Wd].reshape(H // 2 ** k, 2 ** k, Wd // 2 ** k, 2 ** k).mean((1, 3))
    res = T * 2 ** k / 256 * math.cos(math.radians(31.4)); f = gaussian_filter(g, 0.7); gy, gx = np.gradient(f, res); ex = {12: 1.5, 11: 1.8, 10: 2.2, 9: 2.8, 8: 3.4, 7: 4}[z]; gx, gy = gx * ex, gy * ex
    az, al = math.radians(315), math.radians(45); n = np.sqrt(gx * gx + gy * gy + 1); sh = (-gx * math.sin(az) * math.cos(al) + gy * math.cos(az) * math.cos(al) + math.sin(al)) / n; d = sh - math.sin(al)
    alpha = np.clip(np.abs(d) * np.where(d < 0, 190, 150), 0, 125).astype('uint8') // 5 * 5; X0, Y0 = x0 * 256 // 2 ** k, y0 * 256 // 2 ** k          # where this picture begins, in pixels of the whole world at this zoom
    for ty in range(Y0 // 256, (Y0 + g.shape[0] - 1) // 256 + 1):
        for tx in range(X0 // 256, (X0 + g.shape[1] - 1) // 256 + 1):
            im = np.zeros((256, 256, 4), 'uint8'); oy, ox = Y0 - ty * 256, X0 - tx * 256; sy, sx = max(0, -oy), max(0, -ox); py, px = max(0, oy), max(0, ox); q = alpha[sy:sy + 256 - py, sx:sx + 256 - px]
            if not q.size or q.max() < 5: continue
            im[py:py + q.shape[0], px:px + q.shape[1], 3] = q; v = np.where(d[sy:sy + 256 - py, sx:sx + 256 - px] < 0, 0, 255); im[py:py + q.shape[0], px:px + q.shape[1], :3] = v[..., None]
            o = io.BytesIO(); Image.fromarray(im).save(o, 'WEBP', quality=45, alpha_quality=60, method=6); tiles[zxy_to_tileid(z, tx, ty)] = o.getvalue()
    if z == Z1: tiles.clear()                             # the closest level is left out: it is three quarters of the file, and there the contour lines speak
    print('z', z, len(tiles), sum(map(len, tiles.values())) // 1000, 'KB', flush=True)
rf = OUT + '/relief-261229.pmtiles'; box = dict(min_lon_e7=int(W * 1e7), min_lat_e7=int(S * 1e7), max_lon_e7=int(E * 1e7), max_lat_e7=int(N * 1e7))
with open(rf, 'wb') as fo:
    wr = Writer(fo)
    for t in sorted(tiles): wr.write_tile(t, tiles[t])
    wr.finalize({'tile_type': TileType.WEBP, 'tile_compression': Compression.NONE, 'internal_compression': Compression.GZIP, 'min_zoom': 7, 'max_zoom': 11, 'center_zoom': 9, 'center_lon_e7': int(35e7), 'center_lat_e7': int(31.4e7), **box}, {'name': 'relief'})
# ---- contour lines, every 20 metres; every 100 is an index line
s = gaussian_filter(a, 1.0); H, Wd = s.shape; tmp = '/tmp/contours.geojsonl'; cnt = 0; B = 1200
with open(tmp, 'w') as f:
    for r0 in range(0, H - 1, B):
        for c0 in range(0, Wd - 1, B):
            q = s[r0:r0 + B + 1, c0:c0 + B + 1]; cg = contourpy.contour_generator(z=q, name='serial')
            for lv in range(int(math.ceil(q.min() / 20) * 20), int(q.max()) + 1, 20):
                if lv == 0: continue                         # the coast is on the map already
                for ln in cg.lines(lv + .01):
                    if len(ln) < 12: continue
                    cc = [[round(tr.c + (c0 + x + .5) * tr.a, 5), round(tr.f + (r0 + y + .5) * tr.e, 5)] for x, y in ln]; f.write(json.dumps({'type': 'Feature', 'properties': {'h': lv, **({'i': 1} if lv % 100 == 0 else {})}, 'geometry': {'type': 'LineString', 'coordinates': cc}}) + '\n'); cnt += 1
print('contours', cnt, os.path.getsize(tmp) // 10**6, 'MB'); cf = OUT + '/contours-261229.pmtiles'
subprocess.run(['tippecanoe', '-q', '--force', '-o', cf, '-Z11', '-z13', '-l', 'c', '--no-tile-size-limit', '--no-feature-limit', '-S', '3', '-D11', '-j', json.dumps({'*': ['any', ['>=', '$zoom', 12], ['==', 'i', 1]]}), tmp], check=True)
man = json.load(open(OUT + '/manifest.json')); man['sources'] = [x for x in man['sources'] if x.get('kind') not in ('relief', 'contours')] + [{'id': i, 'kind': k, 'url': 'map/' + os.path.basename(p), 'minzoom': a0, 'maxzoom': a1, 'bounds': [W, S, E, N], 'bytes': os.path.getsize(p)} for i, k, p, a0, a1 in (('relief', 'relief', rf, 7, 11), ('contours', 'contours', cf, 11, 13))]
json.dump(man, open(OUT + '/manifest.json', 'w'), separators=(',', ':')); print([(x['id'], x['bytes'] // 10**5 / 10) for x in man['sources']])
