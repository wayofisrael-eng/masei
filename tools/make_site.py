# Builds the hosted site (GitHub Pages) from the app's source folder: binary map files read in ranges, a service worker
# that keeps the app's own files for use without reception, a web manifest and icons.
# usage: python3 -I tools/make_site.py web/app build/site_map OUT_DIR [routes.json]
# The routes file is optional on purpose: routes go to a public address only when their owner says so.
import sys, os, json, shutil, hashlib, re
src, mapdir, out = sys.argv[1:4]; routes = sys.argv[4] if len(sys.argv) > 4 else None
SHELL_FILES = ['index.html', 'app.css', 'app.js', 'terms.js', 'prayer.json', 'terrain.json', 'catalog.json', 'lines.json', 'heritage.json', 'details.json', 'stories.json', 'climbs.json', 'spots.json', 'rescues.json', 'alerts.json', 'voices.json', 'water.json', 'services.json', 'flags.json', 'geo.js', 'mapstyle.js', 'router.js', 'far.json', 'openwater.json', 'exits.json', 'steep.bin', 'trips.json', 'photos.json', 'search.json', 'streets.json', 'glyphs.json', 'licenses.txt', 'logo.svg', 'logo-dark.svg']
os.makedirs(out, exist_ok=True)
for d in ('fonts', 'vendor', 'map', 'icons'): os.makedirs(os.path.join(out, d), exist_ok=True)
for f in SHELL_FILES:
    if f != 'index.html': shutil.copyfile(os.path.join(src, f), os.path.join(out, f))
for d in ('fonts', 'vendor'):
    for f in sorted(os.listdir(os.path.join(src, d))): shutil.copyfile(os.path.join(src, d, f), os.path.join(out, d, f)); SHELL_FILES.append(d + '/' + f)
shutil.rmtree(os.path.join(out, 'voices'), ignore_errors=True)       # only recordings that voices.json names go out, and they are kept for use without reception
for x in json.load(open(os.path.join(src, 'voices.json'), encoding='utf-8'))['v']: os.makedirs(os.path.join(out, 'voices'), exist_ok=True); shutil.copyfile(os.path.join(src, 'voices', x['f']), os.path.join(out, 'voices', x['f'])); SHELL_FILES.append('voices/' + x['f'])
shutil.rmtree(os.path.join(out, 'photos'), ignore_errors=True); os.makedirs(os.path.join(out, 'photos'))
for x in json.load(open(os.path.join(src, 'photos.json'), encoding='utf-8'))['p']: shutil.copyfile(os.path.join(src, 'photos', x['i'] + '.webp'), os.path.join(out, 'photos', x['i'] + '.webp')); SHELL_FILES.append('photos/' + x['i'] + '.webp')
html = open(os.path.join(src, 'index.html'), encoding='utf-8').read()
html = re.sub(r'<meta name="claude:search"[^>]*>\n?', '', html)
html = html.replace('<title>מסעי: ניווט שטח (אב-טיפוס)</title>', '<title>ידיעת דרך · מסעי: ניווט שטח 4X4</title>')
URL = 'https://wayofisrael-eng.github.io/masei/'
head = '''<meta name="robots" content="noindex">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' blob: 'wasm-unsafe-eval'; worker-src 'self' blob:; child-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://2aej9317wf.execute-api.il-central-1.amazonaws.com https://masei-media-223271593035.s3.il-central-1.amazonaws.com; media-src 'self' data: blob: https://2aej9317wf.execute-api.il-central-1.amazonaws.com https://masei-media-223271593035.s3.il-central-1.amazonaws.com; font-src 'self'; connect-src 'self' data: blob: https://api.open-meteo.com https://2aej9317wf.execute-api.il-central-1.amazonaws.com https://masei-media-223271593035.s3.il-central-1.amazonaws.com; object-src 'none'; base-uri 'self'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta property="og:type" content="website">
<meta property="og:site_name" content="ידיעת דרך · מסעי">
<meta property="og:title" content="ידיעת דרך · מסעי: ניווט שטח לרכבי 4X4">
<meta property="og:description" content="מפת שטח של כל הארץ, דרכי עפר לפי דירוג, נקודות ציון וניווט גם בלי קליטה. של עמותת ידיעת דרך ישראל.">
<meta property="og:url" content="''' + URL + '''">
<meta property="og:image" content="''' + URL + '''icons/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="he_IL">
<meta name="twitter:card" content="summary_large_image">
<meta name="description" content="מסעי: ניווט שטח לרכבי 4X4, של עמותת ידיעת דרך ישראל. גרסת ניסוי.">
<meta name="theme-color" content="#13204A">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="ידיעת דרך">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
'''
assert '<link rel="icon"' in html
html = html.replace('<link rel="icon"', head + '<link rel="icon"', 1)
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(html)
json.dump(json.load(open(routes, encoding='utf-8')) if routes else [], open(os.path.join(out, 'routes.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
SHELL_FILES.append('routes.json')
man = json.load(open(os.path.join(mapdir, 'manifest.json')))
for s in man['sources']:
    shutil.copyfile(os.path.join(mapdir, os.path.basename(s['url'])), os.path.join(out, s['url']))
    assert os.path.getsize(os.path.join(out, s['url'])) == s['bytes']
for g in (man.get('graph') or {}).get('bands', []):                 # the road network of each region, for the route planner (not part of the shell: fetched when planning)
    shutil.copyfile(os.path.join(mapdir, os.path.basename(g['url'])), os.path.join(out, g['url']))
    assert os.path.getsize(os.path.join(out, g['url'])) == g['bytes']
shutil.copyfile(os.path.join(src, 'houses.json'), os.path.join(out, 'houses.json'))          # the house numbers: not part of the shell, fetched when a number is first searched for
shutil.copytree(os.path.join(src, 'welcome'), os.path.join(out, 'welcome'), dirs_exist_ok=True)      # the introduction page: not kept on phones, always from the network
shutil.copytree(os.path.join(src, 'rs'), os.path.join(out, 'rs'), dirs_exist_ok=True)      # photos of rescues: from the network, when the screen is opened
shutil.rmtree(os.path.join(out, 'spots'), ignore_errors=True); shutil.copytree(os.path.join(src, 'spots'), os.path.join(out, 'spots'))      # our pictures of places: from the network, when a place is opened
shutil.copyfile(os.path.join(src, 'admin.js'), os.path.join(out, 'admin.js'))                 # the approval page: not part of the app and not kept on phones
open(os.path.join(out, 'admin.html'), 'w', encoding='utf-8').write(open(os.path.join(src, 'admin.html'), encoding='utf-8').read().replace('SERVER', 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pages; pages.build(src, out, 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'); shutil.copyfile(os.path.join(src, 'delete.js'), os.path.join(out, 'delete.js'))      # privacy, accessibility, deletion: always from the network
json.dump(man, open(os.path.join(out, 'map', 'manifest.json'), 'w'), separators=(',', ':'))
SHELL_FILES.append('map/manifest.json')
web = {"name": "ידיעת דרך · מסעי", "short_name": "ידיעת דרך", "lang": "he", "dir": "rtl", "start_url": "./", "scope": "./", "display": "standalone", "background_color": "#FFFFFF", "theme_color": "#13204A",
       "description": "ניווט שטח לרכבי 4X4, של עמותת ידיעת דרך ישראל.",
       "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"}, {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                 {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
json.dump(web, open(os.path.join(out, 'manifest.webmanifest'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
SHELL_FILES.append('manifest.webmanifest')
for f in ('icon-192.png', 'icon-512.png', 'icon-maskable-512.png', 'apple-touch-icon.png', 'og.png'):
    p = os.path.join(src, '..', 'icons', f)
    if os.path.exists(p): shutil.copyfile(p, os.path.join(out, 'icons', f)); SHELL_FILES.append('icons/' + f)
open(os.path.join(out, '.nojekyll'), 'w').close()
h = hashlib.sha256()
for f in sorted(SHELL_FILES): h.update(f.encode()); h.update(open(os.path.join(out, f), 'rb').read())
version = h.hexdigest()[:12]
sw = '''// Masei service worker. It keeps the app's own files, so the app opens without reception.
// Map files are not kept here: the app saves each region itself when the user asks, and reads it from the device.
const VERSION = %s, CACHE = 'masei-shell-' + VERSION;
const SHELL = %s;
self.addEventListener('install', e => e.waitUntil((async () => {
  const c = await caches.open(CACHE); await c.addAll(['./'].concat(SHELL).map(u => new Request(u, { cache: 'reload' })));
  // A phone that keeps an older version gets the app's own page at the introduction page's address, and it breaks there. When that page is open, this version takes over at once and opens it again; an app that is open beside it goes on as it is, and is not reloaded.
  const cs = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
  if (cs.some(x => new URL(x.url).pathname.includes('/welcome'))) await self.skipWaiting();
  // versions 0.14 and 0.15 could not open again once a shared report was kept on the phone: this version takes over from them at once, without waiting to be asked
  if ((await caches.keys()).some(k => ['masei-shell-604a424579e1', 'masei-shell-be5f84d640a1'].includes(k))) await self.skipWaiting();
})()));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('masei-shell-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()).then(async () => {
  for (const c of await self.clients.matchAll({ type: 'window' })) if (new URL(c.url).pathname.includes('/welcome')) c.navigate(c.url).catch(() => {});
})));
self.addEventListener('message', e => { if (e.data === 'skip') self.skipWaiting(); });   // a new version waits until the user asks for it: never in the middle of a drive
// A notice: the message itself is empty. The phone asks our server what it is, with its own key, and shows it.
self.addEventListener('push', e => e.waitUntil((async () => {
  let q = []; try { const r = await (await caches.open('masei-push')).match('push-id'), k = r && await r.json(); if (k && /^https:/.test(k.s)) { const a = await fetch(k.s + '/push', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ a: 'get', i: k.i, tok: k.tok }), credentials: 'omit', referrerPolicy: 'no-referrer' }); if (a.ok) q = (await a.json()).q || []; } } catch (x) { /* no reception right now */ }
  if (!q.length) q = [{ k: 'x', a: 'יש עדכון במסעי', b: 'נוגעים כדי לראות.', u: './#news' }];
  for (const m of q.slice(-3)) await self.registration.showNotification(String(m.a).slice(0, 80), { body: String(m.b).slice(0, 160), tag: 'masei-' + m.k, icon: 'icons/icon-192.png', badge: 'icons/icon-192.png', lang: 'he', dir: 'rtl', data: { u: /^\.\/#[a-z]+$/.test(m.u) ? m.u : './' } });
})()));
self.addEventListener('notificationclick', e => { e.notification.close(); const u = new URL((e.notification.data || {}).u || './', self.registration.scope).href; e.waitUntil((async () => {
  for (const c of await self.clients.matchAll({ type: 'window', includeUncontrolled: true })) if (c.url.startsWith(self.registration.scope) && !/\/(welcome|admin|masa)/.test(c.url)) { try { await c.focus(); return void c.postMessage({ go: new URL(u).hash }); } catch (x) { /* that window cannot come forward */ } }
  await self.clients.openWindow(u);
})()); });
self.addEventListener('fetch', e => {
  const req = e.request; if (req.method !== 'GET') return;
  const url = new URL(req.url), scope = new URL(self.registration.scope);
  if (url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return;
  const rel = url.pathname.slice(scope.pathname.length);
  if (rel === 'admin.html' || rel.startsWith('welcome') || /^(privacy|accessibility|delete)\.(html|js)$/.test(rel)) return;                  // the approval page always comes from the network
  if (req.mode === 'navigate') { e.respondWith(caches.open(CACHE).then(c => c.match('./')).then(r => r || fetch(req))); return; }
  if (!SHELL.includes(rel)) return;                 // map files and everything else go straight to the network
  e.respondWith(caches.open(CACHE).then(c => c.match(rel)).then(r => r || fetch(req)));
});
''' % (json.dumps(version), json.dumps(sorted(SHELL_FILES)))
open(os.path.join(out, 'sw.js'), 'w', encoding='utf-8').write(sw)
tot = sum(os.path.getsize(os.path.join(out, f)) for f in SHELL_FILES)
print('site', out, '| version', version, '| shell files', len(SHELL_FILES), round(tot / 1e6, 2), 'MB | map', round(sum(s['bytes'] for s in man['sources']) / 1e6, 1), 'MB | routes', 'from ' + routes if routes else 'none')
