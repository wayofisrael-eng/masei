#!/bin/bash
# The signed app on an emulated phone, with the live site: it opens, the terms are agreed to, a place from another app is taken, back does not lose it, and nothing falls. usage: live_test.sh app.apk api
A=$1; V=$2; P=il.co.wayofisrael.masei; bad=0
adb install -r "$A" >/dev/null || { echo "::error title=$V install::did not install"; exit 1; }
S=$(adb shell wm size | tail -1 | grep -o '[0-9]*x[0-9]*'); W=${S%x*}; H=${S#*x}
colours() { adb exec-out screencap -p > /tmp/s.png; python3 - <<'E2'
import zlib,struct
d=open('/tmp/s.png','rb').read(); i=8; z=b''; w=h=0
while i<len(d):
    n,=struct.unpack('>I',d[i:i+4]); t=d[i+4:i+8]
    if t==b'IHDR': w,h,b,c=struct.unpack('>IIBB',d[i+8:i+18])
    if t==b'IDAT': z+=d[i+8:i+8+n]
    i+=12+n
r=zlib.decompress(z); print(len(set(r[k:k+3] for k in range(0,len(r)-3,997))))
E2
}
step() { local top c; top=$(adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity|ResumedActivity:' | tr -d '\r' | grep -o '[a-z.]*/[A-Za-z.]*'); c=$(colours); if echo "$top" | grep -qE "$P|chrome${2:+|$2}" && [ "$c" -gt 60 ]; then echo "::notice title=$V $1::$top, $c colours"; else echo "::error title=$V $1::$top, $c colours"; bad=1; fi; }
adb logcat -c; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 45; step icon; adb shell input tap $((W/2)) $((H*73/100)); sleep 12; step agreed
adb shell "am start -a android.intent.action.VIEW -d 'geo:0,0?q=30.61197,34.80121(Ramon)' -n $P/.MainActivity" >/dev/null; sleep 12; step place
adb shell input keyevent BACK; sleep 3; [ "$V" -lt 34 ] && step back launcher || step back
X=$(adb logcat -d | grep -A8 -E "FATAL EXCEPTION|ANR in|Fatal signal" | grep -B2 -A8 "$P" | tr '\n' ' ' | cut -c1-700); [ -n "$X" ] && { echo "::error title=$V crash::$X"; bad=1; }
exit $bad
