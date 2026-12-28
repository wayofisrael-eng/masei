// Fills the holes in the lines of named roads by the road network of the open map (the same one the planner uses). stdin: items, stdout: items.
// A hole is filled only where the way along the roads is about as short as the hole itself; otherwise it stays a hole, and the app says so.
const fs = require('fs'), path = require('path'), R = require(path.join(__dirname, '../web/app/router.js')), dir = process.argv[2];
const man = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'))); R.init(man.graph);
man.graph.bands.forEach((b, i) => { const u = fs.readFileSync(path.join(dir, path.basename(b.url))); R.add(i, u.buffer.slice(u.byteOffset, u.byteOffset + u.length)); });
const hav = (a, b) => 111195 * Math.hypot((a[0] - b[0]) * Math.cos(a[1] * Math.PI / 180), a[1] - b[1]), len = p => p.reduce((s, q, i) => i ? s + hav(p[i - 1], q) : 0, 0);
const items = JSON.parse(fs.readFileSync(0)); let filled = 0, left = 0, cut = 0;
for (const it of items) {
  if (!it.g || it.g.length < 2 || it.t !== 'road') continue;
  let out = [it.g[0]]; it.fill = 0;
  for (const p of it.g.slice(1)) {
    const last = out[out.length - 1], a = last[last.length - 1], b = p[0], d = hav(a, b), sa = R.snap(a, 30), sb = R.snap(b, 30), w = sa && sb ? R.route(sa, sb, { maxPops: 60000 }) : null;
    if (w && w.m <= d * 1.7 + 150) { out[out.length - 1] = last.concat(w.pts, p); it.fill += w.m; filled++; } else { out.push(p); left++; }
  }
  // a piece that a long hole separates from the rest is another road of the same name
  while (out.length > 1) { const s = len(out[0]), e = len(out[out.length - 1]), side = s < e ? 0 : out.length - 1, hole = side ? hav(out[side - 1][out[side - 1].length - 1], out[side][0]) : hav(out[0][out[0].length - 1], out[1][0]); if (hole > Math.max(800, Math.min(s, e))) { out.splice(side, 1); cut++; } else break; }
  it.g = out; it.km = Math.round(out.reduce((x, p) => x + len(p), 0) / 100) / 10; it.fill = Math.round(it.fill);
}
process.stderr.write(`holes filled ${filled}, left ${left}, far pieces dropped ${cut}\n`); process.stdout.write(JSON.stringify(items));
