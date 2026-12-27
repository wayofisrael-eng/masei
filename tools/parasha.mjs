import { HebrewCalendar, flags } from '@hebcal/core';
import fs from 'fs';
const ev = HebrewCalendar.calendar({ start: new Date(2026, 11, 20), end: new Date(2029, 0, 7), sedrot: true, il: true, noHolidays: true });
const out = {};
for (const e of ev) {
  if (!(e.getFlags() & flags.PARSHA_HASHAVUA)) continue;
  const d = e.getDate().greg(), k = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  out[k] = e.render('he-x-NoNikud').replace(/^פרשת\s+/, '').replace(/^(שלח|כי|לך)־(?=[^־]+$)/, '$1 ');   // one portion: a space; two joined portions keep the maqaf
}
fs.writeFileSync('parasha.json', JSON.stringify(out));
const ks = Object.keys(out);
console.log(ks.length, ks.slice(0, 6).map(k => k + ' ' + out[k]).join(' | '));
console.log(['2027-04-24', '2027-05-01', '2027-10-02', '2027-10-23', '2027-10-30', '2028-04-15'].map(k => k + ' ' + (out[k] || '(אין פרשה רגילה)')).join(' | '));
