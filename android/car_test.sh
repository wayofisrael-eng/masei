#!/bin/bash
# The app on an emulated phone, and the car's map on a stand-in for the car's screen. usage: car_test.sh debug.apk outdir
A=$1; O=$2; mkdir -p "$O"; P=il.co.wayofisrael.masei; bad=0; say() { echo "::$1 title=$2::$3"; }
adb reverse tcp:8099 tcp:8099; adb install -r -g "$A" >/dev/null || { say error install "did not install"; exit 1; }
adb emu geo fix 34.69029 30.95146 >/dev/null; adb logcat -c
adb shell am start -W -n $P/.MainActivity >/dev/null; sleep 45; adb exec-out screencap -p > "$O/phone1.png"
S=$(adb shell wm size | tail -1 | grep -o '[0-9]*x[0-9]*'); W=${S%x*}; H=${S#*x}
# agree to the terms, as a person does: the button is found through the web view's own tree
adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb pull /sdcard/u.xml "$O/u.xml" >/dev/null 2>&1; B=$(python3 - "$O/u.xml" <<'P'
import re,sys
s=open(sys.argv[1],encoding='utf-8',errors='replace').read()
for m in re.finditer(r'<node[^>]*>',s):
    n=m[0]
    if re.search(r'text="[^"]*(קראתי|מאשר|מסכים|ממשיכים|מתחילים)[^"]*"',n) and 'Button' in n:
        a=list(map(int,re.findall(r'\d+',re.search(r'bounds="([^"]*)"',n)[1]))); print((a[0]+a[2])//2,(a[1]+a[3])//2); break
P
); say notice agree "tap ${B:-none}; $(grep -o 'text="[^"]\+"' "$O/u.xml" | head -12 | tr '\n' ' ' | cut -c1-500)"; adb shell input tap ${B:-$((W/2)) $((H*73/100))}; sleep 12; adb exec-out screencap -p > "$O/phone2.png"
adb shell am start -W -a android.intent.action.VIEW -d "geo:30.8437,34.7739?q=30.8437,34.7739" -n $P/.MainActivity >/dev/null; sleep 10; adb exec-out screencap -p > "$O/phone3.png"
adb shell am start -W -n $P/.CarProbe >/dev/null; sleep 110; adb pull /sdcard/Android/data/$P/files/. "$O/" >/dev/null 2>&1
adb logcat -d -s MaseiProbe:I > "$O/probe.txt"; adb logcat -d | grep -E "AndroidRuntime|chromium.*(Uncaught|Error)" | tail -30 > "$O/errors.txt"
L=$(cut -c1-300 "$O/probe.txt" | grep -v "^---" | tail -30 | sed 's/.*MaseiProbe: //' | tr '\n' ';' | cut -c1-900); say notice probe "$L"; [ -s "$O/errors.txt" ] && say notice log "$(tr '\n' ';' < "$O/errors.txt" | cut -c1-900)"
grep -q "nav .* left" "$O/probe.txt" || { bad=1; say error car "no guidance on the car's screen"; }; for n in drive dark again; do c=$(grep "picture $n colours" "$O/probe.txt" | grep -o '[0-9]*$'); [ "${c:-0}" -gt 12 ] || { bad=1; say error car "the map was not drawn: $n ($c)"; }; done
grep -q "FATAL EXCEPTION" "$O/errors.txt" && { bad=1; say error crash "$(tr '\n' ';' < "$O/errors.txt" | cut -c1-900)"; }
exit $bad
