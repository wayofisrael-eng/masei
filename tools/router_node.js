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
  const slim = s => s && { b: s.b, e: s.e, along: +s.along.toFixed(2), len: +s.len.toFixed(1), d: +s.d.toFixed(2), p: s.p };
  out.push({ a: slim(a), b: slim(b), m: r ? +r.m.toFixed(2) : null, n: r ? r.pts.length : 0, pops: r ? r.pops || 0 : 0, snapMs: +ts.toFixed(2), routeMs: +tr.toFixed(2), pts: keep && r ? r.pts : undefined });
}
process.stdout.write(JSON.stringify({ loadMs, mem: Math.round(process.memoryUsage().rss / 1e6), out }));
