/* The page for deleting a registration without the app. On the phone that registered it is done here at once; from elsewhere, by a message. */
(() => {
  'use strict';
  const S = document.querySelector('meta[http-equiv]').content.match(/connect-src (\S+?);/)[1], $ = q => document.querySelector(q); let q = null;
  try { q = JSON.parse(localStorage.getItem('masei.reg') || 'null'); } catch (e) { q = null; }
  if (!q || typeof q.id !== 'string' || typeof q.tok !== 'string') return;
  $('#here').hidden = false; $('#nohere').hidden = true; $('#who').textContent = String(q.name || '');
  const go = all => async e => {
    const b = e.currentTarget; if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'בטוח? לוחצים שוב, ונמחק'; return; } b.disabled = true;
    try {
      const r = await fetch(S + '/reg', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ uid: q.id, utok: q.tok, del: 1, all: all ? 1 : 0 }), credentials: 'omit' });
      if (!r.ok && r.status !== 403) throw new Error('http'); localStorage.removeItem('masei.reg'); $('#acts').remove(); $('#res').textContent = r.ok ? 'ההרשמה נמחקה מהשרת.' : 'ההרשמה הזאת כבר לא קיימת בשרת.';
    } catch (x) { b.disabled = false; $('#res').textContent = 'לא הצלחנו להגיע לשרת. בודקים את החיבור, ומנסים שוב.'; }
  };
  $('#d0').onclick = go(false); $('#d1').onclick = go(true);
})();
