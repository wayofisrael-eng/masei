// Masei service worker. It keeps the app's own files, so the app opens without reception.
// Map files are not kept here: the app saves each region itself when the user asks, and reads it from the device.
const VERSION = "082ebd452e68", CACHE = 'masei-shell-' + VERSION;
const SHELL = ["alerts.json", "app.css", "app.js", "catalog.json", "climbs.json", "details.json", "exits.json", "far.json", "flags.json", "fonts/karantina-hebrew-700-normal.woff2", "fonts/karantina-latin-700-normal.woff2", "fonts/rubik-hebrew-400-normal.woff2", "fonts/rubik-hebrew-500-normal.woff2", "fonts/rubik-hebrew-700-normal.woff2", "fonts/rubik-latin-400-normal.woff2", "fonts/rubik-latin-500-normal.woff2", "fonts/rubik-latin-700-normal.woff2", "geo.js", "glyphs.json", "heritage.json", "icons/apple-touch-icon.png", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/og.png", "index.html", "licenses.txt", "lines.json", "logo-dark.svg", "logo.svg", "manifest.webmanifest", "map/manifest.json", "mapstyle.js", "openwater.json", "photos.json", "photos/bend.webp", "photos/boker.webp", "photos/boulders.webp", "photos/canyon.webp", "photos/cliffs.webp", "photos/convoy.webp", "photos/descent.webp", "photos/gorge.webp", "photos/lookout.webp", "photos/prado.webp", "photos/siddur.webp", "photos/sunset.webp", "photos/wadi.webp", "photos/white.webp", "prayer.json", "rescues.json", "router.js", "routes.json", "search.json", "services.json", "spots.json", "steep.bin", "stories.json", "streets.json", "terms.js", "terrain.json", "trips.json", "vendor/maplibre-gl.css", "vendor/maplibre-gl.js", "vendor/pmtiles.js", "vendor/rtl-text.js", "voices.json", "voices/dor-air.m4a", "voices/dor-akrabim.m4a", "voices/dor-back.m4a", "voices/dor-before.m4a", "voices/dor-byp.m4a", "voices/dor-calc.m4a", "voices/dor-d0.m4a", "voices/dor-d100.m4a", "voices/dor-d1000.m4a", "voices/dor-d200.m4a", "voices/dor-d300.m4a", "voices/dor-d50.m4a", "voices/dor-d500.m4a", "voices/dor-el.m4a", "voices/dor-end.m4a", "voices/dor-er.m4a", "voices/dor-grade.m4a", "voices/dor-help.m4a", "voices/dor-join.m4a", "voices/dor-kids.m4a", "voices/dor-kl.m4a", "voices/dor-kr.m4a", "voices/dor-off.m4a", "voices/dor-rl.m4a", "voices/dor-rr.m4a", "voices/dor-rs.m4a", "voices/dor-ru.m4a", "voices/dor-same.m4a", "voices/dor-sand.m4a", "voices/dor-start.m4a", "voices/dor-tl.m4a", "voices/dor-tl2.m4a", "voices/dor-tr.m4a", "voices/dor-tr2.m4a", "water.json"];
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
