// Small, dependency-free geo helpers: Israeli grid (ITM) coordinates, sun times, moon phase, Hebrew date.
(function (root) {
  const rad = Math.PI / 180;
  // WGS84 <-> Israel 1993 / ITM grid (EPSG:2039, "רשת ישראל החדשה"). Datum shift: the 7-parameter set "Israel 1993 to WGS 84 (2)", EPSG:9676
  // (coordinate-frame rotation), then Transverse Mercator on GRS80. Checked against PROJ to a few millimetres.
  const AS = rad / 3600, HT = [23.772, 17.49, 17.859], HR = [0.3132 * AS, 1.85274 * AS, -1.67299 * AS], HK = 1 - 5.4262e-6;
  const A_ = 6378137, FW = 1 / 298.257223563, FG = 1 / 298.257222101, K0 = 1.0000067, LA0 = 35.2045169444444 * rad, PH0 = 31.7343936111111 * rad, FE = 219529.584, FN = 626907.39;
  const toXYZ = (lon, lat, f) => { const e2 = f * (2 - f), p = lat * rad, l = lon * rad, N = A_ / Math.sqrt(1 - e2 * Math.sin(p) ** 2); return [N * Math.cos(p) * Math.cos(l), N * Math.cos(p) * Math.sin(l), N * (1 - e2) * Math.sin(p)]; };
  const toGeo = (X, Y, Z, f) => { const e2 = f * (2 - f), r = Math.hypot(X, Y); let ph = Math.atan2(Z, r * (1 - e2)); for (let i = 0; i < 8; i++) { const N = A_ / Math.sqrt(1 - e2 * Math.sin(ph) ** 2); ph = Math.atan2(Z + e2 * N * Math.sin(ph), r); } return [Math.atan2(Y, X), ph]; };
  const E2 = FG * (2 - FG), EP2 = E2 / (1 - E2);
  const MER = q => A_ * ((1 - E2 / 4 - 3 * E2 * E2 / 64 - 5 * E2 ** 3 / 256) * q - (3 * E2 / 8 + 3 * E2 * E2 / 32 + 45 * E2 ** 3 / 1024) * Math.sin(2 * q) + (15 * E2 * E2 / 256 + 45 * E2 ** 3 / 1024) * Math.sin(4 * q) - (35 * E2 ** 3 / 3072) * Math.sin(6 * q));
  function toITM(lon, lat) {
    const w = toXYZ(lon, lat, FW), d = [(w[0] - HT[0]) / HK, (w[1] - HT[1]) / HK, (w[2] - HT[2]) / HK], [rx, ry, rz] = HR;
    const X = d[0] - rz * d[1] + ry * d[2], Y = rz * d[0] + d[1] - rx * d[2], Z = -ry * d[0] + rx * d[1] + d[2];
    const [la, ph] = toGeo(X, Y, Z, FG), N = A_ / Math.sqrt(1 - E2 * Math.sin(ph) ** 2);
    const T = Math.tan(ph) ** 2, C = EP2 * Math.cos(ph) ** 2, A = (la - LA0) * Math.cos(ph);
    return [FE + K0 * N * (A + (1 - T + C) * A ** 3 / 6 + (5 - 18 * T + T * T + 72 * C - 58 * EP2) * A ** 5 / 120),
      FN + K0 * (MER(ph) - MER(PH0) + N * Math.tan(ph) * (A * A / 2 + (5 - T + 9 * C + 4 * C * C) * A ** 4 / 24 + (61 - 58 * T + T * T + 600 * C - 330 * EP2) * A ** 6 / 720))];
  }
  function fromITM(E, Nn) {
    const M = MER(PH0) + (Nn - FN) / K0, mu = M / (A_ * (1 - E2 / 4 - 3 * E2 * E2 / 64 - 5 * E2 ** 3 / 256)), e1 = (1 - Math.sqrt(1 - E2)) / (1 + Math.sqrt(1 - E2));
    const p1 = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * Math.sin(2 * mu) + (21 * e1 * e1 / 16 - 55 * e1 ** 4 / 32) * Math.sin(4 * mu) + (151 * e1 ** 3 / 96) * Math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * Math.sin(8 * mu);
    const C1 = EP2 * Math.cos(p1) ** 2, T1 = Math.tan(p1) ** 2, N1 = A_ / Math.sqrt(1 - E2 * Math.sin(p1) ** 2), R1 = A_ * (1 - E2) / (1 - E2 * Math.sin(p1) ** 2) ** 1.5, D = (E - FE) / (N1 * K0);
    const ph = p1 - (N1 * Math.tan(p1) / R1) * (D * D / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 * C1 - 9 * EP2) * D ** 4 / 24 + (61 + 90 * T1 + 298 * C1 + 45 * T1 * T1 - 252 * EP2 - 3 * C1 * C1) * D ** 6 / 720);
    const la = LA0 + (D - (1 + 2 * T1 + C1) * D ** 3 / 6 + (5 - 2 * C1 + 28 * T1 - 3 * C1 * C1 + 8 * EP2 + 24 * T1 * T1) * D ** 5 / 120) / Math.cos(p1);
    const i = toXYZ(la / rad, ph / rad, FG), [rx, ry, rz] = HR;
    const X = HT[0] + HK * (i[0] + rz * i[1] - ry * i[2]), Y = HT[1] + HK * (-rz * i[0] + i[1] + rx * i[2]), Z = HT[2] + HK * (ry * i[0] - rx * i[1] + i[2]);
    const [lo, la2] = toGeo(X, Y, Z, FW);
    return [lo / rad, la2 / rad];
  }
  // Sun: rise, set, end of civil twilight ("last light") and nightfall (8.5 degrees), for the day of `date` at a place.
  // The method is the one in NOAA's solar calculator (after Meeus). Checked against the PyEphem library: within half a minute in Israel.
  function sunAt(T) {                      // T: Julian centuries from J2000 -> declination (rad) and equation of time (minutes)
    const L0 = (280.46646 + T * (36000.76983 + 0.0003032 * T)) % 360, M = (357.52911 + T * (35999.05029 - 0.0001537 * T)) * rad, e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T);
    const C = Math.sin(M) * (1.914602 - T * (0.004817 + 0.000014 * T)) + Math.sin(2 * M) * (0.019993 - 0.000101 * T) + Math.sin(3 * M) * 0.000289, om = (125.04 - 1934.136 * T) * rad;
    const lam = (L0 + C - 0.00569 - 0.00478 * Math.sin(om)) * rad, eps = (23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60 + 0.00256 * Math.cos(om)) * rad;
    const y = Math.tan(eps / 2) ** 2, l0 = L0 * rad;
    const eot = 4 / rad * (y * Math.sin(2 * l0) - 2 * e * Math.sin(M) + 4 * e * y * Math.sin(M) * Math.cos(2 * l0) - 0.5 * y * y * Math.sin(4 * l0) - 1.25 * e * e * Math.sin(2 * M));
    return { dec: Math.asin(Math.sin(eps) * Math.sin(lam)), eot };
  }
  function sunTimes(date, lat, lon) {
    const day0 = Math.floor((date.getTime() + lon * 240000) / 86400000) * 86400000;      // midnight UTC of the local solar day
    const ev = (alt, sign) => {            // the moment the sun's centre is at `alt` degrees, before (-1) or after (+1) noon
      let t = day0 + (720 - 4 * lon) * 60000;
      for (let i = 0; i < 3; i++) {
        const s = sunAt((t / 86400000 + 2440587.5 - 2451545) / 36525);
        const c = (Math.sin(alt * rad) - Math.sin(lat * rad) * Math.sin(s.dec)) / (Math.cos(lat * rad) * Math.cos(s.dec));
        t = day0 + (720 - 4 * lon - s.eot + sign * 4 * Math.acos(Math.max(-1, Math.min(1, c))) / rad) * 60000;
      }
      return new Date(t);
    };
    return { rise: ev(-0.833, -1), set: ev(-0.833, 1), dusk: ev(-6, 1), night: ev(-8.5, 1) };
  }
  // Moon: the lit part of the disc (0..1) and the age in days since the new moon. Meeus, chapter 48; within about 1% of PyEphem.
  function moon(date) {
    const T = (date.getTime() / 86400000 + 2440587.5 - 2451545) / 36525, syn = 29.530588853;
    const D = (297.8501921 + 445267.1114034 * T - 0.0018819 * T * T) * rad, M = (357.5291092 + 35999.0502909 * T - 0.0001536 * T * T) * rad, Mp = (134.9633964 + 477198.8675055 * T + 0.0087414 * T * T) * rad;
    const cor = 6.289 * Math.sin(Mp) - 2.1 * Math.sin(M) + 1.274 * Math.sin(2 * D - Mp) + 0.658 * Math.sin(2 * D) + 0.214 * Math.sin(2 * Mp) + 0.11 * Math.sin(D);
    const el = ((D / rad + cor) % 360 + 360) % 360;                                     // the moon's elongation from the sun: 0 new, 180 full
    return { lit: (1 - Math.cos(el * rad)) / 2, age: el / 360 * syn, waxing: el < 180 };
  }
  const GEM = ['', 'א', 'ב', 'ג', 'ד', 'ה', 'ו', 'ז', 'ח', 'ט', 'י', 'י"א', 'י"ב', 'י"ג', 'י"ד', 'ט"ו', 'ט"ז', 'י"ז', 'י"ח', 'י"ט', 'כ', 'כ"א', 'כ"ב', 'כ"ג', 'כ"ד', 'כ"ה', 'כ"ו', 'כ"ז', 'כ"ח', 'כ"ט', 'ל'];
  function hebParts(date) {                                                              // day and month of the Hebrew date in Israel, or null where the browser answers in another form
    try {
      const parts = new Intl.DateTimeFormat('he-IL-u-ca-hebrew-nu-latn', { day: 'numeric', month: 'long', timeZone: 'Asia/Jerusalem' }).formatToParts(date);
      const d = parseInt(parts.find(x => x.type === 'day').value, 10), m = (parts.find(x => x.type === 'month').value || '').replace(/[\u05F3\u2019`]/g, "'");
      return d >= 1 && d <= 30 && m ? { d, m } : null;
    } catch (e) { return null; }
  }
  function hebDate(date) {
    const p = hebParts(date);
    if (!p) { try { return new Intl.DateTimeFormat('he-IL-u-ca-hebrew', { day: 'numeric', month: 'long', timeZone: 'Asia/Jerusalem' }).format(date); } catch (e) { return ''; } }   // show the browser's own text
    return GEM[p.d] + (p.d <= 10 || p.d === 20 || p.d === 30 ? "'" : '') + ' ב' + p.m;
  }
  // A greeting for the festivals that sit on a fixed Hebrew date, as kept in Israel. '' on an ordinary day. Days that move with the weekday (Independence Day, fasts) are left out on purpose.
  function holiday(date) {
    const p = hebParts(date); if (!p) return '';
    const d = p.d, m = p.m, is = re => re.test(m);
    if (is(/^תשרי/)) return d <= 2 ? 'שנה טובה' : d === 10 ? 'גמר חתימה טובה' : d === 15 || d === 22 ? 'חג שמח' : d > 15 && d < 22 ? 'מועדים לשמחה' : '';
    if (is(/^כסל/)) return d >= 25 ? 'חנוכה שמח' : '';
    if (is(/^טבת/)) { if (d <= 2) return 'חנוכה שמח'; if (d !== 3) return ''; const q = hebParts(new Date(+date - 3 * 864e5)); return q && q.d === 29 ? 'חנוכה שמח' : ''; }   // the eighth day is 3 Tevet when Kislev has 29 days
    if (is(/^שבט/)) return d === 15 ? 'ט"ו בשבט שמח' : '';
    if (m === 'אדר' || is(/^אדר ב/)) return d === 14 ? 'פורים שמח' : '';
    if (is(/^ניסן/)) return d === 15 || d === 21 ? 'חג שמח' : d > 15 && d < 21 ? 'מועדים לשמחה' : '';
    if (is(/^אי+ר/)) return d === 18 ? 'ל"ג בעומר שמח' : '';
    if (is(/^סיו/)) return d === 6 ? 'חג שמח' : '';
    return '';
  }
  // Weekly Torah portion for each Shabbat (Israel's reading order), made with @hebcal/core 6.17. A Shabbat that falls on a festival has none.
  const parasha = {"2026-12-26":"ויחי","2027-01-02":"שמות","2027-01-09":"וארא","2027-01-16":"בא","2027-01-23":"בשלח","2027-01-30":"יתרו","2027-02-06":"משפטים","2027-02-13":"תרומה","2027-02-20":"תצוה","2027-02-27":"כי תשא","2027-03-06":"ויקהל","2027-03-13":"פקודי","2027-03-20":"ויקרא","2027-03-27":"צו","2027-04-03":"שמיני","2027-04-10":"תזריע","2027-04-17":"מצרע","2027-05-01":"אחרי מות","2027-05-08":"קדשים","2027-05-15":"אמור","2027-05-22":"בהר","2027-05-29":"בחקתי","2027-06-05":"במדבר","2027-06-12":"נשא","2027-06-19":"בהעלתך","2027-06-26":"שלח לך","2027-07-03":"קורח","2027-07-10":"חוקת","2027-07-17":"בלק","2027-07-24":"פינחס","2027-07-31":"מטות־מסעי","2027-08-07":"דברים","2027-08-14":"ואתחנן","2027-08-21":"עקב","2027-08-28":"ראה","2027-09-04":"שופטים","2027-09-11":"כי תצא","2027-09-18":"כי תבוא","2027-09-25":"נצבים־וילך","2027-10-09":"האזינו","2027-10-30":"בראשית","2027-11-06":"נח","2027-11-13":"לך לך","2027-11-20":"וירא","2027-11-27":"חיי שרה","2027-12-04":"תולדות","2027-12-11":"ויצא","2027-12-18":"וישלח","2027-12-25":"וישב","2028-01-01":"מקץ","2028-01-08":"ויגש","2028-01-15":"ויחי","2028-01-22":"שמות","2028-01-29":"וארא","2028-02-05":"בא","2028-02-12":"בשלח","2028-02-19":"יתרו","2028-02-26":"משפטים","2028-03-04":"תרומה","2028-03-11":"תצוה","2028-03-18":"כי תשא","2028-03-25":"ויקהל־פקודי","2028-04-01":"ויקרא","2028-04-08":"צו","2028-04-22":"שמיני","2028-04-29":"תזריע־מצרע","2028-05-06":"אחרי מות־קדשים","2028-05-13":"אמור","2028-05-20":"בהר־בחקתי","2028-05-27":"במדבר","2028-06-03":"נשא","2028-06-10":"בהעלתך","2028-06-17":"שלח לך","2028-06-24":"קורח","2028-07-01":"חוקת","2028-07-08":"בלק","2028-07-15":"פינחס","2028-07-22":"מטות־מסעי","2028-07-29":"דברים","2028-08-05":"ואתחנן","2028-08-12":"עקב","2028-08-19":"ראה","2028-08-26":"שופטים","2028-09-02":"כי תצא","2028-09-09":"כי תבוא","2028-09-16":"נצבים־וילך","2028-09-23":"האזינו","2028-10-14":"בראשית","2028-10-21":"נח","2028-10-28":"לך לך","2028-11-04":"וירא","2028-11-11":"חיי שרה","2028-11-18":"תולדות","2028-11-25":"ויצא","2028-12-02":"וישלח","2028-12-09":"וישב","2028-12-16":"מקץ","2028-12-23":"ויגש","2028-12-30":"ויחי","2029-01-06":"שמות"};
  // A full festival day as kept in Israel, on which work is not done: the two days of Rosh Hashana, Yom Kippur, the first day of Sukkot, Shemini Atzeret,
  // the first and the seventh day of Pesach, and Shavuot. False where the browser cannot tell the Hebrew date.
  function yomTov(date) {
    const p = hebParts(date); if (!p) return false; const d = p.d, m = p.m;
    return (/^תשרי/.test(m) && (d === 1 || d === 2 || d === 10 || d === 15 || d === 22)) || (/^ניסן/.test(m) && (d === 15 || d === 21)) || (/^סיו/.test(m) && d === 6);
  }
  const api = { toITM, fromITM, sunTimes, moon, hebDate, holiday, parasha, yomTov };
  if (typeof module !== 'undefined') module.exports = api; else root.GEO = api;
})(this);
