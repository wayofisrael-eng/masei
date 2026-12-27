// Compares the app's festival greeting with @hebcal/core's own list of festivals (Israel), day by day.
import { HebrewCalendar, flags } from '@hebcal/core';
import { createRequire } from 'module';
const GEO = createRequire(import.meta.url)('/home/claude/navapp/web/app/geo.js');
const start = new Date(Date.UTC(2026, 8, 1)), end = new Date(Date.UTC(2031, 11, 31));
const ev = HebrewCalendar.calendar({ start, end, il: true, noMinorFast: true, noRoshChodesh: true, noSpecialShabbat: true });
const want = {};                                   // civil date -> expected greeting
const key = d => d.toISOString().slice(0, 10), put = (d, g) => { want[key(d)] = g; };
for (const e of ev) {
  const g = e.getDate().greg(), d = new Date(Date.UTC(g.getFullYear(), g.getMonth(), g.getDate(), 10)), s = e.getDesc();
  if (/^Rosh Hashana( \d+| II)$/.test(s)) put(d, 'שנה טובה');
  else if (s === 'Yom Kippur') put(d, 'גמר חתימה טובה');
  else if (s === 'Sukkot I' || s === 'Shmini Atzeret' || s === 'Pesach I' || s === 'Pesach VII' || s === 'Shavuot') put(d, 'חג שמח');
  else if (/^Sukkot .*\(CH''M\)$|^Sukkot VII \(Hoshana Raba\)$|^Pesach .*\(CH''M\)$/.test(s)) put(d, 'מועדים לשמחה');
  else if (/^Chanukah: \d Candles?$/.test(s)) put(new Date(+d + 864e5), 'חנוכה שמח');          // the candle is lit the evening before the day
  else if (s === 'Tu BiShvat') put(d, 'ט"ו בשבט שמח');
  else if (s === 'Purim') put(d, 'פורים שמח');
  else if (s === 'Lag BaOmer') put(d, 'ל"ג בעומר שמח');
}
let n = 0, bad = [], counts = {};
for (let d = new Date(+start + 10 * 36e5); d <= end; d = new Date(+d + 864e5)) {
  n++; const got = GEO.holiday(d), exp = want[key(d)] || '';
  if (got) counts[got] = (counts[got] || 0) + 1;
  if (got !== exp) bad.push(key(d) + ' app="' + got + '" hebcal="' + exp + '" (' + GEO.hebDate(d) + ')');
}
console.log(n + ' days checked, ' + bad.length + ' differences'); bad.slice(0, 20).forEach(x => console.log('  ' + x)); console.log(counts);
console.log('samples:', ['2027-10-02', '2027-10-11', '2027-12-25', '2028-01-01', '2028-01-02', '2027-03-23', '2028-03-12', '2028-02-12'].map(k => k + ' ' + GEO.hebDate(new Date(k + 'T10:00:00Z')) + ' → ' + (GEO.holiday(new Date(k + 'T10:00:00Z')) || '-')).join(' | '));
