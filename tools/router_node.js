// Runs web/app/router.js under Node on the built road network files. usage: node tools/router_node.js build/site_map queries.json > results.json
// queries: [[lonA, latA, lonB, latB], ...]   results: per query { a, b (the snaps), m, n, pops, ms, pts? }
const fs = require('fs'), path = require('path');
const R = require(path.resolve(__dirname, '../web/app/router.js'));
const dir = process.argv[2], Q = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), keep = process.argv[4] === 'pts';
const man = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
R.init(man.graph);
const t0 = Date.now();
man.graph.bands.forEach((b, i) => { const buf = fs.readFileSync(path.join(dir, path.basename(b.url))); R.add(i, buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength)); });
const loadMs = Date.now() - t0, out = [];
for (const q of Q) {
  const t = process.hrtime.bigint(), a = R.snap([q[0], q[1]], q[4] || 60), b = R.snap([q[2], q[3]], q[4] || 60), ts = Number(process.hrtime.bigint() - t) / 1e6;
  const t1 = process.hrtime.bigint(), r = a && b ? R.route(a, b) : null, tr = Number(process.hrtime.bigint() - t1) / 1e6;
  // the quickest way (0.11): its cost and length, and what the shortest way would cost when counted the same way
  const SPEED = [0, 35, 20, 55, 65, 75, 85, 100], TRACK = [22, 35, 30, 22, 15, 10, 22, 22], fac = (c, g) => 100 / (c ? SPEED[c] : TRACK[g]);
  const t2 = process.hrtime.bigint(), rt = a && b ? R.route(a, b, { time: true }) : null, tt = Number(process.hrtime.bigint() - t2) / 1e6;
  const costOf = x => x.parts.reduce((s, q) => s + q[0] * fac(q[1], q[2]), 0);
  const slim = s => s && { b: s.b, e: s.e, along: +s.along.toFixed(2), len: +s.len.toFixed(1), d: +s.d.toFixed(2), p: s.p };
  out.push({ a: slim(a), b: slim(b), m: r ? +r.m.toFixed(2) : null, n: r ? r.pts.length : 0, pops: r ? r.pops || 0 : 0, snapMs: +ts.toFixed(2), routeMs: +tr.toFixed(2), tc: rt ? +rt.cost.toFixed(2) : null, tm: rt ? +rt.m.toFixed(2) : null, tsum: rt ? +costOf(rt).toFixed(2) : null, mc: r ? +costOf(r).toFixed(2) : null, msum: r ? +r.parts.reduce((s, q) => s + q[0], 0).toFixed(2) : null, timeMs: +tt.toFixed(2), pts: keep && r ? r.pts : undefined });
}
process.stdout.write(JSON.stringify({ loadMs, mem: Math.round(process.memoryUsage().rss / 1e6), out }));
