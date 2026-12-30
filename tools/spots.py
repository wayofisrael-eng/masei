#!/usr/bin/env python3
"""Our own pictures and short clips, each at the place where the phone recorded it. The name of a place comes from the map (tools/README: nearest named thing), never from the folder.
usage: python3 tools/spots.py PHOTOS_DIR VIDEOS_DIR web/app [photos|clips|json]"""
import sys, os, json, glob, subprocess
import numpy as np, cv2
D, VD, A = sys.argv[1:4]; what = sys.argv[4:] or ['photos', 'clips', 'json']
ALL = {os.path.basename(f)[:15] if not os.path.basename(f).startswith('dji') else 'dji' + os.path.basename(f)[8:23]: f for f in glob.glob(D + '/*/*.jpg')}
def smear(im, x, y, w, h, pad=.3):
    H, W = im.shape[:2]; a, b, c, d = max(0, int(x - w * pad) - 2), max(0, int(y - h * pad) - 2), min(W, int(x + w * (1 + pad)) + 2), min(H, int(y + h * (1 + pad)) + 2)
    if c - a > 2 and d - b > 2: r = im[b:d, a:c]; im[b:d, a:c] = cv2.resize(cv2.resize(r, (max(1, min(3, (c - a) // 6)), 1), interpolation=cv2.INTER_AREA), (c - a, d - b), interpolation=cv2.INTER_LINEAR)
def photo(key, out, boxes=()):
    im = cv2.imdecode(np.fromfile(ALL[key], np.uint8), cv2.IMREAD_COLOR); s = 1400 / max(im.shape[:2]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    for p in boxes: smear(im, *p, pad=0)
    s = min(1, 1000 / max(im.shape[:2])); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); cv2.imwrite(out, im, [cv2.IMWRITE_WEBP_QUALITY, 74])
CL = {'mashura': ('20261022_093452', 30, 13, 1), 'boker': ('20261022_103329', 8, 13, 1), 'ramon': ('20261022_162830', 13, 17, 1.4), 'marzeva': ('20260122_115609', 0, 3.1, .6), 'adasha': ('20261112_143826', 0, 10, 1), 'tziporim': ('20261022_121636', 14.6, 7, 1), 'tzora': ('20260131_220943', 0, 13, 1), 'matzlaot': ('20260405_082318', 9, 13, 1)}
TR = {'ramon': (283, (302, 407, 48, 30))}
W, H, FPS = 540, 960, 24
def ylw(im, warm):                                   # plates in a moving picture: strong yellow only, and wide enough to be read
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); m = cv2.inRange(h, (13, warm, 90), (33, 255, 255)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 11), np.uint8)); n, _, S, _ = cv2.connectedComponentsWithStats(m)
    return [(x, y, w, q) for x, y, w, q, a in S[1:] if 11 <= w < 130 and 5 <= q < 70 and a > .45 * w * q and .9 < w / q < 7]
def label(name, when):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = lambda s, w=700: ImageFont.truetype(f'/tmp/ph/rubik{w}.ttf', s)
    for y in range(230): d.line((0, y, W, y), fill=(6, 14, 40, int(190 * (1 - y / 230) ** 1.3)))
    d.text((W - 28, 34), name, font=f(38 if len(name) < 17 else 31), fill=(255, 255, 255, 255), anchor='ra', direction='rtl', language='he'); d.text((W - 28, 88), when, font=f(21, 500), fill=(240, 196, 80, 255), anchor='ra', direction='rtl', language='he')
    d.text((28, 40), 'ידיעת דרך', font=f(21, 500), fill=(255, 255, 255, 215), anchor='la', direction='rtl', language='he'); return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA).astype(np.float32)
def clip(key, out, name, when, warm=178, poster=None):
    f, s, t, sp = CL[key]; vf = f'setpts=PTS/{sp},fps={FPS}'
    vf += f',scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},format=bgr24'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(s), '-t', str(t), '-i', f'{VD}/{f}.mp4', '-an', '-vf', vf, '-f', 'rawvideo', '-'], capture_output=True); F = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3).copy()
    if key == 'adasha':                               # the camera's flat picture: contrast and colour back
        lo, hi = np.percentile(F[::30, ::4, ::4], (1, 99.3))
        for i in range(len(F)): z = np.clip((F[i].astype(np.float32) - lo) / (hi - lo), 0, 1); g = z.mean(2, keepdims=True); F[i] = (np.clip(g + (z - g) * 1.55, 0, 1) ** 1.12 * 255).astype(np.uint8)
    B = [[b for b in ylw(x, warm) if key != 'marzeva' or b[1] > 470] for x in F]      # there the cliff itself is yellow
    if key in TR:                                     # a plate the colour alone does not find: marked once by hand, and followed from there both ways
        k0, b0 = TR[key]; k0 = min(k0, len(F) - 1)
        for st in (1, -1):
            t = cv2.TrackerCSRT_create(); t.init(F[k0], b0); i = k0
            while 0 <= i < len(F):
                ok, b = t.update(F[i]); B[i] = B[i] + ([tuple(int(v) for v in b)] if ok else []); i += st
    L = label(name, when); a = L[..., 3:] / 255
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '29', '-maxrate', '1300k', '-bufsize', '2600k', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-map_metadata', '-1', out], stdin=subprocess.PIPE)
    for i, x in enumerate(F):
        for b in {b for k in range(max(0, i - 3), min(len(F), i + 4)) for b in B[k]}: smear(x, *map(int, b), pad=.22)
        if poster and i == int(poster[1] * FPS): im = x.copy(); cv2.imwrite(poster[0], im, [cv2.IMWRITE_WEBP_QUALITY, 72])
        p.stdin.write((x * (1 - a) + L[..., :3] * a).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait(); return len(F) / FPS, os.path.getsize(out) // 1024

if __name__ == '__main__':
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spots_list.py'), encoding='utf-8').read())
    LN = {x['name']: x['id'] for x in json.load(open(A + '/lines.json', encoding='utf-8'))['items']}; O = A + '/spots'; os.makedirs(O, exist_ok=True); out = []
    for i, name, area, p, when, text, y, src, boxes, has in S:
        if src and 'photos' in what: photo(src, f'{O}/{i}.webp', boxes)
        v = 0
        if has:
            f = f'{O}/{i}.mp4'
            if 'clips' in what: print(i, clip(i, f, name, has, poster=None if src else (f'{O}/{i}.webp', 1.5)), flush=True)
            v = round(os.path.getsize(f) / 1048576, 1)
        e = {'i': i, 'n': name, 'r': area, 'p': p, 'd': when, 't': text, 'y': y}
        if v: e['v'] = v; e['vd'] = has
        if name in LN: e['l'] = LN[name]
        out.append(e)
    json.dump({'v': 1, 's': out}, open(A + '/spots.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(out), 'spots', sum('v' in e for e in out), 'clips', sum(os.path.getsize(f) for f in glob.glob(O + '/*')) // 1024, 'KB')
