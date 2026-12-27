#!/usr/bin/env python3
"""matube 1.30 after the OpenTubeX parity pass: the three pages I have OpenTubeX references for.

Light mode is forced first (OpenTubeX's reference shots are light), the app is installed and
started, then each page is opened by tapping the bottom navigation and confirmed by reading the
uiautomator dump back: a tap that did not land on the expected page is logged as opened: False
and the shot is still taken, so nothing is claimed as captured that is not.
"""
import os, re, subprocess, time

PKG = "app.mahmoud.downloader"
APK = "/tmp/matube.apk"
OUT = "shots"
W, H = 1080, 2340
os.makedirs(OUT, exist_ok=True)
LOG = open("log.txt", "a")


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.write(s + "\n")
    LOG.flush()


def sh(c, t=240):
    try:
        r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t)
        return (r.stdout or "") + (("\n[stderr] " + r.stderr) if r.stderr.strip() else "")
    except subprocess.TimeoutExpired:
        log("TIMEOUT", c)
        return ""


def adb(c, t=240):
    return sh("adb " + c, t)


def dump(tag):
    adb("shell uiautomator dump /sdcard/w.xml")
    x = adb("shell cat /sdcard/w.xml")
    open("shots/dump-%s.xml" % tag, "w").write(x)
    texts = re.findall(r'text="([^"]+)"', x)
    descs = re.findall(r'content-desc="([^"]+)"', x)
    log("--- dump %s (%d nodes)" % (tag, len(texts)))
    for t in texts:
        if t.strip():
            log("   %r" % t[:60])
    for d in descs:
        if d.strip():
            log("   desc %r" % d[:60])
    return texts + descs


def shot(tag):
    p = "%s/%s.png" % (OUT, tag)
    adb("exec-out screencap -p > " + p)
    size = os.path.getsize(p) if os.path.exists(p) else 0
    log("shot", tag, size)
    return size


def tap_and_check(tag, x, y, markers):
    log("tap", tag, x, y)
    adb("shell input tap %d %d" % (x, y))
    time.sleep(3)
    texts = dump(tag)
    hit = [m for m in markers if any(m in t for t in texts)]
    ok = len(hit) > 0
    log("%s opened: %s (marker %s)" % (tag, ok, hit))
    shot(tag)
    return ok


def main():
    log("=== matube 1.30 screens ===")
    adb("install -r -g " + APK)
    adb("shell cmd uimode night no")
    adb("shell settings put global window_animation_scale 0")
    adb("shell settings put global transition_animation_scale 0")
    adb("shell settings put global animator_duration_scale 0")
    adb("shell am force-stop " + PKG)
    adb("shell am start -n %s/.Main" % PKG)
    time.sleep(10)
    shot("m0-home")
    dump("m0-home")

    # bottom navigation, RTL: Home is the far-right item, then Follow, Playlists, History, More.
    tap_and_check("m3-playlists", 540, 2193, ["قوايم", "قايمة"])
    tap_and_check("m2-subs", 754, 2193, ["المتابعة", "متابعاتك"])
    # back to home, then the gear in the top bar (RTL: third icon from the left)
    adb("shell input tap 969 2193")
    time.sleep(2)
    tap_and_check("m1-settings", 308, 80, ["الإعدادات", "الاعدادات", "إعدادات"])
    log("=== done ===")


main()
