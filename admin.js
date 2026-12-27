/* The approval page: for the nonprofit's administrator. Nothing opens without the personal link that comes by mail. */
(() => {
  'use strict';
  const S = document.querySelector('meta[http-equiv]').content.match(/connect-src (\S+?);/)[1], $ = q => document.querySelector(q);
  const KINDS = ['השם או הכיתוב', 'המיקום על המפה', 'לא קיים בשטח', 'חסר במפה', 'משהו אחר'], VEH = { 3: '4X4 בלי הילוך כוח', 4: 'עם הילוך כוח', 5: 'הילוך כוח, נעילות והגבהה' };
  const m = /#k=(\d{10}\.[0-9a-f]{64})/.exec(location.hash); let key = '';
  try { if (m) localStorage.setItem('masei.admin', m[1]); key = m ? m[1] : localStorage.getItem('masei.admin') || ''; } catch (e) { key = m ? m[1] : ''; }
  if (m) history.replaceState(null, '', location.pathname);          // the key does not stay in the address bar
  const el = (t, x, c) => { const e = document.createElement(t); if (x != null) e.textContent = x; if (c) e.className = c; return e; };   // everything a user wrote is put in as text only
  const say = t => { $('#st').textContent = t; };
  async function call(body) {
    const r = await fetch(S + '/admin', { method: body ? 'POST' : 'GET', headers: Object.assign({ authorization: 'Bearer ' + key }, body ? { 'content-type': 'application/json' } : {}), body: body ? JSON.stringify(body) : undefined, cache: 'no-store', credentials: 'omit' });
    if (r.status === 403) throw new Error('key'); if (!r.ok) throw new Error('http'); return r.json();
  }
  const fail = e => { say(e.message === 'key' ? 'הקישור לא תקף, או שעברו 30 יום. פותחים את הדף מהמייל האחרון שהגיע ממסעי.' : 'לא הצלחתי להגיע לשרת. בודקים את החיבור, ומרעננים.'); };
  function card(x, from) {
    const c = el('div', null, 'c'), day = x.sk.slice(6, 8) + '.' + x.sk.slice(4, 6) + '.' + x.sk.slice(0, 4);
    const h = el('p'); h.append(el('b', x.name), ' ', el('small', [x.what, KINDS[x.k], day, x.ver ? 'גרסה ' + x.ver : ''].filter(Boolean).join(' · '))); c.append(h);
    if (x.to) c.append(el('p', 'צריך להיות: ' + x.to)); if (x.why) c.append(el('p', 'איך יודעים: ' + x.why)); if (x.detail) c.append(el('p', x.detail, 's'));
    if (x.p) { const a = el('a', 'לראות במפה'); a.href = './#p=' + x.p[1] + ',' + x.p[0]; a.target = '_blank'; a.rel = 'noopener'; const p = el('p'); p.append(a); c.append(p); }
    let t = null;
    if (from === 'new') { const id = 't' + x.sk, l = el('label', 'מה יראו המשתמשים (אפשר לשנות)'); l.htmlFor = id; t = el('textarea'); t.id = id; t.rows = 2; t.maxLength = 300; t.value = x.to || ''; c.append(l, t); } else if (x.show) c.append(el('p', 'מוצג למשתמשים: ' + x.show));
    const b = el('div', null, 'b'), go = (to, txt, cls) => { const q = el('button', txt, cls); q.type = 'button'; q.onclick = async () => {
      if (to === 'ok' && !t.value.trim()) { say('כותבים מה יראו המשתמשים, ואז מאשרים.'); t.focus(); return; }
      b.querySelectorAll('button').forEach(z => { z.disabled = true; });
      try { await call({ id: x.sk, from, to, show: t ? t.value.trim() : '' }); await load(to === 'ok' ? 'אושר. מופיע במסעי תוך כשעה.' : to === 'no' ? 'נדחה.' : 'הוחזר לרשימה.'); } catch (e) { fail(e); b.querySelectorAll('button').forEach(z => { z.disabled = false; }); } }; b.append(q); };
    if (from === 'new') { go('ok', 'אישור', 'y'); go('no', 'דחייה'); } else go('new', from === 'ok' ? 'ביטול האישור' : 'החזרה לרשימה');
    c.append(b); return c;
  }
  async function load(done) {
    const d = await call(), v = $('#v'); v.textContent = '';
    say((done ? done + ' ' : '') + (d.new.length ? (d.new.length === 1 ? 'הצעה אחת מחכה' : d.new.length + ' הצעות מחכות') + ' לאישור.' : 'אין הצעות שמחכות.'));
    d.new.forEach(x => v.append(card(x, 'new')));
    v.append(el('h2', 'שימוש במסעי')); const t = el('table'), r = (a, k) => { const q = el('tr'); a.forEach(z => q.append(el(k || 'td', z))); t.append(q); };
    r(['יום', 'פתחו', 'נסיעות', 'שמעו'], 'th'); (d.count || []).slice(0, 14).forEach(c => r([c.sk.slice(8) + '.' + c.sk.slice(5, 7), c.open || 0, c.drive || 0, c.listen || 0])); v.append(d.count.length ? t : el('p', 'עוד אין נתונים.', 's'));
    v.append(el('p', 'ספירה אנונימית: טלפון נספר לכל היותר פעם ביום בכל עמודה. זמני נסיעה שנשלחו: ' + d.drives + '.', 's'));
    for (const id of Object.keys(d.times)) for (const k of Object.keys(d.times[id])) v.append(el('p', id + ' · ' + VEH[k] + ': ' + d.times[id][k][0] + ' עד ' + d.times[id][k][1] + ' דקות, ' + d.times[id][k][2] + ' נסיעות'));
    if (d.ok.length) { v.append(el('h2', 'אושרו')); d.ok.forEach(x => v.append(card(x, 'ok'))); } if (d.no.length) { v.append(el('h2', 'נדחו')); d.no.forEach(x => v.append(card(x, 'no'))); }
  }
  if (!key) say('הדף הזה נפתח רק מהקישור האישי שנשלח למייל של העמותה.'); else load().catch(fail);
})();
