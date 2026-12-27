"""The Claude viewer serves only known text/media types to a page, so for the preview the binary map files and label
fonts ride inside JSON as base64. A real host (GitHub Pages) serves the .pmtiles and .pbf files as they are."""
import sys, os, json, base64, glob
APP = sys.argv[1]
man = json.load(open(os.path.join(APP, 'map', 'manifest.json')))
for s in man['sources']:
    p = os.path.join(APP, s['url'])
    if p.endswith('.pmtiles') and os.path.exists(p):
        out = p[:-8] + '.json'
        with open(out, 'w') as f: f.write('{"b64":"' + base64.b64encode(open(p, 'rb').read()).decode() + '"}')
        os.remove(p); s['url'] = s['url'][:-8] + '.json'; s['enc'] = 'b64json'; s['bytes'] = os.path.getsize(out)
json.dump(man, open(os.path.join(APP, 'map', 'manifest.json'), 'w'), separators=(',', ':'))
g = {}
for p in glob.glob(os.path.join(APP, 'glyphs', '*', '*.pbf')):
    g[os.path.basename(os.path.dirname(p)) + '/' + os.path.basename(p)[:-4]] = base64.b64encode(open(p, 'rb').read()).decode()
if g: json.dump(g, open(os.path.join(APP, 'glyphs.json'), 'w'), separators=(',', ':'))
print([(s['id'], round(s['bytes'] / 1e6, 1)) for s in man['sources']], 'glyph sets', len(g))
