#!/usr/bin/env python3
"""Our own photos, each at the point where it was taken (from the camera's own record), for the tour of a route. Plates and faces are blurred here, and no camera record goes out with the picture.
usage: python3 tools/photos.py PHOTOS_DIR web/app MAM_DIR"""
import sys, json, os
from PIL import Image, ImageOps, ImageFilter, ImageDraw
D, A = sys.argv[1:3]
# a verse for each picture, and one for the end of a road. Never typed: read from the same text and by the same code as tools/heritage.py
V = {'siddur': 'Ps.5.4', 'descent': 'Ps.18.37', 'boulders': 'Ps.121.1', 'sunset': 'Ps.113.3', 'lookout': 'Ps.125.2', 'prado': 'Ps.121.3', 'canyon': 'Ps.95.4', 'cliffs': 'Isa.26.4', 'white': 'Isa.40.3', 'gorge': 'Ps.18.3', 'wadi': 'Eccl.4.9', 'convoy': 'Ps.133.1', 'boker': 'Eccl.4.10', 'bend': 'Isa.43.19', 'end': 'Ps.121.8'}
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'heritage.py'), encoding='utf-8').read(); keep = sys.argv; sys.argv = ['h', '-', '-', keep[3], '-', '-', '-']
G = {'__name__': 'h'}; exec(src[:src.index("# ---------------------------------------------------------------- verse numbers")], G); sys.argv = keep
verse = lambda i: [G['verse_text'](V[i])[0], G['heref'](V[i])]
# id, file, point, when, words, which part matters (percent from the top), blurred boxes on the 1400-pixel picture: x, y, half width, half height
P = [('siddur', '20260604_070755.jpg', (34.7918, 30.6017), 'יוני 2026', 'שחרית על שפת מכתש רמון', 72, []),
 ('descent', '20260123_103805.jpg', (34.7404, 30.5812), 'ינואר 2026', 'מדרגות סלע מעל מכתש רמון', 60, [(928, 519, 16, 16)]),
 ('boulders', '20261022_162729.jpg', (34.7393, 30.5799), 'אוקטובר 2026', 'שלושה רכבים מול מכתש שלם', 45, [(1199, 421, 14, 9)]),
 ('sunset', '20250925_183354.jpg', (34.6813, 30.8755), 'ספטמבר 2025', 'שקיעה בהר הנגב, והשיירה במראה', 74, [(822, 988, 30, 20)]),
 ('lookout', '20260212_100208.jpg', (35.1278, 31.7755), 'פברואר 2026', 'תצפית אל הרי ירושלים', 50, []),
 ('prado', '20260212_110826.jpg', (35.1294, 31.7793), 'פברואר 2026', 'הצלבה בדרך יער, בהרי ירושלים', 50, [(757, 338, 17, 18)]),
 ('canyon', '20260423_114412.jpg', (35.3576, 31.2855), 'אפריל 2026', 'קניון, וים המלח ברקע', 25, []),
 ('cliffs', '20260604_123616.jpg', (35.1069, 30.4207), 'יוני 2026', 'המצוק שליד הדרך', 45, []),
 ('white', '20260604_141152.jpg', (35.0966, 30.4488), 'יוני 2026', 'השיירה עולה על הדרך הלבנה', 54, [(503, 765, 26, 14), (165, 725, 12, 8)]),
 ('gorge', '20260702_162610.jpg', (35.2757, 31.3377), 'יולי 2026', 'הסלע נסגר בנחל עדשה', 62, []),
 ('wadi', 'DJI_20261112122213_0008_D.JPG', (35.2286, 31.3456), 'נובמבר 2026', 'חמישה רכבים מול סלע אחד, נחל עדשה', 50, []),
 ('convoy', 'DJI_20261112163513_0031_D.JPG', (35.2181, 31.3438), 'נובמבר 2026', 'השיירה על רצפת הסלע, נחל עדשה', 50, [(1208, 428, 26, 14), (488, 296, 16, 10), (787, 291, 16, 10), (327, 270, 16, 10)]),
 ('boker', '20250925_170756.jpg', (34.7049, 30.8746), 'ספטמבר 2025', 'בונים מדרגה מאבנים, מעלה בוקר', 62, [(177, 533, 11, 6), (264, 546, 11, 6)]),
 ('bend', 'DJI_20261112163821_0037_D.JPG', (35.2179, 31.3437), 'נובמבר 2026', 'הדרך היא הנחל עצמו', 50, [])]
os.makedirs(A + '/photos', exist_ok=True); out = []
for i, f, p, d, t, y, B in P:
    im = Image.open(os.path.join(D, f)); im.draft('RGB', (3000, 2300)); im = ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((1400, 1400))
    for bx, by, w, h in B:
        b = (bx - w, by - h, bx + w, by + h); m = Image.new('L', (2 * w, 2 * h), 0); (ImageDraw.Draw(m).ellipse if w < 20 and h > 14 else ImageDraw.Draw(m).rectangle)((1, 1, 2 * w - 2, 2 * h - 2), fill=255)
        im.paste(im.crop(b).resize((3, 3)).resize((2 * w, 2 * h), Image.BICUBIC), b[:2], m.filter(ImageFilter.GaussianBlur(1.5)))
    im.thumbnail((1000, 1000)); q = Image.new('RGB', im.size); q.paste(im); q.save(f'{A}/photos/{i}.webp', quality=74, method=6); out.append({'i': i, 'p': p, 'd': d, 't': t, 'y': y, 'v': verse(i)})
json.dump({'v': 1, 'end': verse('end'), 'p': out}, open(A + '/photos.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(out), sum(os.path.getsize(f'{A}/photos/{o["i"]}.webp') for o in out) // 1024, 'KB')
