import { HDate, gematriya, Locale } from '@hebcal/core';
import { createRequire } from 'module';
const g = createRequire(import.meta.url)('../../web/app/geo.js');
let bad = 0, n = 0; const months = new Set(), ex = [];
for (let i = 0; i < 1100; i++) {
  const d = new Date(Date.UTC(2026, 11, 20 + i, 10));
  const h = new HDate(new Date(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
  const mine = g.hebDate(d), day = h.getDate();
  const want = gematriya(day);                       // hebcal's gematria for the day of the month
  const mineDay = mine.split(' ')[0], mineMonth = mine.slice(mine.indexOf(' ב') + 2);
  months.add(mineMonth + '=' + h.getMonthName());
  n++;
  if (mineDay.replace(/["'׳״]/g, '') !== want.replace(/["'׳״]/g, '')) { bad++; if (ex.length < 5) ex.push([d.toISOString().slice(0, 10), mine, want, h.getMonthName()]); }
}
console.log('days checked', n, 'day-number mismatches', bad, ex);
console.log([...months].join(' | '));
console.log('Purim 5787:', g.hebDate(new Date('2027-03-23T10:00:00Z')), '| 1 Tishrei 5788:', g.hebDate(new Date('2027-10-02T10:00:00Z')), '| 30 Cheshvan?:', g.hebDate(new Date('2027-11-30T10:00:00Z')));
