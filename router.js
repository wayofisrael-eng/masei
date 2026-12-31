// Masei: the road network of the open map, for "snap to roads" in the route planner.
// One file per map region (tools/routing.py writes them). Everything runs on the device: no request leaves it.
//   ROUTER.init(manifest.graph)          the list of regions
//   ROUTER.need(lat1, lat2)              which regions a leg between two latitudes may touch
//   ROUTER.add(i, arrayBuffer)           one region's file
//   ROUTER.snap([lon, lat], metres)      the nearest point on a road a car may drive, or null
//   ROUTER.route(a, b)                   the shortest way along the roads between two snapped points: { pts, m } or null
//   ROUTER.route(a, b, { time: true })   the quickest way instead: every road counts by its class, a dirt track by its grade.
//                                        The answer also holds parts: [[metres, class, grade], ...] in travel order.
//   ROUTER.road(a)                       the whole dirt road that a snapped point stands on: { pts, m, ends: ['road'|'end'|'fork'|'gate'|'loop'|'far', ...] } or null
(function (root) {
  'use strict';
  const K = 1e5, MY = 1.1057;                          // coordinates are integers of 1e-5 degree; one unit of latitude is about 1.1057 m
  let meta = null, epoch = 0;
  const bands = [];
  const mx = y => 1.11320 * Math.cos(y / K * Math.PI / 180);            // metres in one unit of longitude at this latitude

  function init(graph) { meta = graph && graph.v === 1 && graph.bands ? graph : null; bands.length = 0; if (meta) meta.bands.forEach(() => bands.push(null)); return !!meta; }
  const ready = () => !!meta;
  const has = i => !!bands[i];
  function need(lat1, lat2, margin) {
    if (!meta) return [];
    const m = margin == null ? 0.08 : margin, s = Math.min(lat1, lat2) - m, n = Math.max(lat1, lat2) + m, out = [];
    meta.bands.forEach((b, i) => { if (b.north > s && b.south < n) out.push(i); });
    return out;
  }

  function add(i, buf) {
    const u8 = new Uint8Array(buf), dv = new DataView(buf);
    if (u8.length < 22 || String.fromCharCode(u8[0], u8[1], u8[2], u8[3]) !== 'MSG1' || dv.getUint16(4, true) !== 1) throw new Error('not a road network file');
    const n = dv.getUint32(6, true), base = dv.getUint32(10, true), E = dv.getUint32(14, true), mb = meta && meta.bands[i];
    if (mb && ((mb.n != null && mb.n !== n) || (mb.base != null && mb.base !== base) || (mb.edges != null && mb.edges !== E) || (meta.nodes != null && meta.nodes !== dv.getUint32(18, true)))) throw new Error('a road network file of another build');
    let p = 22;
    const uv = () => { let r = 0, s = 0, b; do { b = u8[p++]; r += (b & 127) * Math.pow(2, s); s += 7; } while (b & 128); return r; };
    const zz = () => { const v = uv(); return v % 2 ? -(v + 1) / 2 : v / 2; };
    const x = new Int32Array(n), y = new Int32Array(n), blocked = new Uint8Array(n);
    let px = 0, py = 0;
    for (let k = 0; k < n; k++) { px += zz(); py += zz(); x[k] = px; y[k] = py; }
    for (let c = uv(), q = 0; c > 0; c--) { q += uv(); blocked[q] = 1; }
    const eFrom = new Int32Array(E), eTo = new Int32Array(E), eFlags = new Uint8Array(E), eLen = new Float32Array(E), eOff = new Uint32Array(E), eN = new Uint16Array(E), box = new Int32Array(4 * E);
    const deg = new Uint32Array(n + 1);
    let f = 0;
    for (let e = 0; e < E; e++) {
      f += uv(); const to = base + f + zz(); eFrom[e] = f; eTo[e] = to; eFlags[e] = u8[p++]; eLen[e] = uv() / 10;
      const cnt = uv(), foreign = to < base || to >= base + n; eN[e] = cnt; eOff[e] = p;
      let cx = x[f], cy = y[f], x0 = cx, y0 = cy, x1 = cx, y1 = cy;
      for (let k = cnt + (foreign ? 1 : 0); k > 0; k--) { cx += zz(); cy += zz(); if (cx < x0) x0 = cx; else if (cx > x1) x1 = cx; if (cy < y0) y0 = cy; else if (cy > y1) y1 = cy; }
      if (!foreign) { const t = to - base; cx = x[t]; cy = y[t]; if (cx < x0) x0 = cx; else if (cx > x1) x1 = cx; if (cy < y0) y0 = cy; else if (cy > y1) y1 = cy; deg[t + 1]++; }
      box[4 * e] = x0; box[4 * e + 1] = y0; box[4 * e + 2] = x1; box[4 * e + 3] = y1; deg[f + 1]++;
    }
    if (p !== u8.length) throw new Error('road network file is cut');
    for (let k = 0; k < n; k++) deg[k + 1] += deg[k];
    const adj = new Int32Array(deg[n]), fill = deg.slice(0, n);
    for (let e = 0; e < E; e++) { adj[fill[eFrom[e]]++] = e << 1; const t = eTo[e] - base; if (t >= 0 && t < n) adj[fill[t]++] = e << 1 | 1; }
    bands[i] = { i, u8, n, base, E, x, y, blocked, eFrom, eTo, eFlags, eLen, eOff, eN, box, adjOff: deg, adj, g: null, prev: null, pband: null, stamp: null };
    return bands[i];
  }
  const drop = i => { bands[i] = null; };
  function bandOf(gid) { for (let i = 0; i < bands.length; i++) { const b = meta.bands[i]; if (gid >= b.base && gid < b.base + b.n) return bands[i]; } return null; }

  // the line of one edge, from its first node to its last: [x0, y0, x1, y1, ...] in units
  function line(B, e) {
    const u8 = B.u8; let p = B.eOff[e];
    const zz = () => { let r = 0, s = 0, b; do { b = u8[p++]; r += (b & 127) * Math.pow(2, s); s += 7; } while (b & 128); return r % 2 ? -(r + 1) / 2 : r / 2; };
    const f = B.eFrom[e], t = B.eTo[e] - B.base, foreign = t < 0 || t >= B.n, out = [B.x[f], B.y[f]];
    let cx = out[0], cy = out[1];
    for (let k = B.eN[e] + (foreign ? 1 : 0); k > 0; k--) { cx += zz(); cy += zz(); out.push(cx, cy); }
    if (!foreign) out.push(B.x[t], B.y[t]);
    return out;
  }
  // lengths along a line, scaled so that the whole is the edge's true length
  function cum(L, total) {
    const c = [0]; let s = 0;
    for (let k = 2; k < L.length; k += 2) { const dx = (L[k] - L[k - 2]) * mx((L[k + 1] + L[k - 1]) / 2), dy = (L[k + 1] - L[k - 1]) * MY; s += Math.sqrt(dx * dx + dy * dy); c.push(s); }
    const f = s > 0 ? total / s : 0; for (let k = 0; k < c.length; k++) c[k] *= f;
    return c;
  }

  function snap(ll, maxM) {
    if (!meta) return null;
    const X = ll[0] * K, Y = ll[1] * K, kx = mx(Y), rx = maxM / kx, ry = maxM / MY;
    let best = null, bd = maxM;
    for (let bi = 0; bi < bands.length; bi++) {
      const B = bands[bi], mb = meta.bands[bi]; if (!B || ll[1] > mb.north + 0.02 || ll[1] < mb.south - 0.02) continue;
      const box = B.box, x0 = X - rx, x1 = X + rx, y0 = Y - ry, y1 = Y + ry;
      for (let e = 0; e < B.E; e++) {
        const o = 4 * e; if (box[o] > x1 || box[o + 2] < x0 || box[o + 1] > y1 || box[o + 3] < y0) continue;
        const to = B.eTo[e]; if ((to < B.base || to >= B.base + B.n) && B.base + B.eFrom[e] > to) continue;      // an edge between two regions is in both files: one of them counts
        const L = line(B, e);
        for (let k = 2; k < L.length; k += 2) {
          const ax = (L[k - 2] - X) * kx, ay = (L[k - 1] - Y) * MY, dx = (L[k] - L[k - 2]) * kx, dy = (L[k + 1] - L[k - 1]) * MY, q = dx * dx + dy * dy;
          const t = q ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / q)) : 0, ex = ax + t * dx, ey = ay + t * dy, d = Math.sqrt(ex * ex + ey * ey);
          if (d < bd) { bd = d; best = { b: bi, e, k: k / 2 - 1, t }; }
        }
      }
    }
    if (!best) return null;
    const B = bands[best.b], L = line(B, best.e), c = cum(L, B.eLen[best.e]), k = best.k, t = best.t;
    best.d = bd; best.along = c[k] + (c[k + 1] - c[k]) * t; best.len = B.eLen[best.e];
    best.x = L[2 * k] + (L[2 * k + 2] - L[2 * k]) * t; best.y = L[2 * k + 1] + (L[2 * k + 3] - L[2 * k + 1]) * t;
    best.p = [+(best.x / K).toFixed(6), +(best.y / K).toFixed(6)]; best.cls = B.eFlags[best.e] & 7; best.grade = B.eFlags[best.e] >> 3 & 7;
    return best;
  }

  // part of an edge's line between two distances along it, as [lon, lat] pairs in travel order
  function part(B, e, from, to) {
    const L = line(B, e), c = cum(L, B.eLen[e]), a = Math.min(from, to), z = Math.max(from, to), out = [];
    const at = s => { let k = 0; while (k < c.length - 2 && c[k + 1] < s) k++; const f = c[k + 1] > c[k] ? (s - c[k]) / (c[k + 1] - c[k]) : 0; return [(L[2 * k] + (L[2 * k + 2] - L[2 * k]) * f) / K, (L[2 * k + 1] + (L[2 * k + 3] - L[2 * k + 1]) * f) / K]; };
    out.push(at(a));
    for (let k = 1; k < c.length - 1; k++) if (c[k] > a + 0.01 && c[k] < z - 0.01) out.push([L[2 * k] / K, L[2 * k + 1] / K]);
    out.push(at(z));
    return from <= to ? out : out.reverse();
  }

  const edgeBrg = (B, e, s) => { const L = part(B, e, Math.max(0, s - 12), Math.min(B.eLen[e], s + 12)), a = L[0], b = L[L.length - 1]; return Math.atan2((b[0] - a[0]) * mx(a[1] * K), (b[1] - a[1]) * MY) * 180 / Math.PI; };
  // The roads that reported blocks stand on, for opt.stop. A road between two regions is in both files, and is closed in both.
  function stops(pts, maxM) {
    const M = new Map(), put = (k, s) => { const l = M.get(k); if (l) l.push(s); else M.set(k, [s]); };
    for (const p of pts) {
      const q = snap(p, maxM || 40); if (!q) continue; const B = bands[q.b]; put(q.b * 8388608 + q.e, q.along);
      const to = B.eTo[q.e], a = B.base + B.eFrom[q.e], N = to < B.base || to >= B.base + B.n ? bandOf(to) : null; if (!N) continue; const li = to - N.base;
      for (let k = N.adjOff[li]; k < N.adjOff[li + 1]; k++) { const e = N.adj[k] >> 1, f = N.base + N.eFrom[e], t = N.eTo[e]; if ((f === to && t === a || f === a && t === to) && Math.abs(N.eLen[e] - q.len) < 2) put(N.i * 8388608 + e, f === a ? q.along : N.eLen[e] - q.along); }
    }
    return M;
  }

  // "the quickest way": a rough speed for each class of road (km/h), and for a dirt track by its grade (0: the map gives none).
  // A length is multiplied by VMAX / speed, so the straight-line guess of what is left is never more than the true cost.
  const SPEED = [0, 35, 20, 55, 65, 75, 85, 100], TRACK = [22, 35, 30, 22, 15, 10, 22, 22], VMAX = 100;
  const factor = fl => { const c = fl & 7; return VMAX / (c ? SPEED[c] : TRACK[fl >> 3 & 7]); };
  function route(A, Bq, opt) {
    if (!meta || !A || !Bq) return null;
    const maxPops = (opt && opt.maxPops) || 3e6, T = !!(opt && opt.time), mul = opt && opt.mul, stop = opt && opt.stop && opt.stop.size ? opt.stop : null, face = opt && opt.face;        // stop: roads with a reported block, key -> how far along; face: where the vehicle looks.   mul(class, grade, key): makes a road dearer than it is, to find another way
    const BA = bands[A.b], BB = bands[Bq.b]; if (!BA || !BB) return null;
    const oneA = BA.eFlags[A.e] >> 6, oneB = BB.eFlags[Bq.e] >> 6, fA = T ? factor(BA.eFlags[A.e]) : 1, fB = T ? factor(BB.eFlags[Bq.e]) : 1;
    let best = Infinity, how = null;                                     // how: 'same', or the goal node the way ends through
    // a block on the road that the vehicle stands on: it may leave to the side that is free. A block right where it stands is ahead of it.
    const kA = A.b * 8388608 + A.e, kB = Bq.b * 8388608 + Bq.e, sA = stop && stop.get(kA) || [], sB = stop && stop.get(kB) || [];
    const ahead = sA.length && face != null ? Math.abs(((edgeBrg(BA, A.e, A.along) - face + 540) % 360) - 180) < 90 : null, side = s => Math.abs(s - A.along) < 45 && ahead != null ? (ahead ? 1 : -1) : s >= A.along ? 1 : -1;
    const noBack = sA.some(s => side(s) < 0), noOn = sA.some(s => side(s) > 0), noU = sB.some(s => s <= Bq.along), noV = sB.some(s => s > Bq.along);
    if (A.b === Bq.b && A.e === Bq.e && !(Bq.along >= A.along ? sA.some(s => side(s) > 0 && s < Bq.along) : sA.some(s => side(s) < 0 && s > Bq.along))) {
      if (Bq.along >= A.along ? oneA !== 2 : oneA !== 1) { best = Math.abs(Bq.along - A.along) * fA; how = 'same'; }
    }
    const gu = BB.base + BB.eFrom[Bq.e], gv = BB.eTo[Bq.e], QX = Bq.x, QY = Bq.y, kq = mx(QY);
    const h = (x, y) => { const dx = (x - QX) * (y > QY ? mx(y) : kq), dy = (y - QY) * MY; return 0.995 * Math.sqrt(dx * dx + dy * dy); };      // never more than the true distance left
    epoch++;
    let cap = 1024, hf = new Float64Array(cap), hv = new Int32Array(cap), hn = 0;
    const push = (f, v) => {
      if (hn === cap) { cap *= 2; const a = new Float64Array(cap), b = new Int32Array(cap); a.set(hf); b.set(hv); hf = a; hv = b; }
      let i = hn++; while (i > 0) { const pi = (i - 1) >> 1; if (hf[pi] <= f) break; hf[i] = hf[pi]; hv[i] = hv[pi]; i = pi; } hf[i] = f; hv[i] = v;
    };
    const pop = () => {
      const v = hv[0], f = hf[--hn], w = hv[hn]; let i = 0;
      for (;;) { let c = 2 * i + 1; if (c >= hn) break; if (c + 1 < hn && hf[c + 1] < hf[c]) c++; if (hf[c] >= f) break; hf[i] = hf[c]; hv[i] = hv[c]; i = c; }
      hf[i] = f; hv[i] = w; return v;
    };
    const touch = B => { if (!B.g) { B.g = new Float64Array(B.n); B.prev = new Int32Array(B.n); B.pband = new Int8Array(B.n); B.stamp = new Uint32Array(B.n); } };
    const relax = (gid, g, prev, pband) => {
      const B = bandOf(gid); if (!B) return;
      const li = gid - B.base; if (B.blocked[li]) return;
      touch(B);
      if (B.stamp[li] === epoch && B.g[li] <= g) return;
      B.stamp[li] = epoch; B.g[li] = g; B.prev[li] = prev; B.pband[li] = pband; push(g + h(B.x[li], B.y[li]), gid);
    };
    if (oneA !== 1 && !noBack) relax(BA.base + BA.eFrom[A.e], A.along * fA, -1, A.b);             // back along the first edge to its first node
    if (oneA !== 2 && !noOn) relax(BA.eTo[A.e], (A.len - A.along) * fA, -2, A.b);               // on to its last node
    let pops = 0, end = -1;
    while (hn > 0) {
      const f = hf[0]; if (f >= best) break;
      const v = pop(), B = bandOf(v), li = v - B.base, g = B.g[li];
      if (f > g + h(B.x[li], B.y[li]) + 1e-6) continue;                                // an older, longer way to this node
      if (++pops > maxPops) return null;
      if (v === gu && oneB !== 2 && !noU && g + Bq.along * fB < best) { best = g + Bq.along * fB; how = 'u'; end = v; }
      if (v === gv && oneB !== 1 && !noV && g + (Bq.len - Bq.along) * fB < best) { best = g + (Bq.len - Bq.along) * fB; how = 'v'; end = v; }
      const adj = B.adj;
      for (let a = B.adjOff[li], z = B.adjOff[li + 1]; a < z; a++) {
        const r = adj[a], e = r >> 1, dir = r & 1, one = B.eFlags[e] >> 6;
        if (dir ? one === 1 : one === 2) continue;
        if (stop && stop.has(B.i * 8388608 + e)) continue;
        relax(dir ? B.base + B.eFrom[e] : B.eTo[e], g + (T ? B.eLen[e] * factor(B.eFlags[e]) : B.eLen[e]) * (mul ? mul(B.eFlags[e] & 7, B.eFlags[e] >> 3 & 7, B.i * 8388608 + e) : 1), r, B.i);
      }
    }
    if (!how) return null;
    const cg = B => e => [B.eFlags[e] & 7, B.eFlags[e] >> 3 & 7];
    if (how === 'same') { const d = Math.abs(Bq.along - A.along); return { pts: part(BA, A.e, A.along, Bq.along), m: T ? d : best, cost: best, parts: [[d].concat(cg(BA)(A.e))], keys: [A.b * 8388608 + A.e] }; }
    const chain = []; let v = end, first = 0;
    for (;;) {
      const B = bandOf(v), li = v - B.base, r = B.prev[li];
      if (r < 0) { first = r; break; }
      const P = bands[B.pband[li]], e = r >> 1, dir = r & 1; chain.push([P, e, dir]); v = dir ? P.eTo[e] : P.base + P.eFrom[e];
    }
    const pts = part(BA, A.e, A.along, first === -1 ? 0 : A.len), at = [];           // at: where in the line each junction of the way stands, and the roads that come to it and leave it
    const join = seg => { for (let k = 1; k < seg.length; k++) pts.push(seg[k]); };
    { let P0 = BA, e0 = A.e; for (let k = chain.length - 1; k >= 0; k--) { const [P, e, dir] = chain[k]; at.push([pts.length - 1, 0, dir ? P.eTo[e] : P.base + P.eFrom[e], P0, e0, P, e]); join(dir ? part(P, e, P.eLen[e], 0) : part(P, e, 0, P.eLen[e])); P0 = P; e0 = e; } at.push([pts.length - 1, 0, end, P0, e0, BB, Bq.e]); }
    join(how === 'u' ? part(BB, Bq.e, 0, Bq.along) : part(BB, Bq.e, Bq.len, Bq.along));
    const fk = forks(pts, at), outs = fk.outs;
    const out = []; for (const q of pts) { const c = [+q[0].toFixed(6), +q[1].toFixed(6)], l = out[out.length - 1]; if (!l || l[0] !== c[0] || l[1] !== c[1]) out.push(c); }
    if (out.length === 1) out.push(out[0].slice());
    const parts = [[first === -1 ? A.along : A.len - A.along].concat(cg(BA)(A.e))];
    for (let k = chain.length - 1; k >= 0; k--) { const [P, e] = chain[k]; parts.push([P.eLen[e]].concat(cg(P)(e))); }
    parts.push([how === 'u' ? Bq.along : Bq.len - Bq.along].concat(cg(BB)(Bq.e)));
    const keys = [A.b * 8388608 + A.e]; for (let k = chain.length - 1; k >= 0; k--) keys.push(chain[k][0].i * 8388608 + chain[k][1]); keys.push(Bq.b * 8388608 + Bq.e);
    if (mul && T) { best = parts[0][0] * fA + parts[parts.length - 1][0] * fB; for (const [P, e] of chain) best += P.eLen[e] * factor(P.eFlags[e]); }      // the true time, without what was added
    return { pts: out, keys, m: T ? parts.reduce((a, x) => a + x[0], 0) : best, cost: best, parts, forks: fk, outs, edges: chain.length + 2, pops };
  }

  // Junctions where the way leaves the road it was on, although no corner of the line is sharp (31.12.2026: a right turn by a long slip lane was not told).
  // The way has turned a good deal within 140 m of the junction, and another road that may be driven goes on much straighter. A minor road beside the main one that bends is no such junction.
  function forks(pts, at) {
    const c = [0]; for (let k = 1; k < pts.length; k++) { const dx = (pts[k][0] - pts[k - 1][0]) * K * mx(pts[k][1] * K), dy = (pts[k][1] - pts[k - 1][1]) * K * MY; c.push(c[k - 1] + Math.sqrt(dx * dx + dy * dy)); }
    const T = c[c.length - 1], P = (L, C, s) => { s = Math.max(0, Math.min(C[C.length - 1], s)); let a = 0, b = C.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (C[m] <= s) a = m; else b = m; } const f = C[b] > C[a] ? (s - C[a]) / (C[b] - C[a]) : 0; return [L[a][0] + (L[b][0] - L[a][0]) * f, L[a][1] + (L[b][1] - L[a][1]) * f]; };
    const brg = (a, b) => Math.atan2((b[0] - a[0]) * mx(a[1] * K), (b[1] - a[1]) * MY) * 180 / Math.PI, dif = (a, b) => ((b - a + 540) % 360) - 180, out = [], outs = out.outs = [];
    for (const [i, , gid, P0, e0, P1, e1] of at) {
      const s = c[i]; const B = bandOf(gid); if (!B) continue; const li = gid - B.base, z0 = B.adjOff[li], z1 = B.adjOff[li + 1]; if (z1 - z0 < 3) continue;
      for (let a = z0; a < z1; a++) { const r = B.adj[a], e = r >> 1, one = B.eFlags[e] >> 6; if (B === P0 && e === e0 || B === P1 && e === e1 || (r & 1 ? one === 1 : one === 2)) continue; outs.push([[+pts[i][0].toFixed(6), +pts[i][1].toFixed(6)], Math.round(s), 0]); break; }      // another way out stands here: exits of a roundabout are counted by these
      if (s < 20 || T - s < 45) continue;
      const h0 = brg(P(pts, c, s - 30), P(pts, c, s - 2)); let d = 0; for (const x of [40, 70, 100, 140]) { if (s + x > T) break; const q = dif(h0, brg(P(pts, c, s + x - 14), P(pts, c, s + x))); if (Math.abs(q) > Math.abs(d)) d = q; }
      // a long slip lane runs beside the road and bends only at its end: the turn stands where it begins to bend, on that same lane
      let sT = s, long = false; if (Math.abs(d) < 42) { const z = Math.min(T, s + Math.min(450, P1.eLen[e1])); let x0 = 0; for (let x = s + 150; x <= z; x += 20) { const w = dif(h0, brg(P(pts, c, x - 14), P(pts, c, x))); if (Math.abs(w) > Math.abs(d)) d = w; } if (Math.abs(d) < 50) continue; for (let x = s + 20; x <= z; x += 5) if (Math.abs(dif(h0, brg(P(pts, c, x - 10), P(pts, c, x)))) > 18) { x0 = x - 12; break; } if (!x0) continue; long = true; sT = x0; }
      const c0 = P0.eFlags[e0] & 7, c1 = P1.eFlags[e1] & 7; let alt = null;
      for (let a = z0; a < z1; a++) {
        const r = B.adj[a], e = r >> 1, dir = r & 1, fl = B.eFlags[e], one = fl >> 6, cl = fl & 7; if (B === P0 && e === e0 || B === P1 && e === e1 || (dir ? one === 1 : one === 2)) continue;
        const L = dir ? part(B, e, B.eLen[e], 0) : part(B, e, 0, B.eLen[e]), C = [0]; for (let k = 1; k < L.length; k++) { const dx = (L[k][0] - L[k - 1][0]) * K * mx(L[k][1] * K), dy = (L[k][1] - L[k - 1][1]) * K * MY; C.push(C[k - 1] + Math.sqrt(dx * dx + dy * dy)); }
        const E = Math.min(C[C.length - 1], 80); if (E < 4) continue; if (cl < (long ? Math.max(c0, c1) : Math.min(c0, c1)) || cl === 0 && c1 > 0) continue; const q = Math.abs(dif(h0, brg(P(L, C, Math.max(0, E - 25)), P(L, C, E)))); if (q > (long ? 20 : 60) || q > Math.abs(d) - 25) continue; if (alt == null || q < alt) alt = q;
      }
      if (alt == null) continue; const l = out[out.length - 1]; if (l && sT - l[1] < 60 && l[2] * d > 0) continue; const w = P(pts, c, sT); out.push([[+w[0].toFixed(6), +w[1].toFixed(6)], Math.round(sT), Math.round(d)]);
    }
    return out;
  }

  // The same, for a line that did not come from the roads: a file or a recording. The junctions are the nodes of the network that the line passes;
  // the road it came by and the road it left by are those that run along the line. Where no road does, nothing is said.
  function along(ll, gap) {
    const pts = ll, c = [0]; if (!meta || pts.length < 2) return { forks: [], outs: [] };
    const len = (a, b) => { const dx = (b[0] - a[0]) * K * mx(b[1] * K), dy = (b[1] - a[1]) * K * MY; return Math.sqrt(dx * dx + dy * dy); };
    for (let k = 1; k < pts.length; k++) c.push(c[k - 1] + len(pts[k - 1], pts[k])); const T = c[c.length - 1], G = 40, grid = new Map(), key = (x, y) => Math.floor(x / G) * 1e6 + Math.floor(y / G);
    for (let k = 1; k < pts.length; k++) { if (gap && gap[k - 1]) continue; const n = Math.max(1, Math.ceil((c[k] - c[k - 1]) / 30)); let last = -1; for (let j = 0; j <= n; j++) { const f = j / n, g = key((pts[k - 1][0] + (pts[k][0] - pts[k - 1][0]) * f) * K, (pts[k - 1][1] + (pts[k][1] - pts[k - 1][1]) * f) * K); if (g === last) continue; last = g; for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) { const h = g + u * 1e6 + v; let L = grid.get(h); if (!L) grid.set(h, L = []); if (L[L.length - 1] !== k) L.push(k); } } }
    const to = (x, y, k) => { const a = pts[k - 1], b = pts[k], kx = mx(y), ax = (a[0] * K - x) * kx, ay = (a[1] * K - y) * MY, dx = (b[0] - a[0]) * K * kx, dy = (b[1] - a[1]) * K * MY, q = dx * dx + dy * dy, t = q ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / q)) : 0; return [Math.hypot(ax + t * dx, ay + t * dy), c[k - 1] + (c[k] - c[k - 1]) * t]; };
    const off = (p, a, z) => { let d = 1e9, lo = 0, hi = c.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (c[m] <= a) lo = m; else hi = m; } for (let k = lo + 1; k < c.length && c[k - 1] <= z; k++) { const q = to(p[0] * K, p[1] * K, k); if (q[1] >= a - 1 && q[1] <= z + 1 && q[0] < d) d = q[0]; } return d; };
    const at = [];
    for (const B of bands) {
      if (!B) continue;
      for (let li = 0; li < B.n; li++) {
        const z0 = B.adjOff[li], z1 = B.adjOff[li + 1]; if (z1 - z0 < 3) continue; const S = grid.get(key(B.x[li], B.y[li])); if (!S) continue;
        const hit = []; for (const k of S) { const q = to(B.x[li], B.y[li], k); if (q[0] < 16) hit.push(q); } hit.sort((a, b) => a[1] - b[1]);
        for (let i = 0; i < hit.length;) {              // each time the line passes here, by its nearest point
          let j = i, b = hit[i]; while (j + 1 < hit.length && hit[j + 1][1] - hit[j][1] < 60) { j++; if (hit[j][0] < b[0]) b = hit[j]; } i = j + 1; const s = b[1]; if (s < 5 || T - s < 20) continue;
          let I = null, O = null; const R = [];
          for (let a = z0; a < z1; a++) { const r = B.adj[a], e = r >> 1, x = Math.min(B.eLen[e], 80), L = r & 1 ? part(B, e, B.eLen[e], B.eLen[e] - x) : part(B, e, 0, x), q = L[L.length - 1], m = L[L.length >> 1]; if (x < 4) continue; R.push([e, Math.max(off(q, s - x * 1.6 - 12, s), L.length > 2 ? off(m, s - x * 1.6 - 12, s) : 0), Math.max(off(q, s, s + x * 1.6 + 12), L.length > 2 ? off(m, s, s + x * 1.6 + 12) : 0)]); }
          for (const x of R) for (const y of R) if (x !== y && x[1] < 16 && y[2] < 16 && (!I || x[1] + y[2] < I[1] + O[2])) { I = x; O = y; }
          if (I) at.push([s, 0, B.base + li, B, I[0], B, O[0]]);
        }
      }
    }
    at.sort((a, b) => a[0] - b[0]); const L = [pts[0]], A = []; let k = 1;
    for (const x of at) { while (k < pts.length - 1 && c[k] <= x[0]) L.push(pts[k++]); const f = c[k] > c[k - 1] ? (x[0] - c[k - 1]) / (c[k] - c[k - 1]) : 0; L.push([pts[k - 1][0] + (pts[k][0] - pts[k - 1][0]) * f, pts[k - 1][1] + (pts[k][1] - pts[k - 1][1]) * f]); A.push([L.length - 1].concat(x.slice(1))); }
    while (k < pts.length) L.push(pts[k++]); const out = forks(L, A); return { forks: out.filter(x => x), outs: out.outs };
  }

  // The dirt road that a point stands on, followed both ways until it ends: at an asphalt road, at a dead end, or at a fork with no way straight on.
  function road(A, opt) {
    const B0 = A && bands[A.b]; if (!B0 || (B0.eFlags[A.e] & 7) !== 0) return null;
    const maxM = (opt && opt.maxM) || 20000, seen = new Set([A.b + ':' + A.e]), ends = [];
    const ang = (P, Q) => Math.atan2((Q[1] - P[1]) * 1.1057, (Q[0] - P[0]) * 1.1132 * Math.cos(P[1] * Math.PI / 180)) * 180 / Math.PI;
    const far = (pts, back) => { const n = pts.length; if (back) { const z = pts[n - 1]; for (let i = n - 2; i > 0; i--) if (Math.hypot(pts[i][0] - z[0], pts[i][1] - z[1]) > 0.00025) return pts[i]; return pts[0]; } for (let i = 1; i < n - 1; i++) if (Math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]) > 0.00025) return pts[i]; return pts[n - 1]; };
    const go = dir => {                                // dir 0: on to the edge's last node; 1: back to its first
      let B = B0, e = A.e, d = dir, m = 0, why = 'end'; const pts = d ? part(B, e, A.along, 0) : part(B, e, A.along, A.len), parts = [[d ? A.along : A.len - A.along, B.eFlags[e] >> 3 & 7]]; m = parts[0][0];
      for (;;) {
        const gid = d ? B.base + B.eFrom[e] : B.eTo[e], N = bandOf(gid); if (!N) { why = 'far'; break; }
        const li = gid - N.base; if (N.blocked[li]) { why = 'gate'; break; }
        if (m >= maxM) { why = 'far'; break; }
        const a = ang(far(pts, true), pts[pts.length - 1]); let best = null, asphalt = false, dirt = 0;
        for (let k = N.adjOff[li]; k < N.adjOff[li + 1]; k++) {
          const e2 = N.adj[k] >> 1, d2 = N.adj[k] & 1, c = N.eFlags[e2] & 7; if (N === B && e2 === e) continue;
          if (c === 1 || c >= 3) { asphalt = true; continue; } if (c !== 0) continue;
          const q = d2 ? part(N, e2, N.eLen[e2], 0) : part(N, e2, 0, N.eLen[e2]); dirt++;
          let t = Math.abs(ang(q[0], far(q, false)) - a) % 360; if (t > 180) t = 360 - t;
          if (N !== B && t > 179.5) continue;          // the same edge, seen from the next region's file
          if (!best || t < best.t) best = { t, e: e2, d: d2, q };
        }
        if (asphalt) { why = 'road'; break; }
        if (!best) break;
        if (dirt > 1 && best.t > 55) { why = 'fork'; break; }
        if (seen.has(N.i + ':' + best.e)) { why = 'loop'; break; } seen.add(N.i + ':' + best.e);
        B = N; e = best.e; d = best.d; m += B.eLen[e]; parts.push([B.eLen[e], B.eFlags[e] >> 3 & 7]); for (let k = 1; k < best.q.length; k++) pts.push(best.q[k]);
      }
      ends.push(why); return { pts, m };
    };
    const back = go(1), on = go(0), out = [];
    for (const q of back.pts.reverse().concat(on.pts)) { const c = [+q[0].toFixed(6), +q[1].toFixed(6)], l = out[out.length - 1]; if (!l || l[0] !== c[0] || l[1] !== c[1]) out.push(c); }
    return out.length > 1 ? { pts: out, m: back.m + on.m, ends } : null;
  }

  // The hour by the clock (0.48). A road's class says how fast it may be driven, and not what stands in the way: in a big town every junction costs time.
  // A junction is weighed by how closely the junctions stand around it and by how large the town is, both counted from the road network itself. No traffic is known here.
  // The numbers were set against Waze's own times for fourteen trips on a weekday evening (31.12.2026): on a trip that was left out of the setting it is usually within a tenth or so (tools/clock_test.py).
  const REAL = [0, 28, 15, 45, 55, 60, 75, 80], CG = 0.004, CM = 0.02; let cityN = 0, cityK = '';
  function city() {
    const have = bands.map((b, i) => b ? i : '').join(); if (have === cityK) return; cityK = have; cityN++;
    const near = new Map(), far = new Map(), inc = (M, k, n) => M.set(k, (M.get(k) || 0) + n), at = (v, g) => Math.floor(v / K / g), sum = (M, x, y, r) => { let n = 0; for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) n += M.get((x + i) * 1e5 + y + j) || 0; return n; };
    for (const B of bands) if (B) for (let i = 0; i < B.n; i++) {
      const z0 = B.adjOff[i], z1 = B.adjOff[i + 1]; if (z1 - z0 < 3) continue; let n = 0; for (let a = z0; a < z1; a++) { const c = B.eFlags[B.adj[a] >> 1] & 7; if (c === 1 || c >= 3 && c <= 5) n++; } if (n < 3) continue;
      inc(near, at(B.x[i], CG) * 1e5 + at(B.y[i], CG), 1); inc(far, at(B.x[i], CM) * 1e5 + at(B.y[i], CM), 1);
    }
    const mN = new Map(), mF = new Map(), get = (m, M, x, y, r) => { const k = x * 1e5 + y; let v = m.get(k); if (v == null) m.set(k, v = sum(M, x, y, r)); return v; };
    for (const B of bands) if (B) {
      B.pen = new Float32Array(B.n);
      for (let i = 0; i < B.n; i++) if (B.adjOff[i + 1] - B.adjOff[i] > 2) { const d = get(mN, near, at(B.x[i], CG), at(B.y[i], CG), 1); if (d <= 30) continue; const m = get(mF, far, at(B.x[i], CM), at(B.y[i], CM), 2); B.pen[i] = Math.min(1, (d - 30) / 80) * (4 + 8 * Math.min(1, Math.max(0, m - 1500) / 6000)); }
    }
  }
  const penOf = g => { const B = bandOf(g); return B && B.pen ? B.pen[g - B.base] : 0; };
  const secs = (key, m) => { const B = bands[Math.floor(key / 8388608)], e = key % 8388608, fl = B.eFlags[e], c = fl & 7, L = B.eLen[e]; return m * 3.6 / (c ? REAL[c] : TRACK[fl >> 3 & 7] / 1.25) + (c ? (c < 6 ? 1 : 0.5) * (penOf(B.base + B.eFrom[e]) + penOf(B.eTo[e])) / 2 * (L > 0 ? Math.min(1, m / L) : 1) : 0); };
  // for route(): the same search, by the clock
  function clockMul() { city(); return (c, g, key) => { const B = bands[Math.floor(key / 8388608)], L = B.eLen[key % 8388608]; return L > 0.5 ? Math.max(1, secs(key, L) / (L * 3.6 / (c ? SPEED[c] : TRACK[g]))) : 1; }; }
  // what a stretch is, for learning from real drives: d dirt, t streets of a town, r any other road
  const kindOf = key => { const B = bands[Math.floor(key / 8388608)], e = key % 8388608, c = B.eFlags[e] & 7; return !c ? 'd' : c < 3 || c < 6 && Math.max(penOf(B.base + B.eFrom[e]), penOf(B.eTo[e])) > 3 ? 't' : 'r'; };
  function gather(L) {                               // [[metres, seconds, kind]...] -> { t, prof: [[metres, seconds, the kind of the stretch that ends here]...] }
    let m = 0, t = 0, l = 0, q = {}; const prof = [[0, 0, 'r']], put = () => { prof.push([Math.round(m), +t.toFixed(1), Object.keys(q).sort((a, b) => q[b] - q[a])[0] || 'r']); l = m; q = {}; };
    for (const [dm, dt, k] of L) { m += dm; t += dt; q[k] = (q[k] || 0) + dt; if (m - l > 250) put(); } if (m > l) put(); return { t, prof };
  }
  // the time of a way that was found: seconds, and how they gather along it
  const clock = w => { city(); return gather(w.parts.map((p, i) => [p[0], secs(w.keys[i], p[0]), kindOf(w.keys[i])])); };
  // the same for a line that did not come from a search: a route from a link, a group or a file. The road under every piece says how fast; where the map has no road it is taken as slow dirt
  function clockLine(ll, cumM, gap) {
    if (!meta || !bands.some(Boolean)) return null; city(); const T = cumM[cumM.length - 1], n = Math.max(2, Math.min(160, Math.ceil(T / 90))), st = T / n, L = []; let k = 1, hit = 0;
    for (let i = 0; i < n; i++) {
      const s = (i + .5) * st; while (k < ll.length - 1 && cumM[k] < s) k++; const d = cumM[k] - cumM[k - 1], f = d > 0 ? (s - cumM[k - 1]) / d : 0, a = gap && gap[k - 1] ? null : snap([ll[k - 1][0] + (ll[k][0] - ll[k - 1][0]) * f, ll[k - 1][1] + (ll[k][1] - ll[k - 1][1]) * f], 30);
      if (!a || !(a.len > 0.5)) { L.push([st, st * 3.6 / 15, 'd']); continue; } hit++; const key = a.b * 8388608 + a.e; L.push([st, secs(key, a.len) / a.len * st, kindOf(key)]);
    }
    return hit ? gather(L) : null;
  }

  const api = { init, ready, clock, clockMul, clockLine, has, need, add, drop, snap, route, road, along, stops, _bands: bands, _line: line };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.ROUTER = api;
})(typeof window !== 'undefined' ? window : globalThis);
