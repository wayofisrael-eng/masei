// Run in the browser, on the page of the app itself (the console, or an automation tool): compares every verse that the heritage
// layer shows with the same verse on Sefaria ("Miqra according to the Masorah"), read live from Sefaria's public API.
// The two sides are brought to one form first: no cantillation marks, a maqaf as a space, the divine name as ה', marks in one order.
// Nothing is written anywhere; the result is left in window.__sef = { done, total, same, diff: [...], err: [...] }.
(async () => {
  const R = window.__sef = { done: 0, total: 0, same: 0, diff: [], err: [], started: Date.now() };
  const j = await (await fetch('heritage.json', { cache: 'no-store' })).json();
  const P = j.places; R.total = P.length;
  const CANT = /[\u0591-\u05af\u05bd\u05bf\u05c3\u05c4\u05c5\u05c6\u034f\u200d\u2060]/g, MARK = /[\u05b0-\u05bc\u05c1\u05c2\u05c7]/g;
  const NAME = /^([ובכלמהש]{0,3})יהוה$/;
  const shem = s => s.split(' ').map(tok => {               // the four-letter name, with whatever stands before it, becomes ה'
    const m = NAME.exec(tok.replace(MARK, '')); if (!m) return tok;
    let k = m[1].length, i = 0;
    while (k) { i++; while (i < tok.length && !(tok[i] >= '\u05d0' && tok[i] <= '\u05ea')) i++; k--; }
    return tok.slice(0, i) + "ה'";
  }).join(' ');
  const form = s => shem(s.replace(CANT, '').replace(/\u05c0/g, ' ').replace(/\u05c7/g, '\u05b8').replace(/\u05ba/g, '\u05b9').replace(/\u05be/g, ' ').replace(/\s+/g, ' ').trim()).normalize('NFC');
  const plain = html => {                                    // Sefaria's markup: what is written but not read goes, what is read stays; section marks go
    const d = document.createElement('div'); d.innerHTML = html;
    d.querySelectorAll('.mam-kq-k, .mam-spi-pe, .mam-spi-samekh, .mam-spi-invnun, sup, i.footnote, .mam-implicit-maqaf').forEach(e => { if (e.classList.contains('mam-implicit-maqaf')) e.replaceWith(' '); else e.remove(); });
    return d.textContent.replace(/\{[פס]\}/g, ' ').replace(/[\[\]()]/g, '').replace(/[\u00a0\u2009\u200a\u202f]/g, ' ');
  };
  const one = async p => {
    try {
      const u = 'https://www.sefaria.org/api/v3/texts/' + encodeURIComponent(p.q) + '?version=' + encodeURIComponent('hebrew|Miqra according to the Masorah');
      const r = await fetch(u); if (!r.ok) throw new Error('HTTP ' + r.status);
      const t = await r.json(), v = (t.versions || [])[0]; if (!v || typeof v.text !== 'string') throw new Error('no text: ' + JSON.stringify(t).slice(0, 120));
      const a = form(plain(v.text)), b = form(p.x);
      if (a === b) R.same++; else R.diff.push({ n: p.n, q: p.q, sefaria: a, ours: b, version: v.versionTitle });
    } catch (e) { R.err.push({ n: p.n, q: p.q, e: String(e && e.message || e).slice(0, 160) }); }
    R.done++;
  };
  for (let i = 0; i < P.length; i += 6) { await Promise.all(P.slice(i, i + 6).map(one)); await new Promise(r => setTimeout(r, 250)); }
  R.ms = Date.now() - R.started;
})();
