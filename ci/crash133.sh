#!/usr/bin/env bash
# Upgrade test: the old build on a phone that holds the bad setting, then 1.33 over it.
set -u
PKG=app.mahmoud.downloader
ACT=$PKG/app.mahmoud.downloader.Main
OUT=$PWD/out; mkdir -p "$OUT"
say() { echo "[$(date -u +%H:%M:%S)] $*"; }

adb wait-for-device
adb root >/dev/null 2>&1; sleep 3; adb wait-for-device

# 1. the 2.0 build as it shipped, the code his crash trace comes from
say "install old"
adb install -r /tmp/old.apk > "$OUT/1-install-old.txt" 2>&1; tail -2 "$OUT/1-install-old.txt"
adb logcat -c
adb shell am start -W -n $ACT > "$OUT/1-start-old.txt" 2>&1
sleep 8
adb logcat -d > "$OUT/1-logcat-old.txt"
grep -E 'FATAL EXCEPTION|ClassCastException|Sources\.subs' "$OUT/1-logcat-old.txt" | head -12 > "$OUT/1-crash-lines.txt"
say "old crash lines: $(wc -l < "$OUT/1-crash-lines.txt")"
adb shell am force-stop $PKG

# 2. the exact state his phone is in: the subtitle switch stored "subs" as a Boolean,
#    and the subscriptions list read the same key back as a String.
adb shell mkdir -p /data/data/$PKG/shared_prefs
cat > /tmp/matube.xml <<'XML'
<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <boolean name="subs" value="true" />
    <int name="theme" value="1" />
</map>
XML
adb push /tmp/matube.xml /data/local/tmp/matube.xml > /dev/null
UID_APP=$(adb shell stat -c %u /data/data/$PKG | tr -d '\r')
adb shell "cp /data/local/tmp/matube.xml /data/data/$PKG/shared_prefs/matube.xml && chown $UID_APP:$UID_APP /data/data/$PKG/shared_prefs/matube.xml && chmod 660 /data/data/$PKG/shared_prefs/matube.xml"
adb shell cat /data/data/$PKG/shared_prefs/matube.xml > "$OUT/2-seeded-prefs.txt"
say "seeded uid=$UID_APP"

# 3. prove the seeded state still crashes the old build
adb logcat -c
adb shell am start -W -n $ACT > "$OUT/3-start-old-seeded.txt" 2>&1
sleep 8
adb logcat -d > "$OUT/3-logcat-old-seeded.txt"
grep -E 'FATAL EXCEPTION|ClassCastException|Sources\.subs' "$OUT/3-logcat-old-seeded.txt" | head -12 > "$OUT/3-crash-lines.txt"
say "old crash lines with seeded prefs: $(wc -l < "$OUT/3-crash-lines.txt")"
adb shell am force-stop $PKG

# 4. 1.33 over the old install, same signing key, same data
say "install new"
adb install -r /tmp/new.apk > "$OUT/4-install-new.txt" 2>&1; tail -2 "$OUT/4-install-new.txt"
adb logcat -c
adb shell am start -W -n $ACT > "$OUT/4-start-new.txt" 2>&1
sleep 12
adb logcat -d > "$OUT/4-logcat-new.txt"
adb shell pidof $PKG > "$OUT/4-pid.txt" 2>&1
adb shell dumpsys activity activities | grep -E 'mResumedActivity|topResumedActivity' | head -3 > "$OUT/4-resumed.txt"
grep -E 'FATAL EXCEPTION|ClassCastException' "$OUT/4-logcat-new.txt" | head -12 > "$OUT/4-crash-lines.txt" || true
adb exec-out screencap -p > "$OUT/4-home.png"
say "new pid: $(cat "$OUT/4-pid.txt") crash lines: $(wc -l < "$OUT/4-crash-lines.txt")"

# 5. the other old state: a list stored as text under "subs" must move to its own key
adb shell am force-stop $PKG
cat > /tmp/matube2.xml <<'XML'
<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="subs">[{&quot;title&quot;:&quot;قناة تجريبية&quot;,&quot;url&quot;:&quot;https://www.youtube.com/@example&quot;,&quot;thumb&quot;:&quot;&quot;,&quot;channel&quot;:&quot;example&quot;,&quot;source&quot;:&quot;youtube&quot;}]</string>
</map>
XML
adb push /tmp/matube2.xml /data/local/tmp/matube2.xml > /dev/null
adb shell "cp /data/local/tmp/matube2.xml /data/data/$PKG/shared_prefs/matube.xml && chown $UID_APP:$UID_APP /data/data/$PKG/shared_prefs/matube.xml && chmod 660 /data/data/$PKG/shared_prefs/matube.xml"
adb logcat -c
adb shell am start -W -n $ACT > "$OUT/5-start.txt" 2>&1
sleep 10
adb shell cat /data/data/$PKG/shared_prefs/matube.xml > "$OUT/5-prefs-after-migration.txt"
adb logcat -d | grep -E 'FATAL EXCEPTION|ClassCastException' | head -5 > "$OUT/5-crash-lines.txt" || true
adb exec-out screencap -p > "$OUT/5-home-after-migration.png"
say "migration file:"; cat "$OUT/5-prefs-after-migration.txt"
