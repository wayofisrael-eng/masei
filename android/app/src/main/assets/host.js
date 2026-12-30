// What a page inside an app does not get from Android's web view, given by the app itself: the position, the Hebrew voice, sharing, and a screen that stays lit.
// Put in before the page's own code, and only on Masei's own address.
(() => {
  'use strict';
  const P = window.MaseiPort; if (!P || window.top !== window.self) return;
  const post = m => P.postMessage(JSON.stringify(m)), def = (o, k, v) => { try { Object.defineProperty(o, k, { value: v, configurable: true }); } catch (e) { /* the page goes on without it */ } };
  let doIt = null, wait = [], perm = '__PERM__', voice = false, seq = 0; const watch = new Map(), permL = [];
  P.onmessage = e => { let m; try { m = JSON.parse(e.data); } catch (x) { return; }
    if (m.k === 'gps') { const p = { coords: { latitude: m.lat, longitude: m.lon, accuracy: m.acc, altitude: m.alt == null ? null : m.alt, altitudeAccuracy: null, heading: m.hdg == null ? null : m.hdg, speed: m.spd == null ? null : m.spd }, timestamp: m.time }; for (const [id, w] of [...watch]) { if (w.once) watch.delete(id); w.ok(p); } idle(); return; }
    if (m.k === 'gpsErr') { for (const [id, w] of [...watch]) { if (w.once || m.code === 1) watch.delete(id); if (w.no) w.no({ code: m.code, message: '', PERMISSION_DENIED: 1, POSITION_UNAVAILABLE: 2, TIMEOUT: 3 }); } idle(); return; }
    if (m.k === 'perm') { perm = m.v; permL.forEach(q => { q.state = perm; if (q.onchange) q.onchange(); }); return; }
    if (m.k === 'voice') { voice = m.ok; vl.forEach(f => f()); return; }
    if (m.k === 'spoke') { SS.speaking = false; const u = cur; cur = null; if (u && u.onend) u.onend(); return; }
    if (m.k === 'bt') { if (window.MaseiHost.onBt) window.MaseiHost.onBt(m); return; }
    if (doIt) doIt(m); else wait.push(m); };
  window.MaseiHost = { car: __CAR__, android: true, bt: __BT__, onBt: null, post, on(f) { doIt = f; wait.splice(0).forEach(f); } };
  // the position
  const idle = () => { if (!watch.size) post({ t: 'gps', on: false }); };
  const add = (ok, no, once) => { const id = ++seq; watch.set(id, { ok, no, once }); post({ t: 'gps', on: true }); return id; };
  def(navigator, 'geolocation', { watchPosition: (ok, no) => add(ok, no, false), getCurrentPosition: (ok, no) => { add(ok, no, true); }, clearWatch: id => { watch.delete(id); idle(); } });
  const q0 = navigator.permissions && navigator.permissions.query ? navigator.permissions.query.bind(navigator.permissions) : null;
  def(navigator, 'permissions', { query: d => { if (d && d.name === 'geolocation') { const q = { state: perm, onchange: null, addEventListener(t, f) { q.onchange = f; } }; permL.push(q); return Promise.resolve(q); } return q0 ? q0(d) : Promise.reject(new TypeError('no')); } });
  // the voice
  let cur = null; const vl = [];
  class U { constructor(t) { this.text = String(t || ''); this.lang = 'he-IL'; this.rate = 1; this.volume = 1; this.onend = null; } }
  const SS = { speaking: false, pending: false, paused: false, getVoices: () => voice ? [{ lang: 'he-IL', name: 'Android', default: true, localService: true, voiceURI: 'android' }] : [], addEventListener(t, f) { if (t === 'voiceschanged') vl.push(f); }, removeEventListener() {},
    speak(u) { if (!u.text.trim() || u.volume === 0) return; cur = u; SS.speaking = true; post({ t: 'say', text: u.text.slice(0, 600) }); }, cancel() { if (SS.speaking) post({ t: 'hush' }); SS.speaking = false; cur = null; }, pause() {}, resume() {} };
  def(window, 'speechSynthesis', SS); def(window, 'SpeechSynthesisUtterance', U); post({ t: 'voice?' });
  // a screen that stays lit
  def(navigator, 'wakeLock', { request: async () => { post({ t: 'awake', on: true }); return { addEventListener() {}, release: async () => { post({ t: 'awake', on: false }); } }; } });
  // sharing, and a file that the page hands over
  const b64 = f => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(',')[1] || ''); r.onerror = rej; r.readAsDataURL(f); });
  const files = async a => { const out = []; for (const f of a || []) out.push({ name: f.name || 'masei', type: f.type || 'application/octet-stream', b: await b64(f) }); return out; };
  const fit = d => !d || !d.files || [...d.files].reduce((s, f) => s + f.size, 0) < 2e7;
  def(navigator, 'canShare', fit);
  def(navigator, 'share', async d => { if (!fit(d)) throw new DOMException('big', 'NotAllowedError'); post({ t: 'share', title: d.title || '', text: [d.text, d.url].filter(Boolean).join('\n'), files: await files(d.files) }); });
  const click0 = HTMLAnchorElement.prototype.click, save = async a => { const r = await fetch(a.href), b = await r.blob(); post({ t: 'share', title: a.download, text: '', files: await files([new File([b], a.download, { type: b.type })]) }); };
  HTMLAnchorElement.prototype.click = function () { if (this.hasAttribute('download') && /^(blob|data):/.test(this.href)) { save(this); return; } click0.call(this); };
  document.addEventListener('click', e => { const a = e.target.closest && e.target.closest('a[download]'); if (a && /^(blob|data):/.test(a.href)) { e.preventDefault(); save(a); } }, true);
})();
