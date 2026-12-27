import sys, os, numpy as np, cv2
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1], sys.argv[2]
TMP = os.path.join(OUT, '_ttf'); os.makedirs(TMP, exist_ok=True)
S, K, BUF, RAD, CUT = 24, 4, 3, 8.0, 0.25
RANGES = [(0, 255), (1280, 1535), (8192, 8447)]
def vint(n):
    b = bytearray()
    while True:
        c = n & 0x7f; n >>= 7
        if n: b.append(c | 0x80)
        else: b.append(c); return bytes(b)
def zz(n): return (n << 1) ^ (n >> 31)
def fld(num, wt, payload): return vint((num << 3) | wt) + payload
def ld(num, data): return fld(num, 2, vint(len(data)) + data)
for w, stack in ((400, 'RubikRegular'), (500, 'RubikMedium'), (700, 'RubikBold')):
    fonts = []
    for sub in ('latin', 'hebrew'):
        woff = os.path.join(SRC, f'rubik-{sub}-{w}-normal.woff2'); ttf = os.path.join(TMP, f'rubik-{sub}-{w}.ttf')
        f = TTFont(woff); f.flavor = None; f.save(ttf)
        fonts.append((set(f.getBestCmap().keys()), ImageFont.truetype(ttf, S * K), ImageFont.truetype(ttf, S)))
    os.makedirs(os.path.join(OUT, stack), exist_ok=True)
    total = 0
    for lo, hi in RANGES:
        glyphs = b''
        for cp in range(lo, hi + 1):
            fnt = next((x for x in fonts if cp in x[0]), None)
            if not fnt or cp < 32: continue
            ch = chr(cp); big, small = fnt[1], fnt[2]
            adv = int(round(small.getlength(ch))); asc = small.getmetrics()[0]
            C = 640; ox, oy = 240, 400
            im = Image.new('L', (C, C), 0); ImageDraw.Draw(im).text((ox, oy), ch, font=big, fill=255, anchor='ls')
            a = np.asarray(im, dtype=np.uint8)
            small_a = a.reshape(C // K, K, C // K, K).mean(axis=(1, 3))
            ys, xs = np.nonzero(small_a > 6)
            if len(xs) == 0:
                glyphs += ld(3, fld(1, 0, vint(cp)) + fld(3, 0, vint(0)) + fld(4, 0, vint(0)) + fld(5, 0, vint(zz(0))) + fld(6, 0, vint(zz(0) )) + fld(7, 0, vint(adv)))
                total += 1; continue
            bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            inside = (a >= 128).astype(np.uint8)
            dout = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5); din = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
            sd = np.where(inside == 1, -(din - 0.5), dout - 0.5) / K - 0.3   # true edge sits half a pixel from pixel centres; 0.3px heavier for small map labels
            val = np.clip(255.0 - 255.0 * (sd / RAD + CUT), 0, 255)
            x0, x1, y0, y1 = (bx0 - BUF) * K, (bx1 + BUF) * K, (by0 - BUF) * K, (by1 + BUF) * K
            crop = val[y0:y1, x0:x1]
            sdf = crop.reshape((y1 - y0) // K, K, (x1 - x0) // K, K).mean(axis=(1, 3)).round().astype(np.uint8)
            width, height = int(bx1 - bx0), int(by1 - by0)
            left = int(bx0 - ox // K); top = int(oy // K - by0) - asc
            g = fld(1, 0, vint(cp)) + ld(2, sdf.tobytes()) + fld(3, 0, vint(width)) + fld(4, 0, vint(height)) + fld(5, 0, vint(zz(left))) + fld(6, 0, vint(zz(top) & 0xffffffff)) + fld(7, 0, vint(adv))
            glyphs += ld(3, g); total += 1
        rng = f'{lo}-{hi}'
        stack_msg = ld(1, stack.encode()) + ld(2, rng.encode()) + glyphs
        open(os.path.join(OUT, stack, rng + '.pbf'), 'wb').write(ld(1, stack_msg))
    print(stack, 'glyphs', total)
import shutil; shutil.rmtree(TMP)
