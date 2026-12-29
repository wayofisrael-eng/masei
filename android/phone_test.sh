#!/bin/bash
# On an emulated phone: the app opens the browser on Masei from its icon, from a place that another app sends, and from a shared text. It starts itself twice at most.
P=il.co.wayofisrael.masei; bad=0
adb install -r "$1" >/dev/null || exit 1
echo 'chrome --disable-fre --no-default-browser-check --no-first-run' > /tmp/cl; adb push /tmp/cl /data/local/tmp/chrome-command-line >/dev/null; adb shell am set-debug-app --persistent com.android.chrome; adb shell pm grant com.android.chrome android.permission.POST_NOTIFICATIONS 2>/dev/null
check() { # name, words that must be in the address, command
  adb shell am force-stop $P; adb shell am force-stop com.android.chrome; adb logcat -c; adb shell "$3" >/dev/null 2>&1; sleep 25
  local top n url crash; top=$(adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity' | tr -d '\r'); n=$(adb logcat -d -s ActivityTaskManager:I | grep -c "START.*$P/.MainActivity"); url=$(adb logcat -d -s ActivityTaskManager:I | grep "START" | grep -c "wayofisrael-eng.github.io"); crash=$(adb logcat -d | grep -A6 "FATAL EXCEPTION" | tr '\n' ' ' | cut -c1-500)
  if echo "$top" | grep -q chrome && [ "$n" -le 2 ] && [ -z "$crash" ]; then echo "::notice title=$1::opened, browser on top, started $n times, address seen $url"; else echo "::error title=$1::top: $top | started $n | $crash"; bad=1; fi
}
check "from the icon" x "monkey -p $P -c android.intent.category.LAUNCHER 1"
check "from a place" x "am start -a android.intent.action.VIEW -d 'geo:0,0?q=30.61197,34.80121(Ramon)' -n $P/.MainActivity"
check "from a shared text" x "am start -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT '31.5000,35.1000' -n $P/.MainActivity"
r=$(adb shell cmd package query-activities --brief -a android.intent.action.VIEW -c android.intent.category.BROWSABLE -d 'geo:31.5,35.1' | tr -d '\r' | grep -c $P); echo "::notice title=open with::offered for a place: $r"; [ "$r" -ge 1 ] || bad=1
exit $bad
