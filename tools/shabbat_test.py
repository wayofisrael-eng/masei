# The Shabbat line on the home screen: candle lighting (both ends of the local customs) and the end of Shabbat.
# The times on the screen are worked out again here with another library (PyEphem), and set beside a printed calendar:
# Chabad's page for Tel Aviv-Yafo (candles 22 minutes before sunset), read on 26.12.2026:
#   Friday 25.12.2026 16:21, Shabbat ends 26.12.2026 17:23; Friday 1.1.2027 16:25, Shabbat ends 2.1.2027 17:28.
# usage: python3 tools/shabbat_test.py URL
import sys, asyncio, datetime, re, math
import ephem
from playwright.async_api import async_playwright
URL = sys.argv[1]
IL = datetime.timezone(datetime.timedelta(hours=2))               # the dates tested are in winter: UTC+2
TLV = (34.7818, 32.0853)
PRINTED = {'2026-12-25': ('16:21', '17:23'), '2027-01-01': ('16:25', '17:28')}      # Friday -> (candles at 22 minutes, end of Shabbat on the morrow)

def sun(day, lon, lat, horizon):                                  # the moment the sun's centre passes `horizon` degrees in the evening of that day, in Israel time
    o = ephem.Observer(); o.lon, o.lat, o.elevation, o.pressure = str(lon), str(lat), 0, 0; o.horizon = str(horizon)
    o.date = ephem.Date(datetime.datetime.fromisoformat(day + 'T10:00:00').replace(tzinfo=None))      # 10:00 UTC, about noon in Israel
    t = o.next_setting(ephem.Sun(), use_center=True).datetime().replace(tzinfo=datetime.timezone.utc).astimezone(IL)
    return t
hm = lambda t: t.strftime('%H:%M')
mins = lambda s: int(s[:2]) * 60 + int(s[3:])

async def screen(p, when, centre):
    b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}, locale='he-IL', timezone_id='Asia/Jerusalem')
    pg = await ctx.new_page(); logs = []
    pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
    await pg.clock.install(time=datetime.datetime.fromisoformat(when))
    await pg.add_init_script("localStorage.setItem('masei.terms','2');localStorage.setItem('masei.how','1');")
    await pg.goto(URL); await pg.wait_for_timeout(3500)
    await pg.evaluate(f"__map.jumpTo({{center: [{centre[0]}, {centre[1]}], zoom: 10}})"); await pg.wait_for_timeout(400)
    await pg.evaluate('__masei.redraw()'); await pg.wait_for_timeout(500)          # (the Shabbat screen of 0.9 lies over the home screen at these hours, so the redraw is asked for directly)      # the home screen is drawn again, for the new middle of the map
    line = await pg.evaluate("(document.querySelector('#view .skyline.shab') || {}).textContent || ''")
    greet = await pg.evaluate("document.querySelector('#view .hello h2').textContent")
    c = await pg.evaluate("__map.getCenter().toArray()")
    await b.close()
    return line, greet, c, logs

async def main():
    bad = []
    def ok(name, cond, extra=''):
        print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if extra != '' else ''), flush=True)
        if not cond: bad.append(name)
    async with async_playwright() as p:
        for fri, (candles22, out) in PRINTED.items():
            sat = (datetime.date.fromisoformat(fri) + datetime.timedelta(days=1)).isoformat()
            line, greet, c, logs = await screen(p, fri + 'T10:00:00+02:00', TLV)
            m = re.search(r'הדלקת נרות בין (\d\d:\d\d) ל-(\d\d:\d\d), לפי מנהג המקום\. צאת השבת מחר ב-(\d\d:\d\d)\.', line)
            ok(f'{fri}, Friday morning: the line gives candle lighting at both ends, and the end of Shabbat', bool(m) and 'ערב שבת' in line, line)
            if not m: continue
            a40, a20, aout = m.groups()
            s = sun(fri, c[0], c[1], -0.833); n = sun(sat, c[0], c[1], -8.5)
            e40, e20 = hm(s - datetime.timedelta(minutes=40)), hm(s - datetime.timedelta(minutes=20)); eout = hm(n + datetime.timedelta(seconds=59))
            ok(f'{fri}: the same times come out of another library (sunset {s.strftime("%H:%M:%S")}, nightfall {n.strftime("%H:%M:%S")})', (a40, a20, aout) == (e40, e20, eout), ((a40, a20, aout), (e40, e20, eout)))
            ok(f'{fri}: 40 and 20 minutes are 20 minutes apart, both before sunset', mins(a20) - mins(a40) == 20 and mins(a20) < mins(hm(s)))
            ok(f'{fri}: beside the printed calendar for Tel Aviv: Shabbat ends at the printed {out}, and candles at 22 minutes come out at the printed {candles22} or a minute before it (the screen rounds down)',
               mins(candles22) - (mins(a20) - 2) in (0, 1) and aout == out, (a20, candles22, aout, out))
            ok(f'{fri}: no errors on the page', not logs, logs[:3])
        line, greet, c, logs = await screen(p, '2027-01-01T18:30:00+02:00', TLV)
        ok('Friday after sunset: only the end of Shabbat, "tomorrow", and the greeting is of Shabbat', line.startswith('צאת השבת מחר ב-') and 'הדלקת' not in line and 'שבת שלום' in greet, (line, greet))
        line, greet, c, logs = await screen(p, '2027-01-02T11:00:00+02:00', TLV)
        ok('Shabbat morning: the end of Shabbat, "today", at the printed hour', line == 'צאת השבת היום ב-17:28.', line)
        line, greet, c, logs = await screen(p, '2027-01-02T18:30:00+02:00', TLV)
        ok('after Shabbat: no line, and the greeting is "a good week"', line == '' and 'שבוע טוב' in greet, (line, greet))
        line, greet, c, logs = await screen(p, '2026-12-27T10:00:00+02:00', TLV)
        ok('a weekday: no Shabbat line', line == '', line)
        eilat, qs = (34.9519, 29.5577), (35.5697, 33.2075)
        le, _, ce, _ = await screen(p, '2027-01-01T10:00:00+02:00', eilat); lq, _, cq, _ = await screen(p, '2027-01-01T10:00:00+02:00', qs)
        me, mq = re.search(r'ל-(\d\d:\d\d)', le), re.search(r'ל-(\d\d:\d\d)', lq)
        ok('the times follow the middle of the map: in winter Eilat lights later than Kiryat Shmona', bool(me and mq) and mins(me.group(1)) - mins(mq.group(1)) >= 8, (le[:60], lq[:60]))
    print('RESULT:', 'all passed' if not bad else 'FAILED: ' + '; '.join(bad))
asyncio.run(main())
