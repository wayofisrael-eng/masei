// Step 2 of 3: many possible drives through named places, along the dirt roads of the open map. usage: node tools/tours_find.js build/site/map /tmp/rt
const fs = require('fs'), path = require('path'), R = require(path.resolve(__dirname, '../web/app/router.js'));
const dir = process.argv[2], T = process.argv[3], man = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8')), J = JSON.parse(fs.readFileSync(path.join(T, 'pois.json'), 'utf8'));
R.init(man.graph); man.graph.bands.forEach((b, i) => { const u = fs.readFileSync(path.join(dir, path.basename(b.url))); R.add(i, u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength)); });
let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const km = (a, b) => Math.hypot((a[0] - b[0]) * 111.32 * Math.cos(a[1] * Math.PI / 180), (a[1] - b[1]) * 110.57);
const P = []; for (const q of J.p) { const s = R.snap([q[2], q[3]], 150); if (s) P.push({ n: q[0], k: q[1], p: [q[2], q[3]], w: q[4], s, off: s.d }); }
const S = []; for (const q of J.s) { const s = R.snap([q[2], q[3]], 250); if (s && s.cls >= 1) S.push({ n: q[0], k: q[1], p: [q[2], q[3]], s }); }
console.log('places near a road', P.length, 'starts', S.length);
const COST = (c, g) => c === 0 ? [1, 1, 1, 1, 1.4, 3, 1, 1][g] : c === 1 ? 2.2 : c === 2 ? 1.6 : c <= 3 ? 2.6 : 5;
function drive(ps) {
  const used = new Set(), pts = [], parts = []; let rep = 0, m = 0;
  for (let i = 1; i < ps.length; i++) {
    const r = R.route(ps[i - 1].s, ps[i].s, { maxPops: 60000, mul: (c, g, k) => COST(c, g) * (used.has(k) ? 4 : 1) }); if (!r) return null;
    r.parts.forEach((q, j) => { m += q[0]; if (used.has(r.keys[j])) rep += q[0]; parts.push(q); }); r.keys.forEach(k => used.add(k));
    for (const p of r.pts) { const l = pts[pts.length - 1]; if (!l || l[0] !== p[0] || l[1] !== p[1]) pts.push(p); }
    if (m > 75000) return null;
  }
  let dirt = 0, big = 0, g = [0, 0, 0, 0, 0, 0, 0, 0]; for (const q of parts) { if (q[1] === 0) { dirt += q[0]; g[q[2]] += q[0]; } if (q[1] >= 4) big += q[0]; }
  return { pts, m, dirt: dirt / m, big: big / m, rep: rep / m, g };
}
const out = [], cells = {}; for (const s of S) { const c = Math.floor(s.p[0] / .11) + ':' + Math.floor(s.p[1] / .1); (cells[c] = cells[c] || []).push(s); }
const t0 = Date.now(); let tried = 0;
for (const c in cells) {
  const L = cells[c], got = [];
  for (let i = 0; i < (c.split(':')[1] < 312 ? 260 : 140); i++) {
    const s = L[Math.floor(rnd() * L.length)], des = s.p[1] < 31.25, rad = 4 + rnd() * (des ? 14 : 8), near = P.filter(q => { const d = km(s.p, q.p); return d > 1 && d < rad; }); if (near.length < 3) continue;
    const n = 3 + Math.floor(rnd() * 3), pick = [];
    for (let t = 0; t < 40 && pick.length < n; t++) { const q = near[Math.floor(rnd() * near.length)]; if (rnd() * 7 < q.w && pick.every(x => km(x.p, q.p) > 1.2 && x.n !== q.n)) pick.push(q); }
    if (pick.length < 3) continue; const loop = rnd() < .6;
    let ord; if (loop) { const cx = [s, ...pick].reduce((a, q) => [a[0] + q.p[0] / (pick.length + 1), a[1] + q.p[1] / (pick.length + 1)], [0, 0]), an = q => Math.atan2(q.p[1] - cx[1], q.p[0] - cx[0]), a0 = an(s); ord = pick.slice().sort((a, b) => ((an(a) - a0 + 12.566) % 6.2832) - ((an(b) - a0 + 12.566) % 6.2832)); ord = [s, ...ord, s]; }
    else { const e = L[Math.floor(rnd() * L.length)], all = S.filter(x => km(x.p, s.p) > 5 && km(x.p, s.p) < 16); const z = all.length ? all[Math.floor(rnd() * all.length)] : e, ux = z.p[0] - s.p[0], uy = z.p[1] - s.p[1]; ord = [s, ...pick.sort((a, b) => (a.p[0] - b.p[0]) * ux + (a.p[1] - b.p[1]) * uy), z]; }
    tried++; const r = drive(ord); if (!r || r.m < 9000 || r.m > (des ? 65000 : 42000) || r.dirt < (des ? .6 : .7) || r.big > .1 || r.rep > (des ? .3 : .14)) continue;
    const w = pick.reduce((a, q) => a + q.w, 0);
    got.push({ s: s.n, sk: s.k, e: ord[ord.length - 1].n, loop, stops: ord.slice(1, -1).map(q => [q.n, q.k, q.p, Math.round(q.off), q.w]), km: +(r.m / 1000).toFixed(1), dirt: +r.dirt.toFixed(2), rep: +r.rep.toFixed(2), big: +r.big.toFixed(2), g: r.g.map(x => +(x / r.m).toFixed(2)), score: w * 1 + r.dirt * 6 - r.rep * 14 - r.big * 10 + (loop ? 2 : 0), pts: r.pts });
  }
  got.sort((a, b) => b.score - a.score); out.push(...got.slice(0, 14));
}
fs.writeFileSync(path.join(T, 'cand.json'), JSON.stringify(out)); console.log('tried', tried, 'kept', out.length, Math.round((Date.now() - t0) / 1000) + 's');
