#!/usr/bin/env python3
"""Where a vehicle cannot go straight: cells of 2 arc-seconds (about 60 m) whose slope by the open Copernicus heights (30 m) is above 27 degrees.
usage: python3 tools/steep.py data/dem web/app/steep.bin     format: 'ST1', then the runs of all rows joined, as varints: clear, steep, clear, ...
Grid: west 34.10, north 33.50, 1800 cells in a degree, 3402 x 7470. Credit: Copernicus GLO-30, as in relief.py."""
import sys, glob, numpy as np, rasterio, math
from rasterio.merge import merge
W, S, E, N = 34.10, 29.35, 35.99, 33.50
a, tr = merge([rasterio.open(f) for f in sorted(glob.glob(sys.argv[1] + '/N*.tif'))], bounds=(W, S, E, N), nodata=-32000); a = a[0].astype('float32'); a[a < -1000] = 0
h, w = a.shape; lat = N - (np.arange(h) + .5) / 3600; gy, gx = np.gradient(a); gy /= 30.87; gx /= (30.92 * np.cos(np.radians(lat)))[:, None]
s = np.hypot(gx, gy) > math.tan(math.radians(27)); H, Wd = h // 2, w // 2; c = s[:H * 2, :Wd * 2].reshape(H, 2, Wd, 2).sum((1, 3)) >= 1
f = c.ravel(); e = np.flatnonzero(np.diff(np.concatenate([[0], f.view('u1'), [0]]))); runs = np.diff(np.concatenate([[0], e])); out = bytearray(b'ST1')
for v in runs:
    v = int(v)
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)
open(sys.argv[2], 'wb').write(out); print('grid', Wd, H, 'steep %.2f%%' % (100 * c.mean()), len(out) // 1000, 'KB')
for n, lo, la in (('Ramon rim', 34.803, 30.607), ('Masada', 35.3565, 31.316), ('Lod', 34.89, 31.95)):
    y, x = int((N - la) * 1800), int((lo - W) * 1800); print(n, int(c[y - 6:y + 7, x - 6:x + 7].sum()), 'of 169')
