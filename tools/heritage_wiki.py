#!/usr/bin/env python3
"""A link to the Hebrew Wikipedia article about the very site a biblical place is shown at. usage: python3 tools/heritage_wiki.py web/app/heritage.json   (after moments.py)
The list was made on 31.12.2026: 12,500 articles that carry coordinates in Israel (Wikidata, CC0) were compared with our places. An article came in only when it lies within about 700 metres of our point and speaks of the same site; then each was read by its first line.
Only a link is shown. Nothing of the article's words is copied (they are under CC BY-SA 4.0)."""
import sys, json, os
F = sys.argv[1]; W = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'heritage_wiki.json'), encoding='utf-8')); d = json.load(open(F, encoding='utf-8')); n = 0
for p in d['places']:
    p.pop('wk', None)
    if p['id'] in W: p['wk'] = W[p['id']]; n += 1
json.dump(d, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(n, 'links')
