#!/bin/bash
# On an emulated phone: the app opens Masei from its icon, from a place that another app sends, and from a shared text: in Chrome, and in the Masei that was saved from Chrome when there is one.
P=il.co.wayofisrael.masei; bad=0; A=$3
adb install -r "$1" >/dev/null || exit 1
echo 'chrome --disable-fre --no-default-browser-check --no-first-run' > /tmp/cl; adb push /tmp/cl /data/local/tmp/chrome-command-line >/dev/null; adb shell am set-debug-app --persistent com.android.chrome; adb shell pm grant com.android.chrome android.permission.POST_NOTIFICATIONS 2>/dev/null
check() { # name, who must be on top, what the address must hold, command
  adb shell am force-stop $P; adb shell am force-stop com.android.chrome; adb shell am force-stop org.chromium.webapk.stub; adb shell input keyevent HOME; sleep 2; adb logcat -c; adb shell "$4" >/dev/null 2>&1; local w; for w in $(seq 15); do sleep 3; adb shell dumpsys activity activities | grep -m1 -E "topResumedActivity|mResumedActivity|ResumedActivity:" | grep -q "$2" && break; done; sleep 3
  local top n url crash; top=$(adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity|ResumedActivity:' | tr -d '\r'); n=$(adb logcat -d | grep -c "START.*$P/.MainActivity"); url=$(adb logcat -d | grep "START" | grep -o "dat=https[^ ]*" | head -1); [ "$2" = webapk ] && url="$url $(adb logcat -d -s MASEISTUB:I | grep -o 'https.*' | head -1)"; crash=$(adb logcat -d | grep -A8 -E "FATAL EXCEPTION|ANR in|Fatal signal|has died" | grep -v MASEISTUB | tr '\n' ' ' | cut -c1-500)
  if echo "$top" | grep -q "$2" && [ "$n" -le 1 ] && ! echo "$crash" | grep -q "$P"; then echo "::notice title=$A $1::opened in $2 after $((w*3)) s, address $url"; else echo "::error title=$A $1::top: $top | started $n | $url | $crash"; bad=1; fi
}
all() {
  check "$1 icon" $1 x "monkey -p $P -c android.intent.category.LAUNCHER 1"
  check "$1 place" $1 x "am start -a android.intent.action.VIEW -d 'geo:0,0?q=30.61197,34.80121(Ramon)' -n $P/.MainActivity"
  check "$1 shared text" $1 x "am start -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT '31.5000,35.1000' -n $P/.MainActivity"
}
all chrome; all chrome; adb install -r "$2" >/dev/null || bad=1; all webapk
exit $bad
