#!/usr/bin/env python3
"""Dor's driving words (30.12.2026): each voice message -> a short, clean, equally loud m4a, and its row in voices.json.
usage: python3 tools/voices_nav.py UPLOADS_DIR web/app"""
import sys, glob, json, subprocess, os, tempfile, numpy as np
SRC, APP = sys.argv[1:3]
M = [('d0', '15.04.03', 'עכשיו'), ('d50', '15.04.09', 'בעוד חמישים מטר'), ('d100', '15.04.21', 'בעוד מאה מטר'), ('d200', '15.04.26', 'בעוד מאתיים מטר'), ('d300', '15.04.32', 'בעוד שלוש מאות מטר'), ('d500', '15.04.38', 'בעוד חמש מאות מטר'), ('d1000', '15.04.43', 'בעוד קילומטר'),
 ('tr', '15.04.51', 'ימינה'), ('tl', '15.04.56', 'שמאלה'), ('tr2', '15.05.13', 'ימינה חזק'), ('tl2', '15.05.19', 'שמאלה חזק'), ('rs', '15.05.24', 'בכיכר המשך ישר'), ('rr', '15.05.28', 'בכיכר פנה ימינה'), ('rl', '15.05.34', 'בכיכר פנה שמאלה'), ('ru', '15.05.46', 'בכיכר בצע פניית פרסה'),
 ('er', '15.06.01', 'יציאה מימין'), ('el', '15.06.04', 'יציאה משמאל'), ('kr', '15.06.16', 'נצמדים לימין'), ('kl', '15.06.20', 'נצמדים לשמאל'), ('calc', '15.06.29', 'מחשב מסלול מחדש'), ('byp', '15.06.34', 'יש דרך עוקפת'), ('same', '15.06.41', 'חוזרים באותה דרך')]
SR = 44100
def load(f, af=''):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f] + (['-af', af] if af else []) + ['-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout; return np.frombuffer(r, np.float32).copy()
def loud(a):                                             # the level of the speech itself, without the pauses
    n = SR // 50; e = np.array([np.sqrt((a[i:i + n] ** 2).mean()) for i in range(0, len(a) - n, n)]); return float(np.sqrt((e[e > e.max() * .15] ** 2).mean()))
ref = np.median([loud(load(f'{APP}/voices/dor-{k}.m4a')) for k in ('start', 'off', 'back', 'end')]); rows = []
for k, t, w in M:
    f = glob.glob(f'{SRC}/*2026-12-30_at_{t}.ogg'); assert len(f) == 1, t
    a = load(f[0], 'adeclip,highpass=f=80,afftdn=nr=8:nf=-50'); n = SR // 100; e = np.sqrt(np.convolve(a * a, np.ones(2 * n) / (2 * n), 'same')); on = e > e.max() * .08
    runs, s = [], None                                   # stretches of sound; a click or a rustle far from the words is dropped
    for i in range(0, len(on), n):
        if on[i] and s is None: s = i
        if not on[i] and s is not None: runs.append([s, i]); s = None
    if s is not None: runs.append([s, len(a)])
    runs = [r for r in runs if r[1] - r[0] > .03 * SR]; J = []
    for r in runs:
        if J and r[0] - J[-1][1] < .28 * SR: J[-1][1] = r[1]
        else: J.append(r)
    en = [float((a[x:y] ** 2).sum()) for x, y in J]; keep = [j for j, q in zip(J, en) if q > max(en) * .12 and j[1] - j[0] > .2 * SR]
    x, y = max(0, keep[0][0] - int(.07 * SR)), min(len(a), keep[-1][1] + int(.12 * SR)); b = a[x:y]; g = ref / loud(b); b = np.tanh(b * g * .98 / .95) * .95 if abs(b * g).max() > .95 else b * g
    q = int(.02 * SR); b[:q] *= np.linspace(0, 1, q); b[-q * 2:] *= np.linspace(1, 0, q * 2); out = f'{APP}/voices/dor-{k}.m4a'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', out], input=b.astype(np.float32).tobytes(), check=True)
    rows.append({'k': 'n:' + k, 'w': 'דור', 'h': 'הנחיות נהיגה', 'f': f'dor-{k}.m4a', 't': w, 's': round(len(b) / SR, 1)}); print(k, w, round(len(b) / SR, 2), 'pieces', len(J), 'kept', len(keep), 'gain %.2f' % g, os.path.getsize(out))
j = json.load(open(f'{APP}/voices.json')); j['v'] = [x for x in j['v'] if not x['k'].startswith('n:')] + rows; json.dump(j, open(f'{APP}/voices.json', 'w'), ensure_ascii=False, separators=(',', ':'))
