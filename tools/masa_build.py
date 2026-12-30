#!/usr/bin/env python3
"""The journey page of the game: masa_build.py OUT_FILE. One file with everything in it, so that it opens again with no reception."""
import sys, os, json, base64
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web'); h = open(W + '/masa/masa.html', encoding='utf-8').read()
F = [('Rubik', 400, 'rubik-hebrew-400-normal', 'U+0590-05FF,U+200C-2010,U+20AA,U+FB1D-FB4F'), ('Rubik', 400, 'rubik-latin-400-normal', 'U+0000-00FF,U+2000-206F'), ('Rubik', 700, 'rubik-hebrew-700-normal', 'U+0590-05FF,U+200C-2010,U+20AA,U+FB1D-FB4F'), ('Rubik', 700, 'rubik-latin-700-normal', 'U+0000-00FF,U+2000-206F'), ('Karantina', 700, 'karantina-hebrew-700-normal', 'U+0590-05FF,U+200C-2010,U+20AA,U+FB1D-FB4F'), ('Karantina', 700, 'karantina-latin-700-normal', 'U+0000-00FF,U+2000-206F')]
css = ''.join(f"@font-face{{font-family:{n};font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode(open(f'{W}/app/fonts/{f}.woff2','rb').read()).decode()}) format('woff2');unicode-range:{u}}}" for n, w, f, u in F)
P = [{k: x[k] for k in ('n', 'h', 'p', 'r', 'x', 'k')} for x in json.load(open(W + '/app/heritage.json', encoding='utf-8'))['places'] if x.get('k') and len(x['x']) < 260]
for p in P: assert 0 <= p['k'][0] < p['k'][1] <= len(p['x']), p['n']
h = h.replace('/*FONTS*/', css).replace('/*DATA*/', 'const DATA=' + json.dumps(P, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') + ';const TALES=' + json.dumps([{k: s[k] for k in ('n', 'p', 't')} for s in json.load(open(W + '/app/stories.json', encoding='utf-8'))['s']], ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')).replace('SERVER', 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com')
open(sys.argv[1], 'w', encoding='utf-8').write(h); print(len(P), 'places', len(h.encode()) // 1024, 'KB')
