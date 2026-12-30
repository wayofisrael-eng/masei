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
  function ptCard(x) {                               // a point that a user put on the map: its words are already shown; each photo or clip waits here
    const c = el('div', null, 'c'), h = el('p'); h.append(el('b', x.name), ' ', el('small', [x.trip ? 'נקודה של טיול' : x.wait ? (x.fl >= 3 ? 'רשומים סימנו שהיא לא נכונה. מחכה' : 'מחכה לאישור, לא מוצגת') : 'במפה של כולם', x.by ? x.by + (x.reg ? ' (רשום)' : '') : '', x.m, x.off ? 'הוסרה' : ''].filter(Boolean).join(' · '))); c.append(h);
    if (x.note) c.append(el('p', x.note)); const a = el('a', 'לראות במפה'); a.href = './#p=' + x.p[1] + ',' + x.p[0]; a.target = '_blank'; a.rel = 'noopener'; const p = el('p'); p.append(a); c.append(p);
    const act = (body, txt, cls, done) => { const q = el('button', txt, cls); q.type = 'button'; q.onclick = async () => { q.disabled = true; try { await call(Object.assign({ pt: x.id }, body)); await load(done); } catch (e) { q.disabled = false; if (e.message === 'http') say('הקובץ עוד לא הגיע לשרת. אפשר לדחות, או לנסות מאוחר יותר.'); else fail(e); } }; return q; };
    x.med.forEach(m => { const w = el('div', null, 'm'), g = document.createElement(m.v ? 'video' : 'img'); if (m.v) { g.controls = true; g.preload = 'metadata'; } else g.alt = 'תמונה ששלח משתמש'; g.onerror = () => g.replaceWith(el('p', 'הקובץ לא הגיע.', 's')); g.src = m.url; w.append(g);
      const b = el('div', null, 'b'); if (m.st === 'new') b.append(act({ n: m.n, do: 'ok' }, 'אישור', 'y', 'אושר. מופיע לכולם.')); else w.append(el('p', 'מוצג לכולם', 's')); b.append(act({ n: m.n, do: 'no' }, m.st === 'new' ? 'דחייה' : 'הסרה', '', 'הוסר.')); w.append(b); c.append(w); });
    const b = el('div', null, 'b'); if (x.wait && !x.off) b.append(act({ do: 'on' }, 'אישור הנקודה', 'y', 'אושרה. מופיעה לכולם.')); b.append(act({ do: x.off ? 'on' : 'off' }, x.off ? 'להחזיר את הנקודה למפה' : x.wait ? 'דחייה' : 'להסיר את הנקודה מהמפה', '', x.off ? 'הוחזרה.' : 'הוסרה מהמפה.')); c.append(b); return c;
  }
  async function load(done) {
    const d = await call(), v = $('#v'), P = d.pts || [], wait = P.filter(x => !x.off && x.wait || x.med.some(m => m.st === 'new')), pend = P.filter(x => x.wait && !x.off).length, files = wait.reduce((a, x) => a + x.med.filter(m => m.st === 'new').length, 0); v.textContent = '';
    say((done ? done + ' ' : '') + (d.new.length ? (d.new.length === 1 ? 'הצעה אחת מחכה' : d.new.length + ' הצעות מחכות') + ' לאישור.' : 'אין הצעות שמחכות.') + (files ? ' ' + (files === 1 ? 'תמונה או סרטון אחד מחכה.' : files + ' תמונות וסרטונים מחכים.') : '') + (pend ? ' ' + (pend === 1 ? 'נקודה אחת מחכה.' : pend + ' נקודות מחכות.') : ''));
    const goes = (d.go || []).filter(x => x.board !== 'no').sort((a, b) => (a.board === 'new' ? 0 : 1) - (b.board === 'new' ? 0 : 1)); if (goes.length) v.append(el('h2', 'טיולים ללוח "טיולים קרובים"'));
    goes.forEach(x => { const c = el('div', null, 'c'), days = Array.from({ length: x.days }, (_, i) => new Date(Date.parse(x.date) + i * 864e5)), h = el('p'); h.append(el('b', x.name), ' ', el('small', (x.org ? 'של העמותה' : 'של משתמש') + (x.board === 'ok' ? ' · מוצג' : ' · מחכה'))); c.append(h);
      c.append(el('p', x.date.split('-').reverse().join('.') + (x.days > 1 ? ', ' + x.days + ' ימים' : '') + ' · ' + x.area)); if (days.some(q => q.getUTCDay() === 6)) c.append(el('p', 'שימו לב: בתאריכים יש שבת.')); if (x.lead) c.append(el('p', 'מארגן: ' + x.lead)); if (x.car) c.append(el('p', 'רכב: ' + x.car)); if (x.join) c.append(el('p', 'הצטרפות: ' + x.join, 's'));
      const b = el('div', null, 'b'); for (const [to, txt, cls] of x.board === 'new' ? [['ok', 'אישור', 'y'], ['no', 'דחייה', '']] : [['no', 'הסרה', '']]) { const q = el('button', txt, cls); q.type = 'button'; q.onclick = async () => { q.disabled = true; try { await call({ go: x.id, do: to }); await load(to === 'ok' ? 'הטיול אושר.' : 'הטיול הוסר.'); } catch (e) { q.disabled = false; fail(e); } }; b.append(q); } c.append(b); v.append(c); });
    if (wait.length) { v.append(el('h2', 'נקודות, תמונות וסרטונים שמחכים')); wait.forEach(x => v.append(ptCard(x))); if (d.new.length) v.append(el('h2', 'תיקונים')); }
    d.new.forEach(x => v.append(card(x, 'new')));
    if (d.users) { const U = d.users, AR = { n: 'צפון', c: 'מרכז', j: 'ירושלים ויהודה', s: 'דרום', a: 'ערבה ואילת', '-': 'לא בחרו' }, mm = k => k.slice(5) + '.' + k.slice(0, 4), ln = (h, o, f) => { const z = Object.keys(o); if (z.length) v.append(el('p', h + ': ' + z.map(k => f(k) + ' ' + o[k]).join(' · '))); };
      v.append(el('h2', 'נרשמים: ' + U.all)); if (U.all) { v.append(el('p', 'הוסיפו משהו למפה: ' + U.gave)); ln('נרשמו לפי חודש', U.m, mm); ln('פעילות אחרונה', U.seen, mm); ln('רכב', U.veh, k => VEH[k] || 'לא בחרו'); ln('אזור', U.area, k => AR[k] || k); }
      U.last.forEach(x => { const c = el('div', null, 'c'), p = el('p'), q = el('button', x.off ? 'לבטל את החסימה' : 'לחסום, ולהוריד את מה שהוסיף', ''), b = el('div', null, 'b'); p.append(el('b', x.name), ' ', el('small', 'מ-' + mm(x.m) + ' · הוסיף ' + x.n + (x.off ? ' · חסום' : ''))); q.type = 'button'; q.onclick = async () => { q.disabled = true; try { await call({ user: x.id, do: x.off ? 'on' : 'off' }); await load(x.off ? 'החסימה בוטלה. נקודות שירדו מחזירים אחת אחת.' : 'נחסם.'); } catch (e) { q.disabled = false; fail(e); } }; b.append(q); c.append(p, b); v.append(c); }); }
    v.append(el('h2', 'שימוש במסעי')); const t = el('table'), r = (a, k) => { const q = el('tr'); a.forEach(z => q.append(el(k || 'td', z))); t.append(q); };
    r(['יום', 'פתחו', 'נסיעות', 'שמעו', 'תקלות'], 'th'); (d.count || []).slice(0, 14).forEach(c => r([c.sk.slice(8) + '.' + c.sk.slice(5, 7), c.open || 0, c.drive || 0, c.listen || 0, (c['err-boot'] || 0) + (c['err-tap'] || 0) + (c['err-run'] || 0)])); v.append(d.count.length ? t : el('p', 'עוד אין נתונים.', 's'));
    v.append(el('p', 'ספירה אנונימית: טלפון נספר לכל היותר פעם ביום בכל עמודה. זמני נסיעה שנשלחו: ' + d.drives + '.', 's'));
    for (const id of Object.keys(d.times)) for (const k of Object.keys(d.times[id])) v.append(el('p', id + ' · ' + VEH[k] + ': ' + d.times[id][k][0] + ' עד ' + d.times[id][k][1] + ' דקות, ' + d.times[id][k][2] + ' נסיעות'));
    const rest = P.filter(x => !wait.includes(x)); if (rest.length) { v.append(el('h2', 'נקודות שמשתמשים הוסיפו')); rest.forEach(x => v.append(ptCard(x))); }
    if ((d.reps || []).length) { const K = { blocked: 'חסום', gate: 'שער סגור', mud: 'בוץ', sand: 'חול עמוק', slide: 'סחף או מפולת', hole: 'בור או סלעים', fence: 'גדר או תיל', works: 'עבודות', animal: 'בעלי חיים על הדרך', fire: 'שריפה או עשן', danger: 'סכנה', water: 'מים בנחל' }; v.append(el('h2', 'דיווחים מהדרך')); d.reps.forEach(x => { const c = el('div', null, 'c'), p = el('p'), a = el('a', 'לראות במפה'); a.href = './#p=' + x.p[1] + ',' + x.p[0]; a.target = '_blank'; a.rel = 'noopener'; p.append(el('b', K[x.k] || x.k), ' ', el('small', new Date(x.t * 1000).toLocaleString('he-IL', { timeZone: 'Asia/Jerusalem' })), ' · ', a); const b = el('div', null, 'b'), q = el('button', 'הסרה'); if (x.wait) { const y = el('button', 'אישור', 'y'); y.type = 'button'; y.onclick = async () => { y.disabled = true; try { await call({ rep: x.id, do: 'ok' }); await load('הדיווח מוצג לכולם.'); } catch (e) { y.disabled = false; fail(e); } }; b.append(y); p.append(' · מחכה, של מי שלא נרשם'); } q.type = 'button'; q.onclick = async () => { q.disabled = true; try { await call({ rep: x.id }); await load('הדיווח הוסר.'); } catch (e) { q.disabled = false; fail(e); } }; b.append(q); c.append(p, b); v.append(c); }); }
    v.append(el('h2', 'קריאות מלירי')); if (!(d.calls || []).length) v.append(el('p', 'אין עכשיו קריאות.', 's'));
    (d.calls || []).forEach(x => { const c = el('div', null, 'c'), p = el('p'), q = el('button', 'להוריד מהאפליקציה', ''), b = el('div', null, 'b'); p.append(el('b', x.n + ' · ' + x.area), ' ', el('small', ({ open: 'פתוחה', taken: 'מתנדב בדרך', done: 'נסגרה' })[x.st] || '')); q.type = 'button'; q.onclick = async () => { q.disabled = true; try { await call({ call: x.n }); await load('הקריאה ירדה.'); } catch (e) { q.disabled = false; fail(e); } }; b.append(q); c.append(p, b); v.append(c); });
    { const q = el('button', 'להעתיק את המפתח ללירי', ''), b = el('div', null, 'b'); q.type = 'button'; q.onclick = async () => { q.disabled = true; try { const k = (await call({ callkey: 1 })).key; try { await navigator.clipboard.writeText(k); say('המפתח הועתק. שולחים אותו רק לדן מורדוב, בהודעה פרטית.'); } catch (e) { say('ההעתקה נחסמה בדפדפן. פותחים את הדף בכרום ומנסים שוב.'); } } catch (e) { fail(e); } q.disabled = false; }; b.append(q); v.append(b); }
    if (d.ok.length) { v.append(el('h2', 'אושרו')); d.ok.forEach(x => v.append(card(x, 'ok'))); } if (d.no.length) { v.append(el('h2', 'נדחו')); d.no.forEach(x => v.append(card(x, 'no'))); }
  }
  if (!key) say('הדף הזה נפתח רק מהקישור האישי שנשלח למייל של העמותה.'); else load().catch(fail);
})();
