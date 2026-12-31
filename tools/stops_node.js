// A reported block is gone round. node tools/stops_node.js build/site_map [n]     random ways, a block in the middle of each: the new way does not pass it, or there is none.
const fs = require('fs'), path = require('path'), R = require(path.resolve(__dirname, '../web/app/router.js')), dir = process.argv[2], N = +(process.argv[3] || 150), man = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
R.init(man.graph); man.graph.bands.forEach((b, i) => { const buf = fs.readFileSync(path.join(dir, path.basename(b.url))); R.add(i, buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength)); });
let z = 7; const rnd = () => (z = (z * 48271) % 2147483647) / 2147483647, hav = (a, b) => Math.hypot((a[0] - b[0]) * 95000, (a[1] - b[1]) * 110600);
const near = (pts, p) => { let d = 1e9; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], kx = 95000, ky = 110600, ax = (a[0] - p[0]) * kx, ay = (a[1] - p[1]) * ky, dx = (b[0] - a[0]) * kx, dy = (b[1] - a[1]) * ky, q = dx * dx + dy * dy, t = q ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / q)) : 0; d = Math.min(d, Math.hypot(ax + t * dx, ay + t * dy)); } return d; };
let n = 0, gone = 0, none = 0, bad = 0, more = [], ms = [], start = 0, sbad = 0;
while (n < N) {
  const a = [34.7 + rnd() * .6, 30.2 + rnd() * 2.6], b = [a[0] + (rnd() - .5) * .3, a[1] + (rnd() - .5) * .3], A = R.snap(a, 1500), B = R.snap(b, 1500); if (!A || !B) continue; const w = R.route(A, B, { time: true }); if (!w || w.m < 1500) continue; n++;
  const p = w.pts[w.pts.length >> 1], S = R.stops([p]); if (!S.size) { bad++; continue; } const t = Date.now(), v = R.route(A, B, { time: true, stop: S, maxPops: 6e6 }); ms.push(Date.now() - t); if (!v) { none++; continue; }
  const d = near(v.pts, p); if (d < 1.5 && !v.pts.some((q, i) => hav(q, p) < 1.5 && i)) bad++; if (v.keys.slice(1, -1).some(k => S.has(k))) { bad++; console.log('passes the block', p); } gone++; more.push(v.cost / w.cost);
  // the vehicle stands at the block and looks ahead: the way leaves backwards, or by another road
  const s = w.pts[Math.min(3, w.pts.length - 2)], q = w.pts[Math.min(4, w.pts.length - 1)], X = R.snap(s, 30), S2 = R.stops([s]), face = Math.atan2((q[0] - s[0]) * .857, q[1] - s[1]) * 180 / Math.PI, u = X && R.route(X, B, { time: true, stop: S2, face }); if (u && u.pts.length > 1 && hav(s, q) > 25) { start++; const c = u.pts.find(e => hav(e, s) > 8) || u.pts[1], g = Math.atan2((c[0] - s[0]) * .857, c[1] - s[1]) * 180 / Math.PI, df = Math.abs((g - face + 540) % 360 - 180); if (df < 45 && u.keys[0] === w.keys[0]) { sbad++; } }
}
more.sort((a, b) => a - b); ms.sort((a, b) => a - b);
console.log(JSON.stringify({ n, gone, none, bad, start, sbad, dearer_median: +more[more.length >> 1].toFixed(2), ms_median: ms[ms.length >> 1], ms_max: ms[ms.length - 1] })); process.exit(bad ? 1 : 0);
