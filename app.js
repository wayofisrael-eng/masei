// Masei prototype. Plain script, no build step. Map: MapLibre + PMTiles files that sit beside the page.
(async function () {
  'use strict';
  const $ = (s, root = document) => root.querySelector(s);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const LS = {
    get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage may be missing */ } },
    // Saved data can come back damaged or in an old form. A list is always a list of objects, and a record is always a record: the app must open whatever is there.
    arr(k) { const v = LS.get(k, []); return Array.isArray(v) ? v.filter(x => x && typeof x === 'object' && !Array.isArray(x)) : []; },
    obj(k) { const v = LS.get(k, {}); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; }
  };
  const okP = q => Array.isArray(q) && q.length >= 2 && q[0] != null && q[1] != null && isFinite(+q[0]) && isFinite(+q[1]) && Math.abs(+q[0]) <= 180 && Math.abs(+q[1]) <= 90;
  const BASE = location.href.replace(/[?#].*$/, '').replace(/[^/]*$/, '');
  const TERMS = window.MASEI_TERMS || { v: 1, date: '', sections: [] }, TERMS_V = TERMS.v, GAP_M = 300, LIRI = '972535547113';
  const APP_V = '0.50';
  const FRAMED = (() => { try { return window.top !== window.self; } catch (e) { return true; } })();   // inside the Claude viewer: no GPS, no service worker, no saved map
  const CAR = !FRAMED && window.MaseiHost && window.MaseiHost.car === true ? window.MaseiHost : null;      // the car's own screen (Android Auto): this page draws the map alone, and the words go to the car (see "the car's screen")
  const INAPP = /FBAN|FBAV|FB_IAB|Instagram|Line\/|MicroMessenger|musical_ly|TikTok/i.test(navigator.userAgent || '');          // a browser inside another app: it keeps little, and cannot be added to the home screen
  const NO_GPS = FRAMED ? 'המיקום חסום בתצוגה הזאת. הוא עובד בכתובת של מסעי עצמה.' : 'הדפדפן הזה לא נותן מיקום.';
  const NO_PERM = 'הטלפון חוסם את המיקום. כאן כתוב איך פותחים.';
  const NO_FIX = 'עוד אין קליטת GPS. בשטח פתוח זה לוקח עד דקה.';
  const OFF_M = 60;                                 // farther than this from the line counts as off the route
  // The side layout: a wide screen, and also a phone lying down (wide and low), where a board across the bottom would hide the map. The same rule is written in app.css.
  const WIDE_Q = window.matchMedia ? matchMedia('(min-width:900px),(min-width:560px) and (max-height:500px) and (orientation:landscape)') : null;
  const wide = () => WIDE_Q ? WIDE_Q.matches : innerWidth >= 900;
  const PW = () => Math.round(Math.min(392, innerWidth * 0.46));          // the side board's width
  const TZ = 'Asia/Jerusalem';
  // The map follows the light outside: morning for three hours after sunrise, the glow of sunset in the last hour and a half of sun, night after it.
  const sunHour = at => { const n = at || new Date(), s = GEO.sunTimes(n, 31.2, 35); return n > s.set || n < s.rise ? 'night' : n - s.rise < 108e5 ? 'morning' : s.set - n < 54e5 ? 'sunset' : 'day'; };
  const hourOf = pref => pref === 'auto' ? sunHour() : pref === 'night' ? 'night' : 'day', themeOf = h => h === 'night' ? 'night' : 'day';
  const pref0 = (() => { const t = LS.get('masei.themePref', null); if (t === 'day' || t === 'night' || t === 'auto') return t; const old = LS.get('masei.theme', null); return old === 'night' || old === 'day' ? old : 'auto'; })();
  MASEI_HOUR(hourOf(pref0));
  const APP_URL = 'https://wayofisrael-eng.github.io/masei/';      // where a shared point opens
  const state = { theme: themeOf(hourOf(pref0)), hour: hourOf(pref0), pref: pref0, auto: pref0 === 'auto', opts: Object.assign({}, window.MAP_DEFAULTS, LS.obj('masei.opts')), place: null, sel: null, routes: [], reports: LS.arr('masei.reports').filter(x => okP(x.p)), nav: null, manifest: null, pos: null, acc: null, spd: null, hdg: null, alt: null, fixT: 0, rec: null, packs: LS.obj('masei.packs') };

  // ---------- geometry ----------
  const R = 6371008.8, rad = d => d * Math.PI / 180, deg = r => r * 180 / Math.PI;
  function hav(a, b) {
    const p1 = rad(a[1]), p2 = rad(b[1]), dl = rad(b[0] - a[0]), dp = p2 - p1;
    const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  function bearing(a, b) {
    const y = Math.sin(rad(b[0] - a[0])) * Math.cos(rad(b[1]));
    const x = Math.cos(rad(a[1])) * Math.sin(rad(b[1])) - Math.sin(rad(a[1])) * Math.cos(rad(b[1])) * Math.cos(rad(b[0] - a[0]));
    return (deg(Math.atan2(y, x)) + 360) % 360;
  }
  const angDiff = (a, b) => ((b - a + 540) % 360) - 180;
  function pointAt(r, s) {
    const c = r.cum; let lo = 0, hi = c.length - 1;
    s = Math.max(0, Math.min(s, c[hi]));
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (c[m] <= s) lo = m; else hi = m; }
    const a = r.flat[lo], b = r.flat[hi], f = (s - c[lo]) / ((c[hi] - c[lo]) || 1);
    return { p: [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], i: lo };
  }
  // A route as the app keeps it: solid parts, straight "gap" lines where the file has no points, and one flat line for driving along it.
  function finish(r) {
    r.flat = []; r.gapSeg = [];
    r.parts.forEach((part, k) => { if (k) r.gapSeg[r.flat.length - 1] = true; r.flat.push(...part); });
    r.cum = [0];
    for (let i = 1; i < r.flat.length; i++) r.cum.push(r.cum[i - 1] + hav(r.flat[i - 1], r.flat[i]));
    let w = 180, s = 90, e = -180, n = -90;
    for (const p of r.flat) { if (p[0] < w) w = p[0]; if (p[0] > e) e = p[0]; if (p[1] < s) s = p[1]; if (p[1] > n) n = p[1]; }
    r.bbox = [[w, s], [e, n]];
    if (r.asc == null && r.id != null) { const k = eleAll()[r.id]; if (k && k.sig === rSig(r)) applyEle(r, k); }
    return r;
  }
  // ---------- weather along a route, and heights for a route that has none: only when asked, from the open service Open-Meteo ----------
  const WX_API = 'https://api.open-meteo.com/v1/', WX_FRESH = 3 * 3600e3, wxBusy = {}, wxErr = {}, wxTried = {};
  let WXC = null, ELEC = null;
  function wxAll() { return WXC || (WXC = LS.get('masei.wx', null) || {}); }
  function eleAll() { return ELEC || (ELEC = LS.get('masei.ele', null) || {}); }
  function rSig(r) { return r.flat.length + ':' + Math.round(r.cum[r.cum.length - 1]); }
  function buzz(ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) { /* not allowed here */ } }
  function keepSome(o, n) { Object.keys(o).sort((a, b) => ((o[b] && o[b].t) || 0) - ((o[a] && o[a].t) || 0)).slice(n).forEach(k => delete o[k]); return o; }
  function applyEle(r, k) {                           // k.h: metres above the sea at even steps along the line
    const total = r.cum[r.cum.length - 1], h = k && Array.isArray(k.h) ? (r.rev ? k.h.slice().reverse() : k.h) : null, n = h ? h.length : 0;
    if (n < 3 || !(total > 0) || h.some(v => typeof v !== 'number' || !isFinite(v))) return false;
    const prof = []; let asc = 0, desc = 0, ref = h[0], lo = Infinity, hi = -Infinity;
    for (let i = 0; i < n; i++) {
      const v = h[i]; prof.push([total * i / (n - 1) / 1000, v]);
      if (v - ref >= 5) { asc += v - ref; ref = v; } else if (ref - v >= 5) { desc += ref - v; ref = v; }
      if (v < lo) lo = v; if (v > hi) hi = v;
    }
    r.prof = prof; r.eprof = null; r.asc = Math.round(asc); r.desc = Math.round(desc); r.emin = Math.round(lo); r.emax = Math.round(hi); r.dem = true;
    return true;
  }
  async function wxJson(url) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), 12000);
    try { const r = await fetch(url, { signal: c.signal, cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' }); if (!r.ok) throw new Error('http ' + r.status); return await r.json(); }
    finally { clearTimeout(t); }
  }
  async function wxFetch(r) {                         // three points of the route, rounded to about a hundred metres
    const total = r.cum[r.cum.length - 1], ps = [0, total / 2, total].map(x => pointAt(r, x).p);
    let j = await wxJson(`${WX_API}forecast?latitude=${ps.map(q => q[1].toFixed(3)).join(',')}&longitude=${ps.map(q => q[0].toFixed(3)).join(',')}&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max&past_days=1&forecast_days=3&timezone=Asia%2FJerusalem`);
    if (!Array.isArray(j)) j = [j];
    const D = j.map(x => x && x.daily).filter(d => d && Array.isArray(d.time) && d.time.length && d.time.every(x => /^\d{4}-\d{2}-\d{2}$/.test(String(x))));
    if (!D.length) throw new Error('shape');
    const agg = (key, i, f) => { const v = D.map(d => (d[key] || [])[i]).filter(x => typeof x === 'number' && isFinite(x)); return v.length ? f(...v) : null; };
    const days = D[0].time.slice(0, 5).map((d, i) => ({ d: String(d), hi: agg('temperature_2m_max', i, Math.max), lo: agg('temperature_2m_min', i, Math.min), mm: agg('precipitation_sum', i, Math.max), pop: agg('precipitation_probability_max', i, Math.max), wind: agg('wind_speed_10m_max', i, Math.max), gust: agg('wind_gusts_10m_max', i, Math.max) }));
    const w = { t: Date.now(), sig: rSig(r), days };
    wxAll()[r.id] = w; LS.set('masei.wx', keepSome(wxAll(), 24));
    return w;
  }
  async function eleFetch(r) {                        // the line itself, a point every 150 metres or so, at most three hundred
    const total = r.cum[r.cum.length - 1], n = Math.max(12, Math.min(300, Math.ceil(total / 150) + 1)), h = [];
    for (let i = 0; i < n; i += 100) {
      const ps = []; for (let k = i; k < Math.min(n, i + 100); k++) ps.push(pointAt(r, total * k / (n - 1)).p);
      const j = await wxJson(`${WX_API}elevation?latitude=${ps.map(q => q[1].toFixed(5)).join(',')}&longitude=${ps.map(q => q[0].toFixed(5)).join(',')}`), e = j && j.elevation;
      if (!Array.isArray(e) || e.length !== ps.length) throw new Error('shape');
      for (const v of e) { if (typeof v !== 'number' || !isFinite(v) || v < -500 || v > 3000) throw new Error('value'); h.push(Math.round(v)); }
    }
    const k = { t: Date.now(), sig: rSig(r), h: r.rev ? h.slice().reverse() : h };
    eleAll()[r.id] = k; LS.set('masei.ele', keepSome(eleAll(), 40));
    return k;
  }
  const wxOf = r => { const w = wxAll()[r.id]; return w && w.sig === rSig(r) && Array.isArray(w.days) ? w : null; };
  function wxWhen(t) {
    const d = new Date(+t), day = x => x.toLocaleDateString('en-CA', { timeZone: TZ }), hm = d.toLocaleTimeString('he-IL', { timeZone: TZ, hour: '2-digit', minute: '2-digit' });
    const age = Date.now() - t, old = age > 12 * 3600e3 ? ' · לא עדכנית' : '';
    return (day(d) === day(new Date()) ? 'עודכן ב-' + hm : day(d) === day(new Date(Date.now() - 864e5)) ? 'עודכן אתמול ב-' + hm : 'עודכן ב-' + d.toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric' })) + old;
  }
  function wxDays(w) {
    const today = new Date().toLocaleDateString('en-CA', { timeZone: TZ }), ok = w.days.filter(x => x && /^\d{4}-\d{2}-\d{2}$/.test(String(x.d)));
    const fut = ok.filter(x => x.d >= today).slice(0, 3), past = ok.filter(x => x.d < today).pop();
    if (!fut.length) return '<p class="sub">התחזית השמורה כבר לא מכסה את היום. מרעננים כשיש קליטה.</p>';
    const num = v => typeof v === 'number' && isFinite(v) ? v : null, n0 = v => num(v) == null ? '–' : Math.round(v);
    const mm = v => num(v) == null ? null : v < 0.05 ? 0 : v < 10 ? +v.toFixed(1) : Math.round(v), wet = x => (mm(x.mm) || 0) >= 0.2;
    const lab = x => x.d === today ? 'היום' : fut[0].d === today && fut[1] === x ? 'מחר' : new Date(x.d + 'T12:00:00Z').toLocaleDateString('he-IL', { timeZone: 'UTC', weekday: 'long' });
    return `<div class="wx">${fut.map(x => `<div class="wxd${wet(x) ? ' wet' : ''}"><b>${lab(x)}</b><span class="t" dir="ltr">${n0(x.lo)}°–${n0(x.hi)}°</span><small>${mm(x.mm) == null ? 'גשם: אין נתון' : wet(x) ? `גשם עד ${mm(x.mm)} מ"מ` : 'בלי גשם'}</small>${wet(x) && num(x.pop) != null ? `<small>סיכוי ${Math.round(x.pop)}%</small>` : ''}<small>רוח עד ${n0(x.wind)} קמ"ש</small>${num(x.gust) != null && x.gust >= 50 ? `<small>משבים עד ${n0(x.gust)}</small>` : ''}</div>`).join('')}</div>
      <p class="sub">${fut.some(wet) ? `<b>גשם בתחזית:</b> ${fut.filter(wet).map(lab).join(', ')}. ` : ''}בכל יום מוצג הערך הקיצוני מבין תחילת המסלול, אמצעו וסופו.${past && mm(past.mm) != null ? ` אתמול ירדו שם ${wet(past) ? 'עד ' + mm(past.mm) + ' מ"מ' : 'פחות מ-0.2 מ"מ'}.` : ''}</p>`;
  }
  function wxHTML(r) {
    if (FRAMED) return '';
    const w = wxOf(r), busy = wxBusy[r.id], needEle = r.asc == null;
    return `<h3>מזג האוויר במסלול${w ? ` <small>${wxWhen(w.t)}</small>` : ''}</h3>${w ? wxDays(w) : ''}
      ${busy ? '<p class="sub" role="status">מביא תחזית…</p>' : w ? '' : `<p class="sub">תחזית לשלושה ימים בתחילת המסלול, באמצעו ובסופו${needEle ? ', וגבהים לפרופיל של המסלול' : ''}. בשביל זה ${needEle ? 'נקודות לאורך המסלול' : 'שלוש נקודות מהמסלול, מעוגלות ל-100 מטר,'} נשלחות לשירות הפתוח Open-Meteo, בלי שם ובלי מזהה.</p>`}
      ${wxErr[r.id] ? `<p class="note" role="status">${wxErr[r.id]}</p>` : ''}
      <div class="two" style="margin-top:8px"><button class="btn2" data-act="wxget"${busy ? ' disabled' : ''}>${w ? 'רענון התחזית' : 'הצגת התחזית'}</button><button class="btn2" data-act="alerts">אזהרות רשמיות</button></div>
      <p class="note"><b>מסעי לא חוזה שיטפונות.</b> שיטפון מגיע גם מגשם שיורד רחוק מהמסלול. לפני נסיעה בנחל בודקים את האזהרות של השירות המטאורולוגי.</p>
      ${w ? '<p class="sub">תחזית: Open-Meteo (CC BY 4.0). זו הערכה של מודל, ולא מדידה.</p>' : ''}`;
  }
  function wxPaint(id) { const b = document.getElementById('wxBox'), r = state.routes.find(x => x.id === id); if (b && r && state.sel === id) { b.innerHTML = wxHTML(r); mudPaint(r); } }
  async function wxGet(id, quiet) {
    const r = state.routes.find(x => x.id === id); if (!r || wxBusy[id] || FRAMED || REST.on) return;
    if (navigator.onLine === false) { if (!quiet) { wxErr[id] = 'אין קליטה עכשיו. ' + (wxOf(r) ? 'מוצגת התחזית האחרונה שנשמרה במכשיר.' : 'התחזית תגיע כשתהיה קליטה.'); wxPaint(id); } return; }
    if (!quiet) LS.set('masei.wx.ok', 1);
    wxBusy[id] = 1; wxTried[id] = Date.now(); delete wxErr[id]; wxPaint(id);
    let got = false;
    try {
      await wxFetch(r);
      const k = eleAll()[id];
      if (r.asc == null && !(k && k.sig === rSig(r))) { try { got = applyEle(r, await eleFetch(r)); } catch (e) { if (!quiet) wxErr[id] = 'התחזית הגיעה. הגבהים לפרופיל לא הגיעו, ואפשר לנסות שוב.'; } }
    } catch (e) { if (!quiet) wxErr[id] = 'לא הצלחתי להביא תחזית עכשיו. בודקים את הקליטה, ומנסים שוב.'; }
    delete wxBusy[id];
    const b = document.getElementById('wxBox'), sb = document.getElementById('statBox');
    if (got && b && sb && state.sel === id) {         // the profile grows in above: what the driver was reading stays where it was
      const y0 = b.getBoundingClientRect().top; sb.innerHTML = statHTML(r); bindProfile(r);
      if (view.scrollTop > 0) view.scrollTop += b.getBoundingClientRect().top - y0;
    }
    wxPaint(id);
  }
  function wxAuto(r) {                                // after the driver once asked for a forecast: kept fresh by itself, never on a day of rest
    if (FRAMED || REST.on || !LS.get('masei.wx.ok', 0) || navigator.onLine === false || wxBusy[r.id] || Date.now() - (wxTried[r.id] || 0) < 120000) return;
    const w = wxOf(r); if (!w || Date.now() - w.t > WX_FRESH) wxGet(r.id, true);
  }
  function makeRoute(id, name, pts) {           // pts: [lon,lat,ele|null], from an imported file or a recording
    const parts = [[pts[0]]], gaps = [], prof = [[0, pts[0][2]]];
    let dist = 0, asc = 0, desc = 0, ref = pts[0][2], last = 0, emin = Infinity, emax = -Infinity, gapM = 0;
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i], g = hav(a, b); dist += g;
      if (g > GAP_M) { gaps.push([[a[0], a[1]], [b[0], b[1]]]); parts.push([b]); gapM += g; } else parts[parts.length - 1].push(b);
      if (b[2] != null) {
        if (ref == null) ref = b[2];
        if (b[2] - ref >= 5) { asc += b[2] - ref; ref = b[2]; } else if (ref - b[2] >= 5) { desc += ref - b[2]; ref = b[2]; }
        emin = Math.min(emin, b[2]); emax = Math.max(emax, b[2]);
      }
      if (dist - last >= 150) { prof.push([dist / 1000, b[2]]); last = dist; }
    }
    return finish({ id, name, km: +(dist / 1000).toFixed(1), asc: isFinite(emax) ? Math.round(asc) : null, desc: isFinite(emax) ? Math.round(desc) : null, emin: isFinite(emin) ? Math.round(emin) : null, emax: isFinite(emax) ? Math.round(emax) : null,
      planned: false, imported: true, gapKm: +(gapM / 1000).toFixed(1), nGaps: gaps.length, parts: parts.map(p => p.map(q => [q[0], q[1]])), gaps, prof });
  }
  function findTurns(r) {
    const out = [];                                    // on roads, a right and then a left a few metres later are two turns; on a line of which we know no road, one bend
    for (let i = 1; i < r.flat.length - 1; i++) {
      if (r.gapSeg[i - 1] || r.gapSeg[i]) continue;
      const s = r.cum[i], a = pointAt(r, s - 25).p, b = pointAt(r, s + 25).p;
      const d = angDiff(bearing(a, r.flat[i]), bearing(r.flat[i], b));
      if (Math.abs(d) < 55) continue;
      const t = { s, d };
      const prev = out[out.length - 1];
      if (prev && s - prev.s < 60 && !(r.fk && prev.d * d < 0 && s - prev.s > 12)) { if (Math.abs(d) > Math.abs(prev.d)) out[out.length - 1] = t; } else out.push(t);
    }
    // where the way leaves its road by a long slip lane or a fork, no corner is sharp: the router says where (31.12.2026, after a real drive in which a right turn was not told)
    for (const f of r.fk || []) { const at = pointAt(r, Math.max(0, f[1])).i, pr = project(r, f[0], at); if (pr.d > 20) continue; const s = pr.s, d = f[2]; if (!out.some(t => t.s > s - 45 && t.s < s + 175 && t.d * d > 0)) out.push({ s, d, fk: 1 }); }
    return roadTurns(r, out.sort((a, b) => a.s - b.s));
  }
  // Exits and forks with the words of the sign, and roundabouts (exits.json, tools/exits.py): a gentle exit from a highway is no "turn" by its angle, and is the one that must not be missed
  let EX = null, exP = null;
  const ensureEx = () => exP || (exP = getJSON(BASE + 'exits.json').then(j => {
    if (!j || !Array.isArray(j.e) || !Array.isArray(j.c)) { exP = null; return null; }
    const g = new Map(), put = (p, x) => { const k = Math.floor(p[0] * 100) * 1e4 + Math.floor(p[1] * 100); if (!g.has(k)) g.set(k, []); g.get(k).push(x); }; j.e.forEach(x => put(x.p, x)); j.c.forEach(x => put(x, x)); EX = g;
    for (const r of state.routes) if (r.turns) r.turns = findTurns(r); if (state.nav && state.nav.r) state.nav.r.turns = findTurns(state.nav.r); return EX;
  }));
  function roadTurns(r, out) {
    if (!EX || r.cat === 'trail') return out; const total = r.cum[r.cum.length - 1], near = new Set(), cells = new Set();
    for (let s = 0; s <= total; s += 90) { const p = pointAt(r, s).p, x = Math.floor(p[0] * 100), y = Math.floor(p[1] * 100); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) cells.add((x + i) * 1e4 + y + j); }
    for (const k of cells) for (const e of EX.get(k) || []) near.add(e);
    const kd = (p, s0, s1) => { let d = Infinity; for (let i = pointAt(r, s0).i, z = pointAt(r, Math.min(total, s1)).i; i <= z && i < r.flat.length - 1; i++) { const a = r.flat[i], b = r.flat[i + 1], kx = Math.cos(rad(p[1])) * 111320, ax = (a[0] - p[0]) * kx, ay = (a[1] - p[1]) * 110540, dx = (b[0] - a[0]) * kx, dy = (b[1] - a[1]) * 110540, L = dx * dx + dy * dy, t = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0; d = Math.min(d, Math.hypot(ax + t * dx, ay + t * dy)); } return d; };
    const ang = (s, w) => angDiff(bearing(pointAt(r, s - w).p, pointAt(r, s).p), bearing(pointAt(r, s).p, pointAt(r, s + w).p)), add = [];
    for (const e of near) {
      if (Array.isArray(e)) {                          // a roundabout: from where the way comes to it to where it leaves it
        const pr = project(r, e, null), R = e[2]; if (pr.d > R + 6 || pr.d < R * 0.4 || r.gapSeg[pr.i]) continue; let a = pr.s, b = pr.s; while (a > 0 && pr.s - a < 6 * R && hav(pointAt(r, a).p, e) < R + 6) a -= 4; while (b < total && b - pr.s < 7 * R && hav(pointAt(r, b).p, e) < R + 6) b += 4;
        if (a <= 5 || b >= total - 5) continue; const d = angDiff(bearing(pointAt(r, a - 25).p, pointAt(r, a).p), bearing(pointAt(r, b).p, pointAt(r, b + 25).p)); out = out.filter(t => t.s < a - 15 || t.s > b + 15); const X = (r.jn || []).filter(q => q[1] > a - 25 && q[1] < b + 6 && hav(q[0], e) < R + 9 && q[1] > a - 1).length; add.push({ s: a, d, k: 'rb', x: X >= 1 && X <= 6 ? X : 0 }); continue;
      }
      const pr = project(r, e.p, null); if (pr.d > 14 || r.gapSeg[pr.i]) continue; const q = kd(e.q, pr.s, pr.s + 900); if (q > 14 || kd(e.m, pr.s, pr.s + 900) < q + 6) continue;
      out = out.filter(t => !(t.fk && t.s > pr.s - 60 && t.s < pr.s + 200)); const g = out.find(t => t.s > pr.s - 30 && t.s < pr.s + 60 && t.d * e.d > 0); out = out.filter(t => t !== g && !(!t.fk && t.s > pr.s - 30 && t.s < pr.s + 700 && Math.abs(ang(t.s, 8)) < 35));      // the bend of a ramp is not a turn; a junction at its end is
      add.push({ s: pr.s, d: g ? g.d : 35 * e.d, k: g ? 'tn' : 'ex', t: e.t || '', r: e.r || '', f: e.f || 0 });
    }
    return out.concat(add).sort((a, b) => a.s - b.s).filter((t, i, L) => !(t.k === 'ex' && i && L[i - 1].k === 'ex' && t.s - L[i - 1].s < 25));
  }
  const fc = feats => ({ type: 'FeatureCollection', features: feats });
  // days that a report lives. It stands here, before the map is made, because the first drawing of the map already reads the reports
  const REP_D = { blocked: 7, gate: 7, mud: 4, sand: 7, water: 1, slide: 7, hole: 7, fence: 7, works: 7, animal: 1, fire: 1, danger: 4, ranger: 1 }, REP_FX = { blocked: 1, gate: 1, fence: 1 }, BLOCKS = { blocked: 1, gate: 1, slide: 1, water: 1, fire: 1, fence: 1 };
  const repEnd = x => x.u ? x.u : x.t + (x.fx && REP_FX[x.kind] ? 365 : REP_D[x.kind]) * 864e5;      // when it goes off by itself: what the server says, or by its kind; what is there for good (boulders, a bank of earth) is asked about again after a year
  function legData() { const L = state.leg; if (L && L.alts) return fc(L.alts.map(q => ({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: q.flat.map(p => [p[0], p[1]]) } }))); return fc(L ? [{ type: 'Feature', properties: {}, geometry: { type: 'MultiLineString', coordinates: L.parts.filter(p => p.length > 1).concat(L.gaps) } }] : []); }
  var topicFC = null;                                 // the places of a subject that the user chose to see on the map (topicSet)
  function setLeg(L) { state.leg = L || null; const g = map && map.getSource && map.getSource('leg'); if (g) g.setData(legData()); }
  const mapData = () => ({
    routes: fc(state.routes.map(r => ({ type: 'Feature', properties: { id: r.id, name: r.name }, geometry: { type: 'MultiLineString', coordinates: r.parts.filter(p => p.length > 1) } }))),
    gaps: fc(state.routes.flatMap(r => r.gaps.map(g => ({ type: 'Feature', properties: { id: r.id }, geometry: { type: 'LineString', coordinates: g } })))),
    reports: fc(repsNow().map(x => ({ type: 'Feature', properties: { kind: x.kind, rid: repKey(x) }, geometry: { type: 'Point', coordinates: x.p } }))),
    km: kmData(state.routes.find(r => r.id === state.sel)), done: fc([]), ahead: fc([]), leg: legData(), topic: topicFC || fc([]), water: state.water, way: fc(state.nav && state.nav.wayF || []),
    grade: gradeData(state.routes.find(r => r.id === state.sel)),
    opts: state.opts,
    rec: fc(state.rec && state.rec.pts.length > 1 ? [{ type: 'Feature', properties: { st: 0 }, geometry: { type: 'LineString', coordinates: state.rec.pts.map(q => [q[0], q[1]]) } }]
      : state.drove ? state.drove : state.plan ? state.plan.legs.map(l => ({ type: 'Feature', properties: { st: l.road ? 0 : 1 }, geometry: { type: 'LineString', coordinates: l.pts } })) : []),
    far: state.far,
    heritage: fc(HER ? HER.list.filter(herShown).map(p => ({ type: 'Feature', properties: { id: p.id, n: p.n, t: p.t, m: p.m, cls: p.cls, c: p.c }, geometry: { type: 'Point', coordinates: p.p } })) : [])
  });
  // ---------- places from the Hebrew Bible (heritage.json, made by tools/heritage.py; nothing in it is typed by hand) ----------
  let HER = null, herP = null;
  const herCls = p => p.c === 0 ? 3 : p.m >= 20 ? 0 : p.m >= 5 ? 1 : p.m >= 2 ? 2 : 3;
  const herShown = h => h.c > 0 || state.opts.herq !== false;          // a weak identification shows unless the user switched those off          // the more verses name a place, the sooner it shows on the map

  // ---------- data ----------
  const getJSON = async u => { try { const r = await fetch(u); return r.ok ? await r.json() : null; } catch (e) { return null; } };
  const [manifest, routes, far, openwater] = await Promise.all([getJSON(BASE + 'map/manifest.json'), getJSON(BASE + 'routes.json'), getJSON(BASE + 'far.json'), getJSON(BASE + 'openwater.json')]);
  state.manifest = manifest; state.far = far; state.water = openwater && Array.isArray(openwater.features) ? openwater : null;        // far: sea and land beyond the map's own data (Natural Earth)
  const SNAP_OK = !!(window.ROUTER && manifest && ROUTER.init(manifest.graph));      // the road network, for a planned line that follows the roads
  state.routes = (routes || []).map(finish);
  // Routes the user imported or recorded are kept on the device, thinned so that a long recording still fits.
  const thin = (pts, max) => { if (pts.length <= max) return pts; const k = (pts.length - 1) / (max - 1), out = []; for (let i = 0; i < max; i++) out.push(pts[Math.round(i * k)]); return out; };
  let held = [];                                     // saved routes that could not be read or shown this time: they stay on the phone as they are
  function saveMine() {
    const mine = state.routes.filter(r => r.mine && !r.temp).map(r => ({ id: r.id, name: r.name, dst: r.dest || undefined, eta: r.eta || undefined, sp: r.split || undefined, fk: r.fk && r.fk.length ? r.fk : undefined, jn: r.jn && r.jn.length ? r.jn : undefined, rec: !!r.rec, plan: r.mineKind === 'plan' ? (r.planKind || 1) : 0, skm: r.straightKm || undefined, wp: r.wp || undefined, lg: r.wp ? r.lg || '' : undefined, lk: r.linked ? 1 : undefined, fm: r.fromMap ? 1 : undefined, sm: r.simp || undefined, tn: r.turned ? 1 : undefined, pts: thin(r.src, 4000).map(q => [+q[0].toFixed(5), +q[1].toFixed(5), q[2] == null ? null : Math.round(q[2])]) }));
    const all = mine.concat(held.filter(h => !h.id || !mine.some(m => m.id === h.id)));
    LS.set('masei.mine', all); if (booted) keepSoon();
    return LS.arr('masei.mine').length === all.length;      // false when the device refused to keep it
  }
  let booted = false;                                // set once the map and the data are up: only then can a new route be studied on the spot
  function addMine(r, pts, rec) { r.mine = true; r.rec = !!rec; r.imported = !rec; r.src = pts; state.routes.unshift(r); if (booted) { study(r); refreshData(); if (!IDX) ensureIdx().then(() => { enrichMine(r); if (!state.nav && !state.rec && cur !== home && /openRoute/.test(String(cur))) cur(); }); } return saveMine(); }
  function loadMine(m) {
    const n0 = state.routes.length;
    try { if (Array.isArray(m.pts) && m.pts.length > 1 && m.pts.every(okP)) { const r = makeRoute(String(m.id || 'm' + Math.random().toString(36).slice(2, 9)), String(m.name == null ? 'מסלול שלי' : m.name), m.pts); r.mine = true; r.rec = !!m.rec; r.imported = !m.rec; r.src = m.pts; if (m.plan) { r.mineKind = 'plan'; r.planKind = m.plan === 2 || m.plan === 3 ? m.plan : 1; r.straightKm = +m.skm || 0; r.planned = true; }
        if (Array.isArray(m.wp) && m.wp.length > 1 && m.wp.length <= 400 && m.wp.every(okP)) { r.wp = m.wp.map(q => [+q[0], +q[1]]); r.lg = String(m.lg == null ? '' : m.lg).replace(/[^01]/g, '').slice(0, 400); }      // the taps, for a link to the route
        if (m.lk) r.linked = true; if (m.tn) r.turned = true; if (m.fm) r.fromMap = true; if (m.eta > 0) r.eta = +m.eta; if (r.wp && m.sm > 0 && m.sm <= 60) r.simp = Math.round(+m.sm);
        if (m.dst && typeof m.dst.name === 'string' && okP(m.dst.p)) { r.dest = { name: m.dst.name.slice(0, 80), p: [+m.dst.p[0], +m.dst.p[1]], q: typeof m.dst.q === 'string' ? m.dst.q.slice(0, 120) : '' };
          const s = m.sp; if (s && [s.dirt, s.road].every(v => Number.isFinite(v) && v >= 0 && v < 2e6)) r.split = { dirt: s.dirt, road: s.road, exitAt: Number.isFinite(s.exitAt) ? s.exitAt : null, entryAt: Number.isFinite(s.entryAt) ? s.entryAt : null }; }
        for (const k of ['fk', 'jn']) if (Array.isArray(m[k])) r[k] = m[k].filter(q => Array.isArray(q) && okP(q[0]) && Number.isFinite(q[1])).slice(0, 3000); if (r.fk && r.turns) r.turns = findTurns(r);
        state.routes.unshift(r); } } catch (e) { /* a saved route that no longer reads is not shown */ }
    if (state.routes.length === n0) { held.push(m); return null; } return state.routes[0];
  }
  LS.arr('masei.mine').slice().reverse().forEach(loadMine);
  { const d = LS.get('masei.recdraft', null);          // a recording that was cut off (the browser was closed): keep what there is
    if (d && typeof d === 'object' && Array.isArray(d.pts) && d.pts.length > 1 && d.pts.every(okP)) { try { const r = makeRoute('rec' + (d.t0 || Date.now()), 'הקלטה ' + new Date(d.t0 || Date.now()).toLocaleDateString('he-IL') + ' (שוחזרה)', d.pts); addMine(r, d.pts, true); } catch (e) { /* nothing to keep */ } }
    LS.set('masei.recdraft', null); }

  function b64ToBuf(s) {
    const out = new Uint8Array(Math.floor(s.length * 3 / 4)), STEP = 1 << 20; let o = 0;
    for (let i = 0; i < s.length; i += STEP) { const bin = atob(s.slice(i, i + STEP)); for (let k = 0; k < bin.length; k++) out[o++] = bin.charCodeAt(k); }
    return out.buffer.slice(0, o);
  }
  // Label fonts: from one JSON file when it is there (the Claude viewer serves no binary files), else from the .pbf files.
  let glyP = null; const glyphs = () => glyP || (glyP = getJSON(BASE + 'glyphs.json').then(j => j || {}));      // asked for by the map itself: the first screen does not wait for them
  maplibregl.addProtocol('glyph', async params => {
    const key = decodeURIComponent(params.url.slice(8)), GLY = await glyphs();
    if (GLY[key]) return { data: b64ToBuf(GLY[key]) };
    const r = await fetch(BASE + 'glyphs/' + key + '.pbf'); return { data: r.ok ? await r.arrayBuffer() : new ArrayBuffer(0) };
  });
  // Map files the user saved for the field live in the browser's cache storage, one whole file per region.
  const PACKS = 'masei-maps-1', CAN_SAVE = !FRAMED && 'caches' in window;
  const packKey = (url, built) => url + '?b=' + encodeURIComponent(built || '');
  async function packGet(url, built) { if (!CAN_SAVE) return null; try { const c = await caches.open(PACKS), r = await c.match(packKey(url, built)); return r ? await r.blob() : null; } catch (e) { return null; } }
  async function packPut(url, built, blob) { const c = await caches.open(PACKS); await c.put(packKey(url, built), new Response(blob, { headers: { 'content-type': 'application/octet-stream', 'content-length': String(blob.size) } })); }
  async function packDel(url, built) { try { const c = await caches.open(PACKS); await c.delete(packKey(url, built)); } catch (e) { /* nothing was kept */ } }
  // A map file is read from the device when it was saved there, in small ranges from the host when it allows that, and whole otherwise.
  class MapFile {
    constructor(key, url, enc, built) { this.key = key; this.url = url; this.enc = enc; this.built = built; this.buf = null; this.blob = null; this.ranges = null; this.first = null; }
    getKey() { return this.key; }
    async probe() {
      if (this.enc === 'b64json') { const r = await fetch(this.url); if (!r.ok) throw new Error('map file ' + r.status); this.buf = b64ToBuf((await r.json()).b64); this.ranges = false; return; }
      const kept = await packGet(this.url, this.built); if (kept) { this.blob = kept; this.ranges = false; return; }
      let r = await fetch(this.url, { headers: { Range: 'bytes=0-16383' } }).catch(() => null);
      if (r && r.status === 206) { this.ranges = true; return; }
      if (!r || !r.ok) r = await fetch(this.url);          // some hosts refuse a Range header outright: ask for the whole file
      if (!r.ok) throw new Error('map file ' + r.status + ' ' + (r.headers.get('content-type') || ''));
      this.buf = await r.arrayBuffer(); this.ranges = false;
    }
    async getBytes(offset, length, signal) {
      if (this.ranges === null && !this.blob && !this.buf) {
        if (navigator.onLine === false && !(await packGet(this.url, this.built).then(k => { if (k) { this.blob = k; this.ranges = false; } return k; }))) throw new Error('offline');   // not saved, and no reception
        if (!this.blob) { this.first = this.first || this.probe().catch(e => { this.first = null; throw e; }); await this.first; }                                              // a failed first try may be tried again
      }
      if (this.blob) return { data: await this.blob.slice(offset, offset + length).arrayBuffer() };
      if (this.buf) return { data: this.buf.slice(offset, offset + length) };
      if (navigator.onLine === false) throw new Error('offline');          // no reception, and this file is not on the device: do not even try
      const r = await fetch(this.url, { headers: { Range: 'bytes=' + offset + '-' + (offset + length - 1) }, signal });
      if (r.status !== 206) throw new Error('map range ' + r.status);
      return { data: await r.arrayBuffer() };
    }
  }
  const protocol = new pmtiles.Protocol();
  maplibregl.addProtocol('pmtiles', protocol.tile);
  const mapFiles = {};
  for (const s of (manifest && manifest.sources) || []) { mapFiles[s.id] = new MapFile(s.id, BASE + s.url, s.enc, manifest.built); protocol.add(new pmtiles.PMTiles(mapFiles[s.id])); }
  try { const p = maplibregl.setRTLTextPlugin(BASE + 'vendor/rtl-text.js', false); if (p && p.catch) p.catch(() => {}); } catch (e) { /* labels still draw, in typing order */ }

  // ---------- map ----------
  document.body.className = state.theme;
  const style = () => buildStyle(state.theme, state.manifest, mapData(), state.sel);
  let map;
  const openMap = () => { map = new maplibregl.Map({ container: 'map', style: style(), center: [35.0, 31.2], zoom: 6.8, minZoom: 5, maxZoom: 18, maxBounds: [[31.5, 27], [38.2, 34.4]], attributionControl: false, maxPitch: 70, locale: { 'ScaleControl.Kilometers': 'ק"מ', 'ScaleControl.Meters': "מ'" } }); };
  // What is kept on the phone must never be able to stop the app from opening: if the first try fails for any reason but the browser's graphics, it is tried again without the kept reports and routes.
  try { try { openMap(); } catch (e) { if (/webgl/i.test(String(e && e.message))) throw e; console.warn('MAPERR first try:', e && e.message); state.bootErr = true; LS.set('masei.reports.kept', LS.get('masei.reports', [])); held = LS.arr('masei.mine'); state.reports = []; LS.set('masei.srv', null); state.routes = state.routes.filter(r => !r.mine); $('#map').innerHTML = ''; openMap(); } }
  catch (e) {                                           // no WebGL: an old device, or a browser that has it switched off
    try { console.error('MAPERR map did not open:', e && e.message); } catch (x) { /* nothing */ } LS.set('masei.booterr', 1);
    for (const q of ['#first', '#fabs', '#status', '.search', '#btnTheme']) { const el = $(q); if (el) el.style.display = 'none'; }
    $('#sheet').className = 'full';
    $('#view').innerHTML = '<h2>המפה לא נפתחה</h2><p class="lead2">' + (/webgl/i.test(String(e && e.message)) ? 'הדפדפן הזה לא מאפשר להציג מפה (חסר בו WebGL). אפשר לפתוח את מסעי בדפדפן אחר, או לעדכן את הדפדפן.' : 'משהו השתבש בפתיחה. סוגרים את מסעי ופותחים שוב. המסלולים והנקודות שלכם נשארים שמורים.') + '</p><p class="note">נתקעתם בשטח? כותבים "חילוץ" ללירי, הבוט של העמותה בוואטסאפ. פצועים או סכנה מיידית: 100, 101 או 102.</p><a class="cta" target="_blank" rel="noopener" href="https://wa.me/' + LIRI + '?text=' + encodeURIComponent('חילוץ') + '">וואטסאפ מול לירי</a>';
    return;
  }
  map.addControl(new maplibregl.ScaleControl({ maxWidth: 90, unit: 'metric' }), 'top-right');
  setTimeout(() => { ensureEx(); ensureTr(); }, 2500);
  window.__map = map; window.__masei = { state, her: () => HER };   // for the test scripts
  let offNote = 0;
  map.on('error', e => {
    if (/^(relief|contours)$/.test(e.sourceId || '')) return;                // the relief is an extra: without it the map is whole
    const msg = String((e.error && e.error.message) || e);
    if (navigator.onLine === false || /Failed to fetch|NetworkError|Load failed/i.test(msg)) {          // no reception, and this region was not saved
      if (Date.now() - offNote > 20000) { offNote = Date.now(); toast(CAN_SAVE ? 'אין קליטה, והאזור הזה לא נשמר במכשיר. מורידים מראש ב"מפות בלי קליטה".' : 'אין קליטה, והמפה של האזור הזה לא נטענה.'); }
      return;
    }
    console.error('MAPERR', msg);
  });

  const ICON = {
    spring: ['#2F7FA6', 'drop'], waterfall: ['#2F7FA6', 'drop'], well: ['#2F7FA6', 'ring'], water: ['#2F7FA6', 'ring'], ford: ['#2F7FA6', 'waves'],
    camp: ['#2E7D5B', 'tent'], picnic: ['#2E7D5B', 'tent'], hut: ['#2E7D5B', 'tent'], view: ['#3A332A', 'eye'], fuel: ['#3A332A', 'fuel'], cave: ['#7A5A3C', 'arch'],
    ruins: ['#7A6A58', 'cols'], fort: ['#7A6A58', 'cols'], tomb: ['#7A6A58', 'cols'], memorial: ['#7A6A58', 'cols'], hospital: ['#C8372D', 'cross'], pharm: ['#2E7D5B', 'cross'], her: ['#A4532F', 'scroll'],
    peak: [null, 'peak'], pass: [null, 'pass'], gate: [null, 'gate']
  };
  // A report tells what is on the road now, so it goes off by itself: a closed gate after a week, water in a wadi after a day.
  function repsAll() { const s = typeof srvData === 'function' ? srvData().reps : []; return s.filter(x => x && REP_D[x.k] && x.k !== 'ranger' && okP(x.p) && +x.t > 0).map(x => ({ kind: x.k, p: x.p, t: +x.t * 1000, all: 1, id: String(x.id || '').slice(0, 10), y: +x.y || 0, u: +x.u > 0 ? +x.u * 1000 : 0, fx: x.fx ? 1 : 0, way: +x.way || 0, high: +x.high || 0, s: +x.s > 0 ? +x.s * 1000 : 0, cm: Array.isArray(x.cm) ? x.cm.filter(c => Array.isArray(c) && typeof c[0] === 'string').slice(-5) : [] })).filter(x => !(x.id && (repGone().includes(x.id) || state.reports.some(m => m.id === x.id)))); }
  function repGone() { const v = LS.get('masei.repgone', []); return Array.isArray(v) ? v.filter(x => typeof x === 'string') : []; }      // taken off by me, or told by me to be gone: not shown again here
  function repsNow() { const now = Date.now(), mine = state.reports.filter(x => REP_D[x.kind] && now < repEnd(x)); return mine.concat(repsAll().filter(x => (x.y > 0 || now < repEnd(x)) && !mine.some(m => m.kind === x.kind && hav(m.p, x.p) < 60))); }
  function repKey(x) { return (x.all ? 'a' : 'm') + (x.id || x.kind + Math.round(+x.t / 1000)); }
  const repAgo = t => { if (t % 36e5 && Date.now() - t < 9e5) return 'לפני כמה דקות'; const h = Math.floor((Date.now() - t) / 36e5); return h < 1 ? 'בשעה האחרונה' : h === 1 ? 'לפני שעה' : h === 2 ? 'לפני שעתיים' : h < 24 ? `לפני ${h} שעות` : h < 48 ? 'אתמול' : `לפני ${Math.floor(h / 24)} ימים`; };
  const REP = { blocked: ['#C8372D', 'x', 'חסום'], gate: ['#3A332A', 'bar', 'שער סגור'], mud: ['#8C5A2B', 'dots', 'בוץ'], sand: ['#B98A2E', 'dunes', 'חול עמוק'], water: ['#2F7FA6', 'waves', 'מים בנחל'], slide: ['#7A5C46', 'slide', 'סחף או מפולת'], hole: ['#5A4A78', 'hole', 'בור או סלעים'], fence: ['#4B5A66', 'fence', 'גדר או תיל'],
    animal: ['#3F7A4E', 'paw', 'בעלי חיים'], works: ['#D9730F', 'cone', 'עבודות'], fire: ['#D2401E', 'flame', 'שריפה או עשן'], danger: ['#D9820F', 'bang', 'סכנה אחרת'], ranger: ['#2E7D5B', 'star', 'פקח או שטח אש'] };
  function repPin(kind) {                            // on the map a report stands on a pin, so that the vehicle that is on the same spot does not hide it
    const c = document.createElement('canvas'); c.width = 72; c.height = 96; const g = c.getContext('2d'), d = REP[kind];
    g.beginPath(); g.moveTo(36, 94); g.lineTo(20, 62); g.lineTo(52, 62); g.closePath(); g.fillStyle = '#13204A'; g.fill(); g.beginPath(); g.arc(36, 35, 34, 0, 7); g.fill(); g.beginPath(); g.arc(36, 35, 31, 0, 7); g.fillStyle = '#fff'; g.fill(); g.drawImage(drawIcon(d[0], d[1]), 1, 0, 70, 70); return c;
  }
  function drawIcon(bg, glyph, night) {
    const c = document.createElement('canvas'); c.width = c.height = 48; const g = c.getContext('2d');
    const ink = night ? '#E9E4D8' : '#2B2620', halo = night ? '#101214' : '#F4F6FC';
    g.lineJoin = g.lineCap = 'round';
    if (bg) { g.beginPath(); g.arc(24, 24, 19, 0, 7); g.fillStyle = bg; g.fill(); g.lineWidth = 3; g.strokeStyle = halo; g.stroke(); g.fillStyle = g.strokeStyle = '#fff'; } else { g.fillStyle = ink; g.strokeStyle = halo; }
    g.lineWidth = 3; g.beginPath();
    switch (glyph) {
      case 'drop': g.moveTo(24, 11); g.bezierCurveTo(24, 11, 33, 22, 33, 28); g.arc(24, 28, 9, 0, Math.PI); g.bezierCurveTo(15, 22, 24, 11, 24, 11); g.fill(); break;
      case 'ring': g.arc(24, 24, 8, 0, 7); g.lineWidth = 4; g.stroke(); break;
      case 'waves': for (const y of [20, 29]) { g.moveTo(12, y); g.quadraticCurveTo(18, y - 6, 24, y); g.quadraticCurveTo(30, y + 6, 36, y); } g.stroke(); break;
      case 'tent': g.moveTo(24, 12); g.lineTo(36, 34); g.lineTo(12, 34); g.closePath(); g.fill(); g.beginPath(); g.fillStyle = bg; g.moveTo(24, 23); g.lineTo(28, 34); g.lineTo(20, 34); g.closePath(); g.fill(); break;
      case 'eye': g.ellipse(24, 24, 12, 7, 0, 0, 7); g.stroke(); g.beginPath(); g.arc(24, 24, 3.5, 0, 7); g.fill(); break;
      case 'fuel': g.fillRect(15, 13, 13, 22); g.moveTo(31, 18); g.lineTo(35, 22); g.lineTo(35, 32); g.stroke(); break;
      case 'arch': g.moveTo(14, 35); g.lineTo(14, 26); g.arc(24, 26, 10, Math.PI, 0); g.lineTo(34, 35); g.closePath(); g.fill(); break;
      case 'cols': g.fillRect(13, 13, 22, 4); g.fillRect(13, 32, 22, 4); for (const x of [15, 22, 29]) g.fillRect(x, 18, 4, 13); break;
      case 'cross': g.fillRect(21, 12, 6, 24); g.fillRect(12, 21, 24, 6); break;
      case 'scroll': g.fillRect(17, 15, 14, 18); g.lineWidth = 4; g.moveTo(15, 11); g.lineTo(15, 37); g.moveTo(33, 11); g.lineTo(33, 37); g.stroke();      // a scroll: a sheet between two rollers
        g.beginPath(); g.strokeStyle = bg; g.lineWidth = 1.6; for (const y of [20, 24, 28]) { g.moveTo(20, y); g.lineTo(28, y); } g.stroke(); break;
      case 'peak': g.moveTo(24, 9); g.lineTo(41, 38); g.lineTo(7, 38); g.closePath(); g.lineWidth = 5; g.stroke(); g.fill(); break;
      case 'pass': g.moveTo(8, 36); g.lineTo(18, 16); g.lineTo(24, 28); g.lineTo(30, 16); g.lineTo(40, 36); g.lineWidth = 8; g.stroke(); g.strokeStyle = ink; g.lineWidth = 4; g.stroke(); break;
      case 'gate': g.lineWidth = 8; g.moveTo(12, 34); g.lineTo(12, 16); g.moveTo(36, 34); g.lineTo(36, 16); g.moveTo(12, 22); g.lineTo(36, 22); g.stroke(); g.strokeStyle = ink; g.lineWidth = 4; g.stroke(); break;
      case 'x': g.moveTo(16, 16); g.lineTo(32, 32); g.moveTo(32, 16); g.lineTo(16, 32); g.lineWidth = 5; g.stroke(); break;
      case 'dots': for (const [x, y] of [[17, 28], [24, 19], [31, 28]]) { g.moveTo(x + 4, y); g.arc(x, y, 4, 0, 7); } g.fill(); break;
      case 'dunes': for (const y of [21, 31]) { g.moveTo(11, y); g.quadraticCurveTo(17, y - 9, 24, y); g.quadraticCurveTo(31, y - 9, 37, y); } g.stroke(); break;
      case 'slide': g.moveTo(12, 13); g.lineTo(34, 35); g.lineTo(12, 35); g.closePath(); g.fill(); for (const [x, y, r] of [[28, 17, 3.4], [35, 25, 2.8]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } break;
      case 'hole': g.moveTo(10, 20); g.lineTo(17, 20); g.lineTo(20, 31); g.lineTo(28, 31); g.lineTo(31, 20); g.lineTo(38, 20); g.lineWidth = 4; g.stroke(); break;
      case 'fence': for (const x of [15, 24, 33]) { g.moveTo(x, 13); g.lineTo(x, 35); } g.moveTo(11, 20); g.lineTo(37, 20); g.moveTo(11, 28); g.lineTo(37, 28); g.stroke(); break;
      case 'paw': g.ellipse(24, 29, 7, 5.6, 0, 0, 7); g.fill(); for (const [x, y] of [[14.5, 22], [20.5, 16.5], [27.5, 16.5], [33.5, 22]]) { g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); } break;
      case 'cone': g.moveTo(24, 11); g.lineTo(32, 33); g.lineTo(16, 33); g.closePath(); g.fill(); g.fillRect(12, 33, 24, 3.6); g.beginPath(); g.strokeStyle = bg; g.moveTo(19, 25); g.lineTo(29, 25); g.stroke(); break;
      case 'flame': g.moveTo(24, 10); g.bezierCurveTo(26, 18, 34, 20, 34, 28); g.arc(24, 28, 10, 0, Math.PI); g.bezierCurveTo(14, 23, 19, 22, 19, 16); g.bezierCurveTo(21, 18, 23, 15, 24, 10); g.fill(); break;
      case 'bar': g.moveTo(13, 24); g.lineTo(35, 24); g.lineWidth = 6; g.stroke(); break;
      case 'bang': g.fillRect(21.5, 11, 5, 16); g.arc(24, 33, 3.2, 0, 7); g.fill(); break;
      case 'star': g.moveTo(24, 11); g.lineTo(35, 17); g.lineTo(35, 27); g.quadraticCurveTo(33, 35, 24, 38); g.quadraticCurveTo(15, 35, 13, 27); g.lineTo(13, 17); g.closePath(); g.fill(); break;
    }
    return c;
  }
  function hatch(color) {                             // a tile of diagonal lines that repeats without a seam
    const S = 40, c = document.createElement('canvas'); c.width = c.height = S; const g = c.getContext('2d');
    g.strokeStyle = color; g.lineWidth = 2; g.globalAlpha = 0.42; g.beginPath();
    for (const o of [-S, 0, S]) { g.moveTo(o, S); g.lineTo(o + S, 0); }
    g.stroke(); return c;
  }
  map.on('styleimagemissing', e => {
    if (e.id === 'rt-arr') { const c = document.createElement('canvas'); c.width = c.height = 40; const g = c.getContext('2d'); g.lineJoin = g.lineCap = 'round'; g.moveTo(14, 9); g.lineTo(27, 20); g.lineTo(14, 31); g.lineWidth = 7; g.strokeStyle = '#13204A'; g.stroke(); if (!map.hasImage(e.id)) map.addImage(e.id, g.getImageData(0, 0, 40, 40), { pixelRatio: 2 }); return; }
    const ms = /^mks-(\w+)$/.exec(e.id), gn = /^gnum-(day|night)-([345])$/.exec(e.id);
    if (ms || gn) {
      if (map.hasImage(e.id)) return; const c = document.createElement('canvas'), W = ms ? 52 : 40, H = ms ? 38 : 40; c.width = W; c.height = H; const g = c.getContext('2d');
      if (ms) { g.fillStyle = '#2B2620'; g.fillRect(0, 0, W, H); g.fillStyle = '#FFFFFF'; g.fillRect(2, 2, W - 4, H - 4); g.fillStyle = MKC[ms[1]] || '#888888'; g.fillRect(2, 13, W - 4, 12); }
      else { const P = MASEI_PAL[gn[1]]; g.beginPath(); g.arc(20, 20, 17, 0, 7); g.fillStyle = P['g' + gn[2]]; g.fill(); g.lineWidth = 3; g.strokeStyle = P.halo; g.stroke(); g.fillStyle = gn[1] === 'day' ? '#FFFFFF' : '#101214'; g.font = '700 23px Rubik, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(gn[2], 20, 21.5); }
      map.addImage(e.id, g.getImageData(0, 0, W, H), { pixelRatio: 2 }); return;
    }
    const pm = /^pat-(day|night)-mil$/.exec(e.id);
    if (pm) { if (!map.hasImage(e.id)) map.addImage(e.id, hatch(MASEI_PAL[pm[1]].mil).getContext('2d').getImageData(0, 0, 40, 40), { pixelRatio: 2 }); return; }
    const m = /^(poi|rep)-(?:(day|night)-)?(.+)$/.exec(e.id); if (!m || map.hasImage(e.id)) return;
    if (m[1] === 'rep') { if (REP[m[3]]) map.addImage(e.id, repPin(m[3]).getContext('2d').getImageData(0, 0, 72, 96), { pixelRatio: 2 }); return; }
    const def = ICON[m[3]]; if (!def) return;
    const c = drawIcon(def[0], def[1], m[2] === 'night');
    map.addImage(e.id, c.getContext('2d').getImageData(0, 0, 48, 48));
  });
  map.on('mouseenter', 'rt-hit', () => { map.getCanvas().style.cursor = 'pointer'; });
  map.on('mouseleave', 'rt-hit', () => { map.getCanvas().style.cursor = ''; });

  const boardH = () => sheet.classList.contains('low') && cur === home ? lowH : innerHeight * (state.sel && cur !== home && !state.nav ? 0.56 : 0.46);
  const pad = () => CAR ? carPad() : wide() ? { top: Math.min(90, Math.round(innerHeight * 0.2)), bottom: Math.min(50, Math.round(innerHeight * 0.1)), left: 70, right: PW() + 48 } : { top: 90, bottom: Math.round(boardH()) + 30, left: 36, right: 36 };
  const mark = (el, p, label, opt) => { const m = new maplibregl.Marker({ element: el, ...opt }).setLngLat(p).addTo(map); el.setAttribute('role', 'img'); el.setAttribute('aria-label', label); return m; };
  let pins = [];
  // The nonprofit's routes and one's own: golden lines, drawn only beside their list, or always when the driver asks for it in the map settings. On any other screen a golden line is the way that was chosen, and nothing else.
  function idleVis() { const v = state.opts.ours === true || cur === routesView && !state.sel ? 'visible' : 'none'; for (const l of ['rt-idle-case', 'rt-idle', 'rt-idle-gap']) if (map.getLayer(l) && map.getLayoutProperty(l, 'visibility') !== v) map.setLayoutProperty(l, 'visibility', v); }
  function setSel(id) {
    state.sel = id; if (!state.nav && state.leg) setLeg(null); idleVis();
    const no = ['!=', ['get', 'id'], id || ''], yes = ['==', ['get', 'id'], id || ''];
    for (const l of ['rt-idle-case', 'rt-idle', 'rt-idle-gap']) if (map.getLayer(l)) map.setFilter(l, no);
    for (const l of ['rt-sel-case', 'rt-sel', 'rt-sel-gap', 'rt-arrow']) if (map.getLayer(l)) map.setFilter(l, yes);
    pins.forEach(p => p.remove()); pins = [];
    const r = state.routes.find(x => x.id === id), ks = map.getSource('km'), gs = map.getSource('grade');
    if (ks) ks.setData(kmData(r));
    if (gs) gs.setData(gradeData(r));
    for (const l of ['rt-idle-case', 'rt-idle', 'rt-idle-gap']) if (map.getLayer(l)) map.setPaintProperty(l, 'line-opacity', r ? 0.4 : 1);
    if (!r) return;
    for (const [p, cls] of [[r.flat[0], 'pin'], [r.flat[r.flat.length - 1], 'pin end']]) {
      const d = document.createElement('div'), st = cls === 'pin'; d.className = cls; if (r.cat) { if (loopOf(r)) { if (!st) continue; } const b = document.createElement('b'); b.textContent = loopOf(r) ? 'כניסה ויציאה' : st ? 'כניסה' : 'יציאה'; d.append(b); }
      pins.push(mark(d, p, st ? 'תחילת המסלול' : 'סוף המסלול'));
    }
  }
  function refreshData() { const d = mapData(); for (const k of ['routes', 'gaps', 'reports', 'km', 'grade', 'rec', 'heritage']) { const s = map.getSource(k); if (s) s.setData(d[k]); } }

  // ---------- UI ----------
  const sheet = $('#sheet'), view = $('#view');
  let freeW = innerWidth, lowH = 270, stopFling = () => {};
  // The panel stays where the finger leaves it. A screen that draws itself again does not move it; only another screen, or a button, does.
  let userAt = null, lastC = '';
  const snap = (c, own) => {
    if (userAt && !own && userAt.cur === cur && c === lastC && !state.nav && !wide()) { fitBoard(); return void backTrap(); }
    userAt = null; if (!own) lastC = c; if (own !== 'fling') { stopFling(); } sheet.style.transform = ''; sheet.style.removeProperty('--sh'); document.body.classList.remove('tall');
    sheet.className = c; if (state.pick && cur !== pickBar) state.pick = null; pinFab(); fitBoard(); backTrap(); };
  // On the home screen the half-open board is only as tall as what a driver needs first; pulled up, it is the menu. On a route, its own buttons take the place of the search bar.
  function fitBoard() {
    if (map) idleVis(); const top = document.getElementById('homeTop'), half = sheet.classList.contains('half'), low = half && cur === home && !!top && !wide(), rt = cur !== home && !state.nav && !!document.getElementById('statBox');
    if (sheet.classList.contains('free')) { document.body.classList.toggle('onroute', rt && !wide()); if (rt) rtTop(); return; }
    if (low) { lowH = Math.round(Math.min(innerHeight * 0.64, top.offsetHeight + 34)); sheet.style.setProperty('--low', lowH + 'px'); view.scrollTop = 0; }
    const fitB = (state.nav || cur === recBar) && sheet.classList.contains('peek'); if (fitB) { view.scrollTop = 0; driveH(); } sheet.classList.toggle('fit', fitB);
    sheet.classList.toggle('low', low); document.body.classList.toggle('menu', cur === home && sheet.classList.contains('full') && !wide()); document.body.classList.toggle('onroute', rt && !wide());
    document.documentElement.style.setProperty('--bh', low ? lowH + 'px' : half ? (rt ? '56dvh' : '46dvh') : fitB ? sheet.style.getPropertyValue('--dh') || '190px' : '132px'); if (rt) rtTop();
  }
  function driveH() {                                // the drive's low board is exactly as tall as its numbers and buttons, with whatever line is above them
    const e = view.querySelector('#navWaze:not([hidden])') || view.querySelector('.navsee') || view.querySelector('.navacts'); if (!e) return;
    sheet.style.setProperty('--dh', Math.round(Math.min(innerHeight * 0.7, e.offsetTop + e.offsetHeight - view.offsetTop + 28 + 12)) + 'px');
  }
  new MutationObserver(() => { if (sheet.classList.contains('fit')) driveH(); }).observe(view, { subtree: true, childList: true, attributes: true, attributeFilter: ['hidden'] });
  function rtTop() {
    const q = state.routes.find(x => x.id === state.sel), f = document.getElementById('rtFav'); if (!q || !f) return;
    f.hidden = FRAMED || !!q.temp; const on = q.cat ? false : favs().includes(q.id); f.classList.toggle('on', on); f.setAttribute('aria-pressed', String(on)); f.setAttribute('aria-label', q.cat ? 'שמירה במסלולים שלי' : on ? 'הסרה מהמועדפים' : 'הוספה למועדפים');
    document.getElementById('rtShare').hidden = FRAMED;
  }
  const favs = () => { const v = LS.get('masei.fav', []); return Array.isArray(v) ? v.filter(x => typeof x === 'string') : []; };
  function openMenu() {
    if (state.rec || state.plan || state.pick) return toast('לסיום לוחצים על הכפתור שבלוח.', 2600);
    if (document.body.classList.contains('searching')) closeSearch(); setSpot(null); if (pmark) { pmark.remove(); pmark = null; } setSel(null); home(); if (cur !== home) return; snap('full', 1);
    const m = document.getElementById('homeMore'); view.scrollTop = m ? Math.max(0, m.offsetTop - view.offsetTop - 4) : 0; if (m) m.focus({ preventScroll: true });
  }   // every screen but the "choose a place" bar ends a half-made choice
  // The phone's own "back" button or swipe. Without this it closes the whole app from any inner screen, and in the middle of a drive.
  // One extra step is kept in the browser's history while there is somewhere to go back to inside; on the home screen "back" leaves, as everywhere.
  let trapOn = false, hashWas = location.hash;
  const backInside = () => !!(view.querySelector('.back') || document.body.classList.contains('menu') || document.body.classList.contains('searching') || state.nav || state.rec || state.plan || state.pick);
  function backTrap() { if (FRAMED || trapOn || !window.history || !history.pushState || !backInside()) return; try { history.pushState({ masei: 1 }, ''); trapOn = true; } catch (e) { /* the browser keeps its own back */ } }
  window.addEventListener('popstate', e => {
    if (e.state && e.state.masei) { trapOn = true; return; }                 // "forward" again: nothing to undo
    trapOn = false;
    if (location.hash !== hashWas) { hashWas = location.hash; return; }      // a link was opened while the app is up: that is not "back", and the link opens by itself
    const b = view.querySelector('.back'); if (TQ) { tourEnd(); backTrap(); return; }
    if (document.body.classList.contains('searching')) closeSearch();
    else if (b) b.click();
    else if (document.body.classList.contains('menu')) { home(); return; }
    else if (state.nav) toast(state.nav.gps ? 'הניווט ממשיך. לסיום לוחצים על ה-X.' : 'ההדגמה ממשיכה. לסיום לוחצים על ה-X.', 2600);
    else if (state.rec) toast('ההקלטה ממשיכה. לסיום לוחצים על כפתור הסיום.', 2600);
    else if (state.plan || state.pick) toast('לסיום לוחצים על הכפתור שבלוח.', 2600);
    else return;
    backTrap();
  });
  let toastT;
  function toast(msg, ms = 4200) { if (CAR && booted) carToast(msg); const t = $('#toast'); t.textContent = msg; t.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { t.hidden = true; }, ms); }
  const I = {
    imp: '<svg viewBox="0 0 24 24"><path d="M12 4v10M8 10l4 4 4-4M5 18h14"/></svg>', rec: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3" fill="currentColor"/></svg>',
    rep: '<svg viewBox="0 0 24 24"><path d="M12 4l9 15H3zM12 10v4M12 16.5v.5"/></svg>', plan: '<svg viewBox="0 0 24 24"><circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="6" r="2.2"/><path d="M7.8 16.6c3-2.2 1.4-5.2 4.2-6.6 1.8-.9 3.2-1.300 4.4-2.600"/></svg>', pin: '<svg viewBox="0 0 24 24"><path d="M12 21s6.5-6.2 6.5-11A6.5 6.500 0 0 0 5.500 10c0 4.800 6.500 11 6.500 11z"/><circle cx="12" cy="10" r="2.300"/></svg>', sos: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.2"/><path d="M6.5 6.5l3.2 3.2M17.5 6.5l-3.2 3.2M6.5 17.5l3.2-3.2M17.5 17.5l-3.2-3.2"/></svg>'
  };
  const fmtKm = k => (k >= 100 ? Math.round(k) : k.toFixed(1));
  // ---------- Shabbat and festivals: the app rests, as the nonprofit does ----------
  // From 40 minutes before the earliest sunset in the country on the eve, until the latest end of the day in the country (the sun 8.5 degrees under the horizon).
  // A drive or a recording that is already going on is never cut. An emergency door leaves the map, the position and the rescue screen. In any doubt the app stays open.
  const REST = { on: null, emg: false };
  const REST_REF = [[35.57, 33.28], [35.69, 32.99], [34.99, 32.79], [35.22, 31.78], [34.78, 32.08], [34.79, 31.25], [35.39, 31.46], [34.80, 30.61], [35.16, 30.17], [34.95, 29.56]];
  const DAY_MS = 864e5, isSat = t => new Date(t).getUTCDay() === 6, isRestDay = t => isSat(t) || !!GEO.yomTov(new Date(t));          // t: 10:00 UTC of a date in Israel
  const restFirst = t => Math.min(...REST_REF.map(p => +GEO.sunTimes(new Date(t), p[1], p[0]).set)) - 40 * 60000;                   // of the eve whose date is t
  const restLast = t => Math.max(...REST_REF.map(p => +GEO.sunTimes(new Date(t), p[1], p[0]).night));                               // of the rest day whose date is t
  function restChain(X) { const d = [X]; while (isRestDay(d[d.length - 1] + DAY_MS)) d.push(d[d.length - 1] + DAY_MS); return d; }   // a festival next to Shabbat, or two days of one: one rest
  function restAt(now) {                             // null at an ordinary time; else when the app opens again, which day it is now, and what the rest is made of
    if (FRAMED) return null;
    try {
      const il = ilParts(now), base = Date.UTC(il.y, il.m - 1, il.d, 10);                         // 10:00 UTC of the date in Israel: the same weekday as there
      for (const X of [base, base + DAY_MS]) {
        if (!isRestDay(X) || +now < restFirst(X - DAY_MS)) continue;
        const days = restChain(X), end = restLast(days[days.length - 1]);
        if (+now < end && isFinite(end)) {
          const cur = days.find(d => +now < restLast(d)) || days[days.length - 1];                // a day ends at its own nightfall, and the next one has begun by then
          return { end: new Date(end), sat: days.some(isSat), yt: days.some(d => !!GEO.yomTov(new Date(d))), day: new Date(cur), endSat: isSat(days[days.length - 1]) };
        }
      }
    } catch (e) { /* any doubt: open */ }
    return null;
  }
  function restNext(now) {                           // the rest that begins within the next 30 hours, to say so ahead of time on the home screen; null at any other time
    if (FRAMED) return null;
    try {
      const il = ilParts(now), base = Date.UTC(il.y, il.m - 1, il.d, 10);
      for (const X of [base + DAY_MS, base + 2 * DAY_MS]) {
        if (!isRestDay(X) || isRestDay(X - DAY_MS)) continue;                                     // only the first day of a rest: the others are part of it
        const start = restFirst(X - DAY_MS); if (!(+now < start) || start - now > 30 * 36e5) continue;
        const days = restChain(X), end = restLast(days[days.length - 1]);
        if (isFinite(start) && isFinite(end)) return { start: new Date(start), end: new Date(end), sat: days.some(isSat), yt: days.some(d => !!GEO.yomTov(new Date(d))) };
      }
    } catch (e) { /* no notice */ }
    return null;
  }
  const restOf = r => (r.sat && r.yt ? 'בשבת ובחג' : r.sat ? 'בשבת' : 'בחג');
  function dayWord(t) {                              // "today", "tomorrow", or the name of the day, counted on the clock in Israel
    const a = ilParts(new Date()), b = ilParts(t), days = Math.round((Date.UTC(b.y, b.m - 1, b.d) - Date.UTC(a.y, a.m - 1, a.d)) / 864e5);
    return days <= 0 ? 'היום' : days === 1 ? 'מחר' : 'יום ' + ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת'][b.day];
  }
  function restWhen(r) {                             // "today at 17:32", "tomorrow at 17:32", or the name of the day
    const d = dayWord(r.end);
    return (d.startsWith('יום') ? 'ב' + d : d) + ' בשעה ' + HM(new Date(+r.end + 59999));
  }
  function restCheck() {
    const r = restAt(new Date()), el = $('#rest'); if (!el) return;
    if (!r) { if (REST.on) { REST.on = null; REST.emg = false; document.body.classList.remove('rest'); el.hidden = true; if (!state.nav && !state.rec && cur === restView) home(); } return; }
    REST.on = r;
    if (state.nav || state.rec) return;              // never in the middle of a drive or a recording: the screen comes when it ends
    document.body.classList.add('rest');
    if (REST.emg) return;
    $('#restT').textContent = isSat(+r.day) ? 'שבת שלום' : (GEO.holiday(r.day) || 'חג שמח');
    $('#restP').textContent = `מסעי נחה ${restOf(r)}, כמו עמותת ידיעת דרך ישראל. היא נפתחת שוב ${restWhen(r)}.`;
    const par = isSat(+r.day) ? GEO.parasha[new Date(+r.end).toISOString().slice(0, 10)] || GEO.parasha[new Date(+r.end - 6 * 36e5).toISOString().slice(0, 10)] : '';
    $('#restPar').textContent = par ? 'פרשת ' + par : '';
    if (el.hidden) { el.hidden = false; try { $('#btnEmg').focus({ preventScroll: true }); } catch (e) { /* no focus here */ } }
  }
  function restView() {                              // the emergency board: the map and the position stay, and the way to call for help
    const r = REST.on; if (!r) { REST.emg = false; return home(); }
    cur = restView;
    const c = inMap(state.pos) ? state.pos : null, g = c ? GEO.toITM(c[0], c[1]).map(Math.round) : null, what = r.endSat ? 'השבת' : 'החג';
    view.innerHTML = `<h2>מצב חירום</h2><p class="sub">המפה והמיקום פועלים. שאר מסעי נפתח שוב ${restWhen(r)}.</p>
      ${g ? `<p class="lead2">המיקום שלכם: נ"צ <span dir="ltr">${g[0]}/${g[1]}</span></p>` : ''}
      <div class="two"><button class="btn2" data-act="restlocate">המיקום שלי במפה</button><button class="btn2" data-act="rescue">חילוץ ומספרי חירום</button></div>
      <p class="note"><b>העמותה לא פעילה בשבת ובחג.</b> בקשת חילוץ שנשלחת עכשיו ללירי נכנסת לתור, והמתנדבים מקבלים אותה בצאת ${what}. פצועים או סכנה מיידית: מתקשרים ל-100 או ל-101.</p>
      <button class="btn2" data-act="restback">חזרה למסך ${what}</button>`;
    snap('half');
  }
  // ---------- "closest to you", at the head of the home screen (0.13): one position, read on this device and sent nowhere ----------
  let homePos = null, homeAsk = false, homeNear = [];
  const herePos = () => inMap(state.pos) && Date.now() - state.fixT < 600000 ? state.pos : homePos && Date.now() - homePos.t < 1800000 ? homePos.p : null;
  function nearRows(c) {                             // the closest of each kind: a place from the Bible, a spring or a lookout, and the start of a route
    const out = [];
    if (HER && state.opts.her !== false) { const b = HER.list.filter(h => h.c > 0 && h.t !== 'r' && herShown(h)).map(h => [h, hav(c, h.p) / 1000]).sort((x, y) => x[1] - y[1])[0]; if (b && b[1] <= 25) out.push({ d: b[1], p: b[0].p, attr: `data-her="${esc(b[0].id)}"`, icon: kindIcon('her'), t: b[0].h, k: 'מקום מהמקרא, ' + b[0].r }); }
    homeNear = [];
    for (const kinds of [['spring', 'waterfall'], ['view', 'cave', 'ruins', 'fort']]) { const b = nearest(kinds, c, 12).find(x => x.name); if (b && b.d <= 15) { homeNear.push(b); out.push({ d: b.d, p: b.p, attr: `data-hnear="${homeNear.length - 1}"`, icon: kindIcon(b.kind), t: dn(b.name, b.kind), k: KHE[b.kind] }); } }
    const r = state.routes.filter(x => !x.cat && !x.temp).map(x => [x, hav(c, x.flat[0]) / 1000]).sort((x, y) => x[1] - y[1])[0];
    if (r && r[1] <= 60) out.push({ d: r[1], p: r[0].flat[0], attr: `data-route="${esc(r[0].id)}"`, icon: `<i class="ki"><svg viewBox="0 0 24 24">${G.line}</svg></i>`, t: r[0].name, k: 'מסלול, מההתחלה שלו' });
    return out.sort((x, y) => x.d - y.d);
  }
  function homeNearHTML() {
    const c = herePos(), around = (t, sub) => `<ul class="list"><li><button class="row around" data-act="around">${kindIcon('her')}<span><b>${t}</b><small>${sub}</small></span><span class="chev">‹</span></button></li></ul>`;
    if (!c) return around('מה סביבנו', 'מקומות מהמקרא, מעיינות ותצפיות ליד המיקום שלכם') + (FRAMED || !navigator.geolocation ? '' : '<button class="btn2" data-act="nearme" style="margin-top:8px">מה הכי קרוב אליי עכשיו?</button>');
    if (!HER || !IDX) return '<h3>הכי קרוב אליכם</h3><p class="sub" role="status">מחפש…</p>' + around('מה סביבנו', 'כל מה שקרוב, עם המרחק והכיוון');
    const rows = nearRows(c);
    return (rows.length ? `<h3>הכי קרוב אליכם</h3><ul class="list near">${rows.map((x, i) => `<li><button class="row${i ? '' : ' first'}" ${x.attr}>${x.icon}<span><b>${esc(x.t)}</b><small>${esc(x.k)}</small></span><span class="nd"><b>${fmtD(x.d)}</b><small>${sideOf(c, x.p)}</small></span></button></li>`).join('')}</ul><p class="sub">בקו אווירי. לידיעה בלבד, ולא המלצה להגיע.</p>` : '') + around('מה סביבנו', 'כל מה שקרוב, עם המרחק והכיוון');
  }
  // The verse of the place: the first thing on the home screen that is ours alone. A place near the driver whose verse tells something and is short enough to be read whole; another one each day.
  // Verses that only list towns, borders or families stay in the place's own card.
  const dryRef = q => { const [b, c] = String(q).split('.'), n = +c; return b === 'Joshua' ? n >= 12 && n <= 21 : b === 'Numbers' ? n === 33 || n === 34 : b === 'Ezra' ? n === 2 || n === 8 || n === 10 : b === 'Nehemiah' ? n === 3 || n === 7 || n >= 11 : b === 'I_Chronicles' ? n <= 9 || n === 11 || n === 12 || n === 27 : b === 'II_Samuel' && n === 23; };
  function dayPlace() {
    if (!HER || FRAMED || state.opts.her === false) return null; const me = herePos(), c = me || map.getCenter().toArray();
    const near = HER.list.filter(h => herShown(h) && h.x.length <= 205 && (h.w || h.c > 0 && !dryRef(h.q))).map(h => [h, hav(c, h.p) / 1000]).sort((a, b) => a[1] - b[1]), told = near.filter(x => x[0].w && x[1] <= 60).slice(0, 7), L = told.length > 2 ? told : near.slice(0, 7); if (!L.length) return null;
    const il = ilParts(new Date()), k = Math.floor(Date.UTC(il.y, il.m - 1, il.d) / 864e5) % L.length; return { h: L[k][0], d: L[k][1], me: !!me };
  }
  function verseCard() {
    const v = dayPlace(); if (!v) return ''; const { h, d, me } = v;
    return `<button class="vcard" data-her="${esc(h.id)}"><small>${me ? `התנ"ך סביבכם · ${esc(h.n)}, ${fmtD(d)} מכאן` : `התנ"ך על המפה · ${esc(h.n)}`}</small>${h.w ? `<b class="vw">${esc(h.w)}</b>` : ''}<span class="vx">${herVerse(h)}</span><small class="vr">${esc(h.r)}<i>למקום ‹</i></small></button>`;
  }
  // The one card of the home screen: the closest route of ours, else the closest thing the map knows, else the question.
  function homeCard() {
    { const w = nwCard(); if (w) return w; }
    const c = herePos(), box = (attr, over, t, sub, go) => `<button class="hcard" ${attr}><span><small>${over}</small><b>${esc(t)}</b><small>${esc(sub)}</small></span><i>${go}</i></button>`;
    if (!c) return FRAMED || !navigator.geolocation ? box('data-act="routes"', 'לאן יוצאים?', 'בחירת מסלול', 'של העמותה, ומהמפה הפתוחה', 'לרשימה') : box('data-act="nearme"', 'לאן יוצאים?', 'מה הכי קרוב אליכם', 'המיקום נשאר בטלפון', 'לבדוק');
    const q = state.routes.filter(x => !x.cat && !x.temp).map(x => [x, hav(c, x.flat[0]) / 1000]).sort((x, y) => x[1] - y[1])[0];
    if (q && q[1] <= 60) return box(`data-route="${esc(q[0].id)}"`, `המסלול הכי קרוב אליכם · ${fmtD(q[1])}`, q[0].name.split(':')[0], `${fmtKm(q[0].km)} ק"מ${q[0].asc != null ? ` · עלייה ${q[0].asc} מ'` : ''}`, 'למסלול');
    const x = HER && IDX ? nearRows(c)[0] : null; if (x) return box(x.attr, 'הכי קרוב אליכם · ' + fmtD(x.d), x.t, x.k, 'לפרטים');
    return box('data-act="around"', 'מה סביבנו', 'מה שקרוב אליכם', 'עם המרחק והכיוון', 'לרשימה');
  }
  let looked = false, lookAt = null; map.on('dragstart', () => { looked = true; }); map.on('zoomstart', e => { if (e.originalEvent) looked = true; });
  function homeLook() {                              // once, when the position is known and nobody touched the map: from the whole country to where the driver is
    const c = herePos(); if (looked || !c || cur !== home || state.sel || location.hash || !lookAt || hav(lookAt, map.getCenter().toArray()) > 2000) return; looked = true;
    map.easeTo({ center: c, zoom: 9.6, padding: pad(), duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 1100 }); map.once('moveend', () => map.setPadding({ top: 0, right: 0, bottom: 0, left: 0 }));
  }
  function nearPaint() {
    const b = document.getElementById('nearBox'); if (!b || cur !== home) return;
    const h0 = b.offsetHeight, y = view.scrollTop; b.innerHTML = homeNearHTML(); if (y > h0) view.scrollTop = y + b.offsetHeight - h0; const k = document.getElementById('homeCard'); if (k) k.innerHTML = homeCard(); const vc = document.getElementById('verseCard'); if (vc) vc.innerHTML = verseCard(); if (sheet.classList.contains('low')) fitBoard(); homeLook();
  }
  function nearLoad() { if (herePos() && !(HER && IDX)) Promise.all([ensureHer(), ensureIdx()]).then(nearPaint); }
  function nearAsk(tap) {                            // without a tap only when the driver has already allowed the position
    if (FRAMED || homeAsk || !navigator.geolocation || (REST.on && !tap)) return;
    homeAsk = true;
    navigator.geolocation.getCurrentPosition(p => {
      homeAsk = false; const c = [p.coords.longitude, p.coords.latitude];
      if (!inMap(c)) { if (tap) toast('המיקום שהטלפון נותן הוא מחוץ למפה של מסעי, שמכסה את ישראל.'); return; }
      homePos = { p: c, t: Date.now() }; nearPaint(); nearLoad();
    }, e => { homeAsk = false; if (tap) { if (e.code === 1) locHelp(); else toast(NO_FIX); } }, { enableHighAccuracy: false, maximumAge: 120000, timeout: 20000 });
  }
  function nearAuto() {
    if (FRAMED || REST.on || state.nav || state.rec || document.visibilityState !== 'visible' || (homePos && Date.now() - homePos.t < 120000) || !navigator.permissions || !navigator.permissions.query) return nearLoad();
    navigator.permissions.query({ name: 'geolocation' }).then(q => { if (q.state === 'granted') nearAsk(); }, () => { /* this browser does not say */ }); nearLoad();
  }
  const firstRoute = () => state.routes.find(r => !r.mine && !r.cat && /אשתאול/.test(r.name)) || state.routes.find(r => !r.mine && !r.cat) || null;   // the route a first visit is shown: one of the nonprofit's own
  let homeStay = false;                              // the menu is drawn again in place (a colour was chosen), and not closed
  // The menu in four short lists and not one long one (0.29): each thing has one place. The last list that was open stays open.
  const MT = [['go', 'לנסוע', 'line'], ['see', 'לגלות', 'book'], ['us', 'ביחד', 'wheel'], ['mine', 'שלי', 'point']]; let mtab = LS.get('masei.mtab', 'go'); if (!MT.some(t => t[0] === mtab)) mtab = 'go';
  const mpane = k => `<section class="mpane" id="mp-${k}" role="tabpanel" aria-labelledby="mt-${k}"${mtab === k ? '' : ' hidden'}>`;
  function mtabSet(k) { if (!MT.some(t => t[0] === k)) return; mtab = k; LS.set('masei.mtab', k); for (const [q] of MT) { const b = $('#mt-' + q), e = $('#mp-' + q); if (b) { b.classList.toggle('on', q === k); b.setAttribute('aria-selected', String(q === k)); } if (e) e.hidden = q !== k; } const m = $('#homeMore'); if (m && sheet.classList.contains('full')) view.scrollTop = Math.max(0, m.offsetTop - view.offsetTop - 4); }
  // ---------- where I was (0.29): what was opened, heard and looked for stays, and the next opening goes on from there. On the phone; of a registered user, in his private copy too.
  const histKey = x => x.k + ':' + (x.i || x.u || x.n + x.p), hist = () => LS.arr('masei.hist').filter(x => typeof x.n === 'string' && x.t > 0 && /^[rlph]$/.test(x.k) && (!x.p || okP(x.p)));
  function histAdd(x) { if (CAR || FRAMED || !booted) return; try { if (LS.arr('masei.hist').length === 0 && navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) { /* the browser decides */ }
    x.t = Date.now(); x.n = String(x.n).slice(0, 80); if (x.p) x.p = [+(+x.p[0]).toFixed(5), +(+x.p[1]).toFixed(5)]; const L = hist(), k = histKey(x), was = L.find(q => histKey(q) === k); if (was && was.s) x.s = 1; LS.set('masei.hist', [x].concat(L.filter(q => q !== was)).slice(0, 30)); keepSoon(60000); }
  function histRoute(r) {
    if (r.dest) return histAdd({ k: 'p', n: r.dest.name, p: r.dest.p, d: 'point' }); if (r.temp) return; const n = r.name.split(':')[0], w = fmtKm(r.km) + ' ק"מ';
    if (!r.cat) return histAdd({ k: 'r', i: r.id, n, w }); let u = ''; try { u = ((routeLinkText(r) || '').match(/#(?:ln|r)=\S+/) || [''])[0]; } catch (e) { /* kept as a place */ }
    histAdd(u && u.length < 1500 ? { k: 'l', u, n, w } : { k: 'p', n, p: r.flat[0], d: 'track' });
  }
  function histGo(i) {
    const x = hist().find(q => String(q.t) === i); if (!x) return home(); if (x.k === 'r') { if (state.routes.some(r => r.id === x.i)) return openRoute(x.i); LS.set('masei.hist', hist().filter(q => q !== x && histKey(q) !== histKey(x))); toast('המסלול הזה כבר לא בטלפון.'); return home(); }
    if (x.k === 'l') return void openLink(x.u); if (x.k === 'h') return void ensureHer().then(() => openHer(x.i, false, 'home')); openPlace({ name: x.d === 'grid' ? '' : x.n, kind: x.d || 'point', p: x.p, addr: x.a && okAddr(x.a) || undefined, from: 'home' });
  }
  const histIcon = x => `<i class="ki"><svg viewBox="0 0 24 24">${G[x.k === 'h' ? 'book' : x.k === 'p' ? 'point' : 'line']}</svg></i>`, histWhen = t => { const d = Math.floor((new Date().setHours(0, 0, 0, 0) - new Date(t).setHours(0, 0, 0, 0)) / 864e5); return d <= 0 ? 'היום' : d === 1 ? 'אתמול' : d < 7 ? 'לפני ' + d + ' ימים' : new Date(t).toLocaleDateString('he-IL', { day: 'numeric', month: 'numeric' }); };
  const histWhat = x => (x.k === 'h' ? (x.s ? 'שמעתם' : 'מקום מהמקרא') : x.k === 'p' ? 'מקום' : 'מסלול' + (x.w ? ', ' + x.w : '')) + ' · ' + histWhen(x.t);
  const histHome = () => { const L = hist().slice(0, 8); return L.length ? `<h3 class="hh">ממשיכים מאיפה שעצרתם</h3><div class="hrow" tabindex="0" role="group" aria-label="מה שפתחתם לאחרונה">${L.map(x => `<button data-act="hist" data-v="${x.t}">${histIcon(x)}<span><b>${esc(x.n)}</b><small>${esc(histWhat(x))}</small></span></button>`).join('')}</div>` : ''; };
  const histMine = () => { const L = hist(), q = LS.arr('masei.recent').filter(x => typeof x.name === 'string' && okP(x.p)); return (L.length ? `<h3>פתחתי לאחרונה</h3><ul class="list">${L.slice(0, 10).map(x => `<li><button class="row" data-act="hist" data-v="${x.t}">${histIcon(x)}<span><b>${esc(x.n)}</b><small>${esc(histWhat(x))}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : '') + (q.length ? `<h3>חיפושים אחרונים</h3><ul class="list">${q.slice(0, 8).map((x, i) => `<li><button class="row" data-act="histq" data-v="${i}">${kindIcon(x.kind)}<span><b>${esc(dn(x.name, x.kind))}</b><small>${esc(KHE[x.kind] || x.sub || '')}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : '') + (L.length || q.length ? '<button class="btn2 quiet" data-act="histdel">ניקוי ההיסטוריה</button>' : ''); };

  function home() {
    if (REST.on && REST.emg) return restView();          // on Shabbat the emergency board stands in for the home screen
    if (stMk.length) stPins(null); if (rsMk.length) rsPins(null);
    const stay = cur === home && document.body.classList.contains('menu') && homeStay, y0 = view.scrollTop; homeStay = false;
    cur = home; state.pick = null; droveSet(null);
    const s = sky(), rn = restNext(s.now);
    const know = (act, icon, t, sub, href) => `<li><${href ? `a href="${href}" target="_blank" rel="noopener"` : `button data-act="${act}"`} class="row"><i class="ki"><svg viewBox="0 0 24 24">${G[icon]}</svg></i><span><b>${t}</b><small>${sub}</small></span><span class="chev">‹</span></${href ? 'a' : 'button'}></li>`;
    const st = startSteps(), stDone = st.filter(x => x.done).length;
    const tour = LS.get('masei.how', 0) || stDone === st.length ? '' : `<div class="how"><b>${stDone ? 'ממשיכים מאיפה שעצרתם' : 'פעם ראשונה כאן?'}</b><p>${stDone ? `עשיתם ${stDone} מתוך ${st.length} צעדים. הבא: ${st.find(x => !x.done).t}.` : firstRoute() ? 'דקה אחת על מסלול שנסענו בו: הצילומים, הסיפורים והקטע הקשה.' : 'כמה צעדים קצרים, מהיכרות עם המפה ועד היציאה לשטח.'}</p>
      ${!stDone && firstRoute() ? '<button class="cta" data-act="firstdrive">לראות מסלול שלנו בדקה</button>' : ''}
      <div class="two"${!stDone && firstRoute() ? ' style="margin-top:8px"' : ''}><button class="${!stDone && firstRoute() ? 'btn2' : 'cta'}" data-act="start">מתחילים כאן</button><button class="btn2" data-act="howok">לא עכשיו</button></div></div>`;
    const me = state.me, order = state.routes.map(r => ({ r, f: fit(entryOf(r), me) })).sort((p, q) => !me ? 0 : (q.f.ok - p.f.ok) || (q.f.hits - p.f.hits)), fv = favs(); if (fv.length) order.sort((p, q) => fv.includes(q.r.id) - fv.includes(p.r.id));
    const myR = order.filter(x => x.r.mine), ourR = order.filter(x => !x.r.mine && (!x.r.cat || x.r.id === state.sel));
    const act = (a, icon, t, cls) => `<button class="act${cls || ''}" data-act="${a}">${icon}<span>${t}</span></button>`, line = p => `<svg viewBox="0 0 24 24">${p}</svg>`;
    view.innerHTML = `<div id="homeTop"><div class="hello"><h2>${s.greet}</h2><p class="sub">${s.heb} · ${s.now.toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric' })}${s.par ? ' · פרשת ' + s.par : ''}</p></div>
      ${s.shab ? `<p class="skyline shab">${s.shab.to ? `<b>ערב שבת.</b> הדלקת נרות בין ${s.shab.from} ל-${s.shab.to}, לפי מנהג המקום. ` : ''}צאת השבת ${s.shab.when} ב-${s.shab.out}.</p>` : ''}
      ${rn ? `<p class="skyline shab restnote"><b>מסעי נחה ${restOf(rn)}:</b> מ${dayWord(rn.start)} ב-${HM(rn.start)} עד ${dayWord(rn.end)} ב-${HM(new Date(+rn.end + 59999))}. נסיעה שכבר התחילה לא נקטעת.</p>` : ''}
      ${INAPP ? '<p class="note"><b>מסעי נפתחה בתוך אפליקציה אחרת.</b> כדי לשמור מפות לנסיעה בלי קליטה ולהוסיף את מסעי למסך הבית, פותחים אותה בכרום או בספארי: שלוש הנקודות למעלה, ואז "פתיחה בדפדפן".</p>' : ''}${crewHome()}
      <div id="callBox">${callHome()}</div>${instCard()}
      ${(d => d ? `<div class="how" style="margin:0 0 10px"><b>הנסיעה נקטעה באמצע</b><p>${esc(d.name)}</p><div class="two"><button class="cta" data-act="navresume">ממשיכים לנסוע</button><button class="btn2" data-act="navdrop">סיימנו</button></div></div>` : '')(FRAMED ? null : navLeft())}${thCard() || tour || `<div id="homeCard">${homeCard()}</div>`}
      ${gHome()}<div class="actions four">${act('routes', line(G.line), 'מסלולים')}${act('plan', I.plan, 'תכנון')}${SRV ? act('goboard', line('<circle cx="9" cy="8" r="3.2"/><path d="M3 19c.6-3.6 3-5.4 6-5.4s5.4 1.8 6 5.4M16 5.2a3.2 3.2 0 0 1 0 5.8M17.6 14c2 .7 3.1 2.4 3.4 5"/>'), 'טיולים') : act('climbs', line(G.hill), 'מעלות')}${act('rescue', I.sos, 'חילוץ', ' sos')}</div>${histHome()}<div id="verseCard">${verseCard()}</div></div>
      <div id="homeMore" tabindex="-1"><div class="mtabs" role="tablist" aria-label="מה יש במסעי">${MT.map(t => `<button role="tab" id="mt-${t[0]}" aria-controls="mp-${t[0]}" aria-selected="${mtab === t[0]}" class="${mtab === t[0] ? 'on' : ''}" data-act="mtab" data-v="${t[0]}"><svg viewBox="0 0 24 24">${G[t[2]]}</svg><span>${t[1]}</span></button>`).join('')}</div>
      ${mpane('go')}<ul class="list">${know('routes', 'line', 'כל המסלולים', 'שלנו, ומהמפה הפתוחה') + know('climbs', 'hill', 'מעלות וצירים', 'מי עבר, ובאיזה רכב') + know('me', 'point', 'מה מתאים לי', me ? meText(me) : 'לפי הרכב, הניסיון והזמן') + know('guide', 'check', 'לפני שיוצאים', 'רשימה קצרה: מסמנים ויוצאים') + (FRAMED ? '' : know('offline', 'down', 'מפות בלי קליטה', 'מורידים בבית, ונוסעים בלי רשת'))}</ul>
      ${(h => h && !FRAMED ? `<ul class="list"><li><button class="row" data-act="gohome"><i class="ki"><svg viewBox="0 0 24 24">${G.place}</svg></i><span><b>הביתה</b><small>${esc(h.name + (h.addr ? ', ' + h.addr.town : ''))}</small></span><span class="chev">‹</span></button></li></ul>` : '')(getHome())}
      ${ourR.length ? `<details class="mmore" id="ourR"><summary>המסלולים של העמותה (${ourR.length})</summary><ul class="list">${ourR.map(x => rowHTML(entryOf(x.r), x.f)).join('')}</ul></details>` : ''}
      <details class="mmore"><summary>עוד: אזהרות, תיאום ומסלול מקובץ</summary><ul class="list">${know('alerts', 'wadi', 'אזהרות ועדכונים', 'שיטפונות, שטחי אש וכביש 10: מי הודיע ומתי') + know('coord', 'check', 'עם מי מתאמים', 'שטחי אש, שמורות ויערות: הטלפונים') + know('import', 'down', 'מסלול מקובץ', 'GPX, KML או KMZ שקיבלתם או הורדתם')}</ul></details></section>
      ${mpane('see')}<ul class="list">${know('spots', 'point', 'מקומות שצילמנו', 'תמונות וסרטונים שלנו, כל אחד במקומו') + know('stories', 'book', 'סיפורי דרך', 'שמשון, דוד והשפלה, דרך הבשמים, מים במדבר') + know('herlist', 'book', 'מקומות מהמקרא', '318 מקומות על המפה, והפסוק של כל אחד').replace('318', HER ? HER.list.filter(herShown).length : 318) + know('prayer', 'book', 'תפילת הדרך', 'שלושה נוסחים, גם בלי קליטה') + know('read', 'book', 'לקרוא לפני שיוצאים', 'לחץ אוויר, חניוני לילה, ירח מלא וברכות')}</ul>
      <div id="nearBox">${homeNearHTML()}</div>
      </section>
      ${mpane('us')}<ul class="list">${SRV ? know('news', 'point', 'מה חדש באזור שלכם', 'תמונות, דיווחים ומי עבר, ומה קרה אחריכם') + (pushCan() || pushIos() ? know('push', 'info', 'התראות לטלפון', pushSt() ? 'דלוק: ' + PNW.filter(p => pushOn(p[0])).length + ' מתוך 3' : 'קריאה באזור, מה קרה אחריכם, ו"חזרתם?"') : '') + know('near', 'wheel', 'מי נוסע לידכם', nearOn() ? 'דלוק עכשיו' : 'שלום, קפה, או להמשיך יחד. רק מי שהדליק') + know('duel', 'check', 'משחק בין רכבים', 'מי מדויק יותר, ומי ראה ראשון. בלי למהר') + know('mis', 'point', 'משימות בדרך', 'מקומות שעוד אין להם תמונה: מצלמים, וזה מופיע לכולם') + know('crewnew', 'check', 'טיול עם חברים', 'קישור אחד לכולם: תוכנית, ציוד, מפה, ומי מוכן') + know('goboard', 'line', 'טיולים קרובים', goList().length + trList().length ? plural(goList().length + trList().length, 'טיול אחד בלוח', 'טיולים בלוח') + ', של העמותה ושל משתמשים' : 'של העמותה ושל משתמשים') : ''}${know('', 'place', 'מטמון הדרך', 'משחק לכל המשפחה: 12 שבטים, 12 אבנים, דרך אחת', 'https://matmon.wayofisrael.co.il/?2027')}${know('rescues', 'wheel', 'המחלצים שלנו', (n => n ? `${n === 1 ? 'קריאה אחת פתוחה' : n + ' קריאות פתוחות'} עכשיו` : 'מי יצא, מה קרה שם, ואיך מצטרפים')(callsNow().a.filter(c => c.st !== 'done').length))}${know('', 'line', 'האתר של העמותה', 'טיולי שטח ומורשת, עם הצוות שלנו', SITE + '/' + encodeURI('טיולים-קרובים'))}</ul></section>
      ${mpane('mine')}<div class="actions">${act('report', I.rep, 'דיווח מהשטח')}${act('record', I.rec, 'הקלטת מסלול')}${act('newpt', I.pin, 'שמירת נקודה')}</div>${FRAMED ? '' : `<button class="btn2" data-act="here" style="margin:0 0 12px">איפה אני: נ"צ ושליחת המיקום</button>`}
      ${SRV ? `<ul class="list">${know('reg', 'point', regOk() ? 'ההרשמה שלי: ' + esc(REG().name) : 'הרשמה למסעי', regOk() ? (REG().goog === 1 ? 'גוגל מחובר ✓ · ' : '') + 'שם, רכב, מעבר לטלפון חדש ומחיקה' : 'חינם. מספיק שם')}</ul>` : ''}
      <h3>המסלולים שלי</h3>${myR.length ? '' : '<p class="note"><b>עוד אין כאן מסלולים משלכם.</b> "הקלטת מסלול" שומרת את הדרך שאתם נוסעים בה. "מסלול מקובץ", תחת "לנסוע", מוסיף קובץ GPX שקיבלתם.</p>'}
      ${myR.length ? `<ul class="list">${myR.map(x => rowHTML(entryOf(x.r), x.f)).join('')}</ul>` : ''}
      ${tripList().length ? `<ul class="list"><li><button class="row" data-act="triplog"><i class="ki"><svg viewBox="0 0 24 24">${G.book}</svg></i><span><b>יומן המסע</b><small>${plural(tripList().length, 'נסיעה אחת', 'נסיעות')} עם מסעי, ומה שעברתם לידו</small></span><span class="chev">‹</span></button></li></ul>` : ''}
      ${state.pts.length ? `<h3>הנקודות שלי <small>${plural(state.pts.length, 'נקודה אחת', 'נקודות')}</small></h3><ul class="list">${state.pts.slice(0, 6).map(x => `<li><button class="row" data-pt="${esc(x.id)}">${kindIcon('mine')}<span><b>${esc(x.name || 'נקודה שלי')}</b><small>${esc((x.note || '').slice(0, 60)) || new Date(x.t).toLocaleDateString('he-IL')}${x.media && x.media.length ? ' · ' + plural(x.media.length, 'קובץ אחד', 'קבצים') : ''}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>${state.pts.length > 6 ? '<button class="btn2 quiet" data-act="allpts">כל הנקודות שלי</button>' : ''}` : ''}
      ${(L => L.length ? `<ul class="list">${know('later', 'place', 'לפעם הבאה', plural(L.length, 'מקום אחד שעברתם לידו', 'מקומות שעברתם לידם'))}</ul>` : '')(later())}
      ${histMine()}
      ${keepHome()}
      <h3>הגדרות ועזרה</h3><div class="seg" role="radiogroup" aria-label="צבעי המפה">${[['auto', 'לפי השעה'], ['day', 'בהיר'], ['night', 'כהה']].map(t => `<button role="radio" aria-checked="${state.pref === t[0]}" class="${state.pref === t[0] ? 'on' : ''}" data-theme="${t[0]}">${t[1]}</button>`).join('')}</div><ul class="list">${know('settings', 'layers', 'הגדרות מפה', 'מה רואים במפה, קול ומידע') + know('legend', 'legend', 'מקרא המפה', 'מה כל קו, צבע וסימן אומרים') + know('howto', 'point', 'איך משתמשים במסעי', 'ארבע פעולות, וזה הכול') + (tour ? '' : know('start', 'check', 'מתחילים כאן', 'סדר הפעולות, מההיכרות עד היציאה'))}</ul>
      <details class="mmore"><summary>עוד: גיבוי, מקורות ועל מסעי</summary><ul class="list">${(FRAMED ? '' : know('backup', 'down', 'גיבוי לקובץ', 'המסלולים והנקודות שלי, לשמירה או לטלפון חדש')) + know('sources', 'layers', 'מידע ציבורי', 'מאיפה כל שכבה, מתי עודכנה, ואיפה בודקים') + (STANDALONE || FRAMED ? '' : know('install', 'down', 'לשמור כאפליקציה', 'סמל במסך הבית, ומפות בלי קליטה')) + know('about', 'info', 'על מסעי', 'מה יש, ומה עוד בדרך')}</ul></details>
      <div class="stats sky">${s.tiles.map(t => `<div class="stat"><div class="num">${t[0]}</div><span>${t[1]}</span></div>`).join('')}</div>
      <p class="skyline">${s.moon}. השעות לפי האזור שבמרכז המפה.</p>
      <input type="file" id="gpxFile" accept=".gpx,.kml,.kmz,.xml,application/gpx+xml,application/vnd.google-earth.kml+xml,application/vnd.google-earth.kmz,text/xml" hidden></section>
      ${SRV ? '<button class="btn2 quiet" data-act="tellus">מה כדאי לשפר? לכתוב או להקליט לנו</button>' : ''}</div>`;
    if (!state.nav) snap(stay ? 'full' : 'half'); if (stay) view.scrollTop = y0;
    if (booted) nearAuto();
  }
  function profileSVG(r) {
    const pr = r.prof.filter(p => p[1] != null); if (pr.length < 3) return '';
    const W = 300, H = 70, max = pr[pr.length - 1][0] || 1, lo = Math.min(...pr.map(p => p[1])), hi = Math.max(...pr.map(p => p[1])), span = (hi - lo) || 1;
    const pts = pr.map(p => [(p[0] / max * W).toFixed(1), (H - 4 - (p[1] - lo) / span * (H - 10)).toFixed(1)]);
    const line = 'M' + pts.map(p => p.join(',')).join('L');
    const P = MASEI_PAL[state.theme], strip = !r.gr ? '' : r.gr.runs.filter(x => x[2] >= 3).map(x => `<rect x="${(x[0] / 1000 / max * W).toFixed(1)}" y="${H - 4}" width="${Math.max(1.5, (x[1] - x[0]) / 1000 / max * W).toFixed(1)}" height="4" fill="${P['g' + x[2]]}"/>`).join('');
    return `<svg class="profile" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="פרופיל גובה לאורך המסלול"><path class="a" d="${line}L${W},${H}L0,${H}Z"/><path class="l" d="${line}"/>${strip}</svg>
      <div class="profends"><span>התחלה</span><span>סוף</span></div><p id="profOut">גוררים אצבע, ורואים את הנקודה על המפה.</p>`;
  }
  function statHTML(r) {                             // the numbers and the profile of a route: drawn again when heights arrive
    if (r.dest && r.asc == null) return `<div class="kmline"><b>${fmtKm(r.km)} ק"מ</b><span>${r.eta ? 'כ-' + (r.eta < 3570 ? Math.max(1, Math.round(r.eta / 60)) + ' דקות' : durHM(r.eta / 3600) + ' שעות') + ', הערכה בלי פקקים' : ''}</span></div>`;
    if (r.cat && r.asc == null) return `<div class="kmline"><b>${fmtKm(r.km)} ק"מ</b><span>מהכניסה עד היציאה</span>${FRAMED ? '' : '<button class="mini" data-act="wxget">גבהים ותחזית</button>'}</div>`;
    return `<div class="stats"><div class="stat"><div class="num">${fmtKm(r.km)}</div><span>ק"מ</span></div><div class="stat"><div class="num">${r.asc ?? '–'}</div><span>מ' עלייה</span></div>
      <div class="stat"><div class="num">${r.desc ?? '–'}</div><span>מ' ירידה</span></div>${r.fords > 0 ? `<div class="stat"><div class="num">${r.fords}</div><span>חציות נחל</span></div>` : `<div class="stat"><div class="num">${r.emax ?? '–'}</div><span>גובה מרבי</span></div>`}</div>
      ${profileSVG(r)}${r.dem ? '<p class="sub dem">הגבהים לפי מודל גובה פתוח של 90 מטר (Copernicus, דרך Open-Meteo). מקורבים, ולא מדידה בשטח.</p>' : ''}`;
  }
  const tri = p => `<svg viewBox="0 0 24 24" aria-hidden="true">${p}</svg>`;
  function openRoute(id, still) {
    const r = state.routes.find(x => x.id === id); if (!r) return;
    const same = !!still && state.sel === id && !!document.getElementById('statBox'), keepY = same ? view.scrollTop : 0;   // the same route drawn again: the screen stays where the driver was reading
    cur = () => openRoute(id, true); droveSet(null);
    setSel(id); if (pmark) { pmark.remove(); pmark = null; }
    if (!CAR && !r.cat && r.cat !== 'trail') LS.set('masei.last', r.dest ? { t: Date.now(), to: r.dest } : { t: Date.now(), id: r.id });      // what the car offers first
    if (!still) histRoute(r);
    if (!still) map.fitBounds(r.bbox, { padding: r.cat && !wide() ? Object.assign(pad(), { left: 92, right: 48, top: 124 }) : pad(), duration: 900, maxZoom: 14 });      // the words at the two ends stay clear of the buttons
    const s = r.flat[0], cut = r.mine ? -1 : r.name.indexOf(': '), nm = cut > 2 ? [r.name.slice(0, cut), r.name.slice(cut + 2)] : [r.name, ''];
    view.innerHTML = `<button class="back" data-act="${r.cat && r.from ? r.from : 'home'}">› ${r.cat && r.from === 'results' ? 'חזרה לתוצאות' : r.cat && /^(climbs|spots)$/.test(r.from) ? 'חזרה לרשימה' : 'כל המסלולים'}</button>${r.cat === 'trail' || FRAMED ? '' : '<button class="gopill" data-act="gonow">יוצאים לדרך</button>'}<h2>${esc(nm[0])}</h2>${nm[1] ? `<p class="sub rsub">${esc(nm[1])}</p>` : ''}
      <div class="chips"><span class="chip${r.cat === 'trail' ? ' warn' : ''}">${r.turned ? 'בכיוון ההפוך' : r.bike ? 'שביל אופניים: לא לרכב' : r.cat === 'trail' ? 'שביל הליכה: לא לרכב' : r.cat === 'scenic' ? 'דרך נוף, מהמפה הפתוחה' : r.cat === 'tour' ? 'מסלול שבנינו, מהמפה הפתוחה' : r.paved ? 'דרך סלולה, מהמפה הפתוחה' : r.cat === 'road' ? 'דרך עפר, מהמפה הפתוחה' : r.simp ? 'התקבל בקישור, קו מפושט' : r.mineKind === 'plan' ? (r.linked ? 'התקבל בקישור' : r.dest ? 'מסלול ליעד' : 'תכנון שלי') + (r.planKind === 2 ? ', לאורך דרכים שבמפה' : r.planKind === 3 ? ', חלקו בקו ישר' : ', בקווים ישרים') : r.rec ? 'הקלטה שלי' : r.fromMap ? 'דרך מהמפה הפתוחה' : r.imported ? 'יובא מקובץ' : r.planned ? 'מסלול מתוכנן, לא הקלטה' : 'הקלטה של נסיעה'}</span><span class="chip">לא נבדק</span>${r.cat && r.cat !== 'trail' && r.gr && r.gr.max ? `<span class="chip">עד דירוג ${r.gr.max} במפה</span>` : ''}${r.near ? `<span class="chip">${nearTxt(r.near)}</span>` : ''}</div>
      ${r.simp ? `<p class="note">הקו שבקישור מפושט: עד ${r.simp} מ' מההקלטה שנשלחה, ובלי גבהים. לקו המלא מבקשים ממי ששלח את קובץ ה-GPX.</p>` : ''}
      ${r.linked && IOS && !STANDALONE && !FRAMED ? '<p class="note warnbox">המסלול נשמר בספארי, ולא במסעי שבמסך הבית. כדי שיהיה שם: מעתיקים את הקישור, פותחים את מסעי ממסך הבית, ובתחתית "כל המסלולים" מדביקים אותו.</p>' : ''}
      <div id="statBox">${statHTML(r)}</div>
      ${r.cat ? endsHTML(r) : ''}
      ${r.zones && r.zones.mil >= 0.3 ? `<p class="milbox">${I.rep}<span><b>${fmtKm(r.zones.mil)} ק"מ מהמסלול בשטח צבאי,</b> לפי המפה. <button class="lnk" data-act="coord">עם מי מתאמים</button></span></p>` : ''}
      <div id="mudBox">${FRAMED ? '' : mudHTML(r)}</div><div id="rWarn">${r.temp ? '' : warnLine()}</div><div id="rKnown">${roadKnown(r.name)}</div>${tourNote(r)}<div id="spotBox">${spotHTML({ r })}</div><div id="passBox">${passHTML({ r })}</div>${fitHTML(fit(entryOf(r), state.me))}
      ${r.cat === 'trail' ? (FRAMED ? '' : `<button class="cta" data-act="go">${r.bike ? 'ניווט לאורך השביל' : 'הליכה לאורך השביל'}</button>`) : FRAMED ? '<button class="cta" data-act="demo">נסיעת הדגמה במסלול</button>' : '<button class="cta" data-act="go">יוצאים לדרך</button>'}
      <div id="whoBox">${grpCard(r)}</div>
      <div id="tourBox">${PH && ST && HER ? tourBtn(r) : ''}</div>
      ${FRAMED || r.cat === 'trail' || r.temp ? '' : `<div class="three"><button class="btn2" data-act="readymap">${tri('<path d="M12 4v11M8 11.500l4 4 4-4M5 20h14"/>')}הורדה</button><button class="btn2" data-act="edit">${tri('<path d="M4 20l1-4L16 5l3 3L8 19z"/>')}עריכה</button>${r.cat ? `<button class="btn2" data-act="catkeep">${tri(G.check)}שמירה</button>` : `<button class="btn2" data-act="tostops">${tri(G.point)}עצירות</button>`}</div>`}
      ${drivesHere(r)}${stopsHTML(r)}<details class="mmore rmore"${LS.get('masei.rmore', 0) ? ' open' : ''}><summary>עוד על המסלול: שיתוף, תחזית, מקומות ומידע</summary><div class="two" style="margin-top:8px">${r.dest ? `<a class="btn2" target="_blank" rel="noopener" href="${esc(wazeTo(r.dest.p, r.dest.q))}">ליעד ב-Waze</a>` : `<a class="btn2" target="_blank" rel="noopener" href="https://waze.com/ul?ll=${s[1].toFixed(5)}%2C${s[0].toFixed(5)}&navigate=yes">${r.cat ? 'לכניסה ב-Waze' : 'להתחלה ב-Waze'}</a>`}${FRAMED || r.cat === 'trail' ? '<button class="btn2" data-act="guide">לפני שיוצאים</button>' : '<button class="btn2" data-act="demo">נסיעת הדגמה</button>'}</div>
      ${splitHTML(r)}
      ${(() => { const b = [FRAMED || r.cat === 'trail' ? '' : '<button class="btn2" data-act="guide">לפני שיוצאים</button>', '<button class="btn2" data-act="sipur">סיפור הדרך</button>', FRAMED ? '' : '<button class="btn2" data-act="prayer">תפילת הדרך</button>', r.mine ? '<button class="btn2" data-act="gpx">שיתוף כקובץ GPX</button>' : '', !FRAMED ? '<button class="btn2" data-act="rlink">שליחת קישור למסלול</button>' : '', !r.cat && r.cat !== 'trail' ? '<button class="btn2" data-act="turnround">נסיעה בכיוון ההפוך</button>' : '', !FRAMED && r.cat !== 'trail' ? '<button class="btn2" data-act="tellhome">להודיע בבית מתי חוזרים</button>' : '', r.mine && !r.temp ? '<button class="btn2" data-act="rename">שינוי השם</button>' : '', !FRAMED && r.cat && SNAP_OK ? '<button class="btn2" data-act="toentry">מסלול מכאן לכניסה</button>' : '', FRAMED && r.cat !== 'trail' && !r.temp ? '<button class="btn2" data-act="edit">עריכה וחיבור מסלולים</button>' : ''].filter(Boolean), rows = [];
        for (let i = 0; i < b.length; i += 2) rows.push(b[i + 1] ? `<div class="two" style="margin-top:8px">${b[i]}${b[i + 1]}</div>` : `<div style="margin-top:8px">${b[i]}</div>`); return rows.join(''); })()}
      ${FRAMED ? '' : `<div id="readyBox">${readyHTML(r)}</div>`}
      ${FRAMED ? '' : `<div id="wxBox">${wxHTML(r)}</div>`}
      ${SRV && !r.temp && r.cat !== 'trail' && r.cat !== 'road' && r.cat !== 'scenic' && r.cat !== 'tour' ? '<button class="btn2" data-act="crewwith">טיול עם חברים במסלול הזה</button>' : ''}
      ${repsOnRoute(r)}${rtPtsHTML(r)}${usrOnRoute(r)}
      <div id="rStory">${stOnRoute(r)}</div>${notesOfRoute(r)}${routeNotes(r)}
      <div id="herBox">${herAlongHTML(r)}</div></details>
      <p class="note">${FRAMED ? 'ניווט לפי המיקום האמיתי שלכם עובד בכתובת של מסעי עצמה. כאן אפשר לראות איך זה נראה. ' : 'בזמן הניווט המסך נשאר דולק, והחץ מראה את הפנייה הבאה. אם יורדים מהמסלול, מסעי אומרת ומראה לאן לחזור. '}${r.cat ? 'הקו נלקח מהמפה הפתוחה כמו שהוא, וייתכנו בו קטעים חסרים או שגויים. ' + (r.fill ? fmtKm(r.fill / 1000) + ' ק"מ מתוכו הושלמו לפי רשת הדרכים שבמפה. ' : '') : ''}${r.cat === 'trail' ? 'השביל לא נבדק, וההליכה באחריות ההולך.' : 'המסלול לא נבדק, והנסיעה באחריות הנהג.'}</p>
      ${!r.mine && !FRAMED ? '<button class="btn2 quiet" data-act="fixroute" style="margin-top:8px">מצאתם טעות במסלול? הצעת תיקון</button>' : ''}
      ${r.temp ? '<div class="two" style="margin-top:8px"><button class="btn2" data-act="keeproute">שמירה במסלולים שלי</button><button class="btn2 quiet" data-act="closeto">סגירת המסלול</button></div>' : r.mine ? '<button class="btn2 quiet" data-act="del">מחיקת המסלול מהמכשיר</button>' : ''}`;
    warnGet();
    if (!ST) ensureSt().then(() => { const a = $('#rKnown'), b = $('#rStory'); if (a && b && state.sel === r.id) { a.innerHTML = roadKnown(r.name); b.innerHTML = stOnRoute(r); } });
    did('route'); bindProfile(r); readyAsk(r); if (!(PH && ST && HER)) tourFill(r);
    if (same) view.scrollTop = keepY; else { snap('half'); view.scrollTop = 0; }
    wxAuto(r); if (!RS && !FRAMED) ensureRs().then(() => mudPaint(r));
    if (!HER) ensureHer().then(() => { const b = $('#herBox'); if (b && state.sel === id && !b.innerHTML) b.innerHTML = herAlongHTML(r); });
  }
  // ---------- who is in the car (0.26): one touch on the route's own screen, never a question that stands between the driver and the road. Kept on this phone, and from it comes what each one gets ----------
  const WHO = [['a', 'לבד'], ['p', 'בן או בת זוג'], ['k', 'ילדים'], ['g', 'כמה רכבים']], MASA_URL = 'https://matmon.wayofisrael.co.il/masa/';
  const who = () => { const v = LS.get('masei.who', []); return Array.isArray(v) ? v.filter(x => WHO.some(w => w[0] === x)) : []; };
  function masaPack(r) {                             // the way itself, thinned to what a game needs: up to 160 points, about ten metres exact
    let L = r.flat; for (let tol = 20; L.length > 160 && tol < 3000; tol *= 1.6) L = thinLine(r.flat, tol);
    const out = [1], put = v => { while (v > 127) { out.push(v % 128 + 128); v = Math.floor(v / 128); } out.push(v); }, zz = v => put(v < 0 ? -2 * v - 1 : 2 * v); put(L.length);
    let px = 0, py = 0; for (const q of L) { const x = Math.round(q[0] * 1e4), y = Math.round(q[1] * 1e4); zz(x - px); zz(y - py); px = x; py = y; }
    const nb = Array.from(new TextEncoder().encode(String(r.name || '').slice(0, 60))).slice(0, 240); put(nb.length); for (const b of nb) out.push(b);
    return btoa(String.fromCharCode(...out)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  const masaRoom = r => { const o = LS.obj('masei.room'); if (o.rid === r.id && /^[0-9a-f]{12}$/.test(o.id) && Date.now() - (+o.t || 0) < 12 * 36e5) return o.id; const id = Array.from(crypto.getRandomValues(new Uint8Array(6)), x => x.toString(16).padStart(2, '0')).join(''); LS.set('masei.room', { rid: r.id, id, t: Date.now() }); return id; };      // one random mark for the car and the home of this drive: hearts pass between them
  const masaUrl = (r, live) => MASA_URL + '#r=' + masaPack(r) + '&h=' + masaRoom(r) + (live ? '&v=' + live + '&b=1' : '');
  const liveOn = () => { const l = LS.get('masei.live', null); return l && typeof l === 'object' && /^[0-9a-f]{12}$/.test(l.id) && Date.now() - (+l.t || 0) < 6 * 3600e3 ? l : null; };
  function whoHTML(r) {
    if (FRAMED || r.cat === 'trail') return '';
    const w = who(), l = liveOn(), b = (a, t) => `<button class="btn2" data-act="${a}">${t}</button>`;
    return `<h3 id="whoH">מי ברכב?</h3><div class="opts who" role="group" aria-labelledby="whoH">${WHO.map(x => `<button class="opt${w.includes(x[0]) ? ' on' : ''}" aria-pressed="${w.includes(x[0])}" data-act="who" data-v="${x[0]}">${x[1]}</button>`).join('')}</div>
      ${w.length ? `<div class="whoact">${w.includes('k') ? b('masa', 'המסע שלנו: לשלוח לילדים את המשחק') : ''}${!w.includes('a') && SRV ? b('duel', 'משחק ומשימות למי שלא נוהג') : ''}${w.includes('p') ? b('rlink', 'לשלוח את המסלול למי שמנווט') : ''}${w.includes('g') && SRV && !r.temp && r.cat !== 'road' && r.cat !== 'scenic' && r.cat !== 'tour' ? b('crewwith', 'קישור אחד לכל הרכבים') : ''}${w.includes('a') ? b('tellhome', 'להודיע בבית לאן, ועד מתי') : ''}${SRV ? b('live', l ? 'הבית רואה איפה אתם. לשינוי' : 'שהבית יראה איפה אנחנו') : ''}</div>` : ''}`;
  }
  const whoPaint = () => { const b = $('#whoBox'), r = selRoute(); if (b && r) b.innerHTML = grpCard(r); };
  function whoSet(v) { let w = who(); w = w.includes(v) ? w.filter(x => x !== v) : v === 'a' ? ['a'] : w.filter(x => x !== 'a').concat(v); LS.set('masei.who', w); if (w[0] === 'a') resc.people = 1; whoPaint(); }
  function masaSend(live) {
    const r = selRoute(); if (!r) return;
    sendText('המסע שלנו', live ? `אנחנו יוצאים לדרך: ${r.name}, ${fmtKm(r.km)} ק"מ.\nכאן רואים את המסלול ובערך איפה אנחנו, וגם משחקים לאורך הדרך:\n${masaUrl(r, live)}\n\nהמיקום מתעדכן כשיש לנו קליטה. אין עדכון? כנראה אין שם קליטה.` : `המסע שלנו: ${r.name}.\nפותחים בטלפון של הנוסעים לפני שיוצאים. המפה נחשפת כשנוסעים, ובכל תחנה מחכה משהו לכולם:\n${masaUrl(r)}\n\nהמסך אצל הנוסעים, לא אצל הנהג. משחק להנאה בלבד.`);
  }
  // ---------- who is near me on the trail (0.28): two drivers who both turned it on, each for his own drive. Ready words only. Before both agreed: about where, and which car. After: the exact place and the name.
  const HAIL = [['שלום מהרכב שלידכם', 'רק שלום', 'אומר שלום'], ['עוצרים לקפה או תה. באים?', 'קפה או תה יחד', 'מזמין לעצור לקפה או תה'], ['ממשיכים יחד עד סוף המסלול?', 'להמשיך יחד', 'מציע להמשיך יחד'], ['צריכים משהו? אנחנו קרובים', 'צריכים משהו?', 'שואל אם אתם צריכים משהו'], ['משחק בדרך, בלי למהר. באים?', 'משחק בדרך', 'מזמין למשחק בדרך']], NEARV = { 3: '4X4', 4: '4X4 עם הילוך כוח', 5: '4X4 מוגבה' };
  const HAND = '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="s" d="M7 12.500V6.800a1.300 1.300 0 0 1 2.600 0V11M9.600 11V5a1.300 1.300 0 0 1 2.600 0v6M12.200 11V5.800a1.300 1.300 0 0 1 2.600 0V12M14.800 12V8.300a1.300 1.300 0 0 1 2.600 0V14.500c0 4-2.300 6.500-5.600 6.500-2.600 0-4-1.200-5.300-3.400L4.300 14a1.300 1.300 0 0 1 2.200-1.400l1.300 1.700"/></svg>';
  let nrL = [], nrAt = 0, nrOk = 0, nrBusy = false, nrMk = new Map(), nrSaid = new Set(), nrT = 0;
  const nearOn = () => { const n = LS.get('masei.near', null); return n && typeof n === 'object' && /^[0-9a-f]{12}$/.test(n.id) && Date.now() < +n.end ? n : null; };
  const nearWho = x => x.n ? esc(x.n) : 'רכב ' + (NEARV[x.v] || 'שטח'), nearDist = x => state.pos ? (d => x.n != null ? fmtD(d) : d < .4 ? 'ממש לידכם' : 'בערך ' + fmtD(Math.max(.3, Math.round(d * 5) / 5)))(hav(state.pos, x.p) / 1000) : '';
  function nearView() {
    if (!SRV) return home(); cur = nearView; const n = nearOn() || btOn(), P = '<h2>מי נוסע לידכם</h2>';
    if (!n) {
      view.innerHTML = backTo() + P + `<p class="sub">עוד רכב באותה פינה במדבר? אפשר להגיד שלום, לעצור יחד לקפה, או להמשיך יחד.</p>
        <ul class="facts ok"><li>רואים רק את מי שהדליק גם הוא. מי שלא הדליק לא רואה ולא נראה.</li><li>לפני ששניכם אמרתם כן: בערך איפה הרכב ואיזה רכב. בלי שם.</li><li>אחרי ששניכם אמרתם כן: השם והמקום המדויק, לשעתיים.</li><li>חמש הזמנות מוכנות. אין הודעות חופשיות ואין טלפון.</li></ul>
        <button class="cta" data-act="nearon"${nrBusy ? ' disabled' : ''}>${nrBusy ? 'מדליק…' : 'אני בן 18 ומעלה, ומסכים. להדליק'}</button>
        <p class="note">נדלק לשלוש שעות, בכל נסיעה מחדש, ואפשר לכבות בכל רגע. המיקום נשלח לשרת העמותה, ושם נשמר רק האחרון. עד 12 ק"מ, כשיש קליטה בשני הרכבים. ${BT ? 'בלי קליטה, החיבור ישיר בין הטלפונים ב-Bluetooth: רק כשהרכבים קרובים, בערך בטווח ראייה, ורק מול אפליקציית אנדרואיד.' : 'בלי קליטה זה עובד רק באפליקציית האנדרואיד שלנו, ב-Bluetooth, כשהרכבים קרובים.'} לא פועל בשבת ובחג. העמותה לא מכירה את הנוסעים ולא בודקת אותם. נפגשים במקום פתוח, ולא חייבים לענות. ט.ל.ח.</p>`;
    } else {
      const L = nrL, stale = Date.now() - nrOk > 90000, row = x => `<li class="nrow" data-nr="${x.id}"><p><b>${nearWho(x)}</b><small>${nearDist(x)}${Date.now() / 1000 - x.t > 180 ? ' · לפני ' + Math.round((Date.now() / 1000 - x.t) / 60) + ' דק\'' : ''}</small></p>
        ${x.ok != null ? `<p class="nyes">שניכם אמרתם כן: ${HAIL[x.ok][1]}</p>${x.ok === 4 ? `<button class="cta" data-act="nearduel" data-v="${x.id}">לפתוח את המשחק</button>` : ''}<div class="two"><button class="cta" data-act="neargo" data-v="${x.id}">דרך אליהם</button><button class="btn2" data-act="nearsee" data-v="${x.id}">על המפה</button></div>` : x.inv != null ? `<p class="nask">"${HAIL[x.inv][0]}"</p><div class="two"><button class="cta" data-act="nearyes" data-v="${x.id}">כן, בשמחה</button><button class="btn2" data-act="nearno" data-v="${x.id}">תודה, לא הפעם</button></div>` : x.no ? '<p class="nwait">ענו: תודה, לא הפעם. נסיעה טובה.</p>' : x.sent != null ? `<p class="nwait">שלחתם: "${HAIL[x.sent][0]}". מחכים לתשובה.</p>` : `<div class="nhail">${HAIL.map((h, i) => `<button class="btn2" data-act="nearhail" data-v="${x.id}" data-k="${i}">${h[1]}</button>`).join('')}</div>`}
        <button class="lnk" data-act="nearhide" data-v="${x.id}">להסתיר זה מזה</button></li>`;
      view.innerHTML = backTo() + P + `<div class="livebar"><span>אתם נראים למי שהדליק, עד ${HM(new Date(+n.end))}</span><button data-act="nearoff">לכבות</button></div>${btHTML()}${stale && nrOk ? '<p class="note">אין קליטה כרגע, ומה שכאן הוא מהפעם האחרונה.</p>' : ''}${L.length ? `<ul class="nlist">${L.map(row).join('')}</ul>` : btRows().length ? '' : `<p class="sub">${nrOk || !nearOn() ? 'עוד אין לידכם מישהו שהדליק. כשיהיה, מסעי תגיד לכם.' : 'מחפש…'}</p><button class="btn2" data-act="nearinv">לספר לחברים שזה קיים</button>`}<p class="note">הנהג נוהג. עונה מי שיושב לידו, או כשעוצרים.</p>`;
    }
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function nearDraw() { if (cur === nearView) { const y = view.scrollTop; nearView(); view.scrollTop = y; } const b = $('#navNear'); if (b) { const k = (nearOn() ? nrL.length : 0) + btRows().length; b.classList.toggle('on', !!(nearOn() || btOn())); b.dataset.n = k || ''; }
    const keep = new Set(nearOn() ? nrL.map(x => x.id) : []); for (const [k, m] of nrMk) if (!keep.has(k)) { m.remove(); nrMk.delete(k); }
    if (nearOn()) for (const x of nrL) { let m = nrMk.get(x.id); if (!m) { const d = document.createElement('button'); d.innerHTML = HAND; d.addEventListener('click', e => { e.stopPropagation(); nearView(); }); m = mark(d, x.p, 'רכב לידכם', {}); d.setAttribute('role', 'button'); nrMk.set(x.id, m); } m.setLngLat(x.p); const e = m.getElement(); e.classList.add('nrcar'); e.classList.toggle('yes', x.ok != null); e.classList.toggle('ask', x.inv != null); } }
  function nearSet(j) {
    nrOk = Date.now(); nrL = Array.isArray(j.l) ? j.l.filter(x => x && /^[0-9a-f]{12}$/.test(x.id) && okP(x.p) && [x.ok, x.inv, x.sent].every(k => k == null || HAIL[k])).slice(0, 20).map(x => ({ id: x.id, v: String(x.v || ''), p: x.p.map(Number), t: +x.t, n: typeof x.n === 'string' ? x.n.slice(0, 30) : undefined, ok: x.ok, inv: x.inv, sent: x.sent, no: x.no ? 1 : 0 })) : [];
    for (const x of nrL) { const k = x.id + (x.ok != null ? ':ok' : x.inv != null ? ':inv' : ':new'); if (nrSaid.has(k)) continue; nrSaid.add(k); if (nrSaid.has(x.id + ':ok') && x.ok == null) continue;
      const w = x.ok != null ? (x.n || 'הרכב שלידכם') + ' אמר כן.' : x.inv != null ? `רכב לידכם ${HAIL[x.inv][2]}.` : 'יש לידכם רכב שהדליק גם הוא.'; if (cur !== nearView) stripSet({ t: 'near', w, act: x.ok != null || x.inv != null }, 20000); if (cur !== nearView && !state.nav) toast(w, 5000); buzz(x.inv != null || x.ok != null ? [60, 60, 60] : 40); if (x.inv != null || x.ok != null) sayAfter(w + (x.inv != null ? ' עונים כשעוצרים.' : ''), 3); }
    nearDraw();
  }
  async function nearCall(b) { const n = nearOn(); return srvCall('/near', Object.assign(n ? { id: n.id, tok: n.tok } : {}, b)); }
  function nearErr(e) { if (e.code === 404 || e.code === 403 || e.code === 401) { LS.set('masei.near', null); nrL = []; nearDraw(); toast(e.code === 401 ? 'ההרשמה לא נמצאה בשרת. נרשמים שוב.' : e.code === 403 ? 'האפשרות הזאת סגורה אצלכם.' : 'זה נכבה. אפשר להדליק שוב.', 4600); return true; } return false; }
  const nrP = () => state.pos.map(c => +(+c).toFixed(5));
  function nearStart() {
    if (nrBusy) return; if (REST.on) return toast('בשבת ובחג זה לא פועל.'); if (!regOk()) return regOpen(nearView); if (BT) btStart(); if (navigator.onLine === false) { if (!BT) toast('צריך קליטה כדי להדליק.'); return; }
    startWatch(async () => {
      if (nrBusy) return; nrBusy = true; nearDraw();
      try { const j = await srvCall('/near', { ok: true, p: nrP(), veh: (REG() || {}).veh || (state.me ? String(state.me.veh) : '') || '' }); LS.set('masei.near', { id: j.id, tok: j.tok, end: j.end * 1000 }); nrSaid = new Set(); nrBusy = false; nrAt = Date.now(); nearSet(j); nearLoop(); }
      catch (e) { nrBusy = false; nearDraw(); toast(e.code === 401 ? 'ההרשמה לא נמצאה בשרת. נרשמים שוב.' : e.code === 403 ? 'האפשרות הזאת סגורה אצלכם.' : btOn() ? 'אין קליטה. מחפש ב-Bluetooth, רק מי שקרוב.' : 'לא הצלחנו להדליק עכשיו. צריך קליטה.', 4600); if (e.code === 403) btStop(); }
    }, true);
  }
  async function nearTick(now) {                     // the last place, and who is around: every half a minute, and every ten seconds when somebody is close or waits for a word
    const n = nearOn(); if (!n) { if (LS.get('masei.near', null)) { LS.set('masei.near', null); nrL = []; nearDraw(); toast('עברו שלוש שעות, וכבר לא רואים אתכם.', 4600); } return; }
    if (REST.on) return void nearStop(true); const hot = nrL.some(x => x.inv != null || x.sent != null && !x.no || x.ok != null || state.pos && hav(state.pos, x.p) < 1500);
    if (nrBusy || !state.pos || document.visibilityState !== 'visible' || navigator.onLine === false || !now && Date.now() - nrAt < (hot ? 10000 : 30000)) return; if (Date.now() - (state.fixT || 0) > 180000) return void startWatch(null);
    nrBusy = true; nrAt = Date.now(); try { const j = await nearCall({ p: nrP() }); nrBusy = false; if (nearOn()) nearSet(j); } catch (e) { nrBusy = false; if (!nearErr(e) && cur === nearView) nearDraw(); }
  }
  function nearLoop() { if (!nrT) nrT = setInterval(() => { if (!LS.get('masei.near', null)) { clearInterval(nrT); nrT = 0; return; } nearTick(); }, 5000); }
  async function nearAct(id, b, ok) { if (!nearOn()) return nearView(); try { await nearCall(Object.assign({ to: id }, b)); if (ok) toast(ok, 3600); } catch (e) { toast(e.code === 404 ? 'הרכב הזה כבר לא לידכם.' : 'לא נשלח. צריך קליטה.', 3600); } nrAt = 0; nearTick(true); }
  async function nearStop(quiet) { const n = nearOn(); LS.set('masei.near', null); nrL = []; btStop(); nearDraw(); if (!quiet) toast('נכבה. כבר לא רואים אתכם.', 3600); if (n) try { await srvCall('/near', { id: n.id, tok: n.tok, del: 1 }); } catch (e) { /* silent for ten minutes, and the others do not see it any more */ } }
  if (LS.get('masei.near', null)) setTimeout(() => { nearLoop(); if (nearOn()) startWatch(null); }, 4000);

  // ---------- the same greeting with no reception (0.29): two phones with the Android app speak straight to each other by Bluetooth. No place is sent, and a first name only with a "yes".
  const BT = !FRAMED && !CAR && window.MaseiHost && window.MaseiHost.bt === true ? window.MaseiHost : null; let btL = new Map(), btSay = null, btT = 0, btBad = '', btHid = new Set();
  const btOn = () => { const n = BT ? LS.get('masei.bt', null) : null; return n && /^[0-9a-f]{6}$/.test(n.id) && Date.now() < +n.end ? n : null; };
  const hx = a => a.map(b => (b & 255).toString(16).padStart(2, '0')).join(''), unhx = h => (String(h).match(/../g) || []).map(x => parseInt(x, 16));
  const nmOut = t => hx([...String(t).trim().split(/\s+/)[0]].map(c => { const k = c.codePointAt(0); return k >= 0x5d0 && k <= 0x5ea ? k - 0x5d0 + 0xe0 : k >= 0x20 && k < 0x7f ? k : 0; }).filter(Boolean).slice(0, 11)), nmIn = h => unhx(h).map(k => k >= 0xe0 && k <= 0xfa ? String.fromCharCode(k - 0xe0 + 0x5d0) : /[A-Za-z' -]/.test(String.fromCharCode(k)) ? String.fromCharCode(k) : '').join('').slice(0, 11);
  // eight bytes: the version and the car, my mark for this drive, whose mark it is meant for, and the word: 16+ an invitation, 32+ yes, 48 no
  function btSend() { const n = btOn(); if (!n) return; const v = +((REG() || {}).veh || (state.me ? state.me.veh : 0)) || 0, w = btSay; BT.post({ t: 'bt', on: true, d: hx([16 + (v & 15)]) + n.id + (w ? w.to : '000000') + hx([w ? w.k : 0]), n: w && w.k >= 32 && w.k < 48 ? nmOut((REG() || {}).name || '') : '' }); }
  function btStart() { if (!BT || btOn()) return; const a = new Uint8Array(3); crypto.getRandomValues(a); btL = new Map(); btSay = null; btBad = ''; btHid = new Set(); LS.set('masei.bt', { id: hx([...a]), end: Date.now() + 3 * 36e5 }); btSend(); btLoop(); nearDraw(); }
  function btStop() { if (!BT || !LS.get('masei.bt', null)) return; LS.set('masei.bt', null); btL.clear(); btSay = null; BT.post({ t: 'bt', on: false }); }
  function btLoop() { if (!btT) btT = setInterval(() => { if (!LS.get('masei.bt', null)) { clearInterval(btT); btT = 0; return; } if (!btOn() || REST.on) { btStop(); nearDraw(); return; } const k = btL.size; for (const [i, x] of btL) if (Date.now() - x.t > (x.ok != null ? 600000 : 90000)) btL.delete(i); if (btL.size !== k) nearDraw(); }, 5000); }
  function btGot(m) {
    if (m.s) { btBad = m.s === 'on' ? '' : m.s; if (m.s !== 'on' && cur !== nearView) toast(btWhy(), 5000); nearDraw(); return; }
    const me = btOn(), d = unhx(m.d); if (!me || REST.on || d.length !== 8 || d.some(x => x !== x) || d[0] >> 4 !== 1) return; const id = hx(d.slice(1, 4)), to = hx(d.slice(4, 7)), k = d[7]; if (id === me.id || id === '000000' || btHid.has(id)) return;
    let x = btL.get(id); const nu = !x; if (nu) { if (btL.size >= 20) return; x = { id, v: String(d[0] & 15) }; btL.set(id, x); } const was = JSON.stringify([x.inv, x.ok, x.no, x.n]); x.t = Date.now(); x.r = +m.r || -99;
    if (to === me.id) { const q = k & 15, w = k >> 4;
      if (w === 1 && HAIL[q] && x.ok == null && x.said !== q) x.inv = q;
      if (w === 2 && HAIL[q] && (x.sent === q || x.ok === q)) { if (x.ok == null) { x.ok = q; x.sent = x.inv = null; btSay = { to: id, k: 32 + q }; btSend(); } x.n = nmIn(m.n || '') || x.n || 'הרכב שלידכם'; }
      if (w === 3 && x.sent != null) { x.no = 1; x.sent = null; } }
    if (nu || was !== JSON.stringify([x.inv, x.ok, x.no, x.n])) { const w = x.ok != null ? (x.n || 'הרכב שלידכם') + ' אמר כן.' : x.inv != null ? `רכב לידכם ${HAIL[x.inv][2]}.` : x.no ? '' : 'יש ממש לידכם רכב שהדליק גם הוא.'; if (w && !(x.last === w)) { x.last = w; if (cur !== nearView) { stripSet({ t: 'near', w, act: x.ok != null || x.inv != null }, 20000); if (!state.nav) toast(w, 5000); } buzz(40); if (x.inv != null || x.ok != null) sayAfter(w + (x.inv != null ? ' עונים כשעוצרים.' : ''), 3); } nearDraw(); }
  }
  const btWhy = () => btBad === 'off' ? 'ה-Bluetooth בטלפון כבוי. מדליקים אותו כדי להתחבר בלי קליטה.' : btBad === 'denied' ? 'בלי הרשאה למכשירים בקרבת מקום אין חיבור בלי קליטה.' : 'הטלפון הזה לא תומך בחיבור בלי קליטה.';
  // a car that the server shows too, right here and of the same kind, is not shown twice
  const btRows = () => btOn() ? [...btL.values()].filter(x => x.ok != null || x.inv != null || x.sent != null || x.no || !(Date.now() - nrOk < 90000 && nrL.some(y => y.v === x.v && state.pos && hav(state.pos, y.p) < 700))) : [];
  function btHTML() {
    if (!btOn()) return ''; const L = btRows(), row = x => `<li class="nrow" data-bt="${x.id}"><p><b>${x.ok != null ? esc(x.n || 'הרכב שלידכם') : 'רכב ' + (NEARV[x.v] || 'שטח')}</b><small>${x.r > -72 ? 'ממש לידכם' : 'קרוב, בטווח Bluetooth'}</small></p>
      ${x.ok != null ? `<p class="nyes">שניכם אמרתם כן: ${HAIL[x.ok][1]}</p>${x.ok === 4 ? `<button class="cta" data-act="nearduel" data-v="${x.id}">לפתוח את המשחק</button>` : ''}` : x.inv != null ? `<p class="nask">"${HAIL[x.inv][0]}"</p><div class="two"><button class="cta" data-act="btyes" data-v="${x.id}">כן, בשמחה</button><button class="btn2" data-act="btno" data-v="${x.id}">תודה, לא הפעם</button></div>` : x.no ? '<p class="nwait">ענו: תודה, לא הפעם. נסיעה טובה.</p>' : x.sent != null ? `<p class="nwait">שלחתם: "${HAIL[x.sent][0]}". מחכים לתשובה.</p>` : `<div class="nhail">${HAIL.map((h, i) => `<button class="btn2" data-act="bthail" data-v="${x.id}" data-k="${i}">${h[1]}</button>`).join('')}</div>`}<button class="lnk" data-act="bthide" data-v="${x.id}">להסתיר</button></li>`;
    return btBad ? `<p class="note">${btWhy()}</p>` : L.length ? `<h3>קרובים ממש, גם בלי קליטה</h3><ul class="nlist">${L.map(row).join('')}</ul>` : '<p class="note">מחפש גם בלי קליטה, ב-Bluetooth. זה מוצא רק מי שקרוב, בערך בטווח ראייה.</p>';
  }
  function btAct(id, w) { const x = btL.get(id); if (!x || !btOn()) return nearDraw(); if (w === 'hide') { btHid.add(id); btL.delete(id); if (btSay && btSay.to === id) { btSay = null; btSend(); } return nearDraw(); }
    if (w === 'yes') { x.ok = x.inv; x.inv = null; btSay = { to: id, k: 32 + x.ok }; } else if (w === 'no') { x.said = x.inv; x.inv = null; btSay = { to: id, k: 48 }; } else { if (!HAIL[w]) return; for (const y of btL.values()) if (y !== x) y.sent = null; x.sent = +w; btSay = { to: id, k: 16 + +w }; } btSend(); nearDraw(); }
  if (BT) { BT.onBt = btGot; if (btOn()) setTimeout(() => { btSend(); btLoop(); }, 4000); }

  // ---------- a game between cars (0.29). Never who is faster: who guessed the road better, and who saw more. The same four digits make the same game in every car, also with no reception.
  const SEE = ['עץ שיטה', 'גמל', 'יעל', 'דורס בשמיים', 'עקבות של חיה', 'מים, אפילו שלולית', 'גשר או מעביר מים', 'שלט חום של אתר', 'סימון שבילים על סלע', 'מערה', 'סלע בצורה של משהו', 'פרח', 'רכב שטח אחר', 'רוכב אופניים', 'מישהו עם תרמיל', 'אנטנה על הר', 'עדר', 'חרבה או קיר עתיק', 'אבן אדומה', 'אבן לבנה לגמרי', 'שביל חוצה נחל', 'ציפור שחורה', 'עץ שגדל לבד', 'ענן בצורה של חיה', 'גדר ישנה', 'דרך שנעלמת מאחורי הר'];
  const duelGet = () => { const d = LS.get('masei.duel', null); return d && /^\d{4}$/.test(d.c) && Date.now() - d.t < 864e5 ? d : null; }, duelSet = d => LS.set('masei.duel', d);
  function duelBoard(c) { let x = (+c + 1) * 48271 % 2147483647; const a = SEE.map((w, i) => i); for (let i = a.length - 1; i > 0; i--) { x = x * 48271 % 2147483647; const j = x % (i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a.slice(0, 9); }
  const duelCode = a => String([...a.slice().sort().join('')].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 9000, 7) + 1000), minTxt = m => m === 1 ? 'דקה אחת' : m + ' דקות';
  function duelView() {
    cur = duelView; const d = duelGet(); let h = backTo() + '<h2>משחק ומשימות בדרך</h2>'; misReady(duelView);
    if (!d) h += `<p class="sub">כמה רכבים, אותו קוד, אותו משחק. עובד גם בלי קליטה.</p><ul class="facts ok"><li><b>מי מדייק:</b> כל רכב מנחש כמה דקות עד העצירה הבאה. מנצח מי שהכי קרוב לניחוש שלו.</li><li><b>מי ראה ראשון:</b> תשעה דברים שמחפשים מהחלון. אותו לוח בכל הרכבים.</li></ul><button class="cta" data-act="duelnew">משחק חדש</button><h3>קיבלתם קוד?</h3><div class="two"><input id="duelC" class="field" inputmode="numeric" maxlength="4" placeholder="ארבע ספרות" aria-label="קוד המשחק"><button class="btn2" data-act="dueljoin">להצטרף</button></div>`;
    else { const B = duelBoard(d.c), n = Object.keys(d.s || {}).length, run = d.g0 && !d.g1, df = d.g1 ? Math.abs(Math.round((d.g1 - d.g0) / 60000) - d.g) : 0;
      h += `<div class="livebar"><span>קוד המשחק: <b class="dcode">${d.c}</b></span><button data-act="duelsend">להזמין</button></div><p class="sub">אומרים את הקוד לרכב השני, גם בקשר, והוא מקליד אותו אצלו.</p><h3>מי מדייק</h3>`;
      h += d.g1 ? `<p class="nyes">ניחשתם ${minTxt(d.g)}, ולקח ${minTxt(Math.round((d.g1 - d.g0) / 60000))}. ${df ? 'הפרש: ' + minTxt(df) + '.' : 'בול!'}</p><button class="btn2" data-act="duelagain">עוד סיבוב</button>` : run ? `<p class="nask">ניחשתם ${minTxt(d.g)}. יצאתם ב-${HM(new Date(d.g0))}. השעון רץ, ולא מראים אותו: זה כל העניין.</p><button class="cta" data-act="duelstop">הגענו לעצירה</button>` : `<p class="sub">מסכימים יחד איפה העצירה הבאה. כמה דקות ייקח לכם, בנחת?</p><div class="dstep"><button data-act="duelg" data-v="-5" aria-label="−5 דקות">−5</button><button data-act="duelg" data-v="-1" aria-label="−1 דקה">−1</button><b id="duelG">${d.g || 20}</b><button data-act="duelg" data-v="1" aria-label="+1 דקה">+1</button><button data-act="duelg" data-v="5" aria-label="+5 דקות">+5</button></div><button class="cta" data-act="duelgo">זה הניחוש שלנו. יוצאים</button>`;
      h += `<h3>מי ראה ראשון <small>${n} מתוך 9</small></h3><div class="dgrid">${B.map(i => `<button data-act="duelsee" data-v="${i}" aria-pressed="${!!(d.s || {})[i]}" class="${(d.s || {})[i] ? 'on' : ''}">${SEE[i]}${(d.s || {})[i] ? `<small>${HM(new Date(d.s[i]))}</small>` : ''}</button>`).join('')}</div><p class="note">רואים? לוחצים. ליד כל דבר נשמרת השעה, וככה יודעים מי ראה קודם.</p><button class="cta" data-act="duelres">לשלוח את התוצאה שלנו</button><button class="btn2 quiet" data-act="duelend">לסיים את המשחק</button>`; }
    view.innerHTML = h + '<p class="note"><b>זה לא מרוץ.</b> מי שמיהר מפסיד בניחוש. הנהג נוהג, ומשחק מי שיושב לידו. להנאה בלבד.</p>' + misTop(); snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function duelOpen(c) { if (!/^[1-9]\d{3}$/.test(c)) return toast('הקוד הוא ארבע ספרות.'); const o = duelGet(); if (!o || o.c !== c) duelSet({ c, t: Date.now(), g: 20, s: {} }); duelView(); }
  function duelAct(a, t) {
    if (a === 'duelnew' || a === 'dueljoin') srvCount('game'); if (a === 'duelnew') return duelOpen(String(1000 + crypto.getRandomValues(new Uint16Array(1))[0] % 9000)); if (a === 'dueljoin') return duelOpen(($('#duelC') || {}).value || '');
    const d = duelGet(), y = view.scrollTop; if (!d) return duelView(); const v = +t.dataset.v;
    if (a === 'duelg') { d.g = Math.min(240, Math.max(1, (d.g || 20) + v)); duelSet(d); const b = $('#duelG'); if (b) b.textContent = d.g; return; }
    if (a === 'duelgo') { d.g0 = Date.now(); d.g1 = 0; } if (a === 'duelstop') d.g1 = Date.now(); if (a === 'duelagain') d.g0 = d.g1 = 0; if (a === 'duelsee') { d.s = d.s || {}; if (d.s[v]) delete d.s[v]; else { d.s[v] = Date.now(); buzz(30); } } if (a === 'duelend') { LS.set('masei.duel', null); return duelView(); }
    if (a === 'duelsend') return sendText('משחק בין רכבים', `משחקים בדרך? קוד המשחק: ${d.c}\n${APP_URL}#duel=${d.c}\nלא מרוץ: מי מדייק בניחוש, ומי רואה ראשון. משחק מי שיושב ליד הנהג.`);
    if (a === 'duelres') { const L = duelBoard(d.c).filter(i => (d.s || {})[i]).sort((p, q) => d.s[p] - d.s[q]); return sendText('התוצאה שלנו', `משחק ${d.c}, הרכב של ${(REG() || {}).name || 'שלנו'}:\n${d.g1 ? `מי מדייק: ניחשנו ${minTxt(d.g)}, ולקח ${minTxt(Math.round((d.g1 - d.g0) / 60000))}.\n` : ''}מי ראה ראשון: ${L.length} מתוך 9${L.length ? '\n' + L.map(i => `${HM(new Date(d.s[i]))} ${SEE[i]}`).join('\n') : ''}${(k => k ? '\nוצילמנו למפה ' + plural(k, 'מקום אחד', 'מקומות') + '.' : '')(misToday())}\nומה אצלכם?`); }
    duelSet(d); duelView(); view.scrollTop = y;
  }

  // ---------- tasks for whoever is not driving (0.32): real places near the way that nobody has photographed yet, and climbs that nobody has told about. Out of military areas. What is sent waits for approval like everything else.
  const MISK = ['view', 'spring', 'waterfall', 'ruins', 'fort', 'cave', 'well'], misAlone = () => who()[0] === 'a';
  const misPic = p => (SP || []).some(q => okP(q.p) && hav(q.p, p) < 400) || srvData().pts.some(q => (q.med || []).length && hav(q.p, p) < 300) || state.pts.some(q => q.pub && !q.pub.off && (q.media || []).length && hav(q.p, p) < 300);
  let misL = [], misK = '', misW = 0;
  const misOk = () => !!(IDX && TER && LN);
  function misReady(back) { if (misOk() && SP || misW) return; misW = 1; Promise.all([ensureIdx(), ensureTerrain(), ensureLn(), ensureSp()]).then(() => { misW = 2; if (!misOk()) setTimeout(() => { misW = 0; }, 30000); if (cur === back) back(); }, () => { misW = 0; }); }
  function misFind(c, r) {
    if (!misOk()) return []; const mil = p => (zonesAt(p) || []).some(z => z.t === 'mil'), b = r && r.bbox, box = p => !b || p[0] > b[0][0] - .02 && p[0] < b[1][0] + .02 && p[1] > b[0][1] - .02 && p[1] < b[1][1] + .02, near = q => r ? box(q.p) && project(r, q.p).d < 1200 : q.d < 45, seen = new Set(), one = q => !seen.has(q.name) && seen.add(q.name);
    const P = nearest(MISK, c, r ? 4000 : 500).filter(q => q.name && near(q) && !misPic(q.p) && !mil(q.p) && one(q)).slice(0, 8).map(q => ({ ...q, t: 'pic' }));
    const T = nearest(['track', 'pass'], c, r ? 4000 : 1500).filter(q => /^(מעלה|ציר) /.test(q.name) && near(q)).filter(q => { const S = passSubj({ pl: { name: q.name, kind: q.kind, p: q.p } }); return S && !S.c && !passOf(S.k) && !passMine(S.k) && !mil(q.p) && one(q); }).slice(0, 3).map(q => ({ ...q, t: 'pass' }));
    return P.concat(T);
  }
  function misList() { const n = state.nav, r = n ? n.main || n.r : null, c = n && n.gps || freshPos(600000) ? state.pos || map.getCenter().toArray() : map.getCenter().toArray(), k = [c[0].toFixed(2), c[1].toFixed(2), r ? r.id : '', srvData().t, state.pts.length, misOk(), !!SP].join(); if (k !== misK) { misK = k; misL = misFind(c, r); if (!misL.length && r) misL = misFind(c, null); } return misL; }
  const misSent = () => state.pts.filter(x => x.pub && x.pub.id && !x.pub.off && !x.pub.trip).length + Object.keys(LS.obj('masei.pass')).length, misUp = () => { const ids = new Set(srvData().pts.map(x => x.id)); return state.pts.filter(x => x.pub && ids.has(x.pub.id)).length; };
  const misToday = () => { const d = new Date().setHours(0, 0, 0, 0); return state.pts.filter(x => x.pub && x.t >= d && (x.media || []).length).length; };
  const MISR = [[1, 'פותחי דרך'], [3, 'מסמני דרך'], [10, 'בוני הדרך'], [25, 'שומרי הדרך']];
  function misMe() {                                 // what this phone gave to the map. A name for it, and no prize: a prize is the nonprofit's decision
    const n = misSent(), up = misUp(); if (!n) return '<p class="note"><b>עוד לא הוספתם למפה.</b> צילום אחד מספיק כדי להתחיל.</p>'; const a = MISR.filter(x => n >= x[0]).pop(), z = MISR.find(x => n < x[0]);
    return `<div class="how mrank"><b>${a[1]}</b><p>הוספתם למפה ${plural(n, 'דבר אחד', 'דברים')}. ${up ? 'מהם מוצגים לכולם: ' + up + '. ' : ''}${z ? `עוד ${z[0] - n}, ואתם "${z[1]}".` : ''}</p>${regOk() ? '' : '<button class="btn2" data-act="reg">להירשם, כדי שזה יישאר שלכם</button>'}</div>`;
  }
  const misRow = (x, i) => `<li><button class="row" data-act="misgo" data-v="${i}">${kindIcon(x.kind)}<span><b>${esc(dn(x.name, x.kind))}</b><small>${x.t === 'pic' ? 'חסרה תמונה' : 'חסר: מי עבר, ובאיזה רכב'} · ${fmtD(x.d)}${state.nav && state.nav.gps || freshPos(600000) ? ' מכם' : ' ממרכז המפה'}</small></span><span class="chev">‹</span></button></li>`;
  const misTop = () => { if (!SRV) return ''; const L = misOk() ? misList() : null; return `<h3>משימות בדרך</h3>${!L ? '<p class="sub">מחפש מה חסר במפה לידכם…</p>' : L.length ? `<p class="sub">מקומות לידכם שעוד אין להם תמונה. מי שלא נוהג מצלם, ואחרי אישור זה מופיע לכולם.</p><ul class="list">${L.slice(0, 3).map(misRow).join('')}</ul><button class="btn2" data-act="mis">כל המשימות באזור</button>` : '<p class="sub">באזור הזה לא מצאנו משהו שחסר.</p>'}`; };
  function misView() {
    cur = misView; srvCount('task'); misReady(misView); const L = misOk() ? misList() : null, n = misSent();
    view.innerHTML = backTo() + `<h2>משימות בדרך</h2><p class="sub">מה שעוד חסר במפה, לידכם. מצלמים או מספרים, ואחרי אישור זה עוזר לכל מי שיבוא אחריכם.</p>${misMe()}${!L ? `<p class="sub">${misW === 2 ? 'הרשימה לא נטענה. מנסים שוב כשיש קליטה.' : 'מחפש מה חסר…'}</p>` : L.length ? `<ul class="list">${L.map(misRow).join('')}</ul>` : '<p class="note">באזור הזה לא מצאנו משהו שחסר. מזיזים את המפה לאזור אחר, ונכנסים שוב.</p>'}
      ${n >= 3 ? `<h3>רוצים לעשות את זה איתנו?</h3><ul class="list">${know2('goboard', 'לצאת לטיול של העמותה', 'הטיולים הקרובים')}${know2('rescues', 'להצטרף למחלצים', 'יש לכם 4X4 וזמן לעזור? ככה זה נראה')}</ul>` : ''}
      <button class="btn2" data-act="duel">משחק בין רכבים</button><p class="note"><b>הנהג נוהג.</b> מצלם מי שיושב לידו, או עוצרים במקום בטוח. נשארים על הדרך, לא נכנסים לשטח סגור ולא מטפסים בשביל תמונה.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function misGo(i) { const x = misL[i]; if (!x) return misView(); if (state.nav || state.rec) return toast(x.t === 'pic' ? `${x.name}: כשמגיעים, מי שלא נוהג לוחץ על המצלמה. השם יירשם לבד.` : `${x.name}: מספרים "עברתי כאן" בסוף הנסיעה.`, 6000); openPlace({ name: x.name, kind: x.kind, p: x.p, from: 'mis' }); }
  const misCard = pl => { if (!SRV || FRAMED || !CAN_MEDIA || pl.form || pl.sid || pl.u || !pl.name || !MISK.includes(pl.kind) || misPic(pl.p)) return ''; return `<div class="how"><b>עוד אין כאן תמונה</b><p>הייתם כאן? תמונה אחת שלכם, ואחרי אישור היא מופיעה לכולם.</p><button class="btn2" data-act="mispic">להוסיף את התמונה הראשונה</button></div>`; };
  function misShoot() { const pl = state.place; if (!pl) return; let x = pl.sid && state.pts.find(q => q.id === pl.sid); if (!x) { x = { id: 'p' + Date.now().toString(36), name: String(pl.name).slice(0, 60), note: '', p: [+pl.p[0].toFixed(6), +pl.p[1].toFixed(6)], t: Date.now(), media: [] }; state.pts.unshift(x); if (!savePts()) return toast('במכשיר אין מקום לשמור.'); pl.sid = x.id; drawPts(); } openPlace(pl, true); const f = $('#ptFile'); if (f) f.click(); }
  const misAt = p => misOk() ? misList().filter(x => x.t === 'pic' && hav(x.p, p) < 300).sort((a, b) => hav(a.p, p) - hav(b.p, p))[0] || null : null;
  function misAhead(n) {                             // shown, not spoken, three times in a drive at most, and never to someone who drives alone
    if (!SRV || CAR || !n.gps || n.main || !CAN_CAM || state.strip) return; if (!n.misT) { n.misT = Date.now(); if (who().length && !misAlone()) misReady(null); return; } if (!who().length || misAlone() || !misOk() || (n.misN || 0) >= 3 || Date.now() - n.misT < 60000) return;
    if (!n.mis) n.mis = misFind(state.pos, n.r).filter(x => x.t === 'pic').map(x => ({ x, ...project(n.r, x.p) })).filter(q => q.d < 300);
    const a = n.mis.find(q => q.s > n.s + 40 && q.s - n.s < 500 && !q.said); if (!a) return; a.said = 1; n.misN = (n.misN || 0) + 1; n.misT = Date.now(); toast(`בעוד ${fmtD((a.s - n.s) / 1000)}: ${a.x.name}. עוד אין שם תמונה במפה. מצלם מי שלא נוהג.`, 7000);
  }

  // ---------- the driver lets those at home see where he is: one place, the last one, until he stops ----------
  let liveBusy = false, liveAt = 0, liveP = null;
  function liveView() {
    const r = selRoute(); if (!r) return home(); cur = liveView; const l = liveOn();
    view.innerHTML = `<button class="back" data-act="route">› חזרה למסלול</button><h2>שהבית יראה איפה אנחנו</h2>
      ${l ? '<p class="sub">השיתוף פועל. הוא נפסק לבד כשמסיימים את הנסיעה.</p><button class="cta" data-act="livesend">לשלוח שוב את הקישור</button><button class="btn2" data-act="livestop">להפסיק עכשיו</button>' : '<p class="sub">אתם בוחרים, לכל נסיעה מחדש. בלי הלחיצה הזאת אף אחד לא רואה אתכם.</p>'}
      <h3>מה זה אומר</h3><ul class="plain"><li>מי שמקבל את הקישור רואה את המסלול ובערך איפה הרכב, בדיוק של כ-100 מטר.</li><li>נשמר רק המקום האחרון. לא הדרך שנסעתם, לא שם ולא רכב.</li><li>זה נמחק כשמסיימים את הנסיעה או לוחצים "להפסיק", ולכל היותר שש שעות אחרי העדכון האחרון.</li><li>כל מי שהקישור אצלו יכול לראות. שולחים רק למשפחה.</li></ul>
      <h3>למה זה כדאי</h3><ul class="plain"><li>פחות "איפה אתם?" באמצע נהיגה.</li><li>אם קרה משהו, בבית יודעים איפה ראו אתכם לאחרונה, וזה מה שמחלץ צריך קודם.</li><li>מי שנשאר בבית משחק לאורך אותו מסלול, והג'יפ במשחק זז איתכם.</li></ul>
      ${l ? '' : '<button class="cta" data-act="livego">מתחילים, ובוחרים למי לשלוח</button>'}<p class="note">בלי קליטה המקום לא מתעדכן, וזה רגיל בשטח. לכן גם מודיעים בבית עד מתי חוזרים. לא פועל בשבת ובחג.</p><button class="btn2" data-act="tellhome">להודיע בבית מתי חוזרים</button>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function liveGo() {
    if (liveBusy || REST.on) return; const r = selRoute(); if (!r) return;
    startWatch(async () => {
      if (liveBusy) return; liveBusy = true;
      try { const j = await srvCall('/live', { p: [+(+state.pos[0]).toFixed(5), +(+state.pos[1]).toFixed(5)] }); LS.set('masei.live', { id: j.id, tok: j.tok, rid: r.id, t: Date.now() }); liveAt = Date.now(); liveP = state.pos; if (cur === liveView) liveView(); masaSend(j.id); }
      catch (e) { toast('לא הצלחנו להתחיל עכשיו. צריך קליטה בשביל ההתחלה.', 4200); } liveBusy = false;
    }, true);
  }
  async function liveTick() {                        // from each new position of a real drive; at most once a minute, and only when there is something new to say
    const l = liveOn(); if (!l || liveBusy || REST.on || navigator.onLine === false || state.acc > 300) return; const now = Date.now(); if (now - liveAt < 60000 || liveP && hav(liveP, state.pos) < 100 && now - liveAt < 600000) return;
    liveBusy = true; const p = state.pos; liveAt = now;
    try { await srvCall('/live', { id: l.id, tok: l.tok, p: [+(+p[0]).toFixed(5), +(+p[1]).toFixed(5)] }); liveP = p; l.t = now; if (liveOn()) LS.set('masei.live', l); } catch (e) { if (e.code === 404 || e.code === 403) LS.set('masei.live', null); } liveBusy = false;
  }
  async function liveStop(quiet) {
    const l = liveOn(); LS.set('masei.live', null); if (!l) return; LS.set('masei.liveDel', [l].concat(LS.arr('masei.liveDel')).slice(0, 5)); if (!quiet) toast('השיתוף הופסק. בבית כבר לא רואים איפה אתם.', 4200); liveFlush();
  }
  async function liveFlush() {                       // what was stopped with no reception is wiped when there is some; and by itself, at the server, after six hours
    for (const l of LS.arr('masei.liveDel')) { try { await srvCall('/live', { id: l.id, tok: l.tok, del: 1 }); } catch (e) { if (!(e.code >= 400 && e.code < 500)) return; } LS.set('masei.liveDel', LS.arr('masei.liveDel').filter(x => x.id !== l.id)); }
  }
  // ---------- is the phone ready for this route: the map of its regions on the device, the app on the home screen, the position allowed ----------
  const STANDALONE = (() => { try { return !!window.MaseiHost || matchMedia('(display-mode: standalone)').matches || navigator.standalone === true; } catch (e) { return false; } })();
  const IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  let installEvt = null, geoPerm = null, readyBusy = null;
  window.addEventListener('beforeinstallprompt', e => { e.preventDefault(); installEvt = e; readyDraw(); if (cur === installView) installView(); });
  window.addEventListener('appinstalled', () => { installEvt = null; readyDraw(); });
  const routePacks = r => { const srcs = (state.manifest && state.manifest.sources) || [], lo = r.bbox[0][1] - 0.01, hi = r.bbox[1][1] + 0.01; return srcs.filter(x => x.enc !== 'b64json' && x.kind !== 'relief' && x.kind !== 'contours' && (x.id === 'base' || (x.bounds[3] > lo && x.bounds[1] < hi))); };
  function readyHTML(r) {
    const row = (ok, t, sub, btn) => `<li><div class="row"><i class="ki${ok ? ' on' : ''}"><svg viewBox="0 0 24 24">${ok ? G.check : '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16v.5"/>'}</svg></i><span><b>${t}</b><small>${sub}</small></span>${btn || ''}</div></li>`;
    const need = routePacks(r), miss = need.filter(x => !packOk(x.id)), bytes = miss.reduce((a, x) => a + (x.bytes || 0), 0), busy = readyBusy === r.id;
    const rows = [];
    if (CAN_SAVE && need.length) rows.push(miss.length
      ? row(false, 'המפה של המסלול עוד לא שמורה במכשיר', busy ? `<span id="pk-${esc((miss[0] || {}).id || '')}">מוריד…</span>` : 'בלי קליטה היא לא תיפתח. מורידים עכשיו, כשיש Wi-⁠Fi.', `<button class="mini" data-act="readymap"${busy ? ' disabled' : ''}>הורדה · ${mb(bytes)}</button>`)
      : row(true, 'המפה של המסלול שמורה במכשיר', 'היא נפתחת גם בלי קליטה.'));
    rows.push(STANDALONE ? row(true, 'מסעי פתוחה ממסך הבית', 'כך היא נפתחת גם בלי קליטה, והמפות נשארות.')
      : row(false, 'מסעי נפתחה מהדפדפן', INAPP ? 'קודם פותחים אותה בכרום או בספארי, ואז מוסיפים למסך הבית.' : installEvt ? 'ממסך הבית היא נפתחת גם בלי קליטה, והמפות נשארות.' : IOS ? 'בספארי: הסימן שליד הכתובת, "שיתוף", ואז "הוספה למסך הבית". בלי זה, מפות שמורות עלולות להימחק אחרי שבוע בלי שימוש.' : 'בתפריט הדפדפן: "הוספה למסך הבית" או "התקנת האפליקציה". כך היא נפתחת גם בלי קליטה.', installEvt ? '<button class="mini" data-act="readyinstall">הוספה</button>' : ''));
    const fix = !!state.pos && Date.now() - (state.fixT || 0) < 600000;
    rows.push(fix || geoPerm === 'granted' ? row(true, 'המיקום מאושר', 'הניווט יראה איפה אתם על המסלול.')
      : geoPerm === 'denied' ? row(false, 'המיקום חסום', 'בלי מיקום אין ניווט.', '<button class="mini" data-act="lochelp">איך פותחים</button>')
        : row(false, 'המיקום עוד לא נבדק', 'בודקים עכשיו, ולא בתחילת המסלול.', '<button class="mini" data-act="readyloc">בדיקה</button>'));
    return `<h3>הטלפון מוכן למסלול הזה?</h3><ul class="list rdy">${rows.join('')}</ul>`;
  }
  function readyDraw() { if (cur === crewView) return crewStay(); const b = $('#readyBox'), r = b && state.routes.find(x => x.id === state.sel); if (b && r) b.innerHTML = readyHTML(r); }
  function readyAsk() {                              // the browser's own answer about the position, where it gives one
    try { if (!FRAMED && navigator.permissions && navigator.permissions.query) navigator.permissions.query({ name: 'geolocation' }).then(p => { geoPerm = p.state; readyDraw(); p.onchange = () => { geoPerm = p.state; readyDraw(); }; }, () => { /* no answer here */ }); } catch (e) { /* no answer here */ }
  }
  async function readyMap() {
    const r = state.routes.find(x => x.id === state.sel); if (!r || readyBusy) return;
    try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) { /* the browser decides */ }
    readyBusy = r.id; let ok = true;
    for (const x of routePacks(r)) { if (packOk(x.id)) continue; readyDraw(); if (!(await packFetch(x))) { ok = false; break; } }
    readyBusy = null; readyDraw(); if (ok) toast('המפה של המסלול שמורה במכשיר.');
  }
  const freshPos = ms => !!state.pos && inMap(state.pos) && Date.now() - (state.fixT || 0) < ms;
  const repFind = k => repsNow().find(x => repKey(x) === k);
  const repName = x => REP[x.kind][2] + (x.fx && REP_FX[x.kind] ? ', קבוע' : '');
  const repImg = k => `<i class="ki" style="background-image:url(${drawIcon(REP[k][0], REP[k][1]).toDataURL()})"></i>`;
  // Where a new report goes: where the phone is; in the demo, where the demo is; else the middle of the map, and the screen says so.
  function repSpot() {
    const n = state.nav; if (n && !n.gps) return { p: n.p || pointAt(n.r, n.s).p, w: 'here' };
    return freshPos(120000) ? { p: state.pos.slice(), w: 'here' } : { p: map.getCenter().toArray(), w: 'map' };
  }
  const repTiles = act => `<div class="tiles reps">${Object.entries(REP).filter(([k]) => k !== 'ranger').map(([k, v]) => `<button class="tile" data-${act}="${k}"><i style="background:url(${drawIcon(v[0], v[1]).toDataURL()}) center/cover"></i>${v[2]}</button>`).join('')}</div>`;
  function reportView() {
    cur = reportView; const sp = state.repAt = state.pinRep ? { p: state.pinRep, w: 'pin' } : repSpot(), mine = state.reports.filter(x => repsNow().includes(x));
    view.innerHTML = `${backTo()}<h2>מה בדרך?</h2>
      <p class="sub" id="repWhere">${sp.w === 'pin' ? 'הדיווח מסומן במקום שנגעתם בו במפה.' : sp.w === 'here' ? 'הדיווח מסומן במקום שבו אתם עכשיו.' : '<b>המיקום שלכם לא ידוע.</b> הדיווח יסומן במרכז המפה, ואפשר להזיז אותו.'}</p>
      ${repTiles('rep')}
      <button class="btn2 danger" style="margin-top:10px" data-act="rescue">נתקעתם? לבקשת חילוץ</button>
      ${SRV ? `<button class="sw" role="switch" aria-checked="${state.opts.repShare === true && regOk()}" data-opt="repShare"><span><b>לשלוח את הדיווחים שלי לאישור, כדי שכולם יראו</b><small>${regOk() ? '' : 'לרשומים בלבד: הרשמה של חצי דקה, חינם. '}נשלחים הסוג, המקום והשעה, בלי שם. אפשר למחוק ולשנות גם אחרי ששיתפתם</small></span><i></i></button>` : ''}
      <button class="btn2 quiet" data-rep="ranger" style="margin-top:8px">פקח או שטח אש: סימון לעצמי בלבד</button>
      ${mine.length ? `<h3>הדיווחים שלכם</h3><ul class="list">${mine.slice().reverse().slice(0, 12).map(x => `<li><div class="row">${repImg(x.kind)}<button class="rowtxt" data-repopen="${esc(repKey(x))}"><b>${REP[x.kind][2]}</b><small>${repAgo(x.t)} · ${x.sh ? repUp(x) : 'רק אצלכם'}</small></button><button class="mini" data-repdel="${esc(repKey(x))}" aria-label="מחיקה: ${REP[x.kind][2]}">מחיקה</button></div></li>`).join('')}</ul>` : ''}
      <p class="note">דיווח יורד לבד אחרי יום עד שבוע, לפי הסוג. חסימה שסימנתם כקבועה נשארת. חסימה שדווחה: מסעי מחפשת דרך שעוקפת אותה. נוגעים בסימון שעל המפה כדי למחוק, לשנות או להזיז.</p>`;
    snap('half'); view.scrollTop = 0;
  }
  const hex = n => [...crypto.getRandomValues(new Uint8Array(n))].map(b => b.toString(16).padStart(2, '0')).join('');
  const repSave = () => { LS.set('masei.reports', state.reports.slice(-200)); refreshData(); };
  function repAdd(kind) {
    if (!REP[kind]) return; const sp = state.repAt || repSpot(); state.repAt = state.pinRep = null;
    const x = { id: hex(5), tok: hex(16), kind, p: [+(+sp.p[0]).toFixed(6), +(+sp.p[1]).toFixed(6)], t: Date.now() }; if (SRV && regOk() && state.opts.repShare === true && kind !== 'ranger') { x.sh = 1; x.up = 1; }
    state.reports.push(x); repSave(); repFlush(); buzz(20);
    if (state.nav || state.rec) { stripSet({ t: 'new', k: repKey(x) }, 12000); state.nav ? navBar() : recBar(); return blockHere(x); }
    toast(x.sh ? 'סומן אצלכם, ונשלח לאישור.' : 'סומן על המפה, רק אצלכם.', 3200); repOpen(repKey(x));
  }
  // What was shared and not yet sent (a new report, a change, a removal) waits on the phone and goes out when there is reception. The same thing sent twice changes nothing.
  const repUp = x => srvData().reps.some(y => y.id === x.id) ? 'מוצג לכולם' : 'מחכה לאישור';
  let repBusy = false;
  async function repFlush() {
    if (!SRV || repBusy || REST.on || navigator.onLine === false) return; repBusy = true;
    const fatal = e => e.code >= 400 && e.code < 500 && e.code !== 429 && e.code !== 408;
    try {
      for (const d of LS.arr('masei.repdel').filter(x => x && x.id)) { try { await srvCall('/rep', { id: d.id, tok: d.tok, del: 1 }); } catch (e) { if (!fatal(e)) return; } LS.set('masei.repdel', LS.arr('masei.repdel').filter(x => x && x.id !== d.id)); }
      for (const x of state.reports.filter(x => x.sh && x.up && x.tok)) { const st = x.kind + x.p + (x.fx || ''); try { await srvCall('/rep', { id: x.id, tok: x.tok, k: x.kind, p: [+x.p[0].toFixed(5), +x.p[1].toFixed(5)], t: Math.floor(x.t / 1000), ...(x.fx ? { fx: 1 } : {}) }); } catch (e) { if (!fatal(e)) return; x.sh = 0; } if (st === x.kind + x.p + (x.fx || '')) delete x.up; LS.set('masei.reports', state.reports.slice(-200)); }
    } finally { repBusy = false; }
  }
  function repDel(k, quiet) {
    const x = state.reports.find(q => repKey(q) === k); if (!x) return;
    state.reports = state.reports.filter(q => q !== x); if (x.sh) { LS.set('masei.repdel', LS.arr('masei.repdel').concat([{ id: x.id, tok: x.tok }]).slice(-60)); LS.set('masei.repgone', repGone().concat([x.id]).slice(-100)); }
    repSave(); repFlush(); stripSet(null); if (!quiet) toast(x.sh ? 'הדיווח נמחק, גם אצל כולם.' : 'הדיווח נמחק.', 2600);
  }
  function repSet(k, ch) { const x = state.reports.find(q => repKey(q) === k); if (!x) return null; if (!x.id) { x.id = hex(5); x.tok = hex(16); } Object.assign(x, ch); if (x.sh) x.up = 1; repSave(); repFlush(); return repKey(x); }
  function repVote(k, v, how) {
    const x = repFind(k); if (!x || !x.all || !x.id) return; if (!regOk()) { if (!v) { LS.set('masei.repgone', repGone().concat([x.id]).slice(-100)); refreshData(); } stripSet(null); return toast(v ? 'תודה. אצל כולם נספרת רק תשובה של רשומים.' : 'הורדנו אותו אצלכם. אצל כולם נספרת רק תשובה של רשומים.', 4200); } const voted = LS.obj('masei.repvote'); if (voted[x.id] == null) { voted[x.id] = v; LS.set('masei.repvote', Object.fromEntries(Object.entries(voted).slice(-200))); srvSend('/rep', { id: x.id, v, ...(how ? { how } : {}) }); }
    if (!v) { LS.set('masei.repgone', repGone().concat([x.id]).slice(-100)); refreshData(); } stripSet(null); toast(how ? 'תודה. מי שיגיע אחריכם יראה את זה.' : v ? 'תודה. הדיווח נשאר לכולם.' : 'תודה. הורדנו אותו אצלכם. כשעוד מישהו יאשר, הוא יירד אצל כולם.', 3600);
  }
  function repOpen(k, still) {                       // one report: whose it is, since when, and what can be done with it
    const x = repFind(k); if (!x) { state.nav ? navBar() : state.rec ? recBar() : home(); return; }
    cur = () => repOpen(k, true); state.repk = k; const [E, N] = GEO.toITM(x.p[0], x.p[1]).map(Math.round), voted = x.all && LS.obj('masei.repvote')[x.id] != null, left = Math.max(1, Math.ceil((repEnd(x) - Date.now()) / 864e5)), B = !!BLOCKS[x.kind];
    view.innerHTML = `${backTo()}<h2>${repImg(x.kind)} ${repName(x)}</h2><div class="chips"><span class="chip">${x.all ? 'דיווח של משתמש, לא נבדק' : x.sh ? 'שלכם, ' + repUp(x) : 'שלכם, רק אצלכם'}</span><span class="chip">${repAgo(x.t)}</span>${x.y ? `<span class="chip">${x.y === 1 ? 'אדם אחד אישר' : x.y + ' אישרו'}${x.s ? ', ' + repAgo(x.s) : ''}</span>` : ''}${x.way ? `<span class="chip">יש מעקף במקום, לפי ${x.way === 1 ? 'אדם אחד' : x.way}</span>` : ''}${x.high ? `<span class="chip">רכב גבוה עובר, לפי ${x.high === 1 ? 'אדם אחד' : x.high}</span>` : ''}</div>
      <p class="sub">נ"צ <bdi dir="ltr">${E} / ${N}</bdi>${x.all ? '' : ` · ${x.fx ? 'נשאר על המפה עד שיגידו שנפתח' : `יורד לבד בעוד ${left === 1 ? 'יום' : left + ' ימים'}`}`}</p>${(x.cm || []).length ? `<h3>מה כתבו מי שעברו</h3><ul class="facts">${x.cm.map(c => `<li>${esc(c[0])} <small>${repAgo(+c[1] * 1000)}</small></li>`).join('')}</ul>` : ''}
      ${x.all ? (x.id && !voted ? `<h3>עברתם שם?</h3><div class="two"><button class="btn2" data-act="repyes">${B ? 'עדיין חסום' : 'עדיין שם'}</button><button class="btn2" data-act="repno">${B ? 'נפתח' : 'כבר לא שם'}</button></div>${B ? '<div class="two" style="margin-top:8px"><button class="btn2" data-act="repway">חסום, ויש מעקף</button><button class="btn2" data-act="rephigh">רק רכב גבוה עובר</button></div>' : ''}` : voted ? '<p class="note">כבר עניתם על הדיווח הזה. תודה.</p>' : '') + (x.id && !state.nav ? `<label class="lbl" for="repSay">עדכון קצר למי שיבוא אחריכם</label><input class="field" id="repSay" maxlength="120" enterkeyhint="send" placeholder="למשל: בולדרים. עוקפים מימין, 200 מטר לפני"><button class="btn2" data-act="repsay">שליחת העדכון</button><p class="note">מוצג לכולם אחרי אישור, בלי השם שלכם.</p>` : '')
        : `<div class="two"><button class="btn2" data-act="repkind">שינוי הסוג</button>${state.nav || state.rec ? '' : '<button class="btn2" data-act="repmove">הזזה במפה</button>'}</div>${REP_FX[x.kind] ? `<button class="sw" role="switch" aria-checked="${!!x.fx}" data-act="repfx"><span><b>החסימה קבועה</b><small>בולדרים, סוללת עפר, תעלה, או שער נעול תמיד. לא יורדת לבד, אלא כשעוברים אחריכם יגידו שנפתח</small></span><i></i></button>` : ''}${SRV && x.kind !== 'ranger' ? `<button class="sw" role="switch" aria-checked="${!!x.sh}" data-act="repshare1"><span><b>לשתף עם כולם</b><small>${x.sh ? repUp(x) + '. ' : 'אחרי אישור של מנהל המערכת. '}הסוג, המקום והשעה, בלי שם</small></span><i></i></button>` : ''}<button class="btn2 danger" data-act="repdel" style="margin-top:8px">מחיקת הדיווח</button>`}`;
    snap('half'); view.scrollTop = 0; if (!still && !state.nav) map.easeTo({ center: x.p, zoom: Math.max(map.getZoom(), 13.5), offset: off(), duration: 500 });
  }
  async function repSay(b) {
    const x = repFind(state.repk), e = $('#repSay'), w = e ? e.value.trim() : ''; if (!x || !x.id) return; if (w.length < 2) return toast('כותבים כמה מילים, ואז שולחים.');
    if (!regOk()) { const k0 = state.repk; return regOpen(() => { repOpen(k0, true); const f = $('#repSay'); if (f) f.value = w; }); } b.disabled = true;
    try { await srvCall('/rep', { id: x.id, say: w }); if (e) e.value = ''; toast('תודה. העדכון יוצג אחרי אישור.', 3600); } catch (z) { toast(z.code === 404 ? 'הדיווח כבר ירד.' : z.code === 429 ? 'כבר שלחתם כמה עדכונים על הדיווח הזה.' : 'אין קליטה עכשיו. מנסים שוב מאוחר יותר.', 4200); } b.disabled = false;
  }
  function repKind() { const x = repFind(state.repk); if (!x || x.all) return; cur = repKind; view.innerHTML = `<button class="back" data-act="repback">› חזרה לדיווח</button><h2>לשנות ל</h2>${repTiles('repto')}`; snap('half'); view.scrollTop = 0; }
  // One line above the drive's figures: undo a report that was just made, answer about someone's report that was passed, or get to a route that is far away.
  let stripT = 0;
  function stripSet(st, ms) { clearTimeout(stripT); state.strip = st; stripDraw(); if (st && ms) stripT = setTimeout(() => { state.strip = null; stripDraw(); }, ms); }
  function stripHTML() {
    const q = state.strip; if (!q) return '';
    if (q.t === 'join') return `<span><b>${q.by === 'trail' ? 'חזרה בעקבות שלכם' : 'דרך חזרה למסלול'}: ${q.km < 1 ? Math.max(20, Math.round(q.km * 100) * 10) + " מ'" : fmtKm(q.km) + ' ק"מ'}.</b> מתחילים לכוון מיד</span><button class="mini" data-act="offgo">עכשיו</button><button class="mini" data-act="offno" aria-label="לא לכוון חזרה">לא</button>`;
    if (q.t === 'wild') return `<span><b>אפשר לחזור בעקבות שלכם:</b> ${q.km < 1 ? Math.max(20, Math.round(q.km * 100) * 10) + " מ'" : fmtKm(q.km) + ' ק"מ'}</span><button class="mini" data-act="wildback">לחזור</button><button class="mini" data-act="offno" aria-label="לא עכשיו">לא</button>`;
    if (q.t === 'byp') return `<span><b>${q.rep ? 'דיווח: ' + REP[q.rep][2] : 'קטע בדירוג ' + q.g}${q.d > 60 ? ', בעוד ' + fmtD(q.d / 1000) : ''}.</b> יש דרך עוקפת, ${q.more > 0.15 ? 'עוד ' + fmtKm(q.more) + ' ק"מ' : 'באותו אורך בערך'}</span><button class="mini" data-act="offgo">לעקוף</button><button class="mini" data-act="offno">לא</button>`;
    if (q.t === 'grp') return `<span><b>${esc(q.w)}</b></span><button class="mini" data-act="grpin">לקבוצה</button>`;
    if (q.t === 'near') return `<span><b>${esc(q.w)}</b></span><button class="mini" data-act="near">${q.act ? 'לענות' : 'לראות'}</button>`;
    if (q.t === 'call') return `<span><b>${esc(q.w)}</b></span><button class="mini" data-act="callgo" data-v="${q.n}">פרטים</button>`;
    if (q.t === 'far') return `<span>המסלול במרחק ${fmtD(q.d / 1000)}</span><button class="mini" data-act="farto">דרך לשם</button><a class="mini" target="_blank" rel="noopener" href="${esc(wazeTo(q.p, ''))}">Waze</a>`;
    const x = repFind(q.k); if (!x) return '';
    return q.t === 'new' ? `${repImg(x.kind)}<span>סומן: <b>${repName(x)}</b></span>${REP_FX[x.kind] && !x.fx ? '<button class="mini" data-act="stripfx">קבוע</button>' : '<button class="mini" data-act="stripfix">שינוי</button>'}<button class="mini" data-act="stripdel">ביטול</button>` : `${repImg(x.kind)}<span><b>${REP[x.kind][2]}</b>, עדיין?</span><button class="mini" data-act="stripyes">כן</button><button class="mini" data-act="stripno">${BLOCKS[x.kind] ? 'נפתח' : 'לא'}</button>${BLOCKS[x.kind] ? '<button class="mini" data-act="stripway">יש מעקף</button>' : ''}`;
  }
  function stripDraw() { const b = $('#navStrip'); if (!b) return; b.innerHTML = stripHTML(); b.hidden = !b.innerHTML; }
  const resc = { what: 'חול', people: 2, car: String(LS.get('masei.car', '') || '').slice(0, 60) };
  function rescueMsg() {
    // Only a position that the phone itself gave is ever sent as "where I am": the middle of the map is not where the driver is, and a rescuer would drive there.
    const c = state.pos, min = c ? Math.round((Date.now() - (state.fixT || 0)) / 60000) : 0, old = c && min >= 10, wide = c && (state.acc || 0) > 150;
    return `חילוץ\nמיקום: ${c ? `https://maps.google.com/?q=${c[1].toFixed(5)},${c[0].toFixed(5)}${old ? ` (מלפני ${min} דקות)` : wide ? ` (בדיוק של כ-${Math.round(state.acc / 50) * 50} מטר)` : ''}` : 'עוד לא ידוע. אשלח מיקום מהוואטסאפ'}\nמה קרה: ${resc.what}\nאנשים ברכב: ${resc.people === 5 ? '5 ויותר' : resc.people}${resc.car.trim() ? '\nרכב: ' + resc.car.trim() : ''}\n(נשלח מאפליקציית מסעי)`;
  }
  function rescueView() {
    did('rescue');
    cur = rescueView;
    view.innerHTML = `${backTo()}<h2>חילוץ</h2>
      <h3>פצועים או סכנה מיידית? קודם מתקשרים</h3><div class="tel"><a href="tel:100">100<span>משטרה</span></a><a href="tel:101">101<span>מד"א</span></a><a href="tel:102">102<span>כיבוי והצלה</span></a></div>
      <button class="btn2" data-act="rescuego" style="margin-top:10px">כבר ניסינו לצאת: ישר לבקשת החילוץ</button>${gHelp()}
      <h3>לפני שמבקשים חילוץ</h3>${voBtn('sand')}${voBtn('help')}<ol class="steps"><li>עוצרים. גלגל שמסתחרר רק מעמיק את השקיעה.</li><li>מורידים לחץ אוויר בגלגלים, בחול ל-15 עד 18 PSI. לפני הכביש מנפחים חזרה.</li>
      <li>חופרים לפני הגלגלים ומתחת לגחון, ומפנים את מה שהרכב יושב עליו.</li><li>מניחים משטחי חילוץ, אבנים שטוחות או ענפים לפני הגלגלים המניעים.</li>
      <li>משלבים הילוך כוח ונעילות, אם יש, ויוצאים לאט ובקו ישר.</li><li>מושכים ברצועה רק מנקודת גרירה ייעודית, ואף פעם לא מוו הגרירה. אף אחד לא עומד ליד הרצועה או בקו שלה.</li></ol>
      <p class="note">לא יצא אחרי ניסיון או שניים? מפסיקים. עוד ניסיונות מעמיקים את השקיעה, ומקשים על מי שיבוא לחלץ.</p>
      <h3>מה קרה?</h3><div class="opts" id="rWhat">${['חול', 'בוץ', 'סלע', 'תקלה', 'אחר'].map(w => `<button class="opt${w === resc.what ? ' on' : ''}" data-what="${w}">${w}</button>`).join('')}</div>
      <h3>כמה אנשים ברכב?</h3><div class="opts" id="rPpl">${[1, 2, 3, 4, 5].map(n => `<button class="opt${n === resc.people ? ' on' : ''}" data-ppl="${n}">${n === 5 ? '5 ויותר' : n}</button>`).join('')}</div>
      <h3>הרכב</h3><input id="rCar" class="field" type="text" maxlength="60" autocomplete="off" placeholder="דגם ושנה, ואם הוא 4X4" value="${esc(resc.car)}" aria-label="הרכב: דגם, שנה, ואם הוא 4X4">
      <p class="sub">נשמר במכשיר הזה, כדי שלא תצטרכו לכתוב שוב.</p>
      <h3>איפה אתם</h3><div id="rLoc">${rescueLoc()}</div>
      <h3>ההודעה שתישלח ללירי</h3><pre class="msg" id="rMsg">${esc(rescueMsg())}</pre>
      <a class="cta" id="rSend" target="_blank" rel="noopener" href="https://wa.me/${LIRI}?text=${encodeURIComponent(rescueMsg())}">פתיחת וואטסאפ מול לירי</a>
      <p class="note"><b>זה נפתח מול לירי האמיתית.</b> שולחים רק בחילוץ אמיתי. לירי תבקש תמונה או סרטון ואישור לפני שיוצא מחלץ. החילוץ הוא מהשטח לכביש.</p><button class="btn2" data-act="rescues">מי המתנדבים שיוצאים לחלץ</button>`;
    snap(wide() ? 'half' : 'full');
    if (!FRAMED && !freshPos(120000)) startWatch(() => { if (cur === rescueView) updRescue(); }, true);
  }
  function rescueLoc() {
    const c = state.pos, min = c ? Math.round((Date.now() - (state.fixT || 0)) / 60000) : 0; if (!c) return `<p class="note warnbox"><b>המיקום שלכם עוד לא ידוע.</b> ההודעה תצא בלי מיקום. מחכים רגע, או שולחים ללירי מיקום מתוך הוואטסאפ (סימן האטב, "מיקום").</p>${FRAMED ? '' : '<button class="btn2" data-act="rescueloc">לנסות שוב למצוא את המיקום</button>'}`;
    const g = GEO.toITM(c[0], c[1]).map(Math.round); return `<p class="note"><b>המיקום שיישלח:</b> נ"צ <bdi dir="ltr">${g[0]} / ${g[1]}</bdi>, ${min < 2 ? 'מעכשיו' : `מלפני ${min} דקות`}${state.acc ? `, בדיוק של כ-${Math.max(5, Math.round(state.acc / 5) * 5)} מטר` : ''}.</p>`;
  }
  function updRescue() { if (!$('#rMsg')) return; const lb = $('#rLoc'); if (lb) lb.innerHTML = rescueLoc(); const m = rescueMsg(); $('#rMsg').textContent = m; $('#rSend').href = `https://wa.me/${LIRI}?text=${encodeURIComponent(m)}`; }

  // ---------- light, dates, greeting ----------
  const HM = d => d.toLocaleTimeString('he-IL', { hour: '2-digit', minute: '2-digit', timeZone: TZ });
  const durHM = h => { const m = Math.max(0, Math.round(h * 60)); return Math.floor(m / 60) + ':' + String(m % 60).padStart(2, '0'); };
  const DAYS = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
  function ilParts(date) {                          // year, month, day, hour and weekday on the clock in Israel
    const o = {};
    for (const p of new Intl.DateTimeFormat('en-US', { timeZone: TZ, year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', hourCycle: 'h23', weekday: 'short' }).formatToParts(date)) o[p.type] = p.value;
    return { y: +o.year, m: +o.month, d: +o.day, h: +o.hour % 24, day: DAYS[o.weekday] };
  }
  function sky(at) {
    const now = new Date(), c = at || map.getCenter().toArray();
    const il = ilParts(now), day = il.day, h = il.h;
    const noon = new Date(Date.UTC(il.y, il.m - 1, il.d, 10));                                   // today's date in Israel, whatever the device clock says
    const sun = GEO.sunTimes(noon, c[1], c[0]), tom = GEO.sunTimes(new Date(+noon + 864e5), c[1], c[0]), mo = GEO.moon(now);
    const eve = now > sun.set, dark = now > sun.night;
    const g0 = day === 5 && h >= 12 && !eve ? 'ערב שבת שלום' : (day === 5 && eve) || (day === 6 && !dark) ? 'שבת שלום' : day === 6 ? 'שבוע טוב'
      : h < 5 ? 'לילה טוב' : h < 12 ? 'בוקר טוב' : h < 17 ? 'צהריים טובים' : h < 21 ? 'ערב טוב' : 'לילה טוב';
    const hDay = eve ? new Date(+now + 864e5) : now;                                              // the Hebrew day starts at sunset
    const heb = (eve ? 'אור ל' : '') + GEO.hebDate(hDay), hol = GEO.holiday(hDay);
    const greet = !hol ? g0 : /שבת/.test(g0) ? g0 + ' ו' + hol : g0 === 'שבוע טוב' && !/חג שמח|שנה טובה|חתימה/.test(hol) ? g0 + ' ו' + hol : hol;
    const ill = Math.round(mo.lit * 100), wax = mo.waxing;
    const moon = ill < 4 ? 'מולד: לילה חשוך, טוב לכוכבים' : ill >= 97 ? 'ירח מלא: לילה מואר'
      : wax ? (ill < 35 ? 'ירח דק בתחילת הלילה, ואחריו חושך' : ill < 85 ? 'הירח מאיר בחצי הראשון של הלילה' : 'ירח כמעט מלא: לילה מואר')
        : (ill > 85 ? 'ירח כמעט מלא, עולה אחרי רדת החשכה' : ill > 35 ? 'הירח עולה סביב חצות: תחילת הלילה חשוכה' : 'ירח דק לפנות בוקר: לילה חשוך');
    const tiles = now < sun.rise ? [[HM(sun.rise), 'זריחה'], [HM(sun.set), 'שקיעה'], [ill + '%', 'ירח מואר']]
      : now < sun.dusk ? [[HM(sun.set), 'שקיעה'], [HM(sun.dusk), 'אור אחרון'], [durHM((sun.dusk - now) / 36e5), 'שעות אור נשארו']]
        : [[HM(tom.rise), 'זריחה מחר'], [HM(tom.set), 'שקיעה מחר'], [ill + '%', 'ירח מואר']];
    const toSat = (6 - day + 7) % 7 + (day === 6 && dark ? 7 : 0);                                // after Shabbat ends, the week's portion is the next one
    const par = GEO.parasha[new Date(Date.UTC(il.y, il.m - 1, il.d + toSat, 10)).toISOString().slice(0, 10)] || '';
    // Shabbat, by the sun at the middle of the map. Candles: 20 to 40 minutes before sunset, as each place holds; so both ends are shown, rounded down.
    // Its end: when the sun is 8.5 degrees below the horizon, rounded up. Checked against a printed calendar for Tel Aviv: the same minute.
    const up = d => HM(new Date(+d + 59999)), before = m => HM(new Date(+sun.set - m * 60000));
    const shab = day === 5 && !eve ? { from: before(40), to: before(20), out: up(tom.night), when: 'מחר' } : day === 5 ? { out: up(tom.night), when: 'מחר' } : day === 6 && !dark ? { out: up(sun.night), when: 'היום' } : null;
    return { now, sun, next: now < sun.set ? sun : tom, greet, heb, moon, tiles, il, par, shab };
  }
  const winter = () => { const m = ilParts(new Date()).m; return m >= 11 || m <= 3; };

  // ---------- names of things ----------
  const KHE = { city: 'עיר', town: 'עיירה', village: 'יישוב', hamlet: 'יישוב קטן', locality: 'מקום', region: 'אזור', farm: 'חווה', isolated_dwelling: 'חווה',
    danger: 'סכנה, לפי המפה הפתוחה', spring: 'מעיין', waterfall: 'מפל', well: 'באר או בור מים', water: 'נקודת מים', ford: 'מעבר מים', camp: 'חניון לילה', picnic: 'חניון יום', hut: 'בקתה', view: 'תצפית', cave: 'מערה',
    ruins: 'חורבה או אתר עתיק', fort: 'מצודה', tomb: 'קבר', memorial: 'אנדרטה', peak: 'פסגה', pass: 'מעלה', fuel: 'תחנת דלק', lodge: 'לינה', food: 'אוכל', shop: 'חנות', tree: 'עץ', biz: 'עסק או מקום', syn: 'בית כנסת', pharm: 'בית מרקחת', garage: 'רכב', hospital: 'בית חולים', gate: 'שער',
    reserve: 'שמורה או גן לאומי', military: 'שטח צבאי', lake: 'מאגר או אגם', wadi: 'נחל', river: 'נחל', track: 'דרך', point: 'נקודה על המפה', grid: 'נקודת ציון', route: 'מסלול', mine: 'נקודה שלי', user: 'נקודה של משתמש',
    forest: 'יער', beach: 'חוף', land: 'נוף', site: 'אתר', trail: 'שביל מסומן', bike: 'שביל אופניים', her: 'מקום מהמקרא', addr: 'כתובת' };
  const TIP = { spring: 'מקור מים על המפה אינו בהכרח מים לשתייה, ולא תמיד יש בו מים.', well: 'מקור מים על המפה אינו בהכרח מים לשתייה, ולא תמיד יש בו מים.',
    camp: 'חניון לפי המפה. בודקים מראש אם הוא פתוח ומה מותר בו.', military: 'שטח צבאי לפי המפה. בודקים מראש מול הגורמים הרשמיים.',
    reserve: 'שמורה או גן לאומי לפי המפה. את הכללים בודקים מול הגורם הרשמי.', ford: 'מעבר מים. אחרי גשם בודקים לפני שנכנסים.', fuel: 'בודקים שעות פתיחה לפני שסומכים על התחנה.',
    gate: 'שער לפי המפה. הוא יכול להיות סגור.' };
  const G = { bed: '<path d="M3 18V7M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5"/><circle cx="7" cy="10.500" r="1.800"/>', food: '<path d="M7 3v7a2.500 2.500 0 0 0 0 0V21M4.500 3v5a2.500 2.500 0 0 0 5 0V3M17 21v-7h-2.500V8c0-3 1-5 2.500-5z"/>', bag: '<path d="M5 8h14l-1 12H6zM9 8V6.500a3 3 0 0 1 6 0V8"/>', wheel: '<circle cx="12" cy="12" r="8.500"/><circle cx="12" cy="12" r="3"/><path d="M12 3.500V9M12 15v5.500M3.500 12H9M15 12h5.500"/>', place: '<path d="M4 20V10l8-6 8 6v10h-5v-6H9v6z"/>', wadi: '<path d="M3 9c3-3 6 3 9 0s6 3 9 0M3 15c3-3 6 3 9 0s6 3 9 0"/>', zone: '<rect x="4" y="4" width="16" height="16" rx="3" stroke-dasharray="3 3"/>',
    line: '<path d="M4 19c4 0 3-7 8-7s4-7 8-7"/>', mine: '<path d="M12 21s6.5-6.2 6.5-11a6.5 6.5 0 0 0-13 0c0 4.800 6.500 11 6.500 11z"/><circle cx="12" cy="10" r="2.300"/>', tree: '<path d="M12 3l6 8h-3.5l4.5 6h-14l4.5-6H6zM12 17v4"/>', hill: '<path d="M3 19l6-10 3.5 5.5L15 11l6 8z"/>', point: '<circle cx="12" cy="12" r="4"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5"/>', legend: '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="1.6"/><circle cx="15" cy="12" r="1.6"/><circle cx="10" cy="18" r="1.6"/>', layers: '<path d="M4 7l8-4 8 4-8 4zM4 12l8 4 8-4M4 17l8 4 8-4"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7"/>', down: '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>', book: '<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11"/>', info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>' };
  const GK = { city: 'place', town: 'place', village: 'place', hamlet: 'place', locality: 'place', region: 'place', farm: 'place', isolated_dwelling: 'place', wadi: 'wadi', river: 'wadi', lake: 'wadi',
    reserve: 'zone', military: 'zone', track: 'line', route: 'line', trail: 'line', bike: 'line', forest: 'tree', beach: 'wadi', land: 'hill', site: 'point', addr: 'place', lodge: 'bed', food: 'food', shop: 'bag', garage: 'wheel', tree: 'tree', biz: 'bag', syn: 'book' };
  const icoCache = {};
  function kindIcon(kind) {
    if (ICON[kind]) {
      const k = kind + state.theme; icoCache[k] = icoCache[k] || drawIcon(ICON[kind][0], ICON[kind][1], state.theme === 'night').toDataURL();
      return `<i class="ki" style="background-image:url(${icoCache[k]})"></i>`;
    }
    return `<i class="ki"><svg viewBox="0 0 24 24">${G[kind] || G[GK[kind] || 'point']}</svg></i>`;
  }
  const dn = (name, kind) => kind === 'fuel' ? fuelName([name]) : name || KHE[kind] || 'נקודה';
  const nearTxt = n => (n[1] > 12 ? 'אזור ' : 'ליד ') + esc(n[0]);
  const fmtD = km => km < 1 ? Math.max(50, Math.round(km * 20) * 50) + " מ'" : (km < 10 ? km.toFixed(1) : Math.round(km)) + ' ק"מ';
  const emblem = () => BASE + (state.theme === 'night' ? 'logo-dark.svg' : 'logo.svg');
  const SITE = 'https://www.wayofisrael.co.il', PRAYER = SITE + '/' + encodeURI('דרך-ומורשת/תפילת-הדרך');

  // ---------- kilometre marks on the chosen route ----------
  function kmData(r) {
    if (!r) return fc([]);
    const tot = r.cum[r.cum.length - 1] / 1000, step = tot <= 12 ? 1 : tot <= 30 ? 2 : tot <= 75 ? 5 : 10, f = [];
    for (let k = step; k < tot - step * 0.3; k += step) f.push({ type: 'Feature', properties: { km: String(k) }, geometry: { type: 'Point', coordinates: pointAt(r, k * 1000).p } });
    return fc(f);
  }

  // ---------- search ----------
  let IDX = null, idxP = null, results = [], cur = () => home();
  const nrm = s => String(s || '').toLowerCase().replace(/4\s*(?:x|х|×|\*|על|על-|by)\s*4/g, '4x4').replace(/(^|[^\dא-ת])(?:4|ארבעה?|פור)[\s-]*(?:x|על|איקס|by|ביי?)?[\s-]+(?:4|ארבעה?|פור)(?![\dא-ת])/g, '$14x4').replace(/[\u0591-\u05C7"'`׳״]/g, '').replace(/[-–־.,()\/]/g, ' ').replace(/\s+/g, ' ').trim().replace(/(^| )(?:29|עשרים ותשעה|עשרים ותשע) ב?נובמבר(?= |$)/g, '$1כט בנובמבר');
  const ensureIdx = () => idxP || (idxP = Promise.all([getJSON(BASE + 'search.json'), getJSON(BASE + 'services.json')]).then(([d, v]) => { if (d) { d.n0 = d.e.length; d.sv = new Map(); addServices(d, v); d.n = d.e.map(r => nrm(r[0])); IDX = d; } return IDX; }));
  // lodging, food, shops, pharmacies, garages and stations that the map lacks (services.json, tools/services.py) stand behind the places of the map in one index, so that search, filters and "nearest" know them too
  function addServices(d, v) {
    if (!v || !Array.isArray(v.e) || !Array.isArray(v.k)) return; const at = v.k.map(k => { let i = d.k.indexOf(k); if (i < 0) i = d.k.push(k) - 1; return i; }), key = (x, y) => x + ',' + y;
    for (const x of v.e) { if (!Array.isArray(x) || at[x[1]] == null) continue; d.sv.set(key(x[2], x[3]) + '|' + x[0], { t: x[4], p: x[5], u: x[6], h: x[7], ko: x[8] & 1, gov: x[8] & 2, mot: x[8] & 4, ap: x[8] & 8, y: x[9] || 0, ad: x[10] || '' }); d.e.push([x[0], at[x[1]], x[2], x[3]]); }
    for (const x of v.f || []) d.sv.set(key(x[0], x[1]), { t: 'תחנת דלק', p: x[2], gn: x[3], gov: 2 });
    for (const x of v.g || []) d.sv.set(key(x[0], x[1]), { t: 'תחנת דלק', no: 1, gn: '-' });
  }
  const KW = { city: 14, town: 12, village: 7, region: 6, wadi: 7, river: 7, reserve: 6, spring: 6, camp: 5, track: 5, pass: 5, waterfall: 4, peak: 3, view: 3, cave: 3, lake: 4, land: 7, forest: 5, beach: 5, trail: 6, bike: 2, site: 1, lodge: -8, food: -14, shop: -14, tree: -4, biz: -14, syn: -14, pharm: -14, garage: -14 };
  const AREAK = { lake: 1, reserve: 1, military: 1, forest: 1, land: 1, beach: 1 }, LINEK = { wadi: 1, river: 1, track: 1, trail: 1, bike: 1 };
  // a big thing outranks a small one of the same name: the Kinneret before a street called Kinneret
  const sizeW = (k, x) => !x ? 0 : AREAK[k] ? Math.min(7, Math.log10(1 + x) * 3) : LINEK[k] ? Math.min(5, Math.log10(1 + x) * 2.5) : 0;
  function sc(n, q, qt) {
    if (n === q) return 100;
    if (n.startsWith(q)) return 80 - Math.min(20, (n.length - q.length) / 2);
    const i = n.indexOf(q);
    if (i > 0) {                                     // at the start of a word, also after a one-letter prefix: "הכנרת" for "כנרת"
      const ws = n[i - 1] === ' ' || ('הבלמושכ'.includes(n[i - 1]) && (i === 1 || n[i - 2] === ' '));
      return (ws ? 60 : 40) - Math.min(15, n.length / 8);
    }
    if (qt.length < 2) return 0;
    const nt = n.split(' ');
    return qt.every(t => nt.some(w => w.startsWith(t) || ('בלמהושכ'.includes(w[0]) && w.slice(1) === t))) ? 35 : 0;
  }
  function lev1(a, b) {                              // true when the two words differ by one letter at most
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0, j = 0, e = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++e > 1) return false;
      if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; }
    }
    return e + (a.length - i) + (b.length - j) <= 1;
  }
  // ---- what was meant, not only what was written: numbers in words and in letters, a keyboard left on English, words that sound the same, letters that switched places
  const NUM_W = [['אפס'], ['אחת', 'אחד'], ['שתיים', 'שניים', 'שתי', 'שני'], ['שלוש', 'שלושה'], ['ארבע', 'ארבעה'], ['חמש', 'חמישה'], ['שש', 'שישה'], ['שבע', 'שבעה'], ['שמונה'], ['תשע', 'תשעה'], ['עשר', 'עשרה']],
    TENS_W = { 'עשרים': 20, 'שלושים': 30, 'ארבעים': 40, 'חמישים': 50, 'שישים': 60, 'שבעים': 70, 'שמונים': 80, 'תשעים': 90, 'מאה': 100, 'מאתיים': 200 }, UNIT_W = Object.fromEntries(NUM_W.flatMap((a, i) => a.map(w => [w, i])));
  function wordsToNum(q) {                           // "כביש תשעים" is "כביש 90", "עשרים ואחת" is 21
    const t = q.split(' '), out = []; let hit = false;
    for (let i = 0; i < t.length; i++) {
      let v = TENS_W[t[i]], j = i;
      if (v != null) { if (v >= 100 && t[j + 1]) { const x = TENS_W[t[j + 1].replace(/^ו/, '')]; if (x && x < 100) { v += x; j++; } } const u = t[j + 1] && (t[j + 1][0] === 'ו' ? UNIT_W[t[j + 1].slice(1)] : null); if (u) { v += u; j++; } }
      else if (UNIT_W[t[i]] != null) { v = UNIT_W[t[i]]; if (/^עשרה?$/.test(t[i + 1] || '') && v > 0 && v < 10) { v += 10; j++; } }
      if (v != null) { out.push(String(v)); hit = true; i = j; } else out.push(t[i]);
    }
    return hit ? out.join(' ') : '';
  }
  function gem(n) { if (!(n > 0 && n < 500)) return ''; let o = ''; for (const [v, c] of [[400, 'ת'], [300, 'ש'], [200, 'ר'], [100, 'ק'], [90, 'צ'], [80, 'פ'], [70, 'ע'], [60, 'ס'], [50, 'נ'], [40, 'מ'], [30, 'ל'], [20, 'כ'], [10, 'י'], [9, 'ט'], [8, 'ח'], [7, 'ז'], [6, 'ו'], [5, 'ה'], [4, 'ד'], [3, 'ג'], [2, 'ב'], [1, 'א']]) while (n >= v) { if (n === 15 || n === 16) return o + 'ט' + (n === 15 ? 'ו' : 'ז'); o += c; n -= v; } return o; }
  const KEYS = { e: 'ק', r: 'ר', t: 'א', y: 'ט', u: 'ו', i: 'ן', o: 'ם', p: 'פ', a: 'ש', s: 'ד', d: 'ג', f: 'כ', g: 'ע', h: 'י', j: 'ח', k: 'ל', l: 'ך', ';': 'ף', z: 'ז', x: 'ס', c: 'ב', v: 'ה', b: 'נ', n: 'מ', m: 'צ', ',': 'ת', '.': 'ץ', w: "'", q: '/' };
  const heKeys = raw => /^[a-z0-9 ;,.'\/]+$/i.test(raw) && /[a-z]/i.test(raw) ? nrm(raw.toLowerCase().split(' ').map(w => /\d/.test(w) ? w : w.replace(/[a-z;,.]/g, c => KEYS[c] || c)).join(' ')) : '';
  function variants(raw, q) {                        // the other ways to write the same thing, each a little behind the way it was written
    const out = [[q, 0]], add = (v, p) => { if (v && !out.some(o => o[0] === v)) out.push([v, p]); }, t = q.split(' ');
    add(heKeys(String(raw).trim()), 12); if (t.length > 1 || TENS_W[q]) add(wordsToNum(q), 4);
    if (/(^| )44( |$)/.test(q)) add(q.replace(/(^| )44(?= |$)/, '$14x4'), 6);
    if (t.length < 6) t.forEach((x, i) => { if (!/^\d{1,3}$/.test(x) || t.length < 2 && x.length < 2) return; const sw = w => t.map((y, j) => j === i ? w : y).join(' '), v = +x; (NUM_W[v] || []).forEach(w => add(sw(w), 6)); const tw = Object.keys(TENS_W).find(k => TENS_W[k] === v); if (tw) add(sw(tw), 6); if (t.length > 1) add(sw(gem(v)), 8); });
    return out.slice(0, 7);
  }
  const FIN = { 'ם': 'מ', 'ן': 'נ', 'ץ': 'צ', 'ף': 'פ', 'ך': 'כ' }, SND = { 'ט': 'ת', 'ק': 'כ', 'ח': 'כ', 'ע': 'א', 'ה': 'א', 'ס': 'ש' };
  const snd = w => { const a = w.replace(/[םןץףך]/g, c => FIN[c]).replace(/[טקחעהס]/g, c => SND[c]); return a[0] + a.slice(1).replace(/[אוי]/g, ''); };
  function dam(a, b, max) {                          // letters to change, add, drop or switch between two words, or more than max
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let p2 = null, p1 = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) { const c = [i]; let lo = i; for (let j = 1; j <= b.length; j++) { let v = Math.min(p1[j] + 1, c[j - 1] + 1, p1[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); if (p2 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, p2[j - 2] + 1); c.push(v); if (v < lo) lo = v; } if (lo > max) return max + 1; p2 = p1; p1 = c; }
    return p1[b.length];
  }
  const NOFIN = w => w.replace(/[םןץףך]/g, c => FIN[c]);
  function near(t, ts, w, ws, last) {                // how close a written word is to a word of the map: 1 the same, 0 not close
    if (w === t) return 1; const L = t.length;
    if (L > 3 && 'הבלמושכ'.includes(t[0]) && t.slice(1) === w || w.length > 3 && 'הבלמושכ'.includes(w[0]) && w.slice(1) === t) return 0.95;
    if (/\d/.test(t) || /\d/.test(w)) return 0;
    if (L >= 2 && w.startsWith(t)) return last ? 0.92 : 0.7;
    if (L < 3 || w.length < 3) return 0;
    if (ts === ws && ts.length >= 2) return ts.length >= 3 ? 0.85 : 0.6;
    if (Math.abs(L - w.length) > 2 && !(last && w.length > L)) return 0;
    const a = NOFIN(t), b = NOFIN(w), d = dam(a, b, L >= 7 ? 2 : 1); if (d <= 1) return L >= 5 ? 0.78 : L === 4 ? (a[0] === b[0] ? 0.62 : 0.5) : (a[0] === b[0] ? 0.4 : 0); if (d === 2 && L >= 7) return 0.6;
    if (last && L >= 5 && w.length > L && a[0] === b[0] && dam(a, b.slice(0, L), 1) <= 1) return 0.55;
    return 0;
  }
  let VOC = null;
  function voc() {                                   // every word of the index, once, with the entries it is in; a business is also found by what it is and by its town
    if (VOC && VOC.of === IDX) return VOC; const m = new Map(), put = (w, i) => { if (w.length < 2 && !/\d/.test(w)) return; let a = m.get(w); if (!a) m.set(w, a = []); if (a[a.length - 1] !== i && a[a.length - 1] !== ~i) a.push(i); };
    IDX.e.forEach((e, i) => { for (const w of IDX.n[i].split(' ')) put(w, i); const v = IDX.sv.get(e[2] + ',' + e[3] + '|' + e[0]); if (v) for (const w of nrm((v.t || '') + ' ' + (v.ad || '')).split(' ')) put(w, ~i); });
    return VOC = { of: IDX, w: [...m].map(([w, a]) => [w, snd(w), a]) };
  }
  const SMALL = ['של', 'על', 'את', 'ליד', 'עם', 'או', 'אל', 'חיפוש', 'איפה'];
  function fuzzy(q, c, flt) {                        // each written word against every word of the map; an entry is offered when most of what was written is in it
    const t = q.split(' ').filter(x => !SMALL.includes(x)).slice(0, 7); if (!t.length || t.join('').length < 3) return [];
    const W = t.map(x => GENERIC.includes(x) ? 0.4 : /^\d/.test(x) ? 0.5 : 1), tot = W.reduce((a, b) => a + b, 0), S = t.map(snd), sum = new Map(), out = [];
    if (IDX) {
      const V = voc();
      t.forEach((x, k) => { const got = new Map(); for (const [w, ws, ids] of V.w) { const v = near(x, S[k], w, ws, k === t.length - 1); if (v) for (const id of ids) { const i = id < 0 ? ~id : id, y = id < 0 ? v * 0.95 : v; if ((got.get(i) || 0) < y) got.set(i, y); } } for (const [i, v] of got) sum.set(i, (sum.get(i) || 0) + v * W[k]); });
      const jq = q.replace(/ /g, ''); if (jq.length >= 5) IDX.n.forEach((n, i) => { if (n.length >= jq.length && n.length < jq.length + 14 && n.replace(/ /g, '').startsWith(jq)) sum.set(i, Math.max(sum.get(i) || 0, tot * 0.94)); });      // "עיןעקב", "תל עזקה" written as one word
      for (const [i, v] of sum) { const f = v / tot; if (f < 0.6 || flt && !fltPass(i, c)) continue; const e = IDX.e[i], kd = IDX.k[e[1]], d = hav(c, [e[2], e[3]]) / 1000; out.push({ s: 34 * f + (KW[kd] || 0) * 0.4 - Math.min(5, d / 60) - Math.min(3, Math.abs(IDX.n[i].length - q.length) / 8), name: e[0], kind: kd, p: [e[2], e[3]], x: e[4], d, f }); }
    }
    const own = n => { const ns = n.split(' ').map(w => [w, snd(w)]); return t.reduce((a, x, k) => a + W[k] * Math.max(0, ...ns.map(([w, ws]) => near(x, S[k], w, ws, k === t.length - 1))), 0) / tot; };
    if (!flt) { for (const r of state.routes) { const f = own(nrm(r.name)); if (f >= 0.6) out.push({ s: 34 * f + 6, name: r.name, kind: 'route', id: r.id, p: r.flat[0], sub: fmtKm(r.km) + ' ק"מ', f }); } if (HER) for (const h of HER.list) { if (!herShown(h)) continue; const f = own(h.nn); if (f >= 0.6) out.push({ s: 34 * f + 4, name: h.h + (h.c === 0 ? ' (?)' : ''), kind: 'her', id: h.id, p: h.p, sub: h.r, d: hav(c, h.p) / 1000, f }); } }
    const top = Math.max(0, ...out.map(o => o.f)); return out.filter(o => o.f >= top - 0.22).sort((a, b) => b.s - a.s).slice(0, 12).map(o => ({ ...o, maybe: o.f < 0.93 ? 1 : 0 }));
  }
  function parseCoord(q) {                           // "224343/579567" on the Israeli grid, or "31.3078, 35.2558"
    const m = q.match(/\d+(?:\.\d+)?/g); if (!m || m.length !== 2 || /[א-תa-z]/i.test(q)) return null;
    let [a, b] = m.map(Number); if (a > b) [a, b] = [b, a];
    if (a >= 29 && a <= 33.6 && b >= 34 && b <= 36.2) return { p: [b, a], label: a.toFixed(5) + ', ' + b.toFixed(5) };
    if (m.every(x => /^\d{3,5}$/.test(x)) && m[0].length === m[1].length) { const k = 10 ** (6 - m[0].length); a *= k; b *= k; }   // short form: 2243/5795
    if (a >= 100000 && a <= 300000 && b >= 350000 && b <= 810000) return { p: GEO.fromITM(a, b), label: `נ"צ ${Math.round(a)}/${Math.round(b)}` };
    return null;
  }
  function inTown(q) {                               // "פיצה בחולון", "בית מרקחת ירוחם": what was asked for, near the town that was named
    const t = q.split(' '); if (t.length < 2) return []; const out = [], bare = w => w.length > 3 && 'בל'.includes(w[0]) ? w.slice(1) : w;
    for (const T of STR.towns) {
      const L = T.t.length; if (L >= t.length || !T.p) continue; let rest = null;
      for (const [a, b] of [[t.slice(-L), t.slice(0, -L)], [t.slice(0, L), t.slice(L)]]) { const w = fold(a.join(' ')); if (w === T.n || fold([bare(a[0]), ...a.slice(1)].join(' ')) === T.n) { rest = b.join(' '); break; } }
      if (!rest || rest.length < 2) continue; const rt = rest.split(' ');
      IDX.e.forEach((e, i) => { if (Math.abs(e[3] - T.p[1]) > 0.06 || Math.abs(e[2] - T.p[0]) > 0.07) return; const v = svOf({ name: e[0], p: [e[2], e[3]], kind: IDX.k[e[1]] }), lab = nrm((v && v.t || '') + ' ' + (KHE[IDX.k[e[1]]] || '')), a = sc(IDX.n[i], rest, rt), b = lab.split(' ').includes(rest) || lab.includes(rest) && rest.length > 3 ? 45 : 0; if (!a && !b) return; const d = hav(T.p, [e[2], e[3]]) / 1000; if (d < 6) out.push({ s: 300 + Math.max(a, b) / 2 - d * 4, name: e[0], kind: IDX.k[e[1]], p: [e[2], e[3]], x: e[4], sub: d.toFixed(1) + ' ק"מ ממרכז ' + T.name, f: 1 }); });
    }
    return out.sort((a, b) => b.s - a.s).slice(0, 15);
  }
  function find(raw) {
    const q = nrm(raw); if (!q) return [];
    const out = [], c = map.getCenter().toArray(), co = parseCoord(raw), Q = co ? [[q, 0]] : variants(raw, q), QT = Q.map(v => v[0].split(' '));
    const best = n => { let b = 0; for (let i = 0; i < Q.length; i++) { const v = sc(n, Q[i][0], QT[i]); if (v && v - Q[i][1] > b) b = v - Q[i][1]; } return b >= 88 && QT[0].length > 1 ? b + 30 : b; }, road = Q.some(v => /^כביש \d{1,4}$/.test(v[0]));
    if (co) out.push({ s: 999, name: co.label, kind: 'grid', p: co.p });
    if (!fltOn()) for (const r of state.routes) { const s = best(nrm(r.name)); if (s) out.push({ s: s + 40, name: r.name, kind: 'route', id: r.id, p: r.flat[0], sub: fmtKm(r.km) + ' ק"מ' }); }
    if (HER && !fltOn()) for (const h of HER.list) { if (!herShown(h)) continue; const s = Math.max(best(h.nn), h.hn === h.nn ? 0 : best(h.hn)); if (s) out.push({ s: s + (h.c === 0 ? 2 : 4), name: h.h + (h.c === 0 ? ' (?)' : ''), kind: 'her', id: h.id, p: h.p, sub: h.r, d: hav(c, h.p) / 1000 }); }
    if (IDX) {
      const K = IDX.k, E = IDX.e, N = IDX.n, flt = fltOn();
      for (let i = 0; i < E.length; i++) {
        const n = N[i]; if (!n || flt && !fltPass(i, c)) continue; const s = best(n); if (!s) continue;
        const e = E[i], d = hav(c, [e[2], e[3]]) / 1000;
        out.push({ s: s + (KW[K[e[1]]] || 0) + (e[1] < 8 && e[4] ? Math.min(6, Math.log10(e[4] + 1)) : 0) + sizeW(K[e[1]], e[4]) - Math.min(10, d / 30), name: e[0], kind: K[e[1]], p: [e[2], e[3]], x: e[4], d });
      }
    }
    if (STR && !co && !fltOn() && !road) { const ref = inMap(state.pos) && Date.now() - (state.fixT || 0) < 600000 ? state.pos : c; let A = findAddr(raw, ref); if (!A.length && !out.length) { const m0 = addrMiss; for (const v of [wordsToNum(q), heKeys(String(raw).trim())]) if (v && !A.length) A = findAddr(v, ref); if (!A.length) addrMiss = m0; } const whole = out.some(o => o.s > 115 && o.kind !== 'route'); for (const a of A) out.push({ ...a, s: a.s - (whole ? 150 : 0), maybe: a.soft }); }      // the whole name of a place stands before a street with the same words
    if (!co && !fltOn() && STR && IDX && (!out.length || out.every(o => o.soft))) out.push(...inTown(q));
    if (!co && !road && out.length < 3 && q.length >= 3) {      // little or nothing: what is close to it, in letters or in sound, and businesses by kind and town
      const had = new Set(out.map(o => o.name + '|' + (o.p || [])[0])), low = out.length ? Math.min(...out.map(o => o.s)) : 99; let F = fuzzy(q, c, fltOn());
      for (const v of Q.slice(1)) if (!F.length || F[0].f < 0.8) { const G = fuzzy(v[0], c, fltOn()); if (G.length && (!F.length || G[0].f > F[0].f + 0.05)) F = G; }
      if (out.length) { const guess = out.every(o => o.soft), hi = Math.max(...out.map(o => o.s)); F = F.filter(o => o.f >= 0.75).map(o => ({ ...o, s: guess && o.f >= 0.75 && !/(^| )\d+( |$)/.test(q) ? hi + o.s : Math.min(o.s, low - 1), maybe: 0 })); }      // an address that was itself a guess stands behind a place that holds every word
      for (const o of F) if (!had.has(o.name + '|' + o.p[0])) out.push(o);
    }
    return out.sort((a, b) => b.s - a.s).slice(0, 30);
  }
  // ---------- street addresses ----------
  // streets.json: the named streets of the open map, by town (tools/streets.py). It is part of the app's own files, so it is there with no reception too.
  // houses.json: the house numbers the map holds. A bigger file: fetched when a number is first asked for, and kept on the device from then on.
  let STR = null, strP = null, HOU = null, houP = null;
  const fold = s => s.replace(/יי/g, 'י').replace(/וו/g, 'ו');              // "קריית" and "קרית" are one name to whoever types it
  const ensureStreets = () => strP || (strP = getJSON(BASE + 'streets.json').then(d => { try { STR = d && d.v === 1 && Array.isArray(d.g) && Array.isArray(d.c) && Array.isArray(d.n) ? prepStreets(d) : null; } catch (e) { STR = null; } if (!STR) strP = null; return STR; }));
  function prepStreets(d) {
    const towns = d.c.map(name => { const n = fold(nrm(name)); return { name: String(name), n, t: n.split(' '), s: [], p: null }; }), S = [];
    for (const g of d.g) {
      const T = towns[g[0]], f = g[3]; T.p = [g[1] / 1e5, g[2] / 1e5];
      for (let k = 0; k < f.length; k += 3) { const name = String(d.n[f[k]]), n = fold(nrm(name)); T.s.push(S.length); S.push({ name, n, t: n.split(' '), town: g[0], p: [(g[1] + f[k + 1]) / 1e5, (g[2] + f[k + 2]) / 1e5] }); }
    }
    return { towns, S, hk: String(d.hk || '') };
  }
  function ensureHouses() {
    if (!STR) return Promise.resolve(null);
    return houP || (houP = (async () => {
      const url = BASE + 'houses.json?hk=' + encodeURIComponent(STR.hk); let d = null;
      try {
        const c = await caches.open('masei-data-1'), hit = await c.match(url);
        if (hit) d = await hit.json();
        else { const r = await fetch(url); if (r.ok) { d = await r.clone().json(); for (const k of await c.keys()) if (/houses\.json/.test(k.url)) await c.delete(k); await c.put(url, r); } }
      } catch (e) { d = d || await getJSON(url); }
      HOU = d && d.v === 1 && d.hk === STR.hk && Array.isArray(d.h) && d.h.length === STR.S.length ? d.h : null;
      if (!HOU) houP = null;
      return HOU;
    })());
  }
  const ADDR_SKIP = ['רחוב', 'רח', 'מספר', 'מס'], ST_GEN = ['שדרות', 'שד', 'דרך', 'סמטת', 'סמטה', 'כיכר', 'משעול'];
  const NUM_RE = /^\d{1,4}[א-ת]?$/;
  function houseAt(si, num) {                         // where the map puts this number on this street: [point, 1] exact, [point, 2, n] the nearest number it holds, or null
    const hh = HOU && HOU[si]; if (!hh || !num) return null;
    const s = STR.S[si], at = k => [+(s.p[0] + hh[k + 1] / 1e5).toFixed(6), +(s.p[1] + hh[k + 2] / 1e5).toFixed(6)], want = parseInt(num, 10);
    let near = -1, nd = 1e9;
    for (let k = 0; k < hh.length; k += 3) {
      if (String(hh[k]) === num) return [at(k), 1];
      const v = parseInt(hh[k], 10), d = Math.abs(v - want) + (v % 2 === want % 2 ? 0 : 0.5); if (d < nd) { nd = d; near = k; }
    }
    return near >= 0 && nd <= 12 ? [at(near), 2, String(hh[near])] : null;
  }
  let addrMiss = null;                               // the last search read as an address that the map does not hold: { town, p } when its town was recognised
  function findAddr(raw, ref) {
    addrMiss = null;
    if (!STR) return [];
    const q = fold(nrm(raw)).replace(/(^| )(דירה|קומה|כניסה) [0-9א-ת]{1,3}(?= |$)/g, ' ').trim(); if (!/[א-ת]{2}/.test(q)) return [];          // "דירה 4" is not part of where the house is
    const toks = q.split(' ').filter(x => x && !ADDR_SKIP.includes(x)); let num = null;
    const ni = toks.findIndex(x => NUM_RE.test(x)); if (ni >= 0) { num = toks[ni]; toks.splice(ni, 1); }
    if (!toks.length || toks.length > 8) return [];
    // every stretch of the words that is a town's name, whole or (two words and more) its beginning, or the beginning of its last word while it is still being typed
    const spans = [];
    STR.towns.forEach((T, ti) => {
      for (let i = 0; i < toks.length; i++) {
        let k = 0; while (k < T.t.length && i + k < toks.length && toks[i + k] === T.t[k]) k++;
        const typing = k < T.t.length && i + k === toks.length - 1 && toks[i + k].length >= 2 && T.t[k].startsWith(toks[i + k]);
        const len = typing ? k + 1 : k, whole = !typing && k === T.t.length;
        if (!(whole || (len >= 2) || (typing && len === 1 && T.t.length === 1 && toks[i].length >= 3))) continue;
        if (len >= toks.length) continue;            // nothing would be left for the street
        spans.push({ ti, i, len, w: (whole ? 3 : typing ? 1 : 2) + len });
      }
    });
    if (!spans.length) STR.towns.forEach((T, ti) => {      // no town was read: one wrong letter in a town's name is forgiven
      const L = T.t.length; if (L >= toks.length) return;
      for (let i = 0; i + L <= toks.length; i++) { let ok = true, soft = 0; for (let k = 0; k < L && ok; k++) { const a = toks[i + k], b = T.t[k]; if (a !== b) { if (a.length >= 4 && lev1(a, b)) soft++; else ok = false; } } if (ok && soft === 1) spans.push({ ti, i, len: L, w: 1 + L, soft: 1 }); }
    });
    const out = new Map(); let softA = spans.length > 0 && spans.every(x => x.soft);
    const score = (s, st, phrase) => {
      if (s.n === phrase) return 100;
      if (ST_GEN.includes(s.t[0]) && s.t.slice(1).join(' ') === phrase) return 94;
      if (s.n.startsWith(phrase + ' ')) return 84;
      const eq = (w, x) => w === x || (w.length > 2 && 'הבלמושכ'.includes(w[0]) && w.slice(1) === x);
      if (st.every(x => s.t.some(w => eq(w, x)))) return 72 - Math.min(12, (s.t.length - st.length) * 4);
      if (st.every((x, i) => s.t.some(w => eq(w, x) || (i === st.length - 1 && x.length >= 2 && w.startsWith(x))))) return 52 - Math.min(10, s.n.length / 6);
      return 0;
    };
    const take = (si, sc0, townW) => {
      const s = STR.S[si], d = hav(ref, s.p) / 1000, key = si;
      const v = townW ? 200 + townW * 10 + sc0 : (num ? 110 : 22) + sc0 / (num ? 1 : 4) - Math.min(30, d / 3);
      if (!out.has(key) || out.get(key).s < v) out.set(key, { s: v, si, d });
    };
    for (const sp of spans) {
      const st = toks.slice(0, sp.i).concat(toks.slice(sp.i + sp.len)), phrase = st.join(' ');
      for (const si of STR.towns[sp.ti].s) { const v = score(STR.S[si], st, phrase); if (v) take(si, v, sp.w); }
    }
    if (!out.size || !spans.length) { const phrase = toks.join(' '); for (let si = 0; si < STR.S.length; si++) { const v = score(STR.S[si], toks, phrase); if (v >= (num ? 52 : 72)) take(si, v, 0); } }
    if (!out.size && spans.length && toks.join('').length >= 4) {      // nothing: one wrong letter in a word of the street is forgiven, inside the town that was named
      const near = (s, st) => st.every(x => s.t.some(w => w === x || (x.length >= 4 && lev1(x, w))));
      for (const sp of spans) { const st = toks.slice(0, sp.i).concat(toks.slice(sp.i + sp.len)); for (const si of STR.towns[sp.ti].s) if (near(STR.S[si], st)) { take(si, 40, sp.w); softA = true; } }
    }
    if (!out.size) { const sp = spans.slice().sort((a, b) => b.w - a.w)[0]; if (sp || num) addrMiss = sp ? { town: STR.towns[sp.ti].name, p: STR.towns[sp.ti].p } : {}; return []; }
    let list = [...out.values()].sort((a, b) => b.s - a.s); const top = list[0].s;
    if (spans.length) list = list.filter(o => o.s >= top - 22);          // beside an exact street, a street that only shares a word is noise
    return list.slice(0, spans.length ? 8 : 5).map(o => {
      const s = STR.S[o.si], T = STR.towns[s.town], h = houseAt(o.si, num);
      return { s: o.s, name: s.name + (num ? ' ' + num : ''), kind: 'addr', soft: softA ? 1 : 0, p: h ? h[0] : s.p, sub: T.name, d: o.d, addr: { st: s.name, town: T.name, num: num || '', ex: h ? h[1] : 0, near: h && h[2] ? h[2] : '', nh: num && !HOU ? 1 : 0 } };
    });
  }
  const addrText = a => (a.st + (a.num ? ' ' + a.num : '') + ' ' + a.town).slice(0, 120);
  const okAddr = a => !!a && typeof a.st === 'string' && typeof a.town === 'string' && a.st.length < 80 && a.town.length < 60 ? { st: a.st, town: a.town, num: NUM_RE.test(String(a.num || '')) ? String(a.num) : '', ex: a.ex === 1 || a.ex === 2 ? a.ex : 0, near: NUM_RE.test(String(a.near || '')) ? String(a.near) : '', nh: a.nh ? 1 : 0 } : null;
  const wazeTo = (p, q) => 'https://waze.com/ul?' + (q ? 'q=' + encodeURIComponent(q) + '&' : '') + `ll=${(+p[1]).toFixed(5)}%2C${(+p[0]).toFixed(5)}&navigate=yes`;
  const GENERIC = ['נחל', 'הר', 'עין', 'יער', 'מדבר', 'חוף', 'מעלה', 'שמורת', 'חניון', 'מצפה', 'מצפור', 'חורבת', 'בור', 'באר', 'גבעת', 'רמת', 'עמק', 'בקעת', 'כביש', 'דרך', 'ציר', 'שביל', 'פארק', 'לילה', 'טבע', 'לאומי'];
  const CATS = [['מעיינות ומים', ['spring', 'well', 'water']], ['חניוני לילה', ['camp']], ['לינה', ['lodge']], ['אוכל', ['food']], ['דלק', ['fuel']], ['מכולת', ['shop']], ['תצפיות', ['view']], ['מערות', ['cave']], ['עתיקות', ['ruins', 'fort']], ['צמיגים', ['garage']], ['בית מרקחת', ['pharm']]];
  // ---------- filters: what people narrow a search by. flags.json (tools/flags.py) says for every entry whether a vehicle gets near it, whose ground it is on, and what is known about it.
  let FL = null, flP = null;
  const ensureFl = () => flP || (flP = Promise.all([getJSON(BASE + 'flags.json'), ensureIdx()]).then(([j, x]) => { FL = j && x && j.n === x.n0 && j.a.length === j.n && j.b.length === j.n ? j : null; if (!FL) flP = null; return FL; }));
  const FK = [['מעיינות ומים', ['spring', 'well', 'water', 'waterfall', 'lake']], ['חניוני לילה', ['camp', 'hut']], ['לינה: מלון, צימר', ['lodge']], ['אוכל', ['food']], ['מכולת וסופר', ['shop']], ['בית מרקחת', ['pharm']], ['צמיגים ומוסך', ['garage']], ['בתי כנסת', ['syn']], ['פיקניק', ['picnic']], ['תצפיות ופסגות', ['view', 'peak']], ['עתיקות', ['ruins', 'fort']], ['מערות', ['cave']], ['קברים', ['tomb']], ['אנדרטאות', ['memorial']], ['נחלים', ['wadi', 'river']], ['מעלות', ['track', 'pass'], e => IDX.k[e[1]] === 'pass' || /^מעל[הות]/.test(e[0])], ['צירים ודרכי עפר', ['track'], e => !/^מעל[הות]/.test(e[0])], ['עצים', ['tree']], ['שבילי הליכה', ['trail']], ['אופניים', ['bike']], ['שמורות ויערות', ['reserve', 'forest']], ['חופים', ['beach']], ['יישובים', ['city', 'town', 'village', 'hamlet', 'farm', 'isolated_dwelling']], ['דלק', ['fuel']], ['בתי חולים', ['hospital']]];
  const FW = [['', 'לא משנה'], ['car', 'כל רכב'], ['4x4', '4X4']], FD = [[0, 'כל הארץ'], [10, '10 ק"מ'], [30, '30 ק"מ'], [60, '60 ק"מ']];
  const FB = [['nomil', 'לא בשטח אש'], ['nores', 'מחוץ לשמורה'], ['text', 'יש הסבר על המקום'], ['story', 'יש סיפור שלנו'], ['water', 'מי שתייה'], ['free', 'בלי תשלום'], ['kosher', 'אוכל כשר']];
  const FG = [['', 'לא משנה'], ['2', 'קלה: עד 2'], ['3', 'בינונית: 3'], ['4', 'קשה: 4 ו-5'], ['0', 'בלי דירוג']];
  // how hard a named dirt road is: the hardest grade that the open map gives it, 0 when it gives none
  function gradeOfE(e) { const n = e[0]; if (TER && !TER.gradeOf) { TER.gradeOf = new Map(); for (const t of TER.tracks) if (t.name && (TER.gradeOf.get(t.name) || 0) < t.g) TER.gradeOf.set(t.name, t.g); } return Math.max((TER && TER.gradeOf.get(n)) || 0, (LN && (lineOf(n, [e[2], e[3]]) || {}).gr) || 0); }
  const flt0 = () => ({ k: [], w: '', d: 0, f: [], g: '', r: '' }); state.flt = flt0();
  const fltN = () => state.flt.k.length + (state.flt.w ? 1 : 0) + (state.flt.d ? 1 : 0) + (state.flt.g ? 1 : 0) + (state.flt.r ? 1 : 0) + state.flt.f.length, fltOn = () => !!FL && fltN() > 0;
  const fltFrom = () => freshPos(600000) ? state.pos : map.getCenter().toArray();
  function fltPass(i) {
    const F = state.flt, e = IDX.e[i], own = i >= IDX.n0, a = own ? 1 : parseInt(FL.a[i], 36), b = own ? 0 : parseInt(FL.b[i], 36), w = a % 3, has = k => F.f.includes(k);
    if (F.k.length) { if (!F.ks) F.ks = new Set(F.k.flatMap(x => FK[x][1]).map(k => IDX.k.indexOf(k))); if (!F.ks.has(e[1]) || !F.k.some(x => FK[x][1].includes(IDX.k[e[1]]) && (!FK[x][2] || FK[x][2](e)))) return false; }
    if (F.r) { const v = rateOf([e[2], e[3]]); if (!v || v < (F.r === '4' ? 3.95 : 2.95)) return false; }
    if (F.g) { if (!/^(track|pass)$/.test(IDX.k[e[1]])) return false; const g = gradeOfE(e); if (F.g === '0' ? g : F.g === '2' ? !g || g > 2 : F.g === '3' ? g !== 3 : g < 4) return false; }
    if (F.w === 'car' && w !== 1 || F.w === '4x4' && !w) return false;
    if (has('nomil') && Math.floor(a / 3) % 2 || has('nores') && a >= 6 || has('text') && !(b & 1) || has('free') && !(b & 2) || has('water') && !(b & 4) || has('story') && !(b & 8) || has('kosher') && !(own && (IDX.sv.get(e[2] + ',' + e[3] + '|' + e[0]) || {}).ko)) return false;
    return !F.d || hav(F.at || (F.at = fltFrom()), [e[2], e[3]]) <= F.d * 1000;
  }
  function fltList(n) { const at = fltFrom(), out = []; state.flt.at = at; for (let i = 0; i < IDX.e.length; i++) if (IDX.e[i][0] && fltPass(i)) { const e = IDX.e[i]; out.push({ name: e[0], kind: IDX.k[e[1]], p: [e[2], e[3]], x: e[4], d: hav(at, [e[2], e[3]]) / 1000 }); } out.sort((a, b) => a.d - b.d); return { all: out.length, list: n ? out.slice(0, n) : out }; }
  const fltText = () => { const F = state.flt; return [...F.k.map(i => FK[i][0]), F.w ? (F.w === 'car' ? 'כל רכב מגיע' : '4X4 מגיע') : '', F.d ? 'עד ' + F.d + ' ק"מ' : '', F.g ? 'עבירות: ' + FG.find(x => x[0] === F.g)[1] : '', F.r ? 'דירוג ' + F.r + ' ומעלה' : '', ...F.f.map(k => FB.find(x => x[0] === k)[1])].filter(Boolean).join(' · '); };
  function fltView() {
    cur = fltView; const F = state.flt, on = (b, act, v, t) => `<button class="opt${b ? ' on' : ''}" aria-pressed="${!!b}" data-act="${act}" data-v="${v}">${t}</button>`;
    if (!FL) { view.innerHTML = '<button class="back" data-act="fltback">› חזרה לחיפוש</button><h2>סינון</h2><p class="sub">טוען…</p>'; Promise.all([ensureFl(), ensureTerrain(), ensureLn()]).then(([x]) => { if (cur !== fltView) return; x ? fltView() : (view.innerHTML += '<p class="note">הסינון לא נטען. מנסים שוב כשיש קליטה.</p>'); }); snap(wide() ? 'half' : 'full'); return; }
    const n = fltN() ? fltList(1).all : 0, y = view.scrollTop;
    view.innerHTML = `<button class="back" data-act="fltback">› חזרה לחיפוש</button><h2>סינון</h2>
      <h3>מה מחפשים?</h3><div class="cats fixk">${FK.map((x, i) => on(F.k.includes(i), 'fltk', i, x[0])).join('')}</div>
      <h3>איזה רכב מגיע?</h3><div class="cats fixk">${FW.map(x => on(F.w === x[0], 'fltw', x[0], x[1])).join('')}</div><p class="sub">לפי דרך שהמפה הפתוחה מראה עד 250 מטר מהמקום.</p>
      <h3>עבירות: כמה קשה הדרך?</h3><div class="cats fixk">${FG.map(x => on(F.g === x[0], 'fltg', x[0], x[1])).join('')}</div><p class="sub">למעלות ולדרכי עפר עם שם. לפי מתנדבי המפה הפתוחה, ולא נבדק.</p>
      <h3>דירוג של מטיילים</h3><div class="cats fixk">${[['', 'לא משנה'], ['3', '3 כוכבים ומעלה'], ['4', '4 כוכבים ומעלה']].map(x => on((F.r || '') === x[0], 'fltr', x[0], x[1])).join('')}</div><p class="sub">דירוג של משתמשים רשומים במסעי. זה חדש, ולכן עוד מעט מקומות מדורגים. מדרגים בכרטיס של המקום.</p>
      <h3>כמה רחוק ${freshPos(600000) ? 'ממני' : 'ממרכז המפה'}?</h3><div class="cats fixk">${FD.map(x => on(F.d === x[0], 'fltd', x[0], x[1])).join('')}</div>
      <h3>ועוד</h3><div class="cats fixk">${FB.map(x => on(F.f.includes(x[0]), 'fltf', x[0], x[1])).join('')}</div>
      <div class="fltgo">${fltN() ? `<button class="cta" data-act="fltgo"${n ? '' : ' disabled'}>${n ? 'להציג ' + plural(n, 'מקום אחד', 'מקומות') : 'אין מקום כזה. מורידים משהו מהסינון'}</button><button class="btn2 quiet" data-act="fltclr">ניקוי הסינון</button>${n || F.k.length !== 1 ? '' : gMore(FK[F.k[0]][1])}` : '<p class="note">בוחרים לפחות דבר אחד. אפשר גם כמה יחד.</p>'}</div>
      <p class="note">"בלי תשלום", "מי שתייה" ו"אוכל כשר" מופיעים רק במקום שמישהו כתב את זה במפה הפתוחה. מקום שלא מופיע כאן יכול להיות גם הוא חינמי או עם מים. מחפשים מסלול לפי אורך וקושי? <button class="lnk" data-act="routes">לרשימת המסלולים</button></p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = y;
  }
  // ---------- a subject on the map: climbs, trees, lookouts, food... chosen from the map's settings (kept), or everything that the filter found (until it is closed)
  const FKNO = ['יישובים', 'שמורות ויערות', 'נחלים'];
  const topicsOn = () => strs('masei.topics').filter(x => FK.some(k => k[0] === x));
  let topicF = null;
  const ofKinds = (ks, f) => { const S = new Set(ks.map(k => IDX.k.indexOf(k))), o = []; for (let i = 0; i < IDX.e.length; i++) if (IDX.e[i][0] && S.has(IDX.e[i][1]) && (!f || f(IDX.e[i]))) o.push(i); return o; };
  async function topicDraw() {
    const on = topicsOn(); if ((on.length || topicF) && !IDX) await ensureIdx(); if (!IDX && (on.length || topicF)) return;
    const ix = topicF ? topicF.ix : [...new Set(on.flatMap(n => { const k = FK.find(x => x[0] === n); return ofKinds(k[1], k[2]); }))];
    topicFC = fc(ix.map(i => ({ type: 'Feature', properties: { i, n: dn(IDX.e[i][0], IDX.k[IDX.e[i][1]]) }, geometry: { type: 'Point', coordinates: [IDX.e[i][2], IDX.e[i][3]] } })));
    const g = map.getSource('topic'); if (g) g.setData(topicFC); const b = $('#topicBar'); if (!b) return;
    b.hidden = !ix.length; b.innerHTML = ix.length ? `<span>${esc(topicF ? topicF.t : on.join(', '))} · ${ix.length.toLocaleString('he-IL')}</span><button data-topic="off" aria-label="להוריד מהמפה: ${esc(topicF ? topicF.t : on.join(', '))}">×</button>` : '';
  }
  function topicOff() { if (topicF) topicF = null; else LS.set('masei.topics', []); topicDraw(); if (cur === settingsView) settingsView(); }
  function topicFrom(cat) {                          // what the list shows now, on the map
    const F = state.flt, c = cat != null ? CATS[cat] : null, ix = []; if (c) ix.push(...ofKinds(c[1])); else { F.at = fltFrom(); for (let i = 0; i < IDX.e.length; i++) if (IDX.e[i][0] && fltPass(i)) ix.push(i); }
    if (!ix.length) return; topicF = { t: c ? c[0] : fltText(), ix }; topicDraw(); document.body.classList.remove('searching'); qEl.blur(); snap('peek');
    const at = fltFrom(), near = ix.map(i => [hav(at, [IDX.e[i][2], IDX.e[i][3]]), IDX.e[i]]).sort((a, b) => a[0] - b[0]).slice(0, 12).map(x => x[1]); map.fitBounds([[Math.min(...near.map(e => e[2])), Math.min(...near.map(e => e[3]))], [Math.max(...near.map(e => e[2])), Math.max(...near.map(e => e[3]))]], { padding: { top: 150, left: 50, right: 70, bottom: wide() ? 60 : Math.round(innerHeight * .35) }, maxZoom: 14, duration: 800 });
  }
  function topicTap(pt) {                            // true when a dot of a subject, or a bunch of them, was touched
    const f = feats([[pt.x - 14, pt.y - 14], [pt.x + 14, pt.y + 14]], /^topic/)[0]; if (!f) return false; const P = f.properties;
    if (P.cluster) { map.easeTo({ center: f.geometry.coordinates, zoom: Math.min(14, map.getZoom() + 2.2) }); return true; }
    const e = IDX && IDX.e[P.i]; if (!e) return false; openPlace({ name: e[0], kind: IDX.k[e[1]], p: [e[2], e[3]], x: e[4] }); return true;
  }
  function fltShow() { const q = qEl.value.trim(); document.body.classList.add('searching'); if (q) return runSearch(); const r = fltList(60); searchView(r.list, `${plural(r.all, 'מקום אחד', 'מקומות')}${r.all > 60 ? ', ואלה 60 הקרובים' : ''}, מהקרוב לרחוק.`); }
  function nearest(kinds, from, n = 25) {
    const K = IDX.k, set = new Set(kinds.map(k => K.indexOf(k))), out = [];
    for (const e of IDX.e) if (set.has(e[1])) out.push({ name: e[0], kind: K[e[1]], p: [e[2], e[3]], x: e[4], d: hav(from, [e[2], e[3]]) / 1000 });
    return out.sort((a, b) => a.d - b.d).slice(0, n);
  }
  // Named dirt roads from the map: climbs ("מעלה"), axes ("ציר") and other tracks with a name. The grade is the hardest one the map gives the road.
  function climbsView(got) {
    cur = climbsView;
    const head = backTo() + '<h2>מעלות וצירים</h2>';
    if (!IDX || !TER || !(LN || got === 1)) { view.innerHTML = head + '<p class="sub">טוען…</p>'; snap(wide() ? 'half' : 'full'); return Promise.all([ensureIdx(), ensureTerrain(), ensureLn()]).then(() => { if (cur === climbsView) (IDX && TER ? climbsView(1) : (view.innerHTML = head + '<p class="note">רשימת המקומות לא נטענה.</p>')); }); }
    if (TER && !TER.gradeOf) { TER.gradeOf = new Map(); for (const t of TER.tracks) if (t.name && (TER.gradeOf.get(t.name) || 0) < t.g) TER.gradeOf.set(t.name, t.g); }
    const c = map.getCenter().toArray(), g = n => (TER && TER.gradeOf.get(n)) || 0;
    const all = nearest(['track'], c, 4000).filter(x => x.name).filter(x => { const l = lineOf(x.name, x.p); return l ? l.km >= 0.8 || /^(מעלה|ציר) /.test(x.name) : !LN || !!clOf(x.name, x.p); }).map(x => ({ ...x, g: Math.max(g(x.name), (lineOf(x.name, x.p) || {}).gr || 0) }));
    { const has = new Set(all.map(x => x.name)); for (const n of Object.keys(CLM)) if (!has.has(n) && CLM[n].p) all.push({ name: n, kind: 'track', p: CLM[n].p, d: hav(c, CLM[n].p) / 1000, g: g(n) }); all.sort((a, b) => a.d - b.d); }      // a climb our people told about is here also when the map holds only its name
    const F = state.climbHard || '', ours = x => !!clOf(x.name, (lineOf(x.name, x.p) || {}).c || x.p), nOurs = all.filter(ours).length, list = all.filter(x => F === 'hard' ? x.g >= 4 : F === 'ours' ? ours(x) : true).slice(0, 40);
    results = list.map(x => ({ name: x.name, kind: 'track', p: x.p, x: x.x }));
    view.innerHTML = head + `<p class="sub">דרכים עם שם, מהמפה הפתוחה. כל אחת נפתחת כמסלול, עם כניסה ויציאה. הקרובות למרכז המפה מופיעות ראשונות. הדירוג הוא של מתנדבי המפה, ואף אחד לא בדק אותו.</p>
      <div class="seg" role="radiogroup" aria-label="סינון">${[['', 'הכול', 'climbsall']].concat(nOurs ? [['ours', 'עברנו שם', 'climbsours']] : [], [['hard', 'דירוג 4 ו-5', 'climbshard']]).map(a => `<button role="radio" aria-checked="${F === a[0]}" class="${F === a[0] ? 'on' : ''}" data-act="${a[2]}">${a[1]}</button>`).join('')}</div>${F === 'ours' ? '<p class="note">מה שאנשי העמותה סיפרו: באיזה רכב עברו, מתי, ומה היה בדרך. דרך משתנה אחרי כל גשם.</p>' : ''}
      ${list.length ? `<ul class="list">${list.map((x, i) => `<li><button class="row" data-go="${i}">${kindIcon('track')}<span><b>${esc(x.name)}</b><small>${fmtD(x.d)} ממרכז המפה${x.x ? ' · ' + fmtD(x.x) : ''}</small>
        ${(() => { const l = lineOf(x.name, x.p), q = l ? l.c : x.p, c = clOf(x.name, q), v = passOf('p:' + (+q[1]).toFixed(3) + ',' + (+q[0]).toFixed(3)), ob = c ? c.o || [] : v ? v[4].slice(0, 3).map(a => a[0]) : [], b = [c ? '<i class="bd ours">עברנו שם</i>' : '', x.g ? `<i class="bd ${x.g >= 3 ? 'g' + x.g : ''}">דירוג ${x.g}</i>` : ''].concat(ob.slice(0, 3).map(i => POB[i] ? `<i class="bd">${POB[i]}</i>` : '')).filter(Boolean); return b.length ? `<span class="bds">${b.join('')}</span>` : ''; })()}</span><span class="chev">‹</span></button></li>`).join('')}</ul>` : '<p class="note">לא נמצאו דרכים כאלה.</p>'}`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  const qEl = $('#q');
  const RECENT = 'חיפושים אחרונים';
  function searchView(list, title, cat, miss) {
    cur = () => searchView(list, title, cat, miss); results = list || [];
    const q = qEl.value.trim(), wz = q && !FRAMED && /[א-ת]{2}/.test(q) ? `<a class="btn2" target="_blank" rel="noopener" href="https://waze.com/ul?q=${encodeURIComponent(q.slice(0, 120))}&navigate=yes">חיפוש "${esc(q.slice(0, 40))}" ב-Waze</a>` : '';
    const fb = `<button class="opt flt${fltN() ? ' on' : ''}" data-act="flt"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg>סינון${fltN() ? ' · ' + fltN() : ''}</button>`;
    view.innerHTML = `<div class="cats">${fb}${CATS.map((c, i) => `<button class="opt${i === cat ? ' on' : ''}" data-cat="${i}">${c[0]}</button>`).join('')}</div>${fltN() ? `<p class="sub fltline"><b>מסונן:</b> ${esc(fltText())} <button class="lnk" data-act="fltclr">ניקוי</button></p>` : ''}${title ? `<p class="sub">${title}</p>` : ''}${results.length && (cat != null || fltOn() && !q) ? `<button class="btn2" data-act="topicmap"${cat != null ? ` data-v="${cat}"` : ''}>להציג על המפה</button>` : ''}${gMore(cat != null ? CATS[cat][1] : state.flt.k.length === 1 ? FK[state.flt.k[0]][1] : null)}` +
      (results.length ? `<ul class="list">${results.map((r, i) => `<li><button class="row" data-go="${i}">${kindIcon(r.kind)}<span><b>${esc(dn(r.name, r.kind))}</b>
        <small>${[(v => v && v.t && r.kind !== 'fuel' ? esc(v.t) + (v.ad ? ' · ' + esc(v.ad) : '') : r.name && r.kind !== 'fuel' ? KHE[r.kind] : '')(svOf(r)), LINEK[r.kind] && ROADK[r.kind] && r.x ? fmtD(r.x) : '', r.sub ? esc(String(r.sub).slice(0, 80)) : '', (v => v ? '★ ' + v[0].toFixed(1) : '')(r.p && rateAll(r.p)), r.d != null ? fmtD(r.d) + (fltN() && !q && freshPos(600000) ? ' מכם' : ' ממרכז המפה') : '', stFor(r) ? 'סיפור' : '', (v => v && (v.no || v.y && v.y < new Date().getFullYear() - 2) ? 'לא בטוח שפעיל' : '')(r.p && svOf(r))].filter(Boolean).join(' · ')}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`
        : q && fltOn() ? `<p class="note">אין "${esc(q)}" בתוך הסינון שבחרתם.</p><button class="btn2" data-act="fltclr">לחפש בלי הסינון</button>` : q ? `<p class="note">לא מצאתי את "${esc(q)}". אפשר לנסות שם קצר יותר. אפשר גם להחזיק אצבע על המפה, ולקבל נקודת ציון לכל מקום.</p>`
          : `<p class="note">מחפשים מסלול, יישוב, מעיין, נחל, חניון לילה, שמורה או דרך.<br>גם כתובת: <b>רחוב, מספר ועיר</b>.<br>אפשר גם להדביק נקודת ציון: <b dir="ltr">224343/579567</b> או <b dir="ltr">31.3078, 35.2558</b>.</p>`) +
      (title === RECENT ? '<button class="btn2 quiet" data-act="recentdel">ניקוי החיפושים האחרונים</button>' : '') +
      (q && !FRAMED && /[א-תa-z]{2}/i.test(q) && !parseCoord(q) ? `<div class="note" style="margin-top:10px"><b>מחפשים עסק מסוים?</b> אצלנו יש רק מה שבמפה הפתוחה ובמאגרים הציבוריים. ל-Waze ולגוגל יש הרבה יותר.<div class="two" style="margin-top:8px"><a class="btn2" target="_blank" rel="noopener" href="https://waze.com/ul?q=${encodeURIComponent(q.slice(0, 120))}">ב-Waze</a><a class="btn2" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q.slice(0, 120))}">ב-Google Maps</a></div></div>` : '') +
      (q && !FRAMED && (miss || !results.length || (results[0] && results[0].maybe)) ? '<button class="btn2 quiet" data-act="fixmiss" style="margin-top:8px">חסר במפה? איך מוסיפים</button>' : '');
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function runSearch() {
    const q = qEl.value.trim(); $('#qx').hidden = false;
    if (q) {
      const again = () => { if (document.body.classList.contains('searching') && qEl.value.trim() === q) runSearch(); };
      if (!STR && /[א-ת]{2}/.test(q)) ensureStreets().then(s => { if (s) again(); });               // street addresses: the list is read once, on the first search
      else if (STR && !HOU && /(^|\s)\d{1,4}[א-ת]?(\s|$)/.test(q) && /[א-ת]{2}/.test(q)) ensureHouses().then(h => { if (h) again(); });      // a house number: the numbers are read once, when there is reception
      const r = find(q), exact = r.some(x => x.name && nrm(x.name) === nrm(q)); let miss = addrMiss && !exact && !r.some(x => x.kind === 'addr') ? addrMiss : null;      // the exact name of a road or a climb is not an address that was missed
      if (r.some(x => x.kind !== 'addr' && (x.f == null || x.f >= 0.78))) miss = null;                    // a place that fits what was written: the town is no answer beside it
      if (miss && miss.town && okP(miss.p) && !r.some(x => x.name === miss.town)) r.unshift({ s: 0, name: miss.town, kind: 'town', p: miss.p, sub: 'העיר שבכתובת' });
      return searchView(r, miss ? `הכתובת הזאת לא נמצאת במפה הפתוחה${miss.town ? ' של ' + esc(miss.town) : ''}. ${FRAMED ? '' : 'אפשר לחפש אותה ב-Waze:'}` : r.length && r[0].maybe ? `לא מצאתי בדיוק "${esc(q)}". הכי קרוב:` : '', undefined, !!miss);
    }
    if (fltOn()) return fltShow();
    const rec = LS.arr('masei.recent').filter(x => typeof x.name === 'string' && okP(x.p)); searchView(rec, rec.length ? RECENT : ''); ideas(rec);
  }
  // Before a word is written: what is near, in one tap, and names that show what can be asked for
  const IDEAS = ['עין עקב', 'מכתש רמון', 'מעלה עקרבים', 'עין גדי', 'נחל פרת', 'החרמון', 'עין יעלה', 'הר ארדון'];
  function ideas(rec) {
    const c = herePos(), at = IDEAS.map(n => IDX ? find(n).find(x => x.p && nrm(x.name) === nrm(n)) : null).filter(x => x && !rec.some(y => y.name === x.name)); if (!IDX) { ensureIdx().then(() => { if (document.body.classList.contains('searching') && !qEl.value.trim() && !fltOn()) runSearch(); }); return; }
    const near = c ? [['spring'], ['view'], ['ruins', 'fort', 'cave']].map(k => nearest(k, c, 8).find(x => x.name)).filter(b => b && b.d <= 40) : [], base = results.length; results = results.concat(near.map(b => ({ s: 0, name: b.name, kind: b.kind, p: b.p, d: b.d })), at.slice(0, 5));
    const row = (x, i, sub) => `<li><button class="row" data-go="${i}">${kindIcon(x.kind)}<span><b>${esc(dn(x.name, x.kind))}</b><small>${sub}</small></span><span class="chev">‹</span></button></li>`, h = `${near.length ? `<h3>קרוב אליכם</h3><ul class="list">${near.map((x, i) => row(x, base + i, (KHE[x.kind] || '') + ' · ' + fmtD(x.d))).join('')}</ul>` : ''}${at.length ? `<h3>רעיונות לחיפוש</h3><ul class="list">${at.slice(0, 5).map((x, i) => row(x, base + near.length + i, KHE[x.kind] || '')).join('')}</ul>` : ''}`;
    const e = document.createElement('div'); e.innerHTML = h; const old = view.querySelector('p.note'); if (!rec.length && old) old.before(e); else view.append(e);
  }
  function closeSearch() { state.flt = flt0(); qEl.value = ''; qEl.blur(); document.body.classList.remove('searching'); $('#qx').hidden = true; setSpot(null); state.sel ? openRoute(state.sel, true) : home(); }
  function go(r) {
    if (!r) return; qEl.blur(); document.body.classList.remove('searching');
    if (r.kind === 'route') return openRoute(r.id);
    const rec = LS.arr('masei.recent').filter(x => typeof x.name === 'string' && okP(x.p) && !(x.name === r.name && x.kind === r.kind)); rec.unshift({ name: r.name, kind: r.kind, p: r.p, x: r.x, id: r.kind === 'her' ? r.id : undefined, sub: r.kind === 'her' || r.kind === 'addr' ? r.sub : undefined, addr: r.kind === 'addr' ? r.addr : undefined }); LS.set('masei.recent', rec.slice(0, 12)); keepSoon(60000);
    if (r.kind === 'her') return ensureHer().then(() => openHer(r.id, false, cur === herView ? 'herlist' : 'results'));
    if (r.kind === 'addr') { const a = okAddr(r.addr); if (!a) return; return openPlace({ name: a.st + (a.num ? ' ' + a.num : ''), kind: 'addr', p: r.p, addr: a, from: 'results' }); }
    const from = cur === climbsView ? 'climbs' : 'results', place = () => openPlace({ name: r.name, kind: r.kind, p: r.p, x: r.x, from });
    if (!ROADK[r.kind] || !r.name) return place();
    const was = cur, open = () => { const it = lineOf(r.name, r.p); return it ? lineOpen(it, from) : place(); };      // a road with a name opens as a route: the whole of it, from end to end
    if (LN) return open(); return ensureLn().then(() => { if (cur === was && !state.nav) open(); });
  }
  qEl.addEventListener('focus', () => { if (state.nav) return qEl.blur(); document.body.classList.add('searching'); runSearch(); ensureIdx().then(() => { if (document.activeElement === qEl && qEl.value.trim()) runSearch(); }); });
  qEl.addEventListener('input', runSearch);
  // Search by voice: the phone's own dictation, where the browser has one. It listens only after a tap, and stops at the end of the sentence. The words are recognised by the maker of the browser, not by us, and the first time says so
  (() => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition, mic = $('#qMic'); if (!SR || FRAMED || window.MaseiHost) return; mic.hidden = false; let rec = null;
    const off = () => { rec = null; mic.classList.remove('on'); mic.setAttribute('aria-pressed', 'false'); qEl.placeholder = 'לאן נוסעים?'; };
    const TYPE = 'החיפוש בקול לא זמין כאן. אפשר ללחוץ על המיקרופון שבמקלדת, או לכתוב.';
    const CMD = /^(?:תנווט|נווט|תנווטי|קח אותי|קחי אותי|אני רוצה לנסוע|אני רוצה להגיע|סע|לנסוע|חפש|תחפש|איפה זה|איפה)(?: לי)?(?: את)?(?: אל)? (?=\S)/;
    const clean = t => { const a = String(t || '').trim().replace(/[.?!]+$/, ''), b = a.replace(CMD, ''); return (a !== b ? b.replace(/^ל(?=[א-ת]{2})/, '') : b).slice(0, 120); };
    mic.onclick = e => {
      e.preventDefault(); e.stopPropagation(); if (state.nav) return; if (rec) { try { rec.stop(); } catch (x) { /* it has just ended */ } return; }
      qEl.blur(); try { rec = new SR(); } catch (x) { rec = null; return toast(TYPE, 5000); }
      rec.lang = 'he-IL'; rec.interimResults = true; rec.maxAlternatives = 1; let last = '', bad = false;
      rec.onresult = ev => { const t = clean([...ev.results].map(x => x[0].transcript).join(' ')); if (!t) return; last = t; qEl.value = t; document.body.classList.add('searching'); runSearch(); };
      rec.onerror = ev => { bad = true; const c = ev.error; if (c !== 'aborted') toast(c === 'not-allowed' ? 'המיקרופון חסום לאתר הזה. מאשרים אותו בהגדרות הדפדפן, או כותבים.' : c === 'network' ? 'חיפוש בקול צריך קליטה. אפשר לכתוב.' : c === 'no-speech' ? 'לא שמענו. לוחצים שוב ואומרים את שם המקום.' : TYPE, 5200); };
      rec.onend = () => { off(); if (!last && !bad) toast('לא שמענו. לוחצים שוב ואומרים את שם המקום.', 4000); else if (last) ensureIdx().then(() => { if (qEl.value === last) runSearch(); }); };
      try { rec.start(); } catch (x) { off(); return toast(TYPE, 5000); }
      mic.classList.add('on'); mic.setAttribute('aria-pressed', 'true'); qEl.value = ''; qEl.placeholder = 'מקשיבים…'; if (!LS.get('masei.micx', 0)) { LS.set('masei.micx', 1); toast('אומרים לאן נוסעים. את הדיבור מזהה השירות של הדפדפן (גוגל או אפל), ולא העמותה. אצלנו הקול לא נשמר.', 7000); }
    };
  })();
  view.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'tkX') { e.preventDefault(); tkSend(); } });
  qEl.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); go(results[0]); } else if (e.key === 'Escape') closeSearch(); });
  $('#qx').onclick = closeSearch;

  // ---------- "found a mistake?": a suggested correction, for whoever runs the app for the nonprofit ----------
  // It goes to the nonprofit's own server; with no reception it waits on the device. By mail, too, for whoever prefers it.
  // Nothing changes in the app until the nonprofit's administrator has checked the suggestion and approved it.
  const FIX_MAIL = 'wayofisrael@gmail.com', FIX_KINDS = ['השם או הכיתוב', 'המיקום על המפה', 'לא קיים בשטח', 'חסר במפה', 'משהו אחר'];
  let fixCtx = null;
  // ---------- the nonprofit's server (0.13): suggestions, drive times and anonymous daily counts; on the published address only ----------
  const SRV = (() => { if (FRAMED) return ''; if (/^(wayofisrael-eng\.github\.io|masei\.wayofisrael\.co\.il)$/.test(location.hostname)) return 'https://2aej9317wf.execute-api.il-central-1.amazonaws.com'; const t = /^(127\.0\.0\.1|localhost)$/.test(location.hostname) ? LS.get('masei.srv.test', '') : ''; return typeof t === 'string' ? t : ''; })();
  let srvBusy = false, outBusy = false;
  async function srvCall(path, body) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), path === '/keep' ? 45000 : 12000);
    try { const r = await fetch(SRV + path, { method: body ? 'POST' : 'GET', headers: body ? { 'content-type': 'application/json' } : {}, body: body ? JSON.stringify((/^\/(pt|pt\/flag|rep|rate|near|keep)$/.test(path) || path === '/ride' && body.me) && regOk() ? Object.assign({}, body, { uid: REG().id, utok: REG().tok }) : body) : undefined, signal: c.signal, credentials: 'omit', referrerPolicy: 'no-referrer' }); if (!r.ok) { const e = new Error('http'); e.code = r.status; throw e; } return await r.json(); }
    finally { clearTimeout(t); }
  }
  // Sent now, or kept and sent when there is reception. true: arrived; false: waits; null: the server refused it.
  async function srvSend(path, body) {
    try { await srvCall(path, body); return true; } catch (e) {
      if (e.code >= 400 && e.code < 500 && e.code !== 429 && e.code !== 408) return null;
      LS.set('masei.out', LS.arr('masei.out').concat([{ path, body, t: Date.now() }]).slice(-30)); return false; }
  }
  async function srvFlush() {
    if (!SRV || outBusy || REST.on || navigator.onLine === false) return; outBusy = true;
    try { for (;;) { const q = LS.arr('masei.out').filter(x => x && /^\/(fix|time|rep|rate|pass|push)$/.test(x.path) && x.body); if (!q.length) { LS.set('masei.out', []); break; }
      try { await srvCall(q[0].path, q[0].body); } catch (e) { if (!(e.code >= 400 && e.code < 500 && e.code !== 429 && e.code !== 408)) break; }
      LS.set('masei.out', LS.arr('masei.out').filter(x => !(x && x.t === q[0].t && x.path === q[0].path))); } } finally { outBusy = false; }
  }
  function srvData() { const d = LS.get('masei.srv', null); return d && typeof d === 'object' ? { t: +d.t || 0, times: d.times && typeof d.times === 'object' ? d.times : {}, notes: Array.isArray(d.notes) ? d.notes.filter(n => n && typeof n.t === 'string') : [], pts: Array.isArray(d.pts) ? d.pts : [], go: Array.isArray(d.go) ? d.go : [], reps: Array.isArray(d.reps) ? d.reps : [], calls: Array.isArray(d.calls) ? d.calls : [], hid: Array.isArray(d.hid) ? d.hid : [], pace: d.pace && typeof d.pace === 'object' ? d.pace : {}, rates: d.rates && typeof d.rates === 'object' ? d.rates : {}, passes: d.passes && typeof d.passes === 'object' ? d.passes : {} } : { t: 0, times: {}, notes: [], pts: [], go: [], reps: [], calls: [], hid: [], rates: {}, passes: {} }; }
  async function srvPull(now) {
    if (!SRV || srvBusy || REST.on || navigator.onLine === false) return; srvFlush(); repFlush(); liveFlush(); cntFlush(); if (Date.now() - keepSt().t > 6 * 36e5) keepSoon(9000); if (!now) { pubFlush(); crewFlush(); }
    if (!now && Date.now() - srvData().t < (document.visibilityState === 'hidden' ? 900e3 : 100e3)) return; srvBusy = true;
    try { const j = await srvCall('/data'); if (j && j.times && Array.isArray(j.notes)) LS.set('masei.srv', { t: Date.now(), times: j.times, notes: j.notes, pts: Array.isArray(j.pts) ? j.pts : [], go: Array.isArray(j.go) ? j.go : [], reps: Array.isArray(j.reps) ? j.reps : [], calls: Array.isArray(j.calls) ? j.calls : [], hid: Array.isArray(j.hid) ? j.hid : [], rates: j.rates && typeof j.rates === 'object' ? j.rates : {}, passes: j.passes && typeof j.passes === 'object' ? j.passes : {}, pace: j.pace && typeof j.pace === 'object' ? j.pace : {} }); refreshData(); usrDraw(); callDraw(); passDraw(); try { newsTick(); } catch (e) { console.warn('news', e); } if (cur === rescuesView && !state.rscId) rescuesView(); } catch (e) { /* the last answer stays */ } finally { srvBusy = false; }
  }
  // Anonymous counting: which thing was used, never who, where or how long. Each thing at most once a day from this phone ('d'), or once a week ('w'), a month ('m') or ever ('1').
  // A drive often starts with no reception, so what could not leave waits here by its name alone, and goes out later.
  function srvCount(e, per) {
    if (!SRV || REST.on || state.opts.count === false) return; const now = new Date(), day = now.toLocaleDateString('en-CA', { timeZone: TZ }), k = LS.obj('masei.cnt');
    const tag = per === 'w' ? 'w' + new Date(Date.parse(day) - new Date(day).getUTCDay() * 864e5).toISOString().slice(0, 10) : per === 'm' ? day.slice(0, 7) : per === '1' ? '1' : day; if (k[e] === tag) return;
    k[e] = tag; LS.set('masei.cnt', k); const Q = cntQ().filter(x => x !== e); if (Q.length < 20) LS.set('masei.cntq', Q.concat(e)); cntFlush();
  }
  const cntQ = () => { const q = LS.get('masei.cntq', []); return Array.isArray(q) ? q.filter(x => typeof x === 'string') : []; };
  let cntBusy = false;
  async function cntFlush() {
    if (!SRV || cntBusy || REST.on || navigator.onLine === false) return; if (state.opts.count === false) return LS.set('masei.cntq', []); cntBusy = true;
    try { for (let e, k = 0; (e = cntQ()[0]) && k < 40; k++) { try { await srvCall('/count', { e }); } catch (x) { if (x.code !== 400) break; } LS.set('masei.cntq', cntQ().filter(y => y !== e)); } } finally { cntBusy = false; }
  }
  function cntOpen() {                               // the opening of the day; the first ever, and where the link stood (our site, our game, a search or a network), by the name of the site alone
    const k = LS.obj('masei.cnt'); if (!k.open && !k.new) { srvCount('new', '1'); let h = ''; try { h = document.referrer ? new URL(document.referrer).hostname : ''; } catch (e) { /* no address */ } const f = /(^|\.)matmon\.wayofisrael\.co\.il$/.test(h) ? 'game' : /(^|\.)wayofisrael\.co\.il$/.test(h) ? 'site' : /(^|\.)(facebook|instagram|fb)\.(com|me)$/.test(h) ? 'social' : /(^|\.)google\./.test(h) ? 'google' : 'link'; srvCount('from-' + f, '1'); }
    srvCount('open'); srvCount('week', 'w'); srvCount('month', 'm'); if (STANDALONE) srvCount('inst', '1');
  }
  const noteHTML = ns => ns.length ? `<p class="note"><b>תיקון שאושר:</b> ${ns.slice(0, 3).map(n => esc(n.t.slice(0, 300))).join(' · ')}</p>` : '';
  const notesOfPlace = pl => noteHTML(srvData().notes.filter(n => !n.rid && okP(n.p) && hav(n.p, pl.p) < 40 && n.name === (pl.title || pl.name)));
  const notesOfRoute = r => noteHTML(srvData().notes.filter(n => n.rid && n.rid === r.id));
  function othersTimes(r) {
    const t = srvData().times[r.id]; if (!t || typeof t !== 'object' || r.mine) return '';
    const o = ME_Q.veh.map(([v, name]) => { const a = t[v]; return Array.isArray(a) && a.length === 3 && a.every(x => isFinite(+x) && +x > 0) && +a[2] >= 3 ? `<b>${durHM(a[0] / 60)}${+a[0] === +a[1] ? '' : ' עד ' + durHM(a[1] / 60)} שעות בתנועה, ${name}</b> (${+a[2]} נסיעות)` : ''; }).filter(Boolean);
    return o.length ? 'נהגים שנסעו כאן עם מסעי: ' + o.join('; ') + '. בלי העצירות.' : '';
  }
  const canShareTime = tr => !!SRV && tr.mov > 0 && tr.cov >= 0.9 && !!tr.veh && state.routes.some(r => r.id === tr.rid && !r.mine && !r.cat);
  async function timeSend() {
    const tr = state.trip; if (!tr || tr.sent || !canShareTime(tr)) return; tr.sent = 1; tripKeep(tr);
    const k = await srvSend('/time', { rid: tr.rid, mov: Math.round(tr.mov), veh: tr.veh });
    toast(k ? 'תודה. הזמן נשלח, ויעזור למי שייסע אחריכם.' : k === false ? 'אין קליטה עכשיו. הזמן יישלח לבד כשתהיה.' : 'השרת לא קיבל את הזמן הזה.', 5200);
    const b = document.getElementById('vehBox'); if (b && state.trip === tr) b.innerHTML = vehHTML(tr);
  }
  async function fixSend() {
    if (!fixCtx || fixCtx.busy || !fixReady()) return; const c = fixCtx; c.busy = true; const btn = view.querySelector('[data-act=fixsend]'); if (btn) { btn.disabled = true; btn.textContent = 'שולח…'; }
    const k = await srvSend('/fix', { k: c.k, what: c.what, name: String(c.name).slice(0, 120), to: c.to, why: c.why, detail: String(c.detail || '').slice(0, 200), ver: APP_V, rid: c.rid || '', p: c.p ? [+(+c.p[0]).toFixed(5), +(+c.p[1]).toFixed(5)] : undefined });
    c.busy = false; if (fixCtx !== c || cur !== fixView) return;
    if (k === null) { fixView(); return toast('השרת לא קיבל את ההצעה. אפשר לשלוח אותה במייל.', 6000); }
    cur = () => fixDone(k); fixDone(k);
  }
  function fixDone(k) {
    view.innerHTML = `<h2>תודה, זה עוזר לכולם</h2><p class="lead2">${k ? 'ההצעה הגיעה לעמותת ידיעת דרך ישראל.' : 'אין קליטה עכשיו. ההצעה שמורה בטלפון, ותישלח לבד כשתהיה.'} ${fixCtx && fixCtx.rs ? 'המנהל יבדוק ויעדכן.' : 'מה שמאושר מופיע אצל כל המשתמשים. אין תשובה אישית: העמותה כולה בהתנדבות.'}</p><button class="cta" data-act="fixback">חזרה</button>`;
    snap('half'); view.scrollTop = 0;
  }
  function fixOpen(ctx) { if (FRAMED || !ctx) return; fixCtx = Object.assign({ k: 0, to: '', why: '', back: cur }, ctx); fixView(); }
  function fixRead() { const c = fixCtx; if (!c) return; const a = $('#fixTo'), b = $('#fixWhy'); if (a) c.to = a.value.trim().slice(0, 120); if (b) c.why = b.value.trim().slice(0, 300); }
  // the same letter to the administrator, for the volunteers and their rescues: a name, a state, to add, to take off
  const RS_KINDS = ['השם או הפרטים לא נכונים', 'הסטטוס השתנה', 'להוסיף מחלץ או חילוץ', 'להסיר שם או סיפור', 'משהו אחר'];
  const RS_ASK = [['איך צריך להיות כתוב?', 'משהו שיעזור לנו לבדוק'], ['מה המצב עכשיו?', 'איך אתם יודעים?'], ['את מי או מה להוסיף?', 'איפה, מתי ומה קרה'], ['את מי או מה להסיר?', 'רוצים להוסיף משהו? לא חובה'], ['מה לשנות?', 'פרטים']];
  function rsFixView() {
    const c = fixCtx, q = RS_ASK[c.k];
    view.innerHTML = `<button class="back" data-act="fixback">› חזרה</button><h2>פנייה למנהל</h2><p class="sub">${esc(c.name)}</p>
      <h3>במה מדובר?</h3><div class="cats fixk" role="radiogroup" aria-label="במה מדובר?">${RS_KINDS.map((x, i) => `<button class="opt${i === c.k ? ' on' : ''}" role="radio" aria-checked="${i === c.k}" data-act="fixk" data-k="${i}">${x}</button>`).join('')}</div>
      <label class="lbl" for="fixTo">${q[0]}</label><input class="field" id="fixTo" maxlength="120" autocomplete="off" value="${esc(c.to)}">
      <label class="lbl" for="fixWhy">${q[1]}</label><textarea class="field" id="fixWhy" rows="3" maxlength="300">${esc(c.why)}</textarea>
      ${SRV ? '<button class="cta" data-act="fixsend">שליחה למנהל</button>' : ''}<a class="${SRV ? 'btn2' : 'cta'}" data-act="fixmail" href="mailto:${FIX_MAIL}">שליחה במייל</a>
      <p class="note">נשלח רק מה שכתוב כאן, בלי הפרטים שלכם. לא כותבים כאן טלפון. המנהל בודק ומעדכן. רוצים תשובה? שולחים במייל.</p><p class="note">רכב תקוע עכשיו? כותבים ללירי, מכפתור החילוץ.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function fixView() {
    const c = fixCtx; if (!c) return home();
    cur = fixView; if (c.rs) return rsFixView();
    view.innerHTML = `<button class="back" data-act="fixback">› חזרה</button><h2>מצאתם טעות?</h2>
      <p class="sub">${esc(c.what)}: <b>${esc(c.name)}</b></p>
      ${c.p && !c.rid ? `<div class="how"><b>טעות במפה עצמה? מתקנים אותה במקור</b><p>המפה של מסעי היא OpenStreetMap, והיא נבנית בידי מתנדבים מכל העולם. כותבים שם הערה על הנקודה, וכל מי שמשתמש במפה הזאת מרוויח. מסעי מקבלת את התיקון בבנייה הבאה של המפה.</p><a class="cta" target="_blank" rel="noopener" href="https://www.openstreetmap.org/note/new#map=17/${(+c.p[1]).toFixed(5)}/${(+c.p[0]).toFixed(5)}">לכתוב הערה במפה הפתוחה</a></div><h3 style="margin-top:18px">טעות במשהו שמסעי כתבה, או תקלה באפליקציה</h3>` : ''}
      <p class="note">העמותה כולה בהתנדבות, ואין כאן שירות לקוחות. קוראים כל הצעה שעוזרת לתקן ולשפר, בלי תשובה אישית.</p><h3>מה לא נכון?</h3><div class="cats fixk" role="radiogroup" aria-label="מה לא נכון?">${FIX_KINDS.map((x, i) => `<button class="opt${i === c.k ? ' on' : ''}" role="radio" aria-checked="${i === c.k}" data-act="fixk" data-k="${i}">${x}</button>`).join('')}</div>
      <label class="lbl" for="fixTo">מה צריך להיות כתוב?</label><input class="field" id="fixTo" maxlength="120" autocomplete="off" value="${esc(c.to)}">
      <label class="lbl" for="fixWhy">איך אתם יודעים? שלט במקום, הייתם שם, גרים שם</label><textarea class="field" id="fixWhy" rows="3" maxlength="300">${esc(c.why)}</textarea>
      ${SRV ? '<button class="cta" data-act="fixsend">שליחה למנהל המערכת</button>' : ''}<a class="${SRV ? 'btn2' : 'cta'}" data-act="fixmail" href="mailto:${FIX_MAIL}"${SRV ? ' style="margin-top:8px"' : ''}>${SRV ? 'לשלוח במייל במקום' : 'שליחה במייל למנהל המערכת'}</a>
      <button class="btn2" data-act="fixcopy" style="margin-top:8px">העתקת ההצעה</button>
      ${SRV ? '<p class="note">נשלח רק מה שכתוב כאן, על איזה פריט מדובר, הנ"צ של הפריט וגרסת מסעי. בלי שם, טלפון או המיקום שלכם. מנהל המערכת בודק, ומה שמאושר מופיע אצל כולם. במייל, העמותה רואה גם את כתובת המייל שלכם.</p>' : `<p class="note">ההצעה נשלחת מתיבת המייל שלכם אל עמותת ידיעת דרך ישראל, עם שם הפריט, הנ"צ שלו וגרסת מסעי. מנהל המערכת בודק ומאשר, ותיקון שאושר נכנס לגרסה הבאה. עד אז שום דבר לא משתנה במפה.</p>`}`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function fixText() {
    const c = fixCtx, g = c.p ? GEO.toITM(c.p[0], c.p[1]).map(Math.round) : null;
    return ['הצעת תיקון במסעי', `${c.what}: ${c.name}`, c.detail || '', `${c.rs ? 'במה מדובר' : 'מה לא נכון'}: ${(c.rs ? RS_KINDS : FIX_KINDS)[c.k]}`, `מה צריך להיות כתוב: ${c.to || '(לא נכתב)'}`, `איך יודעים: ${c.why || '(לא נכתב)'}`,
      g ? `נ"צ: ${g[0]}/${g[1]} (${c.p[1].toFixed(5)}, ${c.p[0].toFixed(5)})` : '', c.p ? `במסעי: ${APP_URL}#p=${c.p[1].toFixed(5)},${c.p[0].toFixed(5)}` : '',
      `גרסה ${APP_V}${state.manifest && state.manifest.built ? ', המפה מ-' + String(state.manifest.built).slice(0, 10) : ''}`].filter(Boolean).join('\n');
  }
  const fixReady = () => { fixRead(); if (fixCtx && (fixCtx.to || fixCtx.why)) return true; toast('כותבים מה צריך להיות כתוב, או איך אתם יודעים. בלי זה אין מה לבדוק.', 5200); return false; };
  const fixOfPlace = pl => pl && okP(pl.p) ? { what: KHE[pl.kind] || 'מקום', name: pl.title || pl.name || 'נקודה', p: pl.p, detail: pl.kind === 'addr' ? `כתובת שחיפשו: ${addrText(pl.addr)}${pl.addr.num ? (pl.addr.ex === 1 ? ' (המספר לפי המפה)' : pl.addr.ex === 2 ? ` (הוצג ליד מספר ${pl.addr.near})` : ' (הוצג אמצע הרחוב)') : ''}` : '' } : null;

  // ---------- "home": one place, kept on this device only ----------
  const HOMEK = { addr: 1, city: 1, town: 1, village: 1, hamlet: 1, farm: 1, isolated_dwelling: 1, grid: 1, point: 1, mine: 1 };
  function getHome() {
    const h = LS.get('masei.home', null); if (!h || typeof h !== 'object' || typeof h.name !== 'string' || !okP(h.p) || !inMap(h.p)) return null;
    const a = h.kind === 'addr' ? okAddr(h.addr) : null;
    return { name: h.name.slice(0, 80), kind: a ? 'addr' : HOMEK[h.kind] && h.kind !== 'addr' ? h.kind : 'point', p: [+h.p[0], +h.p[1]], addr: a };
  }
  function setHome(pl) {
    if (!pl || !okP(pl.p)) return;
    LS.set('masei.home', { name: pl.kind === 'addr' ? pl.name : (pl.title || pl.name || 'הבית'), kind: pl.kind, p: [+pl.p[0].toFixed(6), +pl.p[1].toFixed(6)], addr: pl.kind === 'addr' ? pl.addr : undefined });
    toast(getHome() ? 'נשמר. מעכשיו "הביתה" בדף הבית מוביל לכאן. הכתובת נשמרת במכשיר הזה בלבד.' : 'במכשיר אין מקום לשמור את זה.', 5200); if (cur && state.place === pl) openPlace(pl, true);
  }
  function goHome() { const h = getHome(); if (!h) return; openPlace({ name: h.name, kind: h.kind, p: h.p, addr: h.addr || undefined, from: 'home' }); }

  // ---------- a route from where the phone is to a place: dirt roads to the asphalt, and the road from there ----------
  // Worked out on the device from the road network of the open map, by a rough driving time and not by distance.
  // On the asphalt the app has no traffic, closures or lanes: there it hands the destination to Waze.
  // ---- the hour of arrival learns (0.49): what was expected against what it took, in town, on roads and on dirt. Kept on the phone; from all the drives together only sums reach the server, and come back as one number for each
  const paceLS = () => { const p = LS.obj('masei.pace'); return { k: p.k && typeof p.k === 'object' ? p.k : {}, log: Array.isArray(p.log) ? p.log : [] }; };
  const rushNow = () => { const d = new Date(new Date().toLocaleString('en-US', { timeZone: TZ })), h = d.getHours() + d.getMinutes() / 60; return d.getDay() < 5 && (h >= 7 && h < 9.5 || h >= 15.5 && h < 19); };
  function paceF(k, rush) {                          // one number: 1 is as the map says. A few drives move it a little, many drives decide
    const K = paceLS().k, all = +((srvData().pace || {})[k]) || 1, mix = (q, b) => { const p = q && +q[0] || 0, a = q && +q[1] || 0; return (a + b * 1800) / (p + 1800); }; let f = mix(K[k], Math.max(.7, Math.min(1.5, all)));
    if (rush) f = mix(K[k + 'h'], f); return Math.max(.65, Math.min(1.8, f));
  }
  function paceOn(r, c, lead, lead0, T, tail) {      // c: ROUTER.clock. Sets the line's own times: raw as the map says, tp as learnt
    const h = rushNow(), F = { d: paceF('d', h), t: paceF('t', h), r: paceF('r', h) }, raw = [[0, 0, 'r']], tp = [[0, 0]]; let t = lead, l = 0; if (lead || lead0) { raw.push([lead0, lead, 'x']); tp.push([lead0, lead]); }
    for (const q of c.prof.slice(1)) { t += (q[1] - l) * (F[q[2]] || 1); l = q[1]; raw.push([q[0] + lead0, q[1] + lead, q[2]]); tp.push([q[0] + lead0, t]); }
    if (tail) { t += tail; raw.push([T, l + lead + tail, 'x']); tp.push([T, t]); } r.raw = raw; r.tp = tp; return t;
  }
  async function paceLine(r) {                       // a route that came with no times of its own
    if (r.tp || !SNAP_OK || !r.flat || r.flat.length < 2) return; const la = r.flat.map(q => q[1]), miss = ROUTER.need(Math.min(...la), Math.max(...la)).filter(i => !ROUTER.has(i)); if (miss.length) await Promise.all(miss.map(graphBand)).catch(() => 0);
    if (r.tp) return; const c = ROUTER.clockLine(r.flat, r.cum, r.gapSeg); if (c) paceOn(r, c, 0, 0, 0, 0);
  }
  const rawKind = (P, s) => { for (let i = 1; i < P.length; i++) if (P[i][0] >= s) return P[i][2]; return 'x'; };
  function paceStep(n, ok) {                         // every 400 metres that were driven on the way: what they should have taken, and what they took
    const r = n.r, t = state.fixT || Date.now(); if (!ok || !r.raw || state.acc > 60) { n.pl = null; return; } if (!n.pl || n.pl.r !== r || n.s < n.pl.s - 60) { n.pl = { r, s: n.s, t }; return; }
    if (n.s - n.pl.s < 400) return; const p = tpAt(r.raw, n.s) - tpAt(r.raw, n.pl.s), q = tpAt(r.tp, n.s) - tpAt(r.tp, n.pl.s), a = (t - n.pl.t) / 1000, k = rawKind(r.raw, (n.s + n.pl.s) / 2); n.pl = { r, s: n.s, t };
    if (k === 'x' || p < 5 || a > p * 3 + 180 || a < p * .33) return;      // a stop for coffee, or a jump of the position, teaches nothing
    const L = n.lr = n.lr || {}, kk = rushNow() ? k + 'h' : k, z = L[kk] = L[kk] || [0, 0]; z[0] += p; z[1] += a; n.lq = [(n.lq ? n.lq[0] : 0) + q, (n.lq ? n.lq[1] : 0) + a];
  }
  function paceEnd(n) {                              // the drive is over: it is added, and older drives weigh a little less
    if (n.lrDone || !n.lr) return; n.lrDone = 1; const P = paceLS(); for (const k of Object.keys(n.lr)) { const o = P.k[k] || [0, 0], w = .97; P.k[k] = [Math.round((+o[0] || 0) * w + n.lr[k][0]), Math.round((+o[1] || 0) * w + n.lr[k][1])]; }
    if (n.lq && n.lq[0] > 240) P.log = P.log.concat([[Math.round(n.lq[0]), Math.round(n.lq[1])]]).slice(-30); LS.set('masei.pace', P);
  }
  const paceSum = (n, k) => { let p = 0, a = 0; for (const j of [k, k + 'h']) { const z = n.lr && n.lr[j]; if (z) { p += z[0]; a += z[1]; } } return [Math.min(86400, Math.round(p)), Math.min(86400, Math.round(a))]; };
  function paceHTML() { const L = paceLS().log.filter(x => x[0] > 0 && x[1] > 0).slice(-10); if (!L.length) return ''; const e = Math.round(L.reduce((a, x) => a + Math.abs(x[1] / x[0] - 1), 0) / L.length * 100); return `<p class="note"><b>הזמנים לומדים מכם.</b> ב${L.length === 1 ? 'נסיעה האחרונה' : '-' + L.length + ' הנסיעות האחרונות'} ההערכה הייתה רחוקה ב-${e}% ממה שלקח. כל נסיעה מתקנת את הבאות.</p>`; }
  let toBusy = false;
  const freshAny = () => Date.now() - (state.fixT || 0) < 300000;
  function dropTemp() { const had = state.routes.some(x => x.temp); if (had) { state.routes = state.routes.filter(x => !x.temp); refreshData(); } return had; }
  // Reported blocks: the roads they stand on are not taken, whoever reported them (0.34). Each is found on the network once.
  const stopC = new Map();
  function stopsNow(a, b) {
    const x0 = Math.min(a[0], b[0]) - .25, x1 = Math.max(a[0], b[0]) + .25, y0 = Math.min(a[1], b[1]) - .25, y1 = Math.max(a[1], b[1]) + .25, M = new Map();
    for (const x of repsNow()) {
      if (!BLOCKS[x.kind] || x.by || x.p[0] < x0 || x.p[0] > x1 || x.p[1] < y0 || x.p[1] > y1) continue; const k = x.p[0].toFixed(6) + ',' + x.p[1].toFixed(6); let S = stopC.get(k);
      if (!S) { S = [...ROUTER.stops([x.p], 40)]; if (ROUTER.need(x.p[1], x.p[1]).every(i => ROUTER.has(i))) stopC.set(k, S); } for (const [e, l] of S) M.set(e, (M.get(e) || []).concat(l));
    }
    return M;
  }
  async function wayTo(from, to, dest, tail, loud, opt) {  // a way along the roads. tail: from there on, the line of an earlier way
    const no = (m, t) => { if (loud) toast(m, t); return null; }, miss = ROUTER.need(Math.min(from[1], to[1]), Math.max(from[1], to[1])).filter(i => !ROUTER.has(i));
    const got = await Promise.all(miss.map(graphBand)); if (got.some(x => !x)) return no('כדי לחשב מסלול לשם צריך את רשת הדרכים של האזורים שבדרך. היא יורדת לבד כשיש קליטה, ונשמרת מראש עם "מפות בלי קליטה".', 8500);
    await new Promise(res => setTimeout(res, 30));
    const a = ROUTER.snap(from, 5000), b = ROUTER.snap(to, 600);          // far from any road: a straight line to the nearest one, drawn as such
    if (!a) return no('עד חמישה קילומטר מכאן אין במפה דרך שרכב נוסע בה. אפשר לתכנן מסלול בנגיעות, ב"תכנון מסלול".', 7500);
    if (!b) return no('ליד היעד הזה אין במפה דרך שרכב נוסע בה. אפשר לבחור נקודה קרובה על דרך.', 7000);
    const ck = ROUTER.clockMul(), om = opt && opt.mul, mul = om ? (c, g, k) => ck(c, g, k) * om(c, g, k) : ck, stop = stopsNow(from, to), n0 = state.nav; let w = ROUTER.route(a, b, { time: true, maxPops: 6e6, mul, stop, face: n0 && n0.gps && hav(from, state.pos || from) < 60 ? n0.hd : null }), blk = 0; if (!w && stop.size) { w = ROUTER.route(a, b, { time: true, maxPops: 6e6, mul }); blk = 1; } if (!w) return no('לא נמצאה במפה דרך רצופה מכאן לשם. אפשר לנווט לשם ב-Waze.', 7000);
    const legs = [], parts = [];
    if (a.d > 25) { legs.push({ pts: [from, a.p], m: a.d, road: false }); parts.push([a.d, 0, 0]); }
    legs.push({ pts: w.pts, m: w.m, road: true }); for (const x of w.parts) parts.push(x);
    if (!tail && b.d > 25) { legs.push({ pts: [b.p, to], m: b.d, road: false }); parts.push([b.d, b.cls, 0]); }
    let s = 0, dirt = 0, exitAt = null, entryAt = null, tailAt = null; for (const [m, cls] of parts) { if (cls === 0 && m > 0) { if (entryAt == null) entryAt = s; dirt += m; exitAt = s + m; } s += m; }
    const ckw = ROUTER.clock(w), lead = (a.d > 25 ? a.d / 3 : 0) + (state.nav ? 0 : 60), lead0 = a.d > 25 ? a.d : 0; const lastW = !tail && b.d > 25 ? b.d / 3 : 0, times = {}; let eta = paceOn(times, ckw, lead, lead0, Math.round(s), lastW);      // by the class of each road and what a town costs, and a minute to set out
    if (tail) { const o = tail.r, T = o.cum[o.cum.length - 1], pts = [pointAt(o, tail.s).p].concat(o.flat.slice(tail.i + 1)); legs.push({ pts, m: T - tail.s, road: true }); const sp = o.split; if (sp && sp.exitAt != null && sp.exitAt > tail.s) { exitAt = s + sp.exitAt - tail.s; if (entryAt == null) entryAt = s + Math.max(0, (sp.entryAt || 0) - tail.s); } if (sp) dirt += sp.dirt * (T - tail.s) / T; eta += (o.eta || 0) * (T - tail.s) / T; tailAt = [s - tail.s, tail.s, o]; s += T - tail.s; }
    const [r, dense] = routeFromLegs('to' + Date.now().toString(36), ('אל: ' + dest.name).slice(0, 60), [from, dest.p], legs); delete r.wp; delete r.lg; r.dest = dest; r.eta = Math.round(eta); if (!tail) { r.raw = times.raw; r.tp = times.tp; } r.wk = w; r.wopt = opt || null; r.blk = blk; { const o0 = a.d > 25 ? a.d : 0, sh = q => [q[0], q[1] + o0, q[2]]; r.fk = (w.forks || []).map(sh); r.jn = (w.outs || []).map(sh); if (tailAt) for (const k of ['fk', 'jn']) r[k] = r[k].concat((tailAt[2][k] || []).filter(q => q[1] > tailAt[1] + 5).map(q => [q[0], q[1] + tailAt[0], q[2]])); } if (r.turns) r.turns = findTurns(r);
    r.split = { dirt: Math.round(dirt), road: Math.round(s - dirt), exitAt: exitAt == null ? null : Math.round(exitAt), entryAt: entryAt == null ? null : Math.round(entryAt) }; return [r, dense];
  }
  async function routeTo(pl) {
    if (!pl || !okP(pl.p) || toBusy || state.nav || state.rec || state.plan) return;
    if (!SNAP_OK) return toast('חישוב המסלול לא זמין בגרסה הזאת. אפשר לנווט לשם ב-Waze.', 5200);
    if (!(inMap(state.pos) && Date.now() - (state.fixT || 0) < 300000)) {      // the position is asked for right here, and the way is worked out when it comes
      if (state.pos && !inMap(state.pos) && freshAny()) return toast('המיקום שהטלפון נותן הוא מחוץ למפה של מסעי, שמכסה את ישראל.', 5200);
      toast('מחפש את המיקום שלכם…', 9000); return startWatch(() => { if (inMap(state.pos)) routeTo(pl); else toast('המיקום שהטלפון נותן הוא מחוץ למפה של מסעי, שמכסה את ישראל.', 5200); }, true);
    }
    const from = [+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)], to = [+pl.p[0], +pl.p[1]];
    if (hav(from, to) < 150) return toast('אתם כבר כאן.');
    toBusy = true;
    try {
      const miss = ROUTER.need(Math.min(from[1], to[1]), Math.max(from[1], to[1])).filter(i => !ROUTER.has(i));
      toast('מחשבים מסלול…', 20000);
      const got = await Promise.all(miss.map(graphBand));
      if (got.some(x => !x)) return toast('כדי לחשב מסלול לשם צריך את רשת הדרכים של האזורים שבדרך. היא יורדת לבד כשיש קליטה, ונשמרת מראש עם "מפות בלי קליטה".', 8500);
      await new Promise(res => setTimeout(res, 30));          // let the line "מחשבים מסלול" show before the work starts
      const got2 = pl.got && Date.now() - pl.got.t < 300000 && hav(pl.got.from, from) < 60 ? [pl.got.r, pl.got.dense] : await wayTo(from, to, { name: String(pl.title || pl.name || 'היעד').slice(0, 80), p: to, q: pl.q || '' }, null, true); if (!got2) return;
      const [r, dense] = got2; if (state.nav || state.rec || state.plan) return; dropTemp(); r.temp = true;
      addMine(r, dense, false); setSpot(null); openRoute(r.id);
      toast(r.blk ? 'שימו לב: בדרך הזאת דווחה חסימה, ולא נמצאה במפה דרך אחרת. הפרטים ב"דיווחים מהדרך".' : 'המסלול חושב מהדרכים שבמפה הפתוחה. המפה אינה אישור שדרך פתוחה, מותרת או עבירה.', 6500);
    } finally { toBusy = false; }
  }
  // ---- other ways to the same place: another road, less dirt, more dirt. Each is worked out on the phone, from where the vehicle is.
  let ALT = null;
  async function altsFor(from, r) {
    const base = new Set(r.wk ? r.wk.keys : []), out = [], modes = [['road', c => c === 0 ? 5 : 1], ['used', (c, g, k) => base.has(k) ? 1.6 : 1], ['dirt', c => c === 0 ? 1 : 2.4]];
    const like = (keys, parts, set) => { let a = 0, t = 0; keys.forEach((k, i) => { const m = (parts[i] || [0])[0]; t += m; if (set.has(k)) a += m; }); return t ? a / t : 1; };
    for (const [id, mul] of modes) {
      const got = await wayTo(from, r.dest.p, r.dest, null, false, { mul, id }); if (!got) continue; const q = got[0]; if (!q.wk || q.eta > r.eta * 1.6 + 300) continue;
      if (like(q.wk.keys, q.wk.parts, base) > 0.72 || out.some(o => like(q.wk.keys, q.wk.parts, new Set(o.r.wk.keys)) > 0.72)) continue;
      out.push({ r: q, dense: got[1], id });
    }
    return out.sort((a, b) => a.r.eta - b.r.eta).slice(0, 2);
  }
  const altTime = s => s < 3600 ? Math.max(1, Math.round(s / 60)) + ' דק\'' : Math.floor(s / 3600) + ':' + String(Math.round(s % 3600 / 60) % 60).padStart(2, '0') + ' שעות';
  const altRow = (q, i, ref) => { const sp = q.split, d = Math.round((q.eta - ref.eta) / 60); return `<li><button class="row" data-act="altgo" data-i="${i}"><i class="ki"><svg viewBox="0 0 24 24"><path class="s" d="M6 20V9a4 4 0 0 1 4-4h8M14 1l4 4-4 4"/></svg></i><span><b>${altTime(q.eta)}${Math.abs(d) >= 1 ? ` (${d > 0 ? 'עוד ' + d : Math.abs(d) + ' פחות'} דק')` : ''}</b><small>${fmtKm(q.km)} ק"מ · ${sp.dirt < 60 ? 'בלי דרכי עפר' : sp.road < 60 ? 'כולה בדרכי עפר' : `${fmtKm(sp.dirt / 1000)} ק"מ מהם בעפר`}</small></span><span class="chev">‹</span></button></li>`; };
  async function altsShow() {                        // under the way that was worked out, as every navigation offers
    const r = selRoute(), b = document.getElementById('altWays'); if (!r || !b || b.dataset.r === r.id || !r.dest || !r.wk || state.nav) return; b.dataset.r = r.id;
    if (!ALT || ALT.to !== r.dest.p.join() || !ALT.all.some(o => o.r === r)) { const l = await altsFor(r.flat[0], r).catch(() => []); ALT = { to: r.dest.p.join(), all: [{ r, dense: null }].concat(l) }; }
    const e = document.getElementById('altWays'); if (!e || selRoute() !== r) return; const oth = ALT.all.filter(o => o.r !== r); if (!oth.length) return;
    e.innerHTML = `<h3>דרכים נוספות</h3><ul class="list">${oth.map(o => altRow(o.r, ALT.all.indexOf(o), r)).join('')}</ul>`; setLeg({ alts: oth.map(o => o.r) });
  }
  function altGo(i) {
    const o = ALT && ALT.all[i], n = state.nav; if (!o) return; const r = o.r; setLeg(null); state.routes = state.routes.filter(x => !x.temp); r.temp = true; addMine(r, o.dense || r.flat, false);
    if (!n) return void openRoute(r.id);
    r.turns = findTurns(r); study(r); navSwap(n, r); setSel(r.id); navBar(); navFix(); say('עברנו לדרך השנייה.'); toast(`${fmtKm(r.km)} ק"מ, ${altTime(r.eta)} לפי ההערכה.`, 3600);
  }
  // the drive goes on along another line; what was driven until now stays in the summary
  function navSwap(n, r) { const pr = project(r, state.pos, null); Object.assign(n, { past: (n.past || 0) + Math.max(0, Math.max(n.sMax || 0, n.s || 0) - n.s0), pastMs: (n.pastMs || 0) + (n.mv ? n.mv.ms : 0), r, s: pr.s, s0: pr.s, sMax: pr.s, i: pr.i, off: pr.d, said: null, saidF: null, warned: null, reps: null, wasOff: false, offN: 0, doneT: 0, keepT: 0, mv: null, first: n.first || n.main || n.r }); doneDraw(null); }
  async function altsNav() {                         // in the middle of a drive to a place
    const n = state.nav; if (!n || !n.gps || !n.r.dest || n.main) return; if (!inMap(state.pos) || (state.acc || 0) > 100) return toast('אין עכשיו מיקום מדויק. מנסים שוב בעוד רגע.', 3600);
    toast('מחפשים דרכים נוספות…', 9000); const from = [+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)], now = await wayTo(from, n.r.dest.p, n.r.dest).catch(() => null), l = now ? await altsFor(from, now[0]).catch(() => []) : []; if (state.nav !== n) return;
    const left = Math.max(60, etaMin(n) * 60), all = l.concat(now && now[0].eta < left - 90 ? [{ r: now[0], dense: now[1] }] : []); if (!all.length) return toast('אין במפה דרך אחרת שונה מספיק. נשארים במסלול.', 4200);
    $('#toast').hidden = true; ALT = { to: '', all }; setLeg({ alts: all.map(o => o.r) }); cur = altsNav;
    view.innerHTML = `<h2>דרכים נוספות</h2><p class="sub">במסלול הנוכחי נשארו כ-${altTime(left)}. הזמנים הם הערכה.</p><ul class="list">${all.map((o, i) => altRow(o.r, i, { eta: left })).join('')}</ul><button class="btn2" data-act="altstay">נשארים במסלול</button>`; snap('half', 1); view.scrollTop = 0;
  }
  // ---- off the route, or a hard or blocked stretch ahead: a way along the roads that meets the route again. It is offered, never forced.
  async function legOffer(n, st, sJoin, opt, okLeg) {
    const r = n.r, total = r.cum[r.cum.length - 1], from = [+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)]; let best = null;
    for (const s of sJoin) { const q = Math.min(total, s), at = pointAt(r, q), g = await wayTo(from, at.p, { name: 'מעקף', p: at.p, q: '' }, null, false, opt); if (!g || okLeg && !okLeg(g[0], q)) continue; const v = g[0].km * 1000 - (q - sJoin[0]) * 0.5; if (!best || v < best.v) best = { v, L: g[0], s: q }; }
    if (!best || state.nav !== n || n.r !== r || n.main || state.strip) return; n.offer = { L: best.L, kind: st.t, t: Date.now() }; stripSet({ ...st, km: best.L.km, more: best.L.km - (best.s - n.s) / 1000 }, 50000);
    say('יש דרך שעוקפת את הקטע הזה.', false, 'n:byp');
  }
  // ---- off the way (0.34). Three states: on a road that the map knows - a way back along the roads; on ground that the map does not know - said once, with the nearest known road
  // and the way he came by; and never a straight line over a mountain or a cliff as if it were a road.
  let STEEP = null, steepP = null;                    // steep.bin: cells of about 60 m that are steeper than 27 degrees, by the open heights (tools/steep.py)
  const ensureSteep = () => steepP || (steepP = fetch(BASE + 'steep.bin').then(q => q.ok ? q.arrayBuffer() : Promise.reject()).then(b => { const u = new Uint8Array(b); if (u[0] !== 83 || u[1] !== 84 || u[2] !== 49) return; const B = new Uint8Array(3176618); let i = 3, c = 0, on = 0; while (i < u.length) { let v = 0, m = 1, x; do { x = u[i++]; v += (x & 127) * m; m *= 128; } while (x & 128); if (on) for (let k = c; k < c + v; k++) B[k >> 3] |= 1 << (k & 7); c += v; on ^= 1; } STEEP = B; }).catch(() => { steepP = null; }));
  function steepLine(a, b) {                         // is there steep ground on the straight line; null: not known
    if (!STEEP) { ensureSteep(); return null; } const d = hav(a, b), n = Math.ceil(d / 30); if (d > 15000) return null; let hit = 0;
    for (let i = 1; i < n; i++) { const x = Math.floor((a[0] + (b[0] - a[0]) * i / n - 34.1) * 1800), y = Math.floor((33.5 - a[1] - (b[1] - a[1]) * i / n) * 1800), k = y * 3402 + x; if (x < 0 || x >= 3402 || y < 0 || y >= 7470) return null; if (STEEP[k >> 3] >> (k & 7) & 1) hit++; } return hit > 0;
  }
  function roadNow(n) {                              // off the way: does the map know the ground that the vehicle is on
    const now = Date.now(); if (now - (n.rdT || 0) < 2500 || !SNAP_OK || (state.acc || 0) > 60 || !inMap(state.pos)) return; n.rdT = now;
    const miss = ROUTER.need(state.pos[1], state.pos[1]).filter(i => !ROUTER.has(i)); if (miss.length) { miss.forEach(i => graphBand(i).catch(() => 0)); return; }
    const q = ROUTER.snap(state.pos, Math.max(45, Math.min(80, (state.acc || 0) + 20))); if (q) { n.okN = (n.okN || 0) + 1; n.noN = 0; } else { n.noN = (n.noN || 0) + 1; n.okN = 0; }
    if (!n.wild && n.noN >= 3) { n.wild = { p: state.pos.slice() }; qz(n, null, 'wild'); if (now - (n.wildSay || 0) > 600000) { n.wildSay = now; say('הדרך הזאת לא במפה. ממשיכים בזהירות.'); } }
    else if (n.wild && n.okN >= 2) { n.wild = null; n.wn = null; n.reT = 0; n.offN = 9; if (state.strip && state.strip.t === 'wild') stripSet(null); }
  }
  // Along his own tracks: from here back to the route, or to the last road that the map knows. The one way that is known to be open to this vehicle.
  function trailBack(n, r) {
    const t = (n.trAll || []).concat(n.tr || []), P = [state.pos.slice()]; let m = 0;
    for (let i = t.length - 1; i >= 0 && t.length - i < 1200 && m < 8000; i--) { const d = hav(P[P.length - 1], t[i]); if (d > 400) return null; m += d; P.push(t[i].slice(0, 2)); const pr = project(r, t[i], null); if (pr.d < 28) { P.push(pr.q); return { pts: P, m: m + pr.d, s: pr.s, at: pr.q }; } if (!r.dest || (t.length - i) % 3) continue; }
    return null;
  }
  function legOf(pts, m, name) { const [L] = routeFromLegs('bk' + Date.now().toString(36), name, [pts[0], pts[pts.length - 1]], [{ pts, m, road: true }]); delete L.wp; delete L.lg; L.dest = { name, p: pts[pts.length - 1], q: '' }; L.eta = Math.round(m / 4.2); L.temp = true; return L; }
  function wildShow(n, total) {
    const now = Date.now(); if (!n.wn || now - n.wn.t > 7000) { const q = ROUTER.snap(state.pos, 3000); n.wn = { t: now, p: q && q.p, up: q ? steepLine(state.pos, q.p) : null }; const b = !state.strip && !n.noBack && trailBack(n, n.main || n.r); if (b && b.m > 120) stripSet({ t: 'wild', km: b.m / 1000 }); else if (b && state.strip && state.strip.t === 'wild') { state.strip.km = b.m / 1000; stripDraw(); } }
    const q = n.wn, d = q.p && hav(state.pos, q.p), hd = state.hdg != null ? state.hdg : map.getBearing(); navShow(d || null, !q.p ? 'הדרך הזאת לא במפה' : q.up ? 'לא במפה. לדרך הקרובה לא חותכים: שיפוע חד' : 'לא במפה. הדרך הקרובה בכיוון החץ', q.p && !q.up ? angDiff(hd, bearing(state.pos, q.p)) : null, total - n.s, true);
  }
  function wildBack() {                              // he chose to go back by his own tracks
    const n = state.nav, main = n && (n.main && n.back ? n.main : n.r), b = n && trailBack(n, main); if (!b) return toast('אין מספיק דרך מוקלטת כדי לחזור בה.', 3200); if (n.main && !n.back) { stripSet(null); return toast('חוזרים לפי הקו האפור שעל המפה, הדרך שבה באתם.', 5200); }
    n.offer = { L: legOf(b.pts, b.m, 'חזרה למסלול'), kind: 'join', by: 'trail' }; const M = n.main; if (M) { n.r = M; n.main = null; n.back = null; } offerGo();
  }
  function joinOffer(n) {
    n.offN = (n.offN || 0) + 1; const o = n.offer; if (n.noBack || n.r.cat === 'trail') return;
    if (o && o.kind === 'join') { if (state.strip && state.strip.t === 'join' && Date.now() - o.t > 15000 && (state.spd || 0) > 1.5) { const pr = project(o.L, state.pos, null); if (pr.d < 90) return offerGo(); } if (Date.now() - o.t < 30000 || project(o.L, state.pos, null).d < 60) return; }
    if (n.re || n.main || n.offN < 4 || n.off > 15000 || (state.acc || 0) > 60 || state.strip && !/^(join|wild)$/.test(state.strip.t) || Date.now() - (n.reT || 0) < 12000) return;
    n.re = true; n.reT = Date.now(); backFind(n).catch(() => 0).finally(() => { n.re = false; });
  }
  async function backFind(n) {
    const r = n.r, total = r.cum[r.cum.length - 1], from = [+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)], s0 = n.sMax && n.sMax > n.s && n.sMax - n.s < 3000 ? n.sMax : n.s; let best = null; const see = (L, s, by) => { const v = L.km * 1000 - (s - s0) * 0.5 + (by === 'trail' ? 150 : 0); if (!best || v < best.v) best = { v, L, s, by }; };
    const b = trailBack(n, r); if (b && b.m > 40) see(legOf(b.pts, b.m, 'חזרה למסלול'), b.s, 'trail');
    if (!n.wild && ROUTER.snap(from, 60)) for (const s of [...new Set([n.s, s0, s0 + 800, s0 + 2500, s0 + 6000].map(q => Math.min(total, q)))]) { const at = pointAt(r, s), g = await wayTo(from, at.p, { name: 'חזרה למסלול', p: at.p, q: '' }).catch(() => null); if (state.nav !== n || n.r !== r) return; if (g && !g[0].blk && ROUTER.snap(at.p, 60)) see(g[0], s, 'road'); }
    if (state.nav !== n || n.r !== r || n.main || !n.wasOff) return; if (!best) { n.noway = 1; return; } const was = n.offer && n.offer.kind === 'join'; n.noway = 0; n.offer = { L: best.L, kind: 'join', by: best.by, t: was ? n.offer.t : Date.now() }; setLeg(best.L); n.doneT = 0; stripSet({ t: 'join', km: best.L.km, by: best.by });
    if (!was) say(best.by === 'trail' ? `אפשר לחזור בעקבות שלכם, ${mSay(best.L.km * 1000)}.` : `יש דרך חזרה למסלול, ${mSay(best.L.km * 1000)}.`);
  }
  function offShow(n, pr, rel, total) {              // the words at the top while the vehicle is off a route
    const o = n.offer, d = total - n.s; if (n.wild && !(o && o.kind === 'join')) return wildShow(n, total);
    if (o && o.kind === 'join') { const L = o.L, q = project(L, state.pos, null), at = pointAt(L, Math.min(L.cum[L.cum.length - 1], q.s + 45)).p; return navShow(L.cum[L.cum.length - 1] - q.s, o.by === 'trail' ? 'חזרה למסלול, בעקבות שלכם' : 'הדרך חזרה למסלול', rel(at), d, true); }
    if (n.r.cat === 'trail') return navShow(pr.d, 'מחוץ למסלול. החץ מראה איפה הוא', rel(pr.q), pr.d > 500 ? total : d, true);
    if (n.noBack) return navShow(null, 'מחוץ למסלול. הוא נשאר על המפה', null, d, true);
    if (!n.noway && pr.d < 15000) return navShow(null, 'ירדתם מהמסלול. מחפש דרך חזרה', null, d, true);
    const up = steepLine(state.pos, pr.q); navShow(pr.d, up ? 'המסלול קרוב, אבל לא חותכים אליו: שיפוע חד' : 'אין במפה דרך חזרה. החץ: רק הכיוון', up ? null : rel(pr.q), pr.d > 500 ? total : d, true);
  }
  // A block that was reported right here, or that stands further on the way: another way is looked for at once.
  function blockHere(x) {
    const n = state.nav; if (!n || !n.gps || !BLOCKS[x.kind] || hav(state.pos, x.p) > 400) return; const k = repKey(x), still = () => state.nav === n && state.reports.includes(x);
    setTimeout(() => { if (!still()) return; if (n.main || n.r.dest) return void reroute(n, { here: 1, x }); const s = project(n.r, x.p, null); if (s.d > 90) return; if (state.strip && state.strip.t === 'new') stripSet(null); n.re = true; legOffer(n, { t: 'byp', d: Math.max(0, s.s - n.s), g: 0, rep: x.kind }, [s.s + 150, s.s + 900, s.s + 2500, s.s + 6000], null, L => !L.blk).then(() => { if (state.nav === n && !n.offer) { toast('לא מצאנו במפה מעקף לחסימה הזאת. אפשר לחזור באותה דרך.', 5200); say('לא מצאתי במפה מעקף.'); } }).catch(() => 0).finally(() => { n.re = false; }); }, k ? 6500 : 0);
  }
  function bypass(n) {                               // looked for once for each such stretch, 400 metres to 4 kilometres before it
    const now = Date.now(), r = n.r; if (n.re || n.main || r.cat === 'trail' || now - (n.byT || 0) < 6000 || (state.acc || 0) > 60) return; const S = n.bySaid = n.bySaid || new Set();
    if (r.dest) { const q = (n.reps || []).find(q => BLOCKS[q.x.kind] && q.s - n.s > 60 && !S.has(q.k)); if (q) { S.add(q.k); n.byT = now; return void reroute(n, { x: q.x }); } } if (state.strip) return; n.byT = now;
    const runs = (r.gr && r.gr.runs || []).filter(x => x[2] >= 4), h = runs.find(x => x[0] - n.s > 400 && x[0] - n.s < 4000 && !S.has(x[0])), b = (n.reps || []).find(q => BLOCKS[q.x.kind] && q.s - n.s > 400 && q.s - n.s < 4000 && !S.has(q.k)); if (!h && !b) return;
    let a, e, g = 0, block = null; if (b && (!h || b.s < h[0])) { S.add(b.k); a = b.s; e = b.s + 150; const q = ROUTER.snap(b.x.p, 60); block = q ? q.b * 8388608 + q.e : null; if (block == null) return; } else { a = h[0]; e = h[1]; g = h[2]; for (const x of runs) if (x[0] >= a && x[0] - e < 1500) { e = Math.max(e, x[1]); g = Math.max(g, x[2]); S.add(x[0]); } }
    const mul = (c, gr, k) => k === block ? 1e4 : c === 0 && gr >= 4 ? 30 : 1; n.re = true;
    legOffer(n, { t: 'byp', d: a - n.s, g, rep: b && block != null ? b.x.kind : '' }, [e + 120, e + 900, e + 3000], { mul, id: 'byp' }, (L, s) => L.wk && !L.wk.keys.includes(block) && !L.wk.parts.some(q => q[1] === 0 && q[2] >= 4 && q[0] > 60) && L.km * 1000 < s - n.s + 12000).then(() => { if (b && block != null && a === b.s && state.nav === n && !n.offer) toast(`בעוד ${fmtD((b.s - n.s) / 1000)} דווח: ${REP[b.x.kind][2]}. לא מצאנו במפה מעקף.`, 6000); }).catch(() => 0).finally(() => { n.re = false; });
  }
  function offerGo() {
    const n = state.nav, o = n && n.offer; stripSet(null); if (!o || n.main) return; n.offer = null; const L = o.L, main = n.r; L.turns = findTurns(L); study(L); navSwap(n, L); n.main = main; n.back = o.kind; setLeg(L); navBar(); navFix(); say(o.kind === 'pt' ? 'נוסעים לנקודה שסימנתם.' : o.kind === 'join' ? 'חוזרים למסלול.' : 'עוקפים, וחוזרים למסלול.'); toast(o.kind === 'pt' ? 'הקו הכחול: אל הנקודה. אחריה ממשיכים במסלול.' : o.kind === 'join' ? 'הקו הכחול: חזרה למסלול.' : 'הקו הכחול: המעקף, עד שחוזרים למסלול.', 4200);
  }
  function splitHTML(r) {
    const sp = r.split; if (!sp) return '';
    const km = m => fmtKm(m / 1000), tot = sp.dirt + sp.road, tail = sp.exitAt == null ? tot : tot - sp.exitAt, head = sp.entryAt == null ? 0 : sp.entryAt;
    const lead = sp.entryAt != null && sp.entryAt <= 30 && Math.abs(sp.exitAt - sp.dirt) <= 30, trail = sp.exitAt != null && tot - sp.exitAt <= 30 && Math.abs(tot - sp.entryAt - sp.dirt) <= 30;
    const a = sp.dirt < 60 ? 'כל הדרך בכביש.' : sp.road < 60 ? 'כל הדרך בדרכי עפר.' : lead ? `${km(sp.dirt)} ק"מ בדרכי עפר, ואז ${km(sp.road)} ק"מ בכביש.` : trail ? `${km(sp.road)} ק"מ בכביש, ואז ${km(sp.dirt)} ק"מ בדרכי עפר.`
      : `${km(sp.dirt)} ק"מ בדרכי עפר ו-${km(sp.road)} ק"מ בכביש.` + (tail > 1000 ? ` דרך העפר האחרונה נגמרת אחרי ${km(sp.exitAt)} ק"מ, ומשם ${km(tail)} ק"מ בכביש.` : head > 1000 ? ` ${km(head)} הק"מ הראשונים בכביש.` : '');
    if (r.dest && r.temp && r.wk) setTimeout(altsShow, 350);
    return `<div id="altWays"></div><p class="note"><b>${a}</b> המסלול נבחר לפי זמן נסיעה משוער. בכביש אין במסעי פקקים, חסימות ונתיבים: שם ממשיכים ב-Waze.</p>`;
  }

  // ---------- a place: grid reference, sharing, what is near ----------
  let spot = null, nearList = [];
  function setSpot(p) { if (spot) spot.remove(); spot = null; state.place = p ? state.place : null; if (!p) return; const d = document.createElement('div'); d.className = 'spot'; spot = mark(d, p, 'הנקודה שנבחרה'); }
  // ---------- what the map knows along a route, worked out on the device ----------
  // terrain.json holds the military areas, reserves and Areas A/B as rings, the dirt roads that the map grades, and the fords and gates.
  // So a route that was imported or recorded gets the same checks as a prepared one, also with no reception.
  let TER = null, terP = null;
  const ensureTerrain = () => terP || (terP = getJSON(BASE + 'terrain.json').then(j => { try { TER = j && j.zones ? prepTerrain(j) : null; } catch (e) { TER = null; } return TER; }));
  function prepTerrain(j) {
    const dec = a => { const o = new Float64Array(a.length); let x = 0, y = 0; for (let i = 0; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; o[i] = x / 1e5; o[i + 1] = y / 1e5; } return o; };
    const zones = j.zones.map(z => {
      const rings = z.p.map(dec); let w = 180, so = 90, e = -180, n = -90;
      for (const r of rings) for (let i = 0; i < r.length; i += 2) { if (r[i] < w) w = r[i]; if (r[i] > e) e = r[i]; if (r[i + 1] < so) so = r[i + 1]; if (r[i + 1] > n) n = r[i + 1]; }
      return { t: z.t, name: z.n || '', rings, w, s: so, e, n };
    });
    const CELL = 0.002, tracks = j.tracks.map(t => ({ g: t[0], name: t[1] >= 0 ? j.names[t[1]] : '', c: dec(t[2]) })), grid = new Map();
    tracks.forEach((t, ti) => { const c = t.c;
      for (let i = 0; i + 3 < c.length; i += 2) {
        const x0 = Math.floor(Math.min(c[i], c[i + 2]) / CELL), x1 = Math.floor(Math.max(c[i], c[i + 2]) / CELL), y0 = Math.floor(Math.min(c[i + 1], c[i + 3]) / CELL), y1 = Math.floor(Math.max(c[i + 1], c[i + 3]) / CELL);
        for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) { const k = x * 65536 + y; let l = grid.get(k); if (!l) grid.set(k, l = []); l.push(ti, i); }
      } });
    const pgrid = a => { const c = dec(a), g = new Map(); for (let i = 0; i < c.length; i += 2) { const k = Math.floor(c[i] / CELL) * 65536 + Math.floor(c[i + 1] / CELL); let l = g.get(k); if (!l) g.set(k, l = []); l.push(c[i], c[i + 1]); } return g; };
    return { zones, tracks, grid, CELL, fords: pgrid(j.fords), gates: pgrid(j.gates) };
  }
  function inRings(rings, x, y) {                    // even-odd over all the rings, so holes and several parts need no special care
    let inside = false;
    for (const r of rings) for (let i = 0, n = r.length, j = n - 2; i < n; j = i, i += 2) {
      const yi = r[i + 1], yj = r[j + 1];
      if ((yi > y) !== (yj > y) && x < (r[j] - r[i]) * (y - yi) / (yj - yi) + r[i]) inside = !inside;
    }
    return inside;
  }
  const zonesAt = p => !TER ? null : TER.zones.filter(z => p[0] >= z.w && p[0] <= z.e && p[1] >= z.s && p[1] <= z.n && inRings(z.rings, p[0], p[1]));
  const STEP_M = 25, NEAR_ROAD = 30;                 // a route is tested every 25 m; a graded road counts when it runs within 30 m, the same way
  function analyse(r) {
    if (!TER || r.an === TER) return r;
    const lat0 = (r.bbox[0][1] + r.bbox[1][1]) / 2, KX = 111320 * Math.cos(rad(lat0)), KY = 110574, CELL = TER.CELL;
    const [[bw, bs], [be, bn]] = r.bbox, zs = TER.zones.filter(z => z.e >= bw && z.w <= be && z.n >= bs && z.s <= bn);
    const zm = { mil: 0, res: 0, rsa: 0, rsd: 0, A: 0, B: 0 }, byName = new Map(), raw = [], seenF = new Set(), seenG = new Set();
    const near = (grid, x, y, lim, seen) => { const cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
      for (let gx = cx - 1; gx <= cx + 1; gx++) for (let gy = cy - 1; gy <= cy + 1; gy++) { const l = grid.get(gx * 65536 + gy); if (!l) continue;
        for (let q = 0; q < l.length; q += 2) if (Math.hypot((l[q] - x) * KX, (l[q + 1] - y) * KY) < lim) seen.add(l[q] + ',' + l[q + 1]); } };
    let run = null;
    for (let i = 1; i < r.flat.length; i++) {
      if (r.gapSeg[i - 1]) { run = null; continue; }           // a straight line where the file has no points is not a road: nothing is checked on it
      const a = r.flat[i - 1], b = r.flat[i], len = r.cum[i] - r.cum[i - 1]; if (!(len > 0)) continue;
      const n = Math.max(1, Math.ceil(len / STEP_M)), piece = len / n, dir = bearing(a, b);
      for (let k = 0; k < n; k++) {
        const f = (k + 0.5) / n, x = a[0] + (b[0] - a[0]) * f, y = a[1] + (b[1] - a[1]) * f, at = r.cum[i - 1] + len * f;
        const hit = {}, named = new Set();
        for (const z of zs) {
          if (x < z.w || x > z.e || y < z.s || y > z.n || (hit[z.t] && (!z.name || named.has(z.name))) || !inRings(z.rings, x, y)) continue;
          if (!hit[z.t]) { hit[z.t] = 1; zm[z.t] += piece; }
          if (z.name && !named.has(z.name)) { named.add(z.name); const key = z.t + '|' + z.name; byName.set(key, (byName.get(key) || 0) + piece); }
        }
        if (hit.res && hit.rsa) zm.rsa -= piece;              // approved ground inside a declared one is counted once, as declared
        near(TER.fords, x, y, 40, seenF); near(TER.gates, x, y, 30, seenG);
        let best = null, bd = NEAR_ROAD; const cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
        for (let gx = cx - 1; gx <= cx + 1; gx++) for (let gy = cy - 1; gy <= cy + 1; gy++) {
          const cell = TER.grid.get(gx * 65536 + gy); if (!cell) continue;
          for (let q = 0; q < cell.length; q += 2) {
            const t = TER.tracks[cell[q]], c = t.c, j = cell[q + 1];
            const ax = (c[j] - x) * KX, ay = (c[j + 1] - y) * KY, dx = (c[j + 2] - c[j]) * KX, dy = (c[j + 3] - c[j + 1]) * KY, L = dx * dx + dy * dy;
            const u = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0, d = Math.hypot(ax + dx * u, ay + dy * u);
            if (d >= bd) continue;
            let da = Math.abs(angDiff(dir, (deg(Math.atan2(dx, dy)) + 360) % 360)); if (da > 90) da = 180 - da;
            if (da > 40) continue;                              // a road that only crosses the route is not the road under it
            bd = d; best = t;
          }
        }
        const g = best ? best.g : 0;
        if (run && run.g === g && at - run.to < piece + 1) { run.to = at + piece / 2; if (best && best.name && !run.name) run.name = best.name; }
        else raw.push(run = { from: at - piece / 2, to: at + piece / 2, g, name: best ? best.name : '' });
      }
    }
    // tidy the runs: a short break inside one grade is closed, and a graded stretch of under 60 m is dropped as a chance touch
    let runs = raw.filter(x => x.g).map(x => ({ ...x }));
    for (let i = 1; i < runs.length; i++) { const p = runs[i - 1], q = runs[i]; if (p.g === q.g && q.from - p.to < 80) { p.to = q.to; p.name = p.name || q.name; runs.splice(i--, 1); } }
    runs = runs.filter(x => x.to - x.from >= 60);
    const gkm = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 }; for (const x of runs) gkm[x.g] += (x.to - x.from) / 1000;
    const k1 = v => +(v / 1000).toFixed(1);
    const top = t => [...byName].filter(([k]) => k.startsWith(t + '|')).map(([k, v]) => [k.slice(t.length + 1), k1(v)]).filter(x => x[1] >= 0.05).sort((p, q) => q[1] - p[1]).slice(0, 4);
    const zones = { mil: k1(zm.mil), milNames: [], res: k1(zm.res), resNames: top('res'), rsa: k1(zm.rsa), rsaNames: top('rsa').slice(0, 3), A: k1(zm.A), B: k1(zm.B) };
    r.dev = { zones, fords: seenF.size, gates: seenG.size };               // what the device worked out (a prepared route keeps its build-time figures)
    if (!r.zones || r.mine) { r.zones = zones; r.fords = seenF.size; r.gates = seenG.size; }
    const solid = r.cum[r.cum.length - 1] / 1000 - (r.gapKm || 0), graded = gkm[1] + gkm[2] + gkm[3] + gkm[4] + gkm[5];
    r.gr = { runs: runs.map(x => [x.from, x.to, x.g, x.name]), km: gkm, graded: +graded.toFixed(1), solid: +solid.toFixed(1), max: runs.reduce((m, x) => Math.max(m, x.g), 0) };
    r.an = TER; return r;
  }
  // The places, the fuel and the points along the way come from the search index, which is on the device too.
  const ALONG_W = { spring: 0, waterfall: 0, well: 1, water: 1, camp: 2, hut: 2, view: 3, pass: 3, cave: 4, fort: 5, ruins: 5, tomb: 6, memorial: 6, peak: 7, picnic: 8 };
  const enrichAny = r => enrichMine(r, true);
  function enrichMine(r, any) {
    if (!IDX || !(r.mine || any) || r.idx === IDX) return r;
    const K = IDX.k, E = IDX.e, s = r.flat[0], e = r.flat[r.flat.length - 1], [[bw, bs], [be, bn]] = r.bbox, m = 0.004;
    const place = pt => { let best = null, bd = Infinity; for (const x of E) { const k = K[x[1]]; if ((k !== 'city' && k !== 'town' && k !== 'village') || !/[א-ת]/.test(x[0])) continue; const d = hav(pt, [x[2], x[3]]) / (k === 'village' ? 1 : 1.6); if (d < bd) { bd = d; best = x; } } return best ? [best[0], +(hav(pt, [best[2], best[3]]) / 1000).toFixed(1)] : null; };
    const fuel = pt => { let best = null, bd = Infinity; for (const x of E) { if (K[x[1]] !== 'fuel') continue; const d = hav(pt, [x[2], x[3]]); if (d < bd) { bd = d; best = x; } } return best ? [best[0] || '', +(bd / 1000).toFixed(1), best[2], best[3]] : null; };
    r.near = place(s); r.nearEnd = place(e);
    const fs = fuel(s), fe = fuel(e); r.fuel = fs && fe ? { s: fs, e: fe } : null;
    const along = [], names = new Set(), G5 = 0.005, cells = new Set();
    for (const q of r.flat) { const cx = Math.floor(q[0] / G5), cy = Math.floor(q[1] / G5); for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) cells.add((cx + dx) * 100000 + cy + dy); }
    for (const x of E) {
      const k = K[x[1]]; if (!(k in ALONG_W) || !x[0] || !/[א-ת]/.test(x[0]) || x[2] < bw - m || x[2] > be + m || x[3] < bs - m || x[3] > bn + m || names.has(x[0]) || !cells.has(Math.floor(x[2] / G5) * 100000 + Math.floor(x[3] / G5))) continue;
      const pr = project(r, [x[2], x[3]]); if (pr.d >= 250 || r.gapSeg[pr.i]) continue;
      names.add(x[0]); along.push([+(pr.s / 1000).toFixed(1), k, x[0], x[2], x[3], ALONG_W[k]]);
    }
    along.sort((p, q) => p[5] - q[5] || p[0] - q[0]);
    r.along = along.slice(0, 14).sort((p, q) => p[0] - q[0]).map(x => x.slice(0, 5));
    r.idx = IDX; return r;
  }
  function sliceRoute(r, from, to) {                 // the route's own line between two distances along it, in metres
    const out = [pointAt(r, from).p];
    for (let i = 0; i < r.flat.length; i++) if (r.cum[i] > from && r.cum[i] < to) out.push(r.flat[i]);
    out.push(pointAt(r, to).p); return out;
  }
  function gradeData(r) {                            // a function declaration on purpose: the first map style asks for it before this line runs
    return { type: 'FeatureCollection', features: !r || !r.gr ? [] : r.gr.runs.filter(x => x[2] >= 3).map(x => ({ type: 'Feature', properties: { g: x[2] }, geometry: { type: 'LineString', coordinates: sliceRoute(r, x[0], x[1]) } })) };
  }
  // Everything is worked out again when the data arrives, and for one route when it is added.
  function study(r) { try { analyse(r); enrichMine(r); } catch (e) { /* a route that cannot be studied is still a route */ } return r; }
  function studyAll() {
    state.routes.forEach(study);
    const gs = map.getSource('grade'); if (gs) gs.setData(gradeData(state.routes.find(x => x.id === state.sel)));
    if (!state.nav && !state.rec && (cur === home || /openRoute/.test(String(cur)))) cur();
  }

  function distToRoute(r, p) {                       // metres; flat-earth maths is fine at this scale
    const kx = Math.cos(rad(p[1])) * 111320, ky = 110540; let best = Infinity;
    for (let i = 1; i < r.flat.length; i++) {
      if (r.gapSeg[i - 1]) continue;
      const a = r.flat[i - 1], b = r.flat[i], ax = (a[0] - p[0]) * kx, ay = (a[1] - p[1]) * ky, dx = (b[0] - a[0]) * kx, dy = (b[1] - a[1]) * ky, L = dx * dx + dy * dy;
      const t = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0, x = ax + t * dx, y = ay + t * dy, d = x * x + y * y;
      if (d < best) best = d;
    }
    return Math.sqrt(best);
  }
  function nearHTML(p, own) {
    if (!IDX) return '';
    nearList = [];
    const rows = [['', ['spring', 'well', 'water']], ['חניון לילה', ['camp']], ['דלק', ['fuel']]].map(([label, kinds]) => {
      const b = nearest(kinds, p, 4).find(x => x.d > (kinds.includes(own) ? 0.15 : 0.03)); if (!b) return '';   // not the card's own point, nor its twin on the map
      nearList.push(b);
      return `<li><button class="row" data-near="${nearList.length - 1}">${kindIcon(b.kind)}<span><b>${esc(dn(b.name, b.kind))}</b><small>${label || KHE[b.kind]} · ${fmtD(b.d)} בקו אווירי</small></span><span class="chev">‹</span></button></li>`;
    }).join('');
    return rows ? `<h3>הכי קרוב לנקודה</h3><ul class="list">${rows}</ul>` : '';
  }
  function feats(at, re, now) {                           // rendered features at a point or box, from the layers whose id matches; empty while the style reloads
    try {
      if (!now && !map.isStyleLoaded()) return [];      // in a drive the lines are redrawn all the time: what is on the screen is good enough
      const ids = map.getStyle().layers.map(l => l.id).filter(id => re.test(id));
      return ids.length ? map.queryRenderedFeatures(at, { layers: ids }) : [];
    } catch (e) { return []; }
  }
  const GRADE = { 1: 'דרך עפר טובה, גם לרכב נמוך', 2: 'דרך עפר לכל רכב', 3: 'לרכב עם הנעה כפולה', 4: 'נדרש מרווח גחון גבוה או הילוך כוח', 5: 'נדרשות נעילות ומרווח גחון גבוה' };
  const MKC = { red: '#D1352B', blue: '#1F6FD0', green: '#2F8F4E', black: '#111111', orange: '#F07F1A', purple: '#8B4AB8', yellow: '#D9B612', brown: '#8C5A2B', white: '#FFFFFF' };
  const MKN = { red: 'אדום', blue: 'כחול', green: 'ירוק', black: 'שחור', orange: 'כתום', purple: 'סגול', yellow: 'צהוב', brown: 'חום', white: 'לבן' };
  const mkSign = c => `<svg class="mks" viewBox="0 0 26 19" aria-hidden="true"><rect width="26" height="19" rx="2" fill="#2B2620"/><rect x="1" y="1" width="24" height="17" rx="1" fill="#fff"/><rect x="1" y="6.500" width="24" height="6" fill="${MKC[c] || '#888'}"/></svg>`;
  function markAt(pt, r) {                           // the marked way drawn nearest to a screen point: a road for vehicles before a footpath
    const f = feats([[pt.x - r, pt.y - r], [pt.x + r, pt.y + r]], /^(rd-track-(in|m)|rd-mk-|mk@)/, true).filter(x => x.properties.mk); if (!f.length) return null;
    const near = x => { const g = x.geometry, L = g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : []; let b = 1e9; for (const l of L) for (let i = 1; i < l.length; i++) { const a = map.project(l[i - 1]), c = map.project(l[i]), dx = c.x - a.x, dy = c.y - a.y, q = Math.max(0, Math.min(1, ((pt.x - a.x) * dx + (pt.y - a.y) * dy) / (dx * dx + dy * dy || 1))); b = Math.min(b, Math.hypot(a.x + dx * q - pt.x, a.y + dy * q - pt.y)); } return b; };
    return f.map(x => [near(x), x.properties]).filter(x => x[0] <= r).sort((a, b) => a[0] - b[0])[0]?.[1] || null;
  }
  const wayKind = q => q.kind === 'path' ? 'שביל להולכי רגל, לא לרכב' : q.kind !== 'track' ? 'כביש או רחוב' : (q.g === 1 || q.g === 2) && q.fwd !== 1 ? 'דרך עפר לכל רכב' : q.g >= 3 || q.fwd === 1 ? 'דרך עפר ל-4X4' : 'דרך עפר, בלי דירוג במפה';
  function markHTML(pl) {                            // whom the way at this point is for, and which colour to look for
    if (pl.form || !{ track: 1, trail: 1, pass: 1, point: 1, grid: 1 }[pl.kind]) return ''; const q = markAt(map.project(pl.p), 12); if (!q) return '';
    return `<p class="note mkline">${mkSign(q.mk)}<span><b>${wayKind(q)}</b>סימון שבילים ${MKN[q.mk] || ''}${q.mk2 && MKN[q.mk2] ? ', ויחד איתו ' + MKN[q.mk2] : ''}, לפי המפה</span></p>`;
  }
  function trackAt(pt, r = 9) {                      // the hardest-graded vehicle track drawn near a screen point, or null
    const f = feats([[pt.x - r, pt.y - r], [pt.x + r, pt.y + r]], /^rd-track/).filter(x => x.properties.kind === 'track');
    return f.sort((a, b) => (b.properties.g || 0) - (a.properties.g || 0))[0] || null;
  }
  function gradeHTML(pl) {                           // only where the card is about the road itself: a track, a pass, or a bare point on the map
    if (!{ track: 1, pass: 1, point: 1, grid: 1 }[pl.kind]) return '';
    const t = trackAt(map.project(pl.p)), g = t && t.properties.g, btn = t && pl.kind !== 'track' && !pl.form && !pl.u && SNAP_OK ? ROADBTN2 : '';
    if (!g && btn) return btn;
    if (!g) return pl.kind === 'track' ? '<p class="note grade">למפה אין דירוג לדרך הזאת. דרך בלי דירוג אינה בהכרח דרך קלה.</p>' : '';
    return `<p class="note grade g${g}"><b>${pl.kind === 'track' ? '' : 'הדרך שכאן: '}דירוג ${g} במפה.</b> ${GRADE[g]}. זה דירוג של מתנדבי המפה הפתוחה: אף אחד לא בדק אותו, ומצב הדרך משתנה.</p>${btn}`;
  }
  const resChip = n => `<span class="chip good">בתוך שמורה או גן לאומי${n ? ': ' + esc(n) : ''}</span>`;
  const rsaChip = n => `<span class="chip">שטח שאושר כשמורה או גן, ועוד לא הוכרז${n ? ': ' + esc(n) : ''}</span>`;
  const rsdChip = n => `<span class="chip">תוכנית לשמורה או גן, עוד לא אושרה${n ? ': ' + esc(n) : ''}</span>`;
  function zoneChips(p) {                            // which shaded areas of the map hold this point
    const fs = feats(map.project(p), /^(mil-f|prot-f|prot-f-o|prot-a|prot-d|oslo-f)@/), has = k => fs.find(f => f.layer.id.startsWith(k));
    const o = has('oslo-f');
    return (has('mil-f') ? '<span class="chip warn">בתוך שטח צבאי, לפי המפה</span>' : '') + (has('prot-f') ? resChip(has('prot-f').properties.n) : has('prot-a') ? rsaChip(has('prot-a').properties.n) : has('prot-d') ? rsdChip(has('prot-d').properties.n) : '') +
      (o ? `<span class="chip warn">בתוך שטח ${o.properties.kind}, לפי המפה</span>` : '');
  }
  function zoneChipsAt(p) {                           // the same answer from the terrain file: it holds with a layer switched off, at any zoom, and with no reception
    const zs = zonesAt(p); if (!zs) return null;
    const t = new Set(zs.map(z => z.t)), nm = k => (zs.find(z => z.t === k && z.name) || {}).name;
    return (t.has('mil') ? '<span class="chip warn">בתוך שטח צבאי, לפי המפה</span>' : '') + (t.has('res') ? resChip(nm('res')) : t.has('rsa') ? rsaChip(nm('rsa')) : t.has('rsd') ? rsdChip(nm('rsd')) : '') +
      (t.has('A') ? '<span class="chip warn">בתוך שטח A, לפי המפה</span>' : t.has('B') ? '<span class="chip warn">בתוך שטח B, לפי המפה</span>' : '');
  }
  const off = () => wide() ? [-Math.round(PW() / 2 + 8), 0] : [0, Math.round(35 - innerHeight * 0.23)];
  // ---------- what is known about the point itself: the words of travellers on the open map, fee, water, hours ----------
  let DET = null, detP = null;
  const ensureDet = () => detP || (detP = getJSON(BASE + 'details.json').then(j => { if (j && j.r) DET = j.r.map(r => ({ x: r[0] / 1e5, y: r[1] / 1e5, n: nrm(r[2]), raw: r[2], i: r[3] })); else detP = null; return DET; }));
  function detOf(pl) {                               // the entry that stands on this very point; an area may also be met by its name nearby
    if (!DET || /^(grid|addr|mine|city|town)$/.test(pl.kind) || pl.u) return null;
    const nm = pl.name ? nrm(pl.name) : '', K = Math.cos(rad(pl.p[1])) * 111320, far = AREAK[pl.kind] ? 6000 : 250; let best = null, bd = 1e9;
    for (const r of DET) { const dy = (r.y - pl.p[1]) * 110574; if (dy > far || dy < -far) continue; const d = Math.hypot((r.x - pl.p[0]) * K, dy);
      if (d < bd && (nm ? r.n === nm && d < far : d < 12 && pl.kind !== 'point' && pl.kind !== 'track' || r.n === '' && d < 12 && ICON[pl.kind])) { bd = d; best = r; } }
    return best && best.i;
  }
  // ---------- official notices: army (alerts.json, each with who said it, when, and the days it holds) and the Meteorological Service (through the nonprofit's server, unchanged)
  let AL = null, alP = null, warnB = false, warnE = false;
  const ensureAl = () => alP || (alP = getJSON(BASE + 'alerts.json').then(j => { AL = j && Array.isArray(j.items) && Array.isArray(j.spots) ? j : null; if (!AL) alP = null; return AL; }));
  const W_AREA = { country: 'כל הארץ', north: 'צפון', center: 'מרכז', south: 'דרום' }, W_KIND = { flood: 'שיטפונות', storm: 'סערה', general: 'מזג אוויר', visibility: 'ראות', fire: 'סכנת שרפות' };
  const okWarn = j => !!j && isFinite(+j.at) && +j.at > 0 && Array.isArray(j.w);
  const WARN = () => { const j = LS.get('masei.warn', null); return okWarn(j) ? { at: +j.at * 1000, w: j.w.filter(x => x && W_AREA[x.a] && W_KIND[x.k]).map(x => ({ a: x.a, k: x.k, t: String(x.t || '').slice(0, 160), x: String(x.x || '').slice(0, 900) })) } : null; };
  const wFlood = x => x.k === 'flood' || /שיטפונ|שטפונ|הצפות/.test(x.t + ' ' + x.x);
  const wPast = (x, at) => { const m = /ב-(\d\d?)\/(\d\d?) (?:מ-\d\d?(?::\d\d)? )?עד (\d\d?)(?::\d\d)?/.exec(x.x), n = ilParts(new Date()); return !!m && (n.m === +m[2] ? n.d > +m[1] || n.d === +m[1] && n.h >= +m[3] : n.m === +m[2] % 12 + 1); };      // the hours that the warning itself names are over
  const wUniq = w => { const s = new Set(); return w.filter(x => { const k = x.x.replace(/^עדכון: /, '').slice(0, 60); return !s.has(k) && s.add(k); }); };
  const warnFresh = w => !!w && Date.now() - w.at < 3 * 36e5 && w.at < Date.now() + 6e5;
  async function warnGet() {
    if (!SRV || warnB || navigator.onLine === false) return; const w = WARN(); if (w && Math.abs(Date.now() - w.at) < 10 * 6e4) return;
    warnB = true; try { const j = await srvCall('/warn'); if (okWarn(j)) { LS.set('masei.warn', { at: j.at, w: j.w.slice(0, 40) }); warnE = false; } else warnE = true; } catch (e) { warnE = true; }
    warnB = false; if (cur === alertsView) { const b = $('#wrnBox'); if (b) b.innerHTML = warnHTML(); } else { const b = $('#rWarn'); if (b) b.innerHTML = warnLine(); }
  }
  const IMS_CR = '<p class="sub">המקור: השירות המטאורולוגי הישראלי. הנוסח שלו, בלי שינוי. השירות לא אחראי לשימוש במידע כאן.</p>';
  const warnAt = w => new Date(w.at).toLocaleString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' });
  function warnHTML() {
    const w = WARN(), lnk = '<a class="btn2" target="_blank" rel="noopener" href="https://ims.gov.il/he/warnings">לאתר של השירות המטאורולוגי</a>';
    if (!w) return `<p class="note">${warnB ? 'מביא את האזהרות…' : 'אין לנו כרגע את האזהרות. בודקים באתר הרשמי.'}</p>${lnk}`;
    const old = !warnFresh(w), L = wUniq(w.w).map(x => ({ ...x, past: wPast(x, w.at), sea: /ים גבוה/.test(x.t) })).sort((a, b) => a.past - b.past || wFlood(b) - wFlood(a) || a.sea - b.sea);
    return `${old ? `<p class="note warnbox"><b>זה לא עדכני.</b> נקרא ב-${warnAt(w)}. בודקים באתר הרשמי לפני שיוצאים.</p>` : ''}
      ${L.length ? L.map(x => `<div class="how alr${wFlood(x) && !x.past ? ' hot' : ''}"><b>${W_KIND[x.k]} · ${W_AREA[x.a]}${x.past ? ' · השעות שבאזהרה עברו' : ''}</b><p>${esc(x.x || x.t)}</p>${x.x && x.t ? `<small>${esc(x.t)}</small>` : ''}</div>`).join('') : `<p class="note">בקריאה האחרונה לא הופיעה אזהרה. זה לא אומר שאין סכנה: שיטפון מגיע גם מגשם רחוק.</p>`}
      ${old ? '' : `<p class="sub">נקרא ב-${warnAt(w)}.</p>`}${IMS_CR}${lnk}`;
  }
  function warnLine() {                              // on the screen of a route: only a flood warning, and only when it was read lately
    const w = WARN(); if (!warnFresh(w)) return ''; const f = w.w.filter(x => wFlood(x) && !wPast(x, w.at)); if (!f.length) return '';
    return `<p class="note warnbox"><b>אזהרת שיטפונות או הצפות: ${[...new Set(f.map(x => W_AREA[x.a]))].join(', ')}.</b> לפי השירות המטאורולוגי, נקרא ב-${warnAt(w)}. <button class="lnk" data-act="alerts">לקרוא</button></p>`;
  }
  const alOver = x => !!x.to && new Date().toLocaleDateString('en-CA', { timeZone: TZ }) > x.to, dmy = d => d.split('-').reverse().map(Number).join('.');
  function alertsView() {
    cur = alertsView; if (!AL) ensureAl().then(j => { if (j && cur === alertsView) alertsView(); });
    const row = x => `<div class="how alr"><b>${esc(x.t)}</b><p>${esc(x.x)}</p><small>${esc(x.who)}, ${dmy(x.date)}${x.to ? `. ${alOver(x) ? 'הסתיים' : 'עד'} ${dmy(x.to)}` : ''}. <a class="lnk" target="_blank" rel="noopener" href="${esc(x.url)}">${esc(x.src)}</a></small></div>`;
    view.innerHTML = backTo() + `<h2>אזהרות ועדכונים</h2><p class="sub">מה הודיעו, מי הודיע ומתי.</p>
      <h3>מזג אוויר ושיטפונות</h3><div id="wrnBox">${warnHTML()}</div>
      <h3>הודעות צה"ל למטיילים</h3>${AL ? AL.items.slice().sort((a, b) => alOver(a) - alOver(b)).map(row).join('') + `<p class="sub">נבדק לאחרונה ב-${dmy(AL.checked)}. צה"ל יכול לסגור שטח גם אחרי זה. לפני נסיעה מתאמים מולו.</p>` : '<p class="sub">טוען…</p>'}
      <button class="btn2" data-act="coord">עם מי מתאמים</button>
      ${AL && AL.spots.length ? `<h3>מקומות מסוכנים במפה הפתוחה</h3><p class="sub">מעט מסומנים שם, וזו לא רשימה מלאה. שטחי אש ושטחי A ו-B מסומנים על המפה עצמה.</p><ul class="list">${AL.spots.map((x, i) => `<li><button class="row" data-spot="${i}"><i class="ki dgr">${I.rep}</i><span><b>${esc(x.t)}</b><small>${esc(x.x)}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : ''}
      <p class="note warnbox"><b>ראיתם תחמושת, או חפץ שנראה כמו תחמושת?</b> לא נוגעים, מתרחקים, ומתקשרים ל<a class="lnk" href="tel:100">משטרה, 100</a>.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0; warnGet();
  }
  // ---------- springs: what the Water Authority measured last (water.json, tools/water.py)
  let WT = null, wtP = null;
  const ensureWt = () => wtP || (wtP = getJSON(BASE + 'water.json').then(j => { WT = j && Array.isArray(j.m) ? j : null; if (!WT) wtP = null; return WT; }));
  function waterHTML(pl) {
    if (!WT || !/^(spring|waterfall|water)$/.test(pl.kind)) return ''; const x = WT.m.find(q => Math.abs(q[0] - pl.p[0]) < 5e-4 && Math.abs(q[1] - pl.p[1]) < 5e-4); if (!x) return '';
    const old = Date.now() - Date.parse(x[3]) > 3 * 365 * 864e5, n = x[4];
    return `<h3>מים: מה נמדד כאן</h3><p class="lead2">${n ? `<b>${n < 0.1 ? 'טפטוף, פחות מ-0.1' : n < 10 ? n.toFixed(1).replace('.0', '') : Math.round(n)} ליטר בשנייה</b>` : '<b>לא נמדדה זרימה</b>'}, במדידה האחרונה: ${dmy(x[3])}.${x[5] >= 8 ? ` מתוך ${x[5]} מדידות, ${x[6] ? `ב-${x[6]} לא הייתה זרימה` : 'בכולן הייתה זרימה'}.` : ''}</p><p class="sub">רשות המים, data.gov.il.${old ? ' המדידה ישנה.' : ''} זה לא אומר מה יש כאן היום, ולא שהמים ראויים לשתייה.</p>`;
  }
  // ---------- our own words about places (stories.json, tools/stories.py): each fact from two sources at least, each source linked; where they differ, who says what
  let ST = null, stP = null;
  const ensureSt = () => stP || (stP = getJSON(BASE + 'stories.json').then(j => { ST = j && Array.isArray(j.s) && Array.isArray(j.t) && Array.isArray(j.r) ? Object.assign(j, { by: new Map(j.s.map(x => [x.id, x])) }) : null; if (!ST) stP = null; return ST; }));
  const stFor = pl => ST && pl && pl.name && okP(pl.p) && pl.kind !== 'user' && pl.kind !== 'mine' && ST.s.find(x => x.on.includes(pl.name) && hav(x.p, pl.p) < 6000) || null;
  const ext = (u, t) => u ? `<a target="_blank" rel="noopener" href="${esc(u)}">${t}</a>` : t;
  const TLH = 'נאסף ממקורות פומביים ולא נבדק בשטח בידי העמותה. ט.ל.ח.';
  const knownHTML = (k, h) => k && k.length ? `<div class="known"><h3>${h || 'מה ידוע, ומי אמר'}</h3><ul>${k.map(x => `<li>${esc(x[0])}<small>${ext(x[2], esc(x[1]))}</small></li>`).join('')}</ul><small>${TLH}</small></div>` : '';
  const roadKnown = name => { const x = ST && name && ST.r.find(q => q.n === name); return x ? knownHTML(x.k) : ''; };
  const strs = k => { const v = LS.get(k, []); return Array.isArray(v) ? v.filter(x => typeof x === 'string') : []; }, been = () => strs('masei.been');
  const teaseOf = t => { const m = String(t), i = m.indexOf('. ', 40), a = i > 0 && i < m.length * .6 ? i + 2 : 0; return m.slice(0, m.lastIndexOf(' ', a + 70 < m.length * .75 ? a + 70 : Math.round(m.length * .6))); };      // the first sentence whole, and the beginning of the next
  function storyHTML(pl) {
    const x = stFor(pl); if (!x) return roadKnown(pl.name);
    const reg = regOk() || !SRV, tr = ST.t.filter(t => t.s.includes(x.id)), nx = x.nx.map(i => ST.by.get(i)).filter(Boolean);
    return `<div class="story"><h3>${x.n === pl.name ? 'הסיפור של המקום' : esc(x.n)}</h3><p>${esc(x.t)}</p>${reg ? `<p>${esc(x.m)}</p>` : `<p class="tease">${esc(teaseOf(x.m))}…</p><button class="cta" data-act="reg">להמשך הסיפור. מספיק שם</button>`}${voBtn('p:' + x.id)}<div class="chips"><span class="chip">הגעה: ${esc(x.a)}</span></div>${Array.isArray(x.q) ? `<details class="ask"><summary><small>שאלה לרכב</small><b>${esc(x.q[0])}</b><i>לתשובה</i></summary><p>${esc(x.q[1])}</p></details>` : ''}
      ${nx.length ? `<h4>לאן ממשיכים מכאן</h4><ul class="list">${nx.map(n => `<li><button class="row" data-act="stgo" data-v="${n.id}">${kindIcon('ruins')}<span><b>${esc(n.n)}</b><small>${fmtD(hav(x.p, n.p) / 1000)} בקו אווירי</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : ''}
      ${tr.map(t => `<button class="btn2" data-act="sttrail" data-v="${t.id}">כל התחנות: ${esc(t.n)}</button>`).join('')}
      ${reg ? `<button class="sw" role="switch" aria-checked="${been().includes(x.id)}" data-act="stbeen" data-v="${x.id}"><span><b>הייתי כאן</b><small>נשמר בטלפון שלכם בלבד</small></span><i></i></button>` : ''}
      <small>כתבנו בעצמנו, מעובדות שמופיעות בשני מקורות לפחות (${ST.d}): ${x.src.map(q => ext(q[1], esc(q[0]))).join(' · ')}.</small></div>${knownHTML(x.k)}`;
  }
  const stGo = id => { const x = ST && ST.by.get(id); if (!x) return; const e = IDX && IDX.e.filter(q => x.on.includes(q[0])).map(q => [hav(x.p, [q[2], q[3]]), q]).sort((a, b) => a[0] - b[0])[0]; const from = view.querySelector('[data-act=stmap]') ? 'stback' : state.place && view.querySelector('.story') ? state.place.from : undefined; if (from !== 'stback' && stMk.length) stPins(null); openPlace(e ? { name: e[1][0], kind: IDX.k[e[1][1]], p: [e[1][2], e[1][3]], x: e[1][4], from } : { name: x.on[0], kind: 'ruins', p: x.p, from }); };
  function storiesView(id) {
    cur = () => storiesView(id); const me0 = cur; state.stId = id || ''; if (!id && stMk.length) stPins(null);
    if (!ST || !IDX) { view.innerHTML = backTo() + '<h2>סיפורי דרך</h2><p class="sub">טוען…</p>'; Promise.all([ensureSt(), ensureIdx()]).then(() => { if (cur === me0) ST ? storiesView(id) : (view.innerHTML = backTo() + '<h2>סיפורי דרך</h2><p class="note">הסיפורים לא נטענו. מנסים שוב כשיש קליטה.</p>'); }); snap(wide() ? 'half' : 'full'); return; }
    const t = id && ST.t.find(x => x.id === id), b = been(), reg = regOk() || !SRV, me = freshPos(600000) ? state.pos : null, cnt = q => reg && q.s.some(i => b.includes(i)) ? ` · הייתם ב-${q.s.filter(i => b.includes(i)).length} מתוך ${q.s.length}` : '';
    if (!t) view.innerHTML = `${backTo()}<h2>סיפורי דרך</h2><p class="sub">מקומות שמתחברים לדרך אחת. בכל תחנה: מה היה כאן, איך מגיעים, ולאן ממשיכים.</p><ul class="list">${ST.t.map(q => `<li><button class="row" data-act="sttrail" data-v="${q.id}">${kindIcon('her')}<span><b>${esc(q.n)}</b><small>${esc(q.x)} ${plural(q.s.length, 'תחנה אחת', 'תחנות')}${cnt(q)}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>
      <p class="note">${plural(ST.s.length, 'מקום אחד', 'מקומות')} בסבב הראשון, ומוסיפים. ${TLH}</p>`;
    else view.innerHTML = `<button class="back" data-act="stories">› כל הסיפורים</button><h2>${esc(t.n)}</h2><p class="sub">${esc(t.x)}${cnt(t).replace(' · ', '<br>')}</p><ul class="list">${t.s.map((i, n) => { const x = ST.by.get(i), pv = n && ST.by.get(t.s[n - 1]); return `<li><button class="row" data-act="stgo" data-v="${i}"><i class="ki"><b>${reg && b.includes(i) ? '✓' : n + 1}</b></i><span><b>${esc(x.n)}</b><small>${esc(x.a)} · ${me ? fmtD(hav(me, x.p) / 1000) + ' מכם' : pv ? fmtD(hav(pv.p, x.p) / 1000) + ' מהתחנה הקודמת' : 'כאן מתחילים'}</small></span><span class="chev">‹</span></button></li>`; }).join('')}</ul><button class="btn2" data-act="stmap">לראות את כולן על המפה</button><p class="note">זה סיפור, ולא מסלול נסיעה. חלק מהתחנות דורשות 4X4 או תיאום, וזה כתוב בכל אחת. ${TLH}</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function stOnRoute(r) {
    if (!ST) return ''; const a = ST.s.map(x => ({ x, ...project(r, x.p) })).filter(q => q.d < 1500).sort((p, q) => p.s - q.s); if (!a.length) return '';
    return `<h3>סיפורים לאורך הדרך</h3><ul class="list">${a.map(({ x, s }) => `<li><button class="row" data-act="stgo" data-v="${x.id}">${kindIcon('ruins')}<span><b>${esc(x.n)}</b><small>ק"מ ${fmtKm(s / 1000)} · ${esc(x.t.split('. ')[0].slice(0, 90))}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`;
  }
  // ---------- rescues (0.23): the calls that are open now, as Liri tells the server, and the rescues that ended, with the volunteers who came (rescues.json, tools/rescues.py).
  // An area and never a place; nothing about the caller; nothing about how long anyone waited.
  let RS = null, rsP = null, rsMk = [];
  const ensureRs = () => rsP || (rsP = getJSON(BASE + 'rescues.json').then(j => { RS = j && Array.isArray(j.s) && j.w && Array.isArray(j.team) ? j : null; if (!RS) rsP = null; return RS; }, () => { rsP = null; return null; }));
  const rsDay = d => new Date(d + 'T12:00:00Z').toLocaleDateString('he-IL', { timeZone: TZ, weekday: 'long', day: 'numeric', month: 'numeric', year: 'numeric' });
  const CALL_ST = { open: 'מחפשים מתנדב', taken: 'מתנדב בדרך', done: 'נסגרה' };
  const okCall = c => c && Number.isInteger(c.n) && Object.hasOwn(CALL_ST, c.st) && typeof c.area === 'string' && okP(c.p) && Number.isFinite(c.at);
  // what the phone knows is shown only while it is fresh: an old "open" would send someone to a car that is long gone
  const callsNow = () => { const d = srvData(); return SRV && Date.now() - d.t < 45 * 60e3 ? { t: d.t, a: d.calls.filter(okCall).sort((a, b) => 'otd'.indexOf(a.st[0]) - 'otd'.indexOf(b.st[0]) || (b.pri === 1) - (a.pri === 1) || b.at - a.at) } : { t: 0, a: [] }; };
  const callWhen = t => { const d = new Date(t * 1000); return `${d.toLocaleDateString('he-IL', { timeZone: TZ, weekday: 'long', day: 'numeric', month: 'numeric' })}, ${HM(d)}`; };
  const callHTML = c => { const me = freshPos(600000) ? state.pos : null, km = me ? hav(me, c.p) / 1000 : 0;
    return `<div class="call ${c.st}"><div class="callh"><b>${esc(c.area)}</b><span>${CALL_ST[c.st]}</span></div>${c.pri === 1 && c.st === 'open' ? '<p class="pri"><b>קריאה בעדיפות.</b> הפרטים אצל לירי, למתנדבים מאושרים.</p>' : ''}${c.st === 'done' ? '' : `<p>${[c.car, c.what].filter(Boolean).map(x => esc(x)).join('. ')}</p>${c.need ? `<p><b>מה צריך:</b> ${esc(c.need)}</p>` : ''}`}
      ${c.st === 'done' ? '' : `<small>נפתחה ב${esc(callWhen(c.at))}${me ? ` · בערך ${Math.max(1, Math.round(km))} ק"מ מכם` : ''}</small>`}${c.st === 'open' ? `<a class="cta" target="_blank" rel="noopener" href="https://wa.me/${LIRI}?text=${encodeURIComponent('יכול לצאת לקריאה ' + c.n)}">אני יכול לצאת</a>` : ''}${c.st === 'done' || FRAMED ? '' : `<button class="rsfix" data-act="rsfix" data-k="1" data-n="קריאה ${c.n}, ${esc(c.area)}">הפרטים כבר לא נכונים?</button>`}</div>`; };
  // An open call stands on everyone's map, at every zoom: a car that is stuck, in red while a volunteer is looked for, in amber once one is on the way (0.32). The place is an area of about two kilometres.
  const CARI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 15.500v-3l2-4.500h9l3 4 4 1v2.500"/><circle cx="7.500" cy="16" r="2"/><circle cx="17" cy="16" r="2"/><path d="M2 20c2-1.500 4 1.200 6.500 0s4 1.200 6.500 0 4 1.200 7 0"/></svg>', CALL_KM = 40;
  const callMk = new Map(), callLive = () => REST.on || FRAMED ? [] : callsNow().a.filter(c => c.st !== 'done'), callFar = c => { const p = freshPos(1800000) ? state.pos : null; return p ? hav(p, c.p) / 1000 : null; };
  const callNear = () => callLive().map(c => ({ c, km: callFar(c) })).filter(x => x.km != null && x.km <= CALL_KM && x.c.st === 'open').sort((a, b) => a.km - b.km), callKm = k => k < 2 ? 'ממש בסביבה שלכם' : `בערך ${Math.round(k)} ק"מ מכם`;
  function callDraw() {
    const L = callLive(), ids = new Set(L.map(c => c.n + c.st + c.p)); for (const [k, m] of callMk) if (!ids.has(k)) { m.remove(); callMk.delete(k); }
    for (const c of L) { const k = c.n + c.st + c.p; if (callMk.has(k)) continue; const d = document.createElement('button'); d.className = 'callpin ' + c.st; d.innerHTML = `${CARI}<b>${c.st === 'open' ? 'רכב תקוע' : 'מתנדב בדרך'}</b>`; d.addEventListener('click', ev => { ev.stopPropagation(); callOpen(c.n); }); callMk.set(k, mark(d, c.p, `רכב תקוע, ${c.area}. ${CALL_ST[c.st]}`, { anchor: 'bottom' })); d.removeAttribute('role'); }
    const b = $('#callBox'); if (b) b.innerHTML = callHome(); if (cur === callView && callSig() !== callS) callView(true);
  }
  const callHome = () => { const J = jobGet(); if (J && !REST.on) return `<div class="how callnow"><b>החילוץ שלכם, קריאה ${J.n}</b><p>${esc(J.area || 'הניווט, הטלפון והעדכונים במקום אחד.')}</p><button class="cta" data-act="job">לעמוד החילוץ</button></div>`; const x = callNear()[0]; return x ? `<div class="how callnow"><b>רכב תקוע, ${callKm(x.km)}</b><p>${esc(x.c.area)}${x.c.car ? '. ' + esc(x.c.car) : ''}${x.c.m ? ` · ${plural(x.c.m, 'הודעה אחת', 'הודעות')} בשיחה` : ''}</p><button class="cta" data-act="callgo" data-v="${x.c.n}">מה קרה, ומה צריך</button></div>` : ''; };
  let callN = 0, callS = '';
  const callSig = () => { const c = callsNow().a.find(x => x.n === callN); return c ? [c.n, c.st, c.area, c.p, c.car, c.what, c.need].join('|') : '-'; };
  function callOpen(n) { callN = +n; TK.n === callN || tkNew(callN); if (state.nav || state.rec) return callView(); callView(); const c = callLive().find(x => x.n === callN); if (c) map.easeTo({ center: c.p, zoom: Math.max(11, Math.min(13, map.getZoom())), duration: 600, padding: pad() }); }
  function callView(stay) {
    tkRead(); const y0 = stay === true ? view.scrollTop : 0; cur = callView; callS = callSig(); const c = callsNow().a.find(x => x.n === callN), g = tkGuest(callN);
    view.innerHTML = backTo() + (c ? `<h2>${g ? 'הקריאה שלכם' : c.st === 'open' ? 'רכב תקוע' : c.st === 'taken' ? 'מתנדב בדרך לרכב' : 'הקריאה נסגרה'}</h2>${g ? callHTML(c).replace(/<a class="cta".*?<\/a>/, '') : callHTML(c)}${c.st === 'done' ? '' : `${SRV && !FRAMED && !CAR ? `<h3>שיחה על הקריאה</h3><div id="tkBox" aria-live="polite">${tkList()}</div><div id="tkSay">${tkSayHTML()}</div>` : ''}<ul class="facts"><li><b>המקום מסומן בערך, בטווח של כשני ק"מ.</b> המיקום המדויק עובר רק למתנדב שיוצא.</li><li><b>יוצאים רק אחרי שלירי מאשרת.</b> כך לא נוסעים שניים לאותה קריאה.</li><li>החילוץ הוא מהשטח לכביש, בהתנדבות.</li></ul>`}` : '<h2>הקריאה כבר לא פעילה</h2><p class="sub">היא נסגרה, או שאין עכשיו מידע מעודכן.</p>') + '<button class="btn2" data-act="rescues">כל הקריאות, והמחלצים שלנו</button>';
    if (stay !== true) { snap(tkGuest(callN) && !wide() ? 'full' : 'half'); view.scrollTop = 0; } else view.scrollTop = y0; tkTick(true);
  }
  // ---------- the talk about an open call (0.44): anyone reads, the registered write, and the one who is stuck comes in by a link of his own (#call=N.key). Ready words first. "I am coming" is said only through Liri.
  const TKW = { u: [['near', 'אני קרוב לאזור'], ['winch', 'יש לי כננת'], ['strap', 'יש לי רצועה ושאקלים'], ['how', 'איך הדרך לשם?'], ['more', 'צריך כאן עוד רכב'], ['only', 'רק רכב 4X4 מגיע לשם'], ['good', 'הדרך לשם נוחה']], g: [['here', 'אנחנו עדיין כאן'], ['only', 'רק רכב 4X4 מגיע לשם'], ['good', 'הדרך לשם נוחה'], ['free', 'הרכב השתחרר']] };
  let TK = { n: 0, L: null, t: 0, x: '', busy: false, no: '', off: false }, tkT = 0; const tkNew = n => { TK = { n, L: null, t: 0, x: '', busy: false, no: '', off: false }; };
  const tkGuest = n => { const g = LS.get('masei.guest', null); return g && g.n === n && /^[0-9a-f]{32}$/.test(g.k || '') ? g.k : ''; }, tkRead = () => { const e = $('#tkX'); if (e) TK.x = e.value.slice(0, 160); };
  const tkList = () => !TK.L ? `<p class="note">${TK.off ? 'אין קליטה עכשיו. השיחה תעלה כשתחזור.' : 'פותחים את השיחה…'}</p>` : !TK.L.length ? '<p class="note">עוד לא כתבו כאן. שאלה אחת, או "יש לי כננת", יכולות לעזור.</p>' : `<ul class="tk">${TK.L.map(m => `<li class="${m.me ? 'tkme' : ''}${m.g ? ' tkg' : m.v ? ' tkv' : ''}"><small><b>${esc(m.by)}</b> · ${HM(new Date(m.t * 1000))}</small><p>${esc(m.x)}</p>${m.me ? `<button class="lnk" data-act="tkdel" data-v="${esc(m.i)}">למחוק</button>` : regOk() || tkGuest(callN) || cur === jobView ? `<button class="lnk" data-act="tkrep" data-v="${esc(m.i)}" aria-label="לדווח על ההודעה של ${esc(m.by)}">לדווח</button>` : ''}</li>`).join('')}</ul>`;
  function tkSayHTML() {
    const g = tkGuest(callN); if (state.nav && state.nav.gps || state.rec) return '<p class="note">כותבים כשעוצרים. בזמן הנסיעה אפשר רק לקרוא.</p>';
    if (!g && !regOk() && cur !== jobView) return '<button class="btn2" data-act="tkreg">להירשם בשם בלבד, ולכתוב</button>';
    return `${TK.no === 'come' ? `<div class="note"><b>יוצאים לקריאה רק דרך לירי.</b> כך מי שתקוע יודע בדיוק מי מגיע אליו.<a class="cta" target="_blank" rel="noopener" href="https://wa.me/${LIRI}?text=${encodeURIComponent('יכול לצאת לקריאה ' + callN)}">לכתוב ללירי שאני יכול לצאת</a></div>` : TK.no === 'free' ? `<div class="note"><b>שמחים לשמוע.</b> כתבו גם ללירי, כדי שהמתנדבים ידעו והקריאה תיסגר.<a class="cta" target="_blank" rel="noopener" href="https://wa.me/${LIRI}?text=${encodeURIComponent('הרכב השתחרר, אפשר לסגור את קריאה ' + callN)}">לעדכן את לירי</a></div>` : ''}<div class="tkw" role="group" aria-label="הודעות מוכנות">${TKW[g ? 'g' : 'u'].map(w => `<button class="opt" data-act="tkw" data-v="${w[0]}"${TK.busy ? ' disabled' : ''}>${w[1]}</button>`).join('')}</div>
      <div class="gcall"><input class="field" id="tkX" maxlength="160" enterkeyhint="send" autocomplete="off" aria-label="הודעה קצרה" placeholder="או כמה מילים" value="${esc(TK.x)}"><button class="mini" data-act="tksend"${TK.busy ? ' disabled' : ''}>שליחה</button></div><p class="note">כולם רואים את השיחה. בלי טלפון ובלי מיקום מדויק: אלה עוברים רק דרך לירי. השיחה נמחקת כשהקריאה נסגרת. בסכנה מתקשרים ל-100 או ל-101.</p>`;
  }
  const tkHere = () => cur === callView || cur === jobView, tkDraw = say => { if (!tkHere()) return; const b = $('#tkBox'), h = tkList(); if (b && b.dataset.h !== h) { b.innerHTML = h; b.dataset.h = h; } if (say) { tkRead(); const q = $('#tkSay'); if (q) q.innerHTML = tkSayHTML(); } };
  const tkAuth = () => { const g = tkGuest(callN), J = jobGet(); return J && J.n === callN ? { v: J.k } : g ? { g } : regOk() ? { uid: REG().id, utok: REG().tok } : {}; };
  function tkTick(now) {
    clearTimeout(tkT); if (!tkHere() || !SRV || FRAMED || CAR || REST.on) return; const n = callN; tkT = setTimeout(tkTick, 12000); if (cur === callView && !callsNow().a.some(c => c.n === n && c.st !== 'done') || TK.busy || document.visibilityState === 'hidden' || now === true && Date.now() - TK.t < 4000) return;
    srvCall('/talk', Object.assign({ n }, tkAuth())).then(j => { if (TK.n !== n) return; TK.t = Date.now(); TK.off = false; TK.L = j.m; tkDraw(); }).catch(e => { if (TK.n !== n) return; if (e.code === 403 && tkGuest(n)) LS.set('masei.guest', null); if (e.code === 404) return srvPull(true); TK.off = !e.code; if (!TK.L) tkDraw(); });
  }
  async function tkDo(b, ok) {
    if (TK.busy) return; const n = callN; tkRead(); TK.busy = true; TK.no = ''; tkDraw(true);
    try { const j = await srvCall('/talk', Object.assign({ n }, tkAuth(), b)); if (TK.n !== n) return; if (j.no) { TK.no = j.no === 'come' ? 'come' : ''; if (j.no === 'rest') toast('בשבת ובחג השיחה סגורה.'); if (j.no === 'empty') toast('כותבים כמה מילים, בלי מספרים וקישורים.'); } else { TK.L = j.m; TK.t = Date.now(); if (b.x) { TK.x = ''; const e = $('#tkX'); if (e) e.value = ''; } if (b.k === 'free') TK.no = 'free'; if (b.a === 'say') srvCount('talk'); if (ok) toast(ok, 3600); } }
    catch (e) { toast(e.code === 429 ? 'הרבה הודעות ברצף. מחכים כמה דקות.' : e.code === 404 ? 'הקריאה נסגרה, והשיחה איתה.' : e.code === 401 ? 'השרת לא מזהה את ההרשמה הזאת.' : 'לא נשלח. מנסים שוב כשיש קליטה.', 4600); if (e.code === 404) srvPull(true); }
    finally { TK.busy = false; tkDraw(true); }
  }
  const tkSend = () => { tkRead(); const x = TK.x.trim(); if (x.length < 2) return toast('כותבים כמה מילים.'); tkDo({ a: 'say', x }); };
  // ---------- the page of the volunteer who took a call (0.45): #job=N.key&p=lat,lon&t=phone, from the message that Liri sends him. The exact place and the telephone stay on this phone, and go when the rescue is over.
  const jobGet = () => { const j = LS.get('masei.job', null); return j && Number.isInteger(j.n) && /^[0-9a-f]{32}$/.test(j.k || '') && Date.now() - (+j.at || 0) < 2 * 864e5 ? j : null; }, jobSet = ch => { const j = jobGet(); if (j) LS.set('masei.job', Object.assign(j, ch)); return j; };
  const JOBW = { out: 'יצאתי לדרך', there: 'הגעתי לרכב', done: 'החילוץ הסתיים', self: 'הפונה הסתדר', off: 'לא אגיע' }; let jobT = 0, jobBusy = false, jobS = '';
  const jobSig = j => JSON.stringify([j.st, j.js, j.end, j.area, j.car, j.what, j.need, j.liri, (j.q || []).length]);
  function jobLand(n, k, p, t) {
    const o = jobGet(), a = p ? p.split(',').map(Number) : null, tel = (t || '').replace(/[^\d+]/g, '').replace(/^\+?972/, '0'); if (o && o.n === n && o.k === k && !a) return jobView();
    LS.set('masei.job', { n, k, p: a && okP([a[1], a[0]]) ? [a[1], a[0]] : null, t: /^05\d{8}$/.test(tel) ? tel : '', at: Date.now(), js: '', q: [] }); jobView();
  }
  function jobView(stay) {
    const J = jobGet(); if (!J) return home(); if (stay === true) tkRead(); const y0 = stay === true ? view.scrollTop : 0; cur = jobView; callN = J.n; TK.n === J.n || tkNew(J.n); jobS = jobSig(J);
    const at = J.p || J.ap, wa = w => `https://wa.me/${LIRI}?text=${encodeURIComponent(w)}`, fin = J.end || J.js === 'done' || J.js === 'self' || J.js === 'off', next = J.js === 'there' ? 'done' : J.js === 'out' ? 'there' : 'out', say = fin && !J.liri && JOBW[J.js] && !J.told;
    view.innerHTML = backTo() + `<h2>${fin ? J.js === 'off' ? 'תודה שעדכנתם' : 'כל הכבוד, ותודה' : 'החילוץ שלכם'}</h2><p class="sub">קריאה ${J.n}${J.area ? ', ' + esc(J.area) : ''}</p>
      ${say ? `<div class="note"><b>עוד צעד אחד: לספר ללירי.</b> כך הקריאה מתעדכנת אצל כולם.<a class="cta" data-act="jobtold" target="_blank" rel="noopener" href="${wa(`קריאה ${J.n}: ${JOBW[J.js]}`)}">לשלוח ללירי "${JOBW[J.js]}"</a></div>` : ''}
      ${fin ? `${J.js === 'off' ? '' : `<p>צילמתם? סרטון קצר ללירי, עם הקול שלכם: מה קרה, ואיך יצאתם.</p><a class="btn2" target="_blank" rel="noopener" href="${wa(`סרטון מקריאה ${J.n}`)}">לשלוח סרטון ללירי</a>`}<button class="btn2" data-act="jobend">לסיים, ולמחוק את הפרטים מהטלפון</button>` : `
      <div class="call taken">${[J.car, J.what].filter(Boolean).length ? `<p>${[J.car, J.what].filter(Boolean).map(x => esc(x)).join('. ')}</p>` : ''}${J.need ? `<p><b>מה צריך:</b> ${esc(J.need)}</p>` : ''}${J.p ? '<small>המיקום המדויק נשאר רק בטלפון הזה.</small>' : '<small>המיקום כאן בערך, בטווח של כשני ק"מ. המיקום המדויק בהודעה של לירי.</small>'}</div>
      ${at ? `<div class="two"><button class="cta" data-act="jobgo">לנווט במסעי</button><a class="btn2" target="_blank" rel="noopener" href="https://waze.com/ul?ll=${at[1]},${at[0]}&navigate=yes">ב-Waze</a></div>` : ''}${J.t ? `<a class="btn2" href="tel:${J.t}">להתקשר לפונה</a>` : ''}
      <h3>איפה זה עומד</h3><ol class="jst">${['out', 'there', 'done'].map(k => `<li class="${(k === 'out' && J.js || k === 'there' && J.js === 'there') ? 'on' : ''}">${JOBW[k]}</li>`).join('')}</ol><button class="cta" data-act="jobst" data-v="${next}"${jobBusy ? ' disabled' : ''}>${JOBW[next]}</button>
      <div class="tkw"><button class="opt" data-act="jobst" data-v="help">צריך עוד רכב</button><button class="opt" data-act="jobst" data-v="self">הפונה הסתדר לבד</button><button class="opt" data-act="jobst" data-v="off">לא אגיע</button></div>${(J.q || []).length ? '<p class="note">אין קליטה. העדכון שמור, ויישלח לבד.</p>' : ''}
      <details class="votx" ${J.js === 'there' ? '' : 'open'}><summary>לפני שיוצאים</summary><ul class="plain"><li>מדברים עם הפונה, ומוודאים שעדיין צריך חילוץ, ושהוא אישר את תנאי החילוץ.</li><li>יוצאים רק לחילוץ שמתאים לרכב, לציוד ולניסיון. אתם מחליטים אם לצאת, ובאחריותכם.</li><li>אומרים למישהו בבית לאן נוסעים.</li></ul></details>
      <details class="votx" ${J.js === 'there' ? 'open' : ''}><summary>ליד הרכב</summary><ul class="plain"><li><b>קודם אנשים.</b> פצוע או סכנה: 101 או 100.</li><li><b>לא עומדים בקו של רצועה או כבל כננת במתיחה.</b> גם לא הפונה והילדים.</li><li>מחלצים מהשטח לכביש. בדרכים סלולות יש גרר.</li><li>מצלמים סרטון קצר, כשבטוח.</li></ul>${/חול/.test(J.what || '') ? voBtn('sand') : ''}</details>
      <h3>שיחה על הקריאה</h3><div id="tkBox" aria-live="polite">${tkList()}</div><div id="tkSay">${tkSayHTML()}</div>`}`;
    if (stay !== true) { snap(wide() ? 'half' : 'full'); view.scrollTop = 0; } else view.scrollTop = y0; tkTick(true); jobTick(true);
  }
  function jobIn(j) { const o = jobGet(); if (!o || o.n !== j.n) return; jobSet({ st: j.st, js: (o.q || []).length ? o.js : j.js || (o.js === 'off' ? 'off' : ''), area: j.area, car: j.car, what: j.what, need: j.need, ap: j.p, liri: j.liri, end: j.st === 'done' ? 1 : 0 }); }
  async function jobTick(now) {
    clearTimeout(jobT); const J = jobGet(); if (!J || !SRV || REST.on) return; if (cur === jobView || (J.q || []).length) jobT = setTimeout(jobTick, 20000); if (jobBusy || navigator.onLine === false || J.js === 'off' && !(J.q || []).length) return; jobBusy = true;
    try { let q = (jobGet().q || []).slice(); do { const r = await srvCall('/job', Object.assign({ n: J.n, k: J.k }, q.length ? { s: q[0] } : {})); if (q.length) { q.shift(); jobSet({ q }); } jobIn(r); } while (q.length); }
    catch (e) { if (e.code === 403 || e.code === 404) { const o = jobGet(); if (o && !['done', 'self', 'off'].includes(o.js)) { LS.set('masei.job', null); if (cur === jobView) { home(); toast('הקריאה כבר לא אצלכם. הפרטים נמחקו מהטלפון.', 5200); } } else jobSet({ q: [] }); } }
    finally { jobBusy = false; const o = jobGet(); if (cur === jobView && o && jobSig(o) !== jobS) jobView(true); }
  }
  function jobMark(s, t) {
    const J = jobGet(); if (!J) return; if ((s === 'off' || s === 'self' || s === 'done') && !t.dataset.sure) { t.dataset.sure = 1; const w = t.textContent; t.textContent = 'לוחצים שוב: ' + JOBW[s]; setTimeout(() => { if (t.isConnected) { t.textContent = w; delete t.dataset.sure; } }, 5000); return; }
    jobSet(Object.assign({ q: (J.q || []).concat(s) }, s === 'help' ? {} : { js: s })); if (s === 'help') toast('כתוב בשיחה: צריך כאן עוד רכב.', 3600); buzz(30); srvCount('job'); jobView(true); jobTick();
  }
  async function tkLand(n, k) {                      // the link of the one who is stuck, or a notice that someone answered
    if (k) LS.set('masei.guest', { n, k, t: Date.now() }); for (let i = 0; i < 12 && !callsNow().a.some(c => c.n === n); i++) { if (i % 4 === 0) srvPull(true); await new Promise(r => setTimeout(r, 700)); } callOpen(n);
  }
  function callAhead() {                             // in a drive or a recording: each open call that is near is told once, in one line that can be passed over
    if (CAR || state.strip || REST.on || Date.now() - (state.callT || 0) < 20000) return; state.callT = Date.now(); const said = state.callSaid = state.callSaid || new Set(), x = callNear().find(q => q.km <= 25 && !said.has(q.c.n)); if (!x) return;
    said.add(x.c.n); stripSet({ t: 'call', n: x.c.n, w: `רכב תקוע, ${callKm(x.km)}` }, 25000); buzz(40); sayAfter(`יש קריאת חילוץ, ${x.km < 2 ? 'ממש בסביבה' : 'בערך ' + Math.round(x.km) + ' קילומטר מכם'}. הפרטים על המסך, כשעוצרים.`, 3);
  }
  function rsPins(a) { rsMk.forEach(m => m.remove()); rsMk = (a || []).map(x => { const d = document.createElement('button'); d.className = 'stpin rs' + (x.st ? ' ' + x.st : ''); d.textContent = x.st ? '!' : '✓'; d.addEventListener('click', ev => { ev.stopPropagation(); if (state.nav) return; if (x.st) rescuesView(); else { rescuesView(''); const e = view.querySelector(`[data-rs="${x.id}"]`); if (e) { snap(wide() ? 'half' : 'full'); view.scrollTop = Math.max(0, e.offsetTop - 50); } } }); return mark(d, x.p, x.area ? 'קריאה, ' + x.area : 'חילוץ, ' + x.a, {}); }); }
  // who asked not to appear is not there, with the stories that name him: the administrator takes a name off, and the phones hear of it with the next data
  const rsOff = () => srvData().hid || [];
  const rsAll = () => { const off = rsOff(), names = off.map(k => (RS.w[k] || {}).n || k); return RS.s.filter(x => !x.w.some(k => off.includes(k)) && !names.some(n => x.x.includes(n))); };
  // a route that passes where we already pulled cars out of mud (the points are areas, so within four kilometres); louder when rain fell or is coming there
  function mudHTML(r) {
    if (!RS || r.cat === 'trail') return '';
    const near = rsAll().filter(x => x.m && distToRoute(r, x.p) < 4000); if (!near.length) return '';
    const w = wxOf(r), day = n => new Date(Date.now() + n * 864e5).toLocaleDateString('en-CA', { timeZone: TZ }), wet = !!w && w.days.some(d => d && d.d >= day(-1) && d.d <= day(1) && +d.mm >= 1), a = [...new Set(near.map(x => x.a))].slice(0, 3).join(', ');
    return `<div class="${wet ? 'mudbox wet' : 'mudbox'}">${tri(G.wheel)}<span><b>${wet ? 'גשם, ובסביבת המסלול כבר חילצנו רכבים מבוץ.' : 'בסביבת המסלול כבר חילצנו רכבים מבוץ.'}</b> ${esc(a)}. ${wet ? 'דרך עפר שנראית יבשה יכולה להיות רכה מתחת.' : 'אחרי גשם הדרך כאן יכולה להיות אחרת.'} <button class="lnk" data-act="rescues">מה קרה שם</button></span></div>`;
  }
  const mudPaint = r => { const b = document.getElementById('mudBox'); if (b && state.sel === r.id) b.innerHTML = mudHTML(r); };
  const rsPic = x => x.g ? `<img class="rsimg" loading="lazy" width="800" height="533" src="${BASE}rs/${esc(x.g)}.jpg" alt="${esc('מהשטח: ' + x.t + ', ' + x.a)}">` : '';
  const rsCard = x => `<li class="rsc" data-rs="${x.id}">${rsPic(x)}<small>${esc(rsDay(x.d))} · ${esc(x.a)}</small><h4>${esc(x.t)}</h4><p>${esc(x.x)}</p>${x.w.some(k => k !== state.rscId) ? `<div class="chips">${x.w.filter(k => k !== state.rscId).map(k => `<button class="chip" data-act="rswho" data-v="${k}">תודה, ${esc(RS.w[k].n)}</button>`).join('')}</div>` : ''}${x.u && /^https:\/\/www\.instagram\.com\//.test(x.u) ? `<a class="btn2" target="_blank" rel="noopener" href="${esc(x.u)}">לראות את הסרטון באינסטגרם</a>` : ''}</li>`;
  function rescuesView(id) {
    if (id === undefined) id = state.rscId || ''; cur = rescuesView; state.rscId = id; const me0 = state.rscId;
    if (stMk.length) stPins(null);
    if (!RS) { view.innerHTML = backTo() + '<h2>המחלצים שלנו</h2><p class="sub">טוען…</p>'; ensureRs().then(() => { if (cur !== rescuesView || state.rscId !== me0) return; if (RS) rescuesView(id); else view.innerHTML = backTo() + '<h2>המחלצים שלנו</h2><p class="note">הסיפורים לא נטענו. מנסים שוב כשיש קליטה.</p>'; }); snap(wide() ? 'half' : 'full'); return; }
    const off = rsOff(), ALL = rsAll(); if (off.includes(id)) id = state.rscId = '';
    const w = id && Object.hasOwn(RS.w, id) ? RS.w[id] : null, S = w ? ALL.filter(x => x.w.includes(id)) : ALL, C = callsNow(), live = C.a.filter(c => c.st !== 'done');
    const people = Object.keys(RS.w).filter(k => !off.includes(k)).map(k => [k, ALL.filter(x => x.w.includes(k)).length]).filter(x => x[1]).sort((a, b) => b[1] - a[1]);
    const join = `<div class="how"><b>רוצים להיות מי שמגיע?</b><p>יש לכם 4X4 וניסיון בשטח? כותבים ללירי, והיא רושמת אתכם. כל אחד יוצא רק כשהוא יכול, ורק למה שמתאים לו.</p><a class="cta" target="_blank" rel="noopener" href="https://wa.me/${LIRI}?text=${encodeURIComponent('מתנדב חדש')}">להצטרף למחלצים</a></div>`;
    const mgr = n => FRAMED ? '' : `<div class="how"><b>משהו לא נכון, חסר, או עדיף שלא יופיע?</b><p>${n ? 'תיקון השם או הפרטים, הוספת חילוץ, או הסרת השם.' : 'תיקון שם, עדכון, הוספה של מחלץ או חילוץ, או הסרה.'}</p><button class="btn2" data-act="rsfix" data-n="${esc(n)}">פנייה למנהל</button></div>`;
    view.innerHTML = w ? `<button class="back" data-act="rescues">› כל המחלצים</button><h2>${esc(w.n)}</h2>${w.a ? `<p class="sub">${esc(w.a)}</p>` : ''}<ul class="rsl">${S.map(rsCard).join('')}</ul>${mgr(w.n + (w.a ? ', ' + w.a : ''))}${join}`
      : `${backTo()}<h2>המחלצים שלנו</h2><p class="sub">מתנדבים מכל הארץ, עם הרכב שלהם, בלי תשלום.</p><blockquote class="rsv">${esc(RS.verse[0])}<cite>${esc(RS.verse[1])}</cite></blockquote>
        ${C.a.length ? `<h3>קריאות עכשיו</h3>${C.a.map(callHTML).join('')}<p class="note">עודכן ב-${HM(new Date(C.t))}. המקום מסומן בערך. המיקום המדויק עובר רק למתנדב שיוצא.</p>` : ''}
        ${pushAsk('call')}<h3>מי יצא</h3><div class="chips rsw">${people.map(([k, n]) => `<button class="chip" data-act="rswho" data-v="${k}">${esc(RS.w[k].n)}${n > 1 ? ` <b>${n}</b>` : ''}</button>`).join('')}</div>
        <button class="btn2" data-act="rsmap">לראות את החילוצים על המפה</button><h3>מה קרה שם</h3><ul class="rsl">${S.map(rsCard).join('')}</ul>
        <h3>צוות החילוץ של העמותה</h3><ul class="facts">${RS.team.filter(t => !off.includes(t[0])).map(t => `<li><b>${esc(t[0])}</b><br>${esc(t[1])}</li>`).join('')}</ul>${join}
        <p class="note">חלק מהחילוצים, לפי מה שהמתנדבים והנהגים כתבו לנו. האזורים מסומנים בערך.</p>${mgr('')}`;
    rsPins(w ? S : []); snap(wide() ? 'half' : 'full'); view.scrollTop = 0; if (SRV && !w && Date.now() - srvData().t > 60000) srvPull(true);
  }
  // ---------- the nonprofit's own articles, on its site
  const SITEU = 'https://www.wayofisrael.co.il/', READ = [['לשטח', [['דרך-ומורשת/לחץ-אוויר-בשטח', 'לחץ אוויר בצמיגים בשטח', 'טבלה אחת: חול, סלעים ובוץ, ומתי מחזירים'], ['דרך-ומורשת/חניוני-לילה', 'חניוני לילה בטבע', 'לפי אזור, ומי מגיע ברכב רגיל'], ['דרך-ומורשת/ירח-מלא', 'מתי ירח מלא', 'כל התאריכים והשעות של 2027'], ['מסלולי-ג-יפים-4x4', 'מסלולי ג\'יפים 4X4', 'המסלולים שאנחנו מכירים ונוסעים בהם']]], ['לדרך', [['דרך-ומורשת/תפילת-הדרך', 'תפילת הדרך', 'שלושה נוסחים, עם ניקוד'], ['דרך-ומורשת/ברכת-הגומל', 'ברכת הגומל', 'מי מברך, ומתי'], ['דרך-ומורשת/ברכת-הלבנה', 'ברכת הלבנה', 'הסדר המלא, נוח לקריאה בלילה']]]];
  function readView() {
    cur = readView; view.innerHTML = `${backTo()}<h2>לקרוא לפני שיוצאים</h2><p class="sub">כתבות של העמותה. הן נפתחות באתר שלנו, ולכן צריך קליטה.</p>${READ.map(([t, L]) => `<h3>${t}</h3><ul class="list">${L.map(x => `<li><a class="row" target="_blank" rel="noopener" href="${SITEU + x[0].split('/').map(encodeURIComponent).join('/')}"><span><b>${esc(x[1])}</b><small>${esc(x[2])}</small></span><span class="chev">‹</span></a></li>`).join('')}</ul>`).join('')}`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  // ---------- our own pictures and clips, each where the phone took it (0.28). spots.json is on the phone; a picture and a clip come from the network when they are opened
  let SP = null, spMk = null; const ensureSp = () => SP ? Promise.resolve(SP) : getJSON(BASE + 'spots.json').then(j => (SP = j && Array.isArray(j.s) ? j.s.filter(x => x && /^[a-z]+$/.test(x.i) && okP(x.p)) : []), () => []);
  const PLAYI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>';
  function spotOf(o) { if (!SP) return null; if (o.r) return SP.find(x => x.l && x.l === o.r.id) || null; const pl = o.pl; if (!pl || pl.form || pl.u) return null; return SP.find(x => x.n === pl.name && hav(x.p, pl.p) < 9000) || SP.find(x => hav(x.p, pl.p) < 90) || null; }
  function spotHTML(o) { if (!SP && !FRAMED) spotLate(); const x = spotOf(o); if (!x || FRAMED) return ''; return `<figure class="ourpic" data-sp="${x.i}"><button class="spimg" ${x.v ? `data-act="spplay" aria-label="לנגן סרטון: ${esc(x.n)}"` : 'disabled'}><img src="${BASE}spots/${x.i}.webp" alt="${esc(x.n)}: ${esc(x.t)}" style="object-position:50% ${x.y}%">${x.v ? `<i>${PLAYI}</i>` : ''}</button><figcaption><b>${esc(x.t)}</b><small>צילום שלנו, ${esc(x.d)}${x.v ? ` · סרטון, ${x.v} מ"ב` : ''}</small></figcaption></figure>`; }
  const spotLate = () => ensureSp().then(() => { const b = $('#spotBox'), o = /openRoute/.test(String(cur)) && selRoute() ? { r: selRoute() } : /openPlace/.test(String(cur)) && state.place ? { pl: state.place } : null; if (b && o) b.innerHTML = spotHTML(o); });
  document.addEventListener('error', e => { const t = e.target; if (t && t.tagName === 'IMG' && t.closest && t.closest('.spimg,.spth')) t.style.visibility = 'hidden'; }, true);      // no reception: the words stay, without a broken picture
  function spotPlay(t) { const f = t.closest('.ourpic'), x = f && SP && SP.find(q => q.i === f.dataset.sp); if (!x || !x.v) return; if (navigator.onLine === false) return toast('הסרטון נטען כשיש קליטה.'); const v = document.createElement('video'); Object.assign(v, { src: `${BASE}spots/${x.i}.mp4`, controls: true, muted: true, loop: true, playsInline: true, autoplay: true }); v.setAttribute('playsinline', ''); v.setAttribute('aria-label', 'סרטון: ' + x.n); v.className = 'spvid'; v.onerror = () => toast('הסרטון לא נטען. מנסים שוב כשיש קליטה.'); t.replaceWith(v); v.play().catch(() => { /* the controls are there */ }); }
  function spotsView() {
    cur = spotsView; if (!SP) { view.innerHTML = backTo() + '<h2>מקומות שצילמנו</h2><p class="sub">טוען…</p>'; return void ensureSp().then(() => { if (cur === spotsView) spotsView(); }); }
    const c = map.getCenter().toArray(), L = SP.map(x => [x, hav(x.p, c) / 1000]).sort((a, b) => a[1] - b[1]);
    view.innerHTML = backTo() + `<h2>מקומות שצילמנו</h2><p class="sub">${L.length} מקומות שהיינו בהם, ${SP.filter(x => x.v).length} מהם עם סרטון. כל אחד במקום שבו הטלפון צילם אותו.</p><ul class="spl">${L.map(([x, d]) => `<li><button data-act="spgo" data-v="${x.i}"><span class="spth"><img src="${BASE}spots/${x.i}.webp" alt="" loading="lazy" style="object-position:50% ${x.y}%">${x.v ? `<i>${PLAYI}</i>` : ''}</span><b>${esc(x.n)}</b><small>${esc(x.r)} · ${fmtD(d)}</small></button></li>`).join('')}</ul><p class="note">התמונות מראות את יום הצילום. הדרך משתנה, ומה שצולם אינו המלצה לנסוע.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function spotGo(id) { ensureSp().then(async () => { const x = SP.find(q => q.i === id); if (!x) return; if (x.l) { await ensureLn(); const it = LN && LN.find(q => q.id === x.l); if (it) return void lineOpen(it, 'spots'); } openPlace({ name: x.n, kind: 'point', p: x.p, from: 'spots' }); }); }
  function spotPins() { const on = !state.nav && !state.rec && !state.plan && map.getZoom() >= 10; if (on && !spMk) { spMk = []; ensureSp().then(() => { spMk = SP.map(x => { const d = document.createElement('button'); d.className = 'sppin'; d.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 8h3l1.500-2h7L17 8h3v11H4z"/><circle cx="12" cy="13" r="3.300"/></svg>'; d.addEventListener('click', ev => { ev.stopPropagation(); if (!state.nav) spotGo(x.i); }); const m = mark(d, x.p, 'צילום שלנו: ' + x.n, {}); d.setAttribute('role', 'button'); return m; }); }); } document.body.classList.toggle('spon', on); }

  // ---------- who already drove here (0.28): the car, the month, the reception, what stood in the way. Facts of a drive and not advice. CLM: what the nonprofit's own people told us about a climb (climbs.json)
  const PLV = ['', 'רכב פנאי עם הנעה קדמית', 'רכב פנאי 4X4 בלי הילוך כוח', '4X4 עם הילוך כוח, מקורי', '4X4 מוגבה וממוגן', '4X4 מוגבה, עם נעילה או כננת'], POB = ['דרדרת', 'מדרגות סלע', 'בולדרים', 'הצלבות', 'שיפוע צד', 'מעבר צר', 'חול', 'בוץ', 'פיתולים חדים', 'מעבר מים'], PCL = ['קליטה לאורך הדרך', 'קליטה חלקית', 'בלי קליטה'];
  let CLM = {}, pf = null; getJSON(BASE + 'climbs.json').then(j => { CLM = j && j.c && typeof j.c === 'object' ? j.c : {}; }, () => { /* the page stands without it */ });
  const pm = m => +m.slice(5) + '.' + m.slice(0, 4), clOf = (name, p) => { const c = name && Object.prototype.hasOwnProperty.call(CLM, name) ? CLM[name] : null; return c && (!p || !c.p || hav(c.p, p) < 9000) ? c : null; };
  function passSubj(o) {                             // what is being told about: a route by its id, a climb or a track by its place
    if (o.r) { const r = o.r; if (r.temp || r.mine || r.cat === 'trail' || r.paved) return null; const cl = r.cat === 'road' && r.it && r.it.c; return { k: cl ? 'p:' + r.it.c[1].toFixed(3) + ',' + r.it.c[0].toFixed(3) : 'r:' + r.id, b: cl ? { p: r.it.c } : { r: r.id }, name: r.name, c: cl ? clOf(r.name, r.it.c) : null, back: () => openRoute(r.id) }; }
    const pl = o.pl; if (!pl || !pl.name || pl.form || pl.u || !/^(track|pass)$/.test(pl.kind)) return null; const l = lineOf(pl.name, pl.p), q = l ? l.c : pl.p; return { k: 'p:' + (+q[1]).toFixed(3) + ',' + (+q[0]).toFixed(3), b: { p: [+(+q[0]).toFixed(5), +(+q[1]).toFixed(5)] }, name: pl.name, c: clOf(pl.name, q), back: () => openPlace(pl) };
  }
  const passOf = k => { const v = srvData().passes[k]; return Array.isArray(v) && v[0] >= 1 && PLV[v[1]] && /^20\d\d-\d\d$/.test(v[2]) && Array.isArray(v[4]) ? v : null; }, passMine = k => { const v = LS.obj('masei.pass')[k]; return v && PLV[v.lv] ? v : null; };
  function passHTML(o) {
    if (FRAMED) return ''; const S = passSubj(o); if (!S || !SRV && !S.c) return ''; const v = passOf(S.k), m = passMine(S.k), c = S.c;
    const card = (who, when, lv, cap, ob, lines, ph) => `<div class="pcard">${ph ? `<img class="pimg" src="${BASE}photos/${ph[0]}.webp" alt="${esc(S.name)}, צילום שלנו, ${esc(ph[1])}" loading="lazy"><small class="pcap">צילום שלנו, ${esc(ph[1])}</small>` : ''}<p class="pwho"><b>${who}</b><small>${when}</small></p>${lv ? `<p class="pcar"><small>${cap}</small><b>${lv}</b></p>` : ''}${ob.length ? `<div class="chips">${ob.map(t => `<span class="chip">${t}</span>`).join('')}</div>` : ''}${lines.length ? `<p class="plin">${lines.map(esc).join('<br>')}</p>` : ''}</div>`;
    const own = c ? card(esc(c.who) + ', מהעמותה', c.y ? 'היה כאן ' + (/^2/.test(c.y) ? 'ב-' : '') + esc(c.y) : '', PLV[c.lv], 'הרכב הכי פשוט שהוא מכיר שעבר', (c.o || []).map(i => POB[i]).filter(Boolean), [c.dir, c.by, c.turn, c.alone, c.rain, PCL[c.cell], c.tx].filter(Boolean), Array.isArray(c.ph) && /^[a-z]+$/.test(c.ph[0]) ? c.ph : null) : '';
    const oth = v ? card(plural(v[0], 'נהג אחד סיפר', 'נהגים סיפרו'), 'לאחרונה ב-' + pm(v[2]), PLV[v[1]], 'הרכב הכי פשוט שעבר', v[4].slice(0, 5).map(x => POB[x[0]]).filter(Boolean), [PCL[v[3]]].filter(Boolean)) : '';
    return `<h3>מי כבר עבר כאן</h3>${own || oth ? own + oth + '<p class="note">זה מה שהיה ביום הנסיעה שלהם. הדרך משתנה, ורכב שעבר אינו הבטחה.</p>' : '<p class="sub">עוד לא סיפרו לנו. הראשון עוזר לכל מי שיבוא אחריו.</p>'}
      ${SRV ? `<button class="btn2" data-act="passopen">${m ? 'סיפרתם שעברתם כאן ב-' + pm(m.m) + '. לשינוי' : 'עברתי כאן'}</button>` : ''}`;
  }
  function passDraw() { const b = $('#passBox'); if (!b) return; const o = /openRoute/.test(String(cur)) && selRoute() ? { r: selRoute() } : /openPlace/.test(String(cur)) && state.place ? { pl: state.place } : null; if (o) b.innerHTML = passHTML(o); }
  const HAS_HE = { water: ['מעיין או מים', 'מקומות עם מים'], ruins: ['מקום עתיק', 'מקומות עתיקים'], view: ['תצפית', 'תצפיות'], camp: ['חניון', 'חניונים'] };
  const tourNote = r => r.cat === 'tour' && r.it ? `<div class="chips">${Object.keys(HAS_HE).map(k => { const n = ((r.it.a || {}).has || {})[k]; return n ? `<span class="chip">${n === 1 ? HAS_HE[k][0] : n + ' ' + HAS_HE[k][1]}</span>` : ''; }).join('')}<span class="chip">${Math.round((r.it.dirt || 0) * 100)}% דרכי עפר</span></div><p class="note"><b>עוברים ליד:</b> ${(r.it.st || []).map(esc).join(', ')}. ${r.it.from ? 'מתחילים ליד ' + esc(r.it.from) + '. ' : ''}חיברנו את המסלול במסעי מדרכים שבמפה הפתוחה, מחוץ לשטחי האש שמסומנים בה. עוד לא נסענו בו מתחילתו ועד סופו, ודרך שנסגרה לא תמיד מסומנת.</p>` : '';
  function passOpen() {
    const o = /openRoute/.test(String(cur)) && selRoute() ? { r: selRoute() } : { pl: state.place }, S = passSubj(o); if (!S) return;
    if (!regOk()) return regOpen(() => { S.back(); if (regOk()) { pf = null; passStart(S); } }); passStart(S);
  }
  function passStart(S) { const m = passMine(S.k), d = new Date(); pf = { S, had: !!m, lv: m ? m.lv : 0, m: m ? m.m : d.toISOString().slice(0, 7), c: m ? m.c : -1, o: m ? m.o.slice() : [] }; passView(); view.scrollTop = 0; }
  function passView() {
    cur = passView; if (!pf) return home(); const y = view.scrollTop, seg = (k, L) => `<div class="cats fixk" role="radiogroup">${L.map(x => `<button class="opt${pf[k] === x[0] ? ' on' : ''}" role="radio" aria-checked="${pf[k] === x[0]}" data-act="passset" data-k="${k}" data-v="${x[0]}">${x[1]}</button>`).join('')}</div>`, now = new Date(), MS = Array.from({ length: 7 }, (_, i) => new Date(Date.UTC(now.getFullYear(), now.getMonth() - i, 1)).toISOString().slice(0, 7));
    const old = [now.getFullYear() - 1, now.getFullYear() - 2].map(a => [a + '-06', 'ב-' + a]);
    view.innerHTML = `<button class="back" data-act="passback">› חזרה</button><h2>עברתי כאן</h2><p class="sub">${esc(pf.S.name)}. ארבע שאלות, בלי לכתוב.</p>
      <h3>באיזה רכב?</h3>${seg('lv', PLV.slice(1).map((t, i) => [i + 1, t]))}<h3>מתי?</h3>${seg('m', MS.map(m => [m, pm(m)]).concat(old.filter(a => !MS.includes(a[0]))))}<h3>הייתה קליטה?</h3>${seg('c', [[0, 'כן'], [1, 'חלק מהדרך'], [2, 'לא'], [3, 'לא זוכר']])}
      <h3>מה היה בדרך? <small>אפשר כמה</small></h3><div class="cats fixk">${POB.map((t, i) => `<button class="opt${pf.o.includes(i) ? ' on' : ''}" role="checkbox" aria-checked="${pf.o.includes(i)}" data-act="passob" data-v="${i}">${t}</button>`).join('')}</div>
      <button class="cta" data-act="passsend">${pf.had ? 'שמירת השינוי' : 'שליחה'}</button>${pf.had ? '<button class="btn2 danger" data-act="passdel">להסיר את מה שסיפרתי</button>' : ''}<p class="note">מוצג לכולם אחרי אישור, בלי השם שלכם, ורק כעובדה על הנסיעה שלכם. לא נשלח מיקום.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = y;
  }
  async function passSend(del) {
    const q = REG(); if (!pf || !q) return; if (!del && !pf.lv) return toast('מסמנים באיזה רכב עברתם.'); if (!del && pf.c < 0) return toast('מסמנים אם הייתה קליטה.');
    const all = LS.obj('masei.pass'), S = pf.S; if (del) delete all[S.k]; else all[S.k] = { lv: pf.lv, m: pf.m, c: pf.c, o: pf.o.slice() }; LS.set('masei.pass', all); const body = Object.assign({ uid: q.id, utok: q.tok, name: S.name.slice(0, 80) }, S.b, del ? { del: 1 } : { lv: pf.lv, m: pf.m, c: pf.c, o: pf.o }); pf = null; S.back();
    const ok = await srvSend('/pass', body); toast(ok === null ? 'השרת לא קיבל את זה.' : ok ? (del ? 'הוסר.' : 'תודה. זה יופיע לכולם אחרי אישור.') : 'נשמר בטלפון, ויישלח כשתהיה קליטה.', 4200);
  }
  // ---------- registration (0.20): a name, and a key that stays on the phone. No phone number, no mail, no password.
  const okReg = q => q && typeof q === 'object' && /^[0-9a-f]{12}$/.test(q.id) && /^[0-9a-f]{32}$/.test(q.tok) && typeof q.name === 'string';
  const REG = () => { const q = LS.get('masei.reg', null); return okReg(q) ? q : null; }, regOk = () => !!REG();
  const REGA = [['', 'לא בחרתי'], ['n', 'צפון'], ['c', 'מרכז'], ['j', 'ירושלים ויהודה'], ['s', 'דרום'], ['a', 'ערבה ואילת']];
  let regD = null, regBack = null, regBusy = false;
  // ---------- notices on the phone, also when Masei is closed (0.39): only to who asked, for three things only, and never on Shabbat or a festival. What leaves the server is empty; the phone wakes up and asks it what there is.
  const PNW = [['call', 'קריאת חילוץ באזור שלי', 'עד 40 ק"מ, בין 6:30 ל-23:00'], ['me', 'מה קרה אחריי', 'התמונה שלי עלתה, או שמישהו אישר את מה שדיווחתי'], ['back', 'תזכורת "חזרתם?"', 'בשעה שכתבתם בהודעה הביתה']];
  const pushSt = () => { const x = LS.get('masei.push', null); return x && typeof x === 'object' && x.i && x.w ? x : null; }, pushCan = () => !!(SRV && !FRAMED && !CAR && SW_OK && 'PushManager' in window && 'Notification' in window), pushIos = () => !!SRV && IOS && !STANDALONE && !FRAMED && !CAR, pushOn = k => { const x = pushSt(); return !!(x && x.w[k] && pushCan() && Notification.permission === 'granted'); };
  let pushBusy = false, pushFrom = null; const b64u = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
  const pushAsk = k => !(pushCan() || pushIos()) || pushOn(k) ? '' : `<button class="btn2" data-act="push" data-v="${k}" style="margin-top:8px">${k === 'call' ? 'להתריע לי על קריאה באזור שלי' : k === 'back' ? 'להזכיר לי להודיע שחזרנו' : 'להודיע לי כשזה עולה'}</button>`;
  const pushHow = () => { const L = pushIos() ? [`נוגעים בכפתור השיתוף ${IOSCH ? 'שליד הכתובת' : 'של ספארי, ריבוע עם חץ למעלה'}.`, 'בוחרים "הוספה למסך הבית", ומאשרים.', 'פותחים את מסעי מהסמל החדש, ונכנסים לכאן: "ביחד", "התראות לטלפון".'] : [regOk() ? 'בוחרים למטה מה מעניין אתכם.' : 'בוחרים למטה מה מעניין אתכם. בפעם הראשונה כותבים שם, וזהו.', 'קופץ חלון של הטלפון: לוחצים <b>"אישור"</b> או "Allow".', 'לוחצים "לשלוח לי התראה לדוגמה", ורואים שזה עובד.']; return `<div class="how"><b>${pushIos() ? 'באייפון: שלושה צעדים, פעם אחת' : 'שלושה צעדים, חצי דקה'}</b><ol class="how3">${L.map(x => `<li>${x}</li>`).join('')}</ol></div>`; };
  const pushHelp = () => `<details class="votx"><summary>ההתראה לא הגיעה?</summary><ul class="plain"><li>מחכים דקה, ובודקים שיש קליטה.</li><li>${IOS ? '"הגדרות" של האייפון, "עדכונים", "ידיעת דרך": "אפשר עדכונים" דלוק.' : '"הגדרות" של הטלפון, "אפליקציות", "Chrome", "התראות": דלוק. אם שמרתם את מסעי כאפליקציה, אותו דבר ב"ידיעת דרך".'}</li><li>מצב "נא לא להפריע" כבוי.</li>${IOS ? '' : '<li>בטלפונים שחוסכים סוללה: "אפליקציות", "Chrome", "סוללה", ובוחרים "ללא הגבלה".</li>'}</ul></details>`;
  async function pushTry() { const x = pushSt(); if (!x || pushBusy) return; toast('שולחים. ההתראה מגיעה תוך כמה שניות.', 5000); try { await srvCall('/push', regBody({ a: 'try', e: x.e })); } catch (e) { toast(e.code === 409 ? 'בשבת ובחג לא נשלחות התראות.' : e.code === 404 ? 'מכבים ומדליקים שוב, ומנסים.' : 'לא נשלח עכשיו. מנסים שוב עוד מעט.', 4600); } }
  function pushView(k) {
    if (k) { pushFrom = cur; did('push'); } cur = () => pushView(); const st = pushSt(), no = 'Notification' in window && Notification.permission === 'denied';
    view.innerHTML = `<button class="back" data-act="pushback">› חזרה</button><h2>התראות לטלפון</h2><p class="sub">גם כשמסעי סגורה. רק מה שתבחרו, בלי פרסומות, ולא בשבת ובחג.</p>
      ${pushIos() ? '<p class="note"><b>אפל מאפשרת התראות רק לאפליקציה שעל מסך הבית.</b></p>' + pushHow() + '<button class="btn2" data-act="install">להסבר עם ציורים</button>' : !pushCan() ? '<p class="note">הדפדפן הזה לא תומך בהתראות. בכרום זה עובד.</p>' : no ? '<p class="note"><b>ההתראות של מסעי חסומות בטלפון.</b> נוגעים בסימן שליד הכתובת, "הרשאות", "התראות", ומאשרים. אחר כך חוזרים לכאן.</p>'
        : (Object.keys((st || {}).w || {}).length && Notification.permission === 'granted' ? '' : pushHow()) + PNW.map(p => `<button class="sw" role="switch" aria-checked="${pushOn(p[0])}" data-act="pushset" data-v="${p[0]}"${pushBusy ? ' disabled' : ''}><span><b>${p[1]}</b><small>${p[2]}</small></span><i></i></button>`).join('') + (PNW.some(p => pushOn(p[0])) ? '<button class="btn2" data-act="pushtry" style="margin-top:12px">לשלוח לי התראה לדוגמה</button>' + pushHelp() : '')}
      <details class="votx"><summary>מה נשמר בשביל זה</summary><p>הכתובת שהדפדפן נותן להתראות, ומה בחרתם. לקריאות חילוץ: האזור שלכם, מעוגל לכעשרה קילומטרים. לתזכורת: השעה בלבד, עד שהיא עוברת. ההודעה שעוברת דרך גוגל, אפל או מוזילה ריקה, והתוכן מגיע מהשרת של העמותה. מכבים כאן, והכול נמחק.</p></details>`;
    if (k) { snap(wide() ? 'half' : 'full'); view.scrollTop = 0; } if (PNW.some(p => p[0] === k) && pushCan() && !no && !pushOn(k)) pushSet(k, true);
  }
  function pushSet(k, on) {
    if (pushBusy || REST.on) return; if (!regOk()) return regOpen(() => pushView(k)); const w = Object.assign({}, (pushSt() || {}).w); if (Notification.permission !== 'granted') for (const q in w) delete w[q]; on = on == null ? !pushOn(k) : on; if (on) w[k] = 1; else delete w[k];
    if (on && k === 'call' && !nwHere()) return nearAskThen(() => pushSet(k, true)); pushBusy = true; pushGo(w).then(ok => { if (ok) toast(on ? 'נדלק. אפשר לכבות כאן בכל רגע.' : 'כבוי.', 3000); }).catch(e => { console.warn('push', e && e.message); toast(e && e.message === 'no' ? 'בלי האישור של הטלפון אין התראות.' : 'לא הצלחנו עכשיו. מנסים שוב כשיש קליטה.', 4600); }).finally(() => { pushBusy = false; if (/pushView/.test(String(cur))) pushView(); });
  }
  const nearAskThen = f => { if (!navigator.geolocation) return toast('בשביל קריאות באזור צריך מיקום.'); navigator.geolocation.getCurrentPosition(p => { const c = [p.coords.longitude, p.coords.latitude]; if (!inMap(c)) return toast('המיקום הוא מחוץ למפה של מסעי.'); homePos = { p: c, t: Date.now() }; f(); }, () => toast('בשביל קריאות באזור צריך מיקום. הוא נשמר מעוגל לכעשרה קילומטרים.', 5200), { timeout: 15000, maximumAge: 6e5 }); };
  async function pushGo(w) {                         // the browser's question comes first, while the touch still counts
    const any = Object.keys(w).length; if (any && Notification.permission !== 'granted' && await Notification.requestPermission() !== 'granted') throw new Error('no');
    const reg = await navigator.serviceWorker.ready; let sub = await reg.pushManager.getSubscription(); if (!any) { if (sub) { await srvCall('/push', regBody({ a: 'off', e: sub.endpoint })).catch(e => { if (!(e.code >= 400 && e.code < 500)) throw e; }); await sub.unsubscribe(); } LS.set('masei.push', null); return true; }
    if (!sub) { const { key } = await srvCall('/push', { a: 'key' }); sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64u(key) }); }
    const c = nwHere(), j = await srvCall('/push', regBody({ a: 'on', e: sub.endpoint, w, ...(w.call && c ? { p: [+(+c[0]).toFixed(1), +(+c[1]).toFixed(1)] } : {}) }));
    LS.set('masei.push', { i: j.i, w, t: Date.now(), e: sub.endpoint }); await (await caches.open('masei-push')).put('push-id', new Response(JSON.stringify({ i: j.i, tok: j.tok, s: SRV }))); srvCount('push', '1'); const x = thSaid(); if (w.back && x && x.back > Date.now()) pushBack(x.back); return true;
  }
  const regBody = b => Object.assign(b, { uid: REG().id, utok: REG().tok });
  function pushBack(at) { const x = pushSt(); if (!x || !x.w.back || !x.e || !regOk()) return; LS.set('masei.out', LS.arr('masei.out').filter(q => q.path !== '/push')); srvSend('/push', regBody({ a: 'back', e: x.e, at: at ? Math.floor(at / 1000) : 0 })); }
  function pushTouch() { const x = pushSt(); if (!x || !regOk() || !pushCan() || REST.on || navigator.onLine === false || Notification.permission !== 'granted') return; navigator.serviceWorker.ready.then(r => r.pushManager.getSubscription()).then(s => { if (!s || s.endpoint !== x.e || Date.now() - x.t > 20 * 864e5) return pushGo(x.w); }).catch(() => { /* another day */ }); }

  // ---------- the same registration on another phone, by a Google account (0.39). No script of Google is loaded: the page of Google opens, and comes back with a signed note that our server checks.
  const GID = '131005623518-nspatnsq886dl0vm9b01qqdm2hrvkb7r.apps.googleusercontent.com', gCan = () => !!(GID && SRV && !FRAMED && !CAR), gBtn = t => gCan() ? `<button class="btn2" data-act="gsign" style="margin-top:8px">${t}</button>` : '';
  function gSign() { regRead(); const n = hex(16); LS.set('masei.gsign', { n, t: Date.now(), name: regD && regD.name || '' }); location.href = 'https://accounts.google.com/o/oauth2/v2/auth?' + new URLSearchParams({ client_id: GID, redirect_uri: APP_URL, response_type: 'id_token', scope: 'openid', nonce: n, state: n, prompt: 'select_account' }); }
  // whether an account is joined is always written on the page of the registration, with a way out (0.42)
  const gBox = () => { const q = REG(), on = q && q.goog === 1; return on ? '<div class="call done"><div class="callh"><b>חשבון גוגל מחובר ✓</b></div><p>בטלפון חדש בוחרים "נכנסים עם גוגל", באותו חשבון, והכול חוזר.</p></div><button class="btn2" data-act="goff" style="margin-top:8px">לנתק את חשבון גוגל</button>' : `<p class="sub">${q && q.goog === 0 ? '<b>לא מחובר.</b> ' : ''}מחברים פעם אחת, ובטלפון חדש נכנסים איתו והכול חוזר. לא נשמרים אצלנו מייל, תמונה או שם מגוגל.</p>` + gBtn('לחבר את חשבון גוגל'); };
  const gMark = v => { const q = REG(); if (!q) return; if (q.goog !== v) LS.set('masei.reg', Object.assign(q, { goog: v })); const b = $('#gBox'); if (b) b.innerHTML = gBox(); };
  const gAsk = () => { const q = REG(); if (!q || !gCan() || navigator.onLine === false) return; srvCall('/reg', { uid: q.id, utok: q.tok }).then(j => { if (j && (j.g === 0 || j.g === 1) && REG() && REG().id === q.id) gMark(j.g); }).catch(() => { /* what is known stays */ }); };
  const gShow = () => { gMark(1); regOpen(home); const b = $('#gBox'); if (b) { snap(wide() ? 'half' : 'full'); setTimeout(() => b.scrollIntoView({ block: 'center' }), 350); } };
  let gSure = 0;
  async function gOff(t) {
    const q = REG(); if (!q || regBusy) return; if (Date.now() - gSure > 5000) { gSure = Date.now(); t.textContent = 'לוחצים שוב כדי לנתק'; setTimeout(() => { if (t.isConnected) t.textContent = 'לנתק את חשבון גוגל'; }, 5000); return; } gSure = 0; regBusy = true;
    try { await srvCall('/reg', { uid: q.id, utok: q.tok, goff: 1 }); gMark(0); toast('חשבון גוגל נותק. ההרשמה וכל מה ששמרתם נשארו.', 4600); } catch (e) { toast('אין חיבור לשרת עכשיו. החשבון עדיין מחובר.', 4600); } finally { regBusy = false; }
  }
  function gBack(H) {
    const p = new URLSearchParams(H.slice(1)), w = LS.get('masei.gsign', null); LS.set('masei.gsign', null); history.replaceState(null, '', location.pathname); if (!w || p.get('state') !== w.n || Date.now() - w.t > 9e5 || !p.get('id_token')) { toast(p.get('error') === 'access_denied' ? 'הכניסה עם גוגל בוטלה.' : 'הכניסה עם גוגל לא הושלמה. מנסים שוב.', 4600); return home(); }
    const g = { g: p.get('id_token'), nonce: w.n }, q = REG(); home(); srvCall('/reg', q ? Object.assign({ uid: q.id, utok: q.tok }, g) : g).then(async j => {
      if (j.id) return regEnter(j.id, j.tok, 1);
      if (j.linked || j.same) { gShow(); return toast('חשבון גוגל מחובר.', 4200); }
      const nm = w.name.length > 1 ? w.name : ''; if (!nm) { regOpen(home); return toast('עוד לא נרשמתם. כותבים שם, נכנסים, ואז מחברים את גוגל.', 5600); }
      const r = await srvCall('/reg', { ok: true, name: nm, veh: '', area: '' }); LS.set('masei.reg', { id: r.id, tok: r.tok, name: nm, veh: '', area: '', news: 0, keep: 1, t: Date.now() }); LS.set('masei.nick', nm); srvCount('reg', '1'); await srvCall('/reg', Object.assign({ uid: r.id, utok: r.tok }, g)); gMark(1); toast('נרשמתם, וגוגל מחובר. ברוכים הבאים, ' + nm + '.', 4600); keepSoon(500); home();
    }).catch(e => toast(e.code === 409 ? 'חשבון גוגל הזה כבר מחובר להרשמה אחרת.' : 'הכניסה עם גוגל לא הצליחה עכשיו. מנסים שוב.', 5200));
  }

  function regOpen(back) { if (!SRV) return; regBack = back || cur; const q = REG(); regD = q ? { name: q.name, veh: q.veh || '', area: q.area || '', news: q.news ? 1 : 0, had: q.news ? 1 : 0 } : { name: String(LS.get('masei.nick', '') || '').slice(0, 30), veh: state.me ? String(state.me.veh) : '', area: '', ok: false }; regView(); gAsk(); }
  const regSeg = (k, L) => `<div class="cats fixk" role="radiogroup">${L.map(o => `<button class="opt${String(regD[k]) === o[0] ? ' on' : ''}" role="radio" aria-checked="${String(regD[k]) === o[0]}" data-act="regset" data-k="${k}" data-v="${o[0]}">${o[1]}</button>`).join('')}</div>`;
  function regRead() { const a = $('#regName'), b = $('#regTel'), c = $('#regMail'); if (a && regD) regD.name = a.value.trim().slice(0, 30); if (b && regD) regD.tel = b.value.trim().slice(0, 20); if (c && regD) regD.mail = c.value.trim().slice(0, 80); }
  function regView() {
    cur = regView; const q = REG(); if (!regD) return home(); const y = view.scrollTop;
    const more = `<h3>הרכב <small>לא חובה</small></h3>${regSeg('veh', [['', 'לא בחרתי']].concat(ME_Q.veh.map(v => [String(v[0]), v[1]])))}<h3>איפה מטיילים בעיקר <small>לא חובה</small></h3>${regSeg('area', REGA)}`;
    view.innerHTML = `<button class="back" data-act="regback">› חזרה</button><h2>${q ? 'שלום, ' + esc(q.name) : 'איך לקרוא לכם?'}</h2>
      <p class="sub">${q ? 'אתם רשומים, והטלפון הזה מחובר.' : 'שם או כינוי, וזהו. חינם, בלי סיסמה.'}</p>
      <label class="lbl" for="regName">${q ? 'השם שמופיע ליד מה שתוסיפו' : 'שם או כינוי'}</label><input class="field" id="regName" maxlength="30" autocomplete="nickname" enterkeyhint="done" value="${esc(regD.name)}">
      <button class="sw" role="checkbox" aria-checked="${!!regD.news}" data-act="regnews"><span><b>רוצה לשמוע מהעמותה</b><small>על טיולים, על חילוצים באזור שלי ועל מה שחדש. לא חובה, ומבטלים כאן בלחיצה.</small></span><i></i></button>
      ${regD.news && !regD.had ? `<label class="lbl" for="regTel">נייד</label><input class="field" id="regTel" type="tel" inputmode="tel" autocomplete="tel" dir="ltr" maxlength="20" value="${esc(regD.tel || '')}"><label class="lbl" for="regMail">או מייל</label><input class="field" id="regMail" type="email" inputmode="email" autocomplete="email" dir="ltr" maxlength="80" value="${esc(regD.mail || '')}"><p class="note">רק העמותה רואה אותם, והם לא מוצגים ולא עוברים לאף אחד.</p>` : ''}
      ${q ? more : ''}
      <button class="cta" data-act="regsend"${regBusy ? ' disabled' : ''}>${regBusy ? 'שולח…' : q ? 'שמירת השינויים' : 'מסכימים, ונכנסים'}</button>${q ? '' : gBtn('מסכימים, ונכנסים עם גוגל')}
      ${q ? '' : `<p class="note">בלחיצה אתם מסכימים שהשם יישמר בשרת של העמותה, ושעותק פרטי של מה ששמרתם, פתחתם וחיפשתם יישמר שם בשבילכם. מה שתבחרו לשתף יוצג לכולם עם השם, ורק אחרי אישור. אתם אחראים למה שאתם כותבים, והוא לא פוגע באיש. ט.ל.ח.</p><h3>מה זה פותח</h3><ul class="facts ok"><li>הסיפור המלא של כל מקום שכתבנו עליו.</li><li>לספר "עברתי כאן", ולעזור למי שבא אחריכם.</li><li>המסלולים והנקודות ששמרתם נשמרים קבוע, ורק אתם רואים אותם.</li></ul><p class="note">ניווט, מפות בלי קליטה, חיפוש ובקשת חילוץ פתוחים לכולם, גם בלי הרשמה.</p>`}
      ${q ? `<button class="sw" role="switch" aria-checked="${keepOn()}" data-act="keeptog"><span><b>לשמור לי הכול קבוע</b><small>מסלולים, נקודות, נסיעות, מועדפים, ומה שפתחתם וחיפשתם. עותק פרטי בשרת של העמותה, לא מוצג לאף אחד. תמונות וסרטונים נשארים בטלפון.</small></span><i></i></button><p class="note">${keepLine()}</p>
        ${gCan() ? '<h3>חשבון גוגל</h3><div id="gBox" aria-live="polite">' + gBox() + '</div>' : ''}
        <h3>טלפון חדש?</h3><p class="sub">המסלולים והנקודות יעברו איתכם. פותחים את הקישור הזה בטלפון החדש. מי שמחזיק בו נכנס בשם שלכם, ולכן שולחים אותו רק לעצמכם.</p><button class="btn2" data-act="regmove">העתקת קישור המעבר</button>
        <h3>לעזוב</h3><button class="btn2 danger" data-act="regdel" data-v="0">מחיקת ההרשמה. מה שהוספתי נשאר, בלי השם</button><button class="btn2 danger" data-act="regdel" data-v="1" style="margin-top:8px">מחיקת ההרשמה וכל מה שהוספתי</button>` : ''}
      ${q ? '' : `<details class="votx"><summary>להוסיף רכב ואזור. לא חובה</summary>${more}</details>`}<details class="votx"><summary>מה בדיוק נשמר</summary><p><b>מה נשמר:</b> השם, הרכב והאזור אם בחרתם, חודש ההרשמה, חודש הפעילות האחרון, וכמה דברים הוספתם. נייד או מייל נשמרים רק למי שסימן "רוצה לשמוע מהעמותה", ונמחקים ברגע שמבטלים. המסלולים והנקודות ששמרתם נשמרים בעותק פרטי, וזה נכבה כאן בלחיצה. יחד איתם נשמר מה שפתחתם, חיפשתם וסימנתם במועדפים, ואפשר לנקות את זה ב"שלי". נשמר גם הקו של נסיעות שניווטתם בהן. המיקום החי שלכם לא נשמר. דירוג של מקום ו"עברתי כאן" מוצגים בלי השם שלכם, ונמחקים עם ההרשמה. מנהל המערכת רואה כמה נרשמו ומי הוסיף מה. שנתיים בלי פעילות, וההרשמה נמחקת לבד. מתחת לגיל 18 נרשמים רק באישור הורה.</p><p><b>הזכויות שלכם:</b> מסירת הפרטים היא מרצון. בעלת השליטה במידע היא עמותת ידיעת דרך ישראל, והיא לא מעבירה אותו לאחרים. אפשר לעיין במה שנשמר עליכם, לתקן ולמחוק: במסך הזה, או במייל info@wayofisrael.co.il.</p></details>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = q ? 0 : y;
  }
  async function regSend() {
    regRead(); const q = REG(); if (regBusy) return; if (regD.name.length < 2) return toast('כותבים שם או כינוי, שתי אותיות לפחות.'); const nw = regD.news ? (regD.had ? {} : { news: true, tel: regD.tel || '', mail: regD.mail || '' }) : regD.had ? { news: false } : {};
    if (nw.news && !/^(\+?972|0)5\d{8}$/.test(nw.tel.replace(/[\s-]/g, '')) && !(nw.tel === '' && /^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(nw.mail))) return toast('כדי לשמוע מהעמותה כותבים נייד ישראלי או מייל. אפשר גם לבטל את הסימון.', 5200);
    regBusy = true; regView(); let err = null, j = null;
    try { j = await srvCall('/reg', Object.assign(q ? { uid: q.id, utok: q.tok } : { ok: true }, { name: regD.name, veh: regD.veh, area: regD.area }, nw)); } catch (e) { err = e; } regBusy = false;
    if (!j) { if (cur === regView) regView(); return toast(err.code === 403 ? 'השרת לא מזהה את ההרשמה הזאת. אפשר למחוק אותה כאן ולהירשם שוב.' : err.code === 400 ? 'השרת לא קיבל את השם הזה. מנסים שם אחר, בלי קישור.' : 'אין חיבור לשרת עכשיו. מנסים שוב כשיש קליטה.', 6000); }
    LS.set('masei.reg', { id: q ? q.id : j.id, tok: q ? q.tok : j.tok, name: regD.name, veh: regD.veh, area: regD.area, news: regD.news ? 1 : 0, keep: q ? q.keep : 1, goog: q ? q.goog : 0, t: Date.now() }); LS.set('masei.nick', regD.name); if (!q) srvCount('reg', '1'); toast(q ? 'נשמר.' : 'נרשמתם. ברוכים הבאים, ' + regD.name + '.', 4200); keepSoon(500);
    const b = regBack; regBack = null; if (cur === regView) { typeof b === 'function' && b !== regView ? b() : home(); }
  }
  async function regDel(all) {
    const q = REG(); if (!q || regBusy) return; if (state.regSure !== all) { state.regSure = all; toast('לוחצים שוב כדי למחוק. אי אפשר לשחזר.', 4200); setTimeout(() => { state.regSure = null; }, 4500); return; } state.regSure = null; regBusy = true;
    try { await srvCall('/reg', Object.assign({ uid: q.id, utok: q.tok, del: 1 }, all ? { all: 1 } : {})); } catch (e) { if (e.code !== 403) { regBusy = false; return toast('אין חיבור לשרת עכשיו. לא נמחק כלום.', 5200); } }
    regBusy = false; LS.set('masei.reg', null); LS.set('masei.push', null); if (pushCan()) navigator.serviceWorker.ready.then(r => r.pushManager.getSubscription()).then(x => x && x.unsubscribe()).catch(() => 0); LS.set('masei.keep', null); LS.set('masei.rate', {}); LS.set('masei.pass', {}); if (all) { state.pts.forEach(x => { if (x.pub && !x.pub.trip) { delete x.pub; (x.media || []).forEach(m => { delete m.n; }); } }); savePts(); srvPull(true); } toast('ההרשמה נמחקה.'); home();
  }
  let regIn = null;
  async function regEnter(id, tok, goog) {                 // a link that moves the registration to this phone: never without a question, since someone else may have sent it
    if (!SRV) return; try { const j = await srvCall('/reg', { uid: id, utok: tok }); regIn = { id, tok, name: String(j.name || '').slice(0, 30), veh: j.veh || '', area: j.area || '', news: j.news ? 1 : 0, keep: j.kv ? 1 : undefined, goog: goog ? 1 : j.g }; } catch (e) { return toast(e.code === 403 ? 'הקישור הזה לא תקף.' : 'אין חיבור לשרת עכשיו. פותחים את הקישור שוב כשיש קליטה.', 6000); }
    cur = home; view.innerHTML = `<h2>לחבר את הטלפון הזה?</h2><p class="lead2">${goog ? 'חשבון גוגל הזה מחובר להרשמה של' : 'הקישור מחבר את מסעי בטלפון הזה להרשמה של'} <b>${esc(regIn.name)}</b>. מאשרים רק אם זה אתם.</p><button class="cta" data-act="reginok">זה אני, לחבר</button><button class="btn2" data-act="home" style="margin-top:8px">לא עכשיו</button>`; snap('half');
  }
  // ---------- what a registered user saved is kept for good (0.29): one private copy on the nonprofit's server, seen only with his key. Not registered: only on this phone.
  // Two phones of one person: what changed here since the last copy wins here, everything else comes from the copy, and what was taken off in one place goes from the other.
  const keepOn = () => { const q = REG(); return !!(SRV && q && q.keep === 1); }, keepSt = () => { const k = LS.get('masei.keep', null); return k && typeof k === 'object' ? { v: +k.v || 0, t: +k.t || 0, b: k.b && typeof k.b === 'object' ? k.b : {}, bad: k.bad || '' } : { v: 0, t: 0, b: {}, bad: '' }; };
  let keepT = 0, keepBusy = false, keepAgain = false; const kh = o => { const t = JSON.stringify(o); let h = 5381; for (let i = 0; i < t.length; i++) h = (h * 33 ^ t.charCodeAt(i)) >>> 0; return h.toString(36) + t.length.toString(36); };
  const keepPt = x => { const y = Object.assign({}, x); delete y.media; return y; };
  const keepLine = () => { const k = keepSt(); return !regOk() ? 'שמור רק בטלפון הזה.' : !keepOn() ? 'שמור רק בטלפון הזה, כי השמירה הקבועה כבויה.' : k.bad === 'big' ? 'יש יותר מדי מסלולים לעותק הקבוע. הם שמורים בטלפון.' : k.t ? `שמור קבוע, רק בשבילכם. עותק אחרון: ${new Date(k.t).toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric' })}, ${HM(new Date(k.t))}.` : 'העותק הקבוע יישמר כשתהיה קליטה.'; };
  function keepSoon(ms) { if (!booted || !keepOn()) return; clearTimeout(keepT); keepT = setTimeout(keepSync, ms || 15000); }
  const keepLocal = () => { const m = new Map(); for (const x of LS.arr('masei.pts')) if (x && x.id) m.set('p' + x.id, keepPt(x)); for (const x of LS.arr('masei.mine')) if (x && x.id) m.set('r' + x.id, x);
    tripList().forEach(x => m.set('t' + x.id, x)); trks().forEach(x => m.set('k' + x.id, x)); hist().forEach(x => m.set('h' + histKey(x), x)); LS.arr('masei.recent').forEach(x => { if (typeof x.name === 'string' && okP(x.p)) m.set('q' + x.name + '|' + x.kind, x); }); favs().forEach(x => m.set('f' + x, x)); return m; };
  function keepJoin(L, R, B) {                       // three ways: here, the copy, and what both were at the last time
    const out = new Map(); for (const k of new Set([...R.keys(), ...L.keys()])) { const l = L.get(k), q = R.get(k), was = B[k]; if (l && q) out.set(k, kh(l) === was ? q : l); else if (l) { if (was && kh(l) === was) continue; out.set(k, l); } else { if (was) continue; out.set(k, q); } } return out;
  }
  function keepApply(M, L) {                         // brings to the screen what came from the copy; never in the middle of a drive
    let n = 0; for (const [k, x] of M) { const l = L.get(k); if (l && kh(l) === kh(x)) continue;
      if (k[0] === 'p') { if (!okP(x.p) || typeof x.id !== 'string') continue; const i = state.pts.findIndex(q => q.id === x.id); if (i < 0) state.pts.push(x); else state.pts[i] = Object.assign({}, x, state.pts[i].media ? { media: state.pts[i].media } : {}); n++; }
      else if (k[0] !== 'r') n++; else { state.routes = state.routes.filter(q => q.id !== x.id); const q = loadMine(x); if (q) { try { study(q); } catch (e) { /* shown without the check of the areas */ } n++; } } }
    for (const k of L.keys()) if (!M.has(k)) { if (k[0] === 'p') state.pts = state.pts.filter(q => 'p' + q.id !== k); else if (k[0] === 'r' && k !== 'r' + state.sel) state.routes = state.routes.filter(q => 'r' + q.id !== k); n++; }
    { const of = c => [...M].filter(q => q[0][0] === c).map(q => q[1]); LS.set('masei.hist', of('h').sort((a, b) => b.t - a.t).slice(0, 30)); LS.set('masei.recent', of('q').slice(0, 12)); LS.set('masei.trips', of('t').sort((a, b) => b.t0 - a.t0).slice(0, 40)); LS.set('masei.tracks', of('k').filter(x => typeof x.id === 'string' && Array.isArray(x.pts)).sort((a, b) => b.id < a.id ? -1 : 1).slice(0, 20)); LS.set('masei.fav', of('f').filter(x => typeof x === 'string').slice(0, 200)); }
    if (n) { LS.set('masei.pts', state.pts); saveMine(); clearTimeout(keepT); drawPts(); refreshData(); if (cur === home) { homeStay = true; home(); } } return n;
  }
  async function keepSync() {
    clearTimeout(keepT); if (!keepOn() || REST.on || navigator.onLine === false || !booted) return; if (keepBusy) { keepAgain = true; return; } if (state.nav || state.rec || state.plan) return keepSoon(120000); keepBusy = true; let back = 0;
    try { for (let turn = 0; turn < 3; turn++) {
      const k = keepSt(), j = await srvCall('/keep', { a: 'get', v: k.v }), L = keepLocal(); let R;
      if (j.v === k.v) R = new Map([...L].filter(([i]) => k.b[i])); else { let d = {}; try { d = j.d ? JSON.parse(j.d) : {}; } catch (e) { d = {}; } R = new Map(); for (const x of Array.isArray(d.pts) ? d.pts : []) if (x && x.id) R.set('p' + x.id, x); for (const x of Array.isArray(d.mine) ? d.mine : []) if (x && x.id) R.set('r' + x.id, x); const z = d.etc && typeof d.etc === 'object' ? d.etc : {}; for (const x of Array.isArray(z.h) ? z.h : []) if (x && typeof x.n === 'string') R.set('h' + histKey(x), x); for (const x of Array.isArray(z.q) ? z.q : []) if (x && typeof x.name === 'string' && okP(x.p)) R.set('q' + x.name + '|' + x.kind, x); for (const x of Array.isArray(z.t) ? z.t : []) if (x && x.id) R.set('t' + x.id, x); for (const x of Array.isArray(z.k) ? z.k : []) if (x && x.id) R.set('k' + x.id, x); for (const x of Array.isArray(z.f) ? z.f : []) if (typeof x === 'string') R.set('f' + x, x); }
      const M = j.v === k.v ? L : keepJoin(L, R, j.v ? k.b : {}), now = Object.fromEntries([...M].map(([i, x]) => [i, kh(x)])), same = j.v === k.v && Object.keys(now).length === Object.keys(k.b).length && Object.keys(now).every(i => now[i] === k.b[i]); let v = j.v;
      if (!same && (j.v !== k.v ? M.size !== R.size || [...M].some(([i, x]) => !R.has(i) || kh(R.get(i)) !== now[i]) : true)) {
        const d = JSON.stringify({ masei: 1, pts: [...M].filter(q => q[0][0] === 'p').map(q => q[1]), mine: [...M].filter(q => q[0][0] === 'r').map(q => q[1]), etc: Object.fromEntries(['h', 'q', 'f', 't', 'k'].map(c => [c, [...M].filter(q => q[0][0] === c).map(q => q[1])])) }); if (new Blob([d]).size > 3.5e6) { LS.set('masei.keep', Object.assign(k, { bad: 'big' })); break; }
        try { v = (await srvCall('/keep', { a: 'put', v: j.v, d })).v; } catch (e) { if (e.code === 409) continue; throw e; } }
      LS.set('masei.keep', { v, t: Date.now(), b: now }); if (j.v !== k.v) back = keepApply(M, L); break; }
    } catch (e) { /* no reception, or the server is busy: the next save or opening tries again */ }
    keepBusy = false; { const e = $('#keepL'); if (e) e.textContent = keepLine(); } if (cur === regView) { const y = view.scrollTop; regView(); view.scrollTop = y; } if (keepAgain) { keepAgain = false; keepSoon(); } return back;
  }
  async function keepTog() { const q = REG(); if (!q) return; if (keepOn()) { try { await srvCall('/keep', { a: 'del' }); } catch (e) { return toast('אין חיבור לשרת עכשיו. לא שינינו כלום.', 4200); } LS.set('masei.reg', Object.assign(q, { keep: 0 })); LS.set('masei.keep', null); toast('העותק נמחק מהשרת. בטלפון הכול נשאר.', 4200); } else { LS.set('masei.reg', Object.assign(q, { keep: 1 })); LS.set('masei.keep', null); toast('שומרים עותק קבוע, רק בשבילכם.', 4200); keepSoon(300); } if (cur === regView) { const y = view.scrollTop; regView(); view.scrollTop = y; } else if (cur === home) { homeStay = true; home(); } }
  function keepHome() {                              // in "mine": where what I saved is, in one line
    if (!SRV || FRAMED) return ''; const n = state.pts.length + state.routes.filter(r => r.mine && !r.temp).length, q = REG();
    return q && q.keep == null ? '<div class="how" style="margin:10px 0"><b>לשמור לכם את זה קבוע?</b><p>המסלולים, הנקודות, ומה שפתחתם וחיפשתם, בעותק פרטי בשרת של העמותה. רק אתם רואים, והוא עובר איתכם לטלפון חדש.</p><div class="two"><button class="cta" data-act="keeptog">כן, לשמור</button><button class="btn2" data-act="keepno">רק בטלפון</button></div></div>' : n ? `<p class="note"><span id="keepL">${keepLine()}</span>${q ? '' : ' נרשמים, וזה נשמר קבוע.'}</p>` : '';
  }

  function regTouch() { const q = REG(); if (!SRV || !q || REST.on || navigator.onLine === false || Date.now() - (q.t || 0) < 25 * 864e5) return; srvCall('/reg', { uid: q.id, utok: q.tok }).then(() => LS.set('masei.reg', Object.assign(q, { t: Date.now() }))).catch(() => { /* another day */ }); }
  let stMk = [];
  function stPins(t) { stMk.forEach(m => m.remove()); stMk = !t ? [] : t.s.map((i, n) => { const x = ST.by.get(i), d = document.createElement('button'); d.className = 'stpin'; d.textContent = String(n + 1); d.addEventListener('click', ev => { ev.stopPropagation(); if (!state.nav) stGo(i); }); return mark(d, x.p, 'תחנה ' + (n + 1) + ': ' + x.n, {}); }); }
  const HRS = h => /^24\/7/.test(h) ? 'פתוח תמיד' : !/^[\w:;,+ -]+$/.test(h) ? '' : h.replace(/\b(Su|Mo|Tu|We|Th|Fr|Sa|PH|off|closed)\b/g, m => ({ Su: 'א׳', Mo: 'ב׳', Tu: 'ג׳', We: 'ד׳', Th: 'ה׳', Fr: 'ו׳', Sa: 'שבת', PH: 'חג' })[m] || 'סגור');
  const svOf = pl => { if (!IDX || !IDX.sv || !pl.p) return null; const k = pl.p[0] + ',' + pl.p[1]; return IDX.sv.get(k + '|' + pl.name) || (pl.kind === 'fuel' ? IDX.sv.get(k) : null) || null; };      // several businesses may stand on one point: the name tells them apart
  const hoursHe = h => { const D = { Su: 'א׳', Mo: 'ב׳', Tu: 'ג׳', We: 'ד׳', Th: 'ה׳', Fr: 'ו׳', Sa: 'שבת', PH: 'חג' }; return h === '24/7' ? 'תמיד פתוח, לפי המפה' : h.replace(/\b(Su|Mo|Tu|We|Th|Fr|Sa|PH)\b/g, m => D[m]).replace(/\b(off|closed)\b/g, 'סגור').replace(/;\s*/g, ' · '); };
  function svHTML(pl) {
    const x = svOf(pl); if (!x || pl.kind === 'tree' || (x.gn && !x.p && !x.no)) return ''; if (x.no) return '<p class="note warnbox"><b>לא בטוח שהתחנה פעילה.</b> היא במפה הפתוחה, אבל לא ברשימה של משרד האנרגיה מדצמבר 2025.</p>'; const unsure = x.y && x.y < new Date().getFullYear() - 2; const tel = x.p && /^[\d*]+$/.test(x.p) ? `<a class="btn2" href="tel:${esc(x.p)}">להתקשר: <bdi dir="ltr">${esc(x.p)}</bdi></a>` : '';
    return `<div class="pinfo">${x.gn ? '' : `<div class="chips"><span class="chip">${esc(x.t)}</span>${x.ko ? '<span class="chip">כשר, לפי המפה הפתוחה</span>' : ''}</div>`}${unsure ? `<p><b>לא בטוח שהמקום עדיין פעיל.</b> הרשומה במפה עודכנה לאחרונה ב-${x.y}.</p>` : ''}${x.ad ? `<p><b>${esc(x.ad)}</b>${x.ap ? '<br>הנקודה היא של הרחוב, ולא של הבית המדויק.' : ''}</p>` : ''}${x.h ? `<p><b>שעות:</b> ${esc(hoursHe(x.h))}</p>` : ''}${tel}${x.u && /^https?:\/\//.test(x.u) ? `<a class="btn2" target="_blank" rel="noopener" href="${esc(x.u)}">לאתר של המקום</a>` : ''}<small>${x.mot ? 'לפי רשימת המוסכים המורשים של משרד התחבורה.' : x.gov ? 'לפי רשימת תחנות הדלק של משרד האנרגיה.' : 'לפי המפה הפתוחה' + (x.y && !unsure ? `, עודכן ב-${x.y}` : '') + '.'} שעות וכשרות משתנות. שואלים את המקום לפני שנוסעים.</small></div>`;
  }
  // ratings and what our lists lack: Google's own page, for the very same area. Its data is not copied into the app
  const GQ = { lodge: 'לינה', food: 'אוכל', fuel: 'תחנת דלק', shop: 'סופרמרקט', pharm: 'בית מרקחת', garage: 'פנצ׳רייה', camp: 'חניון לילה', spring: 'מעיין', view: 'תצפית' };
  const gMore = ks => { const k = (ks || []).find(x => GQ[x]); if (!k || FRAMED) return ''; const c = fltFrom(); return `<a class="goog" target="_blank" rel="noopener" href="https://www.google.com/maps/search/${encodeURIComponent(GQ[k])}/@${c[1].toFixed(4)},${c[0].toFixed(4)},12z?hl=iw"><span class="gtag" aria-hidden="true">Google</span><span><b>עוד ${GQ[k]} באזור הזה, עם דירוג</b><small>נפתח בגוגל. המידע והדירוג של גוגל, לא של מסעי</small></span></a>`; };
  function infoHTML(pl) {
    const i = detOf(pl); if (!i) return '';
    const c = [i.a ? `<span class="chip warn">${{ private: 'שטח פרטי', no: 'אין כניסה', military: 'צבאי', permit: 'כניסה באישור', customers: 'ללקוחות בלבד' }[i.a]}</span>` : '', i.f != null ? `<span class="chip">${i.f ? 'בתשלום' : 'בלי תשלום'}</span>` : '', i.w != null ? `<span class="chip">${i.w ? 'מי שתייה' : 'המים לא לשתייה'}</span>` : '', i.t ? '<span class="chip">שירותים</span>' : '', i.s ? '<span class="chip">עונתי: לא תמיד יש מים</span>' : '', i.h && HRS(i.h) ? `<span class="chip">שעות: <bdi>${esc(HRS(i.h))}</bdi></span>` : ''].join('');
    const host = i.u ? i.u.replace(/^https?:\/\/(www\.)?/, '').split('/')[0] : '';
    return `<div class="pinfo"><h3>על המקום</h3>${i.d ? `<blockquote>${esc(i.d)}</blockquote>` : ''}${c ? `<div class="chips">${c}</div>` : ''}
      ${i.p ? `<a class="btn2" href="tel:${esc(i.p.replace(/[^\d*]/g, ''))}">טלפון של המקום: <bdi>${esc(i.p)}</bdi></a>` : ''}${i.k ? `<a class="btn2" target="_blank" rel="noopener" href="https://he.wikipedia.org/wiki/${encodeURIComponent(i.k.replace(/ /g, '_'))}">הערך בוויקיפדיה</a>` : ''}${i.u ? `<a class="btn2" target="_blank" rel="noopener" href="${esc(i.u)}">מידע באתר <bdi>${esc(host)}</bdi></a>` : ''}
      <small>נכתב בידי מטיילים במפה הפתוחה. הרשומה נערכה לאחרונה ב-${i.y}, והמצב בשטח יכול להיות אחר.</small></div>`;
  }
  // ---------- who to coordinate with: only lines published by the body itself, with the date they were published ----------
  const PHONES = {
    south: { t: 'שטחי אש בדרום', w: 'תיאום אימונים (מתא"ם), פיקוד הדרום', n: [['08-9902926', 'tel:089902926'], ['08-9902928', 'tel:089902928'], ['052-9010563', 'sms:0529010563', 'SMS בלבד: ']], d: 'אתר צה"ל, 22.9.2026' },
    center: { t: 'שטחי אש במרכז, ביהודה ובשומרון', w: 'תיאום ובירורים, פיקוד המרכז', n: [['02-5305042', 'tel:025305042']], d: 'אתר צה"ל, פסח 2026' },
    north: { t: 'שטחי אש בצפון', w: 'תיאום ובירורים, פיקוד הצפון', n: [['073-3483007', 'tel:0733483007']], d: 'אתר צה"ל, פסח 2026' },
    rtg: { t: 'שמורות טבע וגנים לאומיים', w: 'מוקד רשות הטבע והגנים, א׳–ה׳ 8:00–16:00', n: [['*3639', 'tel:*3639'], ['וואטסאפ', 'https://wa.me/972549642434']], d: 'אתר הרשות, נבדק 29.12.2026' },
    kkl: { t: 'יערות וחניונים של קק"ל', w: 'קו ליער', n: [['1-800-350-550', 'tel:1800350550']], d: 'אתר קק"ל, נבדק 29.12.2026' } };
  const cmdAt = lat => lat < 31.3 ? ['south'] : lat < 31.75 ? ['south', 'center'] : lat < 32.3 ? ['center'] : lat < 32.6 ? ['center', 'north'] : ['north'];      // the army publishes no borders of its commands: near a border both are shown
  const phoneRow = k => { const x = PHONES[k]; return `<li class="ph"><b>${x.t}</b><small>${x.w}</small><div>${x.n.map(n => `<a class="btn2" href="${n[1]}"${/^https/.test(n[1]) ? ' target="_blank" rel="noopener"' : ''}>${n[2] || ''}<bdi dir="ltr">${n[0]}</bdi></a>`).join('')}</div><small>${x.d}</small></li>`; };
  function coordHTML(mil, res, lats, forest, t) {
    const ks = new Set(); if (mil) lats.forEach(l => cmdAt(l).forEach(k => ks.add(k))); if (res) ks.add('rtg'); if (forest) ks.add('kkl'); if (!ks.size) return '';
    return `<h3>${t || 'עם מי מתאמים כאן'}</h3>${mil ? `<p class="sub">לשטח אש נכנסים רק בתיאום ובאישור מראש. בחנוכה 2026 הצבא ביקש שלושה ימים.${[...ks].filter(k => /south|center|north/.test(k)).length > 1 ? ' האזור קרוב לגבול בין פיקודים, ולכן מופיעים שניים.' : ''}</p>` : ''}<ul class="phones">${[...ks].map(phoneRow).join('')}</ul>`;
  }
  function coordAt(pl) { const zs = zonesAt(pl.p) || [], has = k => zs.some(z => z.t === k); return coordHTML(has('mil'), has('res') || has('rsa') || pl.kind === 'reserve', [pl.p[1]], pl.kind === 'forest') + (has('A') ? '<p class="note warnbox">שטח A, לפי המפה. לפי צה"ל, הכניסה של ישראלים לשטחי A אסורה.</p>' : ''); }
  function milLats(r) {                              // where along the route the army's ground lies; with no answer yet, the whole route counts
    const n = r.flat.length, k = Math.max(1, Math.floor(n / 80)), all = r.flat.filter((_, i) => i % k === 0), hit = all.filter(p => (zonesAt(p) || []).some(z => z.t === 'mil')); return (hit.length ? hit : all).map(p => p[1]);
  }
  function coordView() {
    cur = coordView;
    view.innerHTML = `${backTo()}<h2>עם מי מתאמים</h2><p class="sub">טלפונים שהגופים עצמם פרסמו. שומרים את המסך הזה: הוא נפתח גם בלי קליטה.</p>
      <ul class="phones">${Object.keys(PHONES).map(phoneRow).join('')}</ul>
      <p class="note">לשטח אש נכנסים רק בתיאום ובאישור מראש. לא יודעים אם המקום בשטח אש? נוגעים בו על המפה, והכרטיס אומר, עם הטלפון המתאים. נפל או תחמושת: לא נוגעים, מתרחקים ומדווחים.</p>
      <a class="btn2" target="_blank" rel="noopener" href="https://www.idf.il/${encodeURI('אתרי-יחידות/ענף-תשתיות-ופריסה/מפת-שטחי-אש')}/">מפת שטחי האש באתר צה"ל</a><a class="btn2" target="_blank" rel="noopener" href="https://www.parks.org.il/%d7%94%d7%96%d7%9e%d7%a0%d7%95%d7%aa-%d7%9c%d7%90%d7%aa%d7%a8%d7%99%d7%9d/">תיאום ביקור בשמורות ובגנים</a><a class="btn2" target="_blank" rel="noopener" href="https://mokedteva.co.il/">מוקד טבע: עדכונים על מסלולים</a>
      <p class="note">המספרים והשעות הם מה שכל גוף פרסם בתאריך שלידו. הם יכולים להשתנות. המספר לא עונה? המעודכן נמצא באתר של הגוף עצמו. ט.ל.ח.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  // Google's reviews may not be copied or drawn on another map, so a place opens there, at its own spot.
  const GOOK = Object.fromEntries(['spring', 'waterfall', 'camp', 'picnic', 'hut', 'view', 'cave', 'ruins', 'fort', 'tomb', 'memorial', 'peak', 'pass', 'fuel', 'lodge', 'food', 'shop', 'pharm', 'garage', 'tree', 'biz', 'syn', 'hospital', 'reserve', 'forest', 'beach', 'land', 'site', 'lake', 'trail', 'well'].map(k => [k, 1]));
  // Stars for a place, from registered users only: one mark each, no words. The average is shown from three marks up
  const RATEK = /^(spring|well|water|waterfall|lake|camp|hut|lodge|food|shop|pharm|garage|fuel|syn|picnic|view|peak|ruins|fort|cave|tomb|memorial|beach|tree|track|pass)$/;
  const rateKey = p => (+p[0]).toFixed(4) + ',' + (+p[1]).toFixed(4), rateAll = p => { const v = srvData().rates[rateKey(p)]; return Array.isArray(v) && v[0] >= 1 && v[0] <= 5 && v[1] >= 3 ? v : null; }, rateMine = p => { const v = LS.obj('masei.rate')[rateKey(p)]; return v >= 1 && v <= 5 ? v : 0; };
  const rateOf = p => { const v = rateAll(p); return v ? v[0] : rateMine(p); };
  const STARP = 'M12 3.200l2.700 5.600 6.100.8-4.500 4.250 1.100 6.050L12 16.950 6.600 19.900l1.100-6.050L3.200 9.600l6.100-.8z';
  function rateHTML(pl) {
    if (!SRV || pl.form || pl.u || !pl.name || !RATEK.test(pl.kind)) return ''; const a = rateAll(pl.p), m = rateMine(pl.p);
    return `<div class="rate"><div role="group" aria-label="הדירוג שלכם">${[1, 2, 3, 4, 5].map(n => `<button data-act="rate" data-v="${n}" class="${n <= m ? 'on' : ''}" aria-pressed="${n === m}" aria-label="${n === 1 ? 'כוכב אחד' : n + ' כוכבים'}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${STARP}"/></svg></button>`).join('')}</div><small>${a ? `<b>${a[0].toFixed(1)}</b> מתוך 5, לפי ${a[1]} מטיילים.` : 'הייתם כאן? מדרגים.'} ${m ? `הדירוג שלכם: ${m}.${a ? '' : ' הממוצע יופיע לכולם אחרי שלושה דירוגים.'}` : ''}</small></div>`;
  }
  function rateSet(pl, v) {
    if (!regOk()) return regOpen(() => { openPlace(pl, true); if (regOk()) rateSet(pl, v); });
    const all = LS.obj('masei.rate'), k = rateKey(pl.p); if (all[k] === v) { delete all[k]; v = 0; } else all[k] = v; LS.set('masei.rate', all); const b = $('#rateBox'); if (b && state.place === pl) b.innerHTML = rateHTML(pl); buzz();
    srvSend('/rate', { p: pl.p.map(x => +(+x).toFixed(5)), name: String(pl.name).slice(0, 60), v }).then(ok => toast(ok === null ? 'השרת לא קיבל את הדירוג.' : v ? (ok ? 'תודה. הדירוג נשמר.' : 'הדירוג נשמר בטלפון, ויישלח כשתהיה קליטה.') : 'הדירוג הוסר.', 3200));
  }
  // ---------- whoever opens a link to a point sees first where they are going, how long it takes from where they are, and what is on the way (0.47) ----------
  const invClock = s => new Date(Date.now() + s * 1000).toLocaleTimeString('he-IL', { timeZone: TZ, hour: '2-digit', minute: '2-digit' });
  const invTown = p => { if (!IDX) return ''; const x = nearest(['city', 'town', 'village'], p, 12).filter(q => /[א-ת]/.test(q.name || '')).map(q => [q, q.d / (q.kind === 'village' ? 1 : 1.6)]).sort((a, b) => a[1] - b[1])[0]; return x && x[0].d < 12 ? (x[0].d < 2.5 ? '' : 'אזור ') + x[0].name : ''; };
  // said over the way itself: Miqra according to the Masorah, as in heritage.json. One a day
  const ROADV = [["ה' יִשְׁמָר־צֵאתְךָ וּבוֹאֶךָ מֵעַתָּה וְעַד־עוֹלָם","תהלים קכא, ח"],["וְהִנֵּה אָנֹכִי עִמָּךְ וּשְׁמַרְתִּיךָ בְּכֹל אֲשֶׁר־תֵּלֵךְ וַהֲשִׁבֹתִיךָ אֶל־הָאֲדָמָה הַזֹּאת כִּי לֹא אֶעֱזָבְךָ עַד אֲשֶׁר אִם־עָשִׂיתִי אֵת אֲשֶׁר־דִּבַּרְתִּי לָךְ","בראשית כח, טו"],["כִּי־בְשִׂמְחָה תֵצֵאוּ וּבְשָׁלוֹם תּוּבָלוּן הֶהָרִים וְהַגְּבָעוֹת יִפְצְחוּ לִפְנֵיכֶם רִנָּה וְכָל־עֲצֵי הַשָּׂדֶה יִמְחֲאוּ־כָף","ישעיהו נה, יב"],["אָז תֵּלֵךְ לָבֶטַח דַּרְכֶּךָ וְרַגְלְךָ לֹא תִגּוֹף","משלי ג, כג"],["בָּרוּךְ אַתָּה בְּבֹאֶךָ וּבָרוּךְ אַתָּה בְּצֵאתֶךָ","דברים כח, ו"],["כִּי מַלְאָכָיו יְצַוֶּה־לָּךְ לִשְׁמָרְךָ בְּכָל־דְּרָכֶיךָ","תהלים צא, יא"],["הִנֵּה אָנֹכִי שֹׁלֵחַ מַלְאָךְ לְפָנֶיךָ לִשְׁמָרְךָ בַּדָּרֶךְ וְלַהֲבִיאֲךָ אֶל־הַמָּקוֹם אֲשֶׁר הֲכִנֹתִי","שמות כג, כ"]];
  function invHTML(pl) {
    const t = invTown(pl.p), g = pl.got && Date.now() - pl.got.t < 600000 ? pl.got.r : null, sp = g && g.split, ln = [];
    if (g) {
      const via = (g.along || []).filter(x => !/^(fuel|parking)$/.test(x[1])).slice(0, 3).map(x => `${esc(x[2])} <small>(${fmtKm(x[0])} ק"מ)</small>`); if (via.length) ln.push(['view', '<b>על הדרך:</b> ' + via.join(' · ')]);
      const hs = HER && state.opts.her !== false ? HER.list.filter(h => h.c > 0 && h.t !== 'r').map(h => [h, distToRoute(g, h.p)]).filter(x => x[1] < 3000).sort((a, b) => a[1] - b[1]).slice(0, 2) : []; if (hs.length) ln.push(['her', '<b>מהתנ"ך, ליד הדרך:</b> ' + hs.map(x => `<button class="lnk" data-her="${esc(x[0].id)}">${esc(x[0].n)}</button>`).join(' · ')]);
      const w = wxOf(g), d = w && w.days.find(x => x && x.d === new Date().toLocaleDateString('en-CA', { timeZone: TZ })); if (d) ln.push(['water', `<b>היום:</b> ${Math.round(d.lo)}° עד ${Math.round(d.hi)}°, ${+d.mm >= 0.2 ? `גשם עד ${+(+d.mm).toFixed(1)} מ"מ` : 'בלי גשם'}`]);
      const rs = RS ? rsAll().filter(x => distToRoute(g, x.p) < 4000) : []; if (rs.length) ln.push(['car', `<b>כבר היינו כאן:</b> ${rs.length === 1 ? 'חילוץ אחד' : rs.length + ' חילוצים'} ליד הדרך הזאת. <button class="lnk" data-act="rescues">מה קרה שם</button>`]);
    }
    const il = ilParts(new Date()), v = ROADV[Math.floor(Date.UTC(il.y, il.m - 1, il.d) / 864e5) % ROADV.length], ic = k => k === 'car' ? gIcon('car') : kindIcon(k);
    return [`<div class="inv"><small>${t ? 'נוסעים ל' : 'לאן נוסעים'}</small>${t ? `<b class="invt">${esc(t)}</b>` : ''}
      ${g ? `<div class="invn"><span><b>${altTime(g.eta)}</b><small>הערכה, בלי פקקים</small></span><span><b>${fmtKm(g.km)} ק"מ</b><small>${sp.dirt < 300 ? 'הכול בכביש' : fmtKm(sp.dirt / 1000) + ' ק"מ בעפר'}</small></span><span><b>${invClock(g.eta)}</b><small>אם יוצאים עכשיו</small></span></div>`
        : pl.inv === 2 ? '<p class="sub" role="status">מחשבים כמה זמן זה מכאן…</p>' : pl.inv === 4 ? '<p class="sub">אתם כבר כאן.</p>' : pl.inv === 3 ? '<p class="sub">לא הצלחתי לחשב את הדרך מכאן. אפשר לנווט עם Waze.</p>' : '<button class="btn2" data-act="invgo">כמה זמן זה מכאן?</button>'}</div>`,
      `${ln.length ? `<h3>מה בדרך</h3><ul class="invl">${ln.map(x => `<li>${ic(x[0])}<span>${x[1]}</span></li>`).join('')}</ul>` : ''}<blockquote class="pasuk"><p>${esc(v[0])}</p><cite>${esc(v[1])}</cite></blockquote>`];
  }
  let invT = 0;
  const invPaint = pl => { const b = $('#invBox'); if (b && state.place === pl) { const h = invHTML(pl); b.innerHTML = h[0]; const m = $('#invMore'); if (m) m.innerHTML = h[1]; } };
  async function invGo(pl) {                         // worked out on the phone, from where it is now
    if (pl.inv === 2 || !SNAP_OK) return;
    if (!(inMap(state.pos) && freshAny())) return startWatch(() => { if (state.place === pl) { if (inMap(state.pos)) invGo(pl); else { pl.inv = 3; invPaint(pl); } } }, true);
    const from = [+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)]; if (hav(from, pl.p) < 150) { pl.inv = 4; return invPaint(pl); }
    pl.inv = 2; invPaint(pl); await Promise.all([ensureIdx(), RS ? 0 : ensureRs()].map(x => Promise.resolve(x).catch(() => 0)));
    const g = await wayTo(from, pl.p, { name: String(pl.title || 'היעד').slice(0, 80), p: pl.p, q: '' }, null, false).catch(() => null);
    if (!g) { pl.inv = 3; return invPaint(pl); } g[0].temp = true; try { study(g[0]); } catch (e) { /* the numbers are enough */ } pl.got = { r: g[0], dense: g[1], t: Date.now(), from }; pl.inv = 1; invPaint(pl);
    if (LS.get('masei.wx.ok', 0) && navigator.onLine !== false && !REST.on) wxFetch(g[0]).then(() => invPaint(pl)).catch(() => 0);
  }
  function invStart(pl) {
    clearInterval(invT); invT = setInterval(() => { if (state.place !== pl || !$('#invBox')) return clearInterval(invT); if (document.hidden || state.nav) return; if (pl.got && Date.now() - pl.got.t > 300000) { pl.inv = 1; invGo(pl); } else invPaint(pl); }, 30000);      // the hour of arrival moves with the clock
    const w = () => invPaint(pl); if (!IDX) ensureIdx().then(w); if (!HER) ensureHer().then(w); if (!SNAP_OK || FRAMED) return;
    if (inMap(state.pos) && freshAny()) return void invGo(pl); if (navigator.permissions && navigator.permissions.query) navigator.permissions.query({ name: 'geolocation' }).then(q => { if (q.state === 'granted' && state.place === pl) invGo(pl); }).catch(() => 0);
  }
  function openPlace(pl, still) {
    pl.from = pl.from || (state.sel ? 'route' : 'home');
    cur = () => openPlace(pl, true); state.place = pl; setSpot(pl.p);
    const [E, N] = GEO.toITM(pl.p[0], pl.p[1]).map(Math.round), lat = pl.p[1].toFixed(5), lon = pl.p[0].toFixed(5), title = pl.kind === 'addr' ? pl.name + ', ' + pl.addr.town : pl.kind === 'grid' ? 'נקודת ציון' : pl.kind === 'track' && !pl.name ? 'דרך עפר' : dn(pl.name, pl.kind);
    if (!still && !pl.form && !pl.live && !pl.sid && (pl.name || pl.kind === 'grid')) histAdd({ k: 'p', n: title, p: pl.p, d: pl.kind, a: pl.kind === 'addr' ? pl.addr : undefined });
    pl.title = title; pl.q = pl.kind === 'addr' ? addrText(pl.addr) : '';
    const kindTxt = pl.kind !== 'grid' && pl.kind !== 'point' && pl.name && KHE[pl.kind] ? ' · ' + KHE[pl.kind] : '';
    pl.share = { title: 'מסעי: ' + title, text: `📍 ${title}${kindTxt}\nנ"צ ${E}/${N} (רשת ישראל החדשה)\n\nפותחים במסעי:\n${APP_URL}#p=${lat},${lon}${pl.name ? '&n=' + linkName(pl.name) : ''}\n\nניווט ב-Waze:\nhttps://waze.com/ul?ll=${lat}%2C${lon}&navigate=yes\n\nמסעי · ניווט שטח של עמותת ידיעת דרך ישראל` };
    const A = pl.kind === 'addr' ? pl.addr : null, hm = getHome(), isHome = !!hm && hav(hm.p, pl.p) < 30;
    const chips = [pl.kind === 'grid' ? 'לפי מה שהקלדתם' : pl.name && pl.kind !== 'fuel' && !(pl.inv && pl.kind === 'point') ? KHE[pl.kind] : '', A ? (!A.num ? 'אמצע הרחוב' : A.ex === 1 ? 'מספר הבית לפי המפה הפתוחה' : A.ex === 2 ? `ליד מספר ${esc(A.near)}: המספר שביקשתם לא במפה` : A.nh ? 'אמצע הרחוב: מספרי הבתים נטענים כשיש קליטה' : 'אמצע הרחוב: מספר הבית לא במפה') : '', isHome ? 'הבית' : '', ICON[pl.kind] && pl.x ? `גובה ${Math.round(pl.x)} מ'` : '', { lake: 1, reserve: 1, military: 1, forest: 1 }[pl.kind] && pl.x >= 1 ? `כ-${Math.round(pl.x)} קמ"ר על המפה` : ''].filter(Boolean);
    const near = state.routes.filter(r => r.km >= 0.2).map(r => [r, distToRoute(r, pl.p)]).filter(x => x[1] < 2500).sort((a, b) => a[1] - b[1]).slice(0, 4);
    const tip = TIP[pl.kind] || ((pl.kind === 'wadi' || pl.kind === 'river') && winter() ? 'חורף: לפני שנכנסים לנחל בודקים תחזית והתרעות שיטפונות.' : '');
    view.innerHTML = `<button class="back" data-act="${pl.from}">› ${pl.from === 'route' ? 'חזרה למסלול' : pl.from === 'results' ? 'חזרה לתוצאות' : /^(climbs|spots|mis|news)$/.test(pl.from) ? 'חזרה לרשימה' : 'חזרה'}</button><h2>${esc(pl.form ? 'שמירת נקודה' : title)}</h2>
      <div class="chips">${chips.map(c => `<span class="chip">${c}</span>`).join('')}<span id="zoneBox"></span></div>
      ${pl.inv ? `<div id="invBox">${invHTML(pl)[0]}</div>` : ''}${pl.u ? usrHTML(pl.u) : ''}${pl.kind === 'track' && SNAP_OK ? ROADBTN : ''}
      ${pl.form ? '' : FRAMED ? `<a class="cta" target="_blank" rel="noopener" href="${esc(wazeTo(pl.p, pl.q))}">${A ? 'ניווט לכתובת ב-Waze' : 'ניווט לכאן ב-Waze'}</a>` : `<div class="two go2"><button class="cta" data-act="routeto">מסלול במסעי</button><a class="cta alt" target="_blank" rel="noopener" href="${esc(wazeTo(pl.p, pl.q))}">ניווט ב-Waze</a></div><p class="sub" style="margin:6px 2px 0">${A ? 'בעיר ובכביש עדיף Waze: הוא מכיר פקקים' + (A.ex !== 1 ? ', ומוצא את הדלת' : '') + '.' : 'מסעי מכירה גם דרכי עפר. בכביש, Waze מכיר פקקים.'}</p>`}
      ${pl.inv ? `<div id="invMore">${invHTML(pl)[1]}</div>` : ''}<div id="spotBox">${spotHTML({ pl })}</div>${misCard(pl)}<div id="passBox">${passHTML({ pl })}</div><div id="rateBox">${rateHTML(pl)}</div>
      ${FRAMED || pl.form || !pl.name || !GOOK[pl.kind] ? '' : `<a class="goog" target="_blank" rel="noopener" href="https://www.google.com/maps/search/${encodeURIComponent(title)}/@${lat},${lon},15z?hl=iw"><span class="gtag" aria-hidden="true">Google</span><span><b>דירוג וביקורות ב-Google Maps</b><small>נפתח באתר של גוגל. המידע שם של גוגל, לא של מסעי</small></span><span class="chev">‹</span></a>`}
      <div id="gradeBox"></div><div id="watBox">${pl.form ? '' : waterHTML(pl)}</div><div id="storyBox">${pl.form ? '' : storyHTML(pl)}</div>${pl.form ? '' : svHTML(pl)}<div id="infoBox">${pl.form ? '' : infoHTML(pl)}</div><div id="coordBox">${pl.form ? '' : coordAt(pl)}</div>
      <div class="grid"><small>נקודת ציון · רשת ישראל החדשה</small><div class="num" dir="ltr">${E} / ${N}</div><small dir="ltr">${lat}, ${lon}</small></div>
      ${pl.form ? '' : `<div class="two"><button class="btn2" data-act="copy">העתקת הנ"צ</button><button class="btn2" data-act="share">שיתוף הנקודה</button></div>`}
      ${FRAMED || pl.form ? '' : `<div class="two" style="margin-top:8px">${HOMEK[pl.kind] ? `<button class="btn2" data-act="${isHome ? 'clearhome' : 'sethome'}">${isHome ? 'ביטול "הביתה"' : 'קביעה כ"הביתה"'}</button>` : ''}</div>`}
      ${notesOfPlace(pl)}<div id="ptBox">${ptBoxHTML(pl)}</div>
      ${tip ? `<p class="note">${tip}</p>` : ''}
      ${near.length ? `<h3>מסלולים שעוברים כאן</h3><ul class="list">${near.map(([r, d]) => `<li><button class="row" data-route="${esc(r.id)}"><span class="dot"></span><span><b>${esc(r.name)}</b><small>${fmtKm(r.km)} ק"מ · ${d < 60 ? 'עובר בנקודה' : fmtD(d / 1000) + ' מהנקודה'}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : ''}
      <div id="nearBox">${nearHTML(pl.p, pl.kind)}</div>
      ${FRAMED || pl.kind === 'mine' || pl.form ? '' : '<button class="btn2 quiet" data-act="fix" style="margin-top:12px">מצאתם טעות? איך מתקנים</button>'}`;
    snap(pl.form && !wide() ? 'full' : 'half'); view.scrollTop = 0; ptMediaShow(pl);
    if (!IDX) ensureIdx().then(() => { const b = $('#nearBox'); if (b && state.place === pl) b.innerHTML = nearHTML(pl.p, pl.kind); });
    if (!WT && !pl.form && /^(spring|waterfall|water)$/.test(pl.kind)) ensureWt().then(() => { const b = $('#watBox'); if (b && state.place === pl) b.innerHTML = waterHTML(pl); });
    if (!ST && !pl.form) ensureSt().then(() => { const b = $('#storyBox'); if (b && state.place === pl) b.innerHTML = storyHTML(pl); });
    if (!DET && !pl.form) ensureDet().then(() => { const b = $('#infoBox'); if (b && state.place === pl) b.innerHTML = infoHTML(pl); });
    if (!TER && !pl.form) ensureTerrain().then(() => { const b = $('#coordBox'); if (b && state.place === pl) b.innerHTML = coordAt(pl); });
    const zones = () => { const b = $('#zoneBox'); if (b && state.place === pl) b.innerHTML = zoneChips(pl.p); const g = $('#gradeBox'); if (g && state.place === pl) g.innerHTML = markHTML(pl) + gradeHTML(pl); };
    if (still) { zones(); map.once('idle', zones); return; }
    map.once('moveend', () => map.once('idle', zones));
    const x = pl.x || 0, k = pl.kind;
    const zoom = k === 'point' || pl.stay ? Math.max(map.getZoom(), 12.5) : k === 'region' ? 9.5 : k === 'city' ? 11.5 : k === 'town' ? 12.5 : k === 'village' ? 13.5
      : LINEK[k] ? Math.max(9.5, Math.min(14, 14.5 - Math.log2(Math.max(1, x))))
        : AREAK[k] ? Math.max(9.5, Math.min(14, 14 - Math.log2(Math.max(1, Math.sqrt(x))))) : 14.5;
    map.flyTo({ center: pl.p, zoom, offset: off(), duration: k === 'point' || pl.stay ? 500 : 1200 });
  }

  // ---------- a place from the Hebrew Bible: its name as the verses write it, and one verse that names it ----------
  const ensureHer = () => herP || (herP = getJSON(BASE + 'heritage.json').then(j => {
    if (j && Array.isArray(j.places)) {
      const list = j.places.map(h => Object.assign({ cls: herCls(h), nn: nrm(h.n), hn: nrm(h.h) }, h));
      HER = { list, by: new Map(list.map(h => [h.id, h])) };
      const put = () => { const src = map.getSource('heritage'); if (src) src.setData(mapData().heritage); else map.once('styledata', put); };          // the map's style may still be loading
      put(); const vc = document.getElementById('verseCard'); if (vc && !vc.innerHTML) { vc.innerHTML = verseCard(); if (cur === home && !state.nav && sheet.classList.contains('half') && !view.scrollTop) snap('half'); }
    }
    return HER;
  }));
  const HK = { s: 'יישוב', m: 'הר או גבעה', w: 'מקור מים', v: 'נחל או עמק', p: 'מעלה', r: 'אזור', o: 'מקום' };
  const herRow = (h, sub) => `<li><button class="row" data-her="${esc(h.id)}">${kindIcon('her')}<span><b class="hn">${esc(h.h)}${h.c === 0 ? ' <i class="hq">(?)</i>' : ''}</b><small>${h.w ? esc(h.w) + '<br>' : ''}${esc(h.r)}${sub ? ' · ' + sub : ''}</small></span><span class="chev">‹</span></button></li>`;
  const herVerse = h => esc(h.x.slice(0, h.k[0])) + '<b>' + esc(h.x.slice(h.k[0], h.k[1])) + '</b>' + esc(h.x.slice(h.k[1]));
  const HER_SRC = 'הפסוק מתוך "מקרא על פי המסורה" שב<a target="_blank" rel="noopener" href="https://he.wikisource.org/wiki/%D7%9E%D7%A7%D7%A8%D7%90_%D7%A2%D7%9C_%D7%A4%D7%99_%D7%94%D7%9E%D7%A1%D7%95%D7%A8%D7%94#%D7%A8%D7%90%D7%A9">ויקיטקסט</a> (CC BY-SA 4.0), בלי טעמי המקרא, ושם ה\' מוצג כ-ה\'. ' +
    'המיקום והזיהוי לפי <a target="_blank" rel="noopener" href="https://www.openbible.info/geo/">OpenBible.info</a>, והשם לפי <a target="_blank" rel="noopener" href="https://stepbible.github.io/STEPBible-Data/">STEPBible</a> (CC BY 4.0).';
  function openHer(id, still, from) {
    const h = HER && HER.by.get(id); if (!h) return;
    from = from || (still && state.her === id && state.herFrom) || (state.sel ? 'route' : 'home');
    cur = () => openHer(id, true, from); state.place = { p: h.p, her: id, from }; state.her = id; state.herFrom = from; setSpot(h.p); if (!still && !state.nav) histAdd({ k: 'h', i: id, n: h.n, p: h.p });
    const near = state.routes.map(r => [r, distToRoute(r, h.p)]).filter(x => x[1] < 3000).sort((a, b) => a[1] - b[1]).slice(0, 4);
    const drive = !!state.nav;                       // in a drive the card is for reading only: nothing in it leads anywhere
    view.innerHTML = `<button class="back" data-act="${from}">› ${{ route: 'חזרה למסלול', results: 'חזרה לתוצאות', herlist: 'חזרה לרשימה', navbar: 'חזרה לנסיעה', around: 'חזרה ל"מה סביבנו"', trip: 'חזרה לסיכום' }[from] || 'חזרה'}</button>
      <p class="herk">${kindIcon('her')}<span>מקום מהמקרא · ${HK[h.t] || HK.o}</span></p><h2 class="hername">${esc(h.h)}</h2>
      <div class="chips">${h.c === 0 ? '<span class="chip warn">זיהוי לא ודאי</span>' : h.c < 2 ? '<span class="chip">הזיהוי מקובל, לא ודאי</span>' : ''}${h.z ? '<span class="chip">נמשך גם מעבר לגבול</span>' : ''}<span id="zoneBox">${zoneChipsAt(h.p) || ''}</span></div>
      ${h.w ? `<p class="herw">${esc(h.w)}</p>` : ''}<blockquote class="pasuk"><p>${herVerse(h)}</p><cite>${esc(h.r)}</cite></blockquote>
      ${h.m > 1 ? `<p class="sub">המקום נזכר ב-${h.m} פסוקים במקרא.${h.o ? ' בין השאר: ' + h.o.map(esc).join(' · ') + '.' : ''}</p>` : ''}
      ${h.s ? `<p class="sub">בנקודה הזאת היום: ${esc(h.s)}.</p>` : ''}
      ${h.c === 0 ? '<p class="note"><b>למקום הזה יש יותר מהצעת זיהוי אחת.</b> כאן מסומנת ההצעה שמקבלת את הציון הגבוה ביותר במאגר, והיא לא ודאית. לכן השם מופיע במפה עם סימן שאלה.</p>' : ''}
      ${drive ? '' : `<div class="two"><a class="btn2" target="_blank" rel="noopener" href="https://www.sefaria.org.il/${encodeURI(h.q)}?lang=he">הפרק בספריא</a><button class="btn2" data-act="herpt">נקודת ציון ושיתוף</button></div>
      ${h.wk ? `<a class="btn2" style="margin-top:8px" target="_blank" rel="noopener" href="https://he.wikipedia.org/wiki/${encodeURIComponent(h.wk.replace(/ /g, '_'))}">עוד על האתר בוויקיפדיה: ${esc(h.wk.replace(/ \([^)]*\)$/, ''))}</a>` : ''}<button class="btn2" data-act="hershare" style="margin-top:8px">שיתוף הפסוק בתמונה</button>${CAN_VOICE ? '<div id="voiceBox" class="voicebox"></div>' : ''}`}
      ${near.length && !drive ? `<h3>מסלולים שעוברים ליד</h3><ul class="list">${near.map(([r, d]) => `<li><button class="row" data-route="${esc(r.id)}"><span class="dot"></span><span><b>${esc(r.name)}</b><small>${fmtKm(r.km)} ק"מ · ${d < 150 ? 'עובר במקום' : fmtD(d / 1000) + ' מהמקום'}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : ''}
      ${h.w ? '<p class="sub">השורה שלפני הפסוק כתובה בידי העמותה, לפי הפרק עצמו.</p>' : ''}<p class="note">זיהוי של מקום מהמקרא הוא הצעה של חוקרים, ולא תמיד יש עליו הסכמה. המקום מוצג כאן לידיעה בלבד, ולא כהמלצה להגיע אליו. ${HER_SRC}</p>
      ${FRAMED || drive ? '' : '<button class="btn2 quiet" data-act="fixher">מצאתם טעות? הצעת תיקון</button>'}`;
    snap('half'); view.scrollTop = 0;
    if (!TER) ensureTerrain().then(() => { const b = $('#zoneBox'); if (b && state.place && state.place.her === id) b.innerHTML = zoneChipsAt(h.p) || ''; });
    if (!drive) { voiceDraw(); setTimeout(() => { if (state.her === id) herCard(h, herNear(h)).catch(() => { /* the words go without the picture */ }); }, 350); }      // the picture is made ahead, so that sharing opens right on the tap
    if (still) return;
    map.flyTo({ center: h.p, zoom: h.t === 'r' ? Math.max(9.5, Math.min(map.getZoom(), 11)) : Math.max(map.getZoom(), 12.5), offset: off(), duration: 1100 });
  }
  // ---------- a verse to pass on (0.10): the place, its verse and its source as a picture, and the same words as text ----------
  function herNear(h) { return inMap(state.pos) && Date.now() - (state.fixT || 0) < 600000 && hav(state.pos, h.p) < (h.t === 'r' ? 15000 : 5000); }
  function herShareText(h, near) { return `${near ? 'עברנו ליד ' + h.h : h.h + ', מקום מהמקרא'}${h.c === 0 ? ' (זיהוי לא ודאי)' : ''}${h.w ? '\n' + h.w : ''}\n"${h.x}"\n${h.r}\n\nמסעי · ניווט השטח של עמותת ידיעת דרך ישראל\n${APP_URL}#h=${h.id}`; }
  async function herCard(h, near) {
    const cards = state.herCards || (state.herCards = new Map()), key = h.id + (near ? '+' : ''); if (cards.get(key)) return cards.get(key);
    const W = 1080, H = 1350, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
    try { await Promise.all([document.fonts.load('700 90px Rubik', h.h), document.fonts.load('500 56px Rubik', h.x), document.fonts.load('700 64px Karantina', 'ידיעת דרך')]); } catch (e) { /* the system's letters will do */ }
    const img = await new Promise(res => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = BASE + 'logo.svg'; });
    const INK = '#13204A', SOFT = '#6A635A', HERC = '#A4532F', F = 'Rubik, system-ui, sans-serif';
    g.fillStyle = '#F4F6FC'; g.fillRect(0, 0, W, H); g.strokeStyle = HERC; g.lineWidth = 6; g.strokeRect(36, 36, W - 72, H - 222);
    g.direction = 'rtl'; g.textBaseline = 'alphabetic';
    if (img) g.drawImage(img, W / 2 - 70, 92, 140, 140);
    const center = (t, y, font, color) => { g.font = font; g.fillStyle = color; g.textAlign = 'center'; g.fillText(t, W / 2, y); };
    center((near ? 'עברנו ליד' : 'מקום מהמקרא') + (h.c === 0 ? ' · זיהוי לא ודאי' : ''), 306, `500 36px ${F}`, SOFT);
    let fs = 104; g.font = `700 ${fs}px ${F}`; while (fs > 56 && g.measureText(h.h).width > W - 200) { fs -= 6; g.font = `700 ${fs}px ${F}`; }
    center(h.h, 436, `700 ${fs}px ${F}`, INK);
    const k0 = h.k ? h.k[0] : -1, k1 = h.k ? h.k[1] : -1, words = []; let pos = 0;         // the verse, word by word; the letters of the place's name are in colour, as in the card
    for (const w of h.x.split(' ')) {
      const a = pos, b = pos + w.length, runs = []; pos = b + 1;
      if (k1 <= a || k0 >= b) runs.push([w, 0]); else { if (k0 > a) runs.push([w.slice(0, k0 - a), 0]); runs.push([w.slice(Math.max(0, k0 - a), Math.min(w.length, k1 - a)), 1]); if (k1 < b) runs.push([w.slice(k1 - a), 0]); }
      words.push(runs);
    }
    let size = 62, lines, sp, lh;
    for (;;) {                                         // the largest letters with which the verse fits its box
      size -= 2; lh = Math.round(size * 1.9); g.font = `500 ${size}px ${F}`; sp = g.measureText(' ').width; lines = [[]]; let lw = 0;
      for (const runs of words) {
        let ww = 0; for (const r of runs) { g.font = `${r[1] ? 700 : 500} ${size}px ${F}`; r[2] = g.measureText(r[0]).width; ww += r[2]; }
        if (lines[lines.length - 1].length && lw + sp + ww > W - 220) { lines.push([]); lw = 0; }
        lw += (lines[lines.length - 1].length ? sp : 0) + ww; lines[lines.length - 1].push({ runs: runs.map(r => r.slice()), w: ww });
      }
      if (lines.length * lh <= 520 || size <= 30) break;
    }
    let y = 520 + Math.max(0, 520 - lines.length * lh) / 2 + size;
    for (const ln of lines) {
      let x = (W + ln.reduce((a, w) => a + w.w, 0) + sp * (ln.length - 1)) / 2; g.textAlign = 'right';
      for (const w of ln) { for (const r of w.runs) { g.font = `${r[1] ? 700 : 500} ${size}px ${F}`; g.fillStyle = r[1] ? HERC : INK; g.fillText(r[0], x, y); x -= r[2]; } x -= sp; }
      y += lh;
    }
    center(h.r, 1092, `500 40px ${F}`, SOFT);
    center('נוסח הפסוק: מקרא על פי המסורה, ויקיטקסט', 1140, `400 24px ${F}`, SOFT);
    g.fillStyle = INK; g.fillRect(0, H - 150, W, 150);
    center('ידיעת דרך', H - 80, `700 68px Karantina, ${F}`, '#F2B824'); center('מסעי · ניווט שטח 4X4 · עמותת ידיעת דרך ישראל', H - 34, `500 28px ${F}`, '#F4F6FC');
    const blob = await new Promise(res => c.toBlob(res, 'image/png')); if (blob) cards.set(key, blob); return blob;
  }
  async function herShare() {
    const h = HER && HER.by.get(state.her); if (!h) return;
    const near = herNear(h), text = herShareText(h, near), title = 'מסעי: ' + h.n, made = state.herCards && state.herCards.get(h.id + (near ? '+' : ''));
    const go = blob => {
      let file = null; try { if (blob) file = new File([blob], 'masei-' + h.id + '.png', { type: 'image/png' }); } catch (e) { /* no files here */ }
      if (navigator.share && !FRAMED) return navigator.share(file && navigator.canShare && navigator.canShare({ files: [file] }) ? { title, text, files: [file] } : { title, text }).catch(() => { /* closed without sharing */ });
      window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
    };
    if (made) return go(made);
    try { return go(await herCard(h, near)); } catch (e) { return go(null); }
  }
  // ---------- places from the Bible aloud (0.10): when a drive passes one, the phone's voice says its name and one sentence. A recording of your own for the place is played instead. ----------
  // The sentences below restate the verse that the card shows, and nothing else. They wait for Idan's review (project doc), and each is tied to its verse: when the verse of the place changes, the sentence is not said.
  const HSTORY = {
    hab3fd96: { r: 'שופטים יג, כה', say: 'לפי ספר שופטים, כאן, בין צרעה לאשתאול, התחילה רוח השם לפעם בשמשון.' },
    hae05348: { r: 'שופטים טו, ח', say: 'לפי ספר שופטים, אחרי ששמשון הכה את הפלשתים מכה גדולה, הוא ירד וישב בסעיף סלע עיטם.' },
    ha42c452: { r: 'יהושע טו, י', say: 'בספר יהושע, גבול נחלת יהודה עובר כאן: אל כתף הר יערים מצפון, היא כסלון, ומשם הוא יורד לבית שמש.' },
    ha4a5cce: { r: 'בראשית יד, ג', say: 'בספר בראשית כתוב שכאן חברו המלכים למלחמה, ושעמק השידים הוא ים המלח.' },
    ha39267b: { r: 'שופטים א, לו', say: 'בספר שופטים כתוב שגבול האמורי היה ממעלה עקרבים, מהסלע ומעלה.' },
    ha5947d7: { r: 'יחזקאל מז, יט', say: 'בספר יחזקאל, גבול הדרום של הארץ מתחיל כאן: מתמר עד מי מריבות קדש.' }
  };
  function herSayText(h) { const st = HSTORY[h.id]; return h.h.replace(/־/g, ' ') + '. ' + (st && st.r === h.r ? st.say : 'מקום מהמקרא, נזכר בספר ' + String(h.r).replace(/ [^ ]+, [^ ]+$/, '') + '.'); }
  function sayAfter(text, tries) {                    // a turn that is being spoken is not cut off by a place
    try { if ((voK || window.speechSynthesis && speechSynthesis.speaking) && tries > 0) { setTimeout(() => sayAfter(text, tries - 1), 2500); return; } } catch (e) { /* no speech here */ }
    say(text);
  }
  function voiceIds() { const v = LS.get('masei.voices', []); return Array.isArray(v) ? v.filter(x => typeof x === 'string') : []; }
  async function voiceGet(id) { if (!CAN_MEDIA) return null; try { const r = await (await caches.open(MEDIA)).match(BASE + 'voice/' + id); return r ? await r.blob() : null; } catch (e) { return null; } }
  async function voicePut(id, blob) { await (await caches.open(MEDIA)).put(BASE + 'voice/' + id, new Response(blob, { headers: { 'content-type': blob.type || 'audio/webm' } })); const v = voiceIds(); if (!v.includes(id)) { v.push(id); LS.set('masei.voices', v); } }
  async function voiceDel(id) { try { await (await caches.open(MEDIA)).delete(BASE + 'voice/' + id); } catch (e) { /* it was not there */ } LS.set('masei.voices', voiceIds().filter(x => x !== id)); }
  function voiceUnlock() {                           // a phone plays a sound later only from a player that a touch has started once
    try { if (!voiceEl) voiceEl = new Audio(); if (!voiceIds().length && !VO.size) return; voiceEl.onended = null; voiceEl.src = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA='; const p = voiceEl.play(); if (p && p.catch) p.catch(() => { /* it stays locked: the phone's voice speaks */ }); } catch (e) { /* no sound here */ }
  }
  function voicePrime() {                            // a phone lets a page speak or play a sound later only when a touch has started it once. The tap that starts the drive starts both, with no sound.
    try { if (heVoice && voiceOn() && window.speechSynthesis) { const u = new SpeechSynthesisUtterance(' '); u.voice = heVoice; u.lang = heVoice.lang; u.volume = 0; speechSynthesis.speak(u); } } catch (e) { /* no speech here */ }
    voiceUnlock();
  }
  async function herAloud(h) {
    if (state.opts.herVoice === false || !voiceOn()) return; srvCount('listen'); histAdd({ k: 'h', i: h.id, n: h.n, p: h.p, s: 1 });
    if (voiceIds().includes(h.id)) {
      const blob = await voiceGet(h.id);
      if (blob) try {
        if (!voiceEl) voiceEl = new Audio(); voiceEl.onended = null; voK = ''; if (voiceEl._u) URL.revokeObjectURL(voiceEl._u);
        voiceEl._u = URL.createObjectURL(blob); voiceEl.src = voiceEl._u; try { speechSynthesis.cancel(); } catch (e) { /* no speech here */ }
        await voiceEl.play(); return;
      } catch (e) { /* the phone refused to play: its own voice speaks */ }
    }
    sayAfter(herSayText(h), 4);
  }
  async function voiceDraw() {
    const b = $('#voiceBox'), id = state.her, h = b && HER && HER.by.get(id); if (!b || !h) return;
    if (VREC.url) { URL.revokeObjectURL(VREC.url); VREC.url = null; }
    const head = '<h3>הקול שלכם למקום הזה</h3>';
    if (VREC.mr && VREC.id === id) { b.innerHTML = head + '<p class="sub" id="vrT" aria-live="polite">מקליט… 0:00</p><div class="two"><button class="cta" data-act="voicestop">סיום ושמירה</button><button class="btn2" data-act="voicecancel">ביטול</button></div>'; return; }
    const blob = voiceIds().includes(id) ? await voiceGet(id) : null; if (state.her !== id || !$('#voiceBox')) return;
    if (!blob) { b.innerHTML = head + '<p class="sub">מקליטים עד דקה: סיפור, פסוק, או מה שרואים כאן. ההקלטה נשארת במכשיר הזה, ומושמעת כשנוסעים ליד המקום.</p><button class="btn2" data-act="voicerec">הקלטה</button>'; return; }
    VREC.url = URL.createObjectURL(blob);
    b.innerHTML = head + `<audio controls preload="metadata" src="${VREC.url}" aria-label="ההקלטה שלכם למקום הזה"></audio><p class="sub">מושמעת כשנוסעים ליד המקום, במקום הקול של הטלפון.</p>
      <div class="two"><button class="btn2" data-act="voicerec">הקלטה מחדש</button><button class="btn2" data-act="voicedel">מחיקה</button></div>${navigator.share ? '<button class="btn2" data-act="voiceshare" style="margin-top:8px">שליחת ההקלטה</button>' : ''}`;
  }
  async function voiceRec() {
    const id = state.her; if (!id || VREC.mr) return;
    let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch (e) { return toast(/NotAllowed|Security|Permission/i.test(String(e && e.name)) ? 'המיקרופון חסום. מאשרים אותו בהגדרות הדפדפן, לאתר של מסעי.' : 'לא נמצא מיקרופון במכשיר.'); }
    let mr; try { mr = new MediaRecorder(stream); } catch (e) { stream.getTracks().forEach(t => t.stop()); return toast('המכשיר הזה לא מקליט כאן.'); }
    VREC.mr = mr; VREC.id = id; VREC.chunks = []; VREC.t0 = Date.now(); VREC.keep = true;
    mr.ondataavailable = e => { if (e.data && e.data.size) VREC.chunks.push(e.data); };
    mr.onstop = async () => {
      clearInterval(VREC.tick); stream.getTracks().forEach(t => t.stop());
      const blob = new Blob(VREC.chunks, { type: mr.mimeType || (VREC.chunks[0] && VREC.chunks[0].type) || 'audio/webm' }), keep = VREC.keep, rid = VREC.id;
      VREC.mr = null; VREC.id = null; VREC.chunks = [];
      if (keep && blob.size > 800) { try { await voicePut(rid, blob); toast('ההקלטה נשמרה במכשיר.'); } catch (e) { toast('אין מקום במכשיר לשמור את ההקלטה.'); } }
      voiceDraw();
    };
    mr.start(250);
    VREC.tick = setInterval(() => { const sec = Math.floor((Date.now() - VREC.t0) / 1000), el = $('#vrT'); if (el) el.textContent = 'מקליט… ' + Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0'); if (sec >= 60) voiceStop(true); }, 500);
    voiceDraw();
  }
  function voiceStop(keep) { if (!VREC.mr) return; VREC.keep = keep; try { VREC.mr.stop(); } catch (e) { VREC.mr = null; VREC.id = null; clearInterval(VREC.tick); voiceDraw(); } }
  async function voiceShare() {
    const h = HER && HER.by.get(state.her), blob = h && await voiceGet(h.id); if (!blob || !navigator.share) return;
    const ext = /mp4|m4a|aac/.test(blob.type) ? 'm4a' : /ogg/.test(blob.type) ? 'ogg' : 'webm', text = `הקלטה למקום: ${h.n} (${h.r})`;
    let file = null; try { file = new File([blob], 'masei-' + h.id + '.' + ext, { type: blob.type || 'audio/webm' }); } catch (e) { /* no files here */ }
    if (file && navigator.canShare && navigator.canShare({ files: [file] })) navigator.share({ title: 'מסעי: ' + h.n, text, files: [file] }).catch(() => { /* closed without sharing */ });
    else toast('הטלפון הזה לא שולח קובצי קול מכאן.');
  }
  // ---------- the summary of a drive, and the log of drives (0.10): kept on the device ----------
  function tripList() {                              // whatever the storage holds, a drive is: an id, a time, minutes, kilometres, a route and its name, and ids of places
    return LS.arr('masei.trips').filter(t => t.id && isFinite(+t.t0) && isFinite(+t.km)).map(t => ({ id: String(t.id).slice(0, 40), t0: +t.t0, min: Math.max(0, +t.min || 0), km: Math.max(0, +t.km), rid: String(t.rid || ''), name: String(t.name == null ? '' : t.name).slice(0, 80), mov: +t.mov > 0 && isFinite(+t.mov) ? Math.min(+t.mov, Math.max(1, +t.min || 0)) : 0, cov: +t.cov > 0 ? Math.min(1, +t.cov) : 0, veh: /^[345]$/.test(String(t.veh)) ? String(t.veh) : '', sent: t.sent ? 1 : 0, ev: Array.isArray(t.ev) ? t.ev.filter(e => Array.isArray(e) && typeof e[0] === 'string' && okP([e[1], e[2]])).slice(0, 40) : [], sh: t.sh && typeof t.sh.id === 'string' && typeof t.sh.tok === 'string' ? { id: t.sh.id, tok: t.sh.tok } : undefined, her: Array.isArray(t.her) ? t.her.filter(x => typeof x === 'string').slice(0, 200) : [] }));
  }
  function tripDone(n) {
    const sMax = Math.max(n.sMax || 0, n.s || 0), her = HER ? herAlong(n.r).filter(x => x[0].t !== 'r' && x[0].c > 0 && x[1] >= n.s0 - 400 && x[1] <= sMax + 400).map(x => x[0].id) : [];
    const tr = { id: 't' + n.t0, t0: n.t0, min: Math.max(1, Math.round((Date.now() - n.t0) / 60000)), km: +((Math.max(0, sMax - n.s0) + (n.past || 0)) / 1000).toFixed(1), rid: (n.first || n.r).id, name: String((n.first || n.r).name).slice(0, 80), her,
      mov: (n.pastMs || 0) + (n.mv ? n.mv.ms : 0) > 0 ? Math.max(1, Math.round(((n.pastMs || 0) + (n.mv ? n.mv.ms : 0)) / 60000)) : 0, cov: n.first ? 0 : +(Math.max(0, sMax - n.s0) / (n.r.cum[n.r.cum.length - 1] || 1)).toFixed(3), veh: '', ev: n.q ? n.q.ev : [] };
    rideNum(n, tr); tripKeep(tr); if (state.trail && state.trail.id === tr.id) trkKeep(tr.id, state.trail.pts);
    if (state.opts.rideShare === true && state.trail) ridePack(tr, {}).then(b => { if (b) { tr.sh = { id: b.id, tok: b.tok }; tripKeep(tr); rideQ(b); } }); tripView(tr, 'home'); endVerse();
  }
  function endVerse() { ensurePh().then(() => { const b = $('#endVerse'); if (b && !b.innerHTML) b.innerHTML = pv(PH && PH.end); }); }
  function tripKeep(tr) { LS.set('masei.trips', [tr].concat(tripList().filter(t => t.id !== tr.id)).sort((a, b) => b.t0 - a.t0).slice(0, 40)); keepSoon(); }
  // ---------- the line as it was really driven, beside the one that was planned (0.30): kept by itself with every drive, the last twenty
  const trkThin = g => thin(g, 1500).map(q => [+(+q[0]).toFixed(5), +(+q[1]).toFixed(5), q[2] == null ? null : Math.round(q[2])]), trks = () => LS.arr('masei.tracks').filter(x => typeof x.id === 'string' && Array.isArray(x.pts) && x.pts.length > 1 && x.pts.every(okP)), trkOf = id => (trks().find(x => x.id === id) || {}).pts || null;
  function trkKeep(id, g) { if (!g || g.length < 6) return; const old = trks().filter(x => x.id !== id); for (let n = 19; n >= 0; n -= 5) { LS.set('masei.tracks', [{ id, pts: trkThin(g) }].concat(old.slice(0, n))); if (LS.arr('masei.tracks').some(x => x.id === id)) break; } keepSoon(); }      // no room on the phone: the oldest go first
  function trkCmp(g, r) {                            // where the drive left the planned line: more than 90 metres from it, for more than 200 metres, between two parts that were on it
    const D = g.map(q => distToRoute(r, q)), on = D.map(d => d <= 90), a = on.indexOf(true), z = on.lastIndexOf(true), out = []; if (a < 0) return { none: 1, out }; let km = 0, st = -1, at = 0, len = 0;
    for (let i = 1; i < g.length; i++) { const d = hav(g[i - 1], g[i]); km += d; if (i <= a || i > z) continue; if (!on[i]) { if (st < 0) { st = i; at = km - d; len = 0; } len += d; } else if (st >= 0) { len += d; if (len > 200) out.push({ at, len, i: st, far: Math.max(...D.slice(st, i)) }); st = -1; } } return { out };
  }
  function droveSet(g) { const n = g ? [{ type: 'Feature', properties: { st: 0 }, geometry: { type: 'LineString', coordinates: g.map(q => [q[0], q[1]]) } }] : null; if (!n && !state.drove) return; state.drove = n; refreshData(); }
  function trkHTML(tr) {
    const g = trkOf(tr.id); if (!g) return ''; const r = state.routes.find(x => x.id === tr.rid), c = r && !r.dest ? trkCmp(g, r) : null, km = lenOf([g]) / 1000, o = c ? c.out : [];
    return `<h3>הדרך שנסעתם בפועל</h3><p class="sub">${fmtKm(km)} ק"מ, הקו האדום במפה.${r ? ` הקו הצהוב הוא המסלול שתוכנן, ${fmtKm(r.km)} ק"מ.` : ''}</p>${c ? (c.none ? '<p class="note">לא נסעתם על המסלול שתוכנן.</p>' : o.length ? `<p><b>${o.length === 1 ? 'במקום אחד נסעתם אחרת' : 'ב-' + o.length + ' מקומות נסעתם אחרת'} מהמתוכנן:</b></p><ul class="list">${o.slice(0, 8).map((x, i) => `<li><button class="row" data-act="trkoff" data-v="${i}"><i class="ki"><svg viewBox="0 0 24 24">${G.line}</svg></i><span><b>אחרי ${fmtKm(x.at / 1000)} ק"מ</b><small>${x.len < 1000 ? Math.round(x.len / 10) * 10 + " מ'" : fmtKm(x.len / 1000) + ' ק"מ'} בדרך אחרת, עד ${Math.round(x.far / 10) * 10} מ' מהקו</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : '<p class="sub">נסעתם לפי המסלול שתוכנן, בלי מעקפים.</p>') : ''}
      <div class="two"><button class="btn2" data-act="trailkeep">לשמור כמסלול שלי</button><button class="btn2" data-act="trailsend">לשלוח לחברים</button></div>`;
  }
  function trkRoute(tr) { const g = tr && trkOf(tr.id); if (!g) return null; const had = state.routes.find(x => x.id === 'rec' + tr.id); if (had) return had; const q = makeRoute('rec' + tr.id, (tr.name.split(':')[0] + ', כמו שנסענו ' + new Date(tr.t0).toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric' })).slice(0, 60), g), k = addMine(q, g, true); refreshData(); if (!k) toast('במכשיר אין מקום לשמור אותו.'); return q; }
  const drivesHere = r => { const L = r.cat === 'trail' ? [] : tripList().filter(t => t.rid === r.id && trkOf(t.id)).slice(0, 5); return L.length ? `<h3>נסעתם כאן</h3><ul class="list">${L.map(t => `<li><button class="row" data-act="tripgo" data-v="${esc(t.id)}"><i class="ki"><svg viewBox="0 0 24 24">${G.line}</svg></i><span><b>${new Date(t.t0).toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric', year: 'numeric' })}</b><small>${fmtKm(lenOf([trkOf(t.id)]) / 1000)} ק"מ, הדרך שנסעתם בפועל</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : ''; };

  const vehName = v => (ME_Q.veh.find(x => x[0] === v) || ['', ''])[1];
  function tripVeh(v) {                              // which vehicle drove it: one tap, kept with the drive; the same tap again takes it back
    const tr = state.trip; if (!tr || tr.sent || !vehName(v)) return; tr.veh = tr.veh === v ? '' : v; tripKeep(tr);
    const b = document.getElementById('vehBox'); if (b) { b.innerHTML = vehHTML(tr); const f = b.querySelector(`[data-tveh="${v}"]`); if (f) f.focus({ preventScroll: true }); }
  }
  function vehHTML(tr) {
    return `<h3>באיזה רכב נסעתם?</h3><div class="seg wrap" role="group" aria-label="באיזה רכב נסעתם?">${ME_Q.veh.map(o => `<button aria-pressed="${tr.veh === o[0]}" class="${tr.veh === o[0] ? 'on' : ''}" data-tveh="${o[0]}">${o[1]}</button>`).join('')}</div>
      <p class="sub" role="status" style="margin-top:6px">${tr.veh ? 'נשמר. ' + (tr.cov >= 0.9 && tr.mov ? 'במסך המסלול יופיע מעכשיו כמה זמן הוא לקח לכם ברכב הזה.' : 'זמן לפי רכב מופיע במסך המסלול אחרי נסיעה שעברה את כולו.') : 'נגיעה אחת, ותדעו בפעם הבאה כמה זמן המסלול לוקח לכם. נשאר בטלפון הזה.'}</p>${tr.sent ? '<p class="sub"><b>הזמן נשלח. תודה.</b></p>' : canShareTime(tr) ? `<button class="btn2" data-act="timesend">לשתף את הזמן עם כולם, בלי שם</button><p class="sub" style="margin-top:6px">נשלחים רק: המסלול, ${Math.round(tr.mov)} דקות בתנועה, סוג הרכב והחודש. מוצג לכולם כטווח, משלוש נסיעות ומעלה.</p>` : ''}`;
  }
  function ownTimes(r) {                             // whole drives of this route on this device, by vehicle: a range, not a promise
    const by = {}; for (const t of tripList()) if (t.rid === r.id && t.mov > 0 && t.cov >= 0.9) (by[t.veh] = by[t.veh] || []).push(t.mov / 60);
    return Object.keys(by).map(v => { const a = by[v].sort((x, y) => x - y), lo = durHM(a[0]), hi = durHM(a[a.length - 1]); return `<b>${lo === hi ? lo : 'בין ' + lo + ' ל-' + hi} שעות בתנועה${v ? ', ' + vehName(v) : ''}</b> (${plural(a.length, 'נסיעה אחת', 'נסיעות')})`; });
  }
  function tripText(tr) {
    const hs = (tr.her || []).map(id => HER && HER.by.get(id)).filter(Boolean);
    return `נסענו את "${tr.name}" עם מסעי: ${fmtKm(tr.km)} ק"מ, ${durHM((tr.mov || tr.min) / 60)} שעות${tr.mov ? ' בתנועה' : ''}${tr.veh ? ', ' + vehName(tr.veh) : ''}.${hs.length ? '\nבדרך עברנו ליד: ' + hs.map(h => h.h).join(', ') + '.' : ''}\n\nמסעי · ניווט השטח של עמותת ידיעת דרך ישראל\n${APP_URL}`;
  }
  function tripView(tr, from) {
    cur = () => tripView(tr, from); state.trip = tr; state.tripFrom = from;
    const hs = (tr.her || []).map(id => HER && HER.by.get(id)).filter(Boolean);
    const mine = state.pts.filter(x => x.rid === tr.rid && x.t >= tr.t0 && x.t <= tr.t0 + tr.min * 60000 + 120000);          // points dropped with one tap while the drive went on
    view.innerHTML = `<button class="back" data-act="${from === 'log' ? 'triplog' : 'home'}">› ${from === 'log' ? 'יומן המסע' : 'דף הבית'}</button><h2>סיכום הנסיעה</h2>${from === 'log' ? '' : `<div id="endVerse">${pv(PH && PH.end)}</div>`}
      <p class="sub">${esc(tr.name)} · ${new Date(+tr.t0).toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric', year: 'numeric' })}</p>
      <div class="stats"><div class="stat"><div class="num">${fmtKm(tr.km)}</div><span>ק"מ</span></div><div class="stat"><div class="num">${durHM((tr.mov || tr.min) / 60)}</div><span>${tr.mov ? 'שעות בתנועה' : 'שעות'}</span></div><div class="stat"><div class="num">${(tr.her || []).length}</div><span>מקומות מהמקרא</span></div></div>
      ${tr.mov && tr.min - tr.mov >= 2 ? `<p class="sub">עם העצירות: ${durHM(tr.min / 60)} שעות.</p>` : ''}${trkHTML(tr)}${camHTML(tr)}<div id="vehBox">${vehHTML(tr)}</div>
      ${hs.length ? `<h3>בדרך עברתם ליד</h3><ul class="list">${hs.map(h => `<li><button class="row" data-her="${esc(h.id)}">${kindIcon('her')}<span><b>${esc(h.h)}</b><small>${esc(h.r)}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : ''}
      ${mine.length ? `<h3>נקודות ששמרתם בנסיעה</h3><ul class="list">${mine.map(x => `<li><button class="row" data-pt="${esc(x.id)}">${kindIcon('mine')}<span><b>${esc(x.name || 'נקודה במסלול')}</b><small>${x.name ? esc((x.note || '').slice(0, 60)) : 'שם, הערה ותמונה מוסיפים עכשיו, בעצירה'}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : ''}
      ${from !== 'log' && (state.wasLive || thSaid() || who().includes('a')) ? '<button class="cta" data-act="backhome" style="margin-top:12px">להודיע בבית שסיימנו</button>' : ''}${(L => L.length ? `<h3>רציתם לראות</h3>${laterRows(L)}` : '')(later().filter(x => x.t >= tr.t0 && x.t <= tr.t0 + tr.min * 60000 + 120000))}${from !== 'log' ? '<div id="tripAsk"></div>' + tripNext(tr) : ''}${SRV && trkOf(tr.id) ? `<button class="btn2" data-act="ridefb" style="margin-top:12px">${tr.sh ? 'הנסיעה נשלחה לבדיקה' : 'משהו לא עבד בניווט? שליחת הנסיעה לבדיקה'}</button>` : ''}<button class="btn2" data-act="trippost" style="margin-top:12px">פוסט מוכן: תמונה עם המסלול</button>
      <div class="two" style="margin-top:12px"><button class="cta" data-act="tripshare">שיתוף הסיכום</button>${state.routes.some(r => r.id === tr.rid) ? `<button class="btn2" data-route="${esc(tr.rid)}">למסלול</button>` : '<button class="btn2" data-act="home">לדף הבית</button>'}</div>
      <p class="note">הסיכום נשמר במכשיר הזה, ב"יומן המסע" שבדף הבית.</p><button class="btn2 quiet" data-act="tripdel">מחיקת הנסיעה מהיומן</button>`;
    droveSet(trkOf(tr.id)); { const g = trkOf(tr.id); if (g && from === 'log') { if (state.sel !== tr.rid && state.routes.some(x => x.id === tr.rid)) setSel(tr.rid); const X = g.map(q => q[0]), Y = g.map(q => q[1]); map.fitBounds([[Math.min(...X), Math.min(...Y)], [Math.max(...X), Math.max(...Y)]], { padding: pad(), duration: 700, maxZoom: 15 }); } }
    snap('half'); view.scrollTop = 0; camPics(tr); if (from !== 'log') tripAsk(tr).catch(() => 0);
    if (!HER && (tr.her || []).length) ensureHer().then(() => { if (HER && state.trip === tr && view.querySelector('[data-act=tripshare]')) tripView(tr, from); });
  }
  // ---------- how it went, told to us (0.34). By itself: numbers without a place. The line of a drive: only by his own touch, without its first and last 300 metres
  function rideNum(n, tr) {
    paceEnd(n); if (!SRV || state.opts.count === false || tr.km < 1 || !n.q) return; const [pt, at] = paceSum(n, 't'), [pr, ar] = paceSum(n, 'r'), [pd, ad] = paceSum(n, 'd'), i = v => Math.max(0, Math.round(v || 0)), q = n.q, L = LS.arr('masei.rideq');
    LS.set('masei.rideq', L.concat([{ v: APP_V, os: IOS ? 'i' : /Android/i.test(navigator.userAgent) ? 'a' : 'c', k: (n.first || n.r).dest ? 'to' : 'tr', q: { km: Math.min(2000, i(tr.km)), min: Math.min(2880, i(tr.min)), off: i(q.off), re: i(q.re), wild: i(q.wild), gap: i(q.gap), told: i(q.told), miss: i(q.miss), bk: Math.min(100, i(q.bk)), end: n.fin ? 1 : 0, wl: Math.min(100, i(tr.cov * 100)), pt, at, pr, ar, pd, ad } }]).slice(-30)); rideFlush();
  }
  let rideBusy = false;
  async function rideFlush() {
    if (!SRV || rideBusy || REST.on || navigator.onLine === false) return; rideBusy = true;
    try { for (const key of ['masei.rideq', 'masei.ridew']) for (let k = 0, x; k < 40 && (x = LS.arr(key)[0]); k++) { try { await srvCall('/ride', x); } catch (e) { if (!(e.code >= 400 && e.code < 500 && e.code !== 429 && e.code !== 408)) return; } LS.set(key, LS.arr(key).slice(1)); } } finally { rideBusy = false; }
  }
  function rideQ(b) { LS.set('masei.ridew', LS.arr('masei.ridew').filter(x => x.id !== b.id).concat([b]).slice(-12)); return rideFlush(); }
  const RW = [['turn', 'פנייה שלא נאמרה'], ['late', 'נאמר מאוחר או לא ברור'], ['way', 'דרך לא נכונה'], ['back', 'יצאתי מהמסלול, ולא עזרה לחזור'], ['map', 'נסעתי בדרך שלא במפה'], ['other', 'משהו אחר']]; let RFB = {};
  async function ridePack(tr, o) {
    let g = trkOf(tr.id); if (!g) return null; let a = 0, z = g.length - 1, m = 0; while (a < z && m < 300) m += hav(g[a], g[++a]); m = 0; while (z > a && m < 300) m += hav(g[z], g[--z]); g = g.slice(a, z + 1); if (g.length < 3) return null;
    const near = p => Math.min(hav(p, g[0]), hav(p, g[g.length - 1])); let l = null; for (const tol of [10, 15, 20, 30, 45, 60]) { const th = thinLine(g, tol); if (th.length > LINE_MAX) continue; l = linkPack('נסיעה לבדיקה', th.map(q => [q[0], q[1]]), '0'.repeat(th.length - 1), 0, tol); if (l) break; } if (!l) return null;
    const A = trkOf(tr.id), h0 = A[0], h1 = A[A.length - 1], sh = tr.sh || { id: hex(5), tok: hex(16) };
    return { id: sh.id, tok: sh.tok, l: 'r=' + l, ev: (tr.ev || []).filter(e => /^(off|re|wild|gap|miss)$/.test(e[0]) && hav([e[1], e[2]], h0) > 300 && hav([e[1], e[2]], h1) > 300).map(e => [e[0], [e[1], e[2]]]), why: o.why || '', x: o.x || '', v: APP_V, ...(o.me ? { me: 1 } : {}) };
  }
  function rideRead() { const e = $('#rfX'); if (e) RFB.x = e.value.trim().slice(0, 300); }
  function rideFb(again) {
    const tr = state.trip; if (!tr) return home(); if (!again) RFB = { why: '', x: '', me: regOk() }; cur = () => rideFb(true); const y = view.scrollTop;
    view.innerHTML = `<button class="back" data-act="rideback">› חזרה לסיכום</button><h2>שליחת הנסיעה לבדיקה</h2>${tr.sh ? '<p><b>הנסיעה הזאת נשלחה. תודה.</b> היא נמחקת אצלנו לבד אחרי 90 יום.</p><button class="btn2 danger" data-act="ridedel">למחוק אותה עכשיו מהשרת</button><h3>להוסיף או לתקן</h3>' : '<p class="sub">כך אנחנו רואים איפה הניווט טעה, ומתקנים.</p>'}
      <h3>מה קרה?</h3><div class="seg wrap" role="group" aria-label="מה קרה?">${RW.map(([k, t]) => `<button aria-pressed="${RFB.why === k}" class="${RFB.why === k ? 'on' : ''}" data-act="ridewhy" data-v="${k}">${t}</button>`).join('')}</div>
      <label class="lbl" for="rfX">כמה מילים, לא חובה</label><textarea class="field" id="rfX" rows="2" maxlength="300" placeholder="למשל: אחרי הגשר היה צריך לפנות ימינה">${esc(RFB.x || '')}</textarea>
      ${regOk() ? `<button class="sw" role="checkbox" aria-checked="${!!RFB.me}" data-act="rideme"><span><b>לצרף את השם שלי</b><small>כדי שנדע ממי זה. כבוי: נשלח בלי שם</small></span><i></i></button>` : ''}
      <button class="cta" data-act="ridesend">שליחה</button><p class="note"><b>מה נשלח:</b> הקו שנסעתם בו בלי 300 המטרים הראשונים והאחרונים, המקומות שבהם ירדתם מהמסלול או שהמסלול חושב מחדש, ומה שכתבתם. בלי שעה ובלי מספר טלפון. רק מנהל המערכת רואה את זה, ואחרי 90 יום זה נמחק.</p>
      <button class="sw" role="switch" aria-checked="${state.opts.rideShare === true}" data-opt="rideShare"><span><b>לשלוח לבדיקה כל נסיעה, לבד</b><small>לצוות ולמי שרוצה לעזור. אפשר לכבות כאן בכל רגע</small></span><i></i></button>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = again ? y : 0;
  }
  async function rideSend(b) { rideRead(); const tr = state.trip; b.disabled = true; const q = await ridePack(tr, RFB); if (!q) { b.disabled = false; return toast('הנסיעה קצרה או מפותלת מדי לשליחה.', 3600); } tr.sh = { id: q.id, tok: q.tok }; tripKeep(tr); await rideQ(q); toast(LS.arr('masei.ridew').some(x => x.id === q.id) ? 'נשמר. יישלח לבד כשתהיה קליטה.' : 'נשלח. תודה.', 3600); tripView(tr, state.tripFrom); }
  async function rideDel() { const tr = state.trip; if (!tr || !tr.sh) return; LS.set('masei.ridew', LS.arr('masei.ridew').filter(x => x.id !== tr.sh.id)); try { await srvCall('/ride', { id: tr.sh.id, tok: tr.sh.tok, del: 1 }); } catch (e) { return toast('אין קליטה עכשיו. מנסים שוב מאוחר יותר.', 3600); } delete tr.sh; tripKeep(tr); toast('נמחק מהשרת.', 2600); rideFb(true); }
  // what a drive that ended leads to: telling the next driver, and the nonprofit's own trips and rescuers
  function tripNext(tr) { const r = state.routes.find(x => x.id === tr.rid), S = r && passSubj({ r }); return `<h3>ומה הלאה?</h3><ul class="list">${S && SRV ? know2('passtrip', 'לספר למי שיבוא אחריכם', 'באיזה רכב עברתם ומה היה בדרך. ארבע לחיצות') : ''}${SRV ? know2('mis', 'מה עוד חסר במפה', 'מקומות באזור שעוד אין להם תמונה') : ''}${know2('goboard', 'לנסוע איתנו', 'הטיולים של העמותה ב-2027')}${SRV ? know2('rescues', 'להצטרף למחלצים', 'יש לכם 4X4 וזמן לעזור? ככה זה נראה') : ''}${reviewRow()}</ul>`; }
  const know2 = (a, t, x) => `<li><button class="row" data-act="${a}"><span><b>${t}</b><small>${x}</small></span><span class="chev">‹</span></button></li>`;
  function tripLogView() {
    cur = tripLogView; const ts = tripList();
    view.innerHTML = backTo() + `<h2>יומן המסע</h2><p class="sub">הנסיעות שלכם עם מסעי. שמורות במכשיר הזה בלבד.</p>${paceHTML()}
      ${ts.length ? `<ul class="list">${ts.map(t => `<li><button class="row" data-act="tripopen" data-id="${esc(t.id)}"><span class="dot"></span><span><b>${esc(t.name)}</b><small>${new Date(+t.t0).toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric', year: 'numeric' })} · ${fmtKm(t.km)} ק"מ${(t.her || []).length ? ' · ' + plural(t.her.length, 'מקום אחד מהמקרא', 'מקומות מהמקרא') : ''}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>` : '<p class="note">עוד אין נסיעות ביומן. נסיעה עם ניווט לאורך מסלול נרשמת כאן כשהיא מסתיימת.</p>'}`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function tripShare() {
    const tr = state.trip; if (!tr) return; const text = tripText(tr);
    if (navigator.share && !FRAMED) return navigator.share({ title: 'מסעי: ' + tr.name, text }).catch(() => { /* closed without sharing */ });
    window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
  }
  function herView() {
    cur = herView;
    const head = backTo() + '<h2>מקומות מהמקרא</h2>';
    if (!HER) { view.innerHTML = head + '<p class="sub">טוען…</p>'; snap(wide() ? 'half' : 'full'); return ensureHer().then(() => { if (cur === herView) (HER ? herView() : (view.innerHTML = head + '<p class="note">רשימת המקומות לא נטענה.</p>')); }); }
    const all = HER.list.filter(herShown), nq = all.filter(h => h.c === 0).length;
    const c = map.getCenter().toArray(), list = all.map(h => [h, hav(c, h.p) / 1000]).sort((a, b) => a[1] - b[1]).slice(0, 40);
    view.innerHTML = head + `<p class="sub">${all.length} מקומות שנזכרים במקרא מסומנים על המפה. ${nq ? `ב-${nq} מהם הזיהוי לא ודאי, והם מסומנים בסימן שאלה. ` : ''}הקרובים למרכז המפה מופיעים כאן ראשונים.</p>
      <ul class="list"><li><button class="row around" data-act="around">${kindIcon('her')}<span><b>מה סביבנו</b><small>מה שקרוב אליכם עכשיו, עם המרחק והכיוון</small></span><span class="chev">‹</span></button></li></ul>
      ${state.opts.her === false ? '<p class="note"><b>השכבה כבויה עכשיו במפה.</b> מדליקים אותה ב"הגדרות מפה".</p>' : ''}
      <ul class="list">${list.map(([h, d]) => herRow(h, fmtD(d) + ' ממרכז המפה')).join('')}</ul>
      <p class="note">מקום שהזיהוי שלו חלש מאוד לא מוצג בכלל. ${HER_SRC}</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function herAlong(r) {                             // the places a route passes, in the order it meets them: [place, metres along the route, metres from it]
    if (!HER || !r || r.flat.length < 2) return [];
    const [[bw, bs], [be, bn]] = r.bbox, pad = 0.09, out = [];
    for (const h of HER.list) {
      if (!herShown(h) || h.p[0] < bw - pad || h.p[0] > be + pad || h.p[1] < bs - pad || h.p[1] > bn + pad) continue;
      const pr = project(r, h.p); if (pr.d <= (h.t === 'r' ? 8000 : 2500)) out.push([h, pr.s, pr.d]);
    }
    return out.sort((a, b) => a[1] - b[1]);
  }
  function herAlongHTML(r) {
    const out = herAlong(r); if (!out.length) return '';
    return `<h3>מקומות מהמקרא לאורך המסלול</h3><ul class="list">${out.slice(0, 10).map(([h, , d]) => herRow(h, d < 150 ? 'על המסלול' : fmtD(d / 1000) + ' מהמסלול')).join('')}</ul>${out.length > 10 ? `<p class="sub">ועוד ${out.length - 10} לאורך המסלול. כולם מסומנים על המפה.</p>` : ''}`;
  }
  // ---------- "what is around us": for whoever sits beside the driver, on their own phone ----------
  const SIDES = ['צפונה', 'צפון-מזרחה', 'מזרחה', 'דרום-מזרחה', 'דרומה', 'דרום-מערבה', 'מערבה', 'צפון-מערבה'];
  const sideOf = (from, to) => {                     // while moving: ahead, right, left or behind; standing: the side of the compass
    const b = bearing(from, to);
    if (state.hdg != null && Date.now() - state.fixT < 20000) { const r = ((b - state.hdg) % 360 + 360) % 360; return r < 35 || r > 325 ? 'לפנינו' : r < 145 ? 'מימין' : r <= 215 ? 'מאחורינו' : 'משמאל'; }
    return SIDES[Math.round(((b % 360 + 360) % 360) / 45) % 8];
  };
  let aroundAt = null;
  function aroundView() {
    cur = aroundView;
    const head = backTo() + '<h2>מה סביבנו</h2>' + voBtn('kids');
    if (!HER || !IDX) { view.innerHTML = head + '<p class="sub">טוען…</p>'; snap(wide() ? 'half' : 'full'); return Promise.all([ensureHer(), ensureIdx()]).then(() => { if (cur === aroundView) (HER && IDX ? aroundView() : (view.innerHTML = head + '<p class="note">הרשימה לא נטענה. בודקים את הקליטה, ומנסים שוב.</p>')); }); }
    const mine = inMap(state.pos) && Date.now() - state.fixT < 180000, c = mine ? state.pos : map.getCenter().toArray();
    aroundAt = [c[0], c[1], mine ? 1 : 0];
    const where = (p, d) => `${fmtD(d)} ${sideOf(c, p)}`;
    const her = state.opts.her === false ? [] : HER.list.filter(herShown).map(h => [h, hav(c, h.p) / 1000]).filter(x => x[1] <= (x[0].t === 'r' ? 40 : 25)).sort((a, b) => a[1] - b[1]).slice(0, 6);
    nearList = [];
    const groups = [['מים', ['spring', 'well', 'water', 'waterfall']], ['תצפיות ופסגות', ['view', 'peak']], ['עתיקות ומערות', ['ruins', 'fort', 'cave', 'tomb']], ['חניוני לילה', ['camp']]].map(([title, kinds]) => {
      const rows = nearest(kinds, c, 3).filter(b => b.d <= 15).map(b => { nearList.push(b); return `<li><button class="row" data-near="${nearList.length - 1}">${kindIcon(b.kind)}<span><b>${esc(dn(b.name, b.kind))}</b><small>${KHE[b.kind]} · ${where(b.p, b.d)}</small></span><span class="chev">‹</span></button></li>`; }).join('');
      return rows ? `<h3>${title}</h3><ul class="list big">${rows}</ul>` : '';
    }).join('');
    view.innerHTML = head + `<p class="sub">${mine ? (state.hdg != null ? 'לפי המיקום שלכם וכיוון הנסיעה. הרשימה מתעדכנת תוך כדי נסיעה.' : 'לפי המיקום שלכם עכשיו. בנסיעה הכיוון יוצג כ"מימין" ו"משמאל".') : 'לפי מרכז המפה, כי המיקום של הטלפון עוד לא ידוע.'}</p>
      ${mine ? '' : '<button class="cta" data-act="aroundme">לפי המיקום שלי</button>'}
      ${her.length ? `<h3>מקומות מהמקרא</h3><ul class="list big">${her.map(([h, d]) => herRow(h, where(h.p, d))).join('')}</ul>` : ''}
      ${groups}
      ${her.length || groups ? '' : '<p class="note">לא מצאתי כאן מקומות קרובים. מזיזים את המפה, או מנסים שוב בהמשך הדרך.</p>'}
      <p class="note">המרחק בקו אווירי. המקומות מוצגים לידיעה בלבד, ולא כהמלצה להגיע אליהם. מי שנוהג לא מסתכל במסך: הרשימה הזאת למי שיושב לידו.</p>`;
    snap(wide() ? 'half' : 'full');
  }
  // In a drive a place from the Bible opens only for someone who says he is not driving; once in a drive is enough.
  function passAsk(id) {
    const h = HER && HER.by.get(id); if (!h || !state.nav) return;
    { const c = crewNow(); if (c && (c.me.role === 'n' || c.me.role === 'p')) state.nav.pass = 1; }      // the phone of the trip's navigator or passenger
    if (state.nav.pass) return openHer(id, true, 'navbar');
    cur = () => passAsk(id);
    view.innerHTML = `<p class="herk">${kindIcon('her')}<span>מקום מהמקרא</span></p><h2 class="hername">${esc(h.h)}</h2>
      <p class="lead2">הכרטיס הזה למי שיושב ליד הנהג. מי שנוהג, נוהג.</p>
      <div class="two"><button class="cta" data-act="passyes" data-id="${esc(id)}">אני לא נוהג, להציג</button><button class="btn2" data-act="navbar">חזרה לנסיעה</button></div>`;
    snap('half');
  }
  // A quiet line on the drive board when a place from the Bible is near the road ahead: nothing to tap, and no sound.
  function navHer(n) {
    const el = $('#navHer'); if (!el) return;
    if (!HER || state.opts.her === false || state.opts.herDrive === false) { el.hidden = true; return; }
    if (!n.her) n.her = herAlong(n.r).filter(x => x[0].t !== 'r' && x[0].c > 0);
    let best = null;
    for (const x of n.her) { const ds = x[1] - n.s; if (ds > -400 && ds < 3000 && (!best || Math.abs(ds) < Math.abs(best[1] - n.s))) best = x; }
    if (!best) { el.hidden = true; return; }
    const ds = best[1] - n.s, html = kindIcon('her') + '<span>' + (ds < 300 ? 'עוברים ליד ' : 'בעוד ' + fmtD(ds / 1000) + ', ליד הדרך: ') + '<b>' + esc(best[0].h) + '</b></span>';
    if (el.dataset.h !== html) { el.innerHTML = html; el.dataset.h = html; }
    el.hidden = false;
    if (n.gps && ds < 300 && ds > -250) { n.told = n.told || new Set(); if (!n.told.has(best[0].id)) { n.told.add(best[0].id); herAloud(best[0]); } }      // once for each place in a drive
  }

  // A name inside a link stays readable: Hebrew letters as they are, a space as "_", and only the odd characters encoded.
  const linkName = n => String(n).slice(0, 60).trim().replace(/_/g, ' ').replace(/ +/g, '_').replace(/[^\u05D0-\u05EAA-Za-z0-9_\-]/g, c => encodeURIComponent(c));
  async function sharePlace() { srvCount('share');                      // the phone's own share sheet where there is one, WhatsApp otherwise
    const pl = state.place, sh = pl && pl.share; if (!sh) return;
    const x = pl.sid && state.pts.find(q => q.id === pl.sid), text = x && x.note ? sh.text.replace('\n\nפותחים במסעי', '\n' + x.note + '\n\nפותחים במסעי') : sh.text;
    if (navigator.share && !FRAMED) { const files = await ptShareFiles(pl); return navigator.share(files ? { title: sh.title, text, files } : { title: sh.title, text }).catch(() => {}); }
    window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
  }
  // ---------- a link that carries a route ----------
  // A planned route: only the taps travel in the link, with a mark on every leg that followed roads, the length, and the name.
  // The phone that opens it finds the roads again in its own copy of the road network.
  // A recording or an imported file: a thinned line travels, and the link says how far (in metres) it may stray from the recording. A mark on a leg is a hole in the recording.
  // All of it sits after the # sign, so it is never sent to the server.
  const LINK_MAX = 150, LINE_MAX = 300, LINE_TOL = [8, 10, 12, 15, 20], LINK_CHARS = 2600;      // taps in one link; points of a thinned line; the steps of thinning, in metres; the longest link body
  // Douglas-Peucker on one unbroken part: every point of the recording stays within tol metres of the thinned line
  function thinLine(part, tol) {
    const n = part.length; if (n < 3) return part.slice();
    const kx = Math.cos(part[0][1] * Math.PI / 180) * 111320, P = part.map(q => [q[0] * kx, q[1] * 110540]), keep = new Uint8Array(n), st = [[0, n - 1]]; keep[0] = keep[n - 1] = 1;
    while (st.length) {
      const [a, b] = st.pop(), ax = P[a][0], ay = P[a][1], dx = P[b][0] - ax, dy = P[b][1] - ay, L = dx * dx + dy * dy; let mx = -1, mi = -1;
      for (let i = a + 1; i < b; i++) { const px = P[i][0] - ax, py = P[i][1] - ay, f = L ? Math.max(0, Math.min(1, (px * dx + py * dy) / L)) : 0, d = Math.hypot(px - f * dx, py - f * dy); if (d > mx) { mx = d; mi = i; } }
      if (mx > tol) { keep[mi] = 1; st.push([a, mi], [mi, b]); }
    }
    return part.filter((q, i) => keep[i]);
  }
  function linkLine(r) {                             // the thinned line of a recording or a file: the finest step that fits a link, or null when none does
    if (r._ln !== undefined) return r._ln;
    let res = null;
    for (const tol of LINE_TOL) {
      const wp = []; let lg = '';
      r.parts.forEach((part, k) => { const th = thinLine(part, tol - 1.5); if (k) lg += '1'; lg += '0'.repeat(th.length - 1); for (const q of th) wp.push([q[0], q[1]]); });      // 1.5 m kept for the rounding of the points in the link
      if (wp.length >= 2 && wp.length <= LINE_MAX && linkPack(r.name, wp, lg, r.km * 1000, tol)) { res = { wp, lg, tol }; break; }
    }
    return (r._ln = res);
  }
  function linkPack(name, wp, lg, m, tol) {
    tol = tol > 0 ? Math.min(60, Math.round(tol)) : 0;
    if (!Array.isArray(wp) || wp.length < 2 || wp.length > (tol ? LINE_MAX : LINK_MAX)) return null;
    const out = [1], put = v => { v = Math.max(0, Math.round(v)); while (v > 127) { out.push(v % 128 + 128); v = Math.floor(v / 128); } out.push(v); }, zz = v => put(v < 0 ? -2 * v - 1 : 2 * v);
    put(tol); put(wp.length); put(tol ? 0 : Math.min(m || 0, 5e6));        // a thinned line carries no length: the phone that opens it measures the line that came
    for (let i = 0; i < wp.length - 1; i += 8) { let b = 0; for (let k = 0; k < 8 && i + k < wp.length - 1; k++) if (lg[i + k] === '1') b += 1 << k; out.push(b); }
    let px = 0, py = 0; for (const q of wp) { const x = Math.round(q[0] * 1e5), y = Math.round(q[1] * 1e5); zz(x - px); zz(y - py); px = x; py = y; }
    const nb = Array.from(new TextEncoder().encode(String(name || '').slice(0, 60))).slice(0, 240); put(nb.length); for (const b of nb) out.push(b);
    let s = ''; for (const b of out) s += String.fromCharCode(b);
    const res = btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    return res.length > LINK_CHARS ? null : res;
  }
  function linkUnpack(s) {
    try {
      if (typeof s !== 'string' || s.length < 8 || s.length > LINK_CHARS || /[^A-Za-z0-9_-]/.test(s)) return null;
      const bin = atob(s.replace(/-/g, '+').replace(/_/g, '/')), B = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) B[i] = bin.charCodeAt(i);
      let o = 0; const get = () => { let v = 0, mul = 1; for (let k = 0; k < 6; k++) { if (o >= B.length) throw 0; const b = B[o++]; v += (b & 127) * mul; if (b < 128) return v; mul *= 128; } throw 0; }, zz = () => { const v = get(); return v % 2 ? -(v + 1) / 2 : v / 2; };
      if (B[o++] !== 1) return null;
      const tol = get(); if (tol > 60) return null;
      const n = get(); if (n < 2 || n > (tol ? LINE_MAX : LINK_MAX)) return null;
      const m = get(); let lg = '';
      for (let i = 0; i < n - 1; i += 8) { if (o >= B.length) return null; const b = B[o++]; for (let k = 0; k < 8 && i + k < n - 1; k++) lg += b >> k & 1; }
      const wp = []; let px = 0, py = 0;
      for (let i = 0; i < n; i++) { px += zz(); py += zz(); const lon = px / 1e5, lat = py / 1e5; if (!(lat > 29 && lat < 33.6 && lon > 34 && lon < 36)) return null; wp.push([lon, lat]); }
      const nl = get(); if (nl > 240 || o + nl !== B.length) return null;
      const name = new TextDecoder('utf-8', { fatal: false }).decode(B.subarray(o, o + nl)).replace(/[\u0000-\u001f\u007f<>\ufffd]/g, '').trim().slice(0, 60);
      return { name: name || 'מסלול מקישור', wp, lg, m, tol };
    } catch (e) { return null; }
  }
  const linkId = s => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return 'lnk' + h.toString(16) + s.length.toString(16); };
  function routeLinkText(r) {
    let url = null;
    if (r.cat && !r.it.pts) url = APP_URL + '#ln=' + r.id + (r.rev ? '&d=1' : '&d=0');      // a road of the map: its number in the list, and the direction
    else if (!r.mine && !r.cat) url = APP_URL + '#t=' + r.id;                      // a route of the nonprofit: its name is enough
    else if (r.mine || r.cat) { const ln = r.wp ? { wp: r.wp, lg: r.lg || '', tol: r.simp || 0 } : linkLine(r), s = ln && linkPack(r.name, ln.wp, ln.lg, r.km * 1000, ln.tol); if (s) url = APP_URL + '#r=' + s; }
    if (!url) return null;
    return `מסלול במסעי: "${r.name}", ${fmtKm(r.km)} ק"מ.${r.cat ? '\nדרך מהמפה הפתוחה: לא נבדקה, והאחריות על מי שנוסע.' : r.mine ? '\nמסלול של משתמש: לא נבדק, והאחריות על מי שנוסע.' : ''}\n\nפותחים במסעי:\n${url}\n\nמסעי · ניווט השטח של עמותת ידיעת דרך ישראל`;
  }
  function routeShareLink() {
    const r = state.routes.find(x => x.id === state.sel); if (!r) return;
    const text = routeLinkText(r);
    if (!text) return toast(r.wp && !r.simp && r.wp.length > LINK_MAX ? `במסלול ${r.wp.length} נקודות, וקישור נושא עד ${LINK_MAX}. אפשר לשתף אותו כקובץ GPX.` : r.mine && !r.wp ? 'המסלול ארוך ומפותל מדי לקישור אחד. אפשר לשתף אותו כקובץ GPX.' : 'למסלול הזה אין קישור. אפשר לשתף אותו כקובץ GPX.', 5600);
    if (navigator.share && !FRAMED) return navigator.share({ title: 'מסעי: ' + r.name, text }).catch(() => { /* closed without sharing */ });
    window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
  }
  let linkBusy = false;
  async function openRouteLink(s) {
    if (linkBusy || state.nav || state.rec || state.plan) return;
    const d = linkUnpack(s); if (!d) return toast('הקישור למסלול לא נקרא. אפשר לבקש ממי ששלח אותו לשלוח שוב.', 5200);
    const id = linkId(s), have = state.routes.find(x => x.id === id);
    if (have) { if (state.sel === have.id && document.getElementById('statBox')) return; return openRoute(have.id); }   // the same link noticed twice: the route that is already on the screen is left as it is
    linkBusy = true;
    try {
      if (!d.tol && d.lg.includes('1')) {             // legs along roads: the road network of the regions the route crosses is needed, once
        const lats = d.wp.map(q => q[1]), miss = SNAP_OK ? ROUTER.need(Math.min(...lats), Math.max(...lats)).filter(i => !ROUTER.has(i)) : null;
        if (miss && miss.length) toast('פותחים את המסלול מהקישור…', 4000);
        const got = miss ? await Promise.all(miss.map(graphBand)) : [false];
        if (got.some(x => !x)) return toast('כדי לפתוח את המסלול מהקישור צריך קליטה פעם אחת, או את מפת האזור שמורה בטלפון. כשיש קליטה, פותחים שוב את הקישור.', 8000);
      }
      if (state.nav || state.rec || state.plan || state.routes.some(x => x.id === id)) return;
      if (d.tol) {                                    // a thinned recording: drawn as it came, with its holes; no road network is needed
        const [r, dense] = routeFromLine(id, d.name, d.wp, d.lg, d.tol); r.linked = true; const kept = addMine(r, dense, false); openRoute(r.id);
        return toast(`המסלול מהקישור ${kept ? 'נשמר במכשיר' : 'נפתח'}. הוא של מי ששלח אותו: לא נבדק, והאחריות על מי שנוסע.`, 8000);
      }
      const legs = []; let lost = 0;
      for (let i = 1; i < d.wp.length; i++) {
        const a = d.wp[i - 1], b = d.wp[i]; let leg = null;
        if (d.lg[i - 1] === '1') { const sa = ROUTER.snap(a, 40), sb = ROUTER.snap(b, 40), r = sa && sb ? ROUTER.route(sa, sb) : null; if (r) leg = { pts: r.pts, m: r.m, road: true, fk: r.forks, jn: r.outs }; else lost++; }
        legs.push(leg || { pts: [a, b], m: hav(a, b), road: false });
      }
      const [r, dense] = routeFromLegs(id, d.name, d.wp, legs); r.linked = true;
      const kept = addMine(r, dense, false); openRoute(r.id);
      const tot = legs.reduce((a, l) => a + l.m, 0), off = lost || (d.m > 0 && Math.abs(tot - d.m) > Math.max(150, d.m * 0.03));
      toast(off ? `המסלול חושב לפי המפה שבטלפון הזה, ויצא שונה ממה שנשלח: ${fmtKm(tot / 1000)} ק"מ במקום ${fmtKm(d.m / 1000)}. כדאי לוודא מול מי ששלח.` : `המסלול מהקישור ${kept ? 'נשמר במכשיר' : 'נפתח'}. הוא של מי ששלח אותו: לא נבדק, והאחריות על מי שנוסע.`, 8000);
    } finally { linkBusy = false; }
  }
  // A link to a point (#p=lat,lon&n=name) opens its card. The point sits after the # sign, so it is never sent to the server.
  function openLink(text) {
    const H = typeof text === 'string' ? text : location.hash || '';
    if (/^#sos(?:&|$)/.test(H) && ($('#first') || {}).hidden) { if (document.body.classList.contains('rest')) { REST.emg = true; $('#rest').hidden = true; restView(); } else if (!state.nav && !state.rec) rescueView(); return true; }      // asked for on the car's screen, answered on the phone
    if (document.body.classList.contains('rest')) return false;          // on Shabbat and festivals a link waits, like the rest of the app
    if ($('#first') && !$('#first').hidden) return false;                // a first visit: the link opens after the terms are agreed to, not behind them
    const du = /^#duel(?:=(\d{4}))?(?:&|$)/.exec(H); if (du) { if (!state.nav && !state.rec) { if (du[1]) duelOpen(du[1]); else duelView(); } return true; }
    if (/^#(?:.*&)?(?:id_token|error)=/.test(H) && /[#&]state=/.test(H)) { if (state.nav || state.rec) return false; gBack(H); return true; }
    if (/^#(?:rescues|news|back)(?:&|$)/.test(H)) { history.replaceState(null, '', location.pathname); if (!state.nav && !state.rec) { srvPull(true); /^#r/.test(H) ? rescuesView('') : /^#n/.test(H) ? newsView() : home(); } return true; }      // from a notice on the phone
    const jl = /^#job=(\d{1,6})\.([0-9a-f]{32})(?:&p=([\d.]+,[\d.]+))?(?:&t=(\+?\d{9,13}))?(?:&|$)/.exec(H); if (jl) { try { history.replaceState(history.state, '', location.pathname + location.search); hashWas = ''; } catch (e) { /* the address stays */ } if (!state.nav && !state.rec) jobLand(+jl[1], jl[2], jl[3], jl[4]); return true; }
    const cl = /^#call=(\d{1,6})(?:\.([0-9a-f]{32}))?(?:&|$)/.exec(H); if (cl) { try { history.replaceState(history.state, '', location.pathname + location.search); hashWas = ''; } catch (e) { /* the address stays */ } if (!state.nav && !state.rec) tkLand(+cl[1], cl[2]); return true; }
    if (/^#near(?:&|$)/.test(H)) { if (!state.nav && !state.rec) nearView(); return true; }
    if (/^#reg(?:&|$)/.test(H)) { if (!state.nav && !state.rec) regOpen(home); return true; }                             // the one door for registration: the nonprofit's site and the game send here
    if (/^#(?:routes|climbs)(?:&|$)/.test(H)) { if (!state.nav && !state.rec) { if (/^#c/.test(H)) climbsView(); else { state.rtTab = /[&]t=tour/.test(H) ? 'tour' : 'all'; routesView(); } } return true; }
    const rg = /[#&]acc=([0-9a-f]{12})\.([0-9a-f]{32})(?:&|$)/.exec(H);
    if (rg) { if (typeof text !== 'string') { try { history.replaceState(history.state, '', location.pathname + location.search); hashWas = location.hash; } catch (e) { /* the address stays */ } } regEnter(rg[1], rg[2]); return true; }
    const cm = /[#&]trip=([0-9a-f]{12})(?:&k=([0-9a-f]{32}))?(?:&|$)/.exec(H);
    if (cm) { if (cm[2] && typeof text !== 'string') { try { history.replaceState(history.state, '', location.pathname + location.search + '#trip=' + cm[1]); hashWas = location.hash; } catch (e) { /* the address stays */ } } crewOpen(cm[1], cm[2]); return true; }      // the organizer's key does not stay in the address bar
    const gl = /^#g=([0-9a-f]{12})\.([0-9a-f]{8})(?:&|$)/.exec(H); if (gl) { if (!state.nav && !state.rec && !state.plan) grpLand(gl[1], gl[2]); return true; }
    const gm = /[#&]go=([0-9a-f]{10})(?:&|$)/.exec(H); if (gm) { goOpen(gm[1]); return true; }
    if (/^#trips(?:&|$)/.test(H)) { if (!state.nav && !state.rec && !state.plan) goBoard(); return true; }
    if (/^#start(?:&|$)/.test(H)) { if (!state.nav && !state.rec && !state.plan) howView(); return true; }
    const rm = /[#&]r=([A-Za-z0-9_-]{8,2600})(?:&|$)/.exec(H);
    if (rm) { openRouteLink(rm[1]); return true; }
    const tm = /[#&]t=([\w.:-]{1,64})(?:&|$)/.exec(H);
    if (tm) { const r = state.routes.find(x => x.id === tm[1] && !x.mine && !x.cat); if (r && !state.nav && !state.rec && !state.plan) openRoute(r.id); return !!r; }
    const lm = /[#&]ln=((?:ln|osm|to)-[\w-]{1,40})(?:&d=([01]))?(?:&|$)/.exec(H);
    if (lm) { ensureCat().then(() => { if (state.nav || state.rec || state.plan) return; if (!catOpen(lm[1], lm[2] == null ? undefined : lm[2] === '1')) toast('הדרך שבקישור לא נמצאה במפה הזאת. כשיש קליטה, פותחים שוב.', 5200); }); return true; }
    const qm = /^#q=([^&]{1,900})(?:&|$)/.exec(H);                       // words that another app handed over ("open with", "share"): they are searched for
    if (qm) { let w = ''; try { w = decodeURIComponent(qm[1]).replace(/[\u0000-\u001f<>]/g, ' ').trim().slice(0, 120); } catch (e) { /* broken words are dropped */ } if (!w || state.nav || state.rec || state.plan) return !!w; ensureIdx().then(() => { document.body.classList.add('searching'); qEl.value = w; runSearch(); }); return true; }
    const hm = /[#&]h=(h[0-9a-f]{4,12})(?:&|$)/.exec(H);
    if (hm) { ensureHer().then(() => { if (HER && HER.by.get(hm[1]) && !state.nav && !state.plan) openHer(hm[1], false, 'home'); }); return true; }
    const m = /[#&]p=(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)/.exec(H); if (!m) return false;
    const lat = +m[1], lon = +m[2]; if (!(lat > 29 && lat < 33.6 && lon > 34 && lon < 36)) return false;
    let name = ''; try { const n = /[#&]n=([^&]*)/.exec(H); if (n) name = decodeURIComponent(n[1]).replace(/_/g, ' ').replace(/[\u0000-\u001f<>]/g, '').trim().slice(0, 60); } catch (e) { /* a broken name is dropped */ }
    const pl = { name, kind: /^(מעלה|ציר) /.test(name) ? 'track' : 'point', p: [lon, lat], from: 'home', inv: 1 }; openPlace(pl); invStart(pl); if (!LN) ensureLn().then(passDraw); return true;      // a climb opens with who drove it, and in which car
  }
  let hashDone = '';                                 // a link that was already opened is not opened again when the map finishes loading
  window.addEventListener('hashchange', () => { hashWas = hashDone = location.hash; openLink(); hashDone = location.hash; });

  // ---------- everything the user has done so far, for the beginner's guide ----------
  const didAll = () => LS.obj('masei.did');
  function did(k) { const d = didAll(); if (!d[k]) { d[k] = 1; LS.set('masei.did', d); } }
  function startSteps() {
    const d = didAll(), packs = !FRAMED && Object.keys(state.packs || {}).some(k => k !== 'base' && state.packs[k]);
    return [
      { k: 'map', t: 'מכירים את המפה', s: 'מה כל קו וצבע אומרים, ואיך קובעים מה רואים. דרך כתומה או אדומה היא דרך שהמפה מדרגת כקשה.', act: 'legend', done: !!d.map },
      { k: 'me', t: 'מגדירים מה מתאים לי', s: 'ניסיון, רכב וכמה זמן יש. מסעי תסנן לפיהם את המסלולים.', act: 'me', done: !!state.me },
      { k: 'route', t: 'בוחרים מסלול ראשון', s: 'למתחילים: מסלול קצר, בדירוג נמוך, קרוב לבית. פותחים אותו וקוראים מה יש בדרך.', act: 'routes', done: !!d.route },
    ].concat(FRAMED ? [] : [{ k: 'pack', t: 'מורידים את מפת האזור', s: 'בבית, עם Wi-⁠Fi. בשטח אין קליטה, והמפה חייבת להיות בטלפון.', act: 'offline', done: packs }]).concat([
      { k: 'guide', t: 'עוברים על "לפני שיוצאים"', s: 'שני רכבים לפחות, מים, דלק, ציוד חילוץ, ומישהו שיודע לאן נסעתם.', act: 'guide', done: !!d.guide },
      { k: 'demo', t: 'מנסים נסיעת הדגמה', s: 'רואים איך נראים הניווט, פס הגובה וההתראה לפני דרך קשה, עוד לפני שיוצאים.', act: 'demostart', done: !!d.demo },
      { k: 'rescue', t: 'יודעים מה עושים כשנתקעים', s: 'קודם חילוץ עצמי, ואז בקשת חילוץ מהעמותה בוואטסאפ.', act: 'rescue', done: !!d.rescue }]).concat(pushCan() || pushIos() ? [{ k: 'push', t: 'מדליקים התראות. לא חובה', s: 'קריאת חילוץ לידכם, מה קרה אחריכם, ותזכורת להודיע שחזרתם. חצי דקה, עם הסבר.', act: 'push', done: PNW.some(p => pushOn(p[0])) || !!d.push }] : []);
  }
  const BASICS = ['לא יוצאים לבד. שני רכבים לפחות, ומישהו בבית שיודע לאן נסעתם ומתי אתם חוזרים.', 'מתחילים בדרכים בדירוג 1 ו-2, ומתקדמים בהדרגה. דירוג 4 ו-5 הם לנהגים עם ניסיון, ועם רכב שמתאים.',
    'לפני עלייה או ירידה תלולה עוצרים, יורדים מהרכב ומסתכלים על הדרך ברגל.', 'בחול מורידים לחץ אוויר בגלגלים, ומנפחים חזרה לפני הכביש.',
    'הילוך כוח משלבים לפני הקטע הקשה, ולא באמצע שלו.', 'נשארים על הדרך. מחוץ לה פוגעים בשטח, ואין שם דרך שמישהו עבר.', 'בחורף בודקים תחזית והתרעות שיטפונות, ולא נכנסים לנחל כשיש התרעה.'];
  function startView() {
    cur = startView;
    const st = startSteps(), n = st.filter(x => x.done).length;
    view.innerHTML = backTo() + `<h2>מתחילים כאן</h2><p class="note"><b>בקצרה:</b> בוחרים מסלול, מורידים את המפה בבית, ובשטח לוחצים "יוצאים לדרך". נתקעתם? "חילוץ".</p><p class="sub">${n === st.length ? 'עברתם על כל הצעדים. דרך צלחה.' : `סדר פעולות מומלץ למי שחדש במסעי או בשטח. ${n ? `עשיתם ${n} מתוך ${st.length}.` : 'כל צעד לוקח דקה או שתיים.'}`}</p>
      <ol class="stepsList">${st.map((x, i) => `<li><button class="row step${x.done ? ' done' : ''}" data-act="${x.act}"><i class="ki${x.done ? ' on' : ''}">${x.done ? `<svg viewBox="0 0 24 24">${G.check}</svg>` : `<b>${i + 1}</b>`}</i><span><b>${x.t}</b><small>${x.s}</small></span><span class="chev">‹</span></button></li>`).join('')}</ol>
      ${FRAMED ? '' : `<ul class="list"><li><button class="row" data-act="prayer"><i class="ki"><svg viewBox="0 0 24 24">${G.book}</svg></i><span><b>תפילת הדרך</b><small>לפני היציאה: שלושה נוסחים, בתוך מסעי, גם בלי קליטה</small></span><span class="chev">‹</span></button></li></ul>`}
      <h3>יסודות לנהג שטח מתחיל</h3><ul class="facts">${BASICS.map(b => `<li>${b}</li>`).join('')}</ul>
      <p class="note">אלה כללים כלליים, ולא הדרכת נהיגה. מסעי מציגה מידע ומסננת אותו. היא לא בודקת מסלולים, ולא קובעת שמסלול מתאים לכם או בטוח. ההחלטה והאחריות על הנהג.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }

  // ---------- "what suits me": a few answers, by which the routes are filtered and sorted ----------
  state.me = (() => { const m = LS.get('masei.me', null); return m && typeof m === 'object' && /^[123]$/.test(String(m.exp)) && /^[345]$/.test(String(m.veh)) ? { exp: String(m.exp), veh: String(m.veh), len: /^(20|45|90)$/.test(String(m.len)) ? String(m.len) : 0, likes: Array.isArray(m.likes) ? m.likes.filter(x => /^(water|view|ruins|camp|tech)$/.test(x)) : [] } : null; })();
  const ME_Q = { exp: [['1', 'מתחיל'], ['2', 'יש לי ניסיון'], ['3', 'מנוסה']], veh: [['3', '4X4 בלי הילוך כוח'], ['4', 'עם הילוך כוח'], ['5', 'הילוך כוח, נעילות והגבהה']],
    len: [['20', 'כשעתיים'], ['45', 'חצי יום'], ['90', 'יום שלם'], ['0', 'לא משנה']], likes: [['water', 'מים'], ['view', 'תצפיות'], ['ruins', 'עתיקות ומורשת'], ['camp', 'חניון לילה'], ['tech', 'נהיגה טכנית']] };
  const meCap = me => Math.min(+me.veh || 5, { 1: 3, 2: 4, 3: 5 }[me.exp] || 5);
  const meText = me => [ME_Q.exp.find(x => x[0] === String(me.exp))[1], ME_Q.veh.find(x => x[0] === String(me.veh))[1], (ME_Q.len.find(x => x[0] === String(me.len || 0)) || ['', ''])[1]].filter(Boolean).join(' · ');
  let meDraft = null;
  function meView() {
    cur = meView; meDraft = meDraft || Object.assign({ exp: 0, veh: 0, len: 45, likes: [] }, state.me || {});
    const d = meDraft, seg = (k, cur_) => `<div class="seg wrap" role="radiogroup">${ME_Q[k].map(o => `<button role="radio" aria-checked="${String(cur_) === o[0]}" class="${String(cur_) === o[0] ? 'on' : ''}" data-me="${k}:${o[0]}">${o[1]}</button>`).join('')}</div>`;
    view.innerHTML = backTo() + `<h2>מה מתאים לי</h2><p class="sub">ארבע שאלות. מסעי מסננת וממיינת לפיהן את המסלולים, וכותבת ליד כל מסלול למה.</p>
      <h3>הניסיון שלי בנהיגת שטח</h3>${seg('exp', d.exp)}
      <h3>הרכב</h3>${seg('veh', d.veh)}
      <h3>כמה זמן יש לי</h3>${seg('len', d.len || 0)}
      <h3>מה אני מחפש <small>אפשר כמה</small></h3><div class="seg wrap">${ME_Q.likes.map(o => `<button role="switch" aria-checked="${d.likes.includes(o[0])}" class="${d.likes.includes(o[0]) ? 'on' : ''}" data-me="likes:${o[0]}">${o[1]}</button>`).join('')}</div>
      <button class="cta" data-act="mesave"${d.exp && d.veh ? '' : ' disabled'} style="margin-top:14px">שמירה, ולמסלולים</button>
      ${state.me ? '<button class="btn2 quiet" data-act="meclear">מחיקת מה שסימנתי</button>' : ''}
      <p class="note">הסינון לפי הדירוג שבמפה הפתוחה: מתחיל עד דירוג 3, עם ניסיון עד 4, מנוסה עד 5, והרכב קובע תקרה משלו. הדירוג חלקי, ואף אחד לא בדק אותו. "מתאים למה שסימנתם" אינו המלצה, ואינו אישור שהמסלול מתאים לכם או בטוח.</p>`;
    snap(wide() ? 'half' : 'full');
  }
  const HAS = { spring: 'water', waterfall: 'water', well: 'water', water: 'water', view: 'view', pass: 'view', peak: 'view', ruins: 'ruins', fort: 'ruins', tomb: 'ruins', memorial: 'ruins', cave: 'ruins', camp: 'camp', hut: 'camp', picnic: 'camp' };
  // One shape for every route in a list: the nonprofit's, the user's own, and the catalogue's.
  function attrsOf(r) {
    const has = {}; for (const a of r.along || []) { const k = HAS[a[1]]; if (k) has[k] = (has[k] || 0) + 1; }
    return { km: r.km, max: r.gr ? r.gr.max : 0, graded: r.gr ? r.gr.graded : 0, solid: r.gr ? r.gr.solid : r.km, mil: r.zones ? r.zones.mil : 0, res: r.zones ? r.zones.res : 0, near: r.near || null, has, c: r.flat[Math.floor(r.flat.length / 2)] };
  }
  const entryOf = r => ({ id: r.id, name: r.name, t: r.cat || (r.mine ? 'mine' : 'team'), a: attrsOf(r), r });
  const T_HE = { team: r => r.planned ? 'מתוכנן' : 'הקלטה', mine: r => r.linked ? 'התקבל בקישור' : r.dest ? 'מסלול ליעד' : r.mineKind === 'plan' ? 'תכנון שלי' : r.rec ? 'הקלטה שלי' : r.fromMap ? 'דרך מהמפה הפתוחה' : 'יובא מקובץ', road: () => 'דרך עפר מהמפה', scenic: () => 'דרך נוף', tour: () => 'מסלול שבנינו', trail: () => 'שביל הליכה' };
  function fit(e, me) {
    const a = e.a, why = [], no = [];
    if (!me) return { ok: 1, hits: 0, why, no, off: 1 };
    if (e.t === 'trail') return { ok: 0, hits: 0, why, no: ['שביל הליכה, לא לרכב'], foot: 1 };
    // Three answers, not two: a route whose roads the map mostly does not grade is "not known", never "suits".
    const known = a.solid > 0 && a.graded / a.solid >= 0.5;
    if (a.max > meCap(me)) no.push(`דירוג ${a.max} במפה, מעל מה שסימנתם`);
    else if (known) why.push(`עד דירוג ${a.max} במפה`);
    if (+me.len && a.km > +me.len) no.push(`${fmtKm(a.km)} ק"מ, ארוך ממה שסימנתם`);
    const L = { water: 'מים בדרך', view: 'תצפית בדרך', ruins: 'עתיקות בדרך', camp: 'חניון בדרך', tech: 'נהיגה טכנית' }; let hits = 0;
    for (const k of me.likes || []) if (k === 'tech' ? a.max >= 4 : a.has && a.has[k]) { hits++; why.push(L[k]); }
    return { ok: no.length ? 0 : known ? 1 : 0.5, hits, why, no };
  }
  const fitWord = f => f.ok === 1 ? 'מתאים למה שסימנתם' + (f.why.length ? ': ' + f.why.join(', ') : '') : f.ok ? 'רוב המסלול בלי דירוג במפה, ולכן לא ידוע' + (f.why.length ? '. ' + f.why.join(', ') : '') : f.no.join(', ');
  const fitHTML = f => !f || f.off || f.foot ? '' : `<p class="fit ${f.ok === 1 ? 'ok' : f.ok ? 'unk' : 'no'}">${f.ok ? '' : '<b>לא לפי מה שסימנתם:</b> '}${fitWord(f)}.</p>`;
  function rowHTML(e, f) {
    const a = e.a, r = e.r;
    return `<li><button class="row${e.id === state.sel ? ' sel' : ''}" ${e.cat ? `data-cat-id="${esc(e.id)}"` : `data-route="${esc(e.id)}"`}><span class="dot${e.t === 'trail' ? ' foot' : ''}"></span><span><b>${esc(e.name)}</b>
      <small>${fmtKm(a.km)} ק"מ${a.near ? ' · ' + nearTxt(a.near) : ''} · ${T_HE[e.t](r || {})}</small>
      ${(a.mil >= 1 || a.res >= 1 || a.max >= 3) ? `<span class="bds">${a.max >= 3 && e.t !== 'trail' ? `<i class="bd g${a.max}">עד דירוג ${a.max}</i>` : ''}${a.mil >= 1 ? '<i class="bd mil">שטח צבאי</i>' : ''}${a.res >= 1 ? '<i class="bd res">שמורה</i>' : ''}</span>` : ''}
      ${f && !f.off && !f.foot ? `<small class="fitline ${f.ok === 1 ? 'ok' : f.ok ? 'unk' : 'no'}">${fitWord(f)}</small>` : ''}</span><span class="chev">‹</span></button></li>`;
  }
  // ---------- the catalogue: routes that the open map itself holds ----------
  let CAT = null, catP = null;
  const ensureCat = () => catP || (catP = Promise.all([getJSON(BASE + 'catalog.json'), ensureLn()]).then(([j]) => { CAT = j && j.items ? j.items : []; return CAT; }));
  const decPart = a => { const o = []; let x = 0, y = 0; for (let i = 0; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; o.push([x / 1e5, y / 1e5]); } return o; };
  // ---------- every road of the map that has a name, as a route (lines.json, made by tools/lines.py) ----------
  let LN = null, lnP = null;
  function ensureLn() { return LN ? Promise.resolve(LN) : lnP || (lnP = getJSON(BASE + 'lines.json').then(j => { LN = j && Array.isArray(j.items) ? j.items : null; if (!LN) lnP = null; else for (const x of LN) x.n = nrm(x.name); return LN; })); }
  const ROADK = { track: 1, trail: 1, bike: 1, pass: 1 };
  const ROADBTN = '<button class="cta" data-act="roadopen">פתיחת הדרך כמסלול</button><p class="sub" style="margin:6px 2px 10px">כל הדרך מקצה לקצה: כניסה, יציאה וניווט לשני הכיוונים.</p>', ROADBTN2 = '<button class="btn2" data-act="roadopen">פתיחת הדרך הזאת כמסלול</button>';
  function lineOf(name, p) {                         // the line of this name that is nearest to the point, if the point can belong to it
    if (!LN) return null; const n = nrm(name); let best = null, bd = Infinity;
    for (const x of LN) if (x.n === n) { const d = hav(p, x.c); if (d < bd && d < x.km * 1000 + 3000) { bd = d; best = x; } }
    return best;
  }
  function loopOf(r) { const a = r.flat[0], b = r.flat[r.flat.length - 1]; return hav(a, b) < Math.max(80, r.km * 20); }
  function catRoute(it, rev) {                       // a road of the open map as a route the app can show, study and follow, in either direction
    let parts = it.pts ? it.pts.map(p => p.slice()) : it.p.map(decPart); const gaps = []; let gapM = 0;
    if (rev) parts = parts.reverse().map(p => p.reverse());
    for (let i = 1; i < parts.length; i++) { const g = [parts[i - 1][parts[i - 1].length - 1], parts[i][0]]; gaps.push(g); gapM += hav(g[0], g[1]); }
    return finish({ id: it.id, name: it.name, mk: it.mk, km: it.km, asc: null, desc: null, emin: null, emax: null, planned: true, cat: it.t === 'bike' ? 'trail' : it.t, bike: it.t === 'bike', paved: !!it.a1, it, rev: !!rev, ends: it.e ? (rev ? it.e.slice().reverse() : it.e) : null, fill: it.fill || 0, gapKm: +(gapM / 1000).toFixed(1), nGaps: gaps.length, parts, gaps, prof: [] });
  }
  function catSide(it) {                             // where to begin: the end near the driver; with no position, the end nearer to a numbered road
    const r = catRoute(it), a = r.flat[0], b = r.flat[r.flat.length - 1];
    if (inMap(state.pos) && Date.now() - (state.fixT || 0) < 600000) return hav(state.pos, b) < hav(state.pos, a);
    if (it.w) return it.w[1] === 'road' && it.w[0] !== 'road';
    return !!(it.e && it.e[1][1] < it.e[0][1]);
  }
  function catShow(it, rev, from, still) {
    state.routes = state.routes.filter(r => !r.cat);                              // one road of the map at a time
    const r = catRoute(it, rev == null ? catSide(it) : rev); r.from = from || ''; state.routes.push(r); study(r); try { enrichAny(r); } catch (e) { /* the index may not be here yet */ }
    refreshData(); setSpot(null); openRoute(r.id, still);
    if (!IDX) ensureIdx().then(() => { try { enrichAny(r); } catch (e) { /* stays without the list */ } if (state.sel === r.id && /openRoute/.test(String(cur))) cur(); });
    return r;
  }
  function catOpen(id, rev, from) {
    const c = (CAT || []).find(x => x.id === id), l = (LN || []).find(x => x.id === id); if (!c && !l) return false;
    const it = c ? Object.assign({}, c, { e: l && l.e }) : l, have = state.routes.find(x => x.id === id && x.cat);
    if (have && rev == null) { have.from = from || ''; return openRoute(id), true; }
    catShow(it, rev, from); return true;
  }
  const lineOpen = (it, from, rev) => it.p ? catOpen(it.id, rev, from) : ensureCat().then(() => catOpen(it.id, rev, from));
  function catFlip() { const r = state.routes.find(x => x.id === state.sel); if (!r || !r.cat) return; catShow(r.it, !r.rev, r.from, true); if (!loopOf(r)) toast('הכיוון הוחלף: ' + endSide(selRoute(), 0) + '.', 2600); }
  const selRoute = () => state.routes.find(x => x.id === state.sel);
  function endSide(r, i) {                            // "from the east": which side of the road this end is
    const a = r.flat[i ? r.flat.length - 1 : 0], b = r.flat[i ? 0 : r.flat.length - 1], dx = (a[0] - b[0]) * Math.cos(rad(a[1])), dy = a[1] - b[1];
    return (i ? 'היציאה ב' : 'הכניסה מ') + (Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'מזרח' : 'מערב') : dy > 0 ? 'צפון' : 'דרום');
  }
  const WAYEND = { road: 'מתחבר לכביש', end: 'הדרך נגמרת כאן במפה', fork: 'פיצול דרכים', gate: 'שער או מחסום, לפי המפה', loop: 'הדרך חוזרת אל עצמה', far: 'הדרך ממשיכה גם הלאה' };
  const LANDK = ['city', 'town', 'village', 'hamlet', 'locality', 'farm', 'spring', 'waterfall', 'camp', 'view', 'ruins', 'fort', 'peak'];
  function landmark(p) {                             // a place with a name that a driver can look for near this end
    if (!IDX) return ''; let best = null, bd = Infinity;
    for (const x of nearest(LANDK, p, 60)) { if (!x.name || !/[א-ת]/.test(x.name)) continue; const w = x.kind === 'city' || x.kind === 'town' || x.kind === 'village' ? 0.45 : 1, d = x.d * w; if (d < bd) { bd = d; best = x; } }
    return best && best.d < 15 ? (best.d < 3 ? 'ליד ' : 'אזור ') + best.name : '';
  }
  function endTxt(r, i) {
    const p = r.flat[i ? r.flat.length - 1 : 0], e = r.ends && r.ends[i], w = r.it.w && r.it.w[(i ? 1 : 0) ^ (r.rev ? 1 : 0)];
    return [landmark(p), e ? (e[1] < 150 ? 'על כביש ' + e[0] : `כביש ${e[0]} במרחק ${fmtD(e[1] / 1000)} בקו אווירי`) : w ? WAYEND[w] : ''].filter(Boolean).map(esc).join(' · ');
  }
  function endsHTML(r) {
    const itm = p => GEO.toITM(p[0], p[1]).map(Math.round).join(' / '), a = r.flat[0], b = r.flat[r.flat.length - 1], lp = loopOf(r);
    const row = (i, p) => `<div class="end${i ? ' out' : ''}"><i></i><span><b>${lp ? 'הכניסה והיציאה באותו מקום' : endSide(r, i)}</b><small>${endTxt(r, i)}</small><small class="itm">נ"צ <bdi dir="ltr">${itm(p)}</bdi></small></span></div>`;
    return `<div class="ends">${row(0, a)}${lp ? '' : row(1, b)}<button class="btn2" data-act="catflip">${lp ? 'לנסוע את הסיבוב בכיוון ההפוך' : 'להתחיל מהצד השני'}</button></div>`;
  }
  // A dirt road with no line of its own in the list: followed on the road network from the place that was touched, both ways, to where it ends.
  let roadBusy = false;
  async function roadOpen(pl) {
    if (!pl || !okP(pl.p) || !SNAP_OK || roadBusy || state.nav || state.rec || state.plan) return; roadBusy = true;
    try {
      const p = [+pl.p[0], +pl.p[1]];
      if (pl.kind === 'track' && pl.name) { await ensureLn(); const it = lineOf(pl.name, p); if (it) return void lineOpen(it, pl.from === 'results' || pl.from === 'climbs' ? pl.from : ''); }
      const miss = ROUTER.need(p[1] - 0.2, p[1] + 0.2, 0).filter(i => !ROUTER.has(i)), here = ROUTER.need(p[1], p[1], 0); if (miss.length) toast('פותחים את הדרך…', 8000);
      await Promise.all([ensureIdx(), ...miss.map(graphBand)]);
      if (here.some(i => !ROUTER.has(i))) return toast('כדי לפתוח את הדרך כמסלול צריך את רשת הדרכים של האזור. היא יורדת לבד כשיש קליטה, ונשמרת מראש עם "מפות בלי קליטה".', 8000);
      if (state.place !== pl || state.nav) return;
      const a = ROUTER.snap(p, 250), w = a && ROUTER.road(a); if (!a) return toast('לפי המפה, אין כאן דרך שפתוחה לרכב.', 5200); if (!w) return toast('הדרך הכי קרובה לנקודה היא כביש. נוגעים בדרך העפר עצמה.', 5200);
      const near = landmark(a.p), m = w.pts[w.pts.length >> 1];
      catShow({ id: 'rd' + Math.round(m[0] * 1e5).toString(36) + Math.round(m[1] * 1e5).toString(36), t: 'road', name: (pl.kind === 'track' || pl.kind === 'pass') && pl.name ? pl.name : 'דרך עפר ' + (near || 'בלי שם'), km: +(w.m / 1000).toFixed(1), c: m, pts: [w.pts], w: w.ends }, null, pl.from === 'results' || pl.from === 'climbs' ? pl.from : '');
      toast('זו הדרך לפי המפה, עד הכביש, עד פיצול או עד הסוף שלה.', 4200);
    } finally { roadBusy = false; }
  }
  function catKeep() {                               // the road, in the direction that was chosen, as one of the driver's own routes
    const r = selRoute(); if (!r || !r.cat) return; const dense = [];
    for (const part of r.parts) for (let i = 0; i < part.length; i++) { const a = part[i], b = part[i + 1]; dense.push([a[0], a[1], null]); if (!b) continue; const n = Math.floor(hav(a, b) / 60); for (let k = 1; k <= n; k++) dense.push([a[0] + (b[0] - a[0]) * k / (n + 1), a[1] + (b[1] - a[1]) * k / (n + 1), null]); }
    const q = makeRoute('mp' + Date.now().toString(36), r.name, dense); q.fromMap = true; const ok = addMine(q, dense, false);
    state.routes = state.routes.filter(x => !x.cat); refreshData(); openRoute(q.id); toast(ok ? 'נשמר במסלולים שלי. מכאן אפשר גם לפתוח טיול עם חברים.' : 'במכשיר אין מקום לשמור אותו.', 4200);
  }
  // ---------- filters of the list: where, how long, how hard, and whether it returns to where it began. The parts of the country are our own rough division
  const RT_REG = [['', 'כל הארץ'], ['n', 'צפון'], ['c', 'מרכז'], ['j', 'השפלה והרי ירושלים'], ['d', 'מדבר יהודה וים המלח'], ['s', 'נגב וערבה']], RT_LEN = [['', 'כל אורך'], ['10', 'עד 10 ק"מ'], ['25', '10 עד 25 ק"מ'], ['99', 'מעל 25 ק"מ']], RT_GR = [['', 'כל דירוג'], ['2', 'עד דירוג 2'], ['3', 'עד דירוג 3'], ['4', 'דירוג 4 ומעלה'], ['0', 'בלי דירוג במפה']];
  const regOf = c => !c ? '' : c[1] >= 32.55 ? 'n' : c[0] > 35.2 && c[1] > 31.05 && c[1] < 31.95 ? 'd' : c[1] >= 31.9 ? 'c' : c[1] >= 31.5 ? 'j' : 's';
  const isLoop = (a, b) => !!a && !!b && hav(a, b) < 400, catLoop = it => { if (it.loop == null) { const f = it.p && it.p.length === 1 ? decPart(it.p[0]) : null; it.loop = f && isLoop(f[0], f[f.length - 1]) ? 1 : 0; } return it.loop; };
  const RF = () => Object.assign({ reg: '', len: '', gr: '', loop: '' }, state.rtF), rfOn = f => !!(f.reg || f.len || f.gr || f.loop);
  const rfFit = (e, f) => (!f.reg || regOf(e.a.c) === f.reg) && (!f.len || (f.len === '10' ? e.a.km <= 10 : f.len === '25' ? e.a.km > 10 && e.a.km <= 25 : e.a.km > 25)) && (!f.gr || e.t !== 'trail' && (f.gr === '0' ? !e.a.max : f.gr === '4' ? e.a.max >= 4 : e.a.max > 0 && e.a.max <= +f.gr)) && (!f.loop || !!e.loop);
  function routesView() {
    cur = routesView; const head = backTo() + '<h2>כל המסלולים</h2>';
    if (!CAT) { view.innerHTML = head + '<p class="sub">טוען…</p>'; snap(wide() ? 'half' : 'full'); return ensureCat().then(() => { if (cur === routesView) routesView(); }); }
    const me = state.me, tab = state.rtTab || 'all', only = !!state.rtOnly && !!me && tab !== 'trail', c = map.getCenter().toArray();   // the walking trails are never hidden in their own tab
    const all = state.routes.filter(r => !r.cat).map(entryOf).concat(CAT.map(it => ({ id: it.id, name: it.name, t: it.t, a: Object.assign({ km: it.km, max: 0, has: {}, mil: 0, res: 0, c: it.c }, it.a || {}), cat: 1, loop: catLoop(it) })));
    const rf = RF(), sel = (k, os, l) => `<label class="rfs"><span>${l}</span><select data-rf="${k}">${os.map(o => `<option value="${o[0]}"${rf[k] === o[0] ? ' selected' : ''}>${esc(o[1])}</option>`).join('')}</select></label>`;
    all.forEach(e => { if (!e.cat) e.loop = isLoop(e.r.flat[0], e.r.flat[e.r.flat.length - 1]) ? 1 : 0; if (!e.a.c && e.r) e.a = Object.assign({}, e.a, { c: e.r.flat[Math.floor(e.r.flat.length / 2)] }); });
    const TABS = [['all', 'הכול'], ['team', 'של העמותה'], ['tour', 'מסלולים שבנינו'], ['road', 'דרכי עפר'], ['trail', 'שבילי הליכה'], ['mine', 'שלי']];
    const inTab = e => tab === 'all' ? true : tab === 'road' ? (e.t === 'road' || e.t === 'scenic') : e.t === tab;
    let list = all.filter(e => inTab(e) && rfFit(e, rf)).map(e => ({ e, f: fit(e, me), d: hav(c, e.a.c || c) }));
    if (only) list = list.filter(x => x.f.ok);
    list.sort((p, q) => (me ? (q.f.ok - p.f.ok) || (q.f.hits - p.f.hits) : 0) || ((p.e.t === 'trail') - (q.e.t === 'trail')) || (p.d - q.d));
    const cnt = k => all.filter(e => k === 'all' ? true : k === 'road' ? (e.t === 'road' || e.t === 'scenic') : e.t === k).length;
    view.innerHTML = head + `<p class="sub">הקרובים למרכז המפה מופיעים ראשונים. מה שמגיע מהמפה הפתוחה מוצג כמו שהוא שם.</p>
      <button class="btn2" data-act="me">${me ? 'מה מתאים לי: ' + esc(meText(me)) : 'מגדירים מה מתאים לי'}</button>
      <div class="seg wrap" role="radiogroup" aria-label="סוג המסלול" style="margin-top:8px">${TABS.map(t => `<button role="radio" aria-checked="${tab === t[0]}" class="${tab === t[0] ? 'on' : ''}" data-rt="${t[0]}">${t[1]} <small>${cnt(t[0])}</small></button>`).join('')}</div>
      ${me && tab !== 'trail' ? `<button class="sw" role="switch" aria-checked="${only}" data-act="rtonly"><span><b>בלי מה שמעל מה שסימנתי</b><small>מסתיר מסלולים בדירוג גבוה מדי או ארוכים מדי, ושבילי הליכה</small></span><i></i></button>` : ''}
      <div class="rfb">${sel('reg', RT_REG, 'אזור')}${sel('len', RT_LEN, 'אורך')}${tab === 'trail' ? '' : sel('gr', RT_GR, 'דירוג')}</div><button class="sw" role="switch" aria-checked="${!!rf.loop}" data-act="rfloop"><span><b>רק מעגליים</b><small>מתחילים ומסיימים באותו מקום</small></span><i></i></button>
      ${rfOn(rf) ? `<p class="sub" role="status">${plural(list.length, 'מסלול אחד', 'מסלולים')}. <button class="lnk" data-act="rfclear">לנקות את הסינון</button></p>` : ''}
      ${tab === 'trail' ? '<p class="note">שבילי הליכה ארוכים, מהמפה הפתוחה. הם להולכי רגל, ולא לרכב. מוצגים כאן להתמצאות.</p>' : ''}
      ${list.length ? `<ul class="list">${list.slice(0, 200).map(x => rowHTML(x.e, x.f)).join('')}</ul>` : `<p class="note">${rfOn(rf) ? 'אין מסלול שמתאים לסינון הזה.' : only ? 'אין כאן מסלול בטווח של מה שסימנתם. אפשר לכבות את הסינון, או לשנות את מה שסימנתם.' : 'אין כאן מסלולים עדיין.'}</p>`}
      ${me ? '<p class="note">"מתאים למה שסימנתם" נקבע רק לפי הדירוג שבמפה הפתוחה, האורך ומה שיש בדרך. זו לא המלצה, ולא אישור שהמסלול בטוח או מתאים לכם.</p>' : ''}
      <div class="how" style="margin-top:14px"><b>יש לכם קובץ מסלול ממקום אחר?</b><p>קובץ GPX שהורדתם לעצמכם מאתר או מאפליקציה אחרת נפתח במסעי כמו כל מסלול: היא מציגה לאורכו את דירוג הדרכים שבמפה הפתוחה, שטחי אש, שמורות ומעברי מים. הקובץ נשאר במכשיר שלכם, ולא מתפרסם.</p><button class="btn2" data-act="import">ייבוא קובץ מסלול</button></div>
      ${FRAMED ? '' : `<div class="how" style="margin-top:10px"><b>קיבלתם קישור למסלול?</b><p>${IOS ? 'באייפון, קישור שנוגעים בו נפתח בספארי ולא במסעי שבמסך הבית. ' : ''}מעתיקים את הקישור מההודעה, ומדביקים אותו כאן.</p>
        <label class="lbl" for="linkIn">הקישור</label><input class="field" id="linkIn" type="url" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" dir="ltr" maxlength="3000" placeholder="https://…">
        <button class="btn2" data-act="linkopen">פתיחת הקישור</button></div>`}`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = state.rtScroll || 0;
  }

  // ---------- my points: saved on this device, with a name, a note and photos or a short video ----------
  state.pts = LS.arr('masei.pts').filter(x => x.id && okP(x.p)).map(x => { x.id = String(x.id); x.p = [+x.p[0], +x.p[1]]; x.name = x.name == null ? '' : String(x.name); x.note = x.note == null ? '' : String(x.note); x.media = Array.isArray(x.media) ? x.media.filter(m => m && typeof m === 'object') : []; if (!isFinite(+x.t)) x.t = Date.now(); return x; });
  const MEDIA = 'masei-media-1', CAN_MEDIA = !FRAMED && 'caches' in window;
  // a voice of one's own for a place from the Bible is kept in the same store as the photos of a point
  const CAN_VOICE = CAN_MEDIA && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);
  const VREC = { mr: null, id: null, t0: 0, tick: null, chunks: [], keep: true, url: null };
  let voiceEl = null;
  const ptMarks = new Map();
  function drawPts() {
    for (const [id, m] of ptMarks) { const x = state.pts.find(q => q.id === id); if (!x || m.getElement()._st !== x.st) { m.remove(); ptMarks.delete(id); } else m.getElement().classList.toggle('rt', !!x.rid); }
    for (const x of state.pts) if (!ptMarks.has(x.id)) {
      const d = document.createElement('button'); d.className = 'mypin' + (x.rid ? ' rt' : '') + (STOP[x.st] ? ' stp' : ''); d.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 22s7-6.700 7-12a7 7 0 0 0-14 0c0 5.300 7 12 7 12z"/><circle cx="12" cy="10" r="2.600"/></svg>';
      d.addEventListener('click', ev => { ev.stopPropagation(); if (state.nav) return pinAsk(x.p, { name: x.name || 'נקודה שלי', k: 'שמורה אצלכם', kept: 1 }); if (!state.plan) openPt(x.id); });
      if (STOP[x.st]) { d.textContent = STOP[x.st][0]; } d._st = x.st;
      ptMarks.set(x.id, mark(d, x.p, 'נקודה שלי: ' + (x.name || ''), { anchor: 'bottom' }));
      d.removeAttribute('role');                          // it is a real button, so it keeps a button's role and only takes the label
    }
  }
  const savePts = () => { LS.set('masei.pts', state.pts); drawPts(); keepSoon(); return LS.arr('masei.pts').length === state.pts.length; };
  const ptNear = p => state.pts.find(x => hav(x.p, p) < 12);
  const openPt = id => { const x = state.pts.find(q => q.id === id); if (x) openPlace({ name: x.name, kind: 'mine', p: x.p, sid: x.id, stay: true, from: x.rid && x.rid === state.sel ? 'route' : 'home' }); };
  // ---------- points inside a route: chosen freely on the map, or dropped with one tap while driving or recording ----------
  const ptCache = new Map();
  const ptOn = (r, x) => { const k = r.id + '|' + x.id; let v = ptCache.get(k); if (!v) { const pr = project(r, x.p); v = { s: pr.s, d: pr.d }; ptCache.set(k, v); } return v; };
  const ptsOf = r => r ? state.pts.filter(x => x.rid === r.id).map(x => Object.assign({ x }, ptOn(r, x))).sort((a, b) => a.s - b.s) : [];
  function pinFab() { const b = document.getElementById('btnPin'); if (b) b.hidden = !(state.nav || state.rec); }
  function quickPt(at, name) {                               // no form while the car moves: the point is kept at once, and gets its name and photo at the next stop
    const n = state.nav, rec = state.rec; if (!n && !rec) return;
    const p = at || (n && !n.gps ? n.p : state.pos);
    if (!p) return toast('עוד אין מיקום. מנסים שוב בעוד רגע.');
    const rid = n ? (n.main || n.r).id : 'rec:' + rec.t0, k = state.pts.filter(q => q.rid === rid).length + 1;
    const x = { id: 'p' + Date.now().toString(36), name: name || 'נקודה ' + k, note: '', p: [+p[0].toFixed(6), +p[1].toFixed(6)], t: Date.now(), media: [], rid };
    state.pts.unshift(x); const kept = savePts();
    try { if (navigator.vibrate) navigator.vibrate(15); } catch (e) { /* not allowed here */ }
    if (at) return kept ? x : void toast('במכשיר אין מקום לשמור את הנקודה.', 5200);
    toast(kept ? `${x.name} נשמרה ${n ? 'במסלול' : 'בהקלטה'}. שם, הערה ותמונה מוסיפים בעצירה.` : 'במכשיר אין מקום לשמור את הנקודה.', 5200);
  }
  // ---------- a touch on the map while driving or recording marks that place, also far from the vehicle (0.31). One more touch keeps it; with no answer the mark goes away by itself.
  let pinM = null, pinP = null, pinT = 0; const pinOff = () => { if (pinM) pinM.remove(); pinM = null; };
  const pinWhere = p => { const n = state.nav, at = n && !n.gps ? n.p : state.pos; return at ? fmtD(hav(at, p) / 1000) + ' מכם, ' + sideOf(at, p) : 'סימון על המפה'; };
  function pinCard(h, ms) { const e = $('#navCard'); if (!e) return; tipHide(1); e.className = 'pk'; e.hidden = false; e.style.setProperty('--ms', ms + 'ms'); e.innerHTML = `<div class="pkc">${h}</div><button class="tx" data-act="tipx" aria-label="סגירה">${XI}</button><u></u>`; const b = $('#navTop').getBoundingClientRect(); e.style.top = b.height ? Math.round(b.bottom + 8) + 'px' : ''; document.body.classList.add('tip'); document.body.style.setProperty('--tiph', e.offsetHeight + 'px'); tipT = setTimeout(tipHide, ms); }
  function pinAsk(p, o) {
    if (CAR || !(state.nav || state.rec)) return; p = [+p[0].toFixed(6), +p[1].toFixed(6)]; if (!inMap(p)) return; const n = state.nav, x = o || {}; pinP = { p, name: x.name || '' };
    pinCard(`<small>${x.name ? esc((x.k ? x.k + ' · ' : '') + pinWhere(p)) : 'סימנתם במפה'}</small><b>${x.name ? esc(x.name) : esc(pinWhere(p))}</b>${x.d ? `<em>${esc(x.d)}</em>` : ''}<div class="pkb">${x.kept ? '' : '<button class="y" data-act="pinsave">לשמור נקודה</button>'}${n && n.gps && !n.main && n.r.cat !== 'trail' ? '<button data-act="pingo">לנסוע לשם</button>' : ''}<button data-act="pinrep">דיווח</button></div>`, 12000);
    pinOff(); const d = document.createElement('div'); d.className = 'spot pinned'; pinM = mark(d, p, 'המקום שסימנתם'); buzz(12);
  }
  const PINN = ['תצפית', 'מים', 'צל וחניה', 'מקום לעצירה', 'לבדוק אחר כך'];
  function pinSave() { if (!pinP) return tipHide(); const x = quickPt(pinP.p, pinP.name); if (!x) return tipHide(); pinP.id = x.id; const was = pinP; pinCard(`<small>נשמר, רק אצלכם</small><b>${esc(x.name)}</b><div class="pkb">${was.name ? '' : PINN.map(t => `<button data-act="pinname" data-v="${t}">${t}</button>`).join('')}</div>`, was.name ? 3500 : 9000); pinP = was; }
  function pinName(t) { const x = pinP && state.pts.find(q => q.id === pinP.id); if (x && PINN.includes(t)) { x.name = t; savePts(); toast(`נשמר בשם "${t}".`, 2600); } tipHide(); }
  async function pinGo() {                           // there, and then back to the route: the drive offers the way back by itself
    const n = state.nav, q = pinP; tipHide(); if (!q || !n || !n.gps || n.main) return; if (!inMap(state.pos) || (state.acc || 0) > 100) return toast('אין עכשיו מיקום מדויק. מנסים שוב בעוד רגע.', 3600); toast('מחפשים דרך לשם…', 9000);
    const g = await wayTo([+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)], q.p, { name: q.name || 'הנקודה שסימנתם', p: q.p, q: '' }).catch(() => null); if (state.nav !== n || n.main) return; if (!g) return toast('אין במפה דרך שמגיעה לשם. הנקודה לא נשמרה.', 4600); n.offer = { L: g[0], kind: 'pt' }; offerGo();
  }

  // ---------- worth a stop (0.38): a named place up to 700 metres from the way, told early enough to think about it, with the way there and back by the roads of the map. Never in a military area, and where no road leads it is only told, with no way to it; at most six in a drive, and the same place not again for two weeks.
  const NS_M = 700, NSK = { waterfall: 9, spring: 8, view: 8, ruins: 6, fort: 6, cave: 6, well: 5 }, NSPLAIN = /^(מצד|מערה|מערת קבורה|מערות קבורה|בית מרחץ|אורוות|סביל|חרוטות סלע|חרותות סלע|חורבה|חורבות|עתיקות|מעיין|באר|בור מים|תצפית|נקודת תצפית|מפל|בור קצינים|מגדל|מגדל שמירה)$/; let nsBusy = false;
  const nsOld = () => { const o = LS.obj('masei.nsold'), z = Date.now() - 14 * 864e5, q = {}; for (const k of Object.keys(o).slice(-150)) if (+o[k] > z) q[k] = +o[k]; return q; }, nsKey = o => o.p[1].toFixed(3) + ',' + o.p[0].toFixed(3);
  const nsReady = () => Promise.all([ensureIdx(), ensureDet(), ensureTerrain(), ensureSp()].map(x => Promise.resolve(x).catch(() => 0)));
  function nsFind(near) {                            // near(p): how far from the way it stands, or null. What we photographed first, then what users added, then what the open map names
    if (!IDX || !TER) return []; const out = [], old = nsOld(), shut = p => (zonesAt(p) || []).some(z => z.t === 'mil' || z.t === 'A' || z.t === 'B');
    const add = (name, k, p, note, w) => { if (!name || !okP(p) || !inMap(p)) return; const was = out.find(o => hav(o.p, p) < 150 || o.name === name && hav(o.p, p) < 1000); if (was) { if (!was.note && note) was.note = note; return; } const q = near(p); if (!q || q.d > NS_M || shut(p)) return; const o = Object.assign({ name: String(name).slice(0, 60), k, p, note: String(note || '').slice(0, 220), w }, q); if (!old[nsKey(o)]) out.push(o); };
    for (const x of SP || []) if (!/^(מעלה|ציר|מעבר) /.test(x.n)) add(x.n, 'spot', x.p, x.t, 12); for (const u of state.opts.users === false ? [] : srvData().pts) if (okU(u) && ((u.med || []).length || u.note)) add(u.name, 'user', u.p, u.note, 10);
    for (const x of IDX.e) { const k = IDX.k[x[1]]; if (!NSK[k] || !x[0] || !/[א-ת]/.test(x[0]) || !near([x[2], x[3]], true)) continue; const d = detOf({ name: x[0], kind: k, p: [x[2], x[3]] }); if (d && /^(private|no|military)$/.test(d.a || '') || !(d && d.d) && (NSPLAIN.test(x[0].trim()) || NSK[k] < 8 && !/ /.test(x[0].trim()))) continue; add(x[0], k, [x[2], x[3]], d && d.d || '', NSK[k] + (d && d.d ? 2 : 0)); }
    return out;
  }
  function nsLine(r) {                               // the test of nearness to a line: first by a coarse grid, and only then by the line itself
    const G = 0.005, set = new Set(), T = r.cum[r.cum.length - 1]; for (let s = 0; s <= T; s += 250) { const q = pointAt(r, s).p, cx = Math.floor(q[0] / G), cy = Math.floor(q[1] / G); for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) set.add((cx + a) * 100000 + cy + b); }
    return (p, rough) => { if (!set.has(Math.floor(p[0] / G) * 100000 + Math.floor(p[1] / G))) return null; if (rough) return true; const q = project(r, p); return q.d > NS_M || r.gapSeg[q.i] ? null : { d: q.d, s: q.s, side: waySide(r, q, p) }; };
  }
  async function nsWay(from, o) {                    // how far it is by the roads of the map; no: no road of the map leads there, and it is only told; null: not worth a word
    if (o.d != null && o.d <= 60) return { on: 1 }; const miss = ROUTER.need(Math.min(from[1], o.p[1]), Math.max(from[1], o.p[1])).filter(k => !ROUTER.has(k)); if (miss.length && (await Promise.all(miss.map(graphBand))).some(x => !x)) return null;      // with no roads on the phone nothing is said about a way
    const none = o.w >= 8 ? { no: 1, d: hav(from, o.p) } : null, e = ROUTER.snap(o.p, 300); if (!e) return none; const g = await wayTo([+from[0].toFixed(6), +from[1].toFixed(6)], o.p, { name: o.name, p: o.p, q: '' }).catch(() => null); if (!g || g[0].blk) return null; if (g[0].km > 3) return none && { ...none, long: g[0].km };
    const L = study(g[0]); if (L.an && L.an.zm && L.an.zm.mil > 0) return null; const gr = Math.max(0, ...(L.gr && L.gr.runs || []).map(x => x[2])); return { km: L.km, walk: Math.round(e.d / 10) * 10, gr };
  }
  function nsShow(o, w, when) {
    const g = grp(), foll = !!(g && !g.key && gNow()), can = !w.on && !w.no && !foll; pinP = { p: o.p, name: o.name, k: o.k, note: o.note }; const old = nsOld(); old[nsKey(o)] = Date.now(); LS.set('masei.nsold', old); srvCount('stop');
    const how = w.on ? 'ממש ליד הדרך' : w.no ? (state.nav ? fmtD(w.d / 1000) + ' מהדרך. ' : '') + (w.long ? `ברכב זה ${fmtKm(w.long)} ק"מ, לפי המפה` : 'אין לשם דרך לרכב במפה') : `${w.km < 1 ? Math.max(50, Math.round(w.km * 20) * 50) + " מ'" : fmtKm(w.km) + ' ק"מ'} נסיעה לשם, לפי המפה${w.walk > 60 ? `, ועוד ${w.walk} מ' מהדרך` : ''}${w.gr >= 3 ? `. דרך בדירוג ${w.gr}` : ''}`;
    pinCard(`<small>עצירה אפשרית · ${when}</small><b>${esc(o.name)}</b>${o.note ? `<em>${esc(o.note)}</em>` : ''}<small>${how}</small><div class="pkb">${can ? `<button class="y" data-act="nsgo">לנסוע לשם</button>` : ''}<button data-act="nslater">לפעם הבאה</button></div>`, 16000);
    pinOff(); const d = document.createElement('div'); d.className = 'spot pinned'; pinM = mark(d, o.p, 'עצירה אפשרית: ' + o.name);
  }
  function nsAhead(n) {
    const now = Date.now(); if (CAR || !n.gps || n.main || n.r.cat === 'trail' || state.opts.wayPts === false || now - (n.nsT || 0) < 3000) return; n.nsT = now;
    if (n.nsR !== n.r) { const r = n.nsR = n.r; n.ns = null; nsReady().then(() => { if (n.nsR === r) n.ns = nsFind(nsLine(r)); }); return; }
    if (!n.ns || nsBusy || state.strip || !$('#toast').hidden || !$('#navCard').hidden || (n.nsN || 0) >= 6 || now - n.t0 < 20000 || n.nsAt && (now - n.nsAt < 240000 || n.s - n.nsS < 2000)) return;
    const v = Math.min(30, state.spd || 0), lo = Math.max(250, v * 20), hi = Math.max(1200, v * 80), turn = n.r.turns.find(t => t.s > n.s + 4); if (turn && turn.s - n.s < Math.max(150, turnNear() * 1.5)) return;
    const o = n.ns.filter(q => !q.said && q.s - n.s > lo && q.s - n.s < hi).sort((a, b) => b.w - a.w || a.d - b.d)[0]; if (!o) return; o.said = 1; nsBusy = true; const r = n.r;
    nsWay(pointAt(r, o.s).p, o).then(w => {
      if (!w || state.nav !== n || n.r !== r || n.main || o.s - n.s < 120 || state.strip || !$('#navCard').hidden || REST.on) return; n.nsAt = Date.now(); n.nsS = n.s; n.nsN = (n.nsN || 0) + 1; for (const q of n.way || []) if (q.t === 'poi' && hav(q.p, o.p) < 150) n.waySaid.add(q);
      const m = o.s - n.s, sd = o.side && o.side !== 'על הדרך' ? ' ' + o.side : ''; nsShow(o, w, `בעוד ${fmtD(m / 1000)}${sd ? ',' + sd : ''}`); sayAfter(`עצירה אפשרית. בעוד ${mSay(m)}${sd}, ${o.name}.`, 2);
    }).catch(() => 0).finally(() => { nsBusy = false; });
  }
  function nsFree(q) {                               // the same with no route: from the vehicle itself, and only what is not behind it
    const now = Date.now(), p = state.pos; if (q.leg && hav(p, q.leg) < 90) { q.leg = null; setLeg(null); toast('הגעתם.', 3000); say('הגעתם.'); }
    if (CAR || state.nav || state.opts.wayPts === false || nsBusy || q.leg || now - (q.nsT || 0) < 4000) return; q.nsT = now;
    if (!q.nsP || hav(q.nsP, p) > 1500) { q.nsP = p; const c = p; nsReady().then(() => { q.ns = nsFind((x, rough) => { const d = hav(c, x); return d > 2400 ? null : rough ? true : { d: 0, m: d }; }); }); return; }
    if (!q.ns || state.strip || !$('#toast').hidden || !$('#navCard').hidden || (q.nsN || 0) >= 6 || now - q.t0 < 20000 || q.nsAt && now - q.nsAt < 240000) return;
    const o = q.ns.filter(x => !x.said && hav(p, x.p) < NS_M && hav(p, x.p) > 60 && (state.hdg == null || Math.abs(angDiff(state.hdg, bearing(p, x.p))) < 100)).sort((a, b) => b.w - a.w)[0]; if (!o) return; o.said = 1; nsBusy = true;
    nsWay(p, { name: o.name, p: o.p, w: o.w }).then(w => { if (!w || state.rec !== q || state.nav || !$('#navCard').hidden || REST.on) return; q.nsAt = Date.now(); q.nsN = (q.nsN || 0) + 1; nsShow(o, w, pinWhere(o.p)); sayAfter(`עצירה אפשרית. ${o.name}, ${mSay(hav(state.pos, o.p))} מכם.`, 2); }).catch(() => 0).finally(() => { nsBusy = false; });
  }
  async function nsGo() {
    srvCount('stopgo'); if (state.nav) { const lead = gLead() && gNow(); await pinGo(); if (lead && state.nav && state.nav.main) stripSet({ t: 'grp', w: 'לומר לקבוצה שעוצרים?' }, 20000); return; }
    const q = state.rec, x = pinP; tipHide(); if (!q || !x) return; const g = await wayTo([+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)], x.p, { name: x.name, p: x.p, q: '' }).catch(() => null); if (state.rec !== q) return; if (!g) return toast('אין במפה דרך שמגיעה לשם.', 4200); q.leg = x.p; setLeg(g[0]); toast('הקו הכחול מוביל לשם. הנסיעה ממשיכה להישמר.', 4600); if (gLead() && gNow()) stripSet({ t: 'grp', w: 'לומר לקבוצה שעוצרים?' }, 20000);
  }
  const later = () => LS.arr('masei.later').filter(x => x && typeof x.name === 'string' && okP(x.p) && +x.t > 0);
  function nsLater() { const x = pinP; tipHide(); if (!x) return; LS.set('masei.later', [{ name: x.name, k: x.k || 'point', p: x.p, note: x.note || '', t: Date.now() }].concat(later().filter(q => hav(q.p, x.p) > 60)).slice(0, 40)); toast('נשמר ב"לפעם הבאה", תחת "שלי".', 3200); }
  const laterKind = x => x.k === 'spot' || x.k === 'user' ? 'point' : x.k, laterRows = L => `<ul class="list">${L.map(x => `<li><button class="row" data-act="laterin" data-v="${+x.t}">${kindIcon(laterKind(x))}<span><b>${esc(x.name)}</b><small>${esc((x.note || KHE[x.k] || 'מקום ליד הדרך').slice(0, 70))}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`;
  function laterView() { cur = laterView; const L = later(); view.innerHTML = `<button class="back" data-act="home">› חזרה</button><h2>לפעם הבאה</h2><p class="sub">מקומות שעברתם לידם ורציתם לחזור אליהם. הרשימה בטלפון הזה בלבד.</p>${L.length ? laterRows(L) + '<button class="btn2 quiet" data-act="laterdel">לנקות את הרשימה</button>' : '<p class="note">הרשימה ריקה. בנסיעה, כשמופיעה "עצירה אפשרית", לוחצים "לפעם הבאה".</p>'}`; snap('half'); view.scrollTop = 0; }
  function laterIn(t) { const x = later().find(q => +q.t === +t); if (x) openPlace({ name: x.name, kind: laterKind(x), p: x.p }); }

  // ---------- what is new around here, and what happened after you (0.38). Compared on the phone itself, between two answers of the server: nothing about the driver is sent.
  const NW_KM = 60, nwKm = (c, p) => c && okP(p) ? hav(c, p) / 1000 : 0, nwHere = () => { const c = herePos() || state.pos; if (c && inMap(c)) return c; const l = LS.get('masei.lastarea', null); return okP(l) && inMap(l) ? l : null; };
  const nwName = k => { if (k[0] === 'r') { const r = state.routes.find(x => x.id === k.slice(2)); return r ? { name: r.name, rid: r.id, p: r.flat[0] } : null; } const m = /^p:([\d.]+),([\d.]+)$/.exec(k); if (!m || !IDX) return null; const p = [+m[2], +m[1]], q = nearest(['track', 'pass'], p, 6).find(x => x.name && x.d < 6); return q ? { name: q.name, kind: q.kind, p: q.p } : null; };
  const nwList = () => LS.arr('masei.news').filter(x => x && typeof x.id === 'string' && typeof x.k === 'string' && Date.now() - +x.t < 21 * 864e5), nwMe = x => x.k.startsWith('me-');
  function newsTick() {
    const D = srvData(); if (!D.t || FRAMED || CAR) return; { const c = herePos(); if (c) LS.set('masei.lastarea', [+c[0].toFixed(1), +c[1].toFixed(1)]); }
    const S = LS.get('masei.snap', null), pn = {}; for (const k in D.passes) if (Array.isArray(D.passes[k])) pn[k] = +D.passes[k][0] || 0; const N = { pts: D.pts.filter(okU).map(u => u.id).slice(-3000), reps: Object.fromEntries(D.reps.filter(x => x && x.id && okP(x.p)).map(x => [x.id, +x.y || 0])), pass: pn, pm: Object.keys(LS.obj('masei.pass')), go: goList().map(g => g.id) }; LS.set('masei.snap', N); if (!S || !Array.isArray(S.pts)) return;
    const c = nwHere(), add = [], put = (k, key, name, sub, p, far) => { if (!far && c && nwKm(c, p) > NW_KM) return; add.push({ id: k + ':' + key, k, key, t: Date.now(), n: String(name).slice(0, 70), s: String(sub).slice(0, 110), p: okP(p) ? p : null, u: 1 }); };
    const had = new Set(S.pts), my = new Map(state.pts.filter(x => x.pub && x.pub.id).map(x => [x.pub.id, x])), own = new Map(state.reports.filter(x => x.id).map(x => [x.id, x]));
    for (const u of D.pts) if (okU(u) && !had.has(u.id)) { if (my.has(u.id)) put('me-pt', u.id, u.name, 'מה שהוספתם מוצג עכשיו לכולם', u.p, 1); else put('pt', u.id, u.name, (u.med || []).length ? 'תמונה חדשה במפה' + (u.by ? ', של ' + u.by : '') : 'נקודה חדשה במפה', u.p); }
    for (const x of D.reps) { if (!x || !x.id || !okP(x.p) || !REP[x.k]) continue; const was = (S.reps || {})[x.id]; if (own.has(x.id)) { if (+x.y > (was || 0)) put('me-rep', x.id, REP[x.k][2], 'מי שעבר אחריכם אישר: זה עדיין שם', x.p, 1); } else if (was == null) put('rep', x.id, REP[x.k][2], 'דיווח חדש של משתמש', x.p); }
    for (const k in pn) { const was = (S.pass || {})[k] || 0; if (pn[k] <= was) continue; const mine = !!passMine(k), before = (S.pm || []).includes(k), q = nwName(k); if (!q || mine && !before) continue; mine ? put('me-pass', k, q.name, 'עוד רכב עבר שם אחריכם, וסיפר', q.p, 1) : put('pass', k, q.name, 'רכב עבר שם וסיפר איך הדרך', q.p); }
    for (const g of goList()) if (!(S.go || []).includes(g.id) && !crews().some(x => x.trip && x.trip.go === g.id)) put('go', g.id, g.name, 'טיול חדש בלוח', null, 1);
    if (add.length) { const ids = new Set(add.map(x => x.id)); LS.set('masei.news', add.concat(nwList().filter(x => !ids.has(x.id))).slice(0, 30)); if (cur === home) { const b = $('#homeCard'); if (b) b.innerHTML = homeCard(); } }
  }
  const nwNew = () => nwList().filter(x => x.u);
  function nwCard() {                                // it takes the place of the first card on the home screen, and only while there is something that was not seen
    const L = nwNew(), me = L.find(nwMe), x = me || L[0]; if (!x) return ''; const n = L.length; return `<button class="hcard" data-act="news"><span><small>${me ? 'מה קרה אחריכם' : 'חדש באזור שלכם'}</small><b>${esc(x.n)}</b><small>${esc(x.s)}${n > 1 ? ' · ' + (n === 2 ? 'ועוד עדכון' : `ועוד ${n - 1} עדכונים`) : ''}</small></span><i>לראות</i></button>`;
  }
  let nwL = [];
  function newsView(still) {
    cur = () => newsView(true); if (!still) { srvCount('news'); if (!IDX) ensureIdx().then(() => { if (/newsView/.test(String(cur))) newsView(true); }); } misReady(cur); const c = nwHere(), all = nwList(), me = all.filter(nwMe), nw = all.filter(x => !nwMe(x)), D = srvData(), seen = new Set(all.map(x => x.k.replace('me-', '') + x.key)), old = [];
    if (c) { for (const u of D.pts.filter(okU).filter(u => nwKm(c, u.p) < NW_KM && !seen.has('pt' + u.id)).sort((a, b) => String(b.m).localeCompare(String(a.m))).slice(0, 4)) old.push({ k: 'pt', key: u.id, n: u.name, s: ((u.med || []).length ? 'תמונה' : 'נקודה') + (u.by ? ' של ' + u.by : '') + (usrWhen(u) ? ', ' + usrWhen(u) : ''), p: u.p });
      for (const x of repsNow().filter(x => x.all && nwKm(c, x.p) < NW_KM && !seen.has('rep' + x.id)).sort((a, b) => b.t - a.t).slice(0, 4)) old.push({ k: 'rep', key: x.id, n: REP[x.kind][2], s: 'דיווח של משתמש, ' + repAgo(x.t), p: x.p });
      for (const k of Object.keys(D.passes)) { if (old.filter(x => x.k === 'pass').length > 3) break; const v = passOf(k), q = v && !seen.has('pass' + k) && nwName(k); if (q && nwKm(c, q.p) < NW_KM) old.push({ k: 'pass', key: k, n: q.name, s: `${v[0] === 1 ? 'רכב אחד סיפר' : v[0] + ' רכבים סיפרו'} איך הדרך`, p: q.p }); } }
    nwL = me.concat(nw, old); const row = x => `<li><button class="row${x.u ? ' nwn' : ''}" data-act="newsgo" data-v="${nwL.indexOf(x)}">${/rep$/.test(x.k) ? repImgOf(x) : kindIcon(/pass$/.test(x.k) ? 'track' : 'mine')}<span><b>${esc(x.n)}</b><small>${esc(x.s)}${c && x.p ? ' · ' + fmtD(nwKm(c, x.p)) : ''}</small></span><span class="chev">‹</span></button></li>`, ul = L => `<ul class="list">${L.map(row).join('')}</ul>`;
    view.innerHTML = `<button class="back" data-act="home">› חזרה</button><h2>מה חדש באזור שלכם</h2>${c ? '' : '<p class="note">כדי לדעת מה קרוב אליכם צריך מיקום. הוא נשאר בטלפון.</p><button class="btn2" data-act="nearme">המיקום שלי</button>'}
      ${me.length ? `<h3>מה קרה אחריכם</h3>${ul(me)}` : ''}${nw.length ? `<h3>חדש</h3>${ul(nw)}` : ''}${old.length ? `<h3>מה סיפרו כאן אחרים</h3>${ul(old)}` : ''}${me.length + nw.length + old.length ? '<button class="btn2" data-act="newsshare">לשלוח לחברים מה חדש</button>' : c ? '<p class="note"><b>עוד אין כאן עדכונים.</b> מי שמוסיף ראשון תמונה או דיווח, כולם רואים אותו.</p>' : ''}${misTop()}
      <p class="note">התמונות והדיווחים הם של משתמשים. תמונה עולה אחרי אישור שלנו. לא בדקנו אותם בשטח.</p>`;
    if (!still) { LS.set('masei.news', nwList().map(x => ({ ...x, u: 0 }))); snap(wide() ? 'half' : 'full'); view.scrollTop = 0; }
  }
  const repImgOf = x => { const q = srvData().reps.find(y => y.id === x.key); return q && REP[q.k] ? repImg(q.k) : kindIcon('danger'); };
  function newsGo(i) {
    const x = nwL[i]; if (!x) return; if (/pt$/.test(x.k)) { const u = srvData().pts.find(q => q.id === x.key); return u && okU(u) ? openPlace({ name: u.name, kind: 'user', p: u.p, u, stay: true, from: 'news' }) : toast('זה כבר לא במפה.'); }
    if (/rep$/.test(x.k)) { const m = state.reports.find(q => q.id === x.key), k = m ? repKey(m) : 'a' + x.key; if (!repFind(k)) return toast('הדיווח הזה כבר ירד.'); map.easeTo({ center: x.p, zoom: Math.max(13, map.getZoom()), duration: 500, padding: pad() }); return repOpen(k); }
    if (/pass$/.test(x.k)) { const q = nwName(x.key); return q ? q.rid ? openRoute(q.rid) : openPlace({ name: q.name, kind: q.kind, p: q.p, from: 'news' }) : toast('הדרך הזאת לא נמצאה במפה.'); } if (x.k === 'go') return goOpen(x.key);
  }
  function newsShare() { const L = nwL.filter(x => !/rep$/.test(x.k) || repFind('a' + x.key)).slice(0, 5); if (!L.length) return; srvCount('share'); sendText('מה חדש בשטח', `מה חדש בשטח, לפי משתמשי מסעי:\n${L.map(x => `• ${x.n}: ${nwMe(x) ? (x.k === 'me-pt' ? 'הוספנו למפה' : 'עדכון חדש') : x.s}`).join('\n')}\n\nלראות על המפה, ולהוסיף תמונה משלכם:\n${APP_URL}`); }

  // ---------- we said when we would be back (0.38): the hour that was sent home is kept on this phone, and he is reminded to say that he is back
  const thSaid = () => { const x = LS.get('masei.thsaid', null); return x && +x.back > 0 && Date.now() < +x.back + 36 * 36e5 && Date.now() > +x.t ? x : null; };
  function thCard() { const x = thSaid(); if (!x || Date.now() < +x.back - 9e5) return ''; return `<div class="how" style="margin:0 0 10px"><b>אמרתם בבית: עד ${HM(new Date(+x.back))}</b><p>${esc(x.n)}. חזרתם? הודעה אחת, ולא דואגים לכם.</p><div class="two"><button class="cta" data-act="backhome">חזרנו, להודיע</button><button class="btn2" data-act="thmore">מתעכבים</button></div></div>`; }
  function thMore() { const x = thSaid(); if (!x) return home(); const b = thRound(new Date(Math.max(Date.now(), +x.back) + 36e5), 15); LS.set('masei.thsaid', { ...x, back: +b, w: 0 }); pushBack(+b); sendText('מתעכבים', `הכול בסדר, מתעכבים. מודיעים עד ${thDay(b)}.\nאם לא שמעתם ממני עד אז, מתקשרים אליי. אין תשובה? משטרה 100.`); if (cur === home) { homeStay = true; home(); } }
  function thTick() { const x = thSaid(); if (!x || x.w || REST.on || Date.now() < +x.back - 9e5 || !(state.nav && state.nav.gps || state.rec) || !$('#toast').hidden) return; LS.set('masei.thsaid', { ...x, w: 1 }); toast(`אמרתם בבית: עד ${HM(new Date(+x.back))}. מתעכבים? מי שלא נוהג מודיע.`, 9000); }

  // ---------- one question at the end of a drive (0.38), about what is really missing on the way that was just driven
  async function tripAsk(tr) {
    if (!SRV || FRAMED || REST.on) return; const g = trkOf(tr.id); if (!g) return; await Promise.all([ensureIdx(), ensureTerrain(), ensureLn(), ensureSp()].map(x => Promise.resolve(x).catch(() => 0))); const b = $('#tripAsk'); if (!b || state.trip !== tr || !misOk()) return; const t = makeRoute('x', 'x', g.map(q => [q[0], q[1]])); if (t.km < 0.5) return;
    const near = misFind(t.flat[t.flat.length >> 1], t).filter(x => x.t === 'pic').map(x => ({ x, d: project(t, x.p).d })).filter(q => q.d < 300).sort((a, c) => (NSK[c.x.kind] || 0) - (NSK[a.x.kind] || 0) || a.d - c.d)[0];
    if (near && CAN_MEDIA) { tripPl = near.x; b.innerHTML = `<div class="how"><b>צילמתם ליד ${esc(dn(near.x.name, near.x.kind))}?</b><p>עברתם שם, ועוד אין לו תמונה במפה. תמונה אחת שלכם, ואחרי אישור היא מופיעה לכולם.</p><button class="cta" data-act="trippic">לבחור תמונה</button></div>`; }
  }
  let tripPl = null; const tripPic = () => { if (!tripPl) return; openPlace({ name: tripPl.name, kind: tripPl.kind, p: tripPl.p }); misShoot(); };

  function rtPtsHTML(r) {
    const ps = ptsOf(r).filter(q => !STOP[q.x.st]);
    return `<h3>נקודות במסלול${ps.length ? ` <small>${plural(ps.length, 'נקודה אחת', 'נקודות')}</small>` : ''}</h3>
      ${ps.length ? `<ul class="list">${ps.map(({ x, s, d }) => `<li><button class="row" data-pt="${esc(x.id)}">${kindIcon('mine')}<span><b>${esc(x.name || 'נקודה במסלול')}</b><small>ק"מ ${fmtKm(s / 1000)} במסלול${d > 150 ? ' · ' + fmtD(d / 1000) + ' מהקו' : ''}${x.note ? ' · ' + esc(x.note.slice(0, 50)) : ''}${x.media && x.media.length ? ' · ' + plural(x.media.length, 'קובץ אחד', 'קבצים') : ''}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`
        : '<p class="note">עוד אין נקודות במסלול הזה. מסמנים חניה, תצפית, מעבר קשה או כל מקום אחר: בוחרים מקום על המפה, או שומרים בלחיצה אחת בזמן הנסיעה.</p>'}
      <button class="btn2" data-act="rtpt">הוספת נקודה במסלול</button>`;
  }
  function pickBar() {                               // the sheet steps aside, and the next tap on the map is the point
    if (state.pick && state.pick.rep) { const x = repFind(state.pick.rep); if (!x) { state.pick = null; return home(); } cur = pickBar; view.innerHTML = `<div class="pickbar"><div><b>נוגעים במפה, במקום הנכון</b><small>הדיווח: ${REP[x.kind][2]}</small></div><button class="btn2" data-act="pickx">ביטול</button></div>`; return snap('peek'); }
    if (state.pick && state.pick.pt) { const x = state.pts.find(q => q.id === state.pick.pt); if (!x) { state.pick = null; return home(); } cur = pickBar; view.innerHTML = `<div class="pickbar"><div><b>נוגעים במפה, במקום הנכון</b><small>${esc(x.name || 'נקודה שלי')}</small></div><button class="btn2" data-act="pickx">ביטול</button></div>`; return snap('peek'); }
    const r = state.pick && state.routes.find(q => q.id === state.pick.rid); if (!r) { state.pick = null; return home(); }
    cur = pickBar;
    view.innerHTML = `<div class="pickbar"><div><b>נוגעים במפה, במקום של ${state.pick.st ? STOP[state.pick.st][1] : 'הנקודה'}</b><small>תישמר במסלול: ${esc(r.name)}</small></div><button class="btn2" data-act="pickx">ביטול</button></div>
      <p class="sub" style="margin:8px 0 0">אפשר להזיז ולהגדיל את המפה לפני הנגיעה.</p>`;
    snap('peek');
  }
  function repAhead(n) {                             // reports on this route: said once, some 400 metres before; and once passed, someone else's is asked about
    n.repSaid = n.repSaid || new Set(); if (!n.reps || Date.now() - n.repsT > 30000) { n.repsT = Date.now(); for (const x of state.reports) if (n.gps && BLOCKS[x.kind] && !x.by && hav(state.pos, x.p) < 900) { const q = project(n.r, x.p); if (q.d < 40 && n.s - q.s > 120) x.by = 1; } /* he reported it and drove past it: for him it is no block */ n.reps = repsNow().filter(x => x.all || Date.now() - x.t > 18e5).map(x => ({ x, k: repKey(x), ...project(n.r, x.p) })).filter(q => q.d < 60); }
    const a = n.reps.find(q => q.s > n.s + 30 && q.s - n.s < 450 && !n.repSaid.has(q.k));
    if (a) { n.repSaid.add(a.k); const w = REP[a.x.kind][2]; toast(`בעוד ${fmtD((a.s - n.s) / 1000)}: ${w}. ${a.x.all ? 'דיווח של משתמש' : 'דיווח שלכם'}, ${repAgo(a.x.t)}.`, 7000); say(`בעוד ${mSay(a.s - n.s)}, ${a.x.all ? 'דיווח של משתמש: ' : ''}${w}.`); }
    if (!n.gps || state.strip) return; const voted = LS.obj('masei.repvote'), z = n.reps.find(q => q.x.all && q.x.id && voted[q.x.id] == null && n.s - q.s > 25 && n.s - q.s < 200 && !n.repSaid.has('?' + q.k)); if (z) { n.repSaid.add('?' + z.k); stripSet({ t: 'ask', k: z.k }, 15000); }
  }
  function ptAhead(n) {                              // a point of the route that is coming up: shown and said once, a little before it
    const now = Date.now(); if (now - (n.ptT || 0) < 600) return; n.ptT = now; repAhead(n); misAhead(n); callAhead();
    const ps = ptsOf(n.r); if (!ps.length) return;
    n.ptSaid = n.ptSaid || new Set();
    const a = ps.find(q => q.d < 200 && q.s > n.s + 20 && q.s - n.s < 250 && !n.ptSaid.has(q.x.id)); if (!a) return;
    n.ptSaid.add(a.x.id);
    toast(`בעוד ${fmtD((a.s - n.s) / 1000)}: ${a.x.name || 'נקודה במסלול'}`, 6000);
    say(`בעוד ${mSay(a.s - n.s)}, ${a.x.name || 'נקודה במסלול'}.`);
  }
  function ptFormHTML(pl, x) {
    return `<div class="ptform"><label class="lbl" for="ptName">שם הנקודה</label><input class="field" id="ptName" maxlength="60" value="${esc(x ? x.name : pl.name || '')}" placeholder="למשל: חניה טובה ללילה">
      ${(x ? x.rid : pl.rid) ? (st => `<span class="lbl">סוג העצירה</span><div class="opts">${Object.entries(STOP).map(([k, v]) => `<button class="opt${st === k ? ' on' : ''}" type="button" data-st="${k}" aria-pressed="${st === k}">${v[0]} ${v[1]}</button>`).join('')}</div><label class="lbl minrow" for="ptMin"${st && st !== 'sleep' ? '' : ' hidden'}>כמה דקות <input class="field" id="ptMin" type="number" inputmode="numeric" min="0" max="600" value="${st ? (x && Number.isFinite(x.min) ? x.min : STOP[st][2]) : 15}"></label>`)(STOP[x ? x.st : pl.st] ? (x ? x.st : pl.st) : '') : ''}
      <label class="lbl" for="ptNote">הערה (לא חובה)</label><textarea class="field" id="ptNote" rows="2" maxlength="400" placeholder="מה יש כאן, ומה חשוב לדעת">${esc(x ? x.note || '' : '')}</textarea>
      <div class="two"><button class="cta" data-act="ptsave">שמירה</button><button class="btn2" data-act="ptcancel">ביטול</button></div></div>`;
  }
  function ptBoxHTML(pl) {                           // the part of a place card that belongs to "my points"
    const x = pl.sid ? state.pts.find(q => q.id === pl.sid) : ptNear(pl.p); if (x) pl.sid = x.id;
    if (pl.form) return ptFormHTML(pl, x);
    if (!x) return `<button class="btn2" data-act="ptform">שמירה בנקודות שלי</button>`;
    const own = x.rid && state.routes.find(q => q.id === x.rid), open = !x.rid && state.sel && state.routes.find(q => q.id === state.sel);
    const rt = own ? `<p class="sub">נקודה במסלול "${esc(own.name)}", ק"מ ${fmtKm(ptOn(own, x).s / 1000)}.</p>` : '';
    const rtBtn = x.rid ? `<button class="btn2 quiet" data-act="ptroute">הוצאה מהמסלול</button>` : open ? `<button class="btn2" data-act="ptroute">הוספה למסלול: ${esc(open.name.slice(0, 30))}</button>` : '';
    return `${rt}${x.note ? `<p class="lead2">${esc(x.note)}</p>` : ''}<div id="ptMedia" class="media"></div>
      <div class="two">${CAN_MEDIA ? '<button class="btn2" data-act="ptphoto">תמונה או סרטון</button>' : ''}<button class="btn2" data-act="ptform">עריכה</button></div>
      ${pubHTML(x)}${rtBtn}<button class="btn2 quiet" data-act="ptmove">הזזה במפה</button><button class="btn2 quiet" data-act="ptdel">מחיקה מהנקודות שלי</button><input id="ptFile" type="file" accept="image/*,video/*" hidden>`;
  }
  async function ptMediaShow(pl) {                   // the saved photos and clips of a point, from the device's own storage
    const box = $('#ptMedia'), x = pl.sid && state.pts.find(q => q.id === pl.sid); if (!box || !x || !CAN_MEDIA || !(x.media || []).length) return;
    const c = await caches.open(MEDIA), out = [];
    for (const m of x.media) { const r = await c.match(m.k); if (!r) continue; const u = URL.createObjectURL(await r.blob()); out.push(`<figure>${m.v ? `<video src="${u}" controls playsinline preload="metadata"></video>` : `<img src="${u}" alt="תמונה של הנקודה" loading="lazy">`}<button class="mini" data-act="ptmdel" data-k="${esc(m.k)}" aria-label="הסרת ${m.v ? 'הסרטון' : 'התמונה'}">הסרה</button></figure>`); }
    if (state.place === pl && $('#ptMedia')) $('#ptMedia').innerHTML = out.join('');
  }
  function shrink(file) {                            // a photo is redrawn at 1600 px: smaller, and without the location and device details that cameras write into the file
    return new Promise(res => { const img = new Image(), u = URL.createObjectURL(file);
      img.onload = () => { const k = Math.min(1, 1600 / Math.max(img.width, img.height)), c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
        c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(u); c.toBlob(b => res(b || file), 'image/jpeg', 0.84); };
      img.onerror = () => { URL.revokeObjectURL(u); res(file); }; img.src = u; });
  }
  async function ptAddFile(pl, file) {
    const x = pl.sid && state.pts.find(q => q.id === pl.sid); if (!x || !file || !CAN_MEDIA) return;
    const video = /^video\//.test(file.type); if (!video && !/^image\//.test(file.type)) return toast('אפשר לצרף תמונה או סרטון.');
    if (video && file.size > 60e6) return toast('הסרטון גדול מדי. עד 60 מ"ב, כחצי דקה של צילום.');
    if ((x.media || []).length >= 6) return toast('עד שישה קבצים לנקודה.');
    try {
      const blob = video ? file : await shrink(file), k = `media/${x.id}/${Date.now()}`;
      await (await caches.open(MEDIA)).put(k, new Response(blob, { headers: { 'content-type': blob.type || (video ? 'video/mp4' : 'image/jpeg') } }));
      x.media = (x.media || []).concat([{ k, v: video ? 1 : 0, t: blob.type || '' }]); savePts();
      try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) { /* the browser decides */ }
      if (state.place === pl) openPlace(pl, true);
    } catch (e) { toast('הקובץ לא נשמר. ייתכן שאין מספיק מקום במכשיר.'); }
  }
  async function ptShareFiles(pl) {                  // the point's first files go out with the share text, where the phone allows it
    const x = pl.sid && state.pts.find(q => q.id === pl.sid); if (!x || !CAN_MEDIA || !(x.media || []).length || !navigator.canShare) return null;
    try { const c = await caches.open(MEDIA), files = [];
      for (const m of x.media.slice(0, 3)) { const r = await c.match(m.k); if (r) { const b = await r.blob(); files.push(new File([b], m.v ? 'masei.mp4' : 'masei.jpg', { type: b.type })); } }
      return files.length && navigator.canShare({ files }) ? files : null; } catch (e) { return null; }
  }
  // ---------- a camera inside the drive (0.30): the guidance goes on above the picture, and each photo or clip stays where it was taken. Only on this phone, until the user asks to share and the administrator says yes.
  var CAN_CAM = CAN_MEDIA && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  var CAMI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="s" d="M4 8.500h3.200L8.800 6h6.400l1.600 2.500H20V18H4z"/><circle class="s" cx="12" cy="13" r="3.200"/></svg>';
  let cam = null;
  function camClose() { const c = cam; if (!c) return; cam = null; clearInterval(c.tick); clearTimeout(c.stop); if (c.mr && c.mr.state !== 'inactive') { c.mr.onstop = null; try { c.mr.stop(); } catch (e) { /* it ended */ } } if (c.st) c.st.getTracks().forEach(t => t.stop()); if (c.mic) c.mic.getTracks().forEach(t => t.stop()); c.box.remove(); const b = document.querySelector('#navFabs [data-act=cam]') || view.querySelector('[data-act=cam]'); if (b) b.focus({ preventScroll: true }); }
  async function camOpen() {
    if (cam || !CAN_CAM || !(state.nav && state.nav.gps || state.rec)) return; if (!state.pos) return toast('מחכים למיקום, ואז מצלמים.');
    const box = document.createElement('div'); box.id = 'cam'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'צילום מהדרך');
    box.innerHTML = `<video playsinline muted autoplay></video><p class="cnav" id="camNav"></p><p class="cmsg" id="camMsg" role="status">מצלם מי שיושב ליד הנהג.</p><div class="cbar"><button id="camX">חזרה למפה</button><button id="camS" class="shot" aria-label="צילום תמונה"></button><button id="camV">סרטון</button></div>`; document.body.append(box); cam = { box }; const c = cam, v = box.querySelector('video'), msg = t => { const e = $('#camMsg'); if (e) e.innerHTML = t; };
    const nav = () => { const a = $('#navTop'), e = $('#camNav'); if (e) e.textContent = state.nav && a && !a.hidden ? a.innerText.replace(/\s+/g, ' ').trim().slice(0, 90) : ''; if (!state.nav && !state.rec) camClose(); }; nav(); c.tick = setInterval(nav, 1000); $('#camX').onclick = camClose; $('#camX').focus({ preventScroll: true });
    try { const st = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1080 } }, audio: false }); if (cam !== c) return st.getTracks().forEach(t => t.stop()); c.st = st; v.srcObject = st; await v.play().catch(() => { /* it plays by itself */ }); } catch (e) { if (cam === c) camClose(); return toast(e && e.name === 'NotAllowedError' ? 'אין הרשאה למצלמה. מאשרים אותה בהגדרות הטלפון או הדפדפן.' : 'המצלמה לא נפתחה. ייתכן שאפליקציה אחרת משתמשת בה.', 5200); }
    const saved = x => msg(`נשמר במקום שבו צולם, רק אצלכם. ${SRV ? `<button id="camUp">לשתף עם כולם, אחרי אישור</button>` : ''}`) || ($('#camUp') && ($('#camUp').onclick = () => { camShare(x.id); msg('נשלח לאישור. בלי קליטה זה יוצא לבד אחר כך.'); }));
    $('#camS').onclick = async () => { if (c.busy || !v.videoWidth || c.mr) return; c.busy = 1; const k = Math.min(1, 1600 / Math.max(v.videoWidth, v.videoHeight)), q = document.createElement('canvas'); q.width = Math.round(v.videoWidth * k); q.height = Math.round(v.videoHeight * k); q.getContext('2d').drawImage(v, 0, 0, q.width, q.height); box.classList.add('flash'); setTimeout(() => box.classList.remove('flash'), 160); buzz(30);
      const b = await new Promise(z => q.toBlob(z, 'image/jpeg', .86)), x = b && await camSave(b, 0); c.busy = 0; if (cam === c) x ? saved(x) : msg('לא נשמר. ייתכן שאין מקום בטלפון.'); };
    const bv = $('#camV'); if (!window.MediaRecorder) { bv.style.visibility = 'hidden'; return; }
    bv.onclick = async () => {
      if (c.mr) { if (c.mr.state !== 'inactive') c.mr.stop(); return; } if (c.busy) return; c.busy = 1; try { c.mic = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (e) { c.mic = null; } c.busy = 0; if (cam !== c) { if (c.mic) c.mic.getTracks().forEach(t => t.stop()); return; }
      const ty = ['video/mp4', 'video/webm;codecs=vp8,opus', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t)), ch = [], at = state.pos.slice(); try { c.mr = new MediaRecorder(new MediaStream([...c.st.getVideoTracks(), ...(c.mic ? c.mic.getAudioTracks() : [])]), Object.assign({ videoBitsPerSecond: 4e6 }, ty ? { mimeType: ty } : {})); } catch (e) { c.mr = null; return msg('הטלפון הזה לא מצלם סרטון מכאן. אפשר תמונות.'); }
      c.mr.ondataavailable = e => { if (e.data && e.data.size) ch.push(e.data); }; c.mr.onstop = async () => { clearTimeout(c.stop); const m = String(c.mr.mimeType || ty || 'video/mp4').split(';')[0]; c.mr = null; if (c.mic) c.mic.getTracks().forEach(t => t.stop()); c.mic = null; box.classList.remove('rec'); bv.textContent = 'סרטון'; const x = ch.length && await camSave(new Blob(ch, { type: m }), 1, at); if (cam === c) x ? saved(x) : msg('הסרטון לא נשמר.'); };
      c.mr.start(1000); box.classList.add('rec'); bv.textContent = 'עצירה'; msg('מצלם סרטון, עד 30 שניות.'); c.stop = setTimeout(() => { if (c.mr && c.mr.state !== 'inactive') c.mr.stop(); }, 30000);
    };
  }
  async function camSave(b, v, at) {                 // close to the last one in place and in time: the same point; otherwise a point of its own
    const p = at || state.pos; if (!p) return null; const n = state.nav, now = Date.now(); let x = state.pts.find(q => q.cam && now - q.t < 180000 && hav(q.p, p) < 60 && !q.pub && (q.media || []).length < 6);
    try { const nw = !x; if (nw) x = { id: 'c' + now.toString(36) + hex(2), name: (misAt(p) || { name: v ? 'סרטון מהדרך' : 'צילום מהדרך' }).name, note: '', p: [+(+p[0]).toFixed(6), +(+p[1]).toFixed(6)], t: now, cam: 1, media: [] }; if (nw && n) x.rid = (n.first || n.main || n.r).id;
      const k = `media/${x.id}/${now}`; await (await caches.open(MEDIA)).put(k, new Response(b, { headers: { 'content-type': b.type } })); x.media = (x.media || []).concat([{ k, v, t: b.type }]); if (nw) state.pts.push(x); savePts(); try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) { /* the browser decides */ } return x; } catch (e) { return null; }
  }
  function camShare(id) { const x = state.pts.find(q => q.id === id); if (!x || x.pub) return; srvCount('pic'); x.pub = { by: (REG() || {}).name || '' }; ptPush(x).then(k => { if (!cam && !state.nav) toast(k ? 'נשלח לאישור. עד אז זה רק אצלכם.' : k === null ? 'השרת לא קיבל את זה.' : 'אין קליטה. זה יישלח לבד כשתהיה.', 4600); if (state.trip && cur !== home) camPics(state.trip); }); }
  const camOf = tr => state.pts.filter(x => x.cam && x.t >= tr.t0 && x.t <= tr.t0 + tr.min * 60000 + 120000 && (x.media || []).length), camHTML = tr => camOf(tr).length ? '<h3>מה שצילמתם בדרך</h3><div id="camPics" class="cpics"></div>' : '';
  async function camPics(tr) {
    const e = $('#camPics'); if (!e || !CAN_MEDIA) return; const c = await caches.open(MEDIA), out = [];
    for (const x of camOf(tr).slice(0, 24)) for (const m of x.media.slice(0, 1)) { const q = await c.match(m.k); if (!q) continue; const u = URL.createObjectURL(await q.blob()); out.push(`<figure><button data-pt="${esc(x.id)}" aria-label="פתיחת הצילום">${m.v ? `<video src="${u}" muted playsinline preload="metadata"></video>` : `<img src="${u}" alt="צילום מהדרך">`}</button>${x.media.length > 1 ? `<i>${x.media.length}</i>` : ''}${!SRV ? '' : x.pub ? `<small>${srvData().pts.some(z => z.id === x.pub.id) ? 'מוצג לכולם' : 'מחכה לאישור'}</small>` : `<button class="mini" data-act="camshare" data-v="${esc(x.id)}">לשתף עם כולם</button>`}</figure>`); }
    if ($('#camPics') === e) e.innerHTML = out.join('');
  }

  function ptsView() {
    cur = ptsView;
    view.innerHTML = backTo() + `<h2>הנקודות שלי</h2><p class="sub">${keepLine()} מה ששיתפתם מסומן בכרטיס של הנקודה.</p><ul class="list">${state.pts.map(x => `<li><button class="row" data-pt="${esc(x.id)}">${kindIcon('mine')}<span><b>${esc(x.name || 'נקודה שלי')}</b><small>${x.rid && state.routes.find(q => q.id === x.rid) ? 'במסלול ' + esc(state.routes.find(q => q.id === x.rid).name.slice(0, 26)) + ' · ' : ''}${esc((x.note || '').slice(0, 70)) || new Date(x.t).toLocaleDateString('he-IL')}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }

  // ---------- points that users put on everyone's map (0.14): the words at once, photos and clips after the administrator approved them ----------
  // The point stays on this device; its copy on the nonprofit's server is changed and removed with a key that only this device holds (x.pub).
  const PUB_T = /^(image\/(jpeg|png|webp)|video\/(mp4|quicktime|webm))$/, pubBusy = new Set();
  const okU = u => u && typeof u.id === 'string' && /^[0-9a-f]{10}$/.test(u.id) && typeof u.name === 'string' && okP(u.p) && inMap(u.p);
  const usrPts = () => { const mine = new Set(state.pts.map(x => x.pub && x.pub.id).filter(Boolean)), c = state.crew && crewLive(state.crew) ? state.crew.pts || [] : []; return (state.opts.users === false ? [] : srvData().pts).concat(c).filter(u => okU(u) && !mine.has(u.id)); };
  const usrMarks = new Map();
  function usrDraw() {                               // near the middle of the screen, and only from a zoom at which single points can be told apart
    const z = map.getZoom(), c = map.getCenter().toArray(), bd = map.getBounds(), all = z < 8.5 ? [] : usrPts().filter(u => bd.contains(u.p)).map(u => [hav(c, u.p), u]).sort((a, b) => a[0] - b[0]).slice(0, 60).map(x => x[1]), ids = new Set(all.map(u => u.id));
    for (const [id, m] of usrMarks) if (!ids.has(id)) { m.remove(); usrMarks.delete(id); }
    for (const u of all) if (!usrMarks.has(u.id)) {
      const d = document.createElement('button'); d.className = 'mypin usr'; d.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 22s7-6.700 7-12a7 7 0 0 0-14 0c0 5.300 7 12 7 12z"/><circle cx="12" cy="10" r="2.600"/></svg>';
      d.addEventListener('click', ev => { ev.stopPropagation(); if (!state.nav && !state.plan && !document.body.classList.contains('rest')) openUsr(u.id, 'home'); });
      usrMarks.set(u.id, mark(d, u.p, 'נקודה של משתמש: ' + u.name, { anchor: 'bottom' })); d.removeAttribute('role');
    }
  }
  const openUsr = (id, from) => { const u = usrPts().find(x => x.id === id); if (u) openPlace({ name: u.name, kind: 'user', p: u.p, u, stay: true, from: from || (state.sel ? 'route' : 'home') }); };
  const usrWhen = u => { const m = /^(\d{4})-(\d\d)$/.exec(u.m || ''); return m ? +m[2] + '.' + m[1] : ''; };
  function usrHTML(u) {
    const med = (Array.isArray(u.med) ? u.med : []).filter(m => m && /^[0-9a-f]{8}$/.test(m.n)).map(m => { const s = `${SRV}/m/${u.id}/${m.n}`; return m.v ? `<video src="${s}" controls playsinline preload="metadata"></video>` : `<img src="${s}" alt="תמונה של הנקודה" loading="lazy">`; }).join('');
    return `${u.note ? `<p class="lead2">${esc(u.note)}</p>` : ''}${med ? `<div class="media net">${med}</div>` : ''}<p class="sub">${u.by ? 'הוסיף: ' + esc(u.by) : 'הוסיף משתמש של מסעי'}${usrWhen(u) ? ', ' + usrWhen(u) : ''}. לא נבדק בשטח.</p>${SRV ? (strs('masei.flag').includes(u.id) ? '<p class="note">סימנתם שזה לא נכון. תודה.</p>' : '<button class="btn2 quiet" data-act="usrflag">זה לא נכון, או כבר לא קיים</button>') : ''}`;
  }
  view.addEventListener('error', e => { const m = e.target; if (m && m.closest && m.closest('.media.net')) m.remove(); }, true);     // a photo that cannot come now (no reception) leaves no broken frame
  function usrOnRoute(r) {
    const a = usrPts().map(u => { const pr = project(r, u.p); return { u, s: pr.s, d: pr.d }; }).filter(x => x.d < 300).sort((p, q) => p.s - q.s).slice(0, 12);
    return a.length ? `<h3>מה משתמשים סימנו כאן <small>${plural(a.length, 'נקודה אחת', 'נקודות')}</small></h3><ul class="list">${a.map(({ u, s }) => usrRow(u, `ק"מ ${fmtKm(s / 1000)} במסלול`)).join('')}</ul>` : '';
  }
  function repsOnRoute(r) {
    const a = repsNow().map(x => ({ x, ...project(r, x.p) })).filter(q => q.d < 100).sort((p, q) => p.s - q.s).slice(0, 8);
    return a.length ? `<h3>דיווחים מהדרך</h3><ul class="list">${a.map(({ x, s }) => `<li><div class="row"><i class="ki" style="background-image:url(${drawIcon(REP[x.kind][0], REP[x.kind][1]).toDataURL()})"></i><span><b>${REP[x.kind][2]}</b><small>ק"מ ${fmtKm(s / 1000)} במסלול · ${repAgo(x.t)} · ${x.all ? 'דיווח של משתמש, לא נבדק' : 'דיווח שלכם'}</small></span></div></li>`).join('')}</ul>` : '';
  }
  const usrRow = (u, sub) => `<li><button class="row" data-act="usr" data-id="${u.id}">${kindIcon('user')}<span><b>${esc(u.name)}</b><small>${[sub, u.note ? esc(u.note.slice(0, 50)) : '', (u.med || []).length ? plural(u.med.length, 'קובץ אחד', 'קבצים') : ''].filter(Boolean).join(' · ')}</small></span><span class="chev">‹</span></button></li>`;
  function pubHTML(x) {                              // the part of "my point" that says whether others see it
    if (!SRV) return ''; const P = x.pub; if (!P) return '<p class="note"><b>שמור רק אצלכם.</b></p><button class="btn2" data-act="ptpub">לשתף עם כולם, אחרי אישור</button>';
    const n = (x.media || []).filter(m => !m.n).length, cr = P.trip && crews().find(c => c.id === P.trip), who = P.trip ? 'למשתתפי הטיול' + (cr ? ' "' + esc(cr.trip.name.slice(0, 40)) + '"' : '') : 'לכל משתמשי מסעי';
    return `<p class="note"><b>${P.off ? 'מנהל המערכת הסיר את הנקודה מהמפה של כולם.' : pubBusy.has(x.id) ? 'שולח…' : P.wait ? 'מחכה לקליטה, ותישלח לבד.' : !P.trip && P.id && !srvData().pts.some(q => q.id === P.id) ? 'נשלחה, ומחכה לאישור. עד אז היא רק אצלכם.' : 'הנקודה מוצגת ' + who + '.'}</b>${P.off ? '' : (x.media || []).some(m => m.n) ? ' תמונות וסרטונים מופיעים אחרי אישור.' : ''}${n && P.id && !P.wait ? ` ${plural(n, 'קובץ אחד עוד לא נשלח', 'קבצים עוד לא נשלחו')}.` : ''}</p>
      <div class="two">${P.off || pubBusy.has(x.id) ? '' : `<button class="btn2" data-act="ptpubgo">${P.wait ? 'לנסות עכשיו' : 'שליחת השינוי לאישור'}</button>`}<button class="btn2" data-act="ptunpub">הסרה מהמפה של כולם</button></div>`;
  }
  let pubTo = '';
  function pubView() {
    const pl = state.place, x = pl && state.pts.find(q => q.id === pl.sid); if (!x) return home(); cur = pubView;
    const live = crews().filter(crewLive), med = x.media || [], v = med.some(m => m.v); if (!live.some(c => c.id === pubTo)) pubTo = '';
    view.innerHTML = `<button class="back" data-act="ptcancel">› חזרה לנקודה</button><h2>לשתף עם כולם</h2>
      <p class="lead2"><b>${esc(x.name || 'נקודה')}</b>${x.note ? '<br>' + esc(x.note) : ''}${med.length ? '<br>' + plural(med.length, 'קובץ אחד', 'קבצים') : ''}</p>
      ${live.length ? `<h3>מי יראה?</h3><div class="seg wrap" role="radiogroup" aria-label="מי יראה?">${[['', 'כל משתמשי מסעי']].concat(live.map(c => [c.id, 'רק הטיול: ' + c.trip.name.slice(0, 34)])).map(o => `<button role="radio" aria-checked="${pubTo === o[0]}" class="${pubTo === o[0] ? 'on' : ''}" data-act="pubto" data-id="${o[0]}">${esc(o[1])}</button>`).join('')}</div>` : ''}
      ${regOk() && !pubTo ? `<p class="sub">מופיע בשם <b>${esc(REG().name)}</b>.</p>` : `<label class="lbl" for="pubBy">שם או כינוי שיופיע ליד הנקודה (לא חובה)</label><input class="field" id="pubBy" maxlength="30" autocomplete="off" value="${esc(String(LS.get('masei.nick', '') || '').slice(0, 30))}">`}
      <button class="cta" data-act="ptpubok">${pubTo ? 'הוספה לטיול' : 'שליחה לאישור'}</button>
      <p class="note">${pubTo ? 'רואים אותה רק מי שיש לו את הקישור לטיול.' : 'עד שמנהל המערכת מאשר, הנקודה רק אצלכם. אחרי האישור כולם רואים את השם, ההערה והמיקום שלה.'} תמונות וסרטונים מופיעים אחרי אישור של מנהל המערכת. לא נשלחים טלפון או המיקום שלכם עכשיו.${v ? ' בקובץ של סרטון עשוי להישמר גם המקום שבו צולם.' : ''}</p>
      <p class="note">מוסיפים רק מה שצילמתם בעצמכם, בלי אנשים שלא הסכימו. אפשר לערוך ולהסיר בכל זמן, מהטלפון הזה.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  const ptRedraw = x => { const pl = state.place; if (pl && pl.sid === x.id && document.getElementById('ptBox') && !pl.form) openPlace(pl, true); };
  async function ptPush(x) {                         // true: arrived; false: waits for reception; null: refused
    const P = x.pub; if (!P || pubBusy.has(x.id)) return false; pubBusy.add(x.id); P.wait = 1; savePts(); ptRedraw(x); let res = false;
    try {
      const files = [], keep = [], c = CAN_MEDIA && (x.media || []).length ? await caches.open(MEDIA) : null;
      for (const m of c ? x.media : []) { if (m.n) continue; const r = await c.match(m.k), b = r && await r.blob(), ct = b && String(b.type || m.t || '').split(';')[0]; if (!b || !PUB_T.test(ct)) continue; files.push({ ct, size: b.size }); keep.push([m, b.type === ct ? b : new Blob([b], { type: ct })]); }
      const j = await srvCall('/pt', Object.assign({ name: ((STOP[x.st] ? STOP[x.st][0] + ' ' : '') + (x.name || 'נקודה')).slice(0, 60), note: ((STOP[x.st] && x.st !== 'sleep' && x.min ? x.min + ' דקות. ' : '') + (x.note || '')).slice(0, 400), by: P.by || '', p: [+(+x.p[0]).toFixed(5), +(+x.p[1]).toFixed(5)], files }, P.trip ? { trip: P.trip } : {}, P.id ? { id: P.id, tok: P.tok } : {}, (P.rm || []).length ? { rm: P.rm } : {}));
      P.id = j.id; P.tok = j.tok; P.hold = j.wait ? 1 : 0; P.rm = []; savePts(); let all = true;
      for (let i = 0; i < keep.length; i++) { const up = j.up[i], fd = new FormData(); for (const k of Object.keys(up.fields)) fd.append(k, up.fields[k]); fd.append('file', keep[i][1]);
        try { const r = await fetch(up.url, { method: 'POST', body: fd, credentials: 'omit', referrerPolicy: 'no-referrer' }); if (!r.ok) throw 0; keep[i][0].n = up.n; savePts(); } catch (e) { all = false; P.rm.push(up.n); } }
      P.wait = all ? 0 : 1; res = all;
    } catch (e) { if (e.code === 410) { P.off = 1; P.wait = 0; res = null; } else if (e.code === 404 && P.id) { delete P.id; delete P.tok; (x.media || []).forEach(m => { delete m.n; }); } else if (e.code >= 400 && e.code < 500 && e.code !== 429 && e.code !== 408) { if (!P.id) delete x.pub; else P.wait = 0; res = null; } }
    pubBusy.delete(x.id); savePts(); if (res) srvPull(true); ptRedraw(x); return res;
  }
  async function ptUnpub(x) {
    const P = x.pub; if (!P) return true;
    if (P.id) try { await srvCall('/pt', { id: P.id, tok: P.tok, del: 1 }); } catch (e) { if (e.code !== 404) return false; }
    delete x.pub; (x.media || []).forEach(m => { delete m.n; }); savePts(); return true;
  }
  async function pubFlush() { for (const x of state.pts.filter(q => q.pub && q.pub.wait && !q.pub.off)) if (!(await ptPush(x))) break; }

  // ---------- a trip together (0.14): one link for everyone; prepared at home, readable without reception ----------
  const CREW_ROLE = { d: 'נוהג', n: 'מנווט', p: 'נוסע' }, RESP = '⚠️ ההשתתפות באחריות המשתתף בלבד. העמותה ומובילי הטיול אינם אחראים לכל נזק שייגרם.',
    RESP_HARD = '⚠️ חשוב: מסלול זה מאתגר ומתאים לבעלי ניסיון נהיגת שטח. נדרש רכב 4X4 עם הגבהות, מיגונים והילוך כוח. העמותה ומובילי הטיול אינם אחראים על כל נזק שייגרם.';
  const okCrew = c => c && /^[0-9a-f]{12}$/.test(c.id) && c.trip && typeof c.trip === 'object' && typeof c.trip.name === 'string' && /^\d{4}-\d\d-\d\d$/.test(c.trip.date);
  const crews = () => LS.arr('masei.crew').filter(okCrew);
  const crewKeep = c => LS.set('masei.crew', [c].concat(crews().filter(x => x.id !== c.id)).slice(0, 12));
  const crewIn = t => Math.round((Date.parse(t.date) - Date.parse(new Date().toLocaleDateString('en-CA', { timeZone: TZ }))) / 864e5), crewDays = t => Math.max(1, Math.min(10, +t.days || 1));
  const crewLive = c => okCrew(c) && crewIn(c.trip) + crewDays(c.trip) + 1 > 0;          // until two days after it ends
  const crewWhen = t => { const n = crewIn(t); return n > 2 ? `בעוד ${n} ימים` : n === 2 ? 'בעוד יומיים' : n === 1 ? 'מחר' : n > -crewDays(t) ? (n === 0 ? 'היום' : 'היום ה-' + (1 - n) + ' של הטיול') : 'הסתיים'; };
  const crewDate = t => { const a = new Date(t.date + 'T12:00:00Z'), f = d => d.toLocaleDateString('he-IL', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'numeric' }); return f(a) + (crewDays(t) > 1 ? ' עד ' + f(new Date(+a + (crewDays(t) - 1) * 864e5)) : ''); };
  const L = (v, n) => (Array.isArray(v) ? v : []).filter(x => typeof x === 'string').slice(0, n);
  const crewResp = t => t.hard ? RESP_HARD : RESP, crewUrl = c => APP_URL + '#trip=' + c.id;
  async function crewPull(id, key) {
    const j = await srvCall('/trip?id=' + id), old = crews().find(x => x.id === id) || { id }; if (!okCrew({ id, trip: j.trip })) throw new Error('trip');
    const c = Object.assign({}, old, { trip: j.trip, people: (Array.isArray(j.people) ? j.people : []).filter(p => p && typeof p.name === 'string'), pts: (Array.isArray(j.pts) ? j.pts : []).filter(okU), t: Date.now() }, key ? { key } : {}); crewKeep(c); return c;
  }
  const crewPatch = (id, me) => { const f = crews().find(x => x.id === id); if (f) { f.me = me; crewKeep(f); } if (state.crew && state.crew.id === id) state.crew.me = me; };      // only this line changes: ticks made meanwhile stay
  async function crewMeSend(c) {                     // this participant's own line; with no reception it waits
    const m = c.me; if (!m) return false; m.wait = 1; crewPatch(c.id, m);
    try { const j = await srvCall('/trip/me', Object.assign({ id: c.id, name: m.name, veh: m.veh || '', role: m.role || '', ready: m.ready ? 1 : 0 }, m.pid ? { pid: m.pid, tok: m.tok } : {})); m.pid = j.pid; m.tok = j.tok; m.wait = 0; crewPatch(c.id, m); return true; }
    catch (e) { if (e.code === 403 || e.code === 404) { delete m.pid; delete m.tok; } crewPatch(c.id, m); return e.code === 400 ? null : false; }
  }
  async function crewFlush() { for (const c of crews()) if (c.me && c.me.wait && crewLive(c)) await crewMeSend(c); }
  async function crewOpen(id, key) {
    if (!SRV) return toast('דף הטיול נפתח בכתובת של מסעי עצמה.'); if (state.nav || state.rec || state.plan) return;
    readyAsk(); let c = crews().find(x => x.id === id); const had = !!c; if (c) { state.crew = c; crewView(); } else toast('פותחים את הטיול…', 3000);
    try { if (c && c.me && c.me.wait) await crewMeSend(c); c = await crewPull(id, key); state.crew = c; usrDraw(); if (cur === crewView || !had) {      // whoever already went on to another screen stays there
      if (!state.nav && !state.rec && !state.plan) { const y = cur === crewView ? view.scrollTop : 0; crewView(); view.scrollTop = y; } } }
    catch (e) { if (e.code === 404) { if (c) { LS.set('masei.crew', crews().filter(x => x.id !== id)); state.crew = null; if (cur === crewView) home(); } toast('הטיול הזה לא קיים יותר. מבקשים קישור חדש ממי שמארגן.', 6000); } else if (!c) toast('כדי לפתוח את הטיול בפעם הראשונה צריך קליטה. אחר כך הוא נפתח גם בלי.', 7000); }
  }
  const crewR = c => ({ id: 'trip:' + c.id, bbox: [[34, Math.min(...c.trip.lat)], [36, Math.max(...c.trip.lat)]] }), crewHasMap = c => Array.isArray(c.trip.lat) && c.trip.lat.length === 2 && c.trip.lat.every(x => x > 29 && x < 33.6);
  const crewRoute = l => l.startsWith('t=') ? state.routes.find(r => r.id === l.slice(2)) : state.routes.find(r => r.id === linkId(l.slice(2)) || crewL(r) === l);
  function crewL(r) { if (r._cl !== undefined) return r._cl; const m = /#((?:t|r)=\S+)/.exec(routeLinkText(r) || ''); return (r._cl = m ? m[1] : null); }
  function crewSteps(c) {                            // what is left to do at home, by what the phone itself knows
    const t = c.trip, me = c.me, out = [], bring = L(t.bring, 40), pk = c.pk || {}, n = bring.filter(b => pk[b]).length;
    out.push({ ok: !!me, t: me ? `${esc(me.name)}, ${CREW_ROLE[me.role] || 'משתתף'}` : 'מסמנים מי אתם', s: me ? (me.wait ? 'יישלח לבד כשתהיה קליטה.' : 'כך רואים אתכם ברשימה.') : 'שם, תפקיד ורכב. כך כולם יודעים מי בא.', b: ['crewme', me ? 'שינוי' : 'לסמן'] });
    if (crewHasMap(c) && CAN_SAVE) { const miss = routePacks(crewR(c)).filter(x => !packOk(x.id)), busy = readyBusy === 'trip:' + c.id; if (routePacks(crewR(c)).length) out.push(miss.length ? { ok: false, t: 'המפה של האזור עוד לא בטלפון', s: busy ? `<span id="pk-${esc(miss[0].id)}">מוריד…</span>` : 'בשטח אין קליטה. מורידים בבית, ב-Wi-⁠Fi.', b: ['crewmap', 'הורדה · ' + mb(miss.reduce((a, x) => a + (x.bytes || 0), 0)), busy] } : { ok: true, t: 'המפה של האזור בטלפון', s: 'היא נפתחת גם בלי קליטה.' }); }
    for (const r of (Array.isArray(t.routes) ? t.routes : []).filter(x => x && typeof x.l === 'string')) { const have = crewRoute(r.l); out.push({ ok: !!have, t: 'המסלול: ' + esc(have ? have.name : r.n || 'מסלול'), s: have ? `${fmtKm(have.km)} ק"מ. שמור במסעי.` : 'נוגעים פעם אחת, והוא נשמר בטלפון.', b: ['crewroute', 'פתיחה', false, r.l] }); }
    out.push(STANDALONE ? { ok: true, t: 'מסעי במסך הבית', s: 'היא נפתחת משם גם בלי קליטה.' } : { ok: false, t: 'מסעי עוד לא במסך הבית', s: INAPP ? 'קודם פותחים בכרום או בספארי.' : IOS ? 'בספארי: הסימן שליד הכתובת, "שיתוף", ואז "הוספה למסך הבית". אחרי זה פותחים את הקישור של הטיול גם משם.' : 'בתפריט הדפדפן: "הוספה למסך הבית".', b: installEvt ? ['readyinstall', 'הוספה'] : null });
    const loc = geoPerm === 'granted' || (!!state.pos && Date.now() - (state.fixT || 0) < 600000); out.push({ ok: loc, t: loc ? 'המיקום מאושר' : geoPerm === 'denied' ? 'המיקום חסום' : 'המיקום עוד לא נבדק', s: loc ? 'בשטח תראו איפה אתם.' : geoPerm === 'denied' ? 'חסום בטלפון או בדפדפן. לוחצים על המיקום במפה, ורואים איך פותחים.' : 'בודקים עכשיו, ולא בשטח.', b: loc || geoPerm === 'denied' ? null : ['readyloc', 'בדיקה'] });
    if (bring.length) out.push({ ok: n === bring.length, t: 'הציוד', s: n === bring.length ? 'הכול מסומן.' : `סימנתם ${n} מתוך ${bring.length}, ברשימה שלמטה.` });
    return out;
  }
  function crewView() {
    const c = state.crew; if (!okCrew(c)) return home(); cur = crewView; setTimeout(() => { if (cur === crewView && state.crew) crewPic(state.crew); }, 600);
    const t = c.trip, me = c.me, st = crewSteps(c), left = st.filter(x => !x.ok).length, over = !crewLive(c) || crewWhen(t) === 'הסתיים', ppl = c.people || [], un = L(t.names, 40).filter(n => !ppl.some(p => p.name === n)), rdy = ppl.filter(p => p.ready).length, mp = okP(t.mp) ? t.mp : null;
    const fact = (h, x) => x ? `<h3>${h}</h3><p class="lead2">${x}</p>` : '';
    view.innerHTML = `<button class="back" data-act="home">› חזרה</button><div id="crewBox"></div><h2>${esc(t.name)}</h2>
      <div class="chips"><span class="chip good">${crewWhen(t)}</span><span class="chip">${crewDate(t)}</span>${t.hour ? `<span class="chip">${esc(t.hour)}</span>` : ''}</div>
      ${over ? '' : `<h3>מתכוננים בבית <small>${left ? `${st.length - left} מתוך ${st.length}` : 'הכול מוכן'}</small></h3>
      <ul class="list rdy">${st.map(x => `<li><div class="row"><i class="ki${x.ok ? ' on' : ''}"><svg viewBox="0 0 24 24">${x.ok ? G.check : '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16v.5"/>'}</svg></i><span><b>${x.t}</b><small>${x.s}</small></span>${x.b ? `<button class="mini" data-act="${x.b[0]}"${x.b[2] ? ' disabled' : ''}${x.b[3] ? ` data-id="${esc(x.b[3])}"` : ''}>${x.b[1]}</button>` : ''}</div></li>`).join('')}</ul>
      ${me && me.ready ? `<p class="note"><b>סימנתם שאתם מוכנים.</b>${me.wait ? ' זה יישלח לבד כשתהיה קליטה.' : ' כולם רואים את זה ברשימה.'}</p><div class="two"><button class="btn2" data-act="crewtell">לספר לקבוצה</button><button class="btn2" data-act="crewready">עוד לא מוכן</button></div>` : `<button class="cta" data-act="crewready">אני מוכן</button>${left ? `<p class="sub" style="margin-top:6px">${left === 1 ? 'נשאר עוד דבר אחד ברשימה.' : `נשארו עוד ${left} דברים ברשימה.`}</p>` : ''}`}`}
      ${fact('המפגש', esc([t.hour, t.meet].filter(Boolean).join(', ')))}${mp ? `<a class="btn2" target="_blank" rel="noopener" href="${esc(wazeTo(mp, ''))}">למפגש ב-Waze</a>` : ''}
      ${L(t.plan, 40).length ? `<h3>התוכנית</h3><ul class="facts">${L(t.plan, 40).map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
      ${Array.isArray(t.routes) && t.routes.length ? '' : '<p class="note">המסלול יופיע כאן כשהמארגן יוסיף אותו.</p>'}
      ${fact('הלינה', esc(t.stay || ''))}${fact('הרכב', esc(t.car || ''))}
      ${L(t.bring, 40).length ? `<h3>מה מביאים</h3>${L(t.bring, 40).map(b => `<button class="check${(c.pk || {})[b] ? ' on' : ''}" role="checkbox" aria-checked="${!!(c.pk || {})[b]}" data-pk="${esc(b)}"><i></i><span>${esc(b)}</span></button>`).join('')}` : ''}
      <h3>מי בא <small>${ppl.length + un.length ? `${rdy} מתוך ${ppl.length + un.length} מוכנים` : 'עוד אף אחד לא סימן'}</small></h3>
      <ul class="list">${ppl.map(p => `<li><div class="row"><i class="ki${p.ready ? ' on' : ''}"><svg viewBox="0 0 24 24">${p.ready ? G.check : G.point}</svg></i><span><b>${esc(p.name)}</b><small>${[CREW_ROLE[p.role] || '', p.role === 'd' ? vehName(p.veh) || '' : '', p.ready ? 'מוכן' : 'מתכונן'].filter(Boolean).join(' · ')}</small></span></div></li>`).concat(un.map(n => `<li><div class="row"><i class="ki"><svg viewBox="0 0 24 24">${G.point}</svg></i><span><b>${esc(n)}</b><small>עוד לא סימן</small></span></div></li>`)).join('')}</ul>
      ${(c.pts || []).length ? `<h3>נקודות של הטיול</h3><ul class="list">${c.pts.map(u => usrRow(u, u.by ? esc(u.by) : '')).join('')}</ul>` : ''}
      <button class="btn2" data-act="crewpt">להוסיף נקודה, תמונה או סרטון לטיול</button>
      <div class="two" style="margin-top:8px"><button class="btn2" data-act="guide">לפני שיוצאים</button><button class="btn2" data-act="prayer">תפילת הדרך</button></div>
      <button class="${c.key ? 'cta' : 'btn2'}" data-act="crewshare">שליחת הקישור לקבוצה</button>${c.key ? '<div class="two" style="margin-top:8px"><button class="btn2" data-act="crewedit">עריכת הטיול</button><button class="btn2" data-act="opview">לפרסם את הטיול</button></div>' : ''}${c.key && t.go && !over ? '<button class="btn2" data-act="crewpost">פוסט לפייסבוק, לאינסטגרם ולוואטסאפ</button>' : ''}
      ${t.lead ? `<p class="sub">מארגנים: ${esc(t.lead)}</p>` : ''}<p class="note warnbox">${crewResp(t)}</p>
      <p class="sub">${c.t ? 'עודכן ' + new Date(c.t).toLocaleString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' }) + '. ' : ''}הדף נפתח גם בלי קליטה.</p>${c.key ? '' : '<button class="btn2 quiet" data-act="crewdrop">הסרת הטיול מהטלפון הזה</button>'}`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  const crewStay = () => { const y = view.scrollTop; crewView(); view.scrollTop = y; };
  const sendText = (title, text) => navigator.share && !FRAMED ? navigator.share({ title, text }).catch(() => { /* closed without sharing */ }) : window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
  const crewText = c => `${c.trip.name}\n${crewDate(c.trip)}${c.trip.hour ? ', ' + c.trip.hour : ''}\n\nדף הטיול במסעי: התוכנית, הציוד, המפה ומי בא.\n${crewUrl(c)}\n\nמה עושים בבית, עם Wi-⁠Fi:\n1. פותחים את הקישור ומסמנים מי אתם.\n2. מורידים את המפה של האזור.\n3. עוברים על הציוד, ולוחצים "אני מוכן".\n\n${crewResp(c.trip)}`;
  const crewReadyText = c => { const m = c.me; return `${m.name}: מוכן לטיול. ✅\n${c.trip.name}, ${crewDate(c.trip)}\n${[CREW_ROLE[m.role], m.role === 'd' ? vehName(m.veh) : ''].filter(Boolean).join(', ')}\n\nגם אתם מוכנים?\n${crewUrl(c)}`; };
  let crewD = null;
  function crewMeView() {
    const c = state.crew; if (!okCrew(c)) return home(); cur = crewMeView; crewD = crewD || Object.assign({ name: String(LS.get('masei.nick', '') || '').slice(0, 30), role: 'd', veh: state.me ? String(state.me.veh) : '' }, c.me || {});
    const d = crewD, free = L(c.trip.names, 40).filter(n => !(c.people || []).some(p => p.name === n)), seg = (k, os, v) => `<div class="seg wrap" role="radiogroup">${os.map(o => `<button role="radio" aria-checked="${v === o[0]}" class="${v === o[0] ? 'on' : ''}" data-act="crewd" data-k="${k}" data-id="${esc(o[0])}">${esc(o[1])}</button>`).join('')}</div>`;
    view.innerHTML = `<button class="back" data-act="crewback">› חזרה לטיול</button><h2>מי אתם בטיול?</h2>
      ${free.length ? `<h3>נוגעים בשם שלכם</h3>${seg('name', free.map(n => [n, n]), d.name)}` : ''}
      <label class="lbl" for="crName">${free.length ? 'או כותבים אותו' : 'השם שלכם'}</label><input class="field" id="crName" maxlength="30" autocomplete="off" value="${esc(d.name)}">
      <h3>מה התפקיד?</h3>${seg('role', Object.entries(CREW_ROLE), d.role)}${d.role === 'd' ? `<h3>הרכב</h3>${seg('veh', ME_Q.veh, d.veh)}` : ''}
      <button class="cta" data-act="crewmeok">שמירה</button>${c.me && c.me.pid ? '<button class="btn2 quiet" data-act="crewmedel">הסרת השם שלי מהטיול</button>' : ''}
      <p class="note">השם, התפקיד, הרכב ו"אני מוכן" נשמרים בשרת של העמותה. רואה אותם מי שיש לו את הקישור של הטיול, והם נמחקים כשבועיים אחריו. בלי טלפון ובלי מיקום.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  const CREW_F = [['name', 'שם הטיול', 70], ['date', 'תאריך', 10, 'date'], ['days', 'כמה ימים', 2, 'number'], ['hour', 'שעת המפגש', 5, 'time'], ['meet', 'איפה נפגשים', 120], ['mpT', 'נ"צ של המפגש, או קישור של מסעי, Waze או גוגל', 300], ['stay', 'לינה', 160], ['car', 'איזה רכב צריך', 200], ['lead', 'מי מארגן', 60], ['plan', 'התוכנית: שורה לכל תחנה', 6000, 0], ['bring', 'מה מביאים: שורה לכל דבר', 3000, 0], ['names', 'מי בא: שורה לכל שם', 1200, 0]];
  function crewNew(r) {
    const d = new Date(Date.now() + 7 * 864e5).toLocaleDateString('en-CA', { timeZone: TZ }); crewD = { isNew: 1, name: r ? r.name : '', date: d, days: 1, hour: '08:00', routes: [], bring: ['3 ליטר מים לאדם', 'פנס ראש', 'כפפות עבודה', 'רצועת חילוץ ושאקלים'], hard: 0 };
    if (r) { const l = crewL(r); if (l) crewD.routes.push({ l, n: r.name }); if (r.gr && r.gr.max >= 4) crewD.hard = 1; } crewEdit();
  }
  function crewRead() { for (const f of CREW_F) { const e = document.getElementById('cf-' + f[0]); if (e && crewD) crewD[f[0]] = f[3] === 0 ? e.value.split('\n').map(x => x.trim()).filter(Boolean).slice(0, 40) : f[0] === 'days' ? Math.max(1, Math.min(10, Math.round(+e.value) || 1)) : e.value.trim(); } }
  function crewEdit() {
    const c = crewD && crewD.isNew ? null : state.crew; if (!crewD) crewD = Object.assign({}, c.trip); cur = crewEdit; const d = crewD; if (d.mpT === undefined) d.mpT = okP(d.mp) ? (+d.mp[1]).toFixed(5) + ', ' + (+d.mp[0]).toFixed(5) : '';
    const rs = Array.isArray(d.routes) ? d.routes : [], more = state.routes.filter(r => !r.cat && !r.temp && !rs.some(x => x.l === 't=' + r.id || x.l === r._cl));
    view.innerHTML = `<button class="back" data-act="crewback">› ${c ? 'חזרה לטיול' : 'ביטול'}</button><h2>${c ? 'עריכת הטיול' : 'טיול חדש'}</h2>${c ? '' : '<p class="sub">ממלאים, שומרים, ושולחים קישור אחד לקבוצה. כל שינוי אחר כך מופיע אצל כולם.</p>'}
      ${CREW_F.map(f => { const v = d[f[0]]; return `<label class="lbl" for="cf-${f[0]}">${f[1]}</label>` + (f[3] === 0 ? `<textarea class="field" id="cf-${f[0]}" rows="${Math.max(3, Math.min(9, L(v, 40).length + 1))}" maxlength="${f[2]}">${esc(L(v, 40).join('\n'))}</textarea>` : `<input class="field" id="cf-${f[0]}" type="${f[3] || 'text'}"${f[3] === 'number' ? ' min="1" max="10" inputmode="numeric"' : ` maxlength="${f[2]}"`} autocomplete="off" value="${esc(v == null ? '' : v)}">`); }).join('')}
      <h3>המסלולים</h3>${rs.map((x, i) => `<button class="check on" data-act="crewrt" data-k="${i}"><i></i><span>${esc(x.n || 'מסלול')}</span></button>`).join('')}${rs.length < 6 ? more.map(r => `<button class="check" data-act="crewrt" data-id="${esc(r.id)}"><i></i><span>${esc(r.name)}</span></button>`).join('') : ''}
      ${more.length || rs.length ? '' : '<p class="note">עוד אין מסלולים בטלפון הזה. מתכננים או מייבאים מסלול, וחוזרים לכאן.</p>'}
      <button class="check${d.hard ? ' on' : ''}" data-act="crewhard" style="margin-top:8px"><i></i><span>מסלול אתגרי: בדף יופיע הנוסח לבעלי ניסיון</span></button>
      <button class="cta" data-act="crewsave">שמירה</button>${c ? '<button class="btn2 quiet" data-act="crewdel">מחיקת הטיול אצל כולם</button>' : ''}
      <p class="note">הטיול נשמר בשרת של העמותה, ונמחק כחודשיים אחריו. רואה אותו כל מי שיש לו את הקישור, ולכן לא כותבים בו טלפונים. שמות כותבים רק של מי שיודע שהוא ברשימה.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function crewMeet(s) {                             // where they meet: a grid reference, coordinates, or a link that carries them
    if (!s) return null; const a = parseCoord(s); if (a) return a.p; let u = s; try { u = decodeURIComponent(s); } catch (e) { /* as it is */ }
    const m = /(?:[#&]p=|ll=|q=|@|!3d)(-?\d{2}\.\d+)(?:,|\s|!4d)+(-?\d{2}\.\d+)/.exec(u); if (!m) return undefined; const p = [+m[2], +m[1]]; return inMap(p) ? p : undefined;
  }
  async function crewSave() {
    crewRead(); const d = crewD, c = d.isNew ? null : state.crew; if (!d.name || !d.date) return toast('חסרים שם ותאריך.');
    const mp = crewMeet(d.mpT); if (mp === undefined) return toast('לא זיהיתי מיקום במה שכתוב בנ"צ של המפגש. אפשר להשאיר ריק.', 5200);
    const lats = []; for (const x of d.routes || []) { const r = crewRoute(x.l), w = !r && x.l.startsWith('r=') && linkUnpack(x.l.slice(2)); if (r) lats.push(r.bbox[0][1], r.bbox[1][1]); else if (w) w.wp.forEach(q => lats.push(q[1])); }
    const b = { name: d.name, date: d.date, days: d.days || 1, hour: d.hour || '', meet: d.meet || '', stay: d.stay || '', car: d.car || '', lead: d.lead || '', plan: L(d.plan, 40), bring: L(d.bring, 40), names: L(d.names, 40), routes: d.routes || [], hard: d.hard ? 1 : 0 };
    if (mp) b.mp = [+(+mp[0]).toFixed(5), +(+mp[1]).toFixed(5)]; if (lats.length) b.lat = [+Math.min(...lats).toFixed(2), +Math.max(...lats).toFixed(2)]; else if (crewHasMap({ trip: d })) b.lat = d.lat; else if (mp) b.lat = [b.mp[1], b.mp[1]];
    const btn = view.querySelector('[data-act=crewsave]'); if (btn) { btn.disabled = true; btn.textContent = 'שומר…'; }
    try { const j = await srvCall('/trip', Object.assign(b, c ? { id: c.id, key: c.key } : {})); state.crew = await crewPull(j.id, j.key || (c && c.key)); crewD = null; crewView(); const sat = Array.from({ length: crewDays(b) }, (_, i) => new Date(Date.parse(b.date) + i * 864e5).getUTCDay()).includes(6); toast(sat ? 'נשמר. שימו לב: בתאריכים יש שבת, ומסעי נחה בה.' : c ? 'נשמר. מופיע אצל כולם בפתיחה הבאה.' : 'הטיול מוכן. עכשיו שולחים את הקישור לקבוצה.', 5200); }
    catch (e) { if (btn) { btn.disabled = false; btn.textContent = 'שמירה'; } toast(e.code === 400 ? 'משהו בפרטים לא תקין. בודקים את התאריך והשעה.' : e.code === 403 ? 'הקישור שלכם אינו הקישור של המארגן.' : 'לא נשמר: אין חיבור לשרת. מה שכתבתם נשאר כאן, ומנסים שוב.', 6000); }
  }
  async function crewMap() {
    const c = state.crew; if (!c || readyBusy || !crewHasMap(c)) return; try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) { /* the browser decides */ }
    const r = crewR(c), draw = () => { if (cur === crewView && state.crew && state.crew.id === c.id) crewStay(); }; readyBusy = r.id; let ok = true;
    for (const x of routePacks(r)) { if (packOk(x.id)) continue; draw(); if (!(await packFetch(x))) { ok = false; break; } } readyBusy = null; draw(); if (ok) toast('המפה של האזור שמורה בטלפון.');
  }
  async function crewAct(a, t) {
    const c = state.crew, id = t.dataset.id;
    if (a === 'crew') return crewOpen(id); if (a === 'crewnew') return crewNew(null); if (a === 'crewwith') { const r = state.routes.find(x => x.id === state.sel); return r && crewNew(r); }
    if (a === 'crewback') { const n = crewD && crewD.isNew; crewD = null; return n || !c ? home() : crewView(); }
    if (a === 'crewsave') return crewSave(); if (a === 'crewhard') { crewRead(); crewD.hard = crewD.hard ? 0 : 1; t.classList.toggle('on'); return; }
    if (a === 'crewrt') { crewRead(); const d = crewD, y = view.scrollTop; d.routes = (d.routes || []).slice(); if (t.dataset.k) d.routes.splice(+t.dataset.k, 1); else { const r = state.routes.find(x => x.id === id), l = r && crewL(r); if (!l) return toast('המסלול הזה ארוך מדי לקישור אחד. מחלקים אותו לשניים.', 5200); d.routes.push({ l, n: r.name.slice(0, 60) }); } crewEdit(); view.scrollTop = y; return; }
    if (!okCrew(c)) return home();
    if (a === 'crewedit') { crewD = null; return crewEdit(); } if (a === 'crewme') { crewD = null; return crewMeView(); }
    if (a === 'crewd') { crewD.name = $('#crName').value.trim().slice(0, 30); crewD[t.dataset.k] = id; const y = view.scrollTop; crewMeView(); view.scrollTop = y; return; }
    if (a === 'crewmeok') { const d = crewD, name = $('#crName').value.trim().slice(0, 30); if (!name) return toast('כותבים שם.'); c.me = Object.assign({}, c.me || {}, { name, role: d.role, veh: d.role === 'd' ? d.veh || '' : '' }); LS.set('masei.nick', name); crewD = null; crewKeep(c); crewView(); const k = await crewMeSend(c); if (k) try { state.crew = await crewPull(c.id); } catch (e) { /* the next opening brings it */ } else toast(k === null ? 'השרת לא קיבל את הפרטים.' : 'אין קליטה עכשיו. זה יישלח לבד כשתהיה.'); if (cur === crewView) crewStay(); return; }
    if (a === 'crewmedel') { try { await srvCall('/trip/me', { id: c.id, pid: c.me.pid, tok: c.me.tok, del: 1 }); } catch (e) { if (e.code !== 404) return toast('אין חיבור לשרת. מנסים שוב.'); } delete c.me; crewKeep(c); crewD = null; try { state.crew = await crewPull(c.id); } catch (e) { /* later */ } return crewView(); }
    if (a === 'crewready') { if (!c.me) { toast('קודם מסמנים מי אתם.'); crewD = null; return crewMeView(); } c.me.ready = c.me.ready ? 0 : 1; const on = c.me.ready; crewKeep(c); buzz(); crewStay(); const k = await crewMeSend(c); if (k) try { state.crew = await crewPull(c.id); } catch (e) { /* later */ } if (cur === crewView) crewStay(); if (on) toast(k ? 'סומן. עכשיו אפשר לספר לקבוצה.' : 'סומן בטלפון. יישלח לבד כשתהיה קליטה.'); return; }
    if (a === 'crewtell') return sendText('מוכן לטיול', crewReadyText(c)); if (a === 'crewshare') return crewSend(c); if (a === 'crewmap') return crewMap();
    if (a === 'crewroute') { const r = crewRoute(id); return r ? openRoute(r.id) : openLink('#' + id); }
    if (a === 'crewpt') { pubTo = c.id; home(); toast('נוגעים במפה במקום של הנקודה, או בוחרים נקודה שלכם. שומרים, מוסיפים תמונה, ואז "לשתף עם כולם" ובוחרים את הטיול.', 9000); return; }
    if (a === 'crewdrop' || a === 'crewdel') { if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'לוחצים שוב כדי ' + (a === 'crewdel' ? 'למחוק אצל כולם' : 'להסיר'); return; } if (a === 'crewdel') try { await srvCall('/trip', { id: c.id, key: c.key, del: 1 }); } catch (e) { if (e.code !== 404) return toast('אין חיבור לשרת. מנסים שוב.'); } LS.set('masei.crew', crews().filter(x => x.id !== c.id)); state.crew = null; crewD = null; home(); toast(a === 'crewdel' ? 'הטיול נמחק.' : 'הטיול הוסר מהטלפון.'); }
  }
  const crewHome = () => { const a = crews().filter(crewLive).sort((p, q) => p.trip.date < q.trip.date ? -1 : 1); return !SRV || !a.length ? '' : `<ul class="list crewh">${a.slice(0, 3).map(c => `<li><button class="row" data-act="crew" data-id="${c.id}"><i class="ki${c.me && c.me.ready ? ' on' : ''}"><svg viewBox="0 0 24 24">${c.me && c.me.ready ? G.check : G.line}</svg></i><span><b>${esc(c.trip.name)}</b><small>${crewWhen(c.trip)} · ${c.me && c.me.ready ? 'אתם מוכנים' : 'מתכוננים בבית'}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`; };
  const crewNow = () => crews().find(c => c.me && crewIn(c.trip) <= 0 && crewIn(c.trip) > -crewDays(c.trip));      // the trip that is on today

  // ---------- one drive, one leader (0.35): everything the leader has to do for his group, in one place and in its order; and for each one he invites, a link of its own ----------
  // The vehicles see each other's exact place, home and the children about where the leader is, and only between "setting out" and "we finished". The server keeps the last place and the last word alone.
  const GST = ['הכול בסדר', 'ממשיכים', 'עוצרים רגע', 'חכו לנו', 'צריך עזרה', 'עצרנו לקפה', 'פנינו לא נכון', 'הגענו', 'האחרון סוגר את השער'], GROLE = {
    car: ['הרכבים', 'קישור אחד לכל הרכבים', '<path d="M4 16v-4l2-5h9l3 5h2v4"/><circle cx="8" cy="17" r="2"/><circle cx="17" cy="17" r="2"/>'], nav: ['מי שמנווט', 'רואה את המסלול, את הרכבים ומה יש בדרך', '<circle cx="12" cy="12" r="8.5"/><path d="M15.500 8.500l-2 5-5 2 2-5z"/>'],
    kid: ['הילדים', 'משחק לאורך המסלול, בלי הרשמה', '<path d="M12 4l2.400 4.900 5.400.8-3.900 3.800.9 5.300-4.800-2.500-4.800 2.500.9-5.300L4.200 9.700l5.400-.8z"/>'], home: ['מי שבבית', 'רואה בערך איפה אתם, ומתי סיימתם', '<path d="M4 11l8-7 8 7M6 10v10h12V10"/>'] };
  let GS = null, gBusy = false, gAt = 0, gOk = 0, gT = 0, gMk = new Map(), gHist = new Map(), gSaid = new Map(), gLand = null, gD = null, gOpenI = '', gNumT = 0;
  const grp = () => { const g = LS.get('masei.grp', null); return SRV && g && typeof g === 'object' && /^[0-9a-f]{12}$/.test(g.id) && (/^[0-9a-f]{32}$/.test(g.key || '') || /^[0-9a-f]{8}$/.test(g.m || '')) && Date.now() - (+g.t || 0) < 14 * 864e5 ? g : null; };
  const gKeep = ch => { const g = grp(); if (g) LS.set('masei.grp', Object.assign(g, ch)); return g; }, gLead = () => { const g = grp(); return !!(g && g.key); }, gAuth = g => g.key ? { id: g.id, key: g.key } : { id: g.id, m: g.m, tok: g.tok };
  const gMe = () => { const g = grp(); return g ? g.key ? 'L' : g.m : ''; }, gDrive = () => !!(state.nav && state.nav.gps || state.rec), gNow = () => !!(GS && GS.on === 1), gName = x => x.r === 'lead' ? esc(x.n) + ', המוביל' : esc(x.n || (GROLE[x.r] || [''])[0]);
  const gIcon = k => `<i class="ki"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor">${GROLE[k][2]}</svg></i>`, gUrl = (g, i, r) => (r === 'kid' || r === 'home' ? MASA_URL : APP_URL) + '#g=' + g.id + '.' + i;
  const gWay = r => { const l = r ? crewL(r) : null; return { n: r ? r.name.slice(0, 60) : '', l: l && l.length < 2700 ? l : '', pk: r ? masaPack(r) : '', km: r ? Math.round(r.km * 10) / 10 : 0 }; };
  const gCars = () => (GS && GS.m || []).filter(x => x.r === 'car' || x.r === 'lead'), gAgo = t => { const m = Math.round((Date.now() / 1000 - t) / 60); return m < 1 ? 'עכשיו' : m === 1 ? 'לפני דקה' : m < 60 ? `לפני ${m} דקות` : HM(new Date(t * 1000)); };
  function gSet(j) {                                 // an answer of the server: kept, told aloud when there is something new, and drawn
    gOk = Date.now(); const g = grp(); if (!g || !j || !Array.isArray(j.m)) return; const was = GS;
    GS = { on: +j.on || 0, n: String(j.n || ''), by: String(j.by || ''), role: j.role, v: +j.v || 1, call: /^https:\/\/(call|chat)\.whatsapp\.com\//.test(j.call || '') ? j.call : '', cars: +j.cars || 0, sw: String(j.sw || ''), inv: Array.isArray(j.inv) ? j.inv : [],
      m: j.m.filter(x => x && /^(L|[0-9a-f]{8})$/.test(x.id)).map(x => ({ id: x.id, r: x.r, n: String(x.n || '').slice(0, 30), v: String(x.v || ''), s: +x.s || 0, rd: x.rd ? 1 : 0, i: x.i, p: okP(x.p) ? x.p.map(Number) : null, pt: +x.pt || 0, st: GST[x.st] ? x.st : null, stt: +x.stt || 0, x: typeof x.x === 'string' ? x.x.slice(0, 80) : '', xt: +x.xt || 0 })) };
    LS.set('masei.grpS', GS); if (g.key || GS.n !== g.n) gKeep({ n: GS.n });
    const me = gMe(), old = new Map((was && was.m || []).map(x => [x.id, x]));
    for (const x of GS.m) { if (x.id === me) continue; const o = old.get(x.id);
      if (was && !o && g.key && (x.r === 'car' || x.r === 'nav')) { gTell(`${x.n || 'עוד מישהו'} הצטרף לקבוצה.`, 0); continue; }
      if (x.st != null && x.stt > (o ? o.stt : 0) && Date.now() / 1000 - x.stt < 600) gTell(`${x.n}: ${GST[x.st]}.`, x.st === 3 || x.st === 4 ? 2 : 1, 1);
      if (x.x && x.xt > (o ? o.xt : 0) && Date.now() / 1000 - x.xt < 600) gTell(`${x.n}: ${x.x}`, 1, 1); }
    if (was && was.on !== GS.on && !g.key) { if (GS.on === 1) gTell(`${GS.by} יצא לדרך.`, 1); if (GS.on === 2) gTell('המוביל סיים את הנסיעה. כבר לא רואים זה את זה.', 1); }
    if (was && was.sw !== GS.sw && GS.sw === me) gTell('אתם המאסף: הרכב האחרון בקבוצה.', 1);
    if (was && was.v !== GS.v && !g.key) { gKeep({ got: 0 }); gTell('המוביל החליף מסלול. פותחים אותו מהמסך של הקבוצה.', 1); gFetchWay(); }
    gWatch(); gDraw();
  }
  function gTell(w, lv, by) { if (cur !== grpIn && cur !== grpView && cur !== grpMe) { if (gDrive()) stripSet({ t: 'grp', w, by, at: Date.now() }, lv > 1 ? 40000 : by ? 25000 : 15000); else toast(w, 5000); } buzz(lv > 1 ? [80, 60, 80, 60, 80] : 50); if (lv && gDrive()) sayAfter(w, 3); }
  // The order of the vehicles: along the route when all of them are on it, or else by how far each is from the leader
  function gRow() {
    const L = gCars().filter(x => x.p || x.id === gMe() && state.pos).map(x => ({ x, p: x.id === gMe() && state.pos && gDrive() ? state.pos : x.p })).filter(q => q.p), n = state.nav, r = n ? n.main || n.r : selRoute(); if (!L.length) return [];
    const pr = r && r.flat ? L.map(q => project(r, q.p, null)) : [], on = pr.length && pr.every(q => q.d < 800), lead = L.find(q => q.x.id === 'L') || L[0];
    L.forEach((q, i) => { q.s = on ? pr[i].s : -hav(lead.p, q.p); }); L.sort((a, b) => b.s - a.s); L.forEach((q, i) => { q.gap = i ? on ? L[i - 1].s - q.s : hav(L[i - 1].p, q.p) : 0; }); return L;
  }
  function gWatch() {                                // what a driver sees in the mirror: whether the one behind him is there. Each is told about the one right behind; the leader and the last vehicle about everyone
    if (!gNow()) { gHist.clear(); return; } const g = grp(), me = gMe(), L = gRow(), now = Date.now(), at = L.findIndex(q => q.x.id === me), all = me === 'L' || GS.sw === me;
    for (const q of L) { if (q.x.id === me) continue; const h = gHist.get(q.x.id); if (!h || hav(h.p, q.p) > 40) gHist.set(q.x.id, { p: q.p, t: now, my: state.pos, far: h ? h.far : 0 }); }
    if (!g || !gDrive() || !state.pos) return; const q0 = state.strip, held = q0 && q0.t === 'grp' && q0.by && now - q0.at < 25000, once = (k, w) => { if (held || now - (gSaid.get(k) || 0) < 360000) return; gSaid.set(k, now); gTell(w, 2); };      // a word that someone just sent is not pushed away by a warning
    L.forEach((q, i) => { if (q.x.id === me || !(all || i === at + 1)) return; const h = gHist.get(q.x.id), old = now / 1000 - q.x.pt, stop = q.x.st === 2 || q.x.st === 5 || q.x.st === 7;
      if (old > 240) return once('old' + q.x.id, `אין עדכון מ${q.x.n} כבר ${Math.round(old / 60)} דקות. אולי אין שם קליטה. מסתכלים במראה.`);
      if (!stop && h && now - h.t > 180000 && h.my && hav(h.my, state.pos) > 300) return once('stop' + q.x.id, `${q.x.n} עומד כבר ${Math.round((now - h.t) / 60000)} דקות, ${fmtD(hav(state.pos, q.p) / 1000)} מכם.`);
      h && (h.far = i && q.gap > 700 ? (h.far || 0) + 1 : 0); if (h && h.far >= 3 && i > (at < 0 ? 0 : at)) once('far' + q.x.id, `${q.x.n} רחוק מאחור: ${fmtD(q.gap / 1000)}.`); });
  }
  function gLine() {                                 // the group in one line, over the figures of the drive
    const g = grp(); if (!g || !GS) return ''; if (GS.on !== 1) return ''; if (navigator.onLine === false || gOk && Date.now() - gOk > 120000) return 'אין קליטה אצלכם. שומרים על הרכב שאחריכם במראה';
    const L = gRow(), me = gMe(), at = L.findIndex(q => q.x.id === me), n = gCars().length; if (n < 2) return g.key ? 'הקבוצה פתוחה. עוד לא הצטרף רכב' : 'נוסעים עם ' + esc(GS.by); if (L.length < 2) return 'מחכים למיקום של שאר הרכבים';
    const last = L[L.length - 1], nx = at >= 0 ? L[at + 1] : null; if (at === L.length - 1) return `אתם אחרונים. לפניכם: ${esc(L[at - 1].x.n)}, ${fmtD(L[at].gap / 1000)}`;
    return nx ? `אחריכם: ${esc(nx.x.n)}, ${fmtD(nx.gap / 1000)}${last !== nx ? ` · האחרון: ${esc(last.x.n)}, ${fmtD((L[at].s - last.s) / 1000)}` : ''}` : `${n} רכבים · האחרון: ${esc(last.x.n)}`;
  }
  const gBar = () => { const g = grp(); return g && gDrive() ? `<button class="gbar" id="grpBar" data-act="grpin"${gLine() ? '' : ' hidden'}><span>${gLine()}</span><b>הקבוצה</b></button>` : ''; };
  function gDraw() {
    const b = $('#grpBar'); if (b) { const w = gLine(); b.hidden = !w; b.firstElementChild.innerHTML = w; }
    if ((cur === grpView || cur === grpMe || cur === grpIn) && !(document.activeElement && /INPUT|TEXTAREA/.test(document.activeElement.tagName) && view.contains(document.activeElement))) { const y = view.scrollTop, f = cur; f(true); view.scrollTop = y; }
    const box = $('#whoBox'), r = selRoute(); if (box && r) box.innerHTML = grpCard(r);
    const me = gMe(), show = gNow() ? gCars().filter(x => x.p && x.id !== me) : [], ids = new Set(show.map(x => x.id)); for (const [k, m] of gMk) if (!ids.has(k)) { m.remove(); gMk.delete(k); }
    for (const x of show) { let m = gMk.get(x.id); if (!m) { const d = document.createElement('button'); d.className = 'gcar'; d.addEventListener('click', e => { e.stopPropagation(); if (gDrive()) grpIn(); else gLead() ? grpView() : grpMe(); }); m = mark(d, x.p, 'רכב של הקבוצה: ' + x.n, {}); d.setAttribute('role', 'button'); gMk.set(x.id, m); } m.setLngLat(x.p); const e = m.getElement(); e.textContent = x.n; e.classList.toggle('lead', x.r === 'lead'); e.classList.toggle('sw', GS.sw === x.id); e.classList.toggle('old', Date.now() / 1000 - x.pt > 240); e.classList.toggle('help', x.st === 3 || x.st === 4); }
  }
  function gErr(e) { if (e.code === 404 || e.code === 410 || e.code === 403) { LS.set('masei.grp', null); LS.set('masei.grpS', null); GS = null; gDraw(); if (cur === grpView || cur === grpMe || cur === grpIn) gDrive() ? state.nav ? navBar() : recBar() : home(); toast(e.code === 410 ? 'המוביל סגר את הקישור שלכם. מבקשים ממנו קישור חדש.' : 'הקבוצה הזאת כבר סגורה.', 5000); return true; } return false; }
  async function gCall(b) { const g = grp(); if (!g) throw new Error('none'); return srvCall('/grp', Object.assign(gAuth(g), b)); }
  async function gTick(now) {                        // while driving: every 15 seconds. With the group on the screen: every 8. Otherwise once a minute, so that the leader hears who joined
    const g = grp(); if (!g || gBusy || REST.on || navigator.onLine === false || document.visibilityState !== 'visible') return; if (g.go && g.key) { gKeep({ go: 0 }); if (gDrive()) return void gDo({ do: 'go' }); } const seen = cur === grpView || cur === grpMe || cur === grpIn, gap = gDrive() && gNow() ? 15000 : seen ? 8000 : 60000; if (!now && Date.now() - gAt < gap) return;
    gBusy = true; gAt = Date.now(); const b = {}; if (gNow() && gDrive() && state.pos && state.acc < 200 && GS.role !== 'nav' && Date.now() - (state.fixT || 0) < 60000) b.p = state.pos.map(c => +(+c).toFixed(5));
    try { const j = await gCall(b); gBusy = false; if (grp()) gSet(j); } catch (e) { gBusy = false; if (!gErr(e)) gDraw(); }
  }
  function gLoop() { if (!gT) gT = setInterval(() => { if (!grp()) { clearInterval(gT); gT = 0; return; } gTick(); }, 4000); }
  async function gDo(b, ok) { try { const j = await gCall(b); gSet(j); if (ok) toast(ok, 3200); return j; } catch (e) { if (!gErr(e)) toast(e.code === 400 ? 'זה לא נשמר. בודקים את מה שנכתב.' : 'צריך קליטה בשביל זה.', 3600); return null; } }
  // ---- the leader
  function grpCard(r) {                              // on the screen of a route: one door, instead of a button for each thing
    if (!SRV) return whoHTML(r); if (FRAMED || r.cat === 'trail') return ''; const g = grp();
    if (g && !g.key) return `<button class="gdoor on" data-act="grpme">${gIcon('car')}<span><b>נוסעים עם ${esc(g.by || '')}</b><small>${GS && GS.on === 1 ? 'הקבוצה בדרך' : 'מי בא, ומה עוד לסדר'}</small></span><span class="chev">‹</span></button>`;
    if (g) return g.rid === r.id ? `<button class="gdoor on" data-act="grp">${gIcon('car')}<span><b>הקבוצה שלי</b><small>${gSum()}</small></span><span class="chev">‹</span></button>` : `<button class="gdoor" data-act="grpmove">${gIcon('car')}<span><b>להעביר את הקבוצה למסלול הזה</b><small>עכשיו היא ב"${esc(g.n || '')}". מי שהצטרף יקבל את המסלול החדש</small></span><span class="chev">‹</span></button>`;
    return `<button class="gdoor" data-act="grp">${gIcon('car')}<span><b>לא נוסעים לבד?</b><small>קישור לכל אחד: לרכבים, למי שמנווט, לילדים ולבית</small></span><span class="chev">‹</span></button>`;
  }
  function gSum() { if (!GS) return 'קישורים, מי הצטרף ומה הלאה'; const c = gCars().length - 1, o = GS.inv.filter(x => x.o).length, n = GS.inv.length, w = []; if (GS.on === 1) w.push('בדרך'); if (GS.cars || c > 0) w.push(GS.cars ? `${c} מתוך ${GS.cars} רכבים הצטרפו` : plural(c, 'רכב אחד הצטרף', 'רכבים הצטרפו')); if (n) w.push(`${o} מתוך ${n} קישורים נפתחו`); return w.join(' · ') || 'קישורים, מי הצטרף ומה הלאה'; }
  const gHome = () => { if (!SRV || FRAMED) return ''; const g = grp(); return `<div class="gstart"><button class="cta" data-act="freego">נוסעים עכשיו, בלי מסלול</button>${g ? `<button class="gdoor on" data-act="${g.key ? 'grp' : 'grpme'}">${gIcon('car')}<span><b>${g.key ? 'הקבוצה שלי: ' : 'נוסעים עם ' + esc(g.by || '') + ': '}${esc(g.n || '')}</b><small>${g.key ? gSum() : GS && GS.on === 1 ? 'הקבוצה בדרך' : GS && GS.on === 2 ? 'הנסיעה הסתיימה' : 'מחכים ליציאה'}</small></span><span class="chev">‹</span></button>` : '<button class="btn2" data-act="grp">מובילים קבוצה, או רוצים שבבית יראו</button>'}</div>`; };
  function gSt(x, g) {                               // one link: was it sent, was it opened, did they come in
    const sent = (g.sent || {})[x.i], M = GS.m.filter(m => m.i === x.i), live = M.some(m => Date.now() / 1000 - m.s < 200);
    if (x.r === 'car') { const c = gCars().length - 1; return c ? GS.cars ? c >= GS.cars ? `כולם הצטרפו: ${c}` : `${c} מתוך ${GS.cars} הצטרפו` : plural(c, 'רכב אחד הצטרף', 'רכבים הצטרפו') : x.o ? `נפתח ${gAgo(x.l || x.o)}, ועוד אף אחד לא הצטרף` : sent ? `נשלח ב-${HM(new Date(sent))}. עוד לא נפתח` : 'עוד לא נשלח'; }
    return live ? 'רואים עכשיו' : M.length && x.r === 'nav' ? 'בפנים' : x.o ? `נפתח ${gAgo(x.o)}${x.l - x.o > 300 ? ', ושוב ' + gAgo(x.l) : ''}` : sent ? `נשלח ב-${HM(new Date(sent))}. עוד לא נפתח` : 'עוד לא נשלח';
  }
  const gGood = (x, g) => x.r === 'car' ? gCars().length - 1 >= Math.max(1, GS.cars) : x.o > 0;
  function grpView() {
    if (!SRV) return home(); const g = grp(); if (g && !g.key) return grpMe(); cur = grpView; const y0 = view.scrollTop, r = g ? state.routes.find(q => q.id === g.rid) : selRoute();
    if (!g) {
      if (gD && $('#gBy')) gD.by = $('#gBy').value; gD = gD || { by: regOk() ? REG().name : String(LS.get('masei.nick', '') || ''), veh: regOk() ? REG().veh || '' : state.me ? String(state.me.veh) : '', w: [] }; const W = [['car', 'עוד רכבים'], ['nav', 'מישהו מנווט לידי'], ['kid', 'ילדים ברכב'], ['home', 'מחכים לנו בבית']];
      view.innerHTML = backTo() + `<h2>מי איתכם בנסיעה?</h2><p class="sub">${r ? esc(r.name) + ', ' + fmtKm(r.km) + ' ק"מ' : 'בלי מסלול קבוע. אפשר לבחור אחד גם אחר כך'}. אתם המובילים: מסמנים מי איתכם, ומסעי מכינה קישור לכל אחד.</p>
        <div class="gpick" role="group" aria-label="מי איתכם">${W.map(q => `<button class="${gD.w.includes(q[0]) ? 'on' : ''}" aria-pressed="${gD.w.includes(q[0])}" data-act="grpw" data-v="${q[0]}">${gIcon(q[0])}<b>${q[1]}</b></button>`).join('')}</div>
        <label class="lbl" for="gBy">השם שלכם, כדי שידעו ממי הקישור</label><input class="field" id="gBy" maxlength="30" autocomplete="given-name" value="${esc(gD.by)}">
        <button class="cta" data-act="grpnew"${gBusy ? ' disabled' : ''}>להכין את הקישורים</button>
        <p class="note">בין "יוצאים" ל"סיימנו" הרכבים של הקבוצה רואים זה את זה על המפה, ובבית רואים בערך איפה המוביל. נשמר רק המקום האחרון, והוא נמחק בסיום. שולחים רק למי שמכירים. לא פועל בשבת ובחג.</p>`;
      snap(wide() ? 'half' : 'full'); view.scrollTop = 0; return;
    }
    if (!GS) { GS = LS.get('masei.grpS', null); if (!GS || !GS.m) { GS = null; view.innerHTML = backTo() + '<h2>הקבוצה שלי</h2><p class="sub">פותחים…</p>'; gAt = 0; gTick(true); snap(wide() ? 'half' : 'full'); return; } }
    const row = x => { const ok = gGood(x, g), sent = (g.sent || {})[x.i], nm = x.r === 'home' && x.n ? 'בבית: ' + esc(x.n) : x.r === 'nav' && x.n ? 'מנווט: ' + esc(x.n) : GROLE[x.r][0], op = gOpenI === x.i;
      return `<li class="grow${ok ? ' ok' : ''}"><div class="row">${gIcon(x.r)}<span><b>${nm}</b><small>${gSt(x, g)}</small></span><button class="${sent || ok ? 'mini' : 'mini hot'}" data-act="grpsend" data-v="${x.i}">${ok ? 'שוב' : sent ? 'תזכורת' : 'שליחה'}</button><button class="mini dots" data-act="grpmore" data-v="${x.i}" aria-expanded="${op}" aria-label="עוד על ${nm}">⋯</button></div>
        ${op ? `<div class="gmore"><button data-act="grpcopy" data-v="${x.i}">העתקת הקישור</button><button data-act="grpfresh" data-v="${x.i}">קישור חדש במקומו</button><button data-act="grpdrop" data-v="${x.i}">ביטול הקישור</button></div>` : ''}
        ${x.r === 'car' && (ok || GS.cars || op) || x.r === 'car' ? `<div class="gnum"><span>כמה רכבים חוץ ממכם?</span><button data-act="grpcars" data-v="-1" aria-label="פחות">−</button><b>${GS.cars || '?'}</b><button data-act="grpcars" data-v="1" aria-label="יותר">+</button></div>` : ''}</li>`; };
    const cars = gCars().filter(x => x.r === 'car'), have = new Set(GS.inv.map(x => x.r)), ord = ['car', 'nav', 'kid', 'home'], inv = GS.inv.slice().sort((a, b) => ord.indexOf(a.r) - ord.indexOf(b.r) || a.t - b.t), left = inv.filter(x => !(g.sent || {})[x.i] && !x.o).length, wait = cars.filter(x => !x.rd).length;
    const next = GS.on === 1 ? '' : left ? `${left === 1 ? 'נשאר קישור אחד' : `נשארו ${left} קישורים`} לשלוח.` : GS.cars && cars.length < GS.cars ? `חסרים ${GS.cars - cars.length} רכבים.` : wait && cars.length ? `${wait === 1 ? 'רכב אחד' : wait + ' רכבים'} עוד לא לחצו "אנחנו מוכנים".` : cars.length ? 'כולם כאן, וכולם מוכנים.' : '';
    view.innerHTML = backTo() + `<h2>הקבוצה שלי</h2>
      <button class="gway" data-act="${r ? 'grproute' : 'routes'}"><span><small>${GS.on === 1 ? 'בדרך' : 'לאן'}</small><b>${esc(GS.n)}</b></span><i>${r ? 'למסלול' : 'לבחור מסלול'}</i></button>
      ${next ? `<p class="gnext" role="status">${next}</p>` : ''}
      <ul class="list glist">${inv.map(row).join('')}</ul>
      <div class="opts gadd">${ord.filter(k => k === 'home' || !have.has(k)).map(k => `<button class="opt" data-act="grpadd" data-v="${k}">+ ${have.has(k) ? 'עוד מישהו בבית' : { car: 'עוד רכבים', nav: 'מי שמנווט', kid: 'ילדים', home: 'מי שבבית' }[k]}</button>`).join('')}</div>
      ${cars.length ? `<h3>הרכבים <small>בוחרים מי האחרון</small></h3><ul class="list">${cars.map(x => `<li><div class="row"><i class="ki${x.rd ? ' on' : ''}"><svg viewBox="0 0 24 24">${x.rd ? G.check : G.wheel || G.point}</svg></i><span><b>${esc(x.n)}</b><small>${[vehName(x.v), x.rd ? 'מוכן' : 'עוד לא מוכן', x.p ? 'עדכון ' + gAgo(x.pt) : ''].filter(Boolean).join(' · ')}</small></span><button class="mini${GS.sw === x.id ? ' sel' : ''}" aria-pressed="${GS.sw === x.id}" data-act="grpsw" data-v="${x.id}">מאסף</button><button class="mini dots" data-act="grpkick" data-v="${x.id}" aria-label="הוצאת ${esc(x.n)} מהקבוצה">×</button></div></li>`).join('')}</ul>${GS.sw ? '' : '<p class="note">המאסף הוא הרכב האחרון. הוא סוגר שערים, ומסעי מזהירה אותו ואתכם כשרכב נשאר מאחור.</p>'}` : ''}
      ${GS.on === 1 ? (gDrive() ? '<button class="cta" data-act="grpdrive">חזרה לנסיעה</button>' : '<button class="cta" data-act="grpgo">ממשיכים לנסוע</button>') + '<button class="btn2" data-act="grpend">סיימנו: לעצור את השיתוף אצל כולם</button>' : `<button class="cta" data-act="grpgo">${GS.on === 2 ? 'יוצאים שוב' : 'יוצאים לדרך'}</button><p class="sub" style="margin-top:6px">בלחיצה הזאת הרכבים והבית מתחילים לראות איפה אתם.</p>`}
      <details class="mmore"${gOpenI === 'more' ? ' open' : ''}><summary>עוד למובילים</summary>
        <label class="lbl" for="gCall">שיחה קבוצתית: קישור לשיחה או לקבוצה בוואטסאפ</label><div class="gcall"><input class="field" id="gCall" dir="ltr" maxlength="120" placeholder="https://call.whatsapp.com/…" value="${esc(GS.call)}"><button class="mini" data-act="grpcall">שמירה</button></div><p class="note">בוואטסאפ: "שיחות", ואז "יצירת קישור לשיחה". אצל כל הרכבים יופיע כפתור "שיחה".</p>
        <div class="two"><button class="btn2" data-act="duel">משחק בין הרכבים</button>${r ? '<button class="btn2" data-act="tellhome">להודיע עד מתי</button>' : '<button class="btn2" data-act="guide">לפני שיוצאים</button>'}</div>${r && !r.temp && !r.cat ? '<button class="btn2" data-act="crewwith" style="margin-top:8px">טיול לתאריך אחר, עם תוכנית וציוד</button>' : ''}
        <button class="btn2 quiet" data-act="grpdel">סגירת הקבוצה ומחיקתה</button></details>`;
    if (arguments[0] !== true) { snap(wide() ? 'half' : 'full'); view.scrollTop = 0; } else view.scrollTop = y0;
  }
  const gText = (g, x, again) => { const u = gUrl(g, x.i, x.r), w = GS.n + (g.km ? `, ${fmtKm(g.km)} ק"מ` : ''), h = again ? 'תזכורת: ' : ''; return x.r === 'car' ? `${h}נוסעים יחד: ${w}.\n\nהקישור לכל הרכבים בקבוצה שלנו. נכנסים, כותבים שם, ורואים על המפה את המסלול ואיפה כולם:\n${u}\n\nנכנסים לפני שיוצאים, כשיש קליטה. אין מה להתקין.`
    : x.r === 'nav' ? `${h}הניווט אצלך: ${w}.\n\nכאן נפתחים המסלול שלנו, איפה כל הרכבים ומה יש בדרך:\n${u}` : x.r === 'kid' ? `${h}משחק לדרך, לטלפון של הילדים: ${w}.\nהמפה נחשפת כשנוסעים, ובכל תחנה מחכה משהו.\n${u}\n\nפותחים לפני שיוצאים. המסך אצל הנוסעים, לא אצל הנהג.` : `${h}${GS.on === 1 ? 'יצאנו' : 'יוצאים'} לדרך: ${w}.\n\nכאן רואים בערך איפה אנחנו, עד שנסיים:\n${u}\n\nאין עדכון כמה דקות? בשטח אין תמיד קליטה, וזה רגיל.`; };
  function gSend(i, again) { const g = grp(), x = GS && GS.inv.find(q => q.i === i); if (!x) return; const s = Object.assign({}, g.sent || {}), first = !s[i]; s[i] = Date.now(); const t = gText(g, x, again && !first); gKeep({ sent: s }); sendText(GROLE[x.r][0], t); setTimeout(gDraw, 300); }
  async function gNew() {
    const by = ($('#gBy') || {}).value.trim().slice(0, 30); if (by.length < 2) return toast('כותבים שם, כדי שידעו ממי הקישור.'); if (!gD.w.length) return toast('מסמנים מי איתכם.'); if (REST.on || gBusy) return; if (navigator.onLine === false) return toast('כדי להכין קישורים צריך קליטה.'); gD.by = by; LS.set('masei.nick', by); gBusy = true;
    const r = selRoute(), W = r && !r.temp && r.cat !== 'trail' ? r : null, b = view.querySelector('[data-act=grpnew]'); if (b) { b.disabled = true; b.textContent = 'מכין…'; }
    try { let j = await srvCall('/grp', Object.assign({ new: 1, by, veh: gD.veh || '' }, gWay(W))); LS.set('masei.grp', { id: j.id, key: j.key, by, n: j.n, rid: W ? W.id : '', km: W ? W.km : 0, t: Date.now(), sent: {} }); GS = null; const k = { id: j.id, key: j.key };
      for (const w of ['car', 'nav', 'kid', 'home'].filter(x => gD.w.includes(x))) j = await srvCall('/grp', Object.assign({ do: 'inv', r: w }, k)); gBusy = false; gD = null; srvCount('grp'); gSet(j); gLoop(); grpView(); }
    catch (e) { gBusy = false; if (grp()) { grpView(); gTick(true); } else { if (b) { b.disabled = false; b.textContent = 'להכין את הקישורים'; } toast(e.code === 429 ? 'יש עומס כרגע. מנסים שוב עוד מעט.' : 'לא הצלחנו להכין עכשיו. צריך קליטה.', 4200); } }
  }
  async function gGo() {                             // setting out: the group first, and then the drive itself, along the route or without one
    const g = grp(); if (!g) return; voicePrime(); const r = state.routes.find(q => q.id === g.rid); if (!GS || GS.on !== 1) { try { gSet(await gCall({ do: 'go' })); } catch (e) { if (gErr(e)) return; toast('אין קליטה: הנסיעה מתחילה, והקבוצה תראה אתכם כשתהיה.', 4600); gKeep({ go: 1 }); } }
    if (gDrive()) return state.nav ? navBar() : recBar(); if (r) { state.sel = r.id; openRoute(r.id); startGpsNav(r); } else freeGo();
  }
  function freeGo() { if (REST.on) return; voicePrime(); LS.set('masei.recHow', 1); srvCount('free'); record(true); }
  async function gStart(r) {                         // the leader pressed "setting out" on the route itself: the group sets out with him, without a second button
    const g = grp(); if (!g || !g.key || !GS || GS.on === 1 || g.rid !== r.id && !(r.dest && !g.rid)) return; try { gSet(await gCall({ do: 'go' })); } catch (e) { gKeep({ go: 1 }); }
  }
  function gAfter(done) {                            // the drive stopped: at the end of the way the sharing stops with it; in the middle the leader is told that the group is still open
    if (!gLead() || !gNow()) return void gDraw(); if (done) return void gEnd(); setTimeout(() => { if (!gDrive() && gNow()) toast('הקבוצה עוד פתוחה. סיימתם? "הקבוצה שלי", ואז "סיימנו".', 6000); }, 2600); gDraw();
  }
  async function gEnd() { const j = await gDo({ do: 'end' }); if (j) { toast('נעצר. אף אחד כבר לא רואה איפה אתם.', 4200); } }
  // ---- whoever was invited to drive or to navigate
  async function grpLand(id, i) {                    // the link was opened: who sent it, what for, and one button
    if (!id) { if (!gLand) return home(); id = gLand.id; i = gLand.i; }
    const g = grp(); if (g && g.id === id) return g.key ? grpView() : grpMe(); cur = grpLand; gLand = { id, i }; view.innerHTML = '<h2>פותחים את ההזמנה…</h2>'; snap(wide() ? 'half' : 'full');
    let j; try { j = await srvCall('/grp', { id, i }); } catch (e) { if (cur === grpLand) view.innerHTML = `<button class="back" data-act="home">› למסעי</button><h2>${e.code === 404 || e.code === 410 ? 'הקישור הזה כבר סגור' : 'ההזמנה לא נפתחה'}</h2><p class="lead2">${e.code === 404 || e.code === 410 ? 'הנסיעה הסתיימה, או שהמוביל החליף קישור. מבקשים ממנו אחד חדש.' : 'כדי להצטרף צריך קליטה, פעם אחת.'}</p>${e.code === 404 || e.code === 410 ? '' : '<button class="cta" data-act="grpretry">לנסות שוב</button>'}`; return; }
    if (j.role === 'kid' || j.role === 'home') { location.href = MASA_URL + '#g=' + id + '.' + i; return; }
    gLand = Object.assign(j, { id, i, veh: regOk() ? REG().veh || '' : '', name: regOk() ? REG().name : String(LS.get('masei.nick', '') || '') }); if (cur === grpLand) gLandDraw();
  }
  function gLandDraw() {
    cur = gLandDraw; const j = gLand, nb = $('#gBy'); if (!j) return home(); if (nb && nb.value) j.name = nb.value; const car = j.role === 'car', by = esc(j.by), had = grp();
    view.innerHTML = `<p class="gfrom">${car ? 'הזמנה לנסיעה' : 'הניווט אצלכם'}</p><h2>${by} ${car ? 'מזמין אתכם לנסוע יחד' : 'מבקש שתנווטו'}</h2><p class="gwhere">${esc(j.n)}</p><p class="sub">${j.on === 1 ? 'הקבוצה כבר בדרך' : j.on === 2 ? 'הנסיעה הסתיימה' : 'עוד לא יצאו'}${j.in > 1 ? ` · ${j.in} רכבים בפנים` : ''}</p>
      <ul class="facts ok">${car ? '<li>המסלול נפתח אצלכם, עם הניווט.</li><li>רואים על המפה את כל הרכבים של הקבוצה, ומסעי אומרת כשמישהו נשאר מאחור.</li><li>הודעות מוכנות בלחיצה: "חכו לנו", "עוצרים רגע", "צריך עזרה".</li>' : '<li>המסלול נפתח אצלכם, וגם איפה כל הרכבים.</li><li>רואים מה יש בדרך, ושולחים הודעות במקום הנהג.</li>'}</ul>
      <label class="lbl" for="gBy">השם שלכם בקבוצה</label><input class="field" id="gBy" maxlength="30" autocomplete="given-name" value="${esc(j.name)}">${car ? `<h3>הרכב <small>לא חובה</small></h3><div class="seg wrap" role="radiogroup" aria-label="הרכב">${ME_Q.veh.map(o => `<button role="radio" aria-checked="${j.veh === o[0]}" class="${j.veh === o[0] ? 'on' : ''}" data-act="grpveh" data-v="${o[0]}">${o[1]}</button>`).join('')}</div>` : ''}
      ${INAPP ? '<p class="note warnbox"><b>נפתח בתוך אפליקציה אחרת.</b> כדי שהניווט יעבוד: שלוש הנקודות למעלה, "פתיחה בדפדפן", ואז מצטרפים.</p>' : ''}
      ${had ? `<p class="note">אתם כבר בקבוצה אחרת, "${esc(had.n || '')}". ההצטרפות מחליפה אותה.</p>` : ''}<button class="cta" data-act="grpjoin">${car ? 'מצטרפים' : 'נכנסים'}</button>
      <p class="note">${car ? 'המיקום שלכם נראה רק לרכבים של הקבוצה, ורק כשאתם נוסעים איתה. נשמר המקום האחרון בלבד, והוא נמחק בסיום. אפשר לצאת בכל רגע.' : 'המיקום שלכם לא נשלח.'}</p><button class="btn2 quiet" data-act="home">לא עכשיו</button>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  async function gJoin() {
    const j = gLand, n = ($('#gBy') || {}).value.trim().slice(0, 30); if (!j || gBusy) return; if (n.length < 2) return toast('כותבים שם, כדי שהמוביל ידע מי נכנס.'); j.name = n; LS.set('masei.nick', n); gBusy = true; const b = view.querySelector('[data-act=grpjoin]'); if (b) { b.disabled = true; b.textContent = 'נכנסים…'; }
    const had = grp(); try { const a = await srvCall('/grp', { id: j.id, i: j.i, join: 1, n, veh: j.role === 'car' ? j.veh || '' : '' }); if (had && !had.key) srvCall('/grp', Object.assign(gAuth(had), { out: 1 })).catch(() => { /* it goes by itself */ }); LS.set('masei.grp', { id: j.id, m: a.m, tok: a.tok, role: j.role, by: a.by, n: a.n, t: Date.now() }); GS = null; gBusy = false; gLand = null; srvCount('join'); gSet(a); gLoop(); hashWas = location.hash; try { history.replaceState(history.state, '', location.pathname + location.search); hashWas = ''; } catch (e) { /* the address stays */ } await gFetchWay(); grpMe(); }
    catch (e) { gBusy = false; if (b) { b.disabled = false; b.textContent = 'לנסות שוב'; } toast(e.code === 410 || e.code === 404 ? 'הקישור כבר סגור. מבקשים חדש.' : 'לא נכנסנו. צריך קליטה.', 4200); }
  }
  async function gFetchWay() { try { const w = await gCall({ way: 1 }); gKeep({ l: w.l || '', km: +w.km || 0, got: 1 }); if (cur === grpMe) grpMe(true); } catch (e) { /* asked again from the screen */ } }
  const gRoute = g => g && g.l ? crewRoute(g.l.replace(/^ln=([\w-]+).*/, 'ln=$1')) || (g.l.startsWith('ln=') ? state.routes.find(r => r.id === g.l.slice(3).split('&')[0]) : null) : null;
  function grpMe() {
    const g = grp(); if (!g) return home(); if (g.key) return grpView(); cur = grpMe; const y0 = view.scrollTop; if (!GS) { GS = LS.get('masei.grpS', null); gAt = 0; gTick(true); } if (!GS) { view.innerHTML = backTo() + '<h2>פותחים…</h2>'; snap(wide() ? 'half' : 'full'); return; }
    const me = GS.m.find(x => x.id === g.m) || {}, nav = g.role === 'nav', r = gRoute(g), L = gCars(), loc = geoPerm === 'granted' || !!state.pos, S = [];
    S.push(r ? [1, 'המסלול אצלכם', `${fmtKm(r.km)} ק"מ`, 'grpopen', 'למסלול'] : g.l ? [0, 'המסלול עוד לא נפתח אצלכם', 'נוגעים פעם אחת, כשיש קליטה', 'grpopen', 'פתיחה'] : [1, g.km ? 'המסלול ארוך מדי לקישור' : 'נוסעים בלי מסלול קבוע', g.km ? 'את הרכבים רואים גם בלעדיו. למסלול עצמו מבקשים קובץ מהמוביל' : 'נוסעים אחרי המוביל, ורואים אותו על המפה']);
    if (r && CAN_SAVE) { const miss = routePacks(r).filter(x => !packOk(x.id)); if (miss.length) S.push([0, 'המפה של האזור עוד לא בטלפון', 'בשטח אין תמיד קליטה', 'grpopen', 'הורדה']); else if (routePacks(r).length) S.push([1, 'המפה של האזור בטלפון', 'עובדת גם בלי קליטה']); }
    if (!nav) S.push(loc ? [1, 'המיקום מאושר', 'הקבוצה תראה אתכם כשתיסעו'] : [0, 'המיקום עוד לא אושר', 'מאשרים עכשיו, ולא בשטח', 'grploc', 'אישור']);
    view.innerHTML = backTo() + `<h2>נוסעים עם ${esc(GS.by)}</h2><p class="gwhere">${esc(GS.n)}</p>${GS.on === 2 ? '<p class="gnext">הנסיעה הסתיימה. כבר לא רואים זה את זה.</p>' : `<p class="gnext" role="status">${GS.on === 1 ? 'הקבוצה בדרך.' : 'מחכים שהמוביל ייצא. אפשר להתכונן בינתיים.'}${GS.sw === g.m ? ' <b>אתם המאסף:</b> אחרונים, וסוגרים שערים.' : ''}</p>`}
      <ul class="list rdy">${S.map(x => `<li><div class="row"><i class="ki${x[0] ? ' on' : ''}"><svg viewBox="0 0 24 24">${x[0] ? G.check : '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16v.5"/>'}</svg></i><span><b>${x[1]}</b><small>${x[2]}</small></span>${x[3] ? `<button class="mini" data-act="${x[3]}">${x[4]}</button>` : ''}</div></li>`).join('')}</ul>
      ${GS.on === 2 ? '' : nav ? `<button class="cta" data-act="${gNow() ? 'grpmap' : 'grpopen'}"${!gNow() && !g.l ? ' hidden' : ''}>${gNow() ? 'איפה כולם על המפה' : 'לראות את המסלול'}</button>` : gDrive() ? '<button class="cta" data-act="grpdrive">חזרה לנסיעה</button>' : `<button class="cta" data-act="grpride">יוצאים לדרך</button>`}${GS.on === 2 || nav ? '' : `<button class="btn2" data-act="grprd" aria-pressed="${!!me.rd}">${me.rd ? 'המוביל רואה שאתם מוכנים. לשינוי' : 'אנחנו מוכנים: להודיע למוביל'}</button>`}
      ${gMsgs()}<h3>בקבוצה <small>${L.length === 1 ? 'רכב אחד' : L.length + ' רכבים'}</small></h3><ul class="list">${gList(L.map(x => ({ x })))}</ul>
      <button class="btn2 quiet" data-act="grpout">יציאה מהקבוצה</button>`;
    if (arguments[0] !== true) { snap(wide() ? 'half' : 'full'); view.scrollTop = 0; } else view.scrollTop = y0;
  }
  const gList = L => L.map(({ x, gap }, i) => `<li><div class="row"><i class="ki${x.r === 'lead' ? ' on' : ''}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor">${GROLE.car[2]}</svg></i><span><b>${gName(x)}${GS.sw === x.id ? ', המאסף' : ''}${x.id === gMe() ? ' (אתם)' : ''}</b><small>${[gap ? fmtD(gap / 1000) + ' מאחורי הרכב שלפניו' : '', x.st != null && Date.now() / 1000 - x.stt < 3600 ? `"${GST[x.st]}", ${gAgo(x.stt)}` : '', x.x && Date.now() / 1000 - x.xt < 3600 ? `"${esc(x.x)}"` : '', x.id !== gMe() && x.pt && GS.on === 1 ? 'עדכון ' + gAgo(x.pt) : GS.on !== 1 ? (x.r === 'lead' ? '' : x.rd ? 'מוכן' : 'מתכונן') : ''].filter(Boolean).join(' · ')}</small></span></div></li>`).join('');
  // On the rescue screen: the vehicles of the group are nearer than any volunteer, so they are told first (0.37). It does not replace the request to Liri
  const gHelp = () => { const g = grp(), o = gCars().filter(x => x.id !== gMe()).length; return g && gNow() && (g.key || g.role === 'car' || g.role === 'nav') && o ? `<h3>הקבוצה שלכם קרובה יותר</h3><button class="btn2 red" data-act="grphelp">"צריך עזרה" לכל הרכבים שאיתכם</button><p class="sub">ההודעה מופיעה אצלם במסך הנסיעה${g.role === 'nav' ? '' : ', עם המיקום שלכם במפה'}. היא תלויה בקליטה.</p>` : ''; };
  const gMsgs = () => gNow() ? `<h3>הודעה לכל הרכבים</h3><div class="ghail">${[3, 2, 1, 4, 5, 6, 8, 0].map(i => `<button class="btn2${i === 4 ? ' red' : ''}" data-act="grpst" data-v="${i}">${GST[i]}</button>`).join('')}</div>${gDrive() ? '' : '<div class="gcall"><input class="field" id="gX" maxlength="80" placeholder="או כמה מילים משלכם" aria-label="כמה מילים לקבוצה"><button class="mini" data-act="grpx">שליחה</button></div>'}${GS.call ? `<a class="btn2" target="_blank" rel="noopener" href="${esc(GS.call)}">שיחה עם כולם בוואטסאפ</a>` : ''}` : '';
  function grpIn() {                                 // inside the drive: the order of the vehicles and the ready words, and back to the road
    const g = grp(); if (!g || !GS) return; cur = grpIn; const y0 = view.scrollTop, L = gRow(), rest = gCars().filter(x => !L.some(q => q.x.id === x.id)).map(x => ({ x }));
    view.innerHTML = backTo() + `<h2>הקבוצה</h2>${gMsgs()}<h3>הרכבים <small>מהראשון לאחרון</small></h3><ul class="list">${gList(L.concat(rest))}</ul><p class="note">העדכון תלוי בקליטה. מי שלא רואה במראה את הרכב שאחריו עוצר, כמו תמיד.</p>${g.key ? '<button class="btn2" data-act="grp">קישורים וניהול הקבוצה</button>' : ''}`;
    if (arguments[0] !== true) { snap(wide() ? 'half' : 'full'); view.scrollTop = 0; } else view.scrollTop = y0;
  }
  async function grpAct(a, t) {
    const v = t.dataset.v, g = grp(), x = GS && GS.inv ? GS.inv.find(q => q.i === v) : null;
    if (a === 'grp') { gOpenI = ''; grpView(); return void gTick(true); } if (a === 'grpme') { grpMe(); return void gTick(true); } if (a === 'grpin') { grpIn(); return void gTick(true); }
    if (a === 'grpw') { gD.by = ($('#gBy') || {}).value || gD.by; gD.w = gD.w.includes(v) ? gD.w.filter(q => q !== v) : gD.w.concat(v); const y = view.scrollTop; grpView(); view.scrollTop = y; return; } if (a === 'grpnew') return gNew(); if (a === 'grpjoin') return gJoin(); if (a === 'grpretry') return grpLand(gLand.id, gLand.i);
    if (a === 'grpveh') { gLand.name = ($('#gBy') || {}).value || ''; gLand.veh = gLand.veh === v ? '' : v; const y = view.scrollTop; gLandDraw(); view.scrollTop = y; return; } if (!g) return home();
    if (a === 'grpsend') return gSend(v, x && !gGood(x, g)); if (a === 'grpmore') { gOpenI = gOpenI === v ? '' : v; const y = view.scrollTop; grpView(true); view.scrollTop = y; return; }
    if (a === 'grpcopy') { try { await navigator.clipboard.writeText(gUrl(g, v, x.r)); const s = Object.assign({}, g.sent || {}); s[v] = Date.now(); gKeep({ sent: s }); toast('הקישור הועתק.'); gDraw(); } catch (e) { toast('ההעתקה לא עבדה. אפשר לשלוח אותו בכפתור.'); } return; }
    if (a === 'grpadd') { let n = ''; if (v === 'home' && GS.inv.some(q => q.r === 'home')) { n = ['עוד מישהו'][0] + ' ' + GS.inv.filter(q => q.r === 'home').length; } const j = await gDo({ do: 'inv', r: v, n }); if (j && j.i) gSend(j.i); return; }
    if (a === 'grpfresh') { const j = await gDo({ do: 'inv', r: x.r, n: x.n }); if (j) { await gDo({ do: 'drop', i: v }); gOpenI = ''; gDraw(); toast('יש קישור חדש. הקודם כבר לא עובד. שולחים את החדש.', 4600); } return; }
    if (a === 'grpdrop' || a === 'grpkick') { if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'בטוח?'; return; } gOpenI = ''; return void gDo(a === 'grpdrop' ? { do: 'drop', i: v } : { do: 'drop', m: v }); }
    if (a === 'grpcars') { const n = Math.max(0, Math.min(30, (GS.cars || 0) + +v)); GS.cars = n; const y = view.scrollTop; grpView(true); view.scrollTop = y; clearTimeout(gNumT); gNumT = setTimeout(() => gDo({ do: 'set', cars: n }), 700); return; }
    if (a === 'grpsw') return void gDo({ do: 'sweep', m: GS.sw === v ? '' : v }); if (a === 'grpcall') { const c = $('#gCall').value.trim(); gOpenI = 'more'; $('#gCall').blur(); return void gDo({ do: 'set', call: c }, c ? 'נשמר. הכפתור "שיחה" מופיע אצל כל הרכבים.' : 'הקישור הוסר.'); }
    if (a === 'grpgo') return gGo(); if (a === 'grpend') return gEnd(); if (a === 'grpdel') { if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'לוחצים שוב כדי לסגור אצל כולם'; return; } try { await gCall({ do: 'del' }); } catch (e) { if (!e.code) return toast('צריך קליטה בשביל זה.'); } LS.set('masei.grp', null); LS.set('masei.grpS', null); GS = null; gDraw(); toast('הקבוצה נסגרה ונמחקה.'); return gDrive() ? state.nav ? navBar() : recBar() : home(); }
    if (a === 'grpmove') { const r = selRoute(); if (!r) return; const j = await gDo(Object.assign({ do: 'set' }, gWay(r)), 'הקבוצה עברה למסלול הזה.'); if (j) { gKeep({ rid: r.id, km: r.km, n: j.n }); gDraw(); } return; }
    if (a === 'grproute') { const r = state.routes.find(q => q.id === g.rid); return r && !gDrive() ? openRoute(r.id) : undefined; } if (a === 'grpdrive') return state.nav ? navBar() : state.rec ? recBar() : home();
    if (a === 'grpopen') { const r = gRoute(g); if (r) return openRoute(r.id); if (!g.l) { await gFetchWay(); return; } if (!openLink('#' + g.l)) toast('המסלול לא נפתח. מנסים שוב כשיש קליטה.'); return; }
    if (a === 'grpride') { const r = gRoute(g); voicePrime(); if (r) { openRoute(r.id); return startGpsNav(r); } return freeGo(); } if (a === 'grploc') return startWatch(() => { geoPerm = 'granted'; grpMe(true); }, true);
    if (a === 'grphelp') { t.disabled = true; const j = await gDo({ st: 4 }, 'נשלח לכל הרכבים.'); if (j) t.textContent = 'נשלח לכל הרכבים'; else t.disabled = false; return; }
    if (a === 'grprd') { const me = GS.m.find(q => q.id === g.m); return void gDo({ rd: me && me.rd ? 0 : 1 }, me && me.rd ? '' : 'המוביל רואה שאתם מוכנים.'); } if (a === 'grpst') { t.disabled = true; const j = await gDo({ st: +v }, 'נשלח לכל הרכבים.'); if (j && gDrive()) state.nav ? navBar() : recBar(); return; }
    if (a === 'grpx') { const w = $('#gX').value.trim(); if (!w) return; $('#gX').blur(); return void gDo({ x: w }, 'נשלח לכל הרכבים.'); } if (a === 'grpmap') { const P = gCars().filter(q => q.p).map(q => q.p); if (!P.length) return toast('עוד אין מיקום מהרכבים.'); const X = P.map(p => p[0]), Y = P.map(p => p[1]); map.fitBounds([[Math.min(...X) - .003, Math.min(...Y) - .003], [Math.max(...X) + .003, Math.max(...Y) + .003]], { padding: pad(), maxZoom: 15 }); return snap('peek'); }
    if (a === 'grpout') { if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'לוחצים שוב כדי לצאת'; return; } try { await gCall({ out: 1 }); } catch (e) { /* the leader sees that nothing comes any more */ } LS.set('masei.grp', null); LS.set('masei.grpS', null); GS = null; gDraw(); toast('יצאתם מהקבוצה.'); return home(); }
  }
  async function gGate() {                           // a first visit from an invitation: whoever sent it is told above the terms, so that it is clear why this opened
    const m = /^#g=([0-9a-f]{12})\.([0-9a-f]{8})/.exec(location.hash), c = $('#first .card'); if (!m || !c || !SRV) return; const p = document.createElement('p'); p.className = 'ggate'; p.textContent = 'קיבלתם הזמנה לנסיעה. מאשרים כאן פעם אחת, ונכנסים ישר אליה.'; c.prepend(p); try { const j = await srvCall('/grp', { id: m[1], i: m[2] }); if (j.role === 'kid' || j.role === 'home') return void (location.href = MASA_URL + location.hash); p.innerHTML = `<b>${esc(j.by)} ${j.role === 'car' ? 'מזמין אתכם לנסוע יחד' : 'מבקש שתנווטו'}</b>${esc(j.n)}. מאשרים כאן פעם אחת, ונכנסים ישר.`; } catch (e) { /* the first words are enough */ }
  }
  if (grp()) setTimeout(() => { GS = GS || LS.get('masei.grpS', null); gLoop(); gTick(true); }, 3000);

  // ---------- a trip that is open to others (0.14): a public page without names or the meeting point, a board that the administrator approves, and a picture for a post ----------
  const okGo = g => g && /^[0-9a-f]{10}$/.test(g.id) && typeof g.name === 'string' && /^\d{4}-\d\d-\d\d$/.test(g.date), okJoin = u => /^https:\/\/chat\.whatsapp\.com\/[A-Za-z0-9]{10,40}$/.test(u || ''), okSite = u => /^https:\/\/www\.wayofisrael\.co\.il\//.test(u || '');
  const goList = () => (Array.isArray(srvData().go) ? srvData().go : []).filter(g => okGo(g) && crewIn(g) >= 0), goUrl = id => APP_URL + '#go=' + id;
  const goRow = g => `<li><button class="row" data-act="go1" data-id="${g.id}"><i class="ki"><svg viewBox="0 0 24 24">${g.org ? G.place : G.line}</svg></i><span><b>${esc(g.name)}</b><small>${crewDate(g)} · ${esc(g.area || '')}</small></span><span class="chev">‹</span></button></li>`;
  let TR = null, trP = null;                          // the trips of the nonprofit, as they stand on its site (trips.json). One that has a page here too is shown once
  const ensureTr = () => trP || (trP = getJSON(BASE + 'trips.json').then(j => { TR = j && Array.isArray(j.t) ? j.t.filter(x => x && typeof x.n === 'string' && /^\d{4}-\d\d-\d\d$/.test(x.d) && /^[a-z0-9-]+$/.test(x.u)) : null; if (!TR) trP = null; return TR; }));
  const trList = () => { const il = ilParts(new Date()), t = `${il.y}-${String(il.m).padStart(2, '0')}-${String(il.d).padStart(2, '0')}`, have = new Set(goList().filter(g => g.org).map(g => g.date)); return (TR || []).filter(x => (x.e || x.d) >= t && !have.has(x.d)); };
  const trDate = x => { const [y, m, d] = x.d.split('-').map(Number), [, m2, d2] = (x.e || x.d).split('-').map(Number); return (x.e && x.e !== x.d ? (m === m2 ? `${d}–${d2}.${m}` : `${d}.${m}–${d2}.${m2}`) : `${d}.${m}`) + '.' + y; };
  const trRow = x => `<li><a class="row" target="_blank" rel="noopener" href="${SITE}/${encodeURI('טיולים-קרובים')}/${x.u}"><i class="ki"><svg viewBox="0 0 24 24">${G.place}</svg></i><span><b>${esc(x.n)}</b><small><bdi dir="ltr">${trDate(x)}</bdi>${x.a ? ' · ' + esc(x.a) : ''}</small></span><span class="chev">‹</span></a></li>`;
  function goBoard() {
    cur = goBoard; const a = goList(), org = a.filter(g => g.org), usr = a.filter(g => !g.org); if (!TR) ensureTr().then(x => { if (x && cur === goBoard) goBoard(); });
    view.innerHTML = backTo() + `<h2>טיולים קרובים</h2>
      <h3>של העמותה</h3><ul class="list">${org.map(g => [g.date, goRow(g)]).concat(trList().map(x => [x.d, trRow(x)])).sort((p, q) => p[0] < q[0] ? -1 : 1).map(x => x[1]).join('')}<li><a class="row" target="_blank" rel="noopener" href="${SITE}/${encodeURI('טיולים-קרובים')}"><i class="ki"><svg viewBox="0 0 24 24">${G.line}</svg></i><span><b>לוח הטיולים באתר</b><small>פרטים והרשמה, וגם טיולים שהיו</small></span><span class="chev">‹</span></a></li></ul>
      <h3>של משתמשים</h3>${usr.length ? `<ul class="list">${usr.map(goRow).join('')}</ul>` : '<p class="note">עוד אין כאן טיולים. אפשר להיות הראשונים: פותחים טיול, ובוחרים "לפרסם את הטיול".</p>'}
      <button class="btn2" data-act="crewnew">לפתוח טיול</button>
      <p class="note">טיול של משתמש מאורגן על ידי מי שפרסם אותו, ולא על ידי העמותה. העמותה בודקת רק את הנוסח, ולא את המסלול, את הרכבים או את המארגן. ${RESP.replace('⚠️ ', '')}</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  let goCur = null;
  async function goOpen(id) {
    if (state.nav || state.rec || state.plan) return; let g = goList().find(x => x.id === id); if (g) { goCur = g; goView(); }
    if (!SRV) return toast('הטיול נפתח בכתובת של מסעי עצמה.');
    try { const j = await srvCall('/go?id=' + id); if (!okGo(j.go)) throw new Error('go'); goCur = j.go; if (!state.nav && !state.rec && !state.plan && (!g || cur === goView)) goView(); } catch (e) { if (e.code === 404) { toast('הטיול הזה כבר לא פתוח.', 5000); if (g && cur === goView) goBoard(); } else if (!g) toast('כדי לפתוח את הטיול צריך קליטה.', 5000); }
  }
  function goView() {
    const g = goCur; if (!okGo(g)) return home(); cur = goView; const past = crewIn(g) + crewDays(g) <= 0;
    view.innerHTML = `<button class="back" data-act="goboard">› טיולים קרובים</button><h2>${esc(g.name)}</h2><div class="chips"><span class="chip good">${crewWhen(g)}</span><span class="chip">${crewDate(g)}</span>${g.area ? `<span class="chip">${esc(g.area)}</span>` : ''}<span class="chip">${g.org ? 'טיול של העמותה' : 'טיול של משתמש'}</span></div>
      ${g.car ? `<h3>איזה רכב צריך</h3><p class="lead2">${esc(g.car)}</p>` : ''}${L(g.routes, 6).length ? `<h3>המסלול</h3><p class="lead2">${L(g.routes, 6).map(esc).join('<br>')}</p>` : ''}${g.lead ? `<h3>מי מארגן</h3><p class="lead2">${esc(g.lead)}</p>` : ''}
      ${past ? '<p class="note">הטיול הזה כבר היה.</p>' : okSite(g.site) && g.org ? `<a class="cta" target="_blank" rel="noopener" href="${esc(g.site)}">לפרטים ולהרשמה באתר</a>` : okJoin(g.join) ? `<a class="cta" target="_blank" rel="noopener" href="${esc(g.join)}">להצטרף לקבוצת הוואטסאפ</a><p class="sub" style="margin-top:6px">בקבוצה, חברי הקבוצה רואים את המספר שלכם. המארגן מחליט מי מצטרף.</p>` : '<p class="note">המארגן לא הוסיף קישור להצטרפות. שואלים את מי ששיתף אתכם.</p>'}
      <button class="btn2" data-act="gopost">לשתף עם חברים</button>
      <p class="note warnbox">${g.org ? '' : 'הטיול מאורגן על ידי מי שפרסם אותו, ולא על ידי העמותה. '}${crewResp(g)}</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  let openD = null;
  function openView() {                              // the organizer: a public page, and a request for the board
    const c = state.crew; if (!okCrew(c) || !c.key) return home(); cur = openView; const t = c.trip; openD = openD || { area: t.area || '', join: t.join || '', board: true }; const d = openD;
    view.innerHTML = `<button class="back" data-act="crewback">› חזרה לטיול</button><h2>לפרסם את הטיול</h2><p class="sub">נפתח דף ציבורי, ומוכנים תמונה וטקסט לפוסט. שמות המשתתפים, התוכנית ונקודת המפגש לא מופיעים בו.</p>
      <label class="lbl" for="opArea">באיזה אזור (חובה, בלי מקום מדויק)</label><input class="field" id="opArea" maxlength="60" autocomplete="off" placeholder="למשל: מדבר יהודה" value="${esc(d.area)}">
      <label class="lbl" for="opJoin">קישור הזמנה לקבוצת וואטסאפ של הטיול</label><input class="field" id="opJoin" maxlength="80" dir="ltr" inputmode="url" autocomplete="off" placeholder="https://chat.whatsapp.com/…" value="${esc(d.join)}">
      <p class="sub">כך מצטרפים, בלי לפרסם טלפון. ממליצים על קבוצה חדשה, עם אישור מנהל להצטרפות.</p>
      <button class="check${d.board ? ' on' : ''}" role="checkbox" aria-checked="${!!d.board}" data-act="opboard"><i></i><span>לבקש שהטיול יופיע גם ב"טיולים קרובים" במסעי, אחרי אישור של העמותה</span></button>
      <button class="cta" data-act="opsave">${t.go ? 'שמירה' : 'פתיחת הדף הציבורי'}</button>${t.go ? '<button class="btn2 quiet" data-act="opoff">לסגור את הדף הציבורי</button>' : ''}
      <p class="note">מי שמפרסם טיול אחראי לארגון שלו ולמה שכתב. העמותה לא מארגנת אותו, ויכולה לא לאשר או להסיר.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  async function openSend(on) {
    const c = state.crew; openD = { area: $('#opArea').value.trim(), join: $('#opJoin').value.trim(), board: openD.board }; const d = openD;
    if (on && !d.area) return toast('כותבים אזור.'); if (on && d.join && !okJoin(d.join)) return toast('הקישור צריך להתחיל ב-https://chat.whatsapp.com/', 5200);
    try { await srvCall('/trip/pub', on ? { id: c.id, key: c.key, on: 1, area: d.area, join: d.join, board: d.board ? 1 : 0 } : { id: c.id, key: c.key, on: 0 }); state.crew = await crewPull(c.id); openD = null; if (on) { goCur = goOf(state.crew); postView('crewback'); toast(d.board ? 'הדף פתוח. ללוח הטיולים הוא ייכנס אחרי אישור.' : 'הדף פתוח.', 5200); } else { crewView(); toast('הדף הציבורי נסגר.'); } }
    catch (e) { toast(e.code ? 'השרת לא קיבל את הפרטים.' : 'אין חיבור לשרת. מה שכתבתם נשאר, ומנסים שוב.', 5200); }
  }
  const goOf = c => Object.assign({}, c.trip, { id: c.trip.go || '', routes: (c.trip.routes || []).map(r => r.n), lines: (c.trip.routes || []).map(r => crewRoute(r.l)).filter(Boolean).map(r => r.parts) });
  // The picture: the trip's name, its days and area, and the line of the route when this phone has it. Drawn here, with no photo and nothing invented.
  let postB = null, postN = 0;
  async function postCard(p) {
    const W = 1080, H = (p.parts || []).flat().length > 1 ? 1350 : 1000, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'), F = 'Rubik, system-ui, sans-serif';
    try { await Promise.all([document.fonts.load('700 120px Karantina', p.name), document.fonts.load('500 44px Rubik', p.name), document.fonts.load('700 44px Rubik', p.name)]); } catch (e) { /* the system's letters will do */ }
    const img = await new Promise(res => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = BASE + 'logo.svg'; });
    g.fillStyle = '#13204A'; g.fillRect(0, 0, W, H); g.direction = 'rtl'; g.textAlign = 'right'; g.textBaseline = 'alphabetic'; const R = W - 84;
    if (img) g.drawImage(img, R - 104, 76, 104, 104); g.fillStyle = '#F2B824'; g.font = `700 66px Karantina, ${F}`; g.fillText('ידיעת דרך', R - 128, 134); g.fillStyle = '#CFC7B8'; g.font = `500 27px ${F}`; g.fillText('מסעי · ניווט שטח 4X4', R - 128, 174);
    const wrap = (t, font, w) => { g.font = font; const out = ['']; for (const x of String(t).split(' ')) { const k = out.length - 1, n = out[k] ? out[k] + ' ' + x : x; if (g.measureText(n).width > w && out[k]) out.push(x); else out[k] = n; } return out; };
    let fs = 150, ls; for (;;) { ls = wrap(p.name, `700 ${fs}px Karantina, ${F}`, W - 168); if (ls.length * fs * 0.98 <= 330 || fs <= 64) break; fs -= 6; }
    let y = 236 + fs * 0.8; g.fillStyle = '#F4F6FC'; for (const l of ls.slice(0, 5)) { g.font = `700 ${fs}px Karantina, ${F}`; g.fillText(l, R, y); y += fs * 0.98; }
    const facts = p.facts.filter(Boolean).slice(0, 4), fy = H - 132 - facts.length * 60, top = y - fs * 0.45 + 24, bot = fy - 78;
    const parts = (p.parts || []).filter(a => Array.isArray(a) && a.length > 1), all = parts.flat();
    if (all.length > 1 && bot - top > 160) {
      const kx = Math.cos(all[0][1] * Math.PI / 180), xs = all.map(q => q[0] * kx), ys = all.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), k = Math.min((W - 240) / ((x1 - x0) || 1e-6), (bot - top - 40) / ((y1 - y0) || 1e-6)), ox = (W - (x1 - x0) * k) / 2, oy = top + 20 + (bot - top - 40 - (y1 - y0) * k) / 2, P = q => [ox + (q[0] * kx - x0) * k, oy + (y1 - q[1]) * k];
      g.lineJoin = g.lineCap = 'round'; for (const [w, col] of [[22, '#3A332B'], [10, '#F2B824']]) { g.lineWidth = w; g.strokeStyle = col; for (const a of parts) { g.beginPath(); a.forEach((q, i) => { const z = P(q); i ? g.lineTo(z[0], z[1]) : g.moveTo(z[0], z[1]); }); g.stroke(); } }
      const s = P(parts[0][0]); g.fillStyle = '#F4F6FC'; g.beginPath(); g.arc(s[0], s[1], 15, 0, 7); g.fill();
    }
    g.fillStyle = '#F2B824'; g.fillRect(84, fy - 44, W - 168, 4); facts.forEach((f, i) => { let z = i ? 40 : 46; g.fillStyle = i ? '#E4DDCF' : '#F4F6FC'; do { g.font = `${i ? 500 : 700} ${z}px ${F}`; z -= 2; } while (z > 24 && g.measureText(f).width > W - 168); g.fillText(f, R, fy + 26 + i * 60); });
    g.fillStyle = '#9C9486'; g.font = `400 28px ${F}`; g.fillText(p.foot || '', R, H - 62);
    return new Promise(res => c.toBlob(res, 'image/png'));
  }
  // The message of a group trip goes out with a picture of its own: the name, the date and the line. Drawn on this phone, ready before the tap.
  const crewPics = new Map(), crewPic = c => { const k = [c.id, c.trip.name, c.trip.date, c.trip.hour, (c.trip.routes || []).length].join('|'); if (!crewPics.has(k)) { crewPics.set(k, null); postCard({ name: c.trip.name, facts: [crewDate(c.trip), c.trip.hour ? 'יוצאים ב-' + c.trip.hour : '', c.trip.hard ? 'מסלול אתגרי, לבעלי ניסיון' : ''], parts: goOf(c).lines.flat(), foot: 'ההשתתפות באחריות המשתתף בלבד' }).then(b => crewPics.set(k, b), () => crewPics.delete(k)); } return crewPics.get(k); };
  function crewSend(c) {
    const text = crewText(c), b = crewPic(c); let f = null; try { if (b) f = new File([b], 'masei.png', { type: 'image/png' }); } catch (e) { /* no files here */ }
    if (!f || !navigator.share || !navigator.canShare || !navigator.canShare({ files: [f] })) return sendText(c.trip.name, text);
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(() => toast('ההודעה גם הועתקה. אם היא לא מופיעה ליד התמונה, מדביקים אותה.', 6000), () => { /* the share itself carries the words */ });
    return navigator.share({ title: c.trip.name, text, files: [f] }).catch(() => { /* closed without sharing */ });
  }
  let postP = null;
  const postOfGo = g => ({ name: g.name, back: 'go1', facts: [crewDate(g), g.area || '', g.hard ? 'מסלול אתגרי, לבעלי ניסיון' : '', g.org ? 'טיול של עמותת ידיעת דרך ישראל' : g.lead ? 'מארגנים: ' + g.lead : ''], parts: (g.lines || []).flat(), foot: g.org ? 'ההשתתפות באחריות המשתתף בלבד' : 'טיול של משתמש, לא של העמותה. ההשתתפות באחריות המשתתף בלבד',
    text: `${g.name}\n📅 ${crewDate(g)}${g.area ? '\n📍 ' + g.area : ''}${g.car ? '\n🚙 ' + g.car : ''}\n\n${g.id ? 'הפרטים ואיך מצטרפים:\n' + goUrl(g.id) + '\n\n' : ''}${crewResp(g)}${g.org ? '' : '\nהטיול מאורגן על ידי מי שפרסם אותו, ולא על ידי העמותה.'}` });
  const postOfTrip = tr => { const r = state.routes.find(x => x.id === tr.rid); return { name: tr.name, facts: [fmtKm(tr.km) + ' ק"מ בשטח', new Date(+tr.t0).toLocaleDateString('he-IL', { timeZone: TZ, day: 'numeric', month: 'numeric', year: 'numeric' })], parts: r ? r.parts : [], foot: 'נסענו עם מסעי', text: tripText(tr) }; };
  function postView(back) {
    const p = postP = back === 'trip' ? postOfTrip(state.trip) : postOfGo(goCur), n = ++postN; p.back = back; postB = null; cur = () => { postDraw(); }; postDraw();
    postCard(p).then(b => { if (n !== postN) return; postB = b; const i = $('#postImg'); if (i && b) { i.src = URL.createObjectURL(b); i.hidden = false; } }, () => { /* the words go without the picture */ });
  }
  function postDraw() {
    const p = postP; if (!p) return home();
    view.innerHTML = `<button class="back" data-act="postback">› חזרה</button><h2>פוסט מוכן</h2><p class="sub">תמונה וטקסט. "שיתוף" פותח את האפליקציות שבטלפון: וואטסאפ, פייסבוק, אינסטגרם.</p>
      <img id="postImg" class="postimg" alt="התמונה לפוסט: ${esc(p.name)}"${postB ? ` src="${URL.createObjectURL(postB)}"` : ' hidden'}>
      <button class="cta" data-act="postsend">שיתוף</button><div class="two" style="margin-top:8px"><button class="btn2" data-act="postsave">שמירת התמונה</button><button class="btn2" data-act="postcopy">העתקת הטקסט</button></div>
      <h3>הטקסט</h3><pre class="msg">${esc(p.text)}</pre><p class="note">באינסטגרם קישור לא נפתח מתוך הכיתוב. בסטורי מוסיפים אותו במדבקת "קישור". בחלק מהאפליקציות הטקסט לא עובר עם התמונה: מעתיקים אותו, ומדביקים.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function goAct(a, t) {
    if (a === 'goboard') return goBoard(); if (a === 'go1') return goOpen(t.dataset.id || (goCur && goCur.id)); if (a === 'gopost') { const c = crews().find(x => x.trip.go === goCur.id); if (c) goCur = goOf(c); return postView('goview'); }
    if (a === 'opview') { openD = null; return openView(); } if (a === 'opboard') { openD.board = !openD.board; t.classList.toggle('on', openD.board); t.setAttribute('aria-checked', String(openD.board)); return; } if (a === 'opsave') return openSend(true); if (a === 'opoff') return openSend(false);
    if (a === 'crewpost') { goCur = goOf(state.crew); return postView('crewback'); } if (a === 'trippost') return state.trip && postView('trip');
    const p = postP; if (!p) return home(); if (a === 'postback') return p.back === 'trip' ? tripView(state.trip, state.tripFrom) : p.back === 'goview' ? goView() : crewView();
    if (a === 'postcopy') return (navigator.clipboard ? navigator.clipboard.writeText(p.text) : Promise.reject()).then(() => toast('הטקסט הועתק. מדביקים אותו בפוסט.'), () => toast('ההעתקה חסומה כאן. אפשר לסמן את הטקסט ולהעתיק.'));
    if (!postB && a === 'postsave') return toast('התמונה עוד נבנית. רגע.');
    if (a === 'postsave') { const e = document.createElement('a'); e.href = URL.createObjectURL(postB); e.download = 'masei.png'; e.click(); return toast('התמונה נשמרה בהורדות.'); }
    let f = null; try { if (postB) f = new File([postB], 'masei.png', { type: 'image/png' }); } catch (e) { /* no files here */ }
    if (navigator.share && !FRAMED) return navigator.share(f && navigator.canShare && navigator.canShare({ files: [f] }) ? { title: p.name, text: p.text, files: [f] } : { title: p.name, text: p.text }).catch(() => { /* closed without sharing */ });
    window.open('https://wa.me/?text=' + encodeURIComponent(p.text), '_blank', 'noopener');
  }

  // ---------- planning a route: tap the map point after point; between the taps the line follows the roads of the open map ----------
  let planMarks = [];
  const planKm = () => (state.plan ? state.plan.legs.reduce((a, l) => a + l.m, 0) : 0) / 1000;
  const planStraight = () => (state.plan ? state.plan.legs.reduce((a, l) => a + (l.road ? 0 : l.m), 0) : 0);
  const GRAPH = {};                                  // region number -> the promise of its road network
  function graphBand(i) {                            // from the device when it was kept there, else from the network; true when the router has it
    if (ROUTER.has(i)) return Promise.resolve(true);
    if (GRAPH[i]) return GRAPH[i];
    const g = state.manifest.graph.bands[i], url = BASE + g.url, built = state.manifest.built;
    return GRAPH[i] = (async () => {
      try {
        let blob = await packGet(url, built);
        if (blob) { try { if (g.bytes && blob.size !== g.bytes) throw new Error('size'); ROUTER.add(i, await blob.arrayBuffer()); return true; } catch (e) { await packDel(url, built); blob = null; } }      // a kept file that no longer reads: away with it, and fetch again
        const r = await fetch(url, { cache: 'no-store' }); if (!r.ok) throw new Error('http ' + r.status);
        blob = await r.blob(); if (g.bytes && blob.size !== g.bytes) throw new Error('size ' + blob.size);
        ROUTER.add(i, await blob.arrayBuffer());
        if (CAN_SAVE) packPut(url, built, blob).catch(() => { /* no room: it stays in memory for this visit */ });
        return true;
      } catch (e) { return false; } finally { delete GRAPH[i]; }
    })();
  }
  async function graphKeep(id) {                     // only kept on the device, not read: for a region whose map is saved there
    try {
      const g = SNAP_OK && CAN_SAVE && state.manifest.graph.bands.find(q => q.id === id); if (!g) return false;
      const url = BASE + g.url, built = state.manifest.built, c = await caches.open(PACKS);
      const hit = await c.match(packKey(url, built));
      if (hit) { const kept = await hit.blob(); if (!g.bytes || kept.size === g.bytes) return true; }          // a kept file of an older road network is replaced, not trusted
      const r = await fetch(url, { cache: 'no-store' }); if (!r.ok) return false;
      const blob = await r.blob(); if (g.bytes && blob.size !== g.bytes) return false;
      await packPut(url, built, blob); return true;
    } catch (e) { return false; }
  }
  function planBar() {
    const pl = state.plan; if (!pl) return; cur = planBar;
    const n = pl.pts.length, st = planStraight();
    const hint = pl.busy ? 'טוען את רשת הדרכים של האזור…' : !n ? 'נוגעים במפה בנקודת ההתחלה, ואחר כך לאורך הדרך.'
      : !(SNAP_OK && pl.snapOn) ? 'ממשיכים לגעת לאורך הדרך. הקו ישר בין נגיעה לנגיעה.'
        : st > 30 ? `קו מקווקו (${fmtD(st / 1000)}): שם אין דרך במפה, והקו ישר.` : 'ממשיכים לגעת. הקו הולך לאורך הדרכים שבמפה.';
    view.innerHTML = `<div class="navbar"><div><div class="num" id="planKm">${planKm().toFixed(1)}</div><small>ק"מ · ${plural(n, 'נקודה אחת', 'נקודות')}</small></div>
      <button class="rep" data-act="planundo" aria-label="ביטול הנקודה האחרונה"${n ? '' : ' disabled'}><svg viewBox="0 0 24 24"><path d="M9 7L4 12l5 5M4 12h10a6 6 0 0 1 0 12h-2" transform="translate(0 -3)"/></svg></button>
      <button class="stop go" data-act="plandone"${n > 1 ? '' : ' disabled'}>שמירה</button><button class="stop" data-act="planexit">יציאה</button></div>
      <div class="planrow"><p class="sub" id="planHint" aria-live="polite">${!n && !pl.busy ? 'נוגעים במפה בנקודת ההתחלה, או:' : hint}</p>${n ? '' : '<button class="mini" data-act="edpick">ממסלולים קיימים</button>'}</div>
      ${SNAP_OK ? `<button class="sw plsnap" data-act="plansnap" role="switch" aria-checked="${!!pl.snapOn}"><span><b>הצמדה לדרכים שבמפה</b></span><i></i></button>` : ''}`;
    snap('peek');
  }
  function planStart() {
    if (state.nav || state.rec) return toast('קודם מסיימים את הנסיעה או את ההקלטה.');
    state.plan = { pts: [], snaps: [], legs: [], snapOn: LS.get('masei.snap', 1) !== 0, busy: 0, said: {} }; setSel(null); setSpot(null); document.body.classList.add('planning'); planBar();
    if (SNAP_OK && state.plan.snapOn) { const c = map.getCenter(); ROUTER.need(c.lat, c.lat, 0.02).forEach(i => { graphBand(i); }); }          // so that the first tap does not wait
    if (map.getZoom() < 11.5) toast('מתקרבים במפה כדי לדייק: כל נגיעה היא נקודה במסלול.', 5200);
  }
  function planAdd(ll) {                             // taps are taken one after another, also while a region's road network is still coming
    const pl = state.plan; if (!pl) return; if (pl.pts.length + (pl.wait || 0) >= 400) return toast('הגענו ל-400 נקודות. שומרים, וממשיכים במסלול חדש.');
    const raw = [+ll.lng.toFixed(6), +ll.lat.toFixed(6)], mpp = 40075016.686 * Math.cos(rad(raw[1])) / (512 * Math.pow(2, map.getZoom()));
    pl.wait = (pl.wait || 0) + 1;
    pl.chain = (pl.chain || Promise.resolve()).then(() => planPut(pl, raw, Math.max(40, Math.min(400, 32 * mpp)))).catch(() => { /* the tap is dropped */ }).then(() => { pl.wait--; });
  }
  const planSay = (pl, k, msg) => { if (pl.said[k]) return; pl.said[k] = 1; toast(msg, 5200); };
  async function planPut(pl, raw, reach) {
    if (state.plan !== pl) return;
    let s = null, leg = null; const last = pl.pts.length ? pl.pts[pl.pts.length - 1] : null;
    if (SNAP_OK && pl.snapOn) {
      const miss = ROUTER.need((last || raw)[1], raw[1]).filter(i => !ROUTER.has(i));
      if (miss.length) {
        pl.busy++; if (cur === planBar) planBar();
        const got = await Promise.all(miss.map(graphBand)); pl.busy--;
        if (state.plan !== pl) return;
        if (got.some(x => !x)) planSay(pl, 'net', 'רשת הדרכים של האזור לא ירדה: אין קליטה. בינתיים הקו ישר.');
      }
      s = ROUTER.snap(raw, reach);
      if (!s && ROUTER.need(raw[1], raw[1], 0).every(i => ROUTER.has(i))) planSay(pl, 'far', 'כאן אין דרך במפה. הנקודה נשארת במקום שנגעתם, והקו אליה ישר.');
      const ps = pl.snaps[pl.snaps.length - 1];
      if (s && ps) { const r = ROUTER.route(ps, s); if (r) leg = { pts: r.pts, m: r.m, road: true, fk: r.forks, jn: r.outs }; else planSay(pl, 'way', 'לא נמצאה דרך במפה בין שתי הנקודות. הקטע הזה ישר.'); }
    }
    const p = s ? s.p : raw;
    if (last && !leg) leg = { pts: [last, p], m: hav(last, p), road: false };
    pl.pts.push(p); pl.snaps.push(s); if (leg) pl.legs.push(leg);
    const d = document.createElement('div'); d.className = 'pdot plan'; planMarks.push(planDrag(pl, mark(d, p, 'נקודה ' + pl.pts.length + ' במסלול')));
    refreshData(); if (cur === planBar) planBar();
  }
  function planDrag(pl, m) {                         // a point put a little off is dragged to its place, and the way on both its sides is worked out again
    m.setDraggable(true); m.on('dragend', () => {
      const i = planMarks.indexOf(m); if (state.plan !== pl || i < 0) return; const ll = m.getLngLat(), raw = [+ll.lng.toFixed(6), +ll.lat.toFixed(6)], mpp = 40075016.686 * Math.cos(rad(raw[1])) / (512 * Math.pow(2, map.getZoom()));
      pl.chain = (pl.chain || Promise.resolve()).then(() => {
        const on = SNAP_OK && pl.snapOn, q = on ? ROUTER.snap(raw, Math.max(40, Math.min(400, 32 * mpp))) : null, p = q ? q.p : raw; pl.pts[i] = p; pl.snaps[i] = q; m.setLngLat(p);
        for (const k of [i - 1, i]) { if (k < 0 || k >= pl.pts.length - 1) continue; const a = pl.pts[k], b = pl.pts[k + 1], w = on && pl.snaps[k] && pl.snaps[k + 1] ? ROUTER.route(pl.snaps[k], pl.snaps[k + 1]) : null; pl.legs[k] = w ? { pts: w.pts, m: w.m, road: true, fk: w.forks, jn: w.outs } : { pts: [a, b], m: hav(a, b), road: false }; }
        refreshData(); if (cur === planBar) planBar();
      }).catch(() => { /* it stays where it was */ });
    }); return m;
  }
  function planUndo() { const pl = state.plan; if (!pl || !pl.pts.length || pl.wait) return; pl.pts.pop(); pl.snaps.pop(); if (pl.legs.length > pl.pts.length - 1) pl.legs.pop(); const m = planMarks.pop(); if (m) m.remove(); refreshData(); planBar(); }
  function planSnap() { const pl = state.plan; if (!pl) return; pl.snapOn = !pl.snapOn; LS.set('masei.snap', pl.snapOn ? 1 : 0); planBar();
    if (SNAP_OK && pl.snapOn) { const c = pl.pts.length ? pl.pts[pl.pts.length - 1] : map.getCenter().toArray(); ROUTER.need(c[1], c[1], 0.02).forEach(i => { graphBand(i); }); } }
  function planEnd() { if (edOf()) { pins.forEach(p => p.remove()); pins = []; } planMarks.forEach(m => m.remove()); planMarks = []; state.plan = null; document.body.classList.remove('planning'); refreshData(); }
  function planDone() {
    const pl = state.plan; if (!pl || pl.pts.length < 2 || pl.wait) return; cur = planDone;
    const st = planStraight(), road = pl.legs.some(l => l.road);
    view.innerHTML = `<h2>שמירת המסלול</h2><p class="sub">${planKm().toFixed(1)} ק"מ · ${plural(pl.pts.length, 'נקודה אחת', 'נקודות')}</p>
      <label class="lbl" for="planName">שם המסלול</label><input class="field" id="planName" maxlength="60" value="המסלול שלי ${new Date().toLocaleDateString('he-IL', { day: 'numeric', month: 'numeric' })}">
      <div class="two"><button class="cta" data-act="plansave">שמירה</button><button class="btn2" data-act="planback">חזרה לתכנון</button></div>
      <p class="note">המסלול נשמר במכשיר הזה. ${road ? 'הקו הולך לאורך דרכים שבמפה הפתוחה. המפה אינה אישור שהדרך פתוחה, מותרת או עבירה.' : 'הקו ישר בין הנקודות שסימנתם, ולכן המרחק והבדיקות הם קירוב.'}${road && st > 30 ? ` ${fmtD(st / 1000)} מהמסלול בקו ישר, במקומות שבהם אין דרך במפה: שם המרחק והבדיקות הם קירוב.` : ''}</p>`;
    snap('half');
  }
  function routeFromLegs(id, name, wp, legs) {       // a planned route: from the planner, or from a link that carried its taps
    const dense = [];
    for (const l of legs) for (let i = 0; i < l.pts.length - 1; i++) {      // a point at least every 60 m, so that the whole line is studied and no stretch reads as a hole in a file
      const a = l.pts[i], b = l.pts[i + 1]; dense.push([a[0], a[1], null]);
      const n = Math.floor(hav(a, b) / 60); for (let k = 1; k <= n; k++) { const f = k / (n + 1); dense.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, null]); }
    }
    const end = wp[wp.length - 1]; dense.push([end[0], end[1], null]);
    const st = legs.reduce((a, l) => a + (l.road ? 0 : l.m), 0), road = legs.some(l => l.road);
    const r = makeRoute(id, name, dense); r.planned = true; r.mineKind = 'plan'; r.planKind = !road ? 1 : st > 30 ? 3 : 2; r.straightKm = road ? +(st / 1000).toFixed(1) : 0;
    r.wp = wp.map(q => [+(+q[0]).toFixed(5), +(+q[1]).toFixed(5)]); r.lg = legs.map(l => (l.road ? 1 : 0)).join('');
    { let o = 0; const fk = [], jn = []; for (const l of legs) { for (const q of l.fk || []) fk.push([q[0], q[1] + o, q[2]]); for (const q of l.jn || []) jn.push([q[0], q[1] + o, 0]); o += l.m; } if (fk.length || jn.length) { r.fk = fk; r.jn = jn; if (r.turns) r.turns = findTurns(r); } }
    return [r, dense];
  }
  function routeFromLine(id, name, wp, lg, tol) {    // a recording that came in a link as a thinned line. A leg marked 1 is a hole in the recording, and stays a hole
    const dense = [];
    for (let i = 0; i < wp.length - 1; i++) {
      const a = wp[i], b = wp[i + 1]; dense.push([a[0], a[1], null]);
      if (lg[i] === '1') continue;
      const n = Math.floor(hav(a, b) / 60); for (let k = 1; k <= n; k++) { const f = k / (n + 1); dense.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, null]); }
    }
    const end = wp[wp.length - 1]; dense.push([end[0], end[1], null]);
    const r = makeRoute(id, name, dense); r.simp = tol;
    r.wp = wp.map(q => [+(+q[0]).toFixed(5), +(+q[1]).toFixed(5)]); r.lg = (lg + '0'.repeat(wp.length)).slice(0, wp.length - 1);
    return [r, dense];
  }
  function planSave() {
    const pl = state.plan; if (!pl || pl.pts.length < 2 || pl.wait) return;
    const name = (($('#planName') || {}).value || '').trim().slice(0, 60) || 'המסלול שלי';
    const [r, dense] = routeFromLegs('plan' + Date.now(), name, pl.pts, pl.legs);
    const kept = addMine(r, dense, false); planEnd(); openRoute(r.id);
    toast(kept ? 'המסלול נשמר במכשיר.' : 'המסלול נוסף, אבל במכשיר אין מקום לשמור אותו.', 4200);
  }

  // ---------- the route editor: join existing routes, go another way for a stretch, cut an end, turn around. The source is never touched: what is saved is a copy ----------
  const edOf = () => (state.plan && state.plan.ed) || null;
  const edRt = parts => catRoute({ id: 'ed', t: 'road', name: 'ed', km: 0, pts: parts, c: parts[0][0] });
  const lenOf = ps => ps.reduce((a, p) => a + p.reduce((b, q, i) => i ? b + hav(p[i - 1], q) : 0, 0), 0);
  function edSet(parts, note) {                      // a new state of the line; the one before it is kept for "undo"
    const E = edOf(); if (!E) return; if (E.parts) E.hist.push({ parts: E.parts, segs: E.segs.slice(), last: E.last }); if (E.hist.length > 40) E.hist.shift();
    E.parts = parts.filter(p => p.length > 1); E.r = E.parts.length ? edRt(E.parts) : null; edLegs(); E.mode = null; edMarks([]); refreshData(); edEnds(); if (note) toast(note, 3200); edView();
  }
  function edLegs() { const E = edOf(), L = []; (E.parts || []).forEach((p, i) => { if (i) { const a = E.parts[i - 1]; L.push({ pts: [a[a.length - 1], p[0]], m: hav(a[a.length - 1], p[0]), road: false }); } L.push({ pts: p, m: lenOf([p]), road: true }); }); state.plan.legs = L; }
  function edMarks(ps) { planMarks.forEach(m => m.remove()); planMarks = ps.map((p, i) => { const d = document.createElement('div'); d.className = 'pdot plan'; return mark(d, p, 'נקודה ' + (i + 1) + ' בשינוי'); }); }
  function edEnds() { const E = edOf(); pins.forEach(p => p.remove()); pins = []; if (!E || !E.r) return; const f = E.r.flat; [[f[0], 'pin', 'התחלה'], [f[f.length - 1], 'pin end', 'סוף']].forEach(([p, c, t]) => { const d = document.createElement('div'), b = document.createElement('b'); d.className = c; b.textContent = t; d.append(b); pins.push(mark(d, p, t)); }); }
  const partsOf = r => { const ps = r.parts.filter(p => p.length > 1).map(p => p.map(q => [q[0], q[1]])); return lenOf(ps) > 0.6 * r.cum[r.cum.length - 1] ? ps : [r.flat.map(q => [q[0], q[1]])]; };      // a file with a point here and there is still one line
  function edStart(r) {
    if (state.nav || state.rec) return toast('קודם מסיימים את הנסיעה או את ההקלטה.');
    const parts = r ? partsOf(r) : null; setSel(null); setSpot(null);
    state.plan = { pts: [], snaps: [], legs: [], snapOn: true, busy: 0, said: {}, ed: { hist: [], segs: r ? [r.name] : [], src: r ? [r.id] : [], name: r ? r.name : '', parts: null, r: null, mode: null, taps: [], last: null } }; document.body.classList.add('planning');
    if (parts && parts.length) { edSet(parts); map.fitBounds(edOf().r.bbox, { padding: pad(), duration: 700, maxZoom: 14 }); } else edPick();
  }
  const ED_HINT = { alt0: 'נוגעים במסלול, במקום שבו הדרך החדשה מתחילה.', alt1: 'נוגעים בדרך החדשה, נקודה אחרי נקודה. מסיימים בנגיעה במסלול, במקום שבו חוזרים אליו.', cut0: 'נוגעים במסלול, במקום שבו הוא צריך להתחיל.', cut1: 'נוגעים במסלול, במקום שבו הוא צריך להסתיים.', far: 'נוגעים במקום הבא. הקו ממשיך מסוף המסלול לאורך הדרכים.' };
  function edView() {
    const E = edOf(); if (!E) return; cur = edView; const km = lenOf(E.parts || []) / 1000, gaps = (E.parts || []).length - 1;
    if (E.mode) { view.innerHTML = `<div class="pickbar"><div><b>${ED_HINT[E.mode === 'alt' ? (E.taps.length ? 'alt1' : 'alt0') : E.mode]}</b><small>${E.busy ? 'מחשב…' : fmtKm(km) + ' ק"מ'}</small></div><button class="btn2" data-act="edcancel">${E.mode === 'far' ? 'סיום' : 'ביטול'}</button></div>`; return snap('peek'); }
    view.innerHTML = `<div class="navbar"><div><div class="num" id="edKm">${fmtKm(km)}</div><small>ק"מ${E.segs.length > 1 ? ' · ' + E.segs.length + ' מקטעים' : ''}</small></div><button class="rep" data-act="edundo" aria-label="ביטול השינוי האחרון"${E.hist.length ? '' : ' disabled'}><svg viewBox="0 0 24 24"><path d="M9 7L4 12l5 5M4 12h10a6 6 0 0 1 0 12h-2" transform="translate(0 -3)"/></svg></button><button class="stop go" data-act="edsave"${km > 0.05 ? '' : ' disabled'}>שמירה</button><button class="stop" data-act="planexit">יציאה</button></div>
      ${gaps > 0 ? `<p class="note warnbox">${plural(gaps, 'במקום אחד אין', 'מקומות שאין בהם')} דרך רצופה במפה. הקו המקווקו שם ישר, ולא דרך.</p>` : ''}
      <div class="tiles edt"><button class="tile" data-act="edadd">${I.plan}חיבור מסלול</button><button class="tile" data-act="edfar">${I.pin}המשך מהסוף</button><button class="tile" data-act="edalt"><svg viewBox="0 0 24 24"><path d="M4 18h4c4 0 1-9 5-9h0c4 0 1 9 5 9h2M4 18h16" stroke-dasharray="0"/></svg>שינוי קטע</button>
      <button class="tile" data-act="edcut0"><svg viewBox="0 0 24 24"><path d="M12 4v16M12 12h8M4 12h1M8 12h1"/></svg>חיתוך ההתחלה</button><button class="tile" data-act="edcut1"><svg viewBox="0 0 24 24"><path d="M12 4v16M4 12h8M15 12h1M19 12h1"/></svg>חיתוך הסוף</button><button class="tile" data-act="edrev"><svg viewBox="0 0 24 24"><path d="M4 8h14l-4-4M20 16H6l4 4"/></svg>היפוך כיוון</button></div>
      ${E.last ? `<button class="btn2" data-act="edflip" style="margin-top:8px">היפוך המקטע שחובר עכשיו: ${esc(E.last.name.slice(0, 30))}</button>` : ''}
      ${E.segs.length > 1 ? `<p class="sub" style="margin-top:8px">${E.segs.map(esc).join(' ← ')}</p>` : ''}<p class="note">המקור לא משתנה. השמירה יוצרת מסלול חדש אצלכם.</p>`; snap('half');
  }
  // the list to join from: my routes, the nonprofit's, and every road of the map that has a name
  function edPick() {
    const E = edOf(); if (!E) return; cur = edPick; E.mode = null; const has = !!(E.parts && E.parts.length);
    view.innerHTML = `<button class="back" data-act="${has ? 'edback' : 'planexit'}">› ${has ? 'חזרה לעריכה' : 'ביטול'}</button><h2>${has ? 'איזה מסלול לחבר?' : 'ממה מתחילים?'}</h2><p class="sub">${has ? 'הוא מתחבר לקצה הקרוב יותר. הדרך ביניהם מושלמת לפי הדרכים שבמפה.' : 'בוחרים מסלול ראשון, ואחר כך מחברים אליו עוד.'}</p>
      <input class="field" id="edQ" type="search" autocomplete="off" placeholder="שם של מסלול או דרך, למשל: ציר המצלעות" value="${esc(E.q || '')}" aria-label="חיפוש מסלול"><ul class="list" id="edList"></ul>`; snap(wide() ? 'half' : 'full'); view.scrollTop = 0; edList(); Promise.all([ensureCat(), ensureIdx()]).then(() => { if (cur === edPick) edList(); });
  }
  function edList() {
    const E = edOf(), ul = $('#edList'); if (!E || !ul) return; const q = nrm(($('#edQ') || {}).value || ''); E.q = ($('#edQ') || {}).value || '';
    const at = E.r ? E.r.flat[E.r.flat.length - 1] : map.getCenter().toArray(), near = p => Math.min(hav(at, p), E.r ? hav(E.r.flat[0], p) : Infinity), out = [];
    for (const r of state.routes) if (!r.cat && !r.temp && (!q || nrm(r.name).includes(q))) out.push({ k: 'r:' + r.id, n: r.name, km: r.km, d: Math.min(near(r.flat[0]), near(r.flat[r.flat.length - 1])), w: r.mine ? 'שלי' : 'של העמותה', o: q ? 0 : r.mine ? -2e5 : 0 });
    for (const x of LN || []) if (x.t !== 'trail' && x.t !== 'bike' && x.c && (q ? x.n.includes(q) : x.km >= 1 && near(x.c) < 40000)) out.push({ k: 'l:' + x.id, n: x.name, km: x.km, d: Math.max(0, near(x.c) - x.km * 400), w: 'דרך מהמפה', o: 0 });
    out.sort((a, b) => (a.d + a.o) - (b.d + b.o));
    ul.innerHTML = out.slice(0, 30).map(x => `<li><button class="row" data-edk="${esc(x.k)}">${kindIcon('route')}<span><b>${esc(x.n)}</b><small>${fmtKm(x.km)} ק"מ · ${x.w} · ${E.r ? fmtD(x.d / 1000) + ' מהמסלול' : fmtD(x.d / 1000) + ' ממרכז המפה'}</small></span><span class="chev">+</span></button></li>`).join('') || '<li><p class="note">לא נמצא מסלול כזה.</p></li>';
  }
  async function edWay(a, b) {                       // between two places along the roads; null when the map has no way there
    if (hav(a, b) < 30) return [a, b]; if (!SNAP_OK) return null; const miss = ROUTER.need(Math.min(a[1], b[1]), Math.max(a[1], b[1])).filter(i => !ROUTER.has(i));
    if (miss.length) { toast('טוען את רשת הדרכים…', 6000); const got = await Promise.all(miss.map(graphBand)); if (got.some(x => !x)) { toast('רשת הדרכים של האזור לא ירדה: אין קליטה.', 4200); return null; } }
    const sa = ROUTER.snap(a, 400), sb = ROUTER.snap(b, 400), w = sa && sb ? ROUTER.route(sa, sb, { maxPops: 3e6 }) : null; return w ? [a].concat(w.pts, [b]) : null;
  }
  const glue = (A, B) => { const a = A.map(p => p.slice()), b = B.map(p => p.slice()); if (a.length && b.length && hav(a[a.length - 1][a[a.length - 1].length - 1], b[0][0]) < 30) { a[a.length - 1] = a[a.length - 1].concat(b.shift()); } return a.concat(b); };
  async function edJoin(key) {
    const E = edOf(); if (!E || E.busy) return; let name, parts, id = null;
    if (key[0] === 'r') { const r = state.routes.find(x => x.id === key.slice(2)); if (!r) return; name = r.name; parts = partsOf(r); id = r.id; } else { const l = (LN || []).find(x => x.id === key.slice(2)); if (!l) return; const it = l.p ? l : (CAT || []).find(x => x.id === l.id); if (!it) return; name = l.name; parts = it.p.map(decPart); }
    parts = parts.filter(p => p.length > 1).map(p => p.map(q => [q[0], q[1]])); if (!parts.length) return; if (id && !E.src.includes(id)) E.src.push(id);
    if (!E.parts || !E.parts.length) { E.segs = [name]; E.name = name; edSet(parts); E.hist = []; map.fitBounds(E.r.bbox, { padding: pad(), duration: 700, maxZoom: 14 }); return edView(); }
    const f = E.r.flat, end = f[f.length - 1], l = parts[parts.length - 1], a = parts[0][0], z = l[l.length - 1], D = [hav(end, a), hav(end, z), hav(f[0], z), hav(f[0], a)], k = Math.min(D[2], D[3]) < 0.7 * Math.min(D[0], D[1]) ? (D[2] <= D[3] ? 2 : 3) : (D[0] <= D[1] ? 0 : 1);      // to the end of the line, or to its beginning when that is clearly nearer
    await edConnect(name, parts, k === 1 || k === 3, E.parts, false, k > 1);
  }
  const turned = ps => ps.slice().reverse().map(p => p.slice().reverse());
  async function edConnect(name, parts, rev, base, again, front) {
    const E = edOf(); if (!E || E.busy) return; E.busy = 1; const use = rev ? turned(parts) : parts, A = front ? use : base, B = front ? base : use, z = A[A.length - 1], way = await edWay(z[z.length - 1], B[0][0]).catch(() => null); E.busy = 0; if (edOf() !== E) return;
    const line = way ? glue(glue(A, [way]), B) : A.concat(B); if (again) { const h = E.hist.pop(); E.parts = h.parts; E.segs = h.segs.slice(); }
    const segs = front ? [name].concat(E.segs) : E.segs.concat([name]); edSet(line, way ? `חובר ${front ? 'לתחילת המסלול' : 'לסוף המסלול'}: ${name}.` : 'חובר, אבל בין המסלולים אין דרך במפה. הקטע הזה מסומן בקו מקווקו.'); E.segs = segs; E.last = { name, parts, rev, base, front }; map.fitBounds(E.r.bbox, { padding: pad(), duration: 700, maxZoom: 14 }); edView();
  }
  function edSlice(r, s0, s1) {                      // the line between two distances along it, with its holes
    const a = pointAt(r, s0), b = pointAt(r, s1), out = [[a.p]]; for (let i = a.i + 1; i <= b.i; i++) { if (r.gapSeg[i - 1]) out.push([]); out[out.length - 1].push(r.flat[i]); } if (r.gapSeg[b.i]) out.push([]); out[out.length - 1].push(b.p); return out.filter(p => p.length > 1);
  }
  async function edTap(ll) {
    const E = edOf(); if (!E || !E.mode || !E.r || E.busy || cur !== edView) return; const p = [+ll.lng.toFixed(6), +ll.lat.toFixed(6)], mpp = 40075016.686 * Math.cos(rad(p[1])) / (512 * Math.pow(2, map.getZoom())), reach = Math.max(30, 26 * mpp), pr = project(E.r, p, null), total = E.r.cum[E.r.cum.length - 1];
    if (E.mode === 'far') { E.busy = 1; edView(); const f = E.r.flat, sn = SNAP_OK && ROUTER.need(p[1], p[1], 0).every(i => ROUTER.has(i)) ? ROUTER.snap(p, Math.max(40, 32 * mpp)) : null, to = sn ? sn.p : p, w = await edWay(f[f.length - 1], to).catch(() => null); E.busy = 0; if (edOf() !== E) return; if (w) { edSet(glue(E.parts, [w])); E.last = null; E.mode = 'far'; } else toast('אין לשם דרך במפה. בוחרים נקודה על דרך.', 3600); return edView(); }
    if (E.mode !== 'alt') { if (pr.d > reach) return toast('נוגעים על קו המסלול עצמו.', 2600); const cut0 = E.mode === 'cut0', left = cut0 ? total - pr.s : pr.s; if (left < 50) return toast('לא יישאר מסלול. נוגעים במקום אחר.', 3000); E.last = null; edSet(cut0 ? edSlice(E.r, pr.s, total) : edSlice(E.r, 0, pr.s), 'נחתך. נשארו ' + fmtKm(left / 1000) + ' ק"מ.'); E.last = null; return edView(); }
    if (!E.taps.length) { if (pr.d > reach) return toast('מתחילים בנגיעה על קו המסלול.', 2600); E.taps.push({ p: pr.q, s: pr.s }); edMarks(E.taps.map(t => t.p)); return edView(); }
    const back = pr.d < reach && Math.abs(pr.s - E.taps[0].s) > 40 && (E.taps.length > 1 || Math.abs(pr.s - E.taps[0].s) > 40); E.taps.push(back ? { p: pr.q, s: pr.s } : { p }); edMarks(E.taps.map(t => t.p)); if (!back) return edView();
    E.busy = 1; edView(); let T = E.taps.slice(); if (T[T.length - 1].s < T[0].s) T = T.reverse(); let mid = [], ok = true;
    for (let i = 1; i < T.length; i++) { const w = await edWay(T[i - 1].p, T[i].p).catch(() => null); if (!w) { ok = false; break; } mid = mid.length ? glue(mid, [w]) : [w]; }
    E.busy = 0; if (edOf() !== E) return; E.taps = []; if (!ok) { E.mode = null; edMarks([]); edView(); return toast('אין במפה דרך רצופה דרך הנקודות האלה. המסלול לא השתנה.', 4600); }
    const a = T[0].s, b = T[T.length - 1].s, was = b - a, now = lenOf(mid); E.last = null; edSet(glue(glue(a > 1 ? edSlice(E.r, 0, a) : [], mid), b < total - 1 ? edSlice(E.r, b, total) : []), `הקטע הוחלף: ${fmtKm(now / 1000)} ק"מ במקום ${fmtKm(was / 1000)}.`); E.last = null; edView();
  }
  function edUndo() { const E = edOf(), h = E && E.hist.pop(); if (!h) return; E.parts = h.parts; E.segs = h.segs.slice(); E.last = h.last || null; E.r = edRt(E.parts); edLegs(); refreshData(); edEnds(); edView(); }
  function edMode(m) { const E = edOf(); if (!E) return; E.mode = m; E.taps = []; edView(); if (map.getZoom() < 11) toast('מתקרבים במפה כדי לדייק.', 2600); }
  function edSaveView() {
    const E = edOf(); if (!E || !E.r) return; cur = edSaveView; const n = E.segs.length > 1 ? E.segs.join(' + ') : E.name + ' (עותק)';
    view.innerHTML = `<h2>שמירת המסלול</h2><p class="sub">${fmtKm(lenOf(E.parts) / 1000)} ק"מ</p><label class="lbl" for="edName">שם המסלול</label><input class="field" id="edName" maxlength="60" value="${esc(n.slice(0, 60))}"><div class="two"><button class="cta" data-act="eddone">שמירה</button><button class="btn2" data-act="edback">חזרה לעריכה</button></div><p class="note">נשמר במכשיר הזה כמסלול חדש, עם העצירות שהיו במסלולים שממנו נבנה. המפה אינה אישור שדרך פתוחה, מותרת או עבירה.</p>`; snap('half');
  }
  function edDone() {
    const E = edOf(); if (!E || !E.r) return; const name = (($('#edName') || {}).value || '').trim().slice(0, 60) || 'המסלול שלי', dense = [];
    for (const part of E.parts) for (let i = 0; i < part.length; i++) { const a = part[i], b = part[i + 1]; dense.push([a[0], a[1], null]); if (!b) continue; const n = Math.floor(hav(a, b) / 60); for (let k = 1; k <= n; k++) dense.push([a[0] + (b[0] - a[0]) * k / (n + 1), a[1] + (b[1] - a[1]) * k / (n + 1), null]); }
    const r = makeRoute('ed' + Date.now().toString(36), name, dense); r.planned = true; r.mineKind = 'plan'; r.planKind = E.parts.length > 1 ? 3 : 2; r.straightKm = 0;
    const src = E.src.slice(); planEnd(); const kept = addMine(r, dense, false); let k = 0;
    for (const x of state.pts.filter(x => src.includes(x.rid))) { if (distToRoute(r, x.p) > 400) continue; state.pts.unshift({ id: 'p' + Date.now().toString(36) + (k++), name: x.name, note: x.note, st: x.st, min: x.min, p: x.p.slice(), t: Date.now(), media: [], rid: r.id }); } if (k) savePts();
    openRoute(r.id); toast(kept ? 'נשמר במסלולים שלי.' + (k ? ` ${plural(k, 'עצירה אחת עברה', 'עצירות עברו')} איתו.` : '') : 'במכשיר אין מקום לשמור אותו.', 4600);
  }

  // ---------- stops: coffee, food and the rest, each with its length; and the timetable of the day that they make ----------
  const STOP = { __proto__: null, coffee: ['☕', 'עצירת קפה', 20], food: ['🍖', 'אוכל', 60], fuel: ['⛽', 'תדלוק', 15], view: ['🌄', 'תצפית', 15], pray: ['🕍', 'תפילה', 20], meet: ['🚙', 'מפגש והתארגנות', 15], sleep: ['⛺', 'לינת שטח', 0], other: ['📍', 'עצירה', 15] };
  const stopsOf = r => ptsOf(r).filter(q => STOP[q.x.st]).sort((a, b) => a.s - b.s);
  const depAll = () => LS.obj('masei.dep'), depOf = r => { const v = depAll()[r.id]; return typeof v === 'string' && /^([01]\d|2[0-3]):[0-5]\d$/.test(v) ? v : '08:00'; };
  function stopPlan(r) {                             // [{ x, s, day, at, out }], and the end. After a night the next day begins at the same hour
    const total = r.cum[r.cum.length - 1], [h, m] = depOf(r).split(':').map(Number), dep = h * 60 + m, sec = r.eta ? r.eta / total : r.movH ? r.movH * 3600 / total : 3.6 / 15; let t = dep, day = 1, s = 0; const out = [];
    for (const q of stopsOf(r)) { t += (q.s - s) * sec / 60; s = q.s; const min = Number.isFinite(q.x.min) ? q.x.min : STOP[q.x.st][2], row = { x: q.x, s, day, at: t }; if (q.x.st === 'sleep') { day++; t = dep; } else t += min; row.out = t; out.push(row); }
    t += (total - s) * sec / 60; return { rows: out, end: t, day, dep };
  }
  const clk = m => { const v = Math.round(m) % 1440; return String(Math.floor(v / 60)).padStart(2, '0') + ':' + String(v % 60).padStart(2, '0'); };
  function stopsHTML(r) {
    if (r.cat || r.temp) return ''; const P = stopPlan(r), dark = GEO.sunTimes(new Date(), r.flat[0][1], r.flat[0][0]).set, dm = ilParts(dark), setM = (dm.h || 0) * 60 + +HM(dark).slice(3);
    return `<h3 id="stopsH" tabindex="-1">עצירות ולוח זמנים</h3><label class="deprow" for="depIn"><span>יוצאים בשעה</span><input id="depIn" class="field" type="time" value="${depOf(r)}"></label>
      ${P.rows.length ? `<ol class="stops">${P.rows.map((q, i) => `${q.day > (i ? P.rows[i - 1].day : 1) ? `<li class="dayrow">יום ${q.day}, יציאה ב-${clk(P.dep)}</li>` : ''}<li><button class="row" data-pt="${esc(q.x.id)}"><i class="sti">${STOP[q.x.st][0]}</i><span><b>${esc(q.x.name || STOP[q.x.st][1])}</b><small>ק"מ ${fmtKm(q.s / 1000)}${q.x.st === 'sleep' ? '' : ` · ${Number.isFinite(q.x.min) ? q.x.min : STOP[q.x.st][2]} דק'`}${q.x.note ? ' · ' + esc(q.x.note.slice(0, 40)) : ''}</small></span><b class="sth">${clk(q.at)}</b></button></li>`).join('')}</ol>` : '<p class="sub">עוד אין עצירות. בוחרים סוג, ונוגעים במפה במקום.</p>'}
      <p class="sub">סיום משוער: <b>${clk(P.end)}</b>${P.day > 1 ? `, ביום ${P.day}` : ''}. ${r.movH ? 'לפי הזמן שהוקלט במסלול' : r.eta ? 'לפי סוגי הדרכים' : 'לפי 15 קמ"ש'}, ועם העצירות.${P.end >= setM - 15 ? ` <b>השקיעה היום ב-${HM(dark)}.</b>` : ''}</p>
      <div class="opts stadd">${Object.entries(STOP).map(([k, v]) => `<button class="opt" data-stadd="${k}">${v[0]} ${v[1]}</button>`).join('')}</div>${P.rows.length && !FRAMED ? '<button class="btn2" data-act="stsend" style="margin-top:8px">שליחת לוח הזמנים בוואטסאפ</button>' : ''}`;
  }
  function stopsText(r) { const P = stopPlan(r); let day = 1; return `🚙 ${r.name}\n${fmtKm(r.km)} ק"מ · יוצאים ב-${clk(P.dep)}\n\n` + P.rows.map(q => { const d = q.day > day ? `\nיום ${q.day}, יציאה ב-${clk(P.dep)}\n` : ''; day = q.day; return d + `${clk(q.at)} ${STOP[q.x.st][0]} ${q.x.name || STOP[q.x.st][1]}${q.x.note ? ': ' + q.x.note : ''}`; }).join('\n') + (P.day > day ? `\nיום ${P.day}, יציאה ב-${clk(P.dep)}` : '') + `\n${clk(P.end)} 🏁 סיום משוער\n\n⚠️ ההשתתפות באחריות המשתתף בלבד. העמותה ומובילי הטיול אינם אחראים לכל נזק שייגרם.`; }

  // ---------- a tap on the map, and a long press ----------
  let lpT = null, lpAt = 0, lpXY = null;
  map.on('click', e => {
    if (document.body.classList.contains('rest')) return;
    if (state.plan) { if (state.plan.ed) edTap(e.lngLat); else if (cur === planBar) planAdd(e.lngLat); return; }
    if (state.pick && state.pick.rep) { const k = repSet(state.pick.rep, { p: [+e.lngLat.lng.toFixed(6), +e.lngLat.lat.toFixed(6)] }); state.pick = null; toast('הדיווח הוזז.', 2000); return void (k && repOpen(k, true)); }
    if (state.pick && state.pick.pt) { const x = state.pts.find(q => q.id === state.pick.pt); state.pick = null; if (!x) return home(); x.p = [+e.lngLat.lng.toFixed(6), +e.lngLat.lat.toFixed(6)]; ptCache.clear(); savePts(); setSpot(null); openPt(x.id); return toast('הנקודה הוזזה.', 2200); }
    if (state.pick && !state.nav) { const rid = state.pick.rid, st = state.pick.st; state.pick = null; return openPlace({ name: '', kind: 'point', p: [+e.lngLat.lng.toFixed(6), +e.lngLat.lat.toFixed(6)], form: true, stay: true, from: 'route', rid, st }); }
    if (Date.now() - lpAt < 900) return;
    const box = r => [[e.point.x - r, e.point.y - r], [e.point.x + r, e.point.y + r]];
    { const q = feats(box(20), /^reports$/)[0]; if (q && repFind(q.properties.rid)) return repOpen(q.properties.rid); }      // a report comes before everything else, in a drive too
    if (state.rec && !state.nav && cur === recBar) { const ll = [e.lngLat.lng, e.lngLat.lat]; clearTimeout(pinT); pinT = setTimeout(() => pinAsk(ll), 300); return; }
    if (!state.nav && !state.pick && topicTap(e.point)) return;
    if (state.nav) {                                 // in a drive the map answers one thing only: a place from the Bible, and only to someone who is not driving
      const f = state.opts.her === false ? null : feats(box(14), /^her-/).sort((a, b) => b.properties.m - a.properties.m)[0];
      if (f) return void passAsk(f.properties.id);
      const w = feats(box(20), /^way$/)[0], o = w && (state.nav.way || [])[w.properties.w]; if (o) { state.nav.waySaid.add(o); return void wayShow(state.nav, o, 15000); }
      const q = feats(box(14), /^poi@/)[0]; if (q) { const k = q.properties.kind, P = q.geometry.coordinates, i = detOf({ name: q.properties.name || '', kind: k, p: P }); return void pinAsk(P, { name: q.properties.name || KHE[k] || 'נקודה', k: KHE[k] || '', d: (i && i.d) || '' }); }
      { const ll = [e.lngLat.lng, e.lngLat.lat]; clearTimeout(pinT); pinT = setTimeout(() => pinAsk(ll), 300); }      // a double touch is a zoom, not a mark
      return;
    }
    const hf = feats(box(11), /^her-/).sort((a, b) => b.properties.m - a.properties.m)[0];          // a place from the Bible: its own card, with the verse
    if (hf) return openHer(hf.properties.id);
    const f = feats(box(12), /^(poi|place-|area-name)/).find(x => x.properties.name || KHE[x.properties.kind]);
    if (f) { const p = f.properties, k = f.layer.id.startsWith('area-name') ? ({ water: 'lake' }[p.kind] || p.kind) : p.kind; return openPlace({ name: p.name, kind: k, p: f.geometry.coordinates.slice(0, 2), x: p.ele || p.km2 }); }
    const r = feats(box(11), /^rt-hit$/)[0];
    if (r) { setSpot(null); return openRoute(r.properties.id); }
    const t = trackAt(e.point, 8);                   // a named or graded dirt road is worth a card of its own
    if (t && t.properties.name) { const ll = [e.lngLat.lng, e.lngLat.lat], was = cur; return void ensureLn().then(() => { if (cur !== was || state.nav) return; const it = lineOf(t.properties.name, ll); it ? lineOpen(it, '') : openPlace({ name: t.properties.name, kind: 'track', p: ll, stay: true }); }); }
    if (t && (t.properties.g >= 3 || map.getZoom() >= 12.5)) openPlace({ name: t.properties.name || '', kind: 'track', p: [e.lngLat.lng, e.lngLat.lat], stay: true });
    else if (!t && map.getZoom() >= 12) { const q = markAt(e.point, 9); if (q && q.kind === 'path') openPlace({ name: '', kind: 'trail', p: [e.lngLat.lng, e.lngLat.lat], stay: true }); }
  });
  const openPoint = ll => { if (state.plan || state.pick || document.body.classList.contains('rest')) return; lpAt = Date.now(); try { if (navigator.vibrate) navigator.vibrate(12); } catch (e) { /* not allowed here */ } if (state.nav || state.rec && cur === recBar) return pinAsk([ll.lng, ll.lat]); openPlace({ name: '', kind: 'point', p: [ll.lng, ll.lat] }); };
  map.on('touchstart', e => { clearTimeout(lpT); if (e.originalEvent.touches.length !== 1) return; lpXY = e.point; const ll = e.lngLat; lpT = setTimeout(() => openPoint(ll), 600); });
  map.on('dblclick', () => clearTimeout(pinT));
  map.on('touchmove', e => { if (lpXY && Math.hypot(e.point.x - lpXY.x, e.point.y - lpXY.y) > 10) clearTimeout(lpT); });
  for (const ev of ['touchend', 'touchcancel']) map.on(ev, () => clearTimeout(lpT));
  map.on('contextmenu', e => { e.preventDefault(); if (Date.now() - lpAt > 900) openPoint(e.lngLat); });

  // ---------- what the map knows about a route ----------
  const plural = (n, one, many) => n === 1 ? one : n + ' ' + many;
  const fuelName = f => !f[0] ? 'תחנת דלק' : /תחנ/.test(f[0]) ? f[0] : f[0] === 'דלק' ? 'תחנת דלק של חברת דלק' : 'תחנת ' + f[0];
  function routeNotes(r) {
    const z = r.zones, li = [], s = sky(r.flat[0]), drive = r.movH || r.km / 15, need = drive * 1.5 + 1, dayLen = (s.next.set - s.next.rise) / 36e5;
    if (r.cat === 'trail') li.push(['mil', '<b>שביל הליכה, לא מסלול לרכב.</b> ברוב השביל אין דרך לרכב, ובשמורות אסור לרדת מהדרכים המותרות. הוא מוצג כאן להתמצאות, ולמי שהולך ברגל.']);
    else li.push(['sun', (r.movH ? `<b>${durHM(r.movH)} שעות בתנועה</b> בנסיעה שהוקלטה. עם העצירות, הקבוצה הייתה בשטח ${durHM(r.totH)} שעות. ` : `<b>כ-${durHM(drive)} שעות בתנועה</b>, לפי 15 קמ"ש בממוצע. `) +
      (need > dayLen - 0.5 ? 'עם עצירות זה יותר מיום אור אחד בעונה הזאת: מתכננים לינת שטח, או מקצרים.'
        : `כדי לסיים באור יוצאים לא אחרי <b>${HM(new Date(s.next.set - need * 36e5))}</b>: זמן הנסיעה, עוד חצי ממנו לעצירות, ושעה של רזרבה לפני השקיעה (${HM(s.next.set)}).`)]);
    const own = ownTimes(r); if (own.length) li.push(['sun', 'הנסיעות שלכם במסלול הזה: ' + own.join('; ') + '.']); const oth = othersTimes(r); if (oth) li.push(['sun', oth]);
    if (z) {
      if (z.mil >= 0.3) li.push(['mil', `<b>${fmtKm(z.mil)} ק"מ בשטח צבאי</b> לפי המפה. בודקים מראש מול הגורמים הרשמיים.`]);
      if (z.res >= 0.3) li.push(['res', `<b>${fmtKm(z.res)} ק"מ בשמורה או בגן לאומי</b>${z.resNames.length ? ': ' + z.resNames.map(n => esc(n[0])).join(', ') : ''}.`]);
      if (z.rsa >= 0.3) li.push(['res', `<b>${fmtKm(z.rsa)} ק"מ בשטח שאושר כשמורה או גן, ועוד לא הוכרז</b>${z.rsaNames && z.rsaNames.length ? ': ' + z.rsaNames.map(n => esc(n[0])).join(', ') : ''}.`]);
      for (const k of ['A', 'B']) if (z[k] >= 0.1) li.push(['mil', `<b>${fmtKm(z[k])} ק"מ בשטח ${k}</b> לפי המפה.`]);
      if (r.fords || r.gates) li.push(['ford', 'על המפה, לאורך המסלול: ' + [r.fords ? plural(r.fords, 'מעבר מים אחד', 'מעברי מים') : '', r.gates ? plural(r.gates, 'שער אחד', 'שערים') : ''].filter(Boolean).join(' ו-') + '.']);
    }
    if (r.gr && r.cat !== 'trail') {
      const g = r.gr, nm = k => { const ns = [...new Set(g.runs.filter(x => x[2] === k && x[3]).map(x => esc(x[3])))].slice(0, 3); return ns.length ? ' (' + ns.join(', ') + ')' : ''; };
      const hard = [5, 4, 3].filter(k => g.km[k] >= 0.1).map(k => `<b>${fmtKm(g.km[k])} ק"מ בדירוג ${k}</b>${nm(k)}`), easy = g.km[1] + g.km[2], rest = Math.max(0, g.solid - g.graded);
      if (g.graded >= 0.1) li.push(['grade g' + g.max, 'דירוג הדרכים, לפי המפה: ' + (hard.length ? hard.join(', ') + '. ' + `<span class="req">דירוג ${g.max}: ${GRADE[g.max]}.</span> ` : '') + (easy >= 0.1 ? `${fmtKm(easy)} ק"מ בדרך עפר טובה (דירוג 1–2). ` : '') +
        (rest >= 0.5 ? `ל-${fmtKm(rest)} ק"מ מהמסלול אין דירוג במפה, וזה לא אומר שהם קלים.` : '')]);
      else li.push(['grade', 'למפה אין דירוג לדרכים שבמסלול הזה. זה לא אומר שהמסלול קל.']);
    }
    if (r.gapKm > 0) li.push(['gap', `<b>${r.gapKm} ק"מ בקווים ישרים.</b> בקובץ חסרות נקודות ב-${r.nGaps} קטעים, והם מסומנים במקווקו. אלה לא דרכים, והבדיקה כאן לא כוללת אותם.`]);
    let h = `<h3>מה במסלול</h3><ul class="facts">${li.map(x => `<li class="f-${x[0]}">${x[1]}</li>`).join('')}</ul>
      <p class="sub" style="margin-top:8px">${z ? 'המפה לא מכירה כל שטח אש וכל שמורה, והדירוג שבה חלקי. מה שלא מופיע כאן אינו אישור לנסוע.' : 'הבדיקה של שטחים צבאיים, שמורות ודירוג הדרכים עוד לא נטענה. בודקים על המפה, ומול הגורמים הרשמיים.'}</p>`;
    if (r.mk && r.mk.length) h += `<h3>הסימון שמחפשים בשטח</h3><div class="mkrow">${r.mk.filter(m => MKN[m[0]]).map(m => `<span>${mkSign(m[0])}<b>${MKN[m[0]]}</b><small>${fmtKm(Math.min(m[1], r.km))} ק"מ</small></span>`).join('')}</div><p class="sub">סימון שבילים לאורך המסלול, לפי המפה. יכולים לחפוף שני סימונים.</p>`;
    if (z) h += coordHTML(z.mil >= 0.3, z.res >= 0.3 || z.rsa >= 0.3, z.mil >= 0.3 ? milLats(r) : [], false, 'עם מי מתאמים במסלול הזה');
    if (r.along && r.along.length) h += `<h3>לאורך הדרך <small>לפי הקילומטר במסלול</small></h3><ul class="list">${r.along.map((a, i) => `<li><button class="row" data-poi="${i}"><span class="km">${fmtKm(a[0])}</span>${kindIcon(a[1])}<span><b>${esc(a[2])}</b><small>${KHE[a[1]]}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`;
    if (r.fuel) h += `<h3>דלק</h3><ul class="list">${[['s', 'מנקודת ההתחלה'], ['e', 'מנקודת הסיום']].map(([k, t]) => `<li><button class="row" data-fuel="${k}">${kindIcon('fuel')}<span><b>${esc(fuelName(r.fuel[k]))}</b><small>${fmtD(r.fuel[k][1])} בקו אווירי ${t}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul>`;
    return h;
  }
  let pmark = null;
  function bindProfile(r) {
    const svg = $('.profile'), out = $('#profOut'); if (!svg) return;
    const pr = r.prof.filter(p => p[1] != null), max = pr[pr.length - 1][0] || 1;
    const move = e => {
      const b = svg.getBoundingClientRect(), km = Math.max(0, Math.min(1, (e.clientX - b.left) / b.width)) * max;
      let best = pr[0]; for (const p of pr) if (Math.abs(p[0] - km) < Math.abs(best[0] - km)) best = p;
      const at = pointAt(r, km * 1000).p;
      if (!pmark) { const d = document.createElement('div'); d.className = 'pdot'; pmark = mark(d, at, 'הנקודה שעל הפרופיל'); } else pmark.setLngLat(at);
      out.textContent = `ק"מ ${km.toFixed(1)} · גובה ${Math.round(best[1])} מ'`;
    };
    svg.addEventListener('pointerdown', e => { svg.setPointerCapture(e.pointerId); move(e); });
    svg.addEventListener('pointermove', e => { if (e.buttons || e.pointerType === 'mouse') move(e); });
  }

  // ---------- knowledge: legend, before you go, about ----------
  // Something in the app failed: the driver is told in plain words and goes on, and the nonprofit gets a number, with nothing about who or where.
  let errT = 0;
  function failed(kind, e) { try { console.error('MASEIERR', kind, e && e.message); } catch (x) { /* nothing */ } srvCount('err-' + kind); if (kind === 'tap' && Date.now() - errT > 4000) { errT = Date.now(); toast('משהו השתבש. אפשר לנסות שוב, ואם זה חוזר: סוגרים את מסעי ופותחים.', 5200); } }
  window.addEventListener('error', e => { if (e && e.error && /app\.js|router\.js|mapstyle\.js/.test(String(e.filename || '') + String(e.error.stack || ''))) failed('run', e.error); });
  window.addEventListener('unhandledrejection', e => { const r = e && e.reason; if (r instanceof Error && !/abort|fetch|network|load/i.test(r.name + r.message)) failed('run', r); });
  const backTo = () => state.nav ? '<button class="back" data-act="navbar">› חזרה לנסיעה</button>' : state.rec ? '<button class="back" data-act="recback">› חזרה להקלטה</button>' : `<button class="back" data-act="${state.sel ? 'route' : 'home'}">› חזרה</button>`;
  const OPTS = [['ours', 'כל המסלולים על המפה', 'קו זהוב לכל מסלול שלנו ושלכם. כבוי: רואים אותם רק ליד רשימת המסלולים'], ['relief', 'תבליט וקווי גובה', 'צל על ההרים, וקו לכל 20 מטר כשמתקרבים'], ['grades', 'דירוג הקושי של דרכי העפר', 'גוון בין שני הקווים, ומספר: 3, 4 או 5'], ['bold', 'דרכי רכב מודגשות', 'קו עבה יותר לדרכי העפר'],
    ['hike', 'שבילים מסומנים להולכי רגל', 'קו אחד מקווקו. מכבים, ונשארות רק הדרכים לרכב'], ['paths', 'שבילי הליכה בלי סימון', 'לא מיועדים לרכב'], ['mil', 'שטחים צבאיים ושטחי אש', ''],
    ['res', 'שמורות טבע וגנים לאומיים', 'הגבולות של רשות הטבע והגנים'], ['oslo', 'שטחי A ו-B', ''], ['poi', 'נקודות על המפה', 'מים, חניונים, תצפיות, עתיקות ודלק'], ['wayPts', 'נקודות שעוברים לידן, בזמן נסיעה', 'מעיין, תצפית או מעבר מים: כרטיס לכמה שניות. וגם עצירה אפשרית, עד 700 מטר מהדרך'], ['her', 'מקומות מהמקרא', 'שמות מהתנ"ך על המפה. נוגעים, ורואים את הפסוק'], ['herq', 'גם מקומות שהזיהוי שלהם לא ודאי', 'מסומנים בסימן שאלה, כמו באטלס'], ['herDrive', 'מקום מהמקרא בזמן נסיעה', 'שורה שקטה בלוח הנסיעה כשעוברים ליד מקום כזה. בלי קול']];
  function settingsView() {
    cur = settingsView; did('map');
    const th = [['auto', 'לפי השעה'], ['day', 'בהיר'], ['night', 'כהה']];
    view.innerHTML = backTo() + `<h2>הגדרות מפה</h2>
      <h3>רקע המפה</h3><div class="seg" role="radiogroup" aria-label="רקע המפה">${th.map(t => `<button role="radio" aria-checked="${state.pref === t[0]}" class="${state.pref === t[0] ? 'on' : ''}" data-theme="${t[0]}">${t[1]}</button>`).join('')}</div>
      <p class="sub" style="margin-top:8px">"לפי השעה": גוון של בוקר, צהריים, ערב ולילה, לפי השמש. בלילה המסך כהה, כדי שלא יסנוור בנסיעה.</p>
      <h3>להדגיש נושא על המפה</h3><div class="cats fixk">${FK.filter(x => !FKNO.includes(x[0])).map(x => { const on = topicsOn().includes(x[0]); return `<button class="opt${on ? ' on' : ''}" aria-pressed="${on}" data-act="topic" data-v="${esc(x[0])}">${x[0]}</button>`; }).join('')}</div><p class="sub">כל המקומות של הנושא בנקודות זהב, בכל הארץ. מספר בעיגול: כמה יש שם. לסינון לפי קושי, מרחק ורכב: <button class="lnk" data-act="flt">סינון</button></p>
      <h3>מה רואים במפה</h3>
      ${OPTS.map(o => `<button class="sw" role="switch" aria-checked="${!!state.opts[o[0]]}" data-opt="${o[0]}"><span><b>${o[1]}</b>${o[2] ? `<small>${o[2]}</small>` : ''}</span><i></i></button>`).join('')}
      ${SRV ? `<button class="sw" role="switch" aria-checked="${state.opts.users !== false}" data-opt="users"><span><b>נקודות של משתמשים</b><small>מה שאחרים הוסיפו למפה: חניות, תצפיות, מעברים. לא נבדק בשטח</small></span><i></i></button>` : ''}
      <p class="note">דרכי העפר לרכב מוצגות תמיד. מכאן קובעים מה עוד רואים סביבן.</p>
      ${FRAMED ? '' : `<h3>בזמן ניווט</h3><button class="sw" role="switch" aria-checked="${(!!heVoice || voNav()) && voiceOn()}" data-opt="voice"${heVoice || voNav() ? '' : ' disabled'}><span><b>הנחיות בקול</b><small>${heVoice || voNav() ? 'פניות, ירידה מהמסלול ודרך קשה לפניכם' : 'במכשיר הזה לא מותקן קול בעברית'}</small></span><i></i></button>
      ${VO.has('n:d0') ? `<button class="sw" role="switch" aria-checked="${voiceOn() && state.opts.person !== false}" data-opt="person"${voiceOn() ? '' : ' disabled'}><span><b>דור מנחה את הדרך</b><small>${heVoice ? 'הפניות בקול של דור עובדיה, מהצוות שלנו. שמות של כבישים ומקומות נשארים בקול של הטלפון' : 'הפניות בקול של דור עובדיה, מהצוות שלנו'}</small></span><i></i></button>` : ''}
      <button class="sw" role="switch" aria-checked="${!!heVoice && voiceOn() && state.opts.herVoice !== false}" data-opt="herVoice"${heVoice && voiceOn() ? '' : ' disabled'}><span><b>מקומות מהמקרא בקול</b><small>כשעוברים ליד מקום: השם שלו ומשפט אחד עליו. הקלטה שלכם למקום מושמעת במקום הקול של הטלפון</small></span><i></i></button>
      <button class="btn2" data-act="voicetry" style="margin:10px 0 4px"${heVoice ? '' : ' disabled'}>השמעת דוגמה</button>`}
      <div class="two"><button class="btn2" data-act="optreset">ברירת המחדל</button><button class="btn2" data-act="legend">מקרא המפה</button></div>`;
    snap(wide() ? 'half' : 'full');
  }
  function legendView() {
    cur = legendView; did('map');
    const P = MASEI_PAL[state.theme];
    const ln = (c, w, dash) => `<svg class="sw" viewBox="0 0 60 16"><path d="M4 8H56" stroke="${c}" stroke-width="${w}" ${dash ? `stroke-dasharray="${dash}"` : 'stroke-linecap="round"'} fill="none"/></svg>`;
    const ar = (c, o, dash) => `<svg class="sw" viewBox="0 0 60 16"><rect x="3" y="2" width="54" height="12" rx="3" fill="${c}" fill-opacity="${o}" stroke="${c}" stroke-opacity=".75" ${dash ? `stroke-dasharray="${dash}"` : ''}/></svg>`;
    const two = (c, dash, tint) => `<svg class="sw" viewBox="0 0 60 16">${tint ? `<path d="M4 8H56" stroke="${tint}" stroke-width="5"/>` : ''}${[4, 12].map(y => `<path d="M4 ${y}H56" stroke="${c}" stroke-width="2.4" ${dash ? 'stroke-dasharray="8 4"' : ''}/>`).join('')}</svg>`;
    const nt = state.theme === 'night', T3 = nt ? ['#6B5518', '#86430F', '#7D1F3C'] : ['#FBE08A', '#FDB36B', '#EFA0B8'], UN = nt ? '#958E80' : '#7B6B57';
    const marks = `<svg class="sw" viewBox="0 0 60 16">${['#D1352B', '#1F6FD0', '#2F8F4E', P.black].map((c, i) => `<path d="M${4 + i * 14} 8h10" stroke="${c}" stroke-width="3.2"/>`).join('')}</svg>`;
    const km = `<svg class="sw" viewBox="0 0 60 16"><path d="M4 8H56" stroke="${P.gold}" stroke-width="4" stroke-linecap="round"/><circle cx="30" cy="8" r="7" fill="#13204A" stroke="${P.gold}"/><text x="30" y="11" font-size="8" font-weight="700" text-anchor="middle" fill="#F4F6FC" font-family="Rubik">10</text></svg>`;
    const hat = `<svg class="sw" viewBox="0 0 60 16"><defs><clipPath id="hc"><rect x="3" y="2" width="54" height="12" rx="3"/></clipPath></defs><g clip-path="url(#hc)" stroke="${P.mil}" stroke-opacity=".6" stroke-width="1.3">${[0, 1, 2, 3, 4, 5, 6, 7].map(i => `<path d="M${i * 9 - 6} 16L${i * 9 + 10} 0"/>`).join('')}</g><rect x="3" y="2" width="54" height="12" rx="3" fill="none" stroke="${P.mil}" stroke-opacity=".75" stroke-dasharray="3 3"/></svg>`;
    const sec = (t, rows) => `<h3>${t}</h3>${rows.map(r => `<div class="lg">${r[0]}<span>${r[1]}</span></div>`).join('')}`;
    view.innerHTML = backTo() + `<h2>מקרא המפה</h2><p class="sub">המפה רגועה בכוונה. בזהב: המסלולים.</p>` +
      sec('המסלולים', [[ln(P.gold, 4.5), 'המסלול שבחרתם'], [km, 'כמה קילומטרים עברתם מתחילת המסלול'], [`<svg class="sw" viewBox="0 0 60 16"><path d="M4 8H56" stroke="${P.gold}" stroke-width="6" stroke-linecap="round"/><path d="M6 8H54" stroke="${P.g5}" stroke-width="2.4" stroke-linecap="round"/></svg>`, 'צבע בתוך הקו הזהוב: המסלול עובר שם בדרך שהמפה מדרגת 3, 4 או 5'], [ln(P.gold, 3, '1 6'), 'קטע שחסר בקובץ: קו ישר, לא דרך'], [ln(P.gold, 2.4), 'שאר המסלולים, דק ובהיר יותר']]) +
      sec('לרכב או ברגל', [[two('#D1352B'), 'שני קווים מלאים: דרך עפר לכל רכב (דירוג 1–2)'], [two('#D1352B', 1), 'שני קווים מקווקווים: דרך עפר ל-4X4, או בלי דירוג במפה'], [ln('#D1352B', 2.6, '6 4'), 'קו אחד מקווקו: שביל להולכי רגל בלבד'],
        [marks, 'צבע הקו הוא צבע הסימון שעל הסלעים'], [`<span class="sw mkw">${mkSign('red')}</span>`, 'הסימן כמו שהוא מצויר בשטח. בנסיעה כתוב גם איזה צבע מחפשים'], [two(UN, 1), 'חום: דרך בלי סימון שבילים'], ...(state.opts.paths ? [[ln(P.path, 1.8, '2 4'), 'שביל הליכה בלי סימון']] : []), [ln(P.mil, 2, '2 5'), 'כניסה אסורה או מוגבלת, לפי המפה']]) +
      sec('כמה הדרך קשה', [[two(UN, 1, T3[0]), 'דירוג 3: לרכב עם הנעה כפולה'], [two(UN, 1, T3[1]), 'דירוג 4: מרווח גחון גבוה או הילוך כוח'], [two(UN, 1, T3[2]), 'דירוג 5: נעילות ומרווח גחון גבוה']]) +
      `<p class="note">שני קווים מתחילים להופיע כשמתקרבים. מרחוק כל דרך היא קו אחד. הדירוג הוא של מתנדבי המפה הפתוחה, ורק חלק מהדרכים מדורגות: דרך בלי דירוג אינה בהכרח דרך קלה. אף אחד לא בדק את הדירוג בשבילכם, ושני קווים לא אומרים שמותר להיכנס.</p>` +
      sec('שטחים', [[hat, 'שטח צבאי או שטח אש'], [ar(P.prot, 0.1), 'שמורת טבע או גן לאומי, מוכרזים'], [ar(P.prot, 0.04, '6 4'), 'שטח שאושר בתוכנית כשמורה או גן, ועוד לא הוכרז'], [ar(P.prot, 0.02, '1.5 4'), 'תוכנית לשמורה או גן שהופקדה, ועוד לא אושרה'], [ar(P.oslo, 0.2), 'שטח A (כהה) או B (בהיר)']]) +
      sec('מים', [[ln(P.waterLine, 2.2, '8 4'), 'נחל אכזב: זורם רק אחרי גשם'], [ln(P.waterLine, 2.6), 'נחל איתן או נהר'], [kindIcon('spring'), 'מעיין או מפל'], [kindIcon('well'), 'באר, בור מים או נקודת מים'], [kindIcon('ford'), 'מעבר מים']]) +
      sec('נקודות', [[kindIcon('camp'), 'חניון לילה או חניון יום'], [kindIcon('view'), 'תצפית'], [kindIcon('cave'), 'מערה'], [kindIcon('ruins'), 'עתיקות, מצודה, קבר או אנדרטה'], [kindIcon('fuel'), 'תחנת דלק'],
        [kindIcon('peak'), 'פסגה, עם הגובה במטרים'], [kindIcon('gate'), 'שער'], ...(SRV ? [['<i class="ki lgu"></i>', 'נקודה שמשתמש הוסיף: לא נבדקה בשטח']] : []), [kindIcon('her'), 'מקום מהמקרא: נוגעים, ורואים את הפסוק. שם עם סימן שאלה (?): הזיהוי של המקום לא ודאי']]) +
      `<p class="note">נוגעים בכל נקודה או שם על המפה כדי לקבל פרטים ונקודת ציון. נגיעה ארוכה נותנת נקודת ציון לכל מקום. המידע יכול להיות חסר או לא מעודכן.</p><button class="btn2" data-act="sources">מאיפה המידע</button>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function guideView() {
    cur = guideView; did('guide');
    const items = ['לא יוצאים לבד: שני רכבים לפחות.', 'מישהו בבית יודע לאן נסעתם, ומתי אתם חוזרים.',
      winter() ? 'תחזית והתרעות שיטפונות: בודקים בבוקר היציאה. כשיש התרעה, לא נכנסים לנחלים.' : 'תחזית: בודקים בבוקר היציאה. בימים חמים יוצאים מוקדם, ולוקחים יותר מים.',
      'שטחי אש ושמורות: מתאמים ובודקים מראש, מול הגורמים הרשמיים.', 'דלק מלא, ומים לכל הנוסעים עם רזרבה ליום נוסף.', 'גלגל חלופי תקין, ג\'ק, מד לחץ אוויר ומדחס.',
      'ציוד חילוץ: רצועת חילוץ, שאקלים, את חפירה וכפפות.', 'ערכת עזרה ראשונה, פנס, טלפון טעון ומטען לרכב.'].concat(FRAMED ? [] : ['מפת האזור שמורה במכשיר, ונפתחת גם במצב טיסה.']);
    view.innerHTML = backTo() + `<h2>לפני שיוצאים</h2><p class="sub">מסמנים אחד אחד, ויוצאים בלב שקט.</p>${voBtn('before')}
      ${items.map(t => `<button class="check"><i></i><span>${t}</span></button>`).join('')}
      <div class="two" style="margin-top:10px"><button class="btn2" data-act="prayer">תפילת הדרך</button>${FRAMED ? '<button class="btn2" data-act="legend">מקרא המפה</button>' : '<button class="btn2" data-act="offline">מפות בלי קליטה</button>'}</div>
      <button class="btn2" data-act="rescue">נתקעתם? בקשת חילוץ</button><h3>ששת כללי הניווט</h3><ul class="facts">${NAVR.map(x => `<li>${x}</li>`).join('')}</ul>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function aboutView() {
    cur = aboutView;
    const built = (state.manifest && state.manifest.built) || '';
    view.innerHTML = backTo() + `<div class="hello"><img src="${emblem()}" alt=""><div><h2>ידיעת דרך · מסעי</h2><p class="sub">${FRAMED ? 'אב-טיפוס' : 'גרסת ניסוי ' + APP_V} · ניווט שטח 4X4 של עמותת ידיעת דרך ישראל</p></div></div>
      <p class="lead2">העמותה מחלצת בחינם ובהתנדבות, יוצאת לטיולי שטח, ומחברת אנשים לדרכים ולמורשת של הארץ. מסעי נבנית כדי שמי שנמצא בשטח יידע את הדרך, ולא יהיה שם לבד.</p>${voBtn('join')}
      <p class="verse2">"ויכתב משה את מוצאיהם למסעיהם"<span>במדבר לג, ב</span></p>
      <p class="lead2">מאחורי מסעי עומד הצוות של העמותה: מי שמתכנן את המסלולים, מי שמדריך בנהיגה, מי שאחראי על הבטיחות והציוד, ומי שיוצא לחלץ.</p>
      <h3>מה יש במסעי</h3><ul class="facts ok"><li>מפת שטח של כל הארץ בעברית, ברקע בהיר או כהה, עם דרכי עפר בצבע לפי הדירוג שלהן.</li><li>חיפוש: יישובים, מעיינות, נחלים, מעלות, חניוני לילה ונקודות ציון. וגם כתובת: רחוב, מספר ועיר.</li>${FRAMED ? '' : '<li>מסלול מהמקום שאתם עומדים בו אל כל מקום או כתובת: דרכי העפר עד הכביש, ובכביש ממשיכים ב-Waze. וכפתור "הביתה".</li><li>מזג האוויר במסלול לשלושה ימים, וגבהים לפרופיל של מסלול שאין בו גבהים. רק כשמבקשים, מהשירות הפתוח Open-Meteo.</li>'}
      <li>נקודת ציון לכל מקום על המפה, ושיתוף שלה בקישור שנפתח במסעי.</li><li>ייבוא מסלולים מקובצי GPX, עם פרופיל גובה ושעות אור.</li>
      ${FRAMED ? '<li>נסיעת הדגמה, דיווח מהשטח ובקשת חילוץ מול לירי.</li>' : '<li>המיקום שלכם על המפה, ניווט לאורך מסלול והקלטה של נסיעה.</li><li>מפות ששמורות במכשיר, לנסיעה בלי קליטה.</li><li>דיווח מהשטח ובקשת חילוץ מול לירי.</li>'}
      <li>מקומות מהמקרא על המפה: נוגעים בשם, ורואים פסוק שהמקום נזכר בו. מקום שהזיהוי שלו לא ודאי מסומן בסימן שאלה.</li><li>"מה סביבנו": מה שקרוב אליכם עכשיו, עם המרחק והכיוון. למי שיושב ליד הנהג.</li><li>מסעי נחה בשבת ובחג, כמו העמותה. נסיעה שכבר התחילה לא נקטעת, ומצב חירום משאיר את המפה, המיקום ומספרי החירום.</li><li>שעות האור, התאריך העברי ופרשת השבוע, ובערב שבת גם שעות הדלקת הנרות וצאת השבת.</li><li>תפילת הדרך בשלושה נוסחים, ורשימת בדיקה לפני היציאה.</li>${SRV ? '<li>טיול עם חברים בקישור אחד: תוכנית, ציוד, מפה, ומי מוכן. ומי שרוצה מפרסם אותו, עם תמונה מוכנה לפוסט.</li><li>נקודות, תמונות ודיווחים מהדרך של משתמשים אחרים, ושלכם אם תבחרו לשתף.</li>' : ''}</ul>
      ${FRAMED ? '<p class="note">זו תצוגה בתוך Claude, והיא חוסמת מיקום ושמירה במכשיר. המיקום האמיתי, הניווט, ההקלטה והמפות בלי קליטה עובדים בכתובת של מסעי עצמה.</p>' : ''}
      <h3>מה עוד בדרך</h3><ul class="facts"><li>תבליט, קווי גובה ושיפוע של כל מעלה.</li><li>לראות את חברי הקבוצה על המפה, למי שבוחר לשתף. ו"יצאתי, חזרתי".</li></ul>
      <p class="note">המפה: © משתתפי OpenStreetMap, ברישיון ODbL${built ? '. נבנתה ב-' + esc(String(built).slice(0, 10).split('-').reverse().join('.')) : ''}. גבולות השמורות והגנים: רשות הטבע והגנים. המפה והמסלולים הם מידע בלבד, וכל נסיעה באחריות הנהג.</p><button class="btn2" data-act="sources">מידע ציבורי: כל המקורות</button>
      <p class="note">שעות השבת מחושבות לפי השמש באזור שבמרכז המפה. הדלקת נרות: 40 עד 20 דקות לפני השקיעה, לפי מנהג המקום. צאת השבת: כשהשמש 8.5 מעלות מתחת לאופק. לוח של הקהילה קודם לכל חישוב.</p>
      <p class="note">${SRV ? '<b>ספירה אנונימית:</b> הטלפון מודיע לשרת של העמותה שפתחו את מסעי, ובאיזה חלק שלה השתמשו. בלי שם, מספר, מיקום או מזהה. ' : ''}בלי פרסומות ובלי מעקב אחרי אנשים. מה שאתם מסמנים נשאר במכשיר, עד שאתם בוחרים לשלוח. בחיפוש בקול, הדיבור עובר לשירות הזיהוי של הדפדפן (גוגל או אפל). כשמבקשים תחזית, נקודות מהמסלול נשלחות ל-Open-Meteo, בלי שם ובלי מזהה. נבנתה על רכיבים פתוחים: MapLibre, PMTiles, והגופנים Rubik ו-Karantina. מקומות המקרא: OpenBible.info ו-STEPBible (CC BY 4.0), והפסוקים מתוך "מקרא על פי המסורה" שבוויקיטקסט (CC BY-SA 4.0).</p>
      ${SW_OK ? `<button class="btn2" data-act="update">${state.update ? 'עדכון לגרסה החדשה' : 'בדיקת עדכון'}</button>` : ''}
      ${FRAMED ? '' : '<button class="btn2" data-act="fixany">תקלה באפליקציה? הצעה לשיפור</button>'}${SRV ? `<button class="btn2" data-act="cntoff" aria-pressed="${state.opts.count !== false}">${state.opts.count === false ? 'הספירה האנונימית כבויה. להדליק' : 'לכבות את הספירה האנונימית'}</button>` : ''}<button class="btn2" data-act="terms">התקנון</button><div class="two" style="margin-top:8px"><a class="btn2" target="_blank" rel="noopener" href="${BASE}accessibility.html">הצהרת נגישות</a><a class="btn2" target="_blank" rel="noopener" href="${BASE}privacy.html">פרטיות</a></div><a class="btn2" target="_blank" rel="noopener" href="${SITE}">לאתר העמותה</a><button class="btn2" data-act="licenses">הרישיונות של הרכיבים הפתוחים</button>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  const HOW = ['<b>מחפשים למעלה:</b> מקום, נחל, מעיין, מעלה או נקודת ציון.', '<b>נוגעים במפה</b> כדי לקבל פרטים. נגיעה ארוכה נותנת נקודת ציון לכל מקום.', '<b>הלשונית שלמטה נגררת:</b> למעלה כדי לקרוא, למטה כדי לראות מפה.',
    '<b>כפתור השכבות</b> שעל המפה קובע רקע בהיר או כהה, ומה רואים: שבילי הליכה, שטחי אש, נקודות.', '<b>כפתור המיקום</b> מראה איפה אתם, והמפה נוסעת איתכם.', '<b>דרך כתומה או אדומה</b> היא דרך שהמפה מדרגת כקשה. נוגעים בה, ורואים למה.'];
  const HOW4 = [['line', 'בוחרים מסלול', 'מהרשימה, או מתכננים אחד: נוגעים במפה, נקודה אחרי נקודה.', 'routes', 'למסלולים'], ['down', 'מורידים את המפה בבית', 'בשטח אין קליטה. פותחים את המסלול, ולוחצים "הורדה", ב-Wi-⁠Fi.', 'offline', 'למפות'],
    ['point', 'לוחצים "יוצאים לדרך"', 'החץ מראה לאן, וקול אומר מה לפניכם. ירדתם מהמסלול? מסעי מראה איך חוזרים.', 'firstdrive', 'הדגמה'], ['check', 'נתקעתם? לוחצים "חילוץ"', 'קודם מה עושים לבד, ואז הודעה מוכנה למתנדבים של העמותה, עם המיקום.', 'rescue', 'לראות']];
  const HOWTXT = `מסעי: ניווט שטח 4X4 של עמותת ידיעת דרך ישראל. חינם, ואפשר גם בלי הרשמה.\n\nאיך משתמשים:\n1. בוחרים מסלול.\n2. מורידים את המפה בבית, ב-Wi-⁠Fi.\n3. בשטח לוחצים "יוצאים לדרך".\n4. נתקעתם? לוחצים "חילוץ".\n\n${APP_URL}#start\n\nמסעי מציגה מידע, ולא בודקת מסלולים. הנסיעה באחריות הנהג.`;
  function howView() {
    cur = howView;
    view.innerHTML = backTo() + `<h2>איך משתמשים במסעי</h2><p class="sub">ארבע פעולות, וזה הכול.</p><ol class="stepsList">${HOW4.filter(h => h[3] !== 'offline' || !FRAMED).map((h, i) => `<li><div class="row step"><i class="ki"><b>${i + 1}</b></i><span><b>${h[1]}</b><small>${h[2]}</small></span>${h[3] === 'firstdrive' && !firstRoute() ? '' : `<button class="mini" data-act="${h[3]}">${h[4]}</button>`}</div></li>`).join('')}</ol>
      ${FRAMED ? '' : '<button class="btn2" data-act="howsend">לשלוח את ההסבר לחבר</button>'}<h3>כדאי לדעת</h3><ul class="facts">${HOW.map(h => `<li>${h}</li>`).join('')}</ul>
      <div class="two" style="margin-top:12px"><button class="btn2" data-act="settings">הגדרות מפה</button><button class="btn2" data-act="legend">מקרא המפה</button></div>`;
    LS.set('masei.how', 1); snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  // Tefilat HaDerech, from the nonprofit's own page: the text is kept block by block exactly as it is there, and never typed again.
  let prayer = null;
  function prayerView() {
    cur = prayerView;
    const head = `${backTo()}<h2>תפילת הדרך</h2>`;
    if (!prayer) { view.innerHTML = head + '<p class="sub">טוען…</p>'; snap(wide() ? 'half' : 'full');
      return getJSON(BASE + 'prayer.json').then(j => { prayer = j || { blocks: [] }; if (cur === prayerView) prayerView(); }); }
    const secs = []; for (const b of prayer.blocks) { if (b[0] === 'H2') secs.push({ t: b[1], p: [] }); else if (secs.length) secs[secs.length - 1].p.push(b[1]); }
    const nus = secs.filter(x => /נוסח/.test(x.t)), info = secs.filter(x => !/נוסח/.test(x.t));
    if (!nus.length) { view.innerHTML = head + `<p class="note">הנוסח לא נטען. הוא נמצא גם בדף של העמותה.</p><a class="btn2" target="_blank" rel="noopener" href="${PRAYER}">לדף תפילת הדרך באתר העמותה</a>`; return; }
    const short = t => t.replace(/^.*נוסח\s*/, ''), pick = LS.get('masei.nusach', null), cho = nus.find(x => short(x.t) === pick);
    const pointed = t => /[\u05B0-\u05C7]/.test(t);
    view.innerHTML = head + `<p class="sub">הנוסח כפי שהוא בדף של העמותה. בוחרים נוסח, והוא נשמר לפעם הבאה.</p>
      <div class="seg" role="radiogroup" aria-label="נוסח">${nus.map(x => `<button role="radio" aria-checked="${x === cho}" class="${x === cho ? 'on' : ''}" data-nusach="${esc(short(x.t))}">${esc(short(x.t))}</button>`).join('')}</div>
      ${cho ? `<div class="tfila" lang="he">${cho.p.map(t => `<p class="${pointed(t) && t.length > 60 ? 'tf' : 'tn2'}">${esc(t)}</p>`).join('')}</div>` : ''}
      ${info.map(x => `<h3>${esc(x.t)}</h3>${x.p.map(t => `<p class="tn2">${esc(t)}</p>`).join('')}`).join('')}
      <p class="note">מקורות הנוסח: ויקיטקסט (אשכנז וספרד) וספריא, מהדורת Shaliehsaboo (עדות המזרח). כל קטע הושווה אות באות לדף של העמותה.</p>
      <a class="btn2" target="_blank" rel="noopener" href="${PRAYER}">הדף המלא באתר העמותה</a>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  const termsHTML = () => TERMS.sections.map((sec, i) => `<h3>${i + 1}. ${esc(sec[0])}</h3>` + sec[1].map((t, k) => `<p class="tp"><span class="tn">${i + 1}.${k + 1}</span> ${esc(t)}</p>`).join('')).join('');
  function termsView() {
    cur = termsView;
    view.innerHTML = `<button class="back" data-act="about">› חזרה</button><h2>התקנון</h2><p class="sub">גרסה ${TERMS.v} · ${esc(TERMS.date)} · אישרתם אותו בכניסה הראשונה.</p><div class="tdoc">${termsHTML()}</div>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  // ---------- public information in one place: whose it is, how fresh it is, and where to check it ----------
  const DMY = d => esc(String(d || '').slice(0, 10).split('-').reverse().join('.'));
  function sourcesView() {
    cur = sourcesView;
    const built = (state.manifest && state.manifest.built) || '', parks = ((state.manifest && state.manifest.sources) || []).find(x => x.kind === 'parks');
    const it = (ico, t, who, d, sub, opt) => `<li><div class="row src"><i class="ki"><svg viewBox="0 0 24 24">${G[ico]}</svg></i><span><b>${t}</b><small><strong>${who}</strong>${d ? ' · ' + d : ''}</small><small>${sub}</small></span>${opt ? `<button class="sw mini-sw" role="switch" aria-label="${t} על המפה" aria-checked="${!!state.opts[opt]}" data-srcopt="${opt}"><i></i></button>` : ''}</div></li>`;
    const go = (ico, t, sub, href) => `<li><a class="row" target="_blank" rel="noopener" href="${href}"><i class="ki"><svg viewBox="0 0 24 24">${G[ico]}</svg></i><span><b>${t}</b><small>${sub}</small></span><span class="chev">‹</span></a></li>`;
    view.innerHTML = backTo() + `<h2>מידע ציבורי</h2><p class="sub">כל מה שעל המפה, במקום אחד: של מי המידע, מתי עודכן, ומה הוא לא אומר.</p>
      <h3>על המפה</h3><ul class="list">` +
      (parks ? it('tree', 'שמורות טבע וגנים לאומיים', 'רשות הטבע והגנים', 'קובץ מ-11.1.2026', 'שטחים מוכרזים, שטחים שאושרו, ותוכניות שעוד לא אושרו, כל סוג בקו אחר. הקובץ לא אומר באילו דרכים מותר לנסוע בשמורה.', 'res') : '') +
      it('line', 'דרכים, שבילים ודירוג', 'המפה הפתוחה OpenStreetMap', DMY(built), 'מתנדבים ממפים ומדרגים. דרך יכולה להיות חסרה, חסומה או לא מעודכנת.') +
      (((state.manifest && state.manifest.sources) || []).some(x => x.kind === 'relief') ? it('peak', 'תבליט וקווי גובה', 'Copernicus, האיחוד האירופי', 'מודל של 30 מטר', 'הקו מקורב: מצוק נמוך או סלע לא נראים בו. © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.', 'relief') : '') +
      it('wadi', 'מים במעיינות: מה נמדד', 'רשות המים, data.gov.il', 'המדידה האחרונה של כל מעיין', 'מופיע בכרטיס של מעיינות שיש להם מדידה. מדידה של פעם לא אומרת שיש מים היום, ולא שהם ראויים לשתייה.') +
      it('place', 'לינה, אוכל, חנויות ומוסכים', 'המפה הפתוחה OpenStreetMap', DMY(built), 'בחיפוש ובסינון. רק מה שמתנדבים רשמו, ולכן זה חלקי.') +
      it('point', 'תחנות דלק: הרשימה והטלפונים', 'משרד האנרגיה, data.gov.il', 'רשימה מ-1.12.2025', 'תחנה שלא הייתה במפה נוספה ממנה.') +
      it('point', 'מעיינות, חניונים, תצפיות ודלק', 'המפה הפתוחה OpenStreetMap', DMY(built), 'נוגעים בנקודה, ורואים מה מטיילים כתבו עליה. מעיין על המפה לא אומר שיש בו מים היום.', 'poi') +
      it('zone', 'שטחים צבאיים ושטחי אש', 'המפה הפתוחה OpenStreetMap', DMY(built), 'זה לא קובץ של צה"ל, והוא לא אומר מתי יש אימונים. בודקים מראש מול הגורמים הרשמיים.', 'mil') +
      it('zone', 'שטחי A ו-B', 'המפה הפתוחה OpenStreetMap', DMY(built), 'לפי המפה, לא לפי מקור רשמי.', 'oslo') +
      it('book', 'מקומות מהמקרא', 'OpenBible.info ו-STEPBible', '', 'הפסוקים מ"מקרא על פי המסורה". זיהוי לא ודאי מסומן בסימן שאלה.', 'her') +
      `</ul><h3>כשמבקשים, עם קליטה</h3><ul class="list">` +
      it('wadi', 'מזג אוויר וגבהים', 'Open-Meteo', '', 'תחזית של מודל, לא אזהרה רשמית.') + `</ul>
      <h3>לפני שיוצאים</h3><ul class="list"><li><button class="row" data-act="coord"><i class="ki"><svg viewBox="0 0 24 24">${G.check}</svg></i><span><b>עם מי מתאמים</b><small>שטחי אש, שמורות ויערות: הטלפונים</small></span><span class="chev">‹</span></button></li></ul>
      <h3>בודקים במקור הרשמי</h3><p class="sub">מידע שמשתנה מיום ליום נפתח באתר של מי שאחראי עליו.</p><ul class="list">` +
      `<li><button class="row" data-act="alerts"><i class="ki"><svg viewBox="0 0 24 24">${G.wadi}</svg></i><span><b>אזהרות ועדכונים</b><small>השירות המטאורולוגי והודעות צה"ל</small></span><span class="chev">‹</span></button></li>` +
      go('tree', 'סגירות, מבזקים והזמנת כניסה לשמורות', 'רשות הטבע והגנים', 'https://www.parks.org.il/') + `</ul>
      ${parks ? '<button class="btn2" data-act="rtgrules">הכללים של רשות הטבע והגנים לשכבה</button>' : ''}<button class="btn2" data-act="licenses">כל הרישיונות</button>
      ${FRAMED ? '' : '<button class="btn2 quiet" data-act="fixany">תקלה באפליקציה? הצעה לשיפור</button>'}
      <p class="note">המידע מוצג כדי לעזור להתמצא. הוא לא מחליף את השילוט בשטח ואת ההוראות של הגורמים הרשמיים.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  // The Authority asks that its own list of rules goes with the layer. The words are theirs, as they stand on its download page (the second rule is cut short there too).
  const RTG = ['המידע בשכבה זו עדכני ליום הוצאתו. על המשתמש האחריות לבדוק את עדכניות המידע בכל זמן נתון.',
    'לכל תוכנית מקומית/מפורטת (שמורת טבע או גן לאומי) יש תקנון (הוראות תכנית) משלה, והמידע הגאוגרפי אינו ממצה את המידע שבתקנונים. לשם עיון בתקנונים יש לפנות לאתר מנהל התכנון. כך לגבי כל ש"ט/ג"ל מוכרזים, יש לעיי',
    'דיוק המידע הוא על פי התשריט הפרטני (הקשיח) לכל תכנית.', 'אין להסתמך על מידע זה לכל צורך שהוא. יש לבדוק באופן פרטני את הגבולות והסטטוסים עם אגף תכנון ברט"ג.', 'אין לבצע כל שינוי בשכבה ובמידע.',
    'העיון במידע הינו בכפוף לאמור במסמך המלווה "שכבות שמורות טבע וגנים לאומים – מסמך הסבר" (מספטמבר 2016). המידע בשכבות שמורות טבע וגנים לאומיים – תכניות מפורטות, הינו של רט"ג, והמידע בשכבות תכניות המתאר המחוזיות והארציות הינו של מנהל התכנון במשרד האוצר. לרט"ג או למנהל התכנון (בהתאמה) זכויות יוצרים על כל המשתמע מכך. רט"ג או משרד האוצר לא יישאו בכל אחריות לשימוש ו/או לתוצאות השימוש בנתונים.',
    'כל המוריד שכבה מכל סוג, מתחייב לדאוג לכך שרשימת כללים זו תצורף בעת פרסום/העברת המידע או חלקים ממנו.'];
  function rtgRules() {
    cur = rtgRules;
    view.innerHTML = `<button class="back" data-act="sources">› חזרה</button><h2>שמורות וגנים: הכללים</h2><p class="sub">רשימת הכללים של רשות הטבע והגנים, כלשונה, כפי שהיא מופיעה בדף ההורדה שלה.</p>
      <div class="tdoc">${RTG.map((t, i) => `<p class="tp"><span class="tn">${i + 1}.</span> ${esc(t)}</p>`).join('')}</div>
      <h3>מה מוצג במסעי</h3><p class="lead2">השכבה "שמורות וגנים בתכניות מפורטות" מ-11.1.2026: שטחים מוכרזים, שטחים מאושרים, ותוכניות שהופקדו ועוד לא אושרו. לכל סוג קו אחר, והשם שלו כתוב לאורך הגבול. הגבולות לא נערכו, והם מצוירים ברזולוציה של המפה. שמורות שאינן בקובץ מוצגות לפי OpenStreetMap. כמה קילומטרים ממסלול עוברים בשמורה: חישוב שלנו.</p>
      <a class="btn2" target="_blank" rel="noopener" href="https://www.parks.org.il/files/${encodeURI('הורדת-מידע-גאוגרפי')}/">לדף של רשות הטבע והגנים</a>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  let licTxt = null;
  function licenseView() {
    cur = licenseView;
    view.innerHTML = `<button class="back" data-act="about">› חזרה</button><h2>רישיונות</h2><p class="sub">המפה והרכיבים הפתוחים שמסעי בנויה עליהם, והרישיון של כל אחד מהם.</p><pre class="lic" dir="ltr">${licTxt == null ? 'טוען…' : esc(licTxt)}</pre>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
    if (licTxt == null) fetch(BASE + 'licenses.txt').then(r => r.ok ? r.text() : Promise.reject()).then(t => { licTxt = t; }, () => { licTxt = 'לא הצלחתי לטעון את הקובץ licenses.txt.'; }).then(() => { if (cur === licenseView) licenseView(); });
  }

  // ---------- drive along a route (demo) ----------
  let puck;
  // The vehicle on the map: a plain boxy 4x4 seen from above, nose up. Drawn here, not taken from any maker's design.
  const PUCK = '<svg viewBox="0 0 24 24"><path d="M12 2l8 19-8-4.500L4 21z" fill="#F2C14A" stroke="#0A1020" stroke-width="1.300" stroke-linejoin="round"/></svg>';
  // The same vehicle from the side, for the ride strip: nose to the right, wheels on the line y = 0.
  const JEEP_SIDE = '<path class="jb" d="M-16-5h3.5l2.2-8.5h12.6l5.2 7.3h7a2.2 2.2 0 0 1 2.2 2.2v3.4h-32.7z"/><path class="jg" d="M-8.4-12h9.4l3.6 5.4h-14.4z"/><rect class="jw" x="-19.6" y="-11" width="3.2" height="8" rx="1.4"/>' +
    '<circle class="jw" cx="-8.5" cy="-1.6" r="5"/><circle class="jh" cx="-8.5" cy="-1.6" r="1.9"/><circle class="jw" cx="9.5" cy="-1.6" r="5"/><circle class="jh" cx="9.5" cy="-1.6" r="1.9"/>';
  // ---------- the ride strip: what the road does over the next two kilometres ----------
  function eleAt(r, km) {                            // height at a distance along the route, from the route's own profile samples
    const pr = r.eprof || (r.eprof = r.prof.filter(p => p[1] != null)); if (pr.length < 2) return null;
    if (km <= pr[0][0]) return pr[0][1]; if (km >= pr[pr.length - 1][0]) return pr[pr.length - 1][1];
    let lo = 0, hi = pr.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (pr[m][0] <= km) lo = m; else hi = m; }
    const f = (km - pr[lo][0]) / ((pr[hi][0] - pr[lo][0]) || 1); return pr[lo][1] + (pr[hi][1] - pr[lo][1]) * f;
  }
  const RIDE_BACK = 250, RIDE_SPAN = 2000;           // metres shown behind the vehicle, and in all
  function rideDraw(n) {
    const box = $('#ride'); if (!box || !n) return;
    if (n.s > (n.sMax || 0)) n.sMax = n.s;             // how far along the route the drive has come, for its summary
    { const t = Date.now(); if (t - (n.herT || 0) > 2000) { n.herT = t; navHer(n); } }
    const r = n.r, W = Math.max(200, box.clientWidth || 320), H = 62, total = r.cum[r.cum.length - 1], s0 = n.s - RIDE_BACK, P = MASEI_PAL[state.theme];
    const X = m => (m - s0) / RIDE_SPAN * W, has = eleAt(r, 0) != null, pts = [];
    for (let m = Math.max(0, s0); m <= Math.min(total, s0 + RIDE_SPAN) + 1; m += 50) pts.push([m, has ? eleAt(r, m / 1000) : 0]);
    if (pts.length < 2) return;
    { const show = has || !!(r.gr && r.gr.runs.some(x => x[2] >= 3)); box.hidden = !show; if (!show) return; }
    const lo = Math.min(...pts.map(p => p[1])), hi = Math.max(...pts.map(p => p[1])), span = Math.max(hi - lo, 45);
    const Y = e => has ? H - 12 - (e - lo) / span * (H - 34) : H - 22, xy = p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1);
    const line = 'M' + pts.map(xy).join('L'), x0 = X(pts[0][0]).toFixed(1), x1 = X(pts[pts.length - 1][0]).toFixed(1);
    const bands = !r.gr ? '' : r.gr.runs.filter(x => x[2] >= 3 && x[1] > pts[0][0] && x[0] < pts[pts.length - 1][0]).map(x => {
      const seg = pts.filter(p => p[0] >= x[0] - 25 && p[0] <= x[1] + 25); if (seg.length < 2) return '';
      return `<path d="M${seg.map(xy).join('L')}" fill="none" stroke="${P['g' + x[2]]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>`; }).join('');
    const e = m => has ? eleAt(r, Math.max(0, Math.min(total, m)) / 1000) : 0, here = e(n.s), xv = X(n.s), yv = Y(here);
    const tilt = has ? deg(Math.atan2(Y(e(n.s + 60)) - Y(e(n.s - 60)), X(n.s + 60) - X(n.s - 60))) : 0;
    const end = total <= s0 + RIDE_SPAN ? `<path d="M${X(total).toFixed(1)} ${(Y(e(total)) - 16).toFixed(1)}v16M${X(total).toFixed(1)} ${(Y(e(total)) - 16).toFixed(1)}h9l-3 3.5 3 3.5h-9" fill="${P.gold}" stroke="var(--ink)" stroke-width="1.3" stroke-linejoin="round"/>` : '';
    box.querySelector('svg').setAttribute('viewBox', `0 0 ${W} ${H}`);
    box.querySelector('svg').innerHTML = `<path d="${line}L${x1},${H}L${x0},${H}Z" class="ra"/><path d="${line}" class="rl"/>${bands}${end}<g transform="translate(${xv.toFixed(1)} ${yv.toFixed(1)}) rotate(${Math.max(-38, Math.min(38, tilt)).toFixed(1)})">${JEEP_SIDE}</g>`;
    const slope = has ? (e(n.s + 75) - e(n.s - 75)) / 150 * 100 : null, run = r.gr && r.gr.runs.find(x => x[0] <= n.s && x[1] >= n.s), g = run ? run[2] : 0;
    const set = (id, t, cls) => { const el = $(id); if (el) { el.textContent = t; if (cls != null) el.className = cls; } };
    set('#rideAlt', has ? `גובה ${Math.round(here)} מ'` : ''); set('#navAlt', has ? String(Math.round(here)) : '–');
    set('#rideSlope', slope == null ? '' : Math.abs(slope) < 2 ? 'מישור' : (slope > 0 ? 'עלייה ' : 'ירידה ') + Math.round(Math.abs(slope)) + '%');
    set('#rideGrade', g ? 'דירוג ' + g + ' במפה' : '', 'bd' + (g >= 3 ? ' g' + g : ''));
  }
  const rideHTML = () => `<div id="ride" role="img" aria-label="הדרך בשני הקילומטרים הבאים: גובה, שיפוע ודירוג"><svg viewBox="0 0 320 62"></svg><div class="rideNums"><span id="rideAlt"></span><span id="rideSlope"></span><i id="rideGrade" class="bd"></i></div></div>`;
  const navPad = () => CAR ? carPad(true) : wide() ? { top: Math.min(120, Math.round(innerHeight * 0.3)), bottom: 30, left: 0, right: PW() + 28 } : { top: 230, bottom: 210, left: 0, right: 0 };
  // A file or a recording did not come from the roads, so the junctions on it are looked for when it is opened for a drive (31.12.2026): from the network kept on the phone, or from the internet
  async function jnFind(r) {
    if (!SNAP_OK || !r || r.wk || r.fk || r.jn || r.jnT || r.cat === 'trail' || !r.flat || r.flat.length < 2) return; r.jnT = 1;
    try {
      let a = 90, z = -90; for (const p of r.flat) { if (p[1] < a) a = p[1]; if (p[1] > z) z = p[1]; }
      const ok = await Promise.all(ROUTER.need(a, z, 0.002).map(graphBand)); if (ok.includes(false)) { r.jnT = 0; return; }
      const w = ROUTER.along(r.flat, r.gapSeg); r.fk = w.forks; r.jn = w.outs; r.turns = findTurns(r);
    } catch (e) { r.jnT = 0; }
  }
  function navOpen(r, at) {                          // what a drive needs on screen, demo or real
    jnFind(r);                          // what a drive needs on screen, demo or real
    r.turns = r.turns || findTurns(r);
    const d = document.createElement('div'); d.className = 'puck'; d.innerHTML = PUCK;
    puck = mark(d, at, 'הרכב', { rotationAlignment: 'map', pitchAlignment: 'viewport' });
    $('#navTop').hidden = false; $('#fabs').hidden = true; document.body.classList.add('driving'); setSpot(null); if (pmark) { pmark.remove(); pmark = null; }
    setSel(r.id);
  }
  function navShow(dist, text, rot, left, off) {      // the instruction bar: distance, words, arrow, and what is left
    if (CAR) carNav(dist, text, rot, left, off);
    $('#navDist').textContent = dist == null ? '' : dist >= 1000 ? (dist / 1000).toFixed(1) + ' ק"מ' : Math.max(10, Math.round(dist / 10) * 10) + " מ'";
    $('#navText').textContent = text;
    $('#navArrow svg').style.transform = rot == null ? 'none' : `rotate(${rot}deg)`;
    $('#navTop').classList.toggle('off', !!off);
    const nl = $('#navLeft'); if (nl && left != null) nl.textContent = fmtKm(left / 1000);
  }
  // Spoken prompts, by the phone's built-in Hebrew voice, in a real drive only. No Hebrew voice on the device: no speech at all.
  let heVoice = null;
  const pickVoice = () => { try { heVoice = (speechSynthesis.getVoices() || []).find(v => /^(he|iw)(-|_|$)/i.test(v.lang)) || null; } catch (e) { heVoice = null; } };
  try { if ('speechSynthesis' in window) { pickVoice(); speechSynthesis.addEventListener('voiceschanged', pickVoice); } } catch (e) { /* no speech here */ }
  const voiceOn = () => state.opts.voice !== false;
  // ---------- voices of the team: real recordings only, each approved by the one who speaks (voices.json: k = the moment or the place, w = who, f = file, t = the words, s = seconds)
  let VO = new Map(), voK = '';                      // played by the one sound element that the start of a drive unlocks (voiceEl): a phone lets no other speak by itself
  getJSON(BASE + 'voices.json').then(j => { if (j && Array.isArray(j.v)) VO = new Map(j.v.filter(x => x && x.k && /^[\w.-]+\.m4a$/.test(x.f || '')).map(x => [x.k, x])); });
  function voPlay(k, end) {
    const x = VO.get(k); if (!x) return null; try { if ('speechSynthesis' in window) speechSynthesis.cancel(); } catch (e) { /* no speech here */ }
    if (!voiceEl) voiceEl = new Audio(); voStop(); voK = k; voiceEl.src = BASE + 'voices/' + x.f; const done = () => { if (voiceEl.onended !== done) return; voiceEl.onended = null; voK = ''; if (end) end(); }; voiceEl.onended = done;
    setTimeout(() => { if (voK === k) done(); }, (x.s || 2) * 1000 + 2500);      // a call that came in, or a sound that never ended: what waits is not held for ever
    return voiceEl.play();
  }
  function voStop() { if (voK && voiceEl && !voiceEl.paused) { voiceEl.onended = null; voiceEl.pause(); } if (voK) { voK = ''; document.querySelectorAll('[data-act=vo]').forEach(b => voDraw(b)); } }
  const voDraw = b => { const x = VO.get(b.dataset.v), on = voK === b.dataset.v; if (x) b.innerHTML = `${on ? '■ לעצור' : '▶ ' + esc(x.w) + ' מדבר'} <small>${esc(x.h || '')} · ${Math.round(x.s)} שניות</small>`; };
  const voBtn = k => { const x = VO.get(k); return x ? `<button class="btn2 vo" data-act="vo" data-v="${esc(k)}">▶ ${esc(x.w)} מדבר <small>${esc(x.h || '')} · ${Math.round(x.s)} שניות</small></button><details class="votx"><summary>לקרוא במקום לשמוע</summary><p>${esc(x.t)}</p></details>` : ''; };
  // Driving words by a person (0.28): the distance and the direction are two short recordings, played one after the other. A name on a sign, and a turn that follows at once, are added by the phone's own voice.
  const DMARK = [50, 100, 200, 300, 500, 1000], voNav = () => state.opts.person !== false && !CAR && VO.has('n:d0');
  const turnKey = t => { const d = t.d, side = d > 0; return t.k === 'rb' ? (Math.abs(d) < 40 ? 'rs' : Math.abs(d) > 150 ? 'ru' : side ? 'rr' : 'rl') : t.k === 'ex' ? (t.f ? (side ? 'kr' : 'kl') : side ? 'er' : 'el') : !t.k && Math.abs(d) >= 110 ? (side ? 'tr2' : 'tl2') : side ? 'tr' : 'tl'; };
  const distKey = m => { if (m < 45) return 'd0'; const q = DMARK.find(x => Math.abs(m - x) <= x * .16); return q ? 'd' + q : ''; };      // only a distance that is true within a sixth; between the marks one waits for the next
  function voSeq(ks, end) {                          // several recordings as one sentence. A phone that refuses falls back to `end` with true
    if (!ks.length) return end && end(); const p = voPlay(ks[0], () => voSeq(ks.slice(1), end)); if (!p) return end && end(true); p.catch(() => { if (voK === ks[0]) { voK = ''; if (end) end(true); } });
  }
  // true: said, or nothing to say. false: a recording is chosen but the distance is between two marks, so ask again in a moment
  function sayTurn(n, nd, next, then, far) {
    const full = `${nd < 45 ? 'עכשיו' : 'בעוד ' + mSay(nd)}, ${turnText(next, true)}${then ? ', ומיד אחר כך ' + turnText(then, true) : ''}.${far && laneOf(next) ? ' ' + laneOf(next) + '.' : ''}`;
    if (!voNav() || !voiceOn() || !n.gps) { say(full); return true; }
    const dk = distKey(nd), ks = ['n:' + dk, 'n:' + turnKey(next)]; if (!dk) { if (far || nd / Math.max(1, state.spd || 0) > 4) return false; say(full); return true; }
    if (!ks.every(k => VO.has(k))) { say(full); return true; }
    const more = [far ? laneOf(next) : '', next.t ? 'לכיוון ' + next.t.split(',')[0] : next.r ? 'לכביש ' + next.r : '', then ? 'ומיד אחר כך ' + turnText(then, true) : ''].filter(Boolean).join(', ');
    voSeq(ks, no => { if (state.nav !== n) return; if (no) say(full); else if (more) say(more + '.'); }); return true;
  }
  function say(text, force, k) {
    if (k && k.startsWith('n:') && !voNav()) k = '';
    if (CAR) k = '';                                 // in the car the words come one after the other, in the car's own channel
    // a hard stretch: the phone's words with the distance come first, for a turn may cut what follows; the recording comes after them
    const after = k === 'grade' && VO.has(k) && heVoice ? () => { if (state.nav && state.nav.gps && !voK) voPlay(k).catch(() => { voK = ''; }); } : null; if (after) k = '';
    if (k && VO.has(k) && voiceOn() && (force || (state.nav && state.nav.gps))) { const a = state.nav, then = k === 'grade' || k === 'start' ? () => say(text.replace(/^דרך צלחה\. /, ''), force) : k === 'end' && a && !a.r.dest && a.r.cat !== 'trail' && VO.has('air') ? () => { voPlay('air').catch(() => {}); } : null; voPlay(k, then).catch(() => { if (voK !== k) return; voK = ''; say(text, force); }); return true; }   // the distance is always said by the phone, after the recording
    if (!heVoice || !voiceOn() || !(force || (state.nav && state.nav.gps))) return false; if (voK) voStop();
    try { const u = new SpeechSynthesisUtterance(text); u.voice = heVoice; u.lang = heVoice.lang; u.rate = 1.02; if (after) u.onend = after; speechSynthesis.cancel(); speechSynthesis.speak(u); return true; } catch (e) { return false; }
  }
  const mSay = m => m >= 950 ? (m / 1000).toFixed(1).replace('.0', '') + ' קילומטר' : Math.max(50, Math.round(m / 50) * 50) + ' מטר';
  // A stretch that the map grades 4 or 5 is announced once, a little before it.
  function gradeAhead(n) {
    const g = n.r.gr; if (!g || n.r.cat === 'trail') return;
    n.warned = n.warned || new Set();
    const x = g.runs.find(x => x[2] >= 4 && x[0] > n.s && x[0] - n.s < 300 && !n.warned.has(x[0])); if (!x) return;
    n.warned.add(x[0]);
    const len = x[1] - x[0], what = `דרך בדירוג ${x[2]} במפה${x[3] ? ', ' + x[3] : ''}`;
    toast(`בעוד ${fmtD((x[0] - n.s) / 1000)}: ${what}. ${fmtD(len / 1000)}.`, 7000);
    say(`בעוד ${mSay(x[0] - n.s)}, ${what}.`, false, 'grade');
  }
  // ---------- what lies along the way, while driving: shown a little before it, on the map all the time, and all of it in one list ----------
  const WAYK = { spring: 9, waterfall: 9, view: 8, camp: 7, well: 6, cave: 6, ruins: 5, fort: 6, hut: 5, picnic: 5, pass: 4, water: 4, fuel: 4, tomb: 3, peak: 3, memorial: 2 };
  const waySide = (r, pr, p) => { const a = r.flat[pr.i], b = r.flat[pr.i + 1] || a, x = angDiff(bearing(a, b), bearing(pr.q, p)); return pr.d < 35 ? 'על הדרך' : x > 0 ? 'מימין' : 'משמאל'; };
  async function wayLoad(n) {                        // once for each line that is driven; on the highway to the route nothing pops up
    if (n.wayR === n.r) return; const r = n.r; n.wayR = r; n.way = []; n.waySaid = new Set(); n.wayLast = null; n.wayF = []; wayDraw(n); if (n.main || r.cat === 'trail') return;
    await Promise.all([ensureIdx(), ensureDet(), ensureTerrain()].map(x => Promise.resolve(x).catch(() => 0))); if (!n.pre && (state.nav !== n || n.r !== r)) return;
    const out = [], [[bw, bs], [be, bn]] = r.bbox, m = 0.004, G5 = 0.005, cells = new Set(), total = r.cum[r.cum.length - 1];
    for (const q of r.flat) { const cx = Math.floor(q[0] / G5), cy = Math.floor(q[1] / G5); for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) cells.add((cx + dx) * 100000 + cy + dy); }
    const near = (x, y) => x > bw - m && x < be + m && y > bs - m && y < bn + m && cells.has(Math.floor(x / G5) * 100000 + Math.floor(y / G5));
    const add = (k, name, p, i) => { if (!WAYK[k] || i && (i.a === 'private' || i.a === 'no' || i.a === 'military')) return; const pr = project(r, p); if (pr.d > 250 || r.gapSeg[pr.i]) return;
      const old = out.find(o => o.p && (hav(o.p, p) < 60 && (o.k === k || !name || !o.n) || name && o.n === name && hav(o.p, p) < 400)); if (old) { if (!old.i && i) old.i = i; if (!old.n && name) old.n = name; return; }
      out.push({ t: 'poi', k, n: name, p, s: pr.s, d: pr.d, side: waySide(r, pr, p), i, w: WAYK[k] + (i && i.d ? 3 : 0) }); };
    if (IDX) for (const x of IDX.e) { const k = IDX.k[x[1]]; if (WAYK[k] && x[0] && /[א-ת]/.test(x[0]) && near(x[2], x[3])) add(k, x[0], [x[2], x[3]], detOf({ name: x[0], kind: k, p: [x[2], x[3]] })); }
    if (DET) for (const x of DET) if (x.i.c && x.i.d && near(x.x, x.y)) add(x.i.c, x.raw || '', [x.x, x.y], x.i);
    if (TER) {
      const step = 120, on = {}; let run = {};
      for (let s = 0; s < total; s += step) { const at = pointAt(r, s); if (r.gapSeg[at.i]) continue; const zs = zonesAt(at.p) || [];
        for (const k of ['mil', 'res']) { const z = zs.find(q => q.t === k); if (z) { run[k] = (run[k] || 0) + 1; if (run[k] === 3 && !on[k]) { on[k] = 1; out.push({ t: k, n: z.name || '', s: Math.max(0, s - 2 * step) }); } } else { run[k] = Math.min(0, run[k] || 0) - 1; if (run[k] < -4) on[k] = 0; } } }
      const seen = [], K = Math.cos(rad(r.flat[0][1])) * 111320, C = TER.CELL;
      for (let s = 0; s < total; s += 25) { const p = pointAt(r, s).p, cx = Math.floor(p[0] / C), cy = Math.floor(p[1] / C);
        for (let gx = cx - 1; gx <= cx + 1; gx++) for (let gy = cy - 1; gy <= cy + 1; gy++) { const l = TER.fords.get(gx * 65536 + gy); if (l) for (let q = 0; q < l.length; q += 2) { if (Math.hypot((l[q] - p[0]) * K, (l[q + 1] - p[1]) * 110574) < 25 && !seen.some(z => s - z < 150)) { seen.push(s); out.push({ t: 'ford', k: 'ford', p: [l[q], l[q + 1]], s }); } } } }
    }
    { const pr = r.prof.filter(q => q[1] != null); if (pr.length > 3) { let c = null; const end = () => { if (c && c.to - c.s >= 200) out.push({ t: c.g > 0 ? 'up' : 'dn', g: Math.round(Math.abs(c.g) * 100), len: c.to - c.s, s: c.s }); c = null; };      // steep stretches, by the route's own heights
      for (let s = 0; s + 200 < total; s += 100) { const a = eleAt(r, s / 1000), b = eleAt(r, s / 1000 + 0.2), g = a == null || b == null ? 0 : (b - a) / 200; if (Math.abs(g) >= 0.14 && Math.abs(g) < 0.6) { if (c && Math.sign(c.g) === Math.sign(g)) { c.to = s + 200; if (Math.abs(g) > Math.abs(c.g)) c.g = g; } else { end(); c = { s, to: s + 200, g }; } } else end(); } end(); } }
    if (r.gr) for (const x of r.gr.runs) if (x[2] >= 4) out.push({ t: 'grade', g: x[2], n: x[3] || '', len: x[1] - x[0], s: x[0] });
    n.way = out.sort((a, b) => a.s - b.s); n.wayF = out.filter(o => o.t === 'poi').map((o, i) => ({ type: 'Feature', properties: { kind: o.k, name: o.n || '', w: n.way.indexOf(o) }, geometry: { type: 'Point', coordinates: o.p } })); wayDraw(n); if (cur === stepsView) stepsView();
  }
  function wayDraw(n) { if (n && n.pre) return; const g = map.getSource('way'); if (g) g.setData(fc(n && n.wayF || [])); }
  const wayName = o => o.t === 'poi' ? (o.n ? dn(o.n, o.k) : KHE[o.k] || 'נקודה') : o.t === 'ford' ? 'מעבר מים' : o.t === 'mil' ? 'נכנסים לשטח צבאי, לפי המפה' : o.t === 'res' ? 'נכנסים לשמורה או לגן לאומי' + (o.n ? ': ' + o.n : '') : o.t === 'up' ? `עלייה תלולה, עד ${o.g}%` : o.t === 'dn' ? `ירידה תלולה, עד ${o.g}%` : o.t === 'grade' ? `דרך בדירוג ${o.g} במפה${o.n ? ', ' + o.n : ''}` : '';
  const wayNote = o => o.t === 'poi' ? (o.i && o.i.d) || '' : o.t === 'ford' ? 'אחרי גשם עוצרים, יורדים ובודקים את העומק והזרם. לא נכנסים למים זורמים חזק.' : o.t === 'mil' ? 'נכנסים רק אם תיאמתם מראש.' : o.t === 'res' ? 'נשארים על הדרך.' : o.t === 'up' ? `${fmtD(o.len / 1000)}. בוחרים הילוך לפני העלייה, ולא מחליפים באמצע.` : o.t === 'dn' ? `${fmtD(o.len / 1000)}. הילוך נמוך, והמנוע מאט.` : o.t === 'grade' ? fmtD(o.len / 1000) + '.' : '';
  const wayIcon = o => o.t === 'poi' || o.t === 'ford' ? kindIcon(o.k) : `<i class="ki w-${o.t}"><svg viewBox="0 0 24 24">${{ up: '<path d="M4 19L19 6M19 6h-7M19 6v7"/>', dn: '<path d="M4 5l15 13M19 18h-7M19 18v-7"/>', mil: '<path d="M12 4l9 15H3zM12 10v4M12 16.5v.5"/>', res: G.tree, grade: '<path d="M12 4l9 15H3zM12 10v4M12 16.5v.5"/>' }[o.t] || G.info}</svg></i>`;
  let tipT = 0;
  function tipHide(k) { clearTimeout(tipT); if (k !== 1) { pinOff(); pinP = null; } const e = $('#navCard'); if (e) { e.hidden = true; e.innerHTML = ''; } document.body.classList.remove('tip'); }
  function tipShow(icon, small, name, note, ms) { if ($('#navCard') && $('#navCard').className === 'pk' && !$('#navCard').hidden) return;   // a card over the map for a few seconds: a touch opens the whole text and keeps it
    const e = $('#navCard'); if (!e) return; clearTimeout(tipT); e.className = ''; e.hidden = false; e.style.setProperty('--ms', ms + 'ms');
    e.innerHTML = `<button class="tb" data-act="tipopen" aria-expanded="false">${icon}<span><small>${small}</small><b>${esc(name)}</b>${note ? `<em>${esc(note)}</em>` : ''}</span></button><button class="tx" data-act="tipx" aria-label="סגירה">${XI}</button><u></u>`;
    { const b = $('#navTop').getBoundingClientRect(); if (b.height) e.style.top = Math.round(b.bottom + 8) + 'px'; } document.body.classList.add('tip'); document.body.style.setProperty('--tiph', e.offsetHeight + 'px'); tipT = setTimeout(tipHide, ms);
  }
  // ---------- what there is to see on this way (0.50; Idan, 1.1.2027: on the way to a point he saw nothing of interest). Names on the map itself a few kilometres ahead, a short card before each of the better ones, all of them in one list, and one touch to share.
  const SEEK = { waterfall: 9, view: 8, spring: 7, fort: 7, cave: 6, ruins: 6, well: 5, picnic: 4, memorial: 3 }, SEE_M = 1500; let seeMk = [];
  const seeIcon = o => o.rs ? `<i class="ki seers"><svg viewBox="0 0 24 24">${G.hand || G.info}</svg></i>` : kindIcon(o.k === 'spot' ? 'point' : o.k);
  const seeKind = o => o.rs ? 'חילצנו כאן באזור' : o.k === 'her' ? 'מקום מהמקרא' : o.k === 'spot' ? 'מקום שצילמנו' : KHE[o.k] || 'מקום ליד הדרך';
  async function seeLoad(n) {
    if (CAR || n.seeR === n.r || n.pre) return; const r = n.seeR = n.r; n.see = []; seeDraw(null); if (n.main || state.opts.wayPts === false) return;
    await Promise.all([nsReady(), ensureRs(), ensureHer()].map(x => Promise.resolve(x).catch(() => 0))); if (state.nav !== n || n.r !== r) return;
    const [[bw, bs], [be, bn]] = r.bbox, out = [], box = (p, m) => p[0] > bw - m && p[0] < be + m && p[1] > bs - m && p[1] < bn + m, shut = p => (zonesAt(p) || []).some(z => z.t === 'mil' || z.t === 'A' || z.t === 'B'), end = r.cum[r.cum.length - 1];
    const add = (name, k, p, note, w, max, x) => { if (!name || !okP(p) || !box(p, 0.045) || shut(p)) return; const q = project(r, p); if (q.d > max || r.gapSeg[q.i] || r.dest && end - q.s < 60) return; if (out.some(o => hav(o.p, p) < 200 || o.name === name && hav(o.p, p) < 1500)) return; const side = waySide(r, q, p); out.push(Object.assign({ name: String(name).slice(0, 60), k, p, note: String(note || '').slice(0, 220), w, s: q.s, d: q.d, side: side === 'על הדרך' ? '' : side }, x)); };
    for (const x of SP || []) add(x.n, 'spot', x.p, x.t, 12, SEE_M); for (const x of HER && state.opts.her !== false ? HER.list : []) if (herShown(x) && x.c > 0 && x.t !== 'r') add(x.h, 'her', x.p, x.r, 9, 4000, { her: x.id });
    for (const x of RS ? RS.s : []) if (okP(x.p)) add('חילוץ: ' + x.t, 'rs', x.p, `${x.a}. ${x.x}`, 8, 4000, { rs: 1 });
    if (IDX) for (const x of IDX.e) { const k = IDX.k[x[1]]; if (!SEEK[k] || !x[0] || !/[א-ת]/.test(x[0]) || NSPLAIN.test(x[0].trim()) || k === 'memorial' && /\d/.test(x[0]) || !box([x[2], x[3]], 0.02)) continue; const d = detOf({ name: x[0], kind: k, p: [x[2], x[3]] }); if (d && /^(private|no|military)$/.test(d.a || '')) continue; add(dn(x[0], k), k, [x[2], x[3]], d && d.d || '', SEEK[k] + (d && d.d ? 2 : 0), k === 'memorial' || k === 'picnic' ? 500 : SEE_M); }
    const keep = []; for (const o of out.sort((a, b) => b.w - a.w || a.d - b.d)) if (keep.filter(q => Math.abs(q.s - o.s) < 1000).length < 2) keep.push(o);      // two in a kilometre are enough for someone who drives
    n.see = keep.sort((a, b) => a.s - b.s); seeDraw(n); seeBtn(n);
  }
  const seeNext = n => (n.see || []).filter(o => o.s > n.s - 150);
  function seeDraw(n) {
    const L = n ? seeNext(n).filter(o => o.s - n.s < 7000).slice(0, 7) : []; seeMk = seeMk.filter(m => L.includes(m.o) || (m.m.remove(), false));
    for (const o of L) { if (seeMk.some(m => m.o === o)) continue; const d = document.createElement('button'); d.className = 'seemk' + (o.rs ? ' rs' : ''); d.innerHTML = `<i></i><b>${esc(o.name.replace(/^חילוץ: /, ''))}</b>`; d.onclick = e => { e.stopPropagation(); seeCard(o); }; const m = mark(d, o.p, seeKind(o) + ': ' + o.name, { anchor: 'top', offset: [0, -7] }); d.setAttribute('role', 'button'); seeMk.push({ o, m }); }
  }
  function seeBtn(n) { const b = $('#seeN'); if (!b) return; const k = seeNext(n).length; b.textContent = k ? `מה בדרך · ${k}` : 'מה בדרך'; }
  function seeCard(o, ms) { const n = state.nav, m = n ? o.s - n.s : 0, go = n && n.gps && !n.main && !o.rs && n.r.cat !== 'trail'; pinP = { p: o.p, name: o.name, k: o.k, note: o.note }; pinCard(`<small>${seeKind(o)} · ${m > 40 ? 'בעוד ' + fmtD(m / 1000) : 'ממש לידכם'}${o.side ? ', ' + o.side : ''}${o.d > 150 && !o.rs ? ', ' + fmtD(o.d / 1000) + ' מהדרך' : ''}</small><b>${esc(o.name)}</b>${o.note ? `<em>${esc(o.note)}</em>` : ''}<div class="pkb">${go ? '<button class="y" data-act="pingo">לנסוע לשם</button>' : ''}<button data-act="nslater">לפעם הבאה</button></div>`, ms || 14000); }
  function seeAhead(n) {                             // one card at a time, never just before a turn; and at a stop, once in a drive, one thing that can be done with one touch
    const now = Date.now(); if (CAR || !n.gps || now - (n.seeT || 0) < 2000) return; n.seeT = now; seeLoad(n); if (!n.see) return; seeDraw(n); seeBtn(n); if (n.main || state.opts.wayPts === false || state.strip || cur !== navBar || !$('#toast').hidden || !$('#navCard').hidden) return;
    const v = state.spd || 0; if (v > 0.8) n.still = 0; else n.still = n.still || now; if (n.still && now - n.still > 5000 && now - n.t0 > 60000 && !n.hint && !LS.obj('masei.hints')[hintNow()]) { n.hint = 1; return hintShow(); }
    if (now - n.t0 < 15000 || now - (n.seeAt || n.nsAt || 0) < 75000 || now - (n.nsAt || 0) < 60000) return; const turn = n.r.turns.find(t => t.s > n.s + 4); if (turn && turn.s - n.s < Math.max(150, turnNear() * 1.5)) return;
    const o = seeNext(n).filter(q => !q.said && (q.d <= SEE_M || q.rs) && !(n.ns || []).some(z => z.said && hav(z.p, q.p) < 200) && q.s - n.s > Math.max(80, v * 6) && q.s - n.s < Math.max(700, v * 45)).sort((a, b) => b.w - a.w)[0]; if (!o) return;
    o.said = 1; n.seeAt = now; seeCard(o, 11000); if (!o.her) sayAfter(`בעוד ${mSay(o.s - n.s)}${o.side ? ' ' + o.side : ''}, ${o.rs ? 'באזור הזה חילצנו' : (KHE[o.k] && !o.name.includes(KHE[o.k]) ? KHE[o.k] + ', ' : '') + o.name}.`, 2);      // a place from the Bible has a voice of its own, when it is beside the car
  }
  const HINTS = [['eta', 'מחכים לכם?', 'שולחים מתי תגיעו, בנגיעה אחת.', 'etashare', 'לשלוח'], ['rep', 'ראיתם משהו בדרך?', 'בור, שער או בוץ. מי שאחריכם יראה את זה.', 'report', 'דיווח'], ['near', 'מי עוד נוסע כאן?', 'רואים נהגים קרובים, רק אם שניכם הסכמתם.', 'near', 'לראות']], hintNow = () => (HINTS.find(h => !LS.obj('masei.hints')[h[0]] && (h[0] === 'eta' || SRV)) || [''])[0];
  function hintShow() { const h = HINTS.find(x => x[0] === hintNow()); if (!h) return; const o = LS.obj('masei.hints'); o[h[0]] = Date.now(); LS.set('masei.hints', o); pinCard(`<small>בזמן שעומדים</small><b>${h[1]}</b><em>${h[2]}</em><div class="pkb"><button class="y" data-act="${h[3]}">${h[4]}</button></div>`, 12000); }
  function seeView() {
    const n = state.nav; if (!n) return home(); cur = seeView; const L = seeNext(n);
    view.innerHTML = `${backTo()}<h2>מה בדרך</h2><p class="sub">${L.length ? 'לפי הסדר שבו תעברו לידם. נוגעים, והמקום נפתח במפה.' : n.see ? 'לא מצאנו מקום עם שם ליד הדרך הזאת.' : 'מחפש…'}</p><ul class="list">${L.slice(0, 30).map(o => `<li><button class="row" data-act="seeon" data-v="${n.see.indexOf(o)}">${seeIcon(o)}<span><b>${esc(o.name)}</b><small>${seeKind(o)} · ${o.s - n.s > 40 ? 'בעוד ' + fmtD((o.s - n.s) / 1000) : 'לידכם'}${o.side ? ', ' + o.side : ''}</small></span><span class="chev">‹</span></button></li>`).join('')}</ul><ul class="list">${know2('steps', 'כל הפניות והדרך', 'גם דלק, מעברי מים וקטעים קשים')}</ul>`; snap('half'); view.scrollTop = 0;
  }
  function seeOn(i) { const n = state.nav, o = n && (n.see || [])[+i]; if (!o) return; navBar(); n.free = true; n.freeT = Date.now(); navFabs(); map.flyTo({ center: o.p, zoom: 14.5, pitch: 0, duration: 900 }); seeCard(o, 20000); }
  const etaText = n => { const m = etaMin(n), to = n.r.dest ? 'ל' + (n.r.dest.q || n.r.dest.name || n.r.name).replace(/^ל(?=[א-ת]{3})/, 'ל') : 'במסלול ' + n.r.name; return `אני בדרך${n.r.dest ? ' ' + to : ' ' + to}. ${n.off > 300 ? '' : `לפי מסעי, הגעה בערך ב-${HM(new Date(Date.now() + m * 60000))}. `}נשארו ${fmtKm(Math.max(0, (n.r.cum[n.r.cum.length - 1] - n.s) / 1000))} ק"מ.\n\nמסעי · ניווט השטח של עמותת ידיעת דרך ישראל\n${APP_URL}`; };
  function etaShare() { const n = (state.nav && state.nav.gps) ? state.nav : null; tipHide(); if (!n) return; srvCount('share'); sendText('אני בדרך', etaText(n)); }
  function joinView() {                              // everything that connects this drive to other people, in one place
    const n = state.nav; if (!n) return home(); cur = joinView; const r = selRoute(), live = SRV && r && !r.temp && !r.dest && !REST.on, row = (a, t, x) => know2(a, t, x);
    view.innerHTML = `${backTo()}<h2>שיתוף וחיבור</h2><p class="sub">בעצירה, או מי שיושב ליד הנהג.</p><ul class="list">${row('etashare', 'מתי אני מגיע', 'הודעה עם שעת ההגעה והמרחק שנשאר')}${row('here', 'איפה אני עכשיו', 'נ"צ וקישור, לשליחה')}${live ? row('live', liveOn() ? 'הבית רואה איפה אתם' : 'שיראו איפה אני על המפה', 'עד סוף הנסיעה, ורק מי שקיבל את הקישור') : ''}${SRV ? row('near', 'מי עוד נוסע לידי', 'רק מי שהסכים, ואפשר להגיד שלום') + row('grp', 'נסיעה עם חברים', 'כל הרכבים רואים זה את זה על המפה') + row('rescues', 'קריאות חילוץ עכשיו', 'אולי אתם קרובים ויכולים לעזור') : ''}${SRV && !misAlone() ? row('duel', 'למי שלא נוהג: משחק ומשימות', 'צילום מקומות שעוד אין להם תמונה') : ''}</ul>`; snap('half'); view.scrollTop = 0;
  }
  const REVIEW = 'https://search.google.com/local/writereview?placeid=ChIJlXEZO_8x0GARupD8ZWX1MfQ', reviewRow = () => FRAMED || CAR ? '' : `<li><a class="row" href="${REVIEW}" target="_blank" rel="noopener"><span><b>לכתוב על העמותה בגוגל</b><small>מכל מי שהכיר אותנו. כמה מילים עוזרות לאנשים תקועים למצוא אותנו</small></span><span class="chev">‹</span></a></li>`;
  const wayWhen = (n, o) => { const d = o.s - n.s; return (d > 40 ? `בעוד ${fmtD(d / 1000)}` : d > -60 ? 'כאן' : `לפני ${fmtD(-d / 1000)}`) + (o.side ? `, ${o.side}` : '') + (o.t === 'poi' && o.n ? ` · ${KHE[o.k] || ''}` : ''); };
  function wayShow(n, o, ms) { tipShow(wayIcon(o), wayWhen(n, o), wayName(o), wayNote(o), ms || 10000); }
  function wayAhead(n) {                             // one thing at a time: what matters for the driving first, then what is worth a look
    const now = Date.now(); if (now - (n.wayT || 0) < 900) return; n.wayT = now; smartNote(n); nsAhead(n); seeAhead(n);
    if (!n.way || !n.way.length || state.opts.wayPts === false || !$('#toast').hidden || !$('#navCard').hidden) return;
    const v = n.gps ? state.spd || 0 : 9, reach = Math.max(300, Math.min(700, v * 30)), c = n.way.filter(o => o.t !== 'grade' && !n.waySaid.has(o) && o.s - n.s > (o.t === 'poi' ? 25 : -60) && o.s - n.s < (o.t === 'poi' ? reach : 350)); if (!c.length) return;
    const hot = c.find(o => o.t !== 'poi'), poi = c.filter(o => o.t === 'poi').sort((a, b) => b.w - a.w)[0], o = hot || poi;
    if (hot) { const L = n.wayLast = n.wayLast || {}, l = L[o.t]; L[o.t] = o.s; if (l != null && o.s - l < 1200 && o.s >= l) { n.waySaid.add(o); return; } }      // five fords in one wadi are said once
    if (!hot) { if (n.wayAt && now - n.wayAt < (n.gps ? 20000 : 6000)) return; const turn = n.r.turns.find(t => t.s > n.s + 4); if (n.gps && turn && turn.s - n.s < Math.max(100, turnNear() * 1.3)) return; n.wayAt = now; }
    n.waySaid.add(o); wayShow(n, o); if (n.gps && Math.abs(o.s - n.s) > 20) sayAfter(`בעוד ${mSay(o.s - n.s)}${o.side && o.side !== 'על הדרך' ? ' ' + o.side : ''}, ${o.t === 'poi' && o.n && KHE[o.k] && !wayName(o).includes(KHE[o.k]) ? KHE[o.k] + ', ' : ''}${wayName(o)}.`);
  }
  // Remarks that depend on the drive itself: once each.
  function smartNote(n) {
    const now = Date.now(); if (!n.gps || now - (n.smT || 0) < 30000 || now - n.t0 < 60000 || !$('#toast').hidden || !$('#navCard').hidden || n.off > 300) return; n.smT = now; const S = n.sm = n.sm || new Set(), inf = t => `<i class="ki"><svg viewBox="0 0 24 24">${t}</svg></i>`;
    const end = now + etaMin(n) * 60000, set = +GEO.sunTimes(new Date(), state.pos[1], state.pos[0]).set, fri = new Date().getDay() === 5 ? restFirst(now) : 0;
    if (fri && !S.has('fri') && now < fri && end > fri) { S.add('fri'); S.add('sun'); tipShow(inf(G.info), 'לפי הקצב עכשיו', `הסיום ב-${HM(new Date(end))}, אחרי הדלקת נרות`, `הדלקת נרות היום מ-${HM(new Date(fri))}. בודקים אם לקצר.`, 14000); return sayAfter('לפי הקצב, הסיום אחרי הדלקת נרות.'); }
    if (!n.main && !n.r.dest && !S.has('sun') && now < set && end > set - 15 * 60000) { S.add('sun'); tipShow(inf(G.info), 'לפי הקצב עכשיו', `הסיום ב-${HM(new Date(end))}, והשקיעה ב-${HM(new Date(set))}`, 'מתכננים עכשיו איפה מקצרים, או מכינים פנסים.', 14000); return sayAfter('לפי הקצב, הסיום אחרי השקיעה.'); }
    if (!S.has('bat') && navigator.getBattery) navigator.getBattery().then(b => { if (state.nav === n && !S.has('bat') && !b.charging && b.level <= 0.2) { S.add('bat'); tipShow(inf(G.info), 'הטלפון', `הסוללה ב-${Math.round(b.level * 100)}%`, 'מחברים למטען. בלי טלפון אין מפה, ואין איך לבקש עזרה.', 12000); } }).catch(() => {});
  }
  // The whole way ahead, step by step: opened by a touch on the instruction.
  let stepK = 'all';
  function stepsView() {
    const n = state.nav; if (!n) return home(); cur = stepsView; const r = n.r, total = r.cum[r.cum.length - 1], L = [];
    if (stepK !== 'see') for (const t of r.turns) L.push({ s: t.s, a: turnRot(t), h: turnText(t) });
    for (const o of n.way || []) L.push({ s: o.s, o });
    for (const q of stopsOf(r)) L.push({ s: q.s, ico: `<i class="ki em">${STOP[q.x.st][0]}</i>`, h: esc(q.x.name || STOP[q.x.st][1]), sub: 'עצירה שתכננתם' });
    for (const q of n.reps || []) L.push({ s: q.s, ico: `<i class="ki">${repImg(q.x.kind)}</i>`, h: REP[q.x.kind][2], sub: 'דיווח, ' + repAgo(q.x.t) });
    const A = L.filter(x => x.s > n.s + 3).sort((a, b) => a.s - b.s), cut = A.slice(0, 60);
    view.innerHTML = `<button class="back" data-act="navbar">› חזרה לנסיעה</button><h2>${n.main ? 'הצעדים עד המסלול' : 'הצעדים הבאים'}</h2><p class="sub"><b id="stLeft">${fmtKm((total - n.s) / 1000)}</b> ק"מ ${n.main ? 'עד תחילת המסלול' : 'עד הסוף'}. נוגעים בצעד, ורואים אותו על המפה.</p>
      ${n.main || !(n.way || []).length ? '' : `<div class="seg" role="radiogroup" aria-label="מה מציגים">${[['all', 'הכול'], ['see', 'בלי הפניות']].map(k => `<button role="radio" aria-checked="${stepK === k[0]}" class="${stepK === k[0] ? 'on' : ''}" data-act="stepk" data-k="${k[0]}">${k[1]}</button>`).join('')}</div>`}
      <ol class="list steplist">${cut.map(x => `<li><button class="row" data-act="stepgo" data-s="${Math.round(x.s)}"><span class="km" data-sd="${Math.round(x.s)}">${fmtD((x.s - n.s) / 1000)}</span>${x.o ? wayIcon(x.o) : x.ico || `<i class="ki turn"><svg viewBox="0 0 24 24" style="transform:rotate(${Math.round(x.a)}deg)"><path d="M12 3l7 9h-4.5v9h-5v-9H5z"/></svg></i>`}<span><b>${x.o ? esc(wayName(x.o)) : x.h}</b>${x.o ? `<small>${x.o.side ? x.o.side + (wayNote(x.o) ? ' · ' : '') : ''}${esc(wayNote(x.o))}</small>` : x.sub ? `<small>${x.sub}</small>` : ''}</span></button></li>`).join('')}
      <li><button class="row" data-act="stepgo" data-s="${Math.round(total)}"><span class="km" data-sd="${Math.round(total)}">${fmtD((total - n.s) / 1000)}</span><i class="ki"><svg viewBox="0 0 24 24">${G.check}</svg></i><span><b>${n.main ? 'תחילת המסלול' : 'סוף המסלול'}</b>${A.length > 60 ? `<small>ובדרך עוד ${A.length - 60} צעדים</small>` : ''}</span></button></li></ol>
      ${n.main ? `<p class="note">אחר כך מתחיל המסלול: ${esc(n.main.name)}, ${fmtKm(n.main.km)} ק"מ.</p>` : ''}<p class="note">פניות, שיפועים ונקודות לפי המפה והקובץ. השטח קובע.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function stepsTick(n) {                            // the distances run down while the list is open; what is behind fades
    const a = $('#stLeft'); if (a) a.textContent = fmtKm((n.r.cum[n.r.cum.length - 1] - n.s) / 1000);
    view.querySelectorAll('[data-sd]').forEach(e => { const d = +e.dataset.sd - n.s; e.textContent = d > 0 ? fmtD(d / 1000) : 'עברנו'; const li = e.closest('li'); if (li) li.classList.toggle('past', d <= 0); });
  }
  // "The story of the way": how navigators prepare a drive. Each leg from one clear point to the next, with its length and its bearing, before one sets out.
  const DIR8 = ['צפון', 'צפון-מזרח', 'מזרח', 'דרום-מזרח', 'דרום', 'דרום-מערב', 'מערב', 'צפון-מערב'];
  async function sipurView() {
    const r = selRoute(); if (!r) return home(); const me = cur = () => sipurView(), head = '<button class="back" data-act="route">› חזרה למסלול</button><h2>סיפור הדרך</h2>', big = r.cum[r.cum.length - 1];
    view.innerHTML = head + '<p class="sub">מכין…</p>'; snap(wide() ? 'half' : 'full');
    const n = { r, pre: 1 }; await Promise.all([wayLoad(n), jnFind(r)]); if (cur !== me) return; const turns = r.turns || findTurns(r), P = [{ s: 0, t: 'יוצאים' }];
    for (const t of turns) if (t.s - P[P.length - 1].s > 250 && big - t.s > 250) P.push({ s: t.s, t: turnText(t) }); P.push({ s: big, t: 'סוף המסלול' });
    const seen = new Set(), way = (n.way || []).filter(o => { const k = wayName(o); return !seen.has(k) && seen.add(k); }).map(o => ({ s: o.s, o })), rows = [], km = x => fmtKm(x / 1000); let txt = 'סיפור הדרך: ' + r.name + '\n' + fmtKm(r.km) + ' ק"מ\n';
    P.forEach((a, i) => {
      const z = P[i + 1], b = z ? Math.round(bearing(pointAt(r, a.s).p, pointAt(r, z.s).p)) % 360 : 0, by = z ? way.filter(w => w.s >= a.s && w.s < z.s) : [], leg = z ? `${fmtD((z.s - a.s) / 1000)}, אזימוט ${b}° (${DIR8[Math.round(b / 45) % 8]})` : '';
      rows.push(`<li><button class="row" data-act="sipgo" data-s="${Math.round(a.s)}"><span class="km">${km(a.s)}</span><span><b>${a.t}</b>${z ? `<small>ואז ${leg}</small>` : ''}${by.length ? `<small>בדרך: ${by.map(w => esc(wayName(w.o)) + ' (' + km(w.s) + ')').join(' · ')}</small>` : ''}</span></button></li>`);
      txt += `\n${km(a.s)} ק"מ: ${a.t}${z ? '. ואז ' + leg : ''}${by.length ? '. בדרך: ' + by.map(w => wayName(w.o) + ' (' + km(w.s) + ')').join(', ') : ''}`;
    });
    state.sipTxt = txt + '\n\nלפי המפה והקובץ. השטח קובע. מסעי, עמותת ידיעת דרך ישראל';
    view.innerHTML = head + `<p class="sub">כך נווטים מתכוננים: המסלול בקטעים, מנקודה ברורה אחת לבאה. המספר בצד הוא הק"מ מההתחלה, כמו במד האוץ אחרי איפוס.</p><ol class="list steplist">${rows.join('')}</ol>
      <button class="btn2" data-act="sipcopy">העתקת הטקסט, להדפסה או לשליחה</button>
      <h3>ששת הכללים</h3><ul class="facts">${NAVR.map(x => `<li>${x}</li>`).join('')}</ul>
      <p class="note">האזימוט הוא בקו ישר, מתחילת הקטע עד סופו, מול הצפון שעל המפה. במצפן יש הבדל של כמה מעלות. הכללים לפי מדריכי הניווט של ${ext('https://www.4x4.co.il/article/3026', 'אתר השטח הישראלי')}, במילים שלנו. השטח קובע.</p>`;
    view.scrollTop = 0;
  }
  const NAVR = ['<b>מתחילים מנקודה בטוחה.</b> לפני שיוצאים מוודאים שאתם באמת בתחילת המסלול. שם קל לטעות: הכבישים והבנייה משתנים מהר מהמפה.', '<b>קטע אחרי קטע.</b> כל סוף קטע הוא יעד. לא ממשיכים לבא לפני שמצאתם אותו.', '<b>לא מתאים? עוצרים מיד.</b> כשהשטח לא נראה כמו הסיפור, בודקים למה. עוד קילומטר לא יסדר את זה.', '<b>חוזרים על העקבות</b> עד המקום האחרון שהייתם בטוחים בו.', '<b>סוטים מהמסלול בצורה מסודרת.</b> דרך חסומה? עוצרים, מתכננים קטע חדש, ורק אז נוסעים.', '<b>לא סומכים על דבר אחד.</b> טלפון, מפה, סימון על הסלע ומי שיושב ליד הנהג.'];
  const turnText = (next, voice) => !next ? 'עד סוף המסלול' : next.k === 'rb' ? (Math.abs(next.d) < 40 ? 'בכיכר ממשיכים ישר' : Math.abs(next.d) > 150 ? 'בכיכר פרסה' : next.d > 0 ? 'בכיכר ימינה' : 'בכיכר שמאלה') : next.k ? `${next.k === 'tn' ? 'פנייה' : next.f ? 'בהתפצלות' : 'יציאה'} ${next.d > 0 ? 'ימינה' : 'שמאלה'}${next.t ? (voice ? ', לכיוון ' + next.t.split(',')[0] : ': ' + next.t) : next.r ? (voice ? ', לכביש ' : ': כביש ') + next.r : ''}${next.t && next.r && !voice ? ' (' + next.r + ')' : ''}` : next.fk && Math.abs(next.d) > 150 ? 'פרסה' : (Math.abs(next.d) >= 110 ? 'פנייה חדה ' : 'פנייה ') + (next.d > 0 ? 'ימינה' : 'שמאלה');
  const turnRot = t => t.k === 'rb' && Math.abs(t.d) < 40 ? 0 : Math.max(-135, Math.min(135, t.d));
  const laneOf = t => t && t.k === 'ex' && !t.f ? (t.d > 0 ? 'נתיב ימני' : 'נתיב שמאלי') : '';      // the side to be on before an exit. How many lanes there are, the map knows only for a few roads
  const RBX = ['', 'הראשונה', 'השנייה', 'השלישית', 'הרביעית', 'החמישית', 'השישית'], turnShow = (t, dist) => turnText(t) + (t && t.k === 'rb' && t.x ? ' · ביציאה ' + RBX[t.x] : '') + (laneOf(t) && dist < 2500 ? ' · ' + laneOf(t) : '');
  const turnNear = () => Math.max(90, Math.min(300, (state.spd || 0) * 9)), turnFar = () => Math.min(1500, (state.spd || 0) * 32);      // nine seconds before a turn, and half a minute before it on a fast road
  // ---------- the tour of a route (0.22): not a vehicle that crawls along a line, but what there is on the way. Our photos where they were taken, our stories, the verse of a place, the hard stretch, and Dor.
  let PH = null, phP = null, TQ = null;
  const ensurePh = () => phP || (phP = getJSON(BASE + 'photos.json').then(j => { PH = j && Array.isArray(j.p) ? j.p.filter(x => x && /^[a-z]+$/.test(x.i) && okP(x.p)) : null; if (PH && Array.isArray(j.end)) PH.end = j.end; if (!PH) phP = null; return PH; }));
  function tourStops(r) {
    if (!r || r.cat === 'trail' || r.flat.length < 2) return []; const total = r.cum[r.cum.length - 1], A = [], at = (p, m) => { const q = project(r, p, null); return q.d <= m ? q : null; };
    for (const x of PH || []) { const q = at(x.p, 1800); if (q) A.push({ s: q.s, w: 5, img: [{ i: x.i, y: x.y, c: x.t + ' · צולם ' + (q.d < 400 ? 'כאן' : fmtD(q.d / 1000) + ' מהדרך') + ', ' + x.d, v: x.v }], h: '', t: '' }); }
    for (const x of ST ? ST.s : []) { const q = at(x.p, 2200); if (q) A.push({ s: q.s, w: 4, img: [], h: x.n, t: x.t, go: ['data-stgo', x.id] }); }
    for (const x of HER ? HER.list : []) { if (!x.w || !herShown(x)) continue; const q = at(x.p, x.t === 'r' ? 8000 : 2500); if (q) A.push({ s: q.s, w: 3, img: [], h: x.n, t: x.w, v: x }); }
    const hard = r.gr && r.gr.runs.filter(x => x[2] >= 4).sort((a, b) => (b[2] - a[2]) || (b[1] - b[0]) - (a[1] - a[0]))[0]; if (hard) A.push({ s: hard[0], w: 3.5, img: [], h: 'הקטע הקשה: דירוג ' + hard[2], t: `${fmtD((hard[1] - hard[0]) / 1000)}${hard[3] ? ', ' + hard[3] : ''}. הדירוג לפי המפה הפתוחה.`, k: 'grade' });
    A.sort((a, b) => a.s - b.s); const M = [];
    for (const x of A) { const l = M[M.length - 1]; if (l && x.s - l.s < 1300 && !(l.h && x.h) && l.img.length + x.img.length <= 3) { l.img.push(...x.img); if (x.h) Object.assign(l, { h: x.h, t: x.t, v: x.v, k: x.k, go: x.go }); l.w = Math.max(l.w, x.w) + 1; } else M.push(Object.assign({}, x, { img: x.img.slice() })); }
    return M.sort((a, b) => b.w - a.w).slice(0, 7).sort((a, b) => a.s - b.s).filter(x => x.s < total + 1);
  }
  function tourBtn(r) {
    if (FRAMED && !PH) return ''; const L = tourStops(r), im = L.find(x => x.img.some(g => g.i !== 'sunset')) || L.find(x => x.img.length); if (L.length < 2) return '';
    return `<button class="tourb" data-act="tour">${im ? `<img src="${BASE}photos/${im.img[0].i}.webp" alt="" style="object-position:50% ${im.img[0].y}%">` : ''}<span><b>סיור במסלול</b><small>${im ? 'צילומים שלנו, סיפורים ומה מחכה בדרך' : 'סיפורים, פסוקים ומה מחכה בדרך'} · ${L.length} עצירות</small></span><i aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></i></button>`;
  }
  const tourFill = r => Promise.all([ensurePh(), ensureSt(), ensureHer()]).then(() => { const b = $('#tourBox'); if (b && state.sel === r.id) b.innerHTML = tourBtn(r); });
  function tourGo(r) {
    if (!r || state.nav || state.rec || state.plan || TQ) return; const L = tourStops(r); if (!L.length) return startNav(r); did('demo'); const total = r.cum[r.cum.length - 1];
    const d = document.createElement('div'); d.className = 'puck'; d.innerHTML = PUCK; const el = document.createElement('section'); el.id = 'tour'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'סיור במסלול ' + r.name);
    TQ = state.tour = { r, L, i: -1, s: 0, tot: total, brg: 0, still: matchMedia('(prefers-reduced-motion: reduce)').matches, el, m: mark(d, r.flat[0], 'הרכב', { rotationAlignment: 'map', pitchAlignment: 'viewport' }), pause: false };
    document.body.append(el); document.body.classList.add('touring'); backTrap(); setSpot(null); map.fitBounds(r.bbox, { padding: { top: 90, bottom: Math.round(innerHeight * 0.42), left: 40, right: 40 }, duration: 900, bearing: 0, pitch: 0 });
    for (const x of L) for (const q of x.img) { const i = new Image(); i.src = `${BASE}photos/${q.i}.webp`; }
    tourCard({ h: r.name.split(':')[0], t: `${fmtKm(r.km)} ק"מ${r.asc != null ? `, עלייה של ${Math.round(r.asc).toLocaleString('he-IL')} מ'` : ''}. עוצרים ב-${L.length} מקומות.`, img: [], k: 'start' }, 5200);
  }
  const tourBar = () => `<div class="tbar"><div class="tseg" aria-hidden="true">${TQ.L.map((x, i) => `<i class="${i <= TQ.i ? 'on' : ''}"></i>`).join('')}</div><button data-act="tourpause" aria-label="${TQ.pause ? 'להמשיך' : 'לעצור רגע'}">${TQ.pause ? '<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>' : '<svg viewBox="0 0 24 24"><path d="M7 5h3.500v14H7zM13.500 5H17v14h-3.500z"/></svg>'}</button><button data-act="tourx" aria-label="לסגור את הסיור">${XI}</button></div><a class="tattr" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© משתתפי OpenStreetMap</a>`;
  const pv = v => Array.isArray(v) && v.length === 2 ? `<p class="tv">${esc(v[0])} <small>${esc(v[1])}</small></p>` : '';      // a verse that goes with the picture, and one for the end of the road
  function tourCard(x, ms, last) {
    const q = TQ; if (!q) return; clearTimeout(q.to); q.card = [x, ms, last]; q.fly = null;
    q.el.innerHTML = tourBar() + `<div class="tcard${x.img.length ? ' ph' : ''}">${x.img.length ? `<figure>${x.img.map((g, i) => `<img src="${BASE}photos/${g.i}.webp" alt="${esc(g.c)}" style="object-position:50% ${g.y}%;--n:${i};--c:${x.img.length}" class="${q.still ? '' : 'mv'}">`).join('')}<figcaption>${esc(x.img[0].c)}</figcaption></figure>` : ''}
      <div class="tw">${x.h ? `<h2>${esc(x.h)}</h2>` : ''}${x.t ? `<p>${esc(x.t)}</p>` : ''}${x.v ? `<p class="tv">${herVerse(x.v)} <small>${esc(x.v.r)}</small></p>` : pv(last ? PH && PH.end : x.img[0] && x.img[0].v)}${last ? `<div class="two"><button class="cta" data-act="tourgo">יוצאים לדרך</button><button class="btn2" data-act="touragain">שוב</button></div><button class="lnk" data-act="tourdemo">לראות איך נראה הניווט עצמו</button>` : `<button class="btn2" data-act="tournext">${q.i + 1 < q.L.length ? 'הלאה' : 'לסיום'}</button>`}</div></div>`;
    if (x.img.length > 1 && !q.still) { let i = 0; clearInterval(q.im); q.im = setInterval(() => { const F = q.el.querySelectorAll('figure img'); if (F.length < 2 || q.pause) return; i = (i + 1) % F.length; F.forEach((f, k) => f.classList.toggle('off', k !== i)); q.el.querySelector('figcaption').textContent = x.img[i].c; const tv = q.el.querySelector('.tv'); if (tv && !x.v && x.img[i].v) tv.outerHTML = pv(x.img[i].v); }, 4400); q.el.querySelectorAll('figure img').forEach((f, k) => f.classList.toggle('off', k > 0)); } else clearInterval(q.im);
    let end = Date.now() + ms; if (x.k && !q.pause && voiceOn() && VO.has(x.k)) { end = Math.max(end, Date.now() + VO.get(x.k).s * 1000 + 700); const p = voPlay(x.k); if (p && p.catch) p.catch(() => { voK = ''; }); }
    if (!last) { const w = () => { if (TQ !== q || q.card[0] !== x) return; if (q.pause) { q.to = setTimeout(w, 400); return; } if (Date.now() < end) { q.to = setTimeout(w, 200); return; } tourNext(); }; q.to = setTimeout(w, 200); }
  }
  function tourNext() {
    const q = TQ; if (!q) return; clearTimeout(q.to); voStop(); q.i++; const x = q.L[q.i], r = q.r;
    if (!x) { map.fitBounds(r.bbox, { padding: { top: 90, bottom: Math.round(innerHeight * 0.42), left: 40, right: 40 }, duration: q.still ? 0 : 1600, bearing: 0, pitch: 0 }); return tourCard({ h: 'זה המסלול', t: `${fmtKm(r.km)} ק"מ. המסלול לא נבדק, והנסיעה באחריות הנהג.`, img: [], k: 'end' }, 0, true); }
    const from = q.s, to = x.s, dist = Math.abs(to - from), ms = q.still ? 0 : 1800 + Math.min(3200, dist / 7), z1 = 14.2, zc = dist > 25000 ? 10.6 : dist > 10000 ? 11.6 : dist > 3000 ? 12.8 : 14.2, z0 = q.i ? z1 : map.getZoom();
    q.el.innerHTML = tourBar() + `<p class="tleg" role="status">${dist > 300 ? `עוד ${fmtD(dist / 1000)}${x.h ? ' · ' + esc(x.h) : ''}` : ''}</p>`; q.fly = true; const t0 = performance.now(); let held = 0, last = t0;
    const show = () => { q.s = to; q.fly = null; const p = pointAt(r, to).p; q.m.setLngLat(p); tourCard(x, Math.max(5200, Math.min(10500, 3600 + (x.t.length + (x.v ? x.v.x.length * 0.7 : x.img.length ? 55 * x.img.length : 0)) * 42 + (x.img.length > 1 ? 3000 : 0)))); };
    const padB = { top: 60, right: 0, left: 0, bottom: Math.round(innerHeight * 0.52) };
    if (!ms) { map.jumpTo({ center: pointAt(r, to).p, zoom: z1, pitch: 0, bearing: 0, padding: padB }); return show(); }
    const step = now => {
      if (TQ !== q || !q.fly) return; if (q.pause) held += now - last; last = now; const k = Math.min(1, (now - t0 - held) / ms), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2, s = from + (to - from) * e, at = pointAt(r, s), ah = pointAt(r, Math.min(q.tot, s + Math.max(60, dist * 0.03))).p;
      if (hav(at.p, ah) > 5) q.brg += angDiff(q.brg, bearing(at.p, ah)) * 0.07; q.m.setLngLat(at.p); q.m.setRotation(q.brg); const z = (z0 + (z1 - z0) * e) + (zc - Math.max(zc, Math.min(z0, z1))) * Math.sin(Math.PI * k);
      map.jumpTo({ center: at.p, zoom: z, bearing: q.brg, pitch: 50 * Math.min(1, q.i ? 1 : k * 1.5), padding: padB }); if (k < 1) requestAnimationFrame(step); else show();
    }; requestAnimationFrame(step);
  }
  function tourEnd(then) {
    const q = TQ; if (!q) return; clearTimeout(q.to); clearInterval(q.im); voStop(); q.m.remove(); q.el.remove(); TQ = state.tour = null; document.body.classList.remove('touring'); map.setPadding({ top: 0, right: 0, bottom: 0, left: 0 }); if (then) return then(q.r);
    openRoute(q.r.id, true); map.fitBounds(q.r.bbox, { padding: pad(), duration: q.still ? 0 : 700, maxZoom: 14, bearing: 0, pitch: 0 });
  }
  document.addEventListener('visibilitychange', () => { if (TQ && document.visibilityState !== 'visible') { TQ.pause = true; voStop(); tourTog(); } });
  function tourTog() { const q = TQ; if (!q) return; const b = q.el.querySelector('.tbar'); if (b) b.outerHTML = tourBar(); }
  document.addEventListener('click', e => {
    const t = TQ && e.target.closest && e.target.closest('#tour [data-act]'); if (!t) return; e.stopPropagation(); const a = t.dataset.act;
    if (a === 'tourx') tourEnd(); else if (a === 'tournext') { TQ.pause = false; tourNext(); } else if (a === 'tourpause') { TQ.pause = !TQ.pause; if (TQ.pause) voStop(); tourTog(); } else if (a === 'touragain') { const r = TQ.r; tourEnd(() => tourGo(r)); } else if (a === 'tourdemo') tourEnd(r => { setSel(r.id); startNav(r); }); else if (a === 'tourgo') { voicePrime(); tourEnd(r => { openRoute(r.id, true); FRAMED ? toast(NO_GPS) : startGpsNav(r); }); }
  }, true);
  document.addEventListener('keydown', e => { if (TQ && e.key === 'Escape') { e.stopPropagation(); tourEnd(); } }, true);
  function startNav(r, s0) {                         // the demo: a clock drives along the line (s0: where along it the demo begins)
    did('demo');
    const at = s0 > 0 ? pointAt(r, s0) : { p: r.flat[0], i: 0 };
    navOpen(r, at.p);
    state.nav = { r, s: s0 > 0 ? s0 : 0, t: performance.now(), brg: bearing(r.flat[at.i], r.flat[at.i + 1]), still: matchMedia('(prefers-reduced-motion: reduce)').matches, last: 0 };
    toast('דרך צלחה.', 2600);
    navBar();
    requestAnimationFrame(tick);
  }
  // The nearest point of the route to p: metres off the line, metres along it, and the segment. It looks near the last known place first, so a route that comes back on itself does not jump.
  function project(r, p, near) {
    const kx = Math.cos(rad(p[1])) * 111320, ky = 110540, n = r.flat.length - 1; let best = { d: Infinity, i: 0, s: 0, q: r.flat[0] };
    const scan = (from, to) => {
      for (let i = Math.max(0, from); i < Math.min(n, to); i++) {
        const a = r.flat[i], b = r.flat[i + 1], ax = (a[0] - p[0]) * kx, ay = (a[1] - p[1]) * ky, dx = (b[0] - a[0]) * kx, dy = (b[1] - a[1]) * ky, L = dx * dx + dy * dy;
        const t = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0, x = ax + t * dx, y = ay + t * dy, d = x * x + y * y;
        if (d < best.d) best = { d, i, s: r.cum[i] + t * (r.cum[i + 1] - r.cum[i]), q: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t] };
      }
    };
    if (near != null) { scan(near - 40, near + 300); if (best.d < 80 * 80) { best.d = Math.sqrt(best.d); return best; } best = { d: Infinity, i: 0, s: 0, q: r.flat[0] }; }
    scan(0, n); best.d = Math.sqrt(best.d); return best;
  }
  // ---------- setting out from somewhere else: first the way to where the route begins, then the route. Two lines, two colours, two stages. ----------
  const legHrs = m => { const h = m / 60; return m < 60 ? `כ-${Math.max(1, Math.round(m))} דקות` : `כ-${durHM(h)} שעות`; };
  async function legView(r, join) {
    const me = {}, from = [+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)], pr = project(r, state.pos, null), d0 = hav(from, r.flat[0]), mid = pr.s > 1000 && r.cum[r.cum.length - 1] - pr.s > 1000 && pr.d < d0 * 0.6;
    const at = join && mid ? pr.q : r.flat[0], left = r.cum[r.cum.length - 1] - (join && mid ? pr.s : 0), where = join && mid ? `ק"מ ${fmtKm(pr.s / 1000)} של המסלול` : 'תחילת המסלול'; let L = null, why = '';
    const draw = () => {
      const sp = L && L.split, road = sp ? (sp.dirt < 60 ? 'הכול בכביש' : sp.road < 60 ? 'הכול בדרכי עפר' : `${fmtKm(sp.road / 1000)} ק"מ בכביש, ${fmtKm(sp.dirt / 1000)} בעפר`) : '';
      view.innerHTML = `<button class="back" data-act="route">› חזרה למסלול</button><h2>קודם מגיעים, ואז המסלול</h2><p class="sub">אתם במרחק ${fmtD(hav(from, at) / 1000)} מ${where === 'תחילת המסלול' ? 'תחילת המסלול' : where}, בקו אווירי.</p>
        <ol class="legs"><li class="to"><b>עד ${where}</b><small>${L ? `${fmtKm(L.km)} ק"מ · ${legHrs(L.eta / 60)} · ${road}` : why || 'מחשב את הדרך…'}</small></li><li class="rt"><b>${esc(r.name)}</b>${r.fuel && r.fuel.s ? `<small>דלק לפני המסלול: ${esc(fuelName(r.fuel.s))}, ${fmtD(r.fuel.s[1])} מההתחלה בקו אווירי</small>` : ''}<small>${fmtKm(left / 1000)} ק"מ · ${legHrs((r.eta ? r.eta * left / r.cum[r.cum.length - 1] : r.movH ? r.movH * 3600 * left / r.cum[r.cum.length - 1] : left / (15 / 3.6)) / 60)} בתנועה</small></li></ol>
        ${L ? '<button class="cta" data-act="leggo">מתחילים בדרך אל המסלול</button>' : ''}<a class="${L || !why ? 'btn2' : 'cta'}" target="_blank" rel="noopener" href="${esc(wazeTo(at, ''))}">עד ההתחלה ב-Waze</a><p class="sub" style="margin:6px 2px 10px">בכביש Waze מכיר פקקים וחסימות. כשמגיעים חוזרים לכאן, ולוחצים שוב "יוצאים לדרך".</p>
        ${mid ? `<button class="btn2" data-act="legjoin" data-j="${join ? '' : 1}">${join ? 'להגיע לתחילת המסלול' : `להצטרף בנקודה הקרובה: ק"מ ${fmtKm(pr.s / 1000)} של המסלול`}</button>` : ''}<button class="btn2 quiet" data-act="legskip">רק להציג את המסלול, בלי דרך אליו</button>`;
      snap('half'); view.scrollTop = 0;
    };
    cur = legView; state.dep = me; me.r = r; draw();
    try { const got = SNAP_OK ? await wayTo(from, [at[0], at[1]], { name: (join ? 'ההצטרפות ל' : 'תחילת המסלול: ') + r.name, p: [at[0], at[1]], q: '' }) : null; L = got && got[0]; } catch (e) { L = null; }
    if (state.dep !== me || cur !== legView || state.nav) return;
    if (L) { me.L = L; study(L); setLeg(L); } else why = 'הדרך לא חושבה: אין קליטה, או שאין במפה דרך רצופה לשם.';
    draw(); const b = [r.bbox[0].slice(), r.bbox[1].slice()]; for (const p of L ? L.flat : [from]) { b[0][0] = Math.min(b[0][0], p[0]); b[0][1] = Math.min(b[0][1], p[1]); b[1][0] = Math.max(b[1][0], p[0]); b[1][1] = Math.max(b[1][1], p[1]); }
    me.b = b; map.fitBounds(b, { padding: pad(), duration: 900, bearing: 0, pitch: 0, maxZoom: 14 });
  }
  function legStage(n) {                             // the first stage is behind: the same drive goes on along the route itself
    const r = n.main, pr = project(r, state.pos, null); setLeg(null); if (n.back === 'join') qz(n, 'bk'); if (n.back) { const first = n.first, wasPt = n.back === 'pt'; navSwap(n, r); Object.assign(n, { main: null, back: null, first: first === r ? null : first }); buzz([60, 40, 60]); if (wasPt) { say('הגעתם לנקודה שסימנתם.'); toast('הגעתם לנקודה. מכאן ממשיכים במסלול.', 4200); } else { say('חזרתם למסלול.', false, 'back'); toast('חזרתם למסלול.', 2600); } navBar(); return void navFix(); } state.dep = null;
    Object.assign(n, { r, main: null, two: true, s: pr.s, s0: pr.s, sMax: pr.s, i: pr.i, off: pr.d, t0: Date.now(), said: null, warned: null, reps: null, repSaid: null, wasOff: false, offN: 0, doneT: 0, keepT: 0, mv: null, exitSaid: false });
    doneDraw(null); buzz([60, 40, 60]); say('הגעתם. מכאן מתחיל המסלול: ' + r.name + ', ' + mSay(r.cum[r.cum.length - 1] - pr.s) + '.'); toast('הגעתם. מכאן מתחיל המסלול, בקו הזהוב.', 5200); navBar(); navFix();
  }
  function startGpsNav(r, skip) {                    // the real thing: the device's position drives
    if (!r) return; const L = skip && skip.flat ? skip : null;
    startWatch(() => {
      if (r.cat && !loopOf(r) && hav(state.pos, r.flat[r.flat.length - 1]) < 300 && hav(state.pos, r.flat[0]) > 1000) { r = catShow(r.it, !r.rev, r.from, true); setTimeout(() => toast('אתם בצד השני של הדרך, ולכן הכיוון הותאם.', 4200), 3400); }
      const far = project(r, state.pos, null); if (!skip && far.d > 300 && !r.dest && r.cat !== 'trail') { if (state.sel !== r.id) setSel(r.id); return void legView(r); }
      navOpen(r, state.pos); if (L) { L.turns = findTurns(L); setLeg(L); } const main = L ? r : null; if (L) r = L;
      const pr = project(r, state.pos, null);
      state.nav = { r, main, gps: true, s: pr.s, s0: pr.s, sMax: pr.s, t0: Date.now(), i: pr.i, off: pr.d, free: false, z: 15.5, q: RQ0(), lost: setInterval(() => { if (state.nav && state.nav.gps && Date.now() - state.fixT > 12000) navShow(null, 'אין קליטת GPS כרגע', null, null, true); }, 4000) };
      awake(true);
      toast(pr.d > 500 ? `דרך צלחה. המסלול רחוק מכאן ${fmtD(pr.d / 1000)}.` : who().includes('g') ? 'דרך צלחה לכל השיירה.' : who().includes('k') ? 'דרך צלחה, לכל המשפחה.' : 'דרך צלחה.', 3200); state.strip = null; if (pr.d > 800 && !r.dest && r.cat !== 'trail') stripSet({ t: 'far', d: hav(state.pos, r.flat[0]), p: r.flat[0] }, 40000);
      say('דרך צלחה. ' + mSay(r.cum[r.cum.length - 1] - pr.s) + (main ? ' עד תחילת המסלול.' : ' עד סוף המסלול.'), false, 'start');
      navBar(); navFix(); srvCount('drive'); gStart(main || r); gTick(true);
    });
  }
  // How the guidance did in this drive: numbers, and on the phone only, where each thing happened (0.34)
  const RQ0 = () => ({ off: 0, re: 0, wild: 0, gap: 0, told: 0, miss: 0, bk: 0, ev: [] });
  function qz(n, k, ev) { const q = n.q = n.q || RQ0(); if (k) q[k]++; if (ev && state.pos && q.ev.length < 40) q.ev.push([ev, +state.pos[0].toFixed(5), +state.pos[1].toFixed(5)]); }
  // Time on the move: counted by stretches of 15 metres, so that a slow climb counts in full and a stop of more than about a minute does not.
  function moveAdd(n) {
    if (state.acc > 60) return; const now = state.fixT;
    if (!n.mv) { n.mv = { p: state.pos, t: now, ms: 0 }; return; }
    const d = hav(n.mv.p, state.pos); if (d < 15) return;
    const dt = now - n.mv.t; n.mv.ms += d / dt * 1000 >= 0.2 ? dt : Math.min(dt, d * 1000); n.mv.p = state.pos; n.mv.t = now;
  }
  // Where the vehicle really went in this drive: for "back the same way", and to keep as a route of one's own.
  function trailAdd(n) { if (state.acc > 60) return; if (state.resTr) { n.trAll = state.resTr.concat(n.trAll || []); n.past = (n.past || 0) + lenOf([state.resTr]); n.t0 = state.resT0 || n.t0; state.resTr = null; } const t = n.tr = n.tr || [], l = t[t.length - 1]; if (l && hav(l, state.pos) < 12) return; t.push([+state.pos[0].toFixed(6), +state.pos[1].toFixed(6), state.alt == null ? null : Math.round(state.alt)]); if (t.length > 8000) n.tr = thin(t, 4000); }
  // A drive that was cut off (the phone closed the browser, the battery died) can go on from where it stopped.
  function navKeep(n) {
    if (Date.now() - (n.keepT || 0) < 20000) return; n.keepT = Date.now(); const q = n.main || n.r, whole = !!(q.temp || q.cat);
    LS.set('masei.navdraft', { t: Date.now(), t0: n.t0, tr: (state.resTr || []).concat(n.trAll || [], n.tr || []).length > 5 ? trkThin((state.resTr || []).concat(n.trAll || [], n.tr || [])) : undefined, rid: q.id, name: String(q.name).slice(0, 80), dst: q.dest || undefined, pts: whole ? thin(q.flat, 2000).map(p => [+p[0].toFixed(5), +p[1].toFixed(5)]) : undefined });
  }
  const navLeft = () => { const d = LS.get('masei.navdraft', null); if (!d || typeof d !== 'object' || typeof d.name !== 'string' || !(Date.now() - d.t < 4 * 36e5) || d.t > Date.now() + 6e4) return null; return state.routes.some(q => q.id === d.rid) || (Array.isArray(d.pts) && d.pts.length > 1 && d.pts.every(okP)) ? d : null; };
  function navResume() {
    const d = navLeft(); if (!d) return home(); let q = state.routes.find(x => x.id === d.rid);
    if (!q) { q = makeRoute('rs' + Date.now().toString(36), d.name, d.pts.map(p => [+p[0], +p[1], null])); q.temp = true; q.planned = true; q.mineKind = 'plan'; q.planKind = 2; if (d.dst && okP(d.dst.p) && typeof d.dst.name === 'string') q.dest = { name: d.dst.name.slice(0, 80), p: [+d.dst.p[0], +d.dst.p[1]], q: typeof d.dst.q === 'string' ? d.dst.q.slice(0, 120) : '' }; dropTemp(); addMine(q, d.pts, false); }
    if (Array.isArray(d.tr) && d.tr.length > 1 && d.tr.every(okP)) { state.resTr = d.tr; state.resT0 = +d.t0 || 0; }
    startGpsNav(q);
  }
  // The same line the other way: heights, climbs and all.
  function flipRoute(q, id, name) {
    const pts = q.flat.slice().reverse().map(p => [p[0], p[1], null]), o = makeRoute(id, name, pts), K = q.prof.length ? q.prof[q.prof.length - 1][0] : 0;
    o.turned = true; o.temp = true; dropTemp(); addMine(o, pts, false); if (q.prof.some(p => p[1] != null)) { o.prof = q.prof.slice().reverse().map(p => [+(K - p[0]).toFixed(2), p[1]]); o.asc = q.desc; o.desc = q.asc; o.emin = q.emin; o.emax = q.emax; } for (const k of ['fords', 'gates', 'zones', 'movH', 'eta']) if (o[k] == null && q[k] != null) o[k] = q[k]; return o;
  }
  function goBack(btn) {                             // back the way we came: the safest way out of a place nobody knows
    const n = state.nav, rec = state.rec, t = n ? n.tr || [] : rec ? rec.pts : []; let len = 0; for (let i = 1; i < t.length; i++) len += hav(t[i - 1], t[i]);
    if (len < 200) return toast('עוד לא נסעתם מספיק כדי לחזור באותה דרך.', 3600);
    if (n && !btn.dataset.sure) { btn.dataset.sure = 1; btn.textContent = 'לוחצים שוב כדי לחזור'; setTimeout(() => { if (btn.isConnected) { delete btn.dataset.sure; btn.textContent = 'חזרה באותה דרך'; } }, 4000); return; }
    const pts = t.slice().reverse().map(p => [p[0], p[1], p[2] == null ? null : p[2]]), q = makeRoute('bk' + Date.now().toString(36), 'חזרה באותה דרך', pts); q.turned = true; q.temp = true; state.routes = state.routes.filter(x => !x.temp); addMine(q, pts, false);
    if (!n) return startGpsNav(q);
    q.turns = findTurns(q); const pr = project(q, state.pos, null); const first = n.first || n.main || n.r; n.main = null; n.back = null; n.two = false; setLeg(null); Object.assign(n, { r: q, s: pr.s, s0: pr.s, sMax: pr.s, i: pr.i, off: pr.d, said: null, warned: null, reps: null, repSaid: null, wasOff: false, offN: 0, doneT: 0, keepT: 0, mv: null, past: (n.past || 0) + Math.max(0, Math.max(n.sMax || 0, n.s || 0) - n.s0), pastMs: (n.pastMs || 0) + (n.mv ? n.mv.ms : 0), first, trAll: (n.trAll || []).concat(t), tr: [] }); doneDraw(null); setSel(q.id); navBar(); navFix(); say('חוזרים באותה דרך.', false, 'n:same'); toast('חוזרים באותה דרך, לפי מה שנסעתם.', 3600);
  }
  // Where am I: the numbers to read out on the phone, and one tap to send them.
  const hereTxt = () => { const p = state.pos, [E, N] = GEO.toITM(p[0], p[1]).map(Math.round); return `המיקום שלי, ${HM(new Date(state.fixT || Date.now()))}\nנ"צ ${E}/${N} (רשת ישראל החדשה)\nhttps://maps.google.com/?q=${p[1].toFixed(5)},${p[0].toFixed(5)}${state.acc ? `\nדיוק: כ-${Math.max(5, Math.round(state.acc / 5) * 5)} מטר` : ''}`; };
  function hereView() {
    cur = hereView; const p = state.pos, ok = freshPos(600000);
    if (!ok) { view.innerHTML = backTo() + '<h2>איפה אני</h2><p class="sub" role="status">מחפש את המיקום…</p>'; snap('half'); return startWatch(() => { if (cur === hereView && freshPos(600000)) hereView(); }, true); }
    const [E, N] = GEO.toITM(p[0], p[1]).map(Math.round), old = Date.now() - (state.fixT || 0) > 60000;
    view.innerHTML = backTo() + `<h2>איפה אני</h2><div class="grid"><small>נקודת ציון · רשת ישראל החדשה</small><div class="num" dir="ltr">${E} / ${N}</div><small dir="ltr">${p[1].toFixed(5)}, ${p[0].toFixed(5)}</small></div>
      <p class="sub">${old ? `המיקום מ-${HM(new Date(state.fixT))}. ` : ''}${state.acc ? `דיוק: כ-${Math.max(5, Math.round(state.acc / 5) * 5)} מטר. ` : ''}${state.alt != null ? `גובה: ${Math.round(state.alt)} מ'.` : ''}</p>
      <button class="cta" data-act="heresend">שליחת המיקום שלי</button><div class="two" style="margin-top:8px"><button class="btn2" data-act="herecopy">העתקה</button><button class="btn2 danger" data-act="rescue">חילוץ</button></div>
      <p class="note">את הנ"צ אפשר להקריא בטלפון גם למשטרה (100) ולמד"א (101). הוא מוצג גם בלי קליטה.</p>`;
    snap('half'); if (!state.nav && !state.rec) map.easeTo({ center: p, zoom: Math.max(map.getZoom(), 13), duration: 600, padding: pad() });
  }
  // The message for home. It leaves now, unless the driver says otherwise: never at an hour that nobody chose. Every hour is said with its day
  let TH = null;
  const thMin = r => { const P = stopPlan(r); return Math.max(5, (P.day - 1) * 1440 + P.end - P.dep); };
  const thLocal = d => { const o = new Date(+d - d.getTimezoneOffset() * 6e4); return o.toISOString().slice(0, 16); };
  const thDay = d => { const a = new Date(), k = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()), n = Math.round((k(d) - k(a)) / 864e5), t = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); return (n === 0 ? 'היום' : n === 1 ? 'מחר' : ['ביום ראשון', 'ביום שני', 'ביום שלישי', 'ביום רביעי', 'ביום חמישי', 'ביום שישי', 'בשבת'][d.getDay()] + ` ${d.getDate()}.${d.getMonth() + 1}`) + ' ב-' + t; };
  const thRound = (d, m) => new Date(Math.ceil(+d / (m * 6e4)) * m * 6e4);
  function thText(q) {
    const link = q.dest && okP(q.dest.p) && !q.turned ? `${APP_URL}#p=${q.dest.p[1].toFixed(5)},${q.dest.p[0].toFixed(5)}${q.dest.name ? '&n=' + linkName(q.dest.name) : ''}` : ((routeLinkText(q) || '').match(/https:\S+/) || [''])[0];
    return `${q.dest && !q.turned ? 'בדרך אל ' + q.dest.name : 'יוצאים למסלול: ' + q.name}, ${fmtKm(q.km)} ק"מ.\nיוצאים ${thDay(TH.dep)}. חוזרים עד ${thDay(TH.back)}.\n\nאם לא שמעתם ממני עד אז, מתקשרים אליי. אין תשובה? משטרה 100, ומעבירים להם את ההודעה הזאת.${link ? '\n\nהמקום על המפה:\n' + link : ''}`;
  }
  function tellHome() {
    const q = selRoute(); if (!q) return; const own = depAll()[q.id], now = thRound(new Date(), 5); let dep = now;
    if (typeof own === 'string' && !(q.cat || q.temp)) { const [h, m] = depOf(q).split(':').map(Number); dep = new Date(now); dep.setHours(h, m, 0, 0); if (dep < Date.now() - 6e5) dep.setDate(dep.getDate() + 1); }      // an hour that he chose himself in the schedule; gone by today, it is tomorrow's
    const len = thMin(q); TH = { rid: q.id, dep, back: null }; TH.back = thRound(new Date(+dep + (len + (len <= 60 ? 60 : 120)) * 6e4), 15); homeMsgView();
  }
  // An hour of return that he chose himself stays as he chose it, also when the hour of leaving is changed after it (0.39): it used to move along, and another hour was sent
  function thSet(k, d) { const move = k === 'dep' ? d - TH.dep : 0; if (Math.abs(d - TH[k]) < 6e4) return; TH[k] = d; if (k === 'back') TH.own = 1; else if (!TH.own) TH.back = new Date(+TH.back + move); }
  function thRead() { if (!TH) return; for (const [i, k] of [['thBack', 'back'], ['thDep', 'dep']]) { const e = document.getElementById(i), d = e && new Date(e.value); if (d && !isNaN(d)) thSet(k, d); } }      // what stands on the screen is what is sent, even if the phone has not told of the change yet
  function homeMsgView() {
    const q = selRoute(); if (!q || !TH || TH.rid !== q.id) return home(); cur = homeMsgView; const y = view.scrollTop;
    view.innerHTML = `<button class="back" data-act="route">› חזרה למסלול</button><h2>להודיע בבית</h2><p class="sub">מישהו יודע לאן נסעתם, ומתי להתחיל לחפש. בודקים את השעות, ושולחים.</p>
      <label class="lbl" for="thDep">מתי יוצאים</label><input class="field" id="thDep" type="datetime-local" value="${thLocal(TH.dep)}">
      <label class="lbl" for="thBack">עד מתי תודיעו שחזרתם</label><input class="field" id="thBack" type="datetime-local" value="${thLocal(TH.back)}">
      <p class="sub">הנסיעה עצמה: כ-${(m => m < 60 ? m + ' דקות' : Math.floor(m / 60) + ':' + String(m % 60).padStart(2, '0') + ' שעות')(Math.round(thMin(q)))}, הערכה. נשארים בשטח או חוזרים מאוחר? משנים כאן.</p>
      ${TH.back <= TH.dep ? '<p class="note warnbox"><b>השעה שתודיעו מוקדמת משעת היציאה.</b></p>' : ''}<h3>ההודעה</h3><pre class="msg" id="thMsg">${esc(thText(q))}</pre><button class="cta" data-act="thsend"${TH.back <= TH.dep ? ' disabled' : ''}>לבחור למי לשלוח</button>${pushAsk('back')}`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = y;
  }
  function renameView() {
    const q = selRoute(); if (!q || !q.mine) return; cur = renameView;
    view.innerHTML = `<button class="back" data-act="route">› חזרה למסלול</button><h2>שינוי השם</h2><label class="lbl" for="rnIn">שם המסלול</label><input class="field" id="rnIn" maxlength="60" value="${esc(q.name)}"><button class="cta" data-act="rensave">שמירה</button>`; snap('half');
  }
  function navFix() {                                // a new position came in during a real drive
    const n = state.nav; if (!n || !n.gps || !state.pos) return;
    const r = n.r, total = r.cum[r.cum.length - 1], pr = project(r, state.pos, n.i), gap = !!r.gapSeg[pr.i];
    n.i = pr.i; n.s = pr.s; n.off = pr.d; moveAdd(n); trailAdd(n); navKeep(n); liveTick();
    if (state.hdg != null) n.hd = state.hdg; { const l = n.fxT; n.fxT = Date.now(); if (l && n.fxT - l > 15000 && n.fxP && hav(n.fxP, state.pos) > 150) qz(n, 'gap', 'gap'); if (n.wild && n.fxP) n.q.wild += Math.min(300, hav(n.fxP, state.pos)); n.fxP = state.pos; }
    const off = !gap && pr.d > (n.wasOff ? 40 : Math.max(OFF_M, Math.min(110, (state.acc || 0) * 1.5))), segB = bearing(r.flat[pr.i], r.flat[Math.min(pr.i + 1, r.flat.length - 1)]);
    const brg = state.hdg != null ? state.hdg : off || gap ? map.getBearing() : segB;
    puck.setLngLat(state.pos); puck.setRotation(brg);
    if (n.free && !n.freeT) n.freeT = Date.now(); if (n.free && (state.spd || 0) > 3 && Date.now() - n.freeT > 20000 && $('#navCard').hidden && !cam && (cur === navBar || sheet.classList.contains('peek'))) { n.free = false; setSpot(null); const b = $('#navCtr'); if (b) b.hidden = true; } if (!n.free) n.freeT = 0;
    if (!n.free) map.easeTo({ center: state.pos, bearing: brg, pitch: 55, zoom: navZ(n), duration: 900, easing: t => t, padding: navPad() });
    const rel = to => Math.max(-180, Math.min(180, angDiff(brg, bearing(state.pos, to))));
    if (off) roadNow(n); else { n.wild = null; n.noN = 0; n.noway = 0; }
    if (off && r.dest && n.wild) wildShow(n, total);
    else if (off && r.dest) { const bad = (n.reF || 0) > 1, up = bad ? steepLine(state.pos, pr.q) : null; navShow(bad ? pr.d : null, bad ? (up ? 'אין במפה דרך מכאן, ויש שיפוע חד בדרך' : 'אין במפה דרך מכאן. החץ: רק הכיוון') : 'מחשב מסלול מחדש…', bad && !up ? rel(pr.q) : null, total - n.s, true); }
    else if (off) offShow(n, pr, rel, total);
    else if (gap) navShow(hav(state.pos, r.flat[pr.i + 1]), 'חסר קטע במסלול. החץ: לנקודה הבאה', rel(r.flat[pr.i + 1]), total - n.s, false);
    else { const next = r.turns.find(t => t.s > n.s + 4); navShow(next ? next.s - n.s : total - n.s, turnShow(next, next ? next.s - n.s : 0), next ? turnRot(next) : null, total - n.s, false);
      const nd = next ? next.s - n.s : 0; if (next && nd < turnNear() && n.said !== next.s) { const then = r.turns.find(t => t.s > next.s && t.s - next.s < 180); if (sayTurn(n, nd, next, then, false)) { n.said = n.saidF = next.s; n.q.told++; } }
      else if (next && (state.spd || 0) > 11 && nd < turnFar() && nd > turnNear() * 1.6 && n.saidF !== next.s) { if (sayTurn(n, nd, next, null, true)) n.saidF = next.s; } }
    turnMark(off || gap ? null : n, r.turns.find(t => t.s > n.s + 4)); if (!off) { gradeAhead(n); ptAhead(n); }
    const spl = r.split;
    if (r.dest && spl && spl.dirt > 1500 && spl.exitAt != null && !n.exitSaid && !off && n.s >= spl.exitAt - 15 && total - spl.exitAt > 1000) {      // the last dirt road is behind: from here it is asphalt to the end
      n.exitSaid = true; say('הגעתם לכביש. מכאן אפשר להמשיך ב-Waze.'); const w = $('#navWaze'); if (w) w.hidden = false;
    }
    paceStep(n, !off && !gap); rideDraw(n); etaDraw(n); doneDraw(n); if (!off) wayAhead(n); mkLive(n); if (cur === stepsView) stepsTick(n);
    if (off && (r.dest || n.main)) reroute(n); else if (off) joinOffer(n); else { n.offN = 0; n.noBack = false; if (state.strip && state.strip.t === 'wild') stripSet(null); if (!n.main) { if (n.offer && n.offer.kind === 'join') { n.offer = null; setLeg(null); if (state.strip && state.strip.t === 'join') stripSet(null); } bypass(n); } }
    if (off !== !!n.wasOff) {                          // said when it helps: on the way to a place the new way speaks for itself, and nothing is said again and again (0.34)
      n.wasOff = off; const now = Date.now(); if (off && state.strip && state.strip.t === 'byp' && !n.main) { n.offer = null; stripSet(null); } if (off) { const t = r.turns.filter(t => t.s < n.s + 40 && n.s - t.s < 180 && Math.abs(t.d) > 25).pop(); qz(n, 'off', t ? '' : 'off'); if (t) qz(n, 'miss', 'miss'); }
      if (off ? !r.dest && !n.main && now - (n.offSay || 0) > 180000 : n.offTold) { buzz(off ? [70, 50, 70] : 30); say(off ? 'ירדתם מהמסלול.' : 'חזרתם למסלול.', false, off ? 'off' : 'back'); if (off) n.offSay = now; n.offTold = off; }
    }
    const sp = $('#navSpd'); if (sp) sp.textContent = state.spd != null && state.spd >= 0 ? Math.round(state.spd * 3.6) : '–';
    if (n.main && n.back === 'join' && n.sMax - n.s0 > 30 && project(n.main, state.pos, null).d < 22) return void legStage(n);
    if (n.main) { if (total - n.s < 40 && pr.d < 80 || hav(state.pos, r.dest.p) < 50 || n.back !== 'pt' && (() => { const m = project(n.main, state.pos, null); return m.d < 30 && hav(state.pos, r.dest.p) < 400; })()) legStage(n); return; }
    if (!off && !gap && total - n.s < 30) { buzz(90); say('הגעתם לסוף המסלול.', false, 'end'); stopNav(true); }
  }
  // While driving there are two lines and not one: what is behind is thin and grey-blue, what is ahead is bright and lies over it. So a road that is driven there and back shows the way back.
  function navLayers(n) {
    const m = !n || !n.gps ? 0 : n.main ? 2 : 1, set = (l, on) => { const v = on ? 'visible' : 'none'; if (map.getLayer(l) && (map.getLayoutProperty(l, 'visibility') || 'visible') !== v) map.setLayoutProperty(l, 'visibility', v); };
    for (const l of ['rt-sel-case', 'rt-sel', 'rt-arrow']) set(l, m !== 1); for (const l of ['leg-case', 'leg']) set(l, m !== 2 && !(m === 1 && n.offer && n.offer.kind === 'join')); for (const l of map.getLayersOrder()) if (/^mk-sign|-mk-sign|mk-sign-/.test(l)) set(l, !m);      // the marks of the trails that cross the road are not this drive's: the one that is followed is written on the screen
  }
  let turnMk = null;
  function turnMark(n, next) {                       // where the next turn is, on the map itself, and which way it goes
    const s = n && next && next.s - n.s < 4000 && Math.abs(next.d) >= 20 ? next.s : null; if (turnMk && turnMk.s === s && turnMk.r === (n && n.r)) return; if (turnMk) { turnMk.m.remove(); turnMk = null; } if (s == null) return;
    const a = pointAt(n.r, s), b = pointAt(n.r, Math.min(n.r.cum[n.r.cum.length - 1], s + 35)), d = document.createElement('div'); d.className = 'turnmk'; d.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l7 9h-4.200v9H9.200v-9H5z"/></svg>';
    const m = new maplibregl.Marker({ element: d, rotationAlignment: 'map', pitchAlignment: 'map', rotation: bearing(a.p, b.p) }).setLngLat(a.p).addTo(map); d.setAttribute('aria-hidden', 'true'); turnMk = { m, s, r: n.r };
  }
  const navZ = n => { const v = state.spd || 0; return n.zu ? n.z : v > 21 ? Math.min(n.z, 14.2) : v > 14 ? Math.min(n.z, 14.9) : n.z; };      // on a fast road more of it is seen: the exit, and where it leads
  function doneDraw(n) {
    const g = map.getSource('done'), h = map.getSource('ahead'); if (!g || !h) return; if (!n) { g.setData(fc([])); h.setData(fc([])); turnMark(null); return void navLayers(state.nav); } const now = Date.now(); if (now - (n.doneT || 0) < 1500) return; n.doneT = now; navLayers(n); if (!n.gps) return;
    const total = n.r.cum[n.r.cum.length - 1], piece = (s0, s1, p) => {
      if (s1 - s0 < 5) return null; const a = pointAt(n.r, s0), b = pointAt(n.r, s1), segs = [[a.p]];
      for (let i = a.i + 1; i <= b.i; i++) { if (n.r.gapSeg[i - 1]) segs.push([]); segs[segs.length - 1].push(n.r.flat[i]); } if (!n.r.gapSeg[b.i]) segs[segs.length - 1].push(b.p);
      return { type: 'Feature', properties: p, geometry: { type: 'MultiLineString', coordinates: segs.filter(x => x.length > 1) } };
    }, c = n.main ? 1 : 0, mid = Math.min(total, n.s + 5000);
    g.setData(fc([piece(n.s0, n.s, {})].filter(Boolean))); h.setData(fc([piece(mid, total, { c, f: 1 }), piece(n.s, mid, { c, f: 0 })].filter(Boolean)));
  }
  // Off the way to a place: worked out again from where the vehicle is, by itself, as every navigation does.
  async function reroute(n, bl) {                    // bl: not off the way; a block was reported on it
    if (bl) { if (n.re) return void setTimeout(() => { if (state.nav === n && !n.re) reroute(n, bl); }, 4000); } else { n.offN = (n.offN || 0) + 1; if (n.re || n.wild || n.offN < 3 || (state.acc || 0) > 60 || Date.now() - (n.reT || 0) < 15000) return; }
    n.re = true; n.reT = Date.now(); if (!bl && n.reT - (n.reSay || 0) > 60000) { n.reSay = n.reT; say('מחשב מסלול מחדש.', false, 'n:calc'); }
    try {
      const old = n.r, total = old.cum[old.cum.length - 1], long = !bl && total - n.s > 25000, join = long ? n.s + 6000 : total, to = long ? pointAt(old, join) : { p: old.dest.p, i: 0 };
      const [r, dense] = (await wayTo([+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)], to.p, old.dest, long ? { r: old, s: join, i: to.i } : null, false, old.wopt && old.wopt.id !== 'used' ? old.wopt : null)) || []; if (state.nav !== n) return; if (!r) { n.reF = (n.reF || 0) + 1; return; } n.reF = 0; if (bl && r.blk) { const w = REP[bl.x.kind][2]; say(bl.here ? 'לא מצאתי במפה דרך אחרת.' : `דיווח של משתמש בהמשך הדרך: ${w}. לא מצאתי במפה דרך אחרת.`); return void toast(bl.here ? 'לא מצאנו במפה דרך שעוקפת את החסימה.' : `בהמשך דווח: ${w}. לא מצאנו במפה דרך אחרת.`, 6500); }
      const more = bl ? r.km - (total - n.s) / 1000 : 0; if (!bl) qz(n, 're', 're'); const told = bl ? `${bl.here ? '' : 'בהמשך דווח: ' + REP[bl.x.kind][2] + '. '}עברנו לדרך שעוקפת${more > 0.2 ? ', עוד ' + fmtKm(more) + ' ק"מ' : ''}.` : ''; if (bl) say(`${bl.here ? '' : 'דיווח על חסימה בהמשך. '}עברתי לדרך שעוקפת אותה.`);
      if (n.main) { r.turns = findTurns(r); study(r); const pr = project(r, state.pos, null); Object.assign(n, { r, s: pr.s, s0: pr.s, sMax: pr.s, i: pr.i, off: pr.d, said: null, warned: null, reps: null, wasOff: false, offN: 0, doneT: 0, mv: null }); setLeg(r); doneDraw(null); navBar(); navFix(); return void toast(told || 'הדרך אל המסלול חושבה מחדש.', told ? 5200 : 2400); }
      r.temp = old.temp; if (!old.temp) { r.id = old.id; } state.routes = state.routes.filter(x => x !== old && !x.temp); addMine(r, dense, false); r.turns = findTurns(r); r.name = old.name;
      const pr = project(r, state.pos, null); Object.assign(n, { r, s: pr.s, s0: pr.s, sMax: pr.s, i: pr.i, off: pr.d, said: null, warned: null, reps: null, wasOff: false, offN: 0, doneT: 0, mv: null }); doneDraw(null); setSel(r.id); navBar(); navFix(); toast(told || 'המסלול חושב מחדש.', told ? 5200 : 2400);
    } catch (e) { /* the old way stays, with the arrow back to it */ } finally { n.re = false; }
  }
  const XI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  function navBar() {
    const n = state.nav; if (!n) return;
    cur = navBar;
    view.innerHTML = `${n.gps && liveOn() ? '<div class="livebar"><span>הבית רואה איפה אתם</span><button data-act="livestop">להפסיק</button></div>' : ''}${gBar()}<div id="navStrip" class="navstrip" hidden></div><div id="navHer" class="navher" hidden></div>${n.main && n.back ? `<div class="stage to"><b>${n.back === 'pt' ? 'אל הנקודה שסימנתם' : n.back === 'join' ? 'חזרה למסלול' : 'מעקף'}</b><span>ומשם ממשיכים: ${esc(n.main.name)}</span></div>` : n.main ? `<div class="stage to"><b>שלב 1 מתוך 2: אל המסלול</b><span>אחר כך: ${esc(n.main.name)}, ${fmtKm(n.main.km)} ק"מ</span></div>` : n.two ? `<div class="stage"><b>שלב 2 מתוך 2: המסלול</b><span>${esc(n.r.name)}</span></div>` : ''}<div class="navbar">${n.gps ? `<div class="eta"><div class="num" id="navEta">–</div><small id="navMin">הגעה</small></div>` : `<div><div class="num">פי 6</div><small>הדגמה מואצת</small></div>`}<div><div class="num" id="navLeft">${fmtKm((n.r.cum[n.r.cum.length - 1] - n.s) / 1000)}</div><small>${n.main ? 'ק"מ להתחלה' : 'ק"מ נשארו'}</small></div>
      <div id="altBox"${n.r.prof.some(p => p[1] != null) ? '' : ' hidden'}><div class="num" id="navAlt">–</div><small>מ' גובה</small></div></div>
      <div class="navacts"><button class="rep" data-act="report">${I.rep}<span>דיווח</span></button><button class="nsos" data-act="rescue">${I.sos}<span>חילוץ</span></button><button class="stop" data-act="stop" aria-label="עצור: סיום הנסיעה">${XI}</button></div>${n.gps && !CAR ? '<div class="navsee"><button data-act="see"><span id="seeN">מה בדרך</span></button><button data-act="join">שיתוף וחיבור</button></div>' : ''}
      ${n.gps && n.r.dest && !FRAMED ? `<a id="navWaze" class="btn2 navwaze" target="_blank" rel="noopener" href="${esc(wazeTo(n.r.dest.p, n.r.dest.q))}"${n.exitSaid ? '' : ' hidden'}>הגעתם לכביש: ממשיכים ב-Waze</a>` : ''}${rideHTML()}${n.gps && n.r.dest && !n.main && !FRAMED ? '<button class="btn2" data-act="altsnav" style="margin-top:12px">דרכים נוספות</button>' : ''}${n.gps ? '<div class="two" style="margin-top:12px"><button class="btn2" data-act="goback">חזרה באותה דרך</button><button class="btn2" data-act="here">איפה אני: נ"צ ושיתוף</button></div>' + (SRV && !CAR && !misAlone() ? '<button class="btn2" data-act="duel" style="margin-top:8px">למי שלא נוהג: משחק ומשימות</button>' : '') : ''}`;
    snap('peek'); rideDraw(n); stripDraw(); navFabs(); etaDraw(n); wayLoad(n); seeLoad(n); seeBtn(n); if (n.gps && !n.r.tp) paceLine(n.r).then(() => { if (state.nav === n) etaDraw(n); }).catch(() => 0);
  }
  function mkLive(n) {                               // which marking the vehicle is following right now, by the map
    const now = Date.now(), e = $('#navMk'); if (!e || now - (n.mkT || 0) < 2500) return; n.mkT = now; const at = n.gps ? state.pos : n.p; if (n.free || !at || map.getZoom() < 13.5) return;
    const q = markAt(map.project(at), 14), c = q && q.kind !== 'path' && MKN[q.mk] ? q.mk + (q.mk2 && MKN[q.mk2] ? '+' + q.mk2 : '') : ''; if (c !== n.mkC) { n.mkC = c; n.mkN = 0; if (n.mkS) return; } else n.mkN++;
    if (c === n.mkS || !c && n.mkN < 3) return; n.mkS = c; e.hidden = !c; if (c) { const [a, b] = c.split('+'); e.innerHTML = `${mkSign(a)}<b>סימון ${MKN[a]}</b>${b ? mkSign(b) : ''}`; }
  }
  function navFabs() {                               // on the map, over the board: back to the vehicle, the whole route, sound on and off
    const b = document.getElementById('navFabs'), n = state.nav; if (!b) return; b.hidden = !n; if (!n) { b.innerHTML = ''; return; }
    n.mkS = ''; b.innerHTML = `<span id="navMk" class="navmk" hidden></span>${n.gps ? `<span class="spd"><b id="navSpd">–</b><small>קמ"ש</small></span>` : ''}${n.gps ? `<button id="navCtr" class="navctr" data-act="recenter"${n.free ? '' : ' hidden'}>${LOC}<span>חזרה לרכב</span></button><button class="round" data-act="navall" aria-label="כל המסלול"><svg viewBox="0 0 24 24"><path class="s" d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></button>${!CAR && CAN_CAM ? `<button class="round" data-act="cam" aria-label="צילום מהדרך">${CAMI}</button>` : ''}${SRV && !CAR ? `<button id="navNear" class="round${nearOn() ? ' on' : ''}" data-act="near" data-n="${nearOn() && nrL.length ? nrL.length : ''}" aria-label="מי נוסע לידכם">${HAND}</button>` : ''}` : ''}${heVoice && n.gps ? `<button class="round" data-act="navmute" aria-label="${voiceOn() ? 'השתקת ההנחיות' : 'הפעלת ההנחיות בקול'}"><svg viewBox="0 0 24 24"><path d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500z"/><path class="s" d="${voiceOn() ? 'M15.500 9a4.500 4.500 0 0 1 0 6M18 6.500a8 8 0 0 1 0 11' : 'M15.500 9.500l5 5M20.500 9.500l-5 5'}"/></svg></button>` : ''}`;
  }
  // The hour of arrival is an estimate, and is called one: by the class of the roads, or 15 km/h on a dirt route; as the drive goes on, more and more by its own pace.
  const tpAt = (P, s) => { let a = 0, b = P.length - 1; if (s >= P[b][0]) return P[b][1]; while (b - a > 1) { const m = (a + b) >> 1; if (P[m][0] <= s) a = m; else b = m; } const d = P[b][0] - P[a][0]; return P[a][1] + (d > 0 ? (P[b][1] - P[a][1]) * (s - P[a][0]) / d : 0); };      // the slow streets are counted where they are, and not spread over the whole way
  function etaMin(n) {
    const r = n.r, total = r.cum[r.cum.length - 1], left = Math.max(0, total - n.s), base = r.tp ? Math.max(0, r.tp[r.tp.length - 1][1] - tpAt(r.tp, n.s)) : r.eta ? r.eta * left / total : left / (r.movH ? total / (r.movH * 3600) : 15 / 3.6);
    if (r.tp) { const q = n.lq || [0, 0]; return base * Math.max(.6, Math.min(2, (q[1] + 600) / (q[0] + 600))) / 60; }      // how this drive goes until now bends what is left of it
    const ms = n.mv ? n.mv.ms : 0, done = n.s - n.s0; if (ms < 120000 || done < 800) return base / 60;
    const w = Math.min(0.7, done / 8000); return (base * (1 - w) + left / (done / (ms / 1000)) * w) / 60;
  }
  function etaDraw(n) {
    const a = $('#navEta'), b = $('#navMin'); if (!a || !n.gps) return; if (n.off > 300) { a.textContent = '–'; b.textContent = 'הגעה'; return; } const m = etaMin(n) + stopsOf(n.r).filter(q => q.s > n.s + 30 && q.x.st !== 'sleep').reduce((a, q) => a + (Number.isFinite(q.x.min) ? q.x.min : STOP[q.x.st][2]), 0);
    a.textContent = HM(new Date(Date.now() + m * 60000)); b.textContent = 'הגעה, עוד ' + (m < 1.5 ? 'דקה' : m < 60 ? Math.round(m) + " דק'" : durHM(m / 60) + " שע'");
  }
  function stopNav(done) {
    const n = state.nav; if (!n) return; n.fin = !!done; camClose(); state.nav = null; if (CAR) carEnd(!!done); if (n.gps && liveOn()) { state.wasLive = 1; liveStop(); } state.noAuto = (n.main || n.r).id; LS.set('masei.navdraft', null); const inLeg = !!n.main; if (inLeg) { n.r = n.main; n.main = null; } setLeg(null); wayDraw(null); seeDraw(null); tipHide(); { const g = (n.trAll || []).concat(n.tr || []); state.trail = n.gps && g.length > 5 ? { id: 't' + n.t0, pts: g } : null; } setTimeout(restCheck, 400); stripSet(null); doneDraw(null); navFabs(); if (n.gps) gAfter(!!done);
    if (n.lost) clearInterval(n.lost);
    if (puck) puck.remove(); $('#navTop').hidden = true; $('#navTop').classList.remove('off'); $('#fabs').hidden = false; document.body.classList.remove('driving');
    if (!state.rec) awake(false);
    map.setPadding({ top: 0, right: 0, bottom: 0, left: 0 });   // the drive view's padding stays on the map otherwise, and every later fit to a route fails
    if (state.rec) { setSel(n.r.id); recBar(); map.easeTo({ bearing: 0, pitch: 0, duration: 600 }); }
    else if (!inLeg && n.gps && n.t0 && (Math.max(n.sMax || 0, n.s || 0) - n.s0 + (n.past || 0) >= 500 || Date.now() - n.t0 >= 300000)) { setSel(n.r.id); tripDone(n); map.fitBounds(n.r.bbox, { padding: pad(), duration: 900, maxZoom: 14, bearing: 0, pitch: 0 }); }
    else { openRoute(n.r.id, true); map.fitBounds(n.r.bbox, { padding: pad(), duration: 900, maxZoom: 14, bearing: 0, pitch: 0 }); }
    if (done) toast(n.gps && !n.r.dest && n.r.cat !== 'trail' ? 'הגעתם למחוז חפצכם. לפני הכביש מנפחים חזרה את הגלגלים.' : 'הגעתם למחוז חפצכם.', 5200);
  }
  function tick(now) {
    const n = state.nav; if (!n || n.gps) return;
    const dt = Math.min(0.1, (now - n.t) / 1000); n.t = now;
    const r = n.r, total = r.cum[r.cum.length - 1];
    n.s += 9 * 6 * dt;
    if (n.s >= total) return stopNav(true);
    const at = pointAt(r, n.s), a = r.flat[at.i], b = r.flat[at.i + 1];
    n.brg += angDiff(n.brg, bearing(a, b)) * Math.min(1, dt * 2.5);
    puck.setLngLat(at.p); puck.setRotation(n.brg); n.p = at.p;
    if (!n.still || now - n.last > 1000) {
      n.last = now;
      map.jumpTo({ center: at.p, bearing: n.brg, pitch: 55, zoom: 15, padding: navPad() });
    }
    const next = r.turns.find(t => t.s > n.s + 4), gap = r.gapSeg[at.i];
    navShow(next ? next.s - n.s : total - n.s, gap ? 'חסר קטע במסלול, עד הנקודה הבאה' : turnText(next), next && !gap ? turnRot(next) : null, total - n.s, false);
    gradeAhead(n); ptAhead(n); wayAhead(n); mkLive(n); if (cur === stepsView && now - (n.stT || 0) > 1000) { n.stT = now; stepsTick(n); }
    if (now - (n.rideT || 0) > 160) { n.rideT = now; rideDraw(n); }
    requestAnimationFrame(tick);
  }

  // ---------- import, record, locate ----------
  // KMZ is a zip with one KML inside. The browser itself can open it.
  async function unzipKml(buf) {
    const v = new DataView(buf), u = new Uint8Array(buf); let e = u.length - 22; while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--; if (e < 0) throw new Error('zip');
    let o = v.getUint32(e + 16, true);
    for (let i = v.getUint16(e + 10, true); i > 0; i--) {
      if (v.getUint32(o, true) !== 0x02014b50) throw new Error('zip'); const how = v.getUint16(o + 10, true), size = v.getUint32(o + 20, true), full = v.getUint32(o + 24, true), nl = v.getUint16(o + 28, true), at = v.getUint32(o + 42, true), name = new TextDecoder().decode(u.subarray(o + 46, o + 46 + nl));
      if (/\.kml$/i.test(name)) { if (full > 5e7) throw new Error('big'); const from = at + 30 + v.getUint16(at + 26, true) + v.getUint16(at + 28, true), raw = u.subarray(from, from + size); return how === 0 ? new TextDecoder().decode(raw) : await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text(); }
      o += 46 + nl + v.getUint16(o + 30, true) + v.getUint16(o + 32, true);
    }
    throw new Error('no kml');
  }
  const inLand = (lon, lat) => lon > 34.1 && lon < 36 && lat > 29.3 && lat < 33.5;
  function importKml(doc, fname) {
    const T = (n, t) => [...n.getElementsByTagNameNS('*', t)], txt = (n, t) => { const e = T(n, t)[0]; return e ? e.textContent.trim() : ''; }, plain = h => { const d = new DOMParser().parseFromString(h, 'text/html'); return (d.body.textContent || '').replace(/\s+/g, ' ').trim(); };
    const co = t => t.trim().split(/\s+/).map(q => q.split(',').map(Number)).filter(q => okP(q)).map(q => [q[0], q[1], Number.isFinite(q[2]) && q[2] !== 0 ? q[2] : null]), lines = [], pts = [];
    for (const m of T(doc, 'Placemark')) {
      const name = txt(m, 'name').slice(0, 60); for (const l of T(m, 'LineString')) lines.push([name, co(txt(l, 'coordinates'))]);
      for (const l of T(m, 'Track')) lines.push([name, T(l, 'coord').map(q => q.textContent.trim().split(/\s+/).map(Number)).filter(okP).map(q => [q[0], q[1], Number.isFinite(q[2]) ? q[2] : null])]);
      for (const l of T(m, 'Point')) { const q = co(txt(l, 'coordinates'))[0]; if (q && inLand(q[0], q[1])) pts.push([name, plain(txt(m, 'description')).slice(0, 400), q]); }
    }
    const good = lines.map(([n, a]) => [n, a.filter((q, i) => !i || q[0] !== a[i - 1][0] || q[1] !== a[i - 1][1])]).filter(([, a]) => a.length > 1 && a.some(q => inLand(q[0], q[1])) && a.reduce((s, q, i) => i ? s + hav(a[i - 1], q) : 0, 0) >= 50).slice(0, 20);
    if (!good.length) return importPts(pts); let last = null, kept = true;
    good.forEach(([n, a], i) => { const q = makeRoute('imp' + Date.now() + i, n || (good.length > 1 ? fname + ' ' + (i + 1) : fname), a); kept = addMine(q, a, false) && kept; last = last || q; });
    const lone = good.length === 1 ? last.id : undefined; pts.slice(0, 200).forEach(([n, d, q], i) => state.pts.unshift({ id: 'p' + Date.now().toString(36) + 'k' + i, name: n, note: d, p: [+q[0].toFixed(6), +q[1].toFixed(6)], t: Date.now(), media: [], rid: lone })); if (pts.length) savePts();
    refreshData(); openRoute(last.id); toast(`${kept ? 'נוספו ונשמרו במכשיר' : 'נוספו, אבל המכשיר לא הצליח לשמור הכול'}: ${plural(good.length, 'מסלול אחד', 'מסלולים')}${pts.length ? ' ו' + plural(Math.min(200, pts.length), 'נקודה אחת', 'נקודות') : ''}.`, 5000);
  }
  function importPts(pts) {                          // a file that holds places alone
    if (!pts.length) return toast('לא מצאתי בקובץ הזה מסלול או נקודות בתחום המפה.', 5000);
    pts.slice(0, 200).forEach(([n, d, q], i) => state.pts.unshift({ id: 'p' + Date.now().toString(36) + 'k' + i, name: n, note: d, p: [+q[0].toFixed(6), +q[1].toFixed(6)], t: Date.now(), media: [] }));
    const ok = savePts(); setSel(null); ptsView(); const b = new maplibregl.LngLatBounds(); pts.slice(0, 200).forEach(q => b.extend([q[2][0], q[2][1]])); map.fitBounds(b, { padding: pad(), maxZoom: 14, duration: 800 });
    toast(ok ? `נוספו לנקודות שלי: ${plural(Math.min(200, pts.length), 'נקודה אחת', 'נקודות')}.` : 'הנקודות נוספו, אבל במכשיר אין מקום לשמור אותן.', 5000);
  }
  async function importGpx(file) {
    try {
      const fname = file.name.replace(/\.[^.]+$/, '').replace(/^Downloading[_ ]/, '').replace(/_+/g, ' ').trim() || 'מסלול מיובא';
      if (/\.km[lz]$/i.test(file.name)) { if (file.size > 3e7) return toast('הקובץ גדול מדי.'); const x = new DOMParser().parseFromString(/z$/i.test(file.name) ? await unzipKml(await file.arrayBuffer()) : await file.text(), 'application/xml'); if (x.getElementsByTagName('parsererror').length) throw new Error('xml'); return importKml(x, fname); }
      const doc = new DOMParser().parseFromString(await file.text(), 'application/xml');
      let nodes = [...doc.getElementsByTagNameNS('*', 'trkpt')]; if (!nodes.length) nodes = [...doc.getElementsByTagNameNS('*', 'rtept')];
      const pts = [];
      for (const n of nodes) {
        const lo = n.getAttribute('lon'), la = n.getAttribute('lat'), lon = +lo, lat = +la; if (lo == null || la == null || lo === '' || la === '' || !isFinite(lon) || !isFinite(lat) || Math.abs(lat) > 90 || Math.abs(lon) > 180) continue;
        const e = n.getElementsByTagNameNS('*', 'ele')[0]; const p = [lon, lat, e ? +e.textContent : null];
        if (!pts.length || pts[pts.length - 1][0] !== lon || pts[pts.length - 1][1] !== lat) pts.push(p);
      }
      if (pts.length < 2) {
        if (doc.getElementsByTagNameNS('*', 'kml').length) return importKml(doc, fname);
        const w = [...doc.getElementsByTagNameNS('*', 'wpt')].map(n => { const g = t => { const e = n.getElementsByTagNameNS('*', t)[0]; return e ? e.textContent.trim() : ''; }; return [g('name').slice(0, 60), (g('desc') || g('cmt')).slice(0, 400), [+n.getAttribute('lon'), +n.getAttribute('lat')]]; }).filter(q => okP(q[2]) && inLand(q[2][0], q[2][1]));
        return w.length ? importPts(w) : toast('לא מצאתי מסלול בקובץ הזה. מסעי קוראת קובצי GPX, KML ו-KMZ שיש בהם מסלול או נקודות.', 5600);
      }
      { let len = 0; for (let i = 1; i < pts.length && len < 50; i++) len += hav(pts[i - 1], pts[i]); if (len < 50) return toast('המסלול שבקובץ קצר מ-50 מטר, ולכן לא נוסף.'); }
      if (!pts.some(q => q[0] > 34.1 && q[0] < 36 && q[1] > 29.3 && q[1] < 33.5)) return toast('המסלול הזה מחוץ למפה של מסעי, שמכסה את ישראל.');
      const name = file.name.replace(/\.[^.]+$/, '').replace(/^Downloading[_ ]/, '').replace(/_+/g, ' ').trim() || 'מסלול מיובא';
      const r = makeRoute('imp' + Date.now(), name, pts);
      let nW = 0;                                     // the file's own waypoints become the route's points
      for (const w of [...doc.getElementsByTagNameNS('*', 'wpt')].slice(0, 200)) {
        const lon = +w.getAttribute('lon'), lat = +w.getAttribute('lat'); if (!isFinite(lon) || !isFinite(lat) || !(lon > 34.1 && lon < 36 && lat > 29.3 && lat < 33.5)) continue;
        const tx = tag => { const el = w.getElementsByTagNameNS('*', tag)[0]; return el ? el.textContent.trim() : ''; };
        state.pts.unshift({ id: 'p' + Date.now().toString(36) + 'w' + nW, name: tx('name').slice(0, 60), note: (tx('desc') || tx('cmt')).slice(0, 400), p: [+lon.toFixed(6), +lat.toFixed(6)], t: Date.now(), media: [], rid: r.id }); nW++;
      }
      if (nW) savePts();
      const kept = addMine(r, pts, false); refreshData(); openRoute(r.id);
      toast(kept ? `נוסף ונשמר במכשיר: ${r.km} ק"מ${nW ? ', עם ' + plural(nW, 'נקודה אחת', 'נקודות') : ''}.` : `נוסף: ${r.km} ק"מ. המכשיר לא הצליח לשמור אותו, והוא יישאר עד שסוגרים את הדף.`);
    } catch (e) { toast('הקובץ לא נקרא. מסעי קוראת GPX, KML ו-KMZ.'); }
  }
  // ---------- my position ----------
  const LOC = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3" fill="currentColor" stroke="none"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/><circle cx="12" cy="12" r="7"/></svg>';
  let me = null, watchId = null, follow = false, wl = null;
  async function awake(on) {                         // keep the screen on while driving or recording: the browser stops giving positions when it sleeps
    try {
      if (on) { if (!wl) { if (!('wakeLock' in navigator)) throw new Error('no wake lock'); wl = await navigator.wakeLock.request('screen'); wl.addEventListener('release', () => { wl = null; }); } }
      else if (wl) { const w = wl; wl = null; await w.release(); }
    } catch (e) {
      wl = null;
      if (on && !awake.told && document.visibilityState === 'visible') { awake.told = true;      // once in a visit: without a lit screen the browser stops giving positions
        setTimeout(() => { if (state.nav && state.nav.gps || state.rec) toast('המסך עלול להיכבות, ואז הניווט נעצר. בהגדרות הטלפון מבטלים נעילה אוטומטית לזמן הנסיעה.', 7000); }, 5000); }
    }
  }
  let hidAt = 0;
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState !== 'visible') { hidAt = Date.now(); return; }
    const away = hidAt ? Date.now() - hidAt : 0; hidAt = 0;
    if (state.nav && state.nav.gps || state.rec) awake(true);
    if (away > 45000 && state.rec) toast('מסעי הייתה מאחור ' + (away < 90000 ? 'כדקה' : Math.round(away / 60000) + ' דקות') + ', ובזמן הזה ההקלטה לא נמשכה. מה שחסר יסומן במסלול כקו מקווקו.', 7000);
    else if (away > 45000 && state.nav && state.nav.gps) toast('מסעי הייתה מאחור, ובזמן הזה היא לא עקבה אחרי המיקום. ממשיכים מכאן.', 5000);
  });
  function onFix(p) {
    const c = p.coords;
    state.pos = [c.longitude, c.latitude]; state.acc = c.accuracy; state.alt = c.altitude == null || isNaN(c.altitude) ? null : c.altitude; state.fixT = Date.now();
    state.spd = c.speed == null || isNaN(c.speed) ? null : c.speed; state.hdg = c.heading != null && !isNaN(c.heading) && c.speed > 1 ? c.heading : null;
    if (!me) { const d = document.createElement('div'); d.className = 'me'; d.innerHTML = '<i></i>'; me = mark(d, state.pos, 'המיקום שלי'); }
    me.setLngLat(state.pos);
    const el = me.getElement(); el.classList.toggle('hd', state.hdg != null); if (state.hdg != null) el.style.setProperty('--h', (state.hdg - map.getBearing()) + 'deg');
    if (state.rec) recFix();
    if (cur === rescueView && Date.now() - (state.rescT || 0) > 5000) { state.rescT = Date.now(); updRescue(); }
    if (cur === aroundView && aroundAt && (!aroundAt[2] || hav(aroundAt, state.pos) > 300) && inMap(state.pos)) { const y = view.scrollTop; aroundView(); view.scrollTop = y; }
    if (state.nav && state.nav.gps) navFix();
    else if (follow && !state.nav && inMap(state.pos)) map.easeTo(Object.assign({ center: state.pos, duration: 700 }, state.hdg != null && state.spd > 3 ? { bearing: state.hdg } : {}));      // on the move the map turns with the road
    autoGo();
  }
  // Already driving along the route that is open on the screen: the guidance starts by itself, as nobody presses buttons at 90 km/h. Once for a route; whoever stops it, it stays stopped.
  let agN = 0;
  function autoGo() {
    const r = !state.nav && !state.rec && !state.plan && !state.pick && !FRAMED && document.getElementById('statBox') && selRoute(); if (!r || r.cat === 'trail' || r.bike || state.noAuto === r.id || state.hdg == null || !(state.spd > 5) || state.acc > 50) { agN = 0; return; }
    const pr = project(r, state.pos, null), b = r.flat[pr.i + 1] && bearing(r.flat[pr.i], r.flat[pr.i + 1]); if (pr.d > 35 || r.gapSeg[pr.i] || b == null || Math.abs(angDiff(b, state.hdg)) > 50 || r.cum[r.cum.length - 1] - pr.s < 200) { agN = 0; return; }
    if (++agN < 4) return; agN = 0; state.noAuto = r.id; startGpsNav(r); toast('אתם כבר בדרך, אז התחלנו להנחות.', 4200);
  }
  const inMap = p => !!p && p[0] > 34.1 && p[0] < 36 && p[1] > 29.3 && p[1] < 33.5;
  function stopWatch() { if (watchId != null) navigator.geolocation.clearWatch(watchId); watchId = null; follow = false; $('#btnLocate').classList.remove('on'); }
  let watchQ = [];
  // The position is blocked. On an iPhone there are two locks: the site's own (in Safari) and the phone's own for all of Safari's sites; allowing the first alone changes nothing, and Safari does not say so
  const PHONE = /Android/.test(navigator.userAgent), IOSCH = IOS && /CriOS|FxiOS|EdgiOS/.test(navigator.userAgent);
  function locHelp() {
    cur = locHelp; document.body.classList.remove('searching'); const li = a => `<ol class="steps">${a.map(x => `<li>${x}</li>`).join('')}</ol>`;
    view.innerHTML = backTo() + `<h2>המיקום חסום בטלפון</h2>` + (IOS ? `<p class="lead2">באייפון יש שתי הרשאות. גם אם אישרתם את האתר בספארי, צריך לפתוח גם בהגדרות של הטלפון.</p>
      <h3>בהגדרות של האייפון</h3>${li(['פותחים את "הגדרות" של הטלפון, לא של ספארי.', '"פרטיות ואבטחה", ואז "שירותי מיקום". המתג למעלה צריך להיות ירוק.', `יורדים ברשימה עד <b>"${IOSCH ? 'Chrome' : 'אתרי Safari'}"</b>, ובוחרים "בעת השימוש".`, 'מדליקים שם גם "מיקום מדויק".', 'חוזרים לכאן, ולוחצים "לנסות שוב".'])}
      <p class="note"><b>כתוב למעלה "גישה למיקום ב:"?</b> זה המסך של ספארי, ולא זה. חוזרים אחורה עד המסך הראשון של "הגדרות", ומשם "פרטיות ואבטחה".</p>
      <h3>עדיין חסום?</h3><p class="sub">בספארי: הסימן שליד הכתובת, "הגדרות האתר", "מיקום", ובוחרים "אישור".</p>`
      : PHONE ? li(['בודקים שהמיקום של הטלפון דלוק: גוררים מלמעלה, "מיקום".', 'בכרום: נוגעים בסימן שליד הכתובת, "הרשאות", "מיקום", ומאשרים.', 'עדיין לא? "הגדרות" של הטלפון, "אפליקציות", "Chrome", "הרשאות", "מיקום", "רק בזמן השימוש".', 'חוזרים לכאן, ולוחצים "לנסות שוב".'])
        : li(['נוגעים בסימן שליד הכתובת, ומאשרים "מיקום".', 'חוזרים לכאן, ולוחצים "לנסות שוב".']))
      + `<button class="cta" data-act="locretry">לנסות שוב</button><p class="note">בלי מיקום אפשר לראות את המפה ולתכנן. ניווט ו"מה סביבי" צריכים אותו. המיקום נשאר בטלפון.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function installView() {
    cur = installView; const li = a => `<ol class="steps">${a.map(x => `<li>${x}</li>`).join('')}</ol>`;
    view.innerHTML = backTo() + `<h2>מסעי כאפליקציה</h2><p class="lead2">סמל במסך הבית, מסך מלא בלי שורת כתובת, ומפות שנשארות גם בלי קליטה. בלי חנות, ובחינם.</p>` + (STANDALONE ? '<p class="note"><b>זה כבר מותקן.</b> אתם בתוך האפליקציה.</p>'
      : INAPP ? '<p class="note warnbox"><b>קודם פותחים בדפדפן.</b> מסעי נפתחה בתוך אפליקציה אחרת. שלוש הנקודות למעלה, "פתיחה בדפדפן", ומשם ממשיכים.</p>'
      : installEvt ? '<button class="cta" data-act="readyinstall">התקנה עכשיו</button><p class="sub">הטלפון ישאל אם להתקין. מאשרים, והסמל מופיע במסך הבית.</p>'
      : IOS ? li([IOSCH ? 'לוחצים על כפתור השיתוף שליד הכתובת.' : 'למטה, לוחצים על הסימן שצמוד לכתובת: שלושה קווים, או שלוש נקודות.', ...(IOSCH ? [] : ['בוחרים "שיתוף". בחלק מהמכשירים כפתור השיתוף, ריבוע עם חץ למעלה, כבר נמצא למטה.']), 'יורדים ברשימה, ובוחרים <b>"הוספה למסך הבית"</b>. לא רואים? לוחצים קודם "הצגת עוד".', 'משאירים דלוק "פתיחה כאפליקציית אינטרנט", ולוחצים "הוספה".']) + '<p class="note"><b>מוסיפים קודם, ורק אז מורידים מפות.</b> מה ששמרתם בספארי לא עובר לבד לאפליקציה. בפתיחה הראשונה ממסך הבית מאשרים שוב מיקום.</p>'
      : PHONE ? li(['לוחצים על שלוש הנקודות של הדפדפן.', 'בוחרים <b>"הוספה למסך הבית"</b> או "התקנת האפליקציה".', 'מאשרים "התקנה".'])
      : li(['בכרום או באדג\', מימין לשורת הכתובת: סימן של מסך עם חץ.', 'לוחצים "התקנה". מסעי נפתחת בחלון משלה.']));
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  const instCard = () => STANDALONE || FRAMED || Date.now() - (+LS.get('masei.instx', 0) || 0) < 7 * 864e5 ? '' : `<div class="instc"><button data-act="install"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM12 7v7M9 11.500l3 3 3-3"/></svg><span><b>לשמור את מסעי כאפליקציה</b><small>סמל במסך הבית. בלי חנות, ובחינם</small></span></button><button data-act="instx" aria-label="לא עכשיו">×</button></div>`;
  function startWatch(then, fresh) {                 // one stream of positions feeds the dot, the drive and the recording. Whoever asks before the first position came is answered when it comes
    if (!('geolocation' in navigator)) return toast(NO_GPS);
    if (watchId != null && state.pos && !(fresh && Date.now() - (state.fixT || 0) > 300000)) return then && then();
    if (then) watchQ.push(then); if (watchId != null) return;
    let first = true;
    watchId = navigator.geolocation.watchPosition(p => { if (CAR && carSim) return; onFix(p); first = false; const q = watchQ; watchQ = []; q.forEach(f => f()); },
      err => { if (first || err.code === 1) { if (!FRAMED && err.code === 1 && !state.nav && !state.rec && cur !== rescueView) locHelp(); else toast(FRAMED ? NO_GPS : err.code === 1 ? NO_PERM : NO_FIX); if (first) { watchQ = []; stopWatch(); } } },
      { enableHighAccuracy: true, maximumAge: 2000, timeout: 30000 });
  }
  function locate() {
    startWatch(() => {
      if (!inMap(state.pos)) { follow = false; $('#btnLocate').classList.remove('on'); return toast('המיקום שהטלפון נותן הוא מחוץ למפה של מסעי, שמכסה את ישראל.'); }
      follow = true; $('#btnLocate').classList.add('on'); map.easeTo(Object.assign({ center: state.pos, zoom: Math.max(map.getZoom(), 14), duration: 700 }, state.hdg != null && state.spd > 3 ? { bearing: state.hdg } : {})); });
  }
  map.on('dragstart', () => {                        // the user looks around: stop pulling the map back
    if (follow) { follow = false; $('#btnLocate').classList.remove('on'); }
    const n = state.nav; if (n && n.gps) { n.freeT = Date.now(); if (!n.free) { n.free = true; const b = $('#navCtr'); if (b) b.hidden = false; } }
  });
  map.on('zoomend', spotPins); map.on('moveend', spotPins);
  map.on('zoomend', e => { const n = state.nav; if (n && n.gps && e.originalEvent) { n.z = map.getZoom(); n.zu = 1; } });

  // ---------- recording ----------
  const recTime = () => { const q = state.rec, now = q.off || Date.now(); return durHM((now - q.t0 - (q.lost || 0)) / 36e5); };
  function recBar() {
    const rec = state.rec; if (!rec) return;
    cur = recBar;
    view.innerHTML = `${gBar()}<div id="navStrip" class="navstrip" hidden></div><div class="navbar">${rec.free ? '<div><div class="num" id="recSpd">0</div><small>קמ"ש</small></div>' : ''}<div><div class="num" id="recKm">${rec.km.toFixed(1)}</div><small>${rec.free ? 'ק"מ' : 'ק"מ בהקלטה'}</small></div><div><div class="num" id="recT">${recTime()}</div><small id="recTs">${rec.off ? 'מושהית' : 'שעות'}</small></div></div>
      <div class="navacts recacts"><button class="rep" data-act="report">${I.rep}<span>דיווח</span></button><button class="stop" data-act="recstop"><span>${rec.free ? 'סיום' : 'סיום ושמירה'}</span></button><button class="rep" data-act="recpause" aria-label="${rec.off ? 'המשך ההקלטה' : 'השהיית ההקלטה'}" aria-pressed="${!!rec.off}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${rec.off ? 'M8 5l11 7-11 7z' : 'M8 5v14M16 5v14'}"/></svg></button></div>
      <div class="two" style="margin-top:12px"><button class="btn2" data-act="goback">חזרה באותה דרך</button>${CAN_CAM ? '<button class="btn2" data-act="cam">צילום מהדרך</button>' : '<button class="btn2" data-act="here">איפה אני: נ"צ ושיתוף</button>'}</div>
      <p class="sub" style="margin:10px 0 0">המסך נשאר דולק בזמן ההקלטה. אם נועלים את הטלפון או עוברים לאפליקציה אחרת, ההקלטה נעצרת עד שחוזרים.</p><button class="btn2 quiet" data-act="recdrop">מחיקת ההקלטה בלי לשמור</button>`;
    snap('peek'); stripDraw();
  }
  function recIntro() {                              // the first time: what a recording is, in three lines
    cur = recIntro;
    view.innerHTML = backTo() + `<h2>הקלטת מסלול</h2>
      <ul class="facts"><li>מסעי שומרת את הדרך שאתם נוסעים בה, והופכת אותה למסלול.</li><li>לוחצים "מתחילים להקליט" ביציאה, ו"סיום ושמירה" בסוף. המסך נשאר דולק בזמן ההקלטה.</li>
      <li>המסלול נשמר במכשיר הזה בלבד. אפשר לנסוע בו שוב, או לשלוח אותו כקובץ.</li><li>זה עובד גם בלי קליטה: המיקום מגיע מלוויינים.</li></ul>
      <button class="cta" data-act="recgo">מתחילים להקליט</button>`;
    snap('half');
  }
  function record(free) {                            // free: simply driving, with no route. The way is kept by itself, and can be driven again
    if (state.rec) return recBar();
    startWatch(() => {
      state.rec = { free: free === true, pts: [], km: 0, t0: Date.now(), tick: setInterval(() => { const el = $('#recT'); if (el && state.rec) el.textContent = recTime(); }, 20000) };
      follow = true; $('#btnLocate').classList.add('on');
      awake(true); recFix(); recBar(); refreshData();
      toast(free === true ? 'נוסעים. הדרך נשמרת לבד. דרך צלחה.' : 'מקליטים. דרך צלחה.', 3200); if (free === true) map.easeTo({ center: state.pos, zoom: Math.max(14.5, map.getZoom()), duration: 900 }); gTick(true);
    });
  }
  function recFix() {                                // a point goes in when it is good enough and far enough from the last one
    const rec = state.rec, p = state.pos; if (rec && p) { const e = $('#recSpd'); if (e) e.textContent = Math.round((state.spd || 0) * 3.6); } if (!rec || !p || rec.off) return;
    if (state.acc != null && state.acc > 60) return; nsFree(rec);
    const last = rec.pts[rec.pts.length - 1], d = last ? hav(last, p) : 0;
    if (last && d < 5) return;
    rec.pts.push([p[0], p[1], state.alt]); rec.km += d / 1000;
    const el = $('#recKm'); if (el) el.textContent = rec.km.toFixed(1);
    if (rec.pts.length % 5 === 0 || rec.pts.length < 3) refreshData();
    if (rec.pts.length % 25 === 0) LS.set('masei.recdraft', { t0: rec.t0, pts: thin(rec.pts, 3000).map(q => [+q[0].toFixed(5), +q[1].toFixed(5), q[2] == null ? null : Math.round(q[2])]) });   // so a closed browser does not lose the drive
  }
  function recStop() {
    const rec = state.rec; if (!rec) return; state.rec = null; if (rec.leg) setLeg(null); if (pinP) tipHide(); clearInterval(rec.tick); LS.set('masei.recdraft', null);
    if (!(state.nav && state.nav.gps)) { awake(false); gAfter(false); }
    refreshData();
    const mine = state.pts.filter(x => x.rid === 'rec:' + rec.t0);
    if (rec.pts.length < 2) { if (mine.length) { mine.forEach(x => { delete x.rid; }); savePts(); } toast('לא נקלטו מספיק נקודות.'); return state.nav ? navBar() : home(); }
    if (makeRoute('x', 'x', rec.pts).km < 0.1 && !mine.length) { toast('ההקלטה קצרה מ-100 מטר, ולכן לא נשמרה.', 4200); return state.nav ? navBar() : home(); }
    const r = makeRoute('rec' + Date.now(), (rec.free ? 'נסיעה ' : 'הקלטה ') + new Date().toLocaleDateString('he-IL', { timeZone: TZ }), rec.pts);
    if (mine.length) { mine.forEach(x => { x.rid = r.id; }); savePts(); }
    const kept = addMine(r, rec.pts, true); refreshData();
    if (state.nav) return navBar();
    openRoute(r.id);
    toast(kept ? `נשמר במכשיר: ${r.km} ק"מ.` : `נוסף: ${r.km} ק"מ. המכשיר לא הצליח לשמור אותו, והוא יישאר עד שסוגרים את הדף.`);
  }
  // ---------- my routes: out to a file, or gone ----------
  function gpxOf(r) {
    const pts = r.src || r.flat.map(q => [q[0], q[1], null]);
    const w = ptsOf(r).map(({ x }) => `<wpt lat="${x.p[1]}" lon="${x.p[0]}"><name>${esc(x.name || 'נקודה')}</name>${x.note ? `<desc>${esc(x.note)}</desc>` : ''}</wpt>`).join('\n');
    return '<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Masei" xmlns="http://www.topografix.com/GPX/1/1">' + (w ? '\n' + w + '\n' : '') + '<trk><name>' + esc(r.name) + '</name><trkseg>\n' +
      pts.map(q => `<trkpt lat="${q[1]}" lon="${q[0]}">${q[2] != null ? `<ele>${q[2]}</ele>` : ''}</trkpt>`).join('\n') + '\n</trkseg></trk></gpx>\n';
  }
  // ---------- my things in one file: iPhones may clear what a browser keeps, and phones are replaced ----------
  const BK = [['mine', 'מסלול אחד', 'מסלולים'], ['pts', 'נקודה אחת', 'נקודות'], ['trips', 'נסיעה אחת ביומן', 'נסיעות ביומן']];
  function backupView(msg) {
    cur = () => backupView(msg); const n = BK.map(([k, a, b]) => [LS.arr('masei.' + k).length, a, b]).filter(x => x[0]);
    view.innerHTML = `<button class="back" data-act="home">› חזרה</button><h2>גיבוי לקובץ</h2>${msg ? `<p class="fit ok" role="status">${esc(msg)}</p>` : ''}<p class="lead2">מסעי שומרת את המסלולים והנקודות שלכם בטלפון בלבד. דפדפן יכול למחוק אותם, בעיקר באייפון. קובץ אחד שומר הכול.</p>
      <p class="note"><b>מה יש עכשיו:</b> ${n.length ? n.map(x => plural(x[0], x[1], x[2])).join(', ') : 'עוד אין מסלולים או נקודות משלכם'}.</p>
      <button class="cta" data-act="bkout"${n.length ? '' : ' disabled'}>שמירת גיבוי</button><button class="btn2" data-act="bkin">שחזור מקובץ</button><input type="file" id="bkFile" accept=".json,application/json" hidden>
      <p class="note">בשחזור רק מוסיפים מה שחסר. שום דבר בטלפון לא נמחק. תמונות, סרטונים והקלטות קול לא נכנסים לקובץ. הקובץ מכיל את המקומות ששמרתם, ולכן שומרים אותו אצלכם.</p>`;
    snap(wide() ? 'half' : 'full'); view.scrollTop = 0;
  }
  function backupOut() {
    const d = { masei: 1, v: APP_V, t: Date.now(), fav: favs() }; for (const [k] of BK) d[k] = LS.arr('masei.' + k);
    d.pts = d.pts.map(x => { const y = Object.assign({}, x); delete y.media; delete y.tok; delete y.key; return y; });
    const name = 'masei-backup-' + new Date().toLocaleDateString('en-CA', { timeZone: TZ }) + '.json', body = JSON.stringify(d); let f = null; try { f = new File([body], name, { type: 'application/json' }); } catch (e) { /* an old browser */ }
    LS.set('masei.bkAt', Date.now());
    if (IOS && f && navigator.canShare && navigator.canShare({ files: [f] })) return navigator.share({ files: [f] }).catch(() => { /* closed */ });
    const a = document.createElement('a'); a.href = URL.createObjectURL(f || new Blob([body], { type: 'application/json' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 8000); toast('הגיבוי נשמר בהורדות.');
  }
  async function backupIn(file) {
    let d = null; try { if (file.size < 3e7) d = JSON.parse(await file.text()); } catch (e) { d = null; } const L1 = v => Array.isArray(v) ? v.filter(x => x && typeof x === 'object' && !Array.isArray(x)) : [];
    if (!d || typeof d !== 'object' || d.masei !== 1) return toast('זה לא קובץ גיבוי של מסעי.', 5000);
    const add = { mine: L1(d.mine).filter(m => Array.isArray(m.pts) && m.pts.length > 1 && m.pts.length <= 5000 && m.pts.every(okP)), pts: L1(d.pts).filter(x => okP(x.p)), trips: L1(d.trips).filter(x => Number.isFinite(+x.t0)) }, was = {}, got = {};
    const idOf = (k, x) => k === 'trips' ? String(x.t0) : String(x.id || '');
    for (const [k] of BK) {
      const now = LS.arr('masei.' + k), have = new Set(now.map(x => idOf(k, x))), more = add[k].filter(x => { const id = idOf(k, x); if (!/^[\w.-]{1,60}$/.test(id) || have.has(id)) return false; have.add(id); return true; });
      was[k] = LS.get('masei.' + k, []); got[k] = more.length; if (!more.length) continue; const all = now.concat(more); LS.set('masei.' + k, all);
      if (LS.arr('masei.' + k).length !== all.length) { for (const q of Object.keys(was)) LS.set('masei.' + q, was[q]); return toast('אין במכשיר מספיק מקום לשחזור. שום דבר לא השתנה.', 6000); }
    }
    if (Array.isArray(d.fav)) LS.set('masei.fav', [...new Set(favs().concat(d.fav.filter(x => typeof x === 'string' && x.length <= 60)))].slice(0, 200));
    const n = BK.filter(([k]) => got[k]).map(([k, a, b]) => plural(got[k], a, b)); if (!n.length) return toast('כל מה שבקובץ כבר נמצא בטלפון.', 5000);
    LS.set('masei.bkMsg', 'שוחזרו: ' + n.join(', ') + '.'); location.hash = ''; location.reload();
  }
  function exportGpx(r) {
    if (!r || !r.mine) return;
    const name = (r.name.replace(/[\\/:*?"<>|]+/g, ' ').trim() || 'masei') + '.gpx';
    let f = null; try { f = new File([gpxOf(r)], name, { type: 'application/gpx+xml' }); } catch (e) { /* an old browser without File */ }
    if (f && navigator.canShare && navigator.canShare({ files: [f] })) return navigator.share({ files: [f], title: r.name }).catch(() => {});
    const a = document.createElement('a'); a.href = URL.createObjectURL(f || new Blob([gpxOf(r)], { type: 'application/gpx+xml' })); a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 8000);
  }
  let delArm = 0;
  function deleteMine(r, btn) {                       // two taps: the first one only asks
    if (!r || !r.mine) return;
    if (Date.now() - delArm > 4000) { delArm = Date.now(); btn.textContent = 'לוחצים שוב כדי למחוק'; btn.classList.add('danger'); return; }
    const left = state.pts.filter(x => x.rid === r.id); if (left.length) { left.forEach(x => { delete x.rid; }); savePts(); }
    delArm = 0; state.routes = state.routes.filter(x => x !== r); saveMine(); setSel(null); refreshData(); home(); toast(left.length ? 'המסלול נמחק מהמכשיר. הנקודות שלו נשארו בנקודות שלי.' : 'המסלול נמחק מהמכשיר.');
  }

  // ---------- maps for the field, kept on the device ----------
  const PACK_NAME = { relief: 'תבליט: צל על ההרים', contours: 'קווי גובה', parks: 'שמורות וגנים, הגבולות הרשמיים', base: 'מפת הארץ הכללית', r1: 'הצפון: הגליל, הגולן וחיפה', r2: 'השרון, השומרון והעמקים', r3: 'גוש דן, מודיעין ויריחו', r4: 'ירושלים, השפלה, חברון וים המלח', r5: 'הנגב, הערבה ואילת' };
  const mb = n => (n / 1048576).toFixed(n < 10485760 ? 1 : 0) + ' MB';
  const packOk = id => { const k = state.packs[id]; return !!(k && state.manifest && k.b === state.manifest.built); };
  let packBusy = {};
  function offlineView() {
    cur = offlineView;
    const srcs = (state.manifest && state.manifest.sources) || [], can = CAN_SAVE && srcs.length && srcs.every(x => x.enc !== 'b64json');
    const all = srcs.reduce((a, x) => a + (x.bytes || 0), 0), left = srcs.filter(x => !packOk(x.id));
    view.innerHTML = backTo() + `<h2>מפות בלי קליטה</h2>` + (!can
      ? `<p class="lead2">בתצוגה הזאת המפה נטענת מהרשת. שמירה במכשיר עובדת בכתובת של מסעי עצמה.</p>`
      : `${IOS && !STANDALONE ? '<p class="note warnbox"><b>באייפון, מפות שנשמרות מתוך ספארי עלולות להימחק אם לא פותחים את מסעי במשך שבוע.</b> כדי שיישארו: כפתור השיתוף, ואז "הוסף למסך הבית", ומאז פותחים את מסעי משם.</p>' : ''}<p class="sub">מורידים לפני שיוצאים, כשיש Wi-⁠Fi. מה שנשמר במכשיר עובד גם בלי קליטה. המפה הכללית נדרשת תמיד, ואחריה האזורים שנוסעים בהם. עם כל אזור נשמרת גם רשת הדרכים שלו, לתכנון מסלול בלי קליטה.</p>
      <ul class="list">${srcs.map(x => { const ok = packOk(x.id), busy = packBusy[x.id];
        return `<li><div class="row"><i class="ki${ok ? ' on' : ''}"><svg viewBox="0 0 24 24">${ok ? G.check : '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>'}</svg></i><span><b>${PACK_NAME[x.id] || esc(x.id)}</b><small id="pk-${esc(x.id)}">${busy != null ? 'מוריד… ' + busy + '%' : ok ? 'שמורה במכשיר · ' + mb(x.bytes) : mb(x.bytes)}</small></span>
          <button class="mini" data-pack="${esc(x.id)}" data-do="${ok ? 'del' : 'get'}"${busy != null ? ' disabled' : ''}>${ok ? 'מחיקה' : 'הורדה'}</button></div></li>`; }).join('')}</ul>
      ${left.length > 1 ? `<button class="cta" data-pack="*" data-do="get"${Object.keys(packBusy).length ? ' disabled' : ''}>הורדת כל הארץ · ${mb(left.reduce((a, x) => a + (x.bytes || 0), 0))}</button>` : left.length ? '' : `<p class="note">כל הארץ שמורה במכשיר: ${mb(all)}.</p>`}
      <p class="note">המפה נבנתה ב-${esc(String(state.manifest.built || '').slice(0, 10).split('-').reverse().join('.'))}. באייפון כדאי להוסיף את מסעי למסך הבית (שיתוף ← "הוסף למסך הבית"): כך המפות נשארות, והאפליקציה נפתחת גם בלי קליטה.</p>`);
    snap(wide() ? 'half' : 'full');
  }
  async function packFetch(x, quiet) {                       // one whole map file into the device's storage, with a running percentage
    if (packBusy[x.id] != null) return false;
    packBusy[x.id] = 0; if (cur === offlineView) offlineView();
    try {
      const r = await fetch(BASE + x.url, { cache: 'no-store' }); if (!r.ok) throw new Error('http ' + r.status);
      const total = +r.headers.get('content-length') || x.bytes || 0; let blob;
      if (r.body && r.body.getReader) {
        const rd = r.body.getReader(), parts = []; let got = 0;
        for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length;
          const pc = total ? Math.min(99, Math.round(got / total * 100)) : 0; if (pc !== packBusy[x.id]) { packBusy[x.id] = pc; const el = document.getElementById('pk-' + x.id); if (el) el.textContent = 'מוריד… ' + pc + '%'; } }
        blob = new Blob(parts, { type: 'application/octet-stream' });
      } else blob = await r.blob();
      if (x.bytes && blob.size !== x.bytes) throw new Error('size ' + blob.size);
      await packPut(BASE + x.url, state.manifest.built, blob);
      const mf = mapFiles[x.id]; if (mf) { mf.blob = blob; mf.buf = null; mf.ranges = false; }
      await graphKeep(x.id);                           // the region's road network first: "saved" also means that a route can be planned there without reception
      state.packs[x.id] = { b: state.manifest.built, n: blob.size }; LS.set('masei.packs', state.packs);
      return true;
    } catch (e) {
      if (!quiet) toast(/quota/i.test(String(e && e.name) + String(e && e.message)) ? 'אין מספיק מקום פנוי במכשיר למפה הזאת.' : 'ההורדה נעצרה. בודקים את הקליטה, ומנסים שוב.');
      return false;
    } finally { delete packBusy[x.id]; if (cur === offlineView) offlineView(); }
  }
  async function packAct(id, what) {
    const srcs = (state.manifest && state.manifest.sources) || [];
    if (what === 'del') { const x = srcs.find(q => q.id === id); if (!x) return; await packDel(BASE + x.url, state.packs[id] && state.packs[id].b);
      { const g = SNAP_OK && state.manifest.graph.bands.find(q => q.id === id); if (g) await packDel(BASE + g.url, state.manifest.built); } delete state.packs[id]; LS.set('masei.packs', state.packs); const mf = mapFiles[id]; if (mf) { mf.blob = null; mf.ranges = null; mf.first = null; } return offlineView(); }
    try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) { /* the browser decides */ }
    const want = id === '*' ? srcs.filter(q => !packOk(q.id)) : srcs.filter(q => q.id === id || (/^(relief|contours)$/.test(id) && /^(relief|contours)$/.test(q.id) && !packOk(q.id)) || ((q.id === 'base' || q.kind === 'parks') && !packOk(q.id)));   // the general map always comes along
    let ok = 0; for (const x of want) if (await packFetch(x)) ok++;
    if (ok && ok === want.length) toast(ok > 1 ? 'המפות שמורות במכשיר.' : 'המפה שמורה במכשיר.');
  }
  // Saved map files of an older build stay usable, and are replaced when the user downloads again; files whose record was lost are forgotten.
  if (CAN_SAVE) (async () => { try { const c = await caches.open(PACKS), keys = (await c.keys()).map(k => k.url); let ch = false;
    for (const x of (state.manifest && state.manifest.sources) || []) { const k = state.packs[x.id]; if (k && !keys.some(u => u === new URL(packKey(BASE + x.url, k.b), location.href).href)) { delete state.packs[x.id]; ch = true; } }
    if (ch) LS.set('masei.packs', state.packs);
    for (const u of keys) { const m = /\/map\/g\d+\.bin\?b=(.*)$/.exec(u); if (m && decodeURIComponent(m[1]) !== String(state.manifest.built || '')) c.delete(u); }      // road networks of an older map
    setTimeout(() => { if (navigator.onLine !== false) Object.keys(state.packs).forEach(id => { if (id !== 'base' && packOk(id)) graphKeep(id); });
      const pk = navigator.onLine !== false && ((state.manifest && state.manifest.sources) || []).find(x => x.kind === 'parks'); if (pk && packOk('base') && !packOk(pk.id)) packFetch(pk, true); }, 3000);          // regions saved before the planner followed roads, and regions whose kept road network is of an older build
  } catch (e) { /* storage is not reachable now */ } })();

  // ---------- the app shell, kept by a service worker so it opens without reception ----------
  const SW_OK = !FRAMED && !!navigator.serviceWorker && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1');
  if (SW_OK) navigator.serviceWorker.register('sw.js').then(reg => {
    state.sw = reg; navigator.serviceWorker.addEventListener('message', e => { const h = e.data && e.data.go; if (typeof h === 'string' && /^#(rescues|news|back)$/.test(h)) openLink(h); });
    const t0 = Date.now();
    // A new version that is ready when the app has just been opened is taken at once (one reload, once a session). Later on it waits for the user, so nothing changes in the middle of a drive.
    const apply = () => { try { if (sessionStorage.getItem('masei.upd')) return false; sessionStorage.setItem('masei.upd', '1'); } catch (e) { return false; }
      navigator.serviceWorker.addEventListener('controllerchange', () => location.reload(), { once: true }); reg.waiting.postMessage('skip'); return true; };
    const waiting = () => { if (!(reg.waiting && navigator.serviceWorker.controller)) return; state.update = true;
      if (!state.nav && !state.rec && Date.now() - t0 < 30000 && !/INPUT|TEXTAREA/.test((document.activeElement || {}).tagName || '') && apply()) return;
      if (!state.nav && !state.rec) toast('יש גרסה חדשה של מסעי. מעדכנים מתוך "על מסעי".', 6000); };
    waiting(); reg.addEventListener('updatefound', () => { const w = reg.installing; if (w) w.addEventListener('statechange', () => { if (w.state === 'installed') waiting(); }); });
  }).catch(() => { /* the app works without it, only not offline */ });
  function updateApp() {
    const reg = state.sw; if (!reg) return;
    if (reg.waiting) { navigator.serviceWorker.addEventListener('controllerchange', () => location.reload(), { once: true }); return reg.waiting.postMessage('skip'); }
    reg.update().then(() => toast(reg.installing || reg.waiting ? 'גרסה חדשה יורדת. עוד רגע אפשר לעדכן.' : 'זו הגרסה האחרונה.'), () => toast('אין קליטה כרגע. בודקים שוב כשיש.'));
  }

  { const b = document.getElementById('btnPin'); if (b) { b.innerHTML = I.pin; b.addEventListener('click', () => quickPt()); } }
  const onAct = e => {
    const t = e.target.closest('[data-act],[data-route],[data-rep],[data-edk],[data-stadd],[data-st],[data-repto],[data-repopen],[data-repdel],[data-what],[data-ppl],[data-go],[data-cat],[data-poi],[data-fuel],[data-near],[data-hnear],[data-tveh],[data-pack],[data-theme],[data-opt],[data-srcopt],[data-nusach],[data-pt],[data-me],[data-rt],[data-spot],[data-cat-id],[data-her],[data-pk],.check'); if (!t || t.disabled) return;
    if (REST.on && document.body.classList.contains('rest')) { const a = t.dataset.act; if (!(t.dataset.what || t.dataset.ppl || a === 'home' || a === 'rescue' || a === 'restlocate' || a === 'restback')) return; }   // on Shabbat only the emergency board answers
    if (t.dataset.catId) { state.rtScroll = view.scrollTop; return catOpen(t.dataset.catId); }
    if (t.dataset.spot) { const x = AL && AL.spots[+t.dataset.spot]; if (x) openPlace({ name: x.t, kind: 'danger', p: x.p, from: 'alerts' }); return; }
    if (t.dataset.rt) { state.rtTab = t.dataset.rt; state.rtScroll = 0; return routesView(); }
    if (t.dataset.me) { const [k, v] = t.dataset.me.split(':'), d = meDraft; if (!d) return; if (k === 'likes') d.likes = d.likes.includes(v) ? d.likes.filter(x => x !== v) : d.likes.concat([v]); else d[k] = +v; const y = view.scrollTop; meView(); view.scrollTop = y; return; }
    if (t.dataset.pt) return openPt(t.dataset.pt);
    if (VREC.mr && t.dataset.act !== 'voicestop' && t.dataset.act !== 'voicecancel') voiceStop(true);       // leaving the card ends the recording, and keeps it
    if (t.dataset.her) return openHer(t.dataset.her, false, cur === herView ? 'herlist' : cur === aroundView ? 'around' : state.trip && view.querySelector('[data-act=tripshare]') ? 'trip' : null);
    if (t.dataset.theme) { const m = cur === home; homeStay = m; setTheme(t.dataset.theme); if (m) { homeStay = true; return home(); } return settingsView(); }
    if (t.dataset.opt === 'person') { const y = view.scrollTop; state.opts.person = state.opts.person === false; LS.set('masei.opts', state.opts); settingsView(); view.scrollTop = y; if (state.opts.person && voNav()) voSeq(['n:d200', 'n:tr']); else say('בעוד 200 מטר, פנייה ימינה.', true); return; }
    if (t.dataset.opt === 'voice') { const y = view.scrollTop; state.opts.voice = !voiceOn(); LS.set('masei.opts', state.opts); settingsView(); view.scrollTop = y; if (voiceOn()) { if (!heVoice && voNav()) voSeq(['n:d200', 'n:tr']); else say('הנחיות בקול פועלות.', true); } return; }
    if (t.dataset.opt === 'repShare' && !regOk()) return regOpen(() => { if (regOk()) { state.opts.repShare = true; LS.set('masei.opts', state.opts); } reportView(); });
    if (t.dataset.opt === 'repShare') { state.opts.repShare = state.opts.repShare !== true; LS.set('masei.opts', state.opts); return reportView(); }
    if (t.dataset.srcopt) { const y = view.scrollTop, k = t.dataset.srcopt; setOpt(k, !state.opts[k]); sourcesView(); view.scrollTop = y; const b = view.querySelector(`[data-srcopt="${k}"]`); if (b) b.focus({ preventScroll: true }); return; }
    if (t.dataset.opt === 'users') { const y = view.scrollTop; state.opts.users = state.opts.users === false; LS.set('masei.opts', state.opts); usrDraw(); settingsView(); view.scrollTop = y; return; }
    if (t.dataset.opt === 'rideShare') { rideRead(); state.opts.rideShare = state.opts.rideShare !== true; LS.set('masei.opts', state.opts); return rideFb(true); }
    if (t.dataset.opt) { const y = view.scrollTop; setOpt(t.dataset.opt, !state.opts[t.dataset.opt]); settingsView(); view.scrollTop = y; return; }
    if (t.dataset.nusach) { LS.set('masei.nusach', t.dataset.nusach); return prayerView(); }
    const selR = () => state.routes.find(r => r.id === state.sel);
    if (t.dataset.pk) { const c = state.crew; if (!okCrew(c)) return; c.pk = Object.assign({}, c.pk || {}); if (c.pk[t.dataset.pk]) delete c.pk[t.dataset.pk]; else c.pk[t.dataset.pk] = 1; crewKeep(c); return crewStay(); }
    if (t.dataset.act && /^(goboard|go1|gopost|op(view|board|save|off)|crewpost|trippost|post(back|send|save|copy))$/.test(t.dataset.act)) return goAct(t.dataset.act, t);
    if (t.dataset.act && /^duel./.test(t.dataset.act)) return duelAct(t.dataset.act, t);
    if (t.dataset.act && /^crew/.test(t.dataset.act)) return crewAct(t.dataset.act, t);
    if (t.dataset.act && /^grp/.test(t.dataset.act)) return grpAct(t.dataset.act, t); if (t.dataset.act === 'freego') return freeGo();
    if (t.classList.contains('check')) return t.classList.toggle('on');
    if (t.dataset.route) { setSpot(null); return openRoute(t.dataset.route); }
    if (t.dataset.go) return go(results[+t.dataset.go]);
    if (t.dataset.pack) return packAct(t.dataset.pack, t.dataset.do);
    if (t.dataset.cat) { const i = +t.dataset.cat; return ensureIdx().then(() => IDX ? searchView(nearest(CATS[i][1], map.getCenter().toArray()), CATS[i][0] + ': הקרובים למרכז המפה', i) : toast('רשימת המקומות לא נטענה.')); }
    if (t.dataset.poi) { const a = selR().along[+t.dataset.poi]; return openPlace({ name: a[2], kind: a[1], p: [a[3], a[4]], from: 'route' }); }
    if (t.dataset.fuel) { const f = selR().fuel[t.dataset.fuel]; return openPlace({ name: f[0], kind: 'fuel', p: [f[2], f[3]], from: 'route' }); }
    if (t.dataset.hnear) { const n = homeNear[+t.dataset.hnear]; return n && openPlace({ name: n.name, kind: n.kind, p: n.p, x: n.x, from: 'home' }); }
    if (t.dataset.tveh) return tripVeh(t.dataset.tveh);
    if (t.dataset.near) { const n = nearList[+t.dataset.near]; return openPlace({ name: n.name, kind: n.kind, p: n.p, x: n.x, from: state.place && state.place.from }); }
    if (t.dataset.rep) return repAdd(t.dataset.rep);
    if (t.dataset.edk) return void edJoin(t.dataset.edk);
    if (t.dataset.stadd) { const r = selR(); if (!r || !STOP[t.dataset.stadd]) return; if (state.nav || state.rec) return toast('עצירות מתכננים לפני הנסיעה.'); state.pick = { rid: r.id, st: t.dataset.stadd }; setSpot(null); return pickBar(); }
    if (t.dataset.st) { [...document.querySelectorAll('#view [data-st]')].forEach(b => { const on = b === t && !b.classList.contains('on'); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); const on = $('#view [data-st].on'), m = $('#ptMin'); if (m) { m.closest('.minrow').hidden = !on || on.dataset.st === 'sleep'; if (on) m.value = STOP[on.dataset.st][2]; } return; }
    if (t.dataset.repto) { const k = repSet(state.repk, { kind: t.dataset.repto }); toast('הסוג שונה.', 2000); if (state.nav || state.rec) { stripSet(null); return state.nav ? navBar() : recBar(); } return k && repOpen(k, true); }
    if (t.dataset.repopen) return repOpen(t.dataset.repopen);
    if (t.dataset.repdel) { repDel(t.dataset.repdel); return reportView(); }
    if (t.dataset.what) { resc.what = t.dataset.what; [...$('#rWhat').children].forEach(b => b.classList.toggle('on', b === t)); return updRescue(); }
    if (t.dataset.ppl) { resc.people = +t.dataset.ppl; [...$('#rPpl').children].forEach(b => b.classList.toggle('on', b === t)); return updRescue(); }
    switch (t.dataset.act) {
      case 'home': setSpot(null); if (pmark) { pmark.remove(); pmark = null; } setSel(null); state.rec ? recBar() : home(); map.easeTo({ pitch: 0, bearing: 0 }); break;
      case 'route': setSpot(null); openRoute(state.sel, true); break;
      case 'navbar': setSpot(null); navBar(); break;
      case 'passyes': if (state.nav) { state.nav.pass = 1; openHer(t.dataset.id, true, 'navbar'); } break;
      case 'nearme': nearAsk(true); break;
      case 'around': setSpot(null); aroundView(); break;
      case 'aroundme': startWatch(() => { if (cur === aroundView) aroundView(); }); break;
      case 'results': setSpot(null); if (selRoute() && selRoute().cat) setSel(null); runSearch(); break;
      case 'legend': legendView(); break;
      case 'guide': guideView(); break;
      case 'sipur': sipurView(); break;
      case 'sipgo': { const r = selRoute(); if (r) { const p = pointAt(r, +t.dataset.s).p; setSpot(p); map.easeTo({ center: p, zoom: Math.max(map.getZoom(), 14.5), offset: off(), duration: 600 }); snap('half'); } break; }
      case 'sipcopy': (navigator.clipboard ? navigator.clipboard.writeText(state.sipTxt || '') : Promise.reject()).then(() => toast('סיפור הדרך הועתק.'), () => toast('ההעתקה חסומה כאן.')); break;
      case 'about': aboutView(); break;
      case 'licenses': licenseView(); break;
      case 'sources': sourcesView(); break;
      case 'rtgrules': rtgRules(); break;
      case 'coord': coordView(); break;
      case 'alerts': alertsView(); break;
      case 'install': installView(); break;
      case 'instx': LS.set('masei.instx', Date.now()); t.closest('.instc').remove(); break;
      case 'lochelp': locHelp(); break;
      case 'locretry': home(); locate(); break;
      case 'vo': { const k = t.dataset.v, on = voK === k; voStop(); if (!on) { const p = voPlay(k, () => document.querySelectorAll('[data-act=vo]').forEach(voDraw)); if (p) p.catch(() => { voK = ''; voDraw(t); toast('ההקלטה לא נפתחה. מנסים שוב כשיש קליטה.'); }); } voDraw(t); break; }
      case 'rfloop': state.rtF = Object.assign(RF(), { loop: RF().loop ? '' : '1' }); state.rtScroll = view.scrollTop; routesView(); break;
      case 'rfclear': state.rtF = null; state.rtScroll = 0; routesView(); break;
      case 'terms': termsView(); break;
      case 'copy': { const g = $('.grid .num').textContent.replace(/\s/g, '');
        (navigator.clipboard ? navigator.clipboard.writeText(g) : Promise.reject()).then(() => toast('הנ"צ הועתק: ' + g), () => toast('ההעתקה חסומה בתצוגה הזאת. אפשר לסמן את המספרים ולהעתיק.')); break; }
      case 'import': $('#gpxFile').click(); break;
      case 'record': if (state.rec || LS.get('masei.recHow', 0)) record(); else recIntro(); break;
      case 'recgo': LS.set('masei.recHow', 1); record(); break;
      case 'spots': if (selRoute() && selRoute().cat) setSel(null); setSpot(null); spotsView(); break;
      case 'spgo': spotGo(t.dataset.v); break;
      case 'spplay': spotPlay(t); break;
      case 'climbs': if (selRoute() && selRoute().cat) setSel(null); climbsView(); break;
      case 'catflip': catFlip(); break;
      case 'catkeep': catKeep(); break;
      case 'roadopen': roadOpen(state.place); break;
      case 'toentry': { const r = selRoute(); if (r) r.back = true; if (r) routeTo({ name: 'הכניסה ל' + r.name, title: 'הכניסה ל' + r.name, p: r.flat[0], q: '' }); break; }
      case 'herlist': setSpot(null); herView(); break;
      case 'her': openHer(state.her, true, state.herFrom); break;
      case 'herpt': { const h = HER && HER.by.get(state.her); if (h) openPlace({ name: h.n, kind: 'point', p: h.p, stay: true, from: 'her' }); break; }
      case 'routes': state.rtScroll = 0; routesView(); break;
      case 'rtonly': state.rtOnly = !state.rtOnly; routesView(); break;
      case 'me': meDraft = null; meView(); break;
      case 'mesave': if (meDraft && meDraft.exp && meDraft.veh) { state.me = { exp: meDraft.exp, veh: meDraft.veh, len: meDraft.len || 0, likes: meDraft.likes || [] }; LS.set('masei.me', state.me); meDraft = null; state.rtOnly = true; state.rtScroll = 0; routesView(); toast('נשמר. המסלולים מסוננים לפי מה שסימנתם.'); } break;
      case 'meclear': state.me = null; LS.set('masei.me', null); meDraft = null; state.rtOnly = false; meView(); break;
      case 'start': startView(); break;
      case 'demostart': { const r0 = state.routes.find(r => !r.cat && r.cat !== 'trail'); if (r0) { openRoute(r0.id); toast('זה מסלול לדוגמה. לוחצים "נסיעת הדגמה".', 5200); } else { state.rtScroll = 0; routesView(); toast('בוחרים מסלול, ואז "נסיעת הדגמה".', 5200); } break; }
      case 'allpts': ptsView(); break;
      case 'newpt': { const mineP = freshPos(120000), c = mineP ? state.pos : map.getCenter().toArray(); openPlace({ name: '', kind: 'point', p: [+c[0].toFixed(6), +c[1].toFixed(6)], form: true, stay: true, from: 'home' }); toast(mineP ? 'הנקודה היא המיקום שלכם.' : 'הנקודה היא מרכז המפה. אפשר גם להחזיק אצבע על כל מקום במפה.', 5200); break; }
      case 'ptform': if (state.place) { state.place.form = true; openPlace(state.place, true); const el = $('#ptName'); if (el) el.focus(); } break;
      case 'ptcancel': if (state.place) { state.place.form = false; openPlace(state.place, true); } break;
      case 'ptsave': { const pl = state.place; if (!pl) break; const name = ($('#ptName').value || '').trim().slice(0, 60), note = ($('#ptNote').value || '').trim().slice(0, 400);
        let x = pl.sid && state.pts.find(q => q.id === pl.sid);
        const fresh = !x;
        if (x) { x.name = name; x.note = note; } else { x = { id: 'p' + Date.now().toString(36), name, note, p: [+pl.p[0].toFixed(6), +pl.p[1].toFixed(6)], t: Date.now(), media: [] }; if (pl.rid && state.routes.find(q => q.id === pl.rid)) x.rid = pl.rid; state.pts.unshift(x); }
        if ($('#ptMin')) { const on = $('#view [data-st].on'), mn = Math.round(+$('#ptMin').value); if (on) { x.st = on.dataset.st; x.min = mn >= 0 && mn <= 600 ? mn : STOP[x.st][2]; if (!x.name) x.name = STOP[x.st][1]; } else { delete x.st; delete x.min; } }
        const kept = savePts(); pl.sid = x.id; pl.form = false; if (fresh && x.st && x.rid && pl.from === 'route' && state.routes.find(q => q.id === x.rid)) { setSpot(null); drawPts(); openRoute(x.rid, true); toast(kept ? 'העצירה נוספה ללוח הזמנים.' : 'במכשיר אין מקום לשמור את הנקודה.'); break; } pl.name = name || pl.name; if (pl.kind === 'point' || pl.kind === 'grid') pl.kind = 'mine'; openPlace(pl, true);
        toast(!kept ? 'במכשיר אין מקום לשמור את הנקודה.' : fresh && x.rid ? 'נשמר כנקודה במסלול.' : 'נשמר בנקודות שלי.'); break; }
      case 'ptroute': { const pl = state.place, x = pl && pl.sid && state.pts.find(q => q.id === pl.sid); if (!x) break;
        if (x.rid) { delete x.rid; toast('הנקודה יצאה מהמסלול, ונשארה בנקודות שלי.'); } else if (state.sel && state.routes.find(q => q.id === state.sel)) { x.rid = state.sel; toast('הנקודה נוספה למסלול.'); }
        savePts(); openPlace(pl, true); break; }
      case 'rtpt': { const r = selR(); if (!r) break; if (state.nav || state.rec) { toast('בזמן נסיעה או הקלטה שומרים נקודה בכפתור הסיכה.'); break; } state.pick = { rid: r.id }; setSpot(null); pickBar(); break; }
      case 'pickx': { if (state.pick && state.pick.rep) { const k = state.pick.rep; state.pick = null; repOpen(k, true); break; } const id = state.pick && state.pick.rid; state.pick = null; if (id && state.routes.find(q => q.id === id)) openRoute(id, true); else home(); break; }
      case 'ptdel': { const pl = state.place, x = pl && pl.sid && state.pts.find(q => q.id === pl.sid); if (!x) break;
        if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'לוחצים שוב כדי למחוק'; break; }
        if (x.pub && x.pub.id) { t.disabled = true; ptUnpub(x).then(k => { t.disabled = false; if (k) t.click(); else toast('הנקודה מוצגת גם לאחרים, ואין עכשיו חיבור לשרת כדי להסיר אותה שם. מנסים שוב כשיש קליטה.', 6500); }); break; }
        if (CAN_MEDIA && x.media) caches.open(MEDIA).then(c => x.media.forEach(m => c.delete(m.k))).catch(() => {});
        state.pts = state.pts.filter(q => q !== x); savePts(); setSpot(null); home(); toast('הנקודה נמחקה.'); break; }
      case 'ptmdel': { const pl = state.place, x = pl && pl.sid && state.pts.find(q => q.id === pl.sid), m = x && (x.media || []).find(q => q.k === t.dataset.k); if (!m) break;
        if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'בטוח? להסיר'; break; }
        x.media = x.media.filter(q => q !== m); if (m.n && x.pub) { x.pub.rm = (x.pub.rm || []).concat([m.n]); ptPush(x); } if (CAN_MEDIA) caches.open(MEDIA).then(c => c.delete(m.k)).catch(() => {}); savePts(); openPlace(pl, true); break; }
      case 'ptpub': pubView(); break;
      case 'pubto': { pubTo = t.dataset.id; const y = view.scrollTop, by = $('#pubBy'); if (by) LS.set('masei.nick', by.value.trim().slice(0, 30)); pubView(); view.scrollTop = y; break; }
      case 'ptpubok': case 'ptpubgo': { const pl = state.place, x = pl && state.pts.find(q => q.id === pl.sid); if (!x) break;
        if (t.dataset.act === 'ptpubok') { srvCount('pic'); const e = $('#pubBy'), by = (e ? e.value : (REG() || { name: '' }).name).trim().slice(0, 30); LS.set('masei.nick', by); x.pub = Object.assign({ by }, pubTo ? { trip: pubTo } : {}); }
        const tr = x.pub.trip; pl.form = false; openPlace(pl, true);
        ptPush(x).then(k => { toast(k ? (tr ? 'נוסף לטיול.' : x.pub && x.pub.hold ? 'נשלח, ומחכה לאישור.' : 'נשלח לאישור. עד אז זה רק אצלכם. תודה.') : k === null ? 'השרת לא קיבל את הנקודה.' : 'אין קליטה עכשיו. הנקודה תישלח לבד כשתהיה.', 5600); if (k && tr) crewPull(tr).then(c => { if (state.crew && state.crew.id === tr) state.crew = c; }, () => {}); }); break; }
      case 'ptunpub': { const pl = state.place, x = pl && state.pts.find(q => q.id === pl.sid); if (!x) break; t.disabled = true; ptUnpub(x).then(k => { toast(k ? 'הנקודה הוסרה מהמפה של כולם. אצלכם היא נשארה.' : 'אין חיבור לשרת. מנסים שוב כשיש קליטה.', 5200); if (k) srvPull(true); ptRedraw(x); }); break; }
      case 'usr': openUsr(t.dataset.id); break;
      case 'howsend': sendText('מסעי: ניווט שטח 4X4', HOWTXT); break;
      case 'ptphoto': { const f = $('#ptFile'); if (f) f.click(); break; }
      case 'plan': planStart(); break;
      case 'edpick': planEnd(); edStart(null); break;
      case 'edit': { const r = selR(); if (r) edStart(r); break; }
      case 'edadd': edPick(); break;
      case 'edback': edView(); break;
      case 'edfar': edMode('far'); break;
      case 'edalt': edMode('alt'); break;
      case 'edcut0': edMode('cut0'); break;
      case 'edcut1': edMode('cut1'); break;
      case 'edcancel': { const E = edOf(); if (E && !E.busy) { E.mode = null; E.taps = []; edMarks([]); edView(); } break; }
      case 'edundo': edUndo(); break;
      case 'edrev': { const E = edOf(); if (E && E.parts) { const g = E.segs.slice().reverse(); edSet(turned(E.parts), 'הכיוון הוחלף.'); E.segs = g; E.last = null; edView(); } break; }
      case 'edflip': { const E = edOf(), l = E && E.last; if (l) edConnect(l.name, l.parts, !l.rev, l.base, true, l.front); break; }
      case 'edsave': edSaveView(); break;
      case 'eddone': edDone(); break;
      case 'stsend': { const r = selR(); if (!r) break; const text = stopsText(r); if (navigator.share && !FRAMED) navigator.share({ title: r.name, text }).catch(() => { /* closed */ }); else window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener'); break; }
      case 'planundo': planUndo(); break;
      case 'plansnap': planSnap(); break;
      case 'hershare': herShare(); break;
      case 'voicerec': voiceRec(); break;
      case 'voicestop': voiceStop(true); break;
      case 'voicecancel': voiceStop(false); break;
      case 'voicedel': if (state.her) voiceDel(state.her).then(voiceDraw); break;
      case 'voiceshare': voiceShare(); break;
      case 'voicetry': if (!heVoice) toast('במכשיר הזה לא מותקן קול בעברית.'); else { const h = HER && HER.by.get('hab3fd96'); say(h ? herSayText(h) : 'מחנה דן. ' + HSTORY.hab3fd96.say, true); } break;
      case 'trip': state.trip ? tripView(state.trip, state.tripFrom) : home(); break;
      case 'triplog': setSpot(null); tripLogView(); break;
      case 'tripopen': { const tr = tripList().find(x => x.id === t.dataset.id); if (tr) tripView(tr, 'log'); break; }
      case 'tripshare': tripShare(); break;
      case 'readymap': { const q = selR(), miss = q ? routePacks(q).filter(x => !packOk(x.id)) : []; if (!CAN_SAVE) { toast('הדפדפן הזה לא שומר מפות.'); break; } if (q && !miss.length) { toast('המפה של המסלול כבר שמורה במכשיר.'); break; } if (!readyBusy) toast(`מוריד את המפה של המסלול, ${mb(miss.reduce((a, x) => a + (x.bytes || 0), 0))}.`); readyMap(); break; }
      case 'tostops': { snap(wide() ? 'half' : 'full'); const h = $('#stopsH'); if (h) { view.scrollTop = h.offsetTop - view.offsetTop - 8; h.focus({ preventScroll: true }); } break; }
      case 'rtback': { const b = view.querySelector('.back'); b ? b.click() : home(); break; }
      case 'rtfav': { const q = selR(); if (!q) break; if (q.cat) { catKeep(); break; } const f = favs(), on = f.includes(q.id); LS.set('masei.fav', on ? f.filter(x => x !== q.id) : [q.id].concat(f).slice(0, 200)); rtTop(); toast(on ? 'הוסר מהמועדפים.' : 'נוסף למועדפים, בראש הרשימה.', 2400); break; }
      case 'turnround': { const q = selR(); if (!q) break; const base = q.name.replace(/ \(בכיוון ההפוך\)$/, ''), src = q.turned && q.of && state.routes.find(x => x.id === q.of); if (src) { dropTemp(); openRoute(src.id); break; } if (q.dest && SNAP_OK && !toBusy) {      // on real roads the way back is another way: a mirrored line would lead against the traffic
        const A = q.flat[0], Z = q.flat[q.flat.length - 1]; toBusy = true; toast('מחשב את הדרך חזרה…', 3000);
        wayTo([Z[0], Z[1]], [A[0], A[1]], { name: q.turned ? q.home || 'היעד' : 'נקודת ההתחלה', p: [A[0], A[1]], q: '' }, null, true).then(w => { if (!w || state.nav || state.rec) return; const o = w[0]; o.temp = true; dropTemp(); addMine(o, w[1], false); openRoute(o.id); toast('זאת הדרך חזרה, לפי כיווני הנסיעה בכבישים.', 3600); }).catch(() => {}).finally(() => { toBusy = false; }); break; }
      const o = flipRoute(q, 'tr' + Date.now().toString(36), base === q.name ? base.slice(0, 60) + ' (בכיוון ההפוך)' : base); if (!q.temp) o.of = q.id; openRoute(o.id); toast('הכיוון הוחלף. המסלול המקורי לא השתנה.', 3200); break; }
      case 'tellhome': tellHome(); break;
      case 'who': whoSet(t.dataset.v); break;
      case 'masa': masaSend(); break;
      case 'mtab': mtabSet(t.dataset.v); break;
      case 'tellus': sendTo('מסעי, גרסה ' + APP_V + '. מה עבד: \nמה לא: \nמה הייתי מוסיף: '); break;
      case 'hist': histGo(t.dataset.v); break;
      case 'histq': { const x = LS.arr('masei.recent').filter(q => typeof q.name === 'string' && okP(q.p))[+t.dataset.v]; if (x) go(x); break; }
      case 'histdel': LS.set('masei.hist', []); LS.set('masei.recent', []); keepSoon(500); homeStay = true; home(); toast('ההיסטוריה נוקתה.'); break;
      case 'keeptog': keepTog(); break;
      case 'keepno': { const q = REG(); if (q) LS.set('masei.reg', Object.assign(q, { keep: 0 })); homeStay = true; home(); break; }
      case 'duel': duelView(); break;
      case 'mis': misView(); break;
      case 'misgo': misGo(+t.dataset.v); break;
      case 'mispic': misShoot(); break;
      case 'nearduel': { const n = nearOn(), b = btOn(), v = t.dataset.v; duelOpen(duelCode([v, v.length === 6 ? (b || {}).id || '' : (n || {}).id || ''])); break; }
      case 'bthail': btAct(t.dataset.v, t.dataset.k); break; case 'btyes': btAct(t.dataset.v, 'yes'); break; case 'btno': btAct(t.dataset.v, 'no'); break; case 'bthide': btAct(t.dataset.v, 'hide'); break;
      case 'near': nearView(); nearTick(true); break;
      case 'nearon': nearStart(); break;
      case 'nearoff': nearStop(); nearView(); break;
      case 'nearhail': nearAct(t.dataset.v, { k: +t.dataset.k }, 'נשלח. כשיענו, מסעי תגיד לכם.'); break;
      case 'nearyes': nearAct(t.dataset.v, { a: 1 }, 'יופי. עכשיו רואים זה את זה.'); break;
      case 'nearno': nearAct(t.dataset.v, { a: 0 }); break;
      case 'nearhide': { const id = t.dataset.v, li = t.closest('.nrow'); t.outerHTML = `<p class="nwait">לא תראו זה את זה יותר, גם בנסיעות הבאות.</p><div class="two"><button class="btn2" data-act="nearblk" data-v="${id}">להסתיר</button><button class="btn2 danger" data-act="nearblk" data-v="${id}" data-k="1">להסתיר ולדווח</button></div>`; if (li) li.scrollIntoView({ block: 'nearest' }); break; }
      case 'nearblk': nearAct(t.dataset.v, t.dataset.k ? { block: 1, rep: 1 } : { block: 1 }, 'הוסתר.'); break;
      case 'nearsee': { const x = nrL.find(q => q.id === t.dataset.v); if (x) { snap('peek'); map.flyTo({ center: x.p, zoom: Math.max(14, map.getZoom()), duration: 900 }); if (state.nav) state.nav.free = true; } break; }
      case 'neargo': { const x = nrL.find(q => q.id === t.dataset.v); if (x) { if (state.nav || state.rec) { toast('קודם מסיימים או עוצרים את הנסיעה. בינתיים הם על המפה.', 4600); snap('peek'); map.flyTo({ center: x.p, zoom: 14.5 }); if (state.nav) state.nav.free = true; } else openPlace({ name: 'הרכב של ' + (x.n || 'השכנים'), kind: 'point', p: x.p, from: 'near' }); } break; }
      case 'nearinv': sendText('מסעי', 'מהיום אפשר להגיד שלום לרכב שנוסע לידכם בשטח, ולעצור יחד לקפה. רק מי שהדליק נראה.\n\n' + APP_URL + '\n\nמסעי · ניווט השטח של עמותת ידיעת דרך ישראל'); break;
      case 'live': liveView(); break;
      case 'livego': liveGo(); break;
      case 'livesend': { const l = liveOn(); if (l) masaSend(l.id); break; }
      case 'livestop': liveStop(); if (state.nav) navBar(); else liveView(); break;
      case 'backhome': { const x = thSaid(); LS.set('masei.thsaid', null); pushBack(0); srvCount('back'); if (cur === home) { homeStay = true; home(); } if (!state.trip && x) { sendText('סיימנו', 'סיימנו את הנסיעה והכול בסדר. ' + x.n + '.'); break; } } sendText('סיימנו', 'סיימנו את הנסיעה והכול בסדר. ' + (state.trip ? state.trip.name + ', ' + fmtKm(state.trip.km) + ' ק"מ.' : '')); break;
      case 'thsend': { const q = selRoute(); if (q && TH && TH.rid === q.id) { thRead(); if (TH.back <= TH.dep) { homeMsgView(); break; } LS.set('masei.thsaid', { back: +TH.back, t: Date.now(), n: String(q.name).slice(0, 80) }); pushBack(+TH.back); sendText('להודיע בבית', thText(q)); } break; }
      case 'rename': renameView(); break;
      case 'rensave': { const q = selR(), v = (($('#rnIn') || {}).value || '').trim().slice(0, 60); if (!q || !q.mine) break; if (!v) { toast('כותבים שם.'); break; } q.name = v; const k = saveMine(); refreshData(); openRoute(q.id, true); toast(k ? 'השם נשמר.' : 'במכשיר אין מקום לשמור.', 2400); break; }
      case 'goback': goBack(t); break;
      case 'here': hereView(); break; case 'see': seeView(); break; case 'seeon': seeOn(t.dataset.v); break; case 'join': joinView(); break; case 'etashare': etaShare(); break;
      case 'heresend': if (state.pos) sendText('המיקום שלי', hereTxt()); break;
      case 'herecopy': (navigator.clipboard && state.pos ? navigator.clipboard.writeText(hereTxt()) : Promise.reject()).then(() => toast('המיקום הועתק.', 2400), () => toast('ההעתקה חסומה כאן.')); break;
      case 'navresume': navResume(); break;
      case 'navdrop': { const d = navLeft(); LS.set('masei.navdraft', null); if (d && Array.isArray(d.tr) && d.tr.length > 5 && d.tr.every(okP) && +d.t0) { const tr = { id: 't' + d.t0, t0: +d.t0, min: Math.max(1, Math.round((d.t - d.t0) / 60000)), km: +(lenOf([d.tr]) / 1000).toFixed(1), rid: String(d.rid || ''), name: d.name, her: [], mov: 0, cov: 0, veh: '' }; trkKeep(tr.id, d.tr); tripKeep(tr); tripView(tr, 'home'); toast('הנסיעה נשמרה, עד המקום שבו נקטעה.', 4200); } else home(); break; }
      case 'recpause': { const q = state.rec; if (!q) break; if (q.off) { q.lost = (q.lost || 0) + Date.now() - q.off; q.off = 0; recFix(); toast('ממשיכים להקליט.', 2200); } else { q.off = Date.now(); toast('ההקלטה מושהית. לוחצים שוב כדי להמשיך.', 3200); } recBar(); break; }
      case 'recdrop': { if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'לוחצים שוב כדי למחוק את ההקלטה'; break; } const q = state.rec; if (!q) break; q.pts = []; recStop(); break; }
      case 'trailkeep': { const q = trkRoute(state.trip); if (q) { openRoute(q.id); toast('נשמר במסלולים שלי, כמו שנסעתם.', 4200); } break; }
      case 'trailsend': { const q = trkRoute(state.trip); if (q) { openRoute(q.id); routeShareLink(); } break; }
      case 'trkoff': { const g = state.trip && trkOf(state.trip.id), q = state.trip && state.routes.find(x => x.id === state.trip.rid), o = g && q && trkCmp(g, q).out[+t.dataset.v]; if (o) { snap('half'); map.easeTo({ center: [g[o.i][0], g[o.i][1]], zoom: 15, offset: off(), duration: 600 }); } break; }
      case 'tripgo': { const x = tripList().find(q => q.id === t.dataset.v); if (x) tripView(x, 'log'); break; }
      case 'cam': camOpen(); break;
      case 'camshare': camShare(t.dataset.v); break;
      case 'tripdel': { if (!t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'לוחצים שוב כדי למחוק'; break; } const g = state.trip; if (!g) break; LS.set('masei.trips', tripList().filter(x => x.id !== g.id)); LS.set('masei.tracks', trks().filter(x => x.id !== g.id)); droveSet(null); state.trip = null; tripList().length ? tripLogView() : home(); toast('הנסיעה נמחקה מהיומן.', 2400); break; }
      case 'recentdel': LS.set('masei.recent', []); keepSoon(500); searchView([], ''); break;
      case 'ptmove': { const x = state.place && state.pts.find(q => q.id === state.place.sid); if (!x) break; state.pick = { pt: x.id }; pickBar(); break; }
      case 'backup': backupView(); break;
      case 'bkout': backupOut(); break;
      case 'bkin': $('#bkFile').click(); break;
      case 'readyloc': locate(); setTimeout(readyDraw, 2500); setTimeout(readyDraw, 7000); break;
      case 'readyinstall': if (installEvt) { const ev = installEvt; installEvt = null; try { ev.prompt(); } catch (e) { /* the browser took it back */ } readyDraw(); if (cur === installView) home(); } break;
      case 'plandone': planDone(); break;
      case 'planback': planBar(); break;
      case 'plansave': planSave(); break;
      case 'planexit': { const pl = state.plan; if (pl && (pl.ed ? pl.ed.hist.length > 0 : pl.pts.length > 1) && !t.dataset.sure) { t.dataset.sure = 1; t.textContent = 'בלי לשמור?'; break; } planEnd(); home(); break; }
      case 'climbsours': state.climbHard = 'ours'; climbsView(); break;
      case 'climbsall': state.climbHard = ''; climbsView(); break;
      case 'climbshard': state.climbHard = 'hard'; climbsView(); break;
      case 'recstop': recStop(); break;
      case 'rescuego': { const e = $('#rWhat'); if (e) { snap(wide() ? 'half' : 'full'); view.scrollTo({ top: e.offsetTop - 44, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); } break; }
      case 'rescueloc': startWatch(() => { if (cur === rescueView) updRescue(); }, true); toast('מחפש את המיקום…', 4000); break;
      case 'report': state.pinRep = null; reportView(); break;
      case 'pinsave': pinSave(); break; case 'pinname': pinName(t.dataset.v); break; case 'pingo': pinGo(); break; case 'nsgo': nsGo(); break; case 'nslater': nsLater(); break; case 'later': laterView(); break; case 'push': pushView(t.dataset.v || 'x'); break; case 'pushset': pushSet(t.dataset.v); break; case 'pushback': { const f = pushFrom; pushFrom = null; typeof f === 'function' && !/pushView|regView/.test(String(f)) ? f() : home(); break; } case 'pushtry': pushTry(); break; case 'gsign': gSign(); break; case 'goff': gOff(t); break; case 'laterin': laterIn(t.dataset.v); break; case 'laterdel': LS.set('masei.later', []); laterView(); break;
      case 'news': setSpot(null); newsView(); break; case 'newsgo': newsGo(+t.dataset.v); break; case 'newsshare': newsShare(); break; case 'thmore': thMore(); break; case 'trippic': tripPic(); break;
      case 'pinrep': state.pinRep = pinP && pinP.p; tipHide(); reportView(); break;
      case 'recback': recBar(); break;
      case 'repyes': repVote(state.repk, 1); state.nav ? navBar() : repOpen(state.repk, true); break;
      case 'repno': repVote(state.repk, 0); state.nav ? navBar() : state.sel ? openRoute(state.sel, true) : home(); break;
      case 'repkind': repKind(); break;
      case 'repway': case 'rephigh': repVote(state.repk, 1, t.dataset.act.slice(3)); state.nav ? navBar() : repOpen(state.repk, true); break;
      case 'repfx': { const x = repFind(state.repk); if (x) repOpen(repSet(state.repk, { fx: x.fx ? 0 : 1 }), true); break; }
      case 'repsay': repSay(t); break;
      case 'stripfx': if (state.strip) { const k = repSet(state.strip.k, { fx: 1 }); stripSet({ t: 'new', k }, 7000); } break;
      case 'stripway': if (state.strip) repVote(state.strip.k, 1, 'way'); break;
      case 'wildback': wildBack(); break;
      case 'ridefb': rideFb(); break; case 'ridesend': rideSend(t); break; case 'ridedel': rideDel(); break; case 'ridewhy': RFB.why = RFB.why === t.dataset.v ? '' : t.dataset.v; rideRead(); rideFb(true); break; case 'rideme': rideRead(); RFB.me = !RFB.me; rideFb(true); break; case 'rideback': tripView(state.trip, state.tripFrom); break;
      case 'repback': repOpen(state.repk, true); break;
      case 'repdel': repDel(state.repk); state.nav ? navBar() : state.rec ? recBar() : state.sel ? openRoute(state.sel, true) : home(); break;
      case 'repshare1': { const x = repFind(state.repk); if (!x) break; if (!x.sh && !regOk()) { const k0 = state.repk; regOpen(() => { if (regOk()) repSet(k0, { sh: 1 }); repOpen(k0, true); }); break; } if (x.sh) { LS.set('masei.repdel', LS.arr('masei.repdel').concat([{ id: x.id, tok: x.tok }]).slice(-60)); x.sh = 0; delete x.up; x.id = hex(5); x.tok = hex(16); repSave(); repFlush(); repOpen(repKey(x), true); } else { const k = repSet(state.repk, { sh: 1 }); if (k) repOpen(k, true); } break; }
      case 'repmove': { if (!repFind(state.repk)) break; state.pick = { rep: state.repk }; pickBar(); break; }
      case 'stripdel': if (state.strip) repDel(state.strip.k); break;
      case 'stripfix': if (state.strip) { state.repk = state.strip.k; clearTimeout(stripT); repKind(); } break;
      case 'offgo': offerGo(); break;
      case 'offno': { const n = state.nav; if (n) { const q = state.strip && state.strip.t; if (q === 'join' || q === 'wild') { n.noBack = true; if (!n.main) setLeg(null); } n.offer = null; n.reT = Date.now() + (n.r.dest ? 0 : 120000); } stripSet(null); break; }
      case 'altgo': altGo(+t.dataset.i); break;
      case 'altstay': setLeg(null); navBar(); break;
      case 'altsnav': altsNav(); break;
      case 'stripyes': if (state.strip) repVote(state.strip.k, 1); break;
      case 'stripno': if (state.strip) repVote(state.strip.k, 0); break;
      case 'farto': { const n = state.nav; if (!n) break; const r = n.r; stripSet(null); stopNav(false); if (r.cat) r.back = true; routeTo({ name: 'הכניסה ל' + r.name, title: 'הכניסה ל' + r.name, p: r.flat[0], q: '' }); break; }
      case 'navall': { const n = state.nav; if (!n) break; n.free = true; n.freeT = Date.now(); const b = $('#navCtr'); if (b) b.hidden = false; map.fitBounds(n.main && state.dep && state.dep.b || n.r.bbox, { padding: navPad(), bearing: 0, pitch: 0, duration: 700, maxZoom: 15 }); break; }
      case 'navmute': { state.opts.voice = !voiceOn(); LS.set('masei.opts', state.opts); if (!voiceOn()) { try { speechSynthesis.cancel(); } catch (e) { /* no speech here */ } } navFabs(); toast(voiceOn() ? 'ההנחיות בקול פועלות.' : 'ההנחיות בקול מושתקות.', 2200); break; }
      case 'rescue': srvCount('sos'); rescueView(); break;
      case 'restlocate': locate(); break;
      case 'restback': REST.emg = false; setSpot(null); restCheck(); break;
      case 'demo': startNav(selR()); break;
      case 'tour': voicePrime(); tourGo(selR()); break;
      case 'firstdrive': { voicePrime(); Promise.all([ensurePh(), ensureSt(), ensureHer()]).then(() => { const r = state.routes.find(x => !x.mine && !x.cat && /רמון/.test(x.name) && tourStops(x).length > 3) || firstRoute(); if (r && !state.nav && !state.rec) { setSel(r.id); tourGo(r); } }); break; }
      case 'wxget': wxGet(state.sel); break;
      case 'gonow': case 'go': if (FRAMED) toast(NO_GPS + ' כאן אפשר לראות נסיעת הדגמה.'); else { voicePrime(); startGpsNav(selR()); } break;
      case 'tipopen': { const e = $('#navCard'); clearTimeout(tipT); const on = !e.classList.contains('open'); e.classList.toggle('open', on); t.setAttribute('aria-expanded', on); if (!on) tipHide(); break; }
      case 'tipx': tipHide(); break;
      case 'steps': stepsView(); break;
      case 'stepk': stepK = t.dataset.k; stepsView(); break;
      case 'stepgo': { const n = state.nav; if (!n) break; const at = pointAt(n.r, +t.dataset.s), a = n.r.flat[at.i], b = n.r.flat[at.i + 1] || a; navBar(); n.free = true; n.freeT = Date.now(); navFabs(); setSpot(at.p); map.easeTo({ center: at.p, zoom: 16, pitch: 30, bearing: bearing(a, b) || 0, duration: 800, padding: navPad() }); break; }
      case 'leggo': { const d = state.dep; if (d && d.L) { voicePrime(); startGpsNav(d.r, d.L); } break; }
      case 'legskip': { const d = state.dep; if (d) { voicePrime(); setLeg(null); startGpsNav(d.r, true); } break; }
      case 'legjoin': { const d = state.dep; if (d) { setLeg(null); legView(d.r, !!t.dataset.j); } break; }
      case 'recenter': { const n = state.nav; if (n) { n.free = false; t.hidden = true; setSpot(null); navFix(); } break; }
      case 'gpx': exportGpx(selR()); break;
      case 'rlink': routeShareLink(); break;
      case 'flt': fltView(); break;
      case 'fltback': fltN() ? fltShow() : (document.body.classList.add('searching'), runSearch()); break;
      case 'fltgo': fltShow(); break;
      case 'fltclr': { const inV = cur === fltView; state.flt = flt0(); inV ? fltView() : runSearch(); break; }
      case 'fltk': case 'fltw': case 'fltd': case 'fltf': case 'fltg': case 'fltr': { const F = state.flt, v = t.dataset.v, a = t.dataset.act, tog = (l, x) => l.includes(x) ? l.filter(z => z !== x) : l.concat([x]); delete F.ks; delete F.at; if (a === 'fltk') F.k = tog(F.k, +v); else if (a === 'fltf') F.f = tog(F.f, v); else if (a === 'fltd') F.d = +v; else if (a === 'fltg') F.g = v; else if (a === 'fltr') F.r = v; else F.w = v; fltView(); break; }
      case 'stories': storiesView(); break;
      case 'rescues': rescuesView(''); break;
      case 'tkw': tkDo({ a: 'say', k: t.dataset.v }); break; case 'tksend': tkSend(); break; case 'tkdel': tkDo({ a: 'del', i: t.dataset.v }, 'נמחק.'); break; case 'tkrep': tkDo({ a: 'rep', i: t.dataset.v }, 'תודה. ההודעה הוסתרה, ומנהל יבדוק אותה.'); break; case 'tkreg': { const n = callN; regOpen(() => callOpen(n)); break; }
      case 'job': jobView(); break; case 'invgo': if (state.place) invGo(state.place); break; case 'jobst': jobMark(t.dataset.v, t); break; case 'jobend': LS.set('masei.job', null); toast('הפרטים נמחקו מהטלפון.'); home(); break; case 'jobtold': setTimeout(() => { jobSet({ told: 1 }); if (cur === jobView) jobView(true); }, 1500); break; case 'jobgo': { const J = jobGet(), p = J && (J.p || J.ap); if (p) openLink(`#p=${p[1]},${p[0]}&n=${encodeURIComponent('הרכב, קריאה ' + J.n)}`); break; }
      case 'callgo': stripSet(null); callOpen(t.dataset.v); break;
      case 'rswho': rescuesView(t.dataset.v); break;
      case 'rsmap': { const A = rsAll(), P = A.map(x => x.p); map.fitBounds([[Math.min(...P.map(p => p[0])), Math.min(...P.map(p => p[1]))], [Math.max(...P.map(p => p[0])), Math.max(...P.map(p => p[1]))]], { padding: wide() ? 60 : { top: 90, left: 40, right: 40, bottom: innerHeight * 0.5 }, duration: 900 }); snap('half'); rsPins(A.concat(callsNow().a.filter(c => c.st !== 'done'))); break; }
      case 'stback': setSpot(null); storiesView(state.stId); break;
      case 'sttrail': storiesView(t.dataset.v); break;
      case 'stgo': ensureIdx().then(() => { document.body.classList.remove('searching'); stGo(t.dataset.v); }); break;
      case 'stbeen': { const v = t.dataset.v, b = been(); LS.set('masei.been', b.includes(v) ? b.filter(x => x !== v) : b.concat([v])); t.setAttribute('aria-checked', String(!b.includes(v))); break; }
      case 'stmap': { const q = ST && ST.t.find(x => x.id === state.stId); if (!q) break; const P = q.s.map(i => ST.by.get(i).p); map.fitBounds([[Math.min(...P.map(p => p[0])), Math.min(...P.map(p => p[1]))], [Math.max(...P.map(p => p[0])), Math.max(...P.map(p => p[1]))]], { padding: wide() ? 60 : { top: 90, left: 40, right: 40, bottom: innerHeight * 0.5 }, duration: 900 }); snap('half'); stPins(q); break; }
      case 'reg': regOpen(); break;
      case 'regback': { regRead(); const b = regBack; regBack = null; typeof b === 'function' && b !== regView ? b() : home(); break; }
      case 'regset': regRead(); regD[t.dataset.k] = t.dataset.v; regView(); break;
      case 'regnews': regRead(); regD.news = regD.news ? 0 : 1; regView(); break;
      case 'regsend': regSend(); break;
      case 'regdel': regDel(t.dataset.v === '1'); break;
      case 'regmove': { const q = REG(); if (q) (navigator.clipboard ? navigator.clipboard.writeText(APP_URL + '#acc=' + q.id + '.' + q.tok) : Promise.reject()).then(() => toast('הקישור הועתק. שולחים אותו רק לעצמכם.', 4200), () => toast('ההעתקה חסומה כאן.')); break; }
      case 'reginok': if (regIn) { LS.set('masei.reg', Object.assign(regIn, { t: Date.now() })); LS.set('masei.nick', regIn.name); toast('הטלפון מחובר. שלום, ' + regIn.name + '.'); regIn = null; keepSync().then(n => { if (n) toast(`חזרו אליכם ${n} מסלולים ונקודות.`, 5200); }); } home(); break;
      case 'regpub': regOpen(() => pubView()); break;
      case 'read': readView(); break;
      case 'passopen': passOpen(); break;
      case 'passtrip': { const r = state.trip && state.routes.find(x => x.id === state.trip.rid); if (r) { openRoute(r.id); passOpen(); } break; }
      case 'passback': { const S = pf && pf.S; pf = null; S ? S.back() : home(); break; }
      case 'passset': if (pf) { pf[t.dataset.k] = t.dataset.k === 'm' ? t.dataset.v : +t.dataset.v; passView(); } break;
      case 'passob': if (pf) { const i = +t.dataset.v; pf.o = pf.o.includes(i) ? pf.o.filter(x => x !== i) : pf.o.concat(i).slice(-9); passView(); } break;
      case 'passsend': passSend(false); break;
      case 'passdel': passSend(true); break;
      case 'rate': if (state.place) rateSet(state.place, +t.dataset.v); break;
      case 'usrflag': { const u = state.place && state.place.u; if (!u) break; const pl = state.place; if (!regOk()) { regOpen(() => openPlace(pl, true)); break; } srvCall('/pt/flag', { id: u.id }).then(j => { LS.set('masei.flag', strs('masei.flag').concat([u.id]).slice(-300)); toast(j.off ? 'תודה. הנקודה ירדה מהמפה ומחכה לבדיקה.' : 'תודה. כששלושה רשומים יסמנו, הנקודה תרד.', 4600); if (state.place === pl) openPlace(pl, true); }).catch(() => toast('אין חיבור לשרת עכשיו. מנסים שוב אחר כך.')); break; }
      case 'fix': fixOpen(fixOfPlace(state.place)); break;
      case 'fixher': { const h = HER && state.place && HER.list.find(x => x.id === state.place.her); if (h) fixOpen({ what: 'מקום מהמקרא', name: h.h, p: h.p, detail: 'המקור שמוצג: ' + h.r }); break; }
      case 'fixroute': { const r = selR(); if (r) fixOpen({ what: 'מסלול', name: r.name, rid: r.id, p: r.flat[0], detail: `אורך ${fmtKm(r.km)} ק"מ. הנ"צ הוא של תחילת המסלול.` }); break; }
      case 'fixmiss': { const q = qEl.value.trim().slice(0, 80); if (q) { qEl.blur(); document.body.classList.remove('searching'); fixOpen({ what: 'חיפוש שלא מצא', name: q, k: 3, p: map.getCenter().toArray(), back: () => home() }); } break; }
      case 'rsfix': fixOpen({ rs: 1, what: 'מחלצים', name: t.dataset.n || 'המחלצים שלנו', k: +t.dataset.k || 0, to: '', who: state.rscId, back: () => rescuesView() }); break;
      case 'fixany': fixOpen({ what: 'כללי', name: 'מסעי', k: 4 }); break;
      case 'fixk': fixRead(); if (fixCtx) { fixCtx.k = Math.max(0, Math.min(FIX_KINDS.length - 1, +t.dataset.k || 0)); if (fixCtx.rs && fixCtx.k === 3 && !fixCtx.to && fixCtx.who) fixCtx.to = fixCtx.name; const y = view.scrollTop; fixView(); view.scrollTop = y; } break;
      case 'fixback': { const b = fixCtx && fixCtx.back; fixCtx = null; if (typeof b === 'function' && b !== fixView) b(); else home(); break; }
      case 'fixsend': fixSend(); break;
      case 'timesend': timeSend(); break;
      case 'cntoff': state.opts.count = state.opts.count === false; LS.set('masei.opts', state.opts); aboutView(); break;
      case 'fixmail': if (!fixCtx || !fixReady()) e.preventDefault(); else t.href = `mailto:${FIX_MAIL}?subject=${encodeURIComponent('מסעי: הצעת תיקון, ' + fixCtx.name.slice(0, 40))}&body=${encodeURIComponent(fixText())}`; break;
      case 'fixcopy': if (fixCtx && fixReady()) { const x = fixText(); (navigator.clipboard ? navigator.clipboard.writeText(x) : Promise.reject()).then(() => toast(`ההצעה הועתקה. מדביקים אותה במייל אל ${FIX_MAIL}.`, 6500), () => toast('ההעתקה חסומה בתצוגה הזאת.')); } break;
      case 'routeto': voicePrime(); routeTo(state.place); break;
      case 'sethome': setHome(state.place); break;
      case 'clearhome': LS.set('masei.home', null); toast('"הביתה" בוטל.'); if (state.place) openPlace(state.place, true); break;
      case 'gohome': goHome(); break;
      case 'keeproute': { const r = selR(); if (r && r.temp) { r.temp = false; toast(saveMine() ? 'המסלול נשמר במסלולים שלי.' : 'במכשיר אין מקום לשמור אותו.'); openRoute(r.id, true); } break; }
      case 'closeto': { dropTemp(); const c = state.routes.find(x => x.cat && x.back); if (c) { c.back = false; openRoute(c.id); } else { setSel(null); home(); } break; }
      case 'linkopen': {
        const raw = (($('#linkIn') || {}).value || '').trim(), m = /#((?:r|t|p|h|ln|trip|go)=[^\s#]{1,2700})/.exec(raw) || /^((?:r|t|p|h|ln|trip|go)=[^\s#]{1,2700})$/.exec(raw);
        if (!raw) { toast('מדביקים קודם את הקישור בשדה.'); break; }
        if (!m) { toast('לא נמצא כאן קישור של מסעי. קישור של מסעי מכיל את הסימן # ואחריו אותיות.', 5200); break; }
        if (!openLink('#' + m[1])) toast('הקישור לא נפתח. אפשר לבקש ממי ששלח אותו לשלוח שוב.', 5200);
        break; }
      case 'del': deleteMine(selR(), t); break;
      case 'offline': srvCount('maps'); offlineView(); break;
      case 'settings': settingsView(); break;
      case 'topicmap': topicFrom(t.dataset.v != null ? +t.dataset.v : null); break;
      case 'topic': { const v = t.dataset.v, a = topicsOn(); LS.set('masei.topics', a.includes(v) ? a.filter(x => x !== v) : a.concat([v])); topicF = null; topicDraw(); const y = view.scrollTop; settingsView(); view.scrollTop = y; break; }
      case 'optreset': state.opts = Object.assign({}, window.MAP_DEFAULTS); LS.set('masei.opts', state.opts); restyle(); usrDraw(); settingsView(); break;
      case 'prayer': prayerView(); break;
      case 'howto': howView(); break;
      case 'howok': LS.set('masei.how', 1); home(); break;
      case 'share': sharePlace(); break;
      case 'update': updateApp(); break;
      case 'stop': { const n = state.nav; if (n && n.gps && (n.sMax || 0) - n.s0 >= 500 && n.r.cum[n.r.cum.length - 1] - n.s > 300 && !(Date.now() - (n.stopT || 0) < 4000)) { n.stopT = Date.now(); t.innerHTML = '<span>לסיים?</span>'; buzz(20); toast('לסיום הנסיעה לוחצים שוב.', 3800); setTimeout(() => { if (t.isConnected) t.innerHTML = XI; }, 4000); break; } stopNav(false); break; }
    }
  };
  const onActSafe = e => { try { onAct(e); } catch (x) { failed('tap', x); } };
  view.addEventListener('click', onActSafe); ['#navFabs', '#navTop', '#navCard'].forEach(q => $(q).addEventListener('click', onActSafe));
  view.addEventListener('change', e => { const k = e.target.dataset && e.target.dataset.rf; if (!k) return; state.rtF = Object.assign(RF(), { [k]: e.target.value }); state.rtScroll = view.scrollTop; routesView(); const s = view.querySelector(`[data-rf=${k}]`); if (s) s.focus(); });
  view.addEventListener('toggle', e => { if (e.target.classList && e.target.classList.contains('rmore')) LS.set('masei.rmore', e.target.open ? 1 : 0); }, true);      // whoever opened "more about the route" finds it open next time
  view.addEventListener('change', e => { if (e.target.id === 'bkFile' && e.target.files[0]) backupIn(e.target.files[0]); });
  // On the low home board the wheel, or the keyboard moving on, opens the whole of it.
  { view.addEventListener('wheel', e => { if (sheet.classList.contains('low') && e.deltaY > 8) snap('full', 1); }, { passive: true });
    view.addEventListener('focusin', e => { const m = document.getElementById('homeMore'); if (m && m !== e.target && m.contains(e.target) && sheet.classList.contains('low') && e.target.matches(':focus-visible')) { snap('full'); e.target.scrollIntoView({ block: 'nearest' }); } }); }
  window.addEventListener('resize', () => { if (sheet.classList.contains('free') && innerWidth !== freeW) snap('half', 1); freeW = innerWidth; if (cur === home || document.body.classList.contains('onroute')) fitBoard(); });
  $('#rtTop').addEventListener('click', onActSafe); map.on('rotate', () => { $('#btnNorth').hidden = !wide() && Math.abs(map.getBearing()) < 1 && map.getPitch() < 1; }); $('#btnNorth').hidden = !wide();
  view.addEventListener('change', e => { if (e.target.id === 'gpxFile' && e.target.files[0]) importGpx(e.target.files[0]); });
  view.addEventListener('change', e => { const k = { thDep: 'dep', thBack: 'back' }[e.target.id]; if (!k || !TH) return; const d = new Date(e.target.value); if (isNaN(d)) return homeMsgView(); thSet(k, d); homeMsgView(); });
  view.addEventListener('change', e => { if (e.target.id !== 'depIn') return; const r = state.routes.find(x => x.id === state.sel); if (!r || !/^\d\d:\d\d$/.test(e.target.value)) return; const d = depAll(); d[r.id] = e.target.value; LS.set('masei.dep', Object.fromEntries(Object.entries(d).slice(-80))); openRoute(r.id, true); });
  view.addEventListener('input', e => { if (e.target.id === 'edQ') return edList(); if (e.target.id === 'rCar') { resc.car = e.target.value.slice(0, 60); LS.set('masei.car', resc.car); updRescue(); } });
  // One movement for the whole panel: it follows the finger from anywhere on it, slows down like a list, and stops where it stops. At the top the same movement goes on into the list.
  { let G = null, posNow = 0; const H = () => sheet.offsetHeight, vis = () => Math.round(innerHeight - sheet.getBoundingClientRect().top), calm = matchMedia('(prefers-reduced-motion: reduce)');
    const low0 = () => { const sab = parseFloat(getComputedStyle(sheet).paddingBottom) || 0; return sheet.classList.contains('peek') ? vis() : (state.nav || cur === recBar) ? (parseFloat(sheet.style.getPropertyValue('--dh')) || 190) + sab : (document.body.classList.contains('planning') ? 186 : 132) + sab; };
    const put = p => {                               // p: how much of the panel is seen; past its full height, how far the list is scrolled
      const max = G.max, h = Math.max(G.min, Math.min(max, p)); posNow = p < G.min ? G.min : p;
      sheet.style.transform = `translateY(${H() - h}px)`; const over = Math.max(0, p - max); if (over || G.over) view.scrollTop = over; G.over = over > 0;
      document.documentElement.style.setProperty('--bh', `calc(${Math.round(h)}px - var(--sab))`); document.body.classList.toggle('tall', h > innerHeight * 0.62);
    };
    const begin = () => { const h = vis(); G.min = low0(); G.max = H(); G.base = h >= G.max - 2 ? G.max + view.scrollTop : h; if (h < G.max - 2 && view.scrollTop) view.scrollTop = 0; sheet.className = 'half free moving'; document.body.classList.remove('menu'); G.on = 1; put(G.base); };
    const settle = () => {
      const h = Math.min(posNow, G.max), y = view.scrollTop; sheet.classList.remove('moving');
      if (h >= G.max - 34) { snap('full', 'fling'); view.scrollTop = y; userAt = { cur }; } else if (h <= G.min + 26) { snap('peek', 'fling'); userAt = { cur }; }
      else { sheet.className = 'half free'; sheet.style.setProperty('--sh', Math.round(h) + 'px'); userAt = { cur }; fitBoard(); }
      G = null;
    };
    let raf = 0; stopFling = () => { if (raf) { cancelAnimationFrame(raf); raf = 0; } G = null; };
    const fling = v => {
      if (calm.matches || Math.abs(v) < 0.12) return settle(); let t0 = performance.now(); v = Math.max(-4, Math.min(4, v));
      const go = t => { const dt = Math.min(40, t - t0); t0 = t; if (!G) return; let p = posNow + v * dt; const top = G.max + Math.max(0, view.scrollHeight - G.max + 28); if (p >= top) { p = top; v = 0; } if (p <= G.min) { p = G.min; v = 0; } put(p); v *= Math.pow(0.9965, dt); if (Math.abs(v) < 0.05) { raf = 0; return settle(); } raf = requestAnimationFrame(go); };
      raf = requestAnimationFrame(t => { t0 = t; go(t); });
    };
    const own = e => e.closest && e.closest('.profile,input[type=range],textarea,select,[data-own],.maplibregl-canvas');
    const start = (x, y, t, grab) => { const run = !!raf; if (raf) { cancelAnimationFrame(raf); raf = 0; const g = G; G = null; G = { x, y, on: 1, min: g.min, max: g.max, base: posNow, over: g.over, tr: [[performance.now(), y]], run }; return; } G = { x, y, grab, on: 0, tr: [[performance.now(), y]] }; };
    const move = (x, y) => {                         // true when the movement is the panel's
      if (!G) return false; const dx = x - G.x, dy = y - G.y;
      if (!G.on) {
        if (Math.abs(dx) > Math.abs(dy) * 1.2 && !G.grab) { G = null; return false; } if (Math.abs(dy) < (G.grab ? 3 : 1)) return false;
        const full = vis() >= H() - 2; if (full && !G.grab && (view.scrollTop > 0 || dy < 0)) { G = null; return false; }      // open to the top: the list is scrolled by the phone itself
        G.y = y; begin(); return true;
      }
      G.tr.push([performance.now(), y]); if (G.tr.length > 8) G.tr.shift(); put(G.base + G.y - y); return true;
    };
    const end = () => { if (!G) return false; if (!G.on) { G = null; return false; } const now = performance.now(), a = G.tr.filter((q, i) => now - q[0] < 110 || i >= G.tr.length - 3 && now - G.tr[G.tr.length - 1][0] < 90), f = a[0], l = a[a.length - 1]; fling(a.length > 1 && l[0] > f[0] ? (f[1] - l[1]) / (l[0] - f[0]) : 0); return true; };
    sheet.addEventListener('touchstart', e => { if (wide() || e.touches.length !== 1) { if (G && G.on && !raf) settle(); return; } if (own(e.target)) return; const c = e.touches[0]; start(c.clientX, c.clientY, 0, !!e.target.closest('#grab')); }, { passive: true });
    sheet.addEventListener('touchmove', e => { if (!G || e.touches.length !== 1) return; const c = e.touches[0]; if (move(c.clientX, c.clientY) && e.cancelable) e.preventDefault(); }, { passive: false });
    sheet.addEventListener('touchend', () => end()); sheet.addEventListener('touchcancel', () => end());
    const g = $('#grab'); let md = 0, mv = 0;        // the handle: with a mouse too, and a tap on it opens and closes
    g.addEventListener('pointerdown', e => { mv = 0; md = 1; if (e.pointerType === 'mouse') { g.setPointerCapture(e.pointerId); start(e.clientX, e.clientY, 0, true); } g._y = e.clientY; });
    g.addEventListener('pointermove', e => { if (md && Math.abs(e.clientY - g._y) > 6) mv = 1; if (md && e.pointerType === 'mouse') move(e.clientX, e.clientY); });
    g.addEventListener('pointerup', e => { if (!md) return; md = 0; if (e.pointerType === 'mouse' && end()) return; if (!mv) { const h = vis(); snap(h > H() - 40 ? 'half' : 'full', 1); } });
    g.addEventListener('pointercancel', () => { md = 0; });
  }
  $('#btnZoomIn').onclick = () => map.zoomIn(); $('#btnZoomOut').onclick = () => map.zoomOut();
  $('#btnNorth').onclick = () => map.easeTo({ bearing: 0, pitch: 0 });
  $('#btnLocate').onclick = () => { if (follow && freshPos(60000) && !state.plan && !state.pick && !state.nav && !state.rec) return hereView(); locate(); };
  function restyle() { map.setStyle(style(), { diff: false }); map.once('styledata', () => setSel(state.sel)); }
  function applyTheme(h) {                           // h: morning, day, sunset or night. The screen itself has two looks, light and dark; the map has four
    if (h === state.hour) return;
    const t = themeOf(h), same = t === state.theme; state.hour = h; state.theme = t; MASEI_HOUR(h); document.body.classList.remove('day', 'night'); document.body.classList.add(t); $('#emb').src = emblem();
    if (same) return restyle();
    restyle(); if (state.rec) return;
    const typed = [...view.querySelectorAll('input[id]:not([type=file]),textarea[id]')].map(e => [e.id, e.value]), y = view.scrollTop; cur();       // what was being written stays, and so does the place in the page
    for (const [id, v] of typed) { const e = document.getElementById(id); if (e && view.contains(e)) e.value = v; } view.scrollTop = y;
  }
  function setTheme(pref) { state.pref = pref; state.auto = pref === 'auto'; LS.set('masei.themePref', pref); applyTheme(hourOf(pref)); }
  setInterval(() => { if (state.pref === 'auto') applyTheme(sunHour()); }, 60 * 1000);
  // ---------- the car's screen (0.26): inside the Android app, the car shows this same page, and only its map. The list of routes, the turns, the hour of arrival and the
  // buttons are drawn by the car itself, from the short messages that are sent here. The same routes, the same roads, the same rules: nothing about the drive is worked out twice.
  let carBox = [0, 0, 0, 0], carSim = null, carTm = 0, carK = '', carSeen = [];
  const carPost = m => { try { CAR.post(m); } catch (e) { /* the car is gone */ } };
  function carPad(drive) { const [l, t, r, b] = carBox, h = innerHeight - t - b; return { left: l + 24, right: r + 24, top: t + Math.round(drive ? h * 0.42 : 30), bottom: b + (drive ? 20 : 30) }; }
  function carToast(m) { if (!state.nav) carPost({ t: 'toast', text: String(m).slice(0, 160) }); }
  const carWord = s => String(s == null ? '' : s).replace(/<[^>]*>/g, '').replace(/&#?\w+;/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 120);
  function carNav(dist, text, rot, left, off) {
    const n = state.nav; if (!n) return; const t = n.r.turns.find(x => x.s > n.s + 4), mins = n.gps && !(n.off > 300) && left != null ? etaMin(n) : null;
    const m = { t: 'nav', d: dist == null ? null : Math.round(dist), text: carWord(text), a: rot == null ? null : Math.round(rot), left: left == null ? null : Math.round(left), min: mins == null ? null : Math.max(0, Math.round(mins)), off: !!off, turn: !off && t ? t.k || 'turn' : '', name: carWord(n.r.dest ? n.r.dest.name : n.main ? 'תחילת המסלול' : n.r.name), then: n.main ? carWord(n.main.name) : '', sim: !!carSim }, k = JSON.stringify(m);
    if (k === carK) return; carK = k; carPost(m);
  }
  function carEnd(done) { carK = ''; if (carSim) { clearInterval(carSim); carSim = null; } carPost({ t: 'end', done }); }
  function carHello() { const r = REST.on; carPost({ t: 'ready', v: APP_V, terms: LS.get('masei.terms', 0) === TERMS_V, rest: r ? { title: $('#restT').textContent, text: $('#restP').textContent } : null, map: !!state.manifest, voice: voiceOn(), driving: !!state.nav, w: innerWidth, h: innerHeight }); }
  const carRow = r => { const me = state.pos && freshPos(600000) ? state.pos : null, d = me ? Math.min(hav(me, r.flat[0]), project(r, me, null).d) / 1000 : null; return { id: r.id, name: carWord(r.name), km: +r.km.toFixed(1), min: r.eta ? Math.round(r.eta / 60) : r.movH ? Math.round(r.movH * 60) : null, away: d == null ? null : +d.toFixed(1), mine: !!r.mine, mil: r.zones && r.zones.mil >= 0.3 ? +r.zones.mil.toFixed(1) : 0, p: [r.flat[0][0], r.flat[0][1]] }; };
  function carList() {
    const out = [], last = LS.obj('masei.last'), ok = r => r && r.cat !== 'trail' && !r.temp && !r.bike && r.flat.length > 1, all = state.routes.filter(ok).map(carRow).sort((a, b) => (a.away == null ? 1e9 : a.away) - (b.away == null ? 1e9 : b.away)), d = navLeft();
    if (d) out.push({ id: 'draft', name: carWord(d.name), tag: 'להמשיך את הנסיעה שנקטעה' });
    if (Date.now() - (+last.t || 0) < 24 * 36e5) { if (last.to && okP(last.to.p)) out.push({ id: 'last', name: carWord(last.to.name), tag: 'פתוח בטלפון', p: last.to.p }); else { const r = all.find(x => x.id === last.id); if (r) out.push({ ...r, tag: 'פתוח בטלפון' }); } }
    carPost({ t: 'list', items: out.concat(all.filter(x => !out.some(y => y.id === x.id))).slice(0, 40) });
  }
  async function carFind(q) {
    await Promise.all([ensureIdx(), ensureStreets(), ensureHer()].map(p => Promise.resolve(p).catch(() => 0))); if (/\d/.test(q)) await Promise.resolve(ensureHouses()).catch(() => 0);
    const me = freshPos(600000) ? state.pos : null; carSeen = find(String(q).slice(0, 80)).filter(x => x.kind === 'route' || okP(x.p)).slice(0, 12);
    carPost({ t: 'found', q, items: carSeen.map((x, i) => x.kind === 'route' ? { ...carRow(state.routes.find(r => r.id === x.id)), sub: 'מסלול' } : { id: 'f' + i, name: carWord(dn(x.name, x.kind)), sub: carWord(x.sub || KHE[x.kind] || ''), p: [x.p[0], x.p[1]], away: me ? +(hav(me, x.p) / 1000).toFixed(1) : null }) });
  }
  function carRoute(id) { const r = state.routes.find(x => x.id === id); if (!r) return null; if (!state.nav) { setSel(r.id); map.fitBounds(r.bbox, { padding: pad(), duration: 0, maxZoom: 14, bearing: 0, pitch: 0 }); } return r; }
  const carHere = () => new Promise(res => { if (freshPos(60000)) return res(true); const t = setTimeout(() => res(freshPos(600000)), 25000); startWatch(() => { clearTimeout(t); res(true); }, true); });
  async function carGo(m) {
    if (state.nav) stopNav(false); carPost({ t: 'busy', on: true }); let r = null, L = null;
    try {
      if (REST.on) return carHello();
      if (m.sim && m.id) { r = carRoute(m.id); if (!r) return carPost({ t: 'fail', text: 'המסלול לא נמצא.' }); let i = 0; while (i < r.flat.length - 2 && r.gapSeg.slice(i, i + 6).some(Boolean)) i++; return carDrive(r, r.cum[i]); }
      if (!await carHere() || !inMap(state.pos)) return carPost({ t: 'fail', text: state.pos && !inMap(state.pos) ? 'המיקום הוא מחוץ למפה של מסעי, שמכסה את ישראל.' : 'עוד אין קליטת GPS. מנסים שוב תחת שמיים פתוחים.' });
      if (m.id === 'draft') return navResume();
      let to = m.p ? { name: m.name || 'היעד', p: m.p, q: '' } : m.id === 'last' ? LS.obj('masei.last').to : /^f\d+$/.test(m.id || '') && carSeen[+m.id.slice(1)] ? { name: carSeen[+m.id.slice(1)].name, p: carSeen[+m.id.slice(1)].p, q: '' } : null;
      const from = [+state.pos[0].toFixed(6), +state.pos[1].toFixed(6)];
      if (to) {
        if (hav(from, to.p) < 150) return carPost({ t: 'fail', text: 'אתם כבר כאן.' });
        const g = await wayTo(from, [+to.p[0], +to.p[1]], { name: String(to.name).slice(0, 80), p: [+to.p[0], +to.p[1]], q: to.q || '' }, null, false); if (!g) return carPost({ t: 'fail', text: 'לא נמצאה דרך לשם במפה, או שמפת האזור עוד לא נשמרה בטלפון.' });
        dropTemp(); r = g[0]; r.temp = true; addMine(r, g[1], false); if (m.sim) return carDrive(r, 0); return startGpsNav(r, true);
      }
      r = carRoute(m.id); if (!r) return carPost({ t: 'fail', text: 'המסלול לא נמצא.' });
      if (project(r, state.pos, null).d > 300) { const g = await wayTo(from, [r.flat[0][0], r.flat[0][1]], { name: 'תחילת המסלול: ' + r.name, p: [r.flat[0][0], r.flat[0][1]], q: '' }).catch(() => null); if (g) { L = g[0]; study(L); } else carPost({ t: 'toast', text: 'הדרך אל תחילת המסלול לא חושבה. החץ מראה את הכיוון.' }); }
      startGpsNav(r, L || true);
    } catch (e) { carPost({ t: 'fail', text: 'המסלול לא נפתח. מנסים שוב.' }); } finally { carPost({ t: 'busy', on: false }); }
  }
  // The simulated drive that Google asks of every navigation app: the same guidance, fed by a clock along the line in place of the satellites.
  function carDrive(r, s0) {
    let s = s0; const total = r.cum[r.cum.length - 1], fix = () => { const a = pointAt(r, s), b = pointAt(r, Math.min(total, s + 12)); onFix({ coords: { longitude: a.p[0], latitude: a.p[1], accuracy: 5, altitude: null, speed: 14, heading: s + 1 < total ? bearing(a.p, b.p) : null } }); };
    clearInterval(carSim); carSim = setInterval(() => { s = Math.min(total, s + 14); fix(); }, 1000); fix(); if (watchId == null) watchId = -1; startGpsNav(r, true);
  }
  function carDo(m) {
    if (!m || typeof m !== 'object') return;
    switch (m.c) {
      case 'hello': return carHello();
      case 'list': return carList();
      case 'find': return void carFind(m.q || '');
      case 'show': return void carRoute(m.id);
      case 'again': { const b = document.body; b.style.opacity = '.99'; map.resize(); setTimeout(() => { b.style.opacity = ''; map.triggerRepaint(); if (state.nav) navFix(); }, 250); return; }      // back from another app: everything is drawn anew
      case 'go': return void carGo(m);
      case 'stop': return stopNav(false);
      case 'mute': state.opts.voice = !m.on; LS.set('masei.opts', state.opts); return carHello();
      case 'dark': return setTheme(m.on ? 'night' : 'day');
      case 'box': carBox = [m.l * innerWidth, m.t * innerHeight, m.r * innerWidth, m.b * innerHeight].map(x => Math.max(0, Math.round(+x || 0)));      // shares of the screen: a car and a page do not count pixels alike
        if (state.nav) navFix(); return;
      case 'zoom': map.zoomTo(map.getZoom() + (m.by > 0 ? 1 : -1), { duration: 0 }); if (state.nav) { state.nav.z = map.getZoom(); state.nav.zu = true; } return;
      case 'scale': map.jumpTo({ zoom: map.getZoom() + Math.log2(Math.max(0.2, Math.min(5, m.by || 1))) }); if (state.nav) state.nav.free = true; return;
      case 'pan': map.panBy([(m.x || 0) * innerWidth, (m.y || 0) * innerHeight], { duration: 0 }); if (state.nav) state.nav.free = true; return;
      case 'center': if (state.nav) { state.nav.free = false; state.nav.zu = false; state.nav.z = 15.5; navFix(); } else if (inMap(state.pos)) map.jumpTo({ center: state.pos, zoom: Math.max(12, map.getZoom()), padding: carPad() }); return;
    }
  }
  if (CAR) {
    document.body.classList.add('incar'); const osm = document.createElement('div'); osm.id = 'carOsm'; osm.textContent = '© OpenStreetMap'; document.body.append(osm);
    CAR.on(carDo); setInterval(() => { const k = REST.on ? 1 : 0; if (k !== carTm) { carTm = k; carHello(); } }, 5000);
    window.addEventListener('storage', e => { if (e.key === 'masei.terms') carHello(); if (e.key === 'masei.mine' && !state.nav) location.reload(); });      // agreed, or saved, on the phone in the meantime
  }
  $('#btnMenu').onclick = openMenu;
  $('#btnLayers').onclick = () => { if (!state.nav && !state.rec && !state.plan && !state.pick) settingsView(); };
  function setOpt(k, v) { state.opts[k] = v; LS.set('masei.opts', state.opts); restyle(); }
  $('#btnAbout').onclick = () => { if (!state.nav && !document.body.classList.contains('rest')) aboutView(); };
  $('#emb').src = emblem();
  const st = $('#status'); let loadT = null; const tilesIn = () => { try { return Object.keys(map.getStyle().sources).every(k => /^(relief|contours)$/.test(k) || map.isSourceLoaded(k)); } catch (e) { return true; } };      // the relief is an extra: a piece of it that is late does not hold the word on the screen
  if (!manifest) { st.textContent = 'בלי שכבת מפה: מחכים לקובץ הנתונים'; st.hidden = false; } else {
    // a region's map file can take a few seconds the first time: say so instead of showing an empty map
    map.on('dataloading', () => { if (!loadT) loadT = setTimeout(() => { if (!tilesIn()) { st.textContent = 'טוען את מפת האזור…'; st.hidden = false; } }, 700); });
    map.on('idle', () => { clearTimeout(loadT); loadT = null; st.hidden = true; });
    map.on('sourcedata', () => { if (!st.hidden && tilesIn()) { st.hidden = true; clearTimeout(loadT); loadT = null; } });      // a map that keeps moving is never idle: the word goes when the pieces are here
  }
  const hello = () => { /* the first-visit tips now sit on the home screen itself ("פעם ראשונה כאן?"), so nothing pops up over the map */ };
  if (LS.get('masei.terms', 0) !== TERMS_V) {
    $('#first').hidden = false; gGate();
    $('#btnTerms').onclick = () => { const box = $('#termsFull'), open = box.hidden; if (open && !box.innerHTML) box.innerHTML = termsHTML(); box.hidden = !open; $('#btnTerms').setAttribute('aria-expanded', String(open)); $('#btnTerms').textContent = open ? 'סגירת התקנון המלא' : 'לתקנון המלא'; if (open) box.focus(); };
    $('#btnAgree').onclick = () => { LS.set('masei.terms', TERMS_V); LS.set('masei.termsAt', new Date().toISOString()); $('#first').hidden = true; hello(); if (location.hash) setTimeout(openLink, 300); };
  } else setTimeout(hello, 1800);
  home(); { const m = LS.get('masei.bkMsg', null); if (typeof m === 'string') { LS.set('masei.bkMsg', null); backupView(m.slice(0, 200)); } }
  ensureIdx(); ensureHer();
  try { map.fitBounds([[34.2, 29.9], [35.9, 32.2]], { padding: pad(), duration: 0 }); lookAt = map.getCenter().toArray(); } catch (e) { /* the first view stays as the map was made */ }
  // A link opens as soon as the map knows its layers, and does not wait until every tile of the country has come down: with a weak signal that took half a minute, and whoever got a link saw only the general home screen (31.12.2026, 0.36).
  if (/^#(?:g|t|r|ln|trip|go|duel|p|h|q|routes|climbs|reg|near|trips|start)(?:[=&]|$)/.test(location.hash) && ($('#first') || {}).hidden && !document.body.classList.contains('rest')) {
    const now = /^#(?:g|trip|duel|reg|near|trips|start)(?:[=&]|$)/.test(location.hash); view.innerHTML = '<h2>פותחים את מה ששלחו לכם…</h2><p class="sub">עוד רגע.</p>'; cur = home;
    const go = () => { if (hashDone === location.hash || state.nav || state.rec) return; const w = location.hash; let ok = false; try { ok = openLink(); } catch (e) { console.warn('link', e); return; } if (ok) hashDone = w || location.hash; else home(); }; if (now) setTimeout(go, 50); else { map.once('style.load', () => setTimeout(go, 120)); map.once('load', () => setTimeout(go, 200)); setTimeout(go, 6000); }
  } else map.once('load', () => { if (location.hash) setTimeout(() => { if (location.hash !== hashDone) openLink(); }, 400); });
  $('#topicBar').addEventListener('click', e => { if (e.target.closest('[data-topic]')) topicOff(); }); if (topicsOn().length) topicDraw();
  booted = true; if (state.bootErr) setTimeout(() => toast('חלק ממה ששמור במכשיר לא נטען הפעם. שום דבר לא נמחק: סוגרים את מסעי ופותחים שוב.', 9000), 1500);
  if (state.bootErr || LS.get('masei.booterr', 0)) { LS.set('masei.booterr', 0); setTimeout(() => srvCount('err-boot'), 6000); } drawPts(); usrDraw(); callDraw(); setInterval(() => { srvPull(); callDraw(); thTick(); if (state.nav && state.nav.gps || state.rec) callAhead(); }, 60000); map.on('moveend', usrDraw); if (cur === home) nearAuto(); setTimeout(() => { srvPull(); cntOpen(); cntFlush(); rideFlush(); regTouch(); pushTouch(); }, 4000); window.addEventListener('online', () => { setTimeout(srvPull, 1500); setTimeout(jobTick, 2000); }); if (jobGet()) setTimeout(jobTick, 6000);
  { const b = $('#btnEmg'); if (b) b.onclick = () => { REST.emg = true; $('#rest').hidden = true; restView(); };
    restCheck(); setInterval(restCheck, 20000); if (CAR) { startWatch(); carHello(); } document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') restCheck(); });
    if (window.__masei) { window.__masei.rest = ms => { const r = restAt(new Date(ms)); return r ? [+r.end, r.sat] : null; }; window.__masei.redraw = () => { if (cur === home) home(); }; window.__masei.flip = () => setTheme(state.theme === 'day' ? 'night' : 'day'); window.__masei.hour = sunHour; window.__masei.backup = { put: backupIn, get: backupOut }; window.__masei.pic = crewPic; window.__masei.redrawCur = () => { if (cur) cur(); }; ensureSteep(); window.__masei.steep = steepLine; window.__masei.graph = i => (SNAP_OK ? graphBand(i) : Promise.resolve(false)); window.__masei.link = { pack: linkPack, unpack: linkUnpack, text: routeLinkText, line: linkLine }; window.__masei.addr = { find: findAddr, streets: () => STR, houses: () => HOU, home: getHome, load: () => ensureStreets().then(ensureHouses) }; window.__masei.restNext = ms => { const r = restNext(new Date(ms)); return r ? [+r.start, +r.end, r.sat] : null; }; } }
  if (!FRAMED && !LS.get('masei.herHint', 0)) {
    const hint = () => {
      if (LS.get('masei.herHint', 0)) return map.off('idle', hint);
      if (cur !== home || state.nav || state.rec || !$('#first').hidden || !$('#toast').hidden || state.opts.her === false || performance.now() < 15000) return;
      let seen = 0; try { seen = map.queryRenderedFeatures({ layers: ['her-0', 'her-1', 'her-2', 'her-3'].filter(l => map.getLayer(l)) }).length; } catch (e) { /* the style is changing */ }
      if (!seen) return;
      LS.set('masei.herHint', 1); map.off('idle', hint); toast('הסימנים החומים במפה הם מקומות מהמקרא. נוגעים בסימן, ורואים את הפסוק.', 7000);
    };
    map.on('idle', hint);
  }
  // for the build tool (tools/catalog_attrs.py): the catalogue's attributes are worked out by this same code
  window.__masei.catAttrs = async () => { await Promise.all([ensureTerrain(), ensureIdx(), ensureCat()]);
    return CAT.map(it => { const r = catRoute(it); analyse(r); enrichAny(r); const a = attrsOf(r); return { id: it.id, a: { max: a.max, graded: a.graded, solid: a.solid, mil: a.mil, res: a.res, near: a.near, has: a.has } }; }); };
  view.addEventListener('change', e => { if (e.target && e.target.id === 'ptFile' && e.target.files[0] && state.place) ptAddFile(state.place, e.target.files[0]); });
  ensureTerrain().then(() => { studyAll(); if (state.routes.some(r => r.mine)) ensureIdx().then(studyAll); });
})();
