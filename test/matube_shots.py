#!/usr/bin/env python3
"""matube 1.31 after the OpenTubeX parity pass: the three pages I have OpenTubeX references for.

matube starts in its own dark theme, while every OpenTubeX reference shot is light, so the first
job is switching matube to light through its own setting (المظهر -> فاتح) and proving it took by
reading the app's preference file back as root. Only then are the pages opened.

Each page is opened by tapping the bottom navigation and confirmed against a string that only
exists on that page (the nav labels repeat on every screen, so they prove nothing), and the
dump is kept next to the shot. A page that did not open is logged opened: False.
"""
import os, re, subprocess, time

PKG = "app.mahmoud.downloader"
APK = "/tmp/matube.apk"
OUT = "shots"
W, H = 1080, 2340
NAV_Y = 2046          # centre of the bottom navigation labels in the uiautomator bounds
NAV = {"home": 967, "subs": 754, "playlists": 540, "history": 325, "more": 112}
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


def xml(tag):
    adb("shell uiautomator dump /sdcard/w.xml")
    x = adb("shell cat /sdcard/w.xml")
    open("%s/dump-%s.xml" % (OUT, tag), "w").write(x)
    return x


def dump(tag):
    x = xml(tag)
    texts = re.findall(r'text="([^"]+)"', x)
    log("--- dump %s (%d text nodes)" % (tag, len(texts)))
    for t in texts:
        if t.strip():
            log("   %r" % t[:60])
    return texts


def tap_text(pat):
    x = xml("tap")
    for m in re.finditer(r'text="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        t = m.group(1)
        if not t.strip():
            continue
        if re.search(pat, t):
            cx = (int(m.group(2)) + int(m.group(4))) // 2
            cy = (int(m.group(3)) + int(m.group(5))) // 2
            log("tap text %r at %d,%d" % (t, cx, cy))
            adb("shell input tap %d %d" % (cx, cy))
            return True
    log("no node matching %r" % pat)
    return False


def shot(tag):
    p = "%s/%s.png" % (OUT, tag)
    adb("exec-out screencap -p > " + p)
    log("shot", tag, os.path.getsize(p) if os.path.exists(p) else 0)


def page(tag, navx, markers):
    log("tap nav", tag, navx, NAV_Y)
    adb("shell input tap %d %d" % (navx, NAV_Y))
    time.sleep(3)
    texts = dump(tag)
    hit = [m for m in markers if any(m in t for t in texts)]
    log("%s opened: %s (marker %s)" % (tag, bool(hit), hit))
    shot(tag)


def main():
    log("=== matube 1.31 screens ===")
    adb("install -r -g " + APK)
    adb("shell settings put global window_animation_scale 0")
    adb("shell settings put global transition_animation_scale 0")
    adb("shell settings put global animator_duration_scale 0")
    adb("shell am force-stop " + PKG)
    adb("shell am start -n %s/.Main" % PKG)
    time.sleep(10)
    shot("m0-home-dark")
    dump("m0-home-dark")

    # gear in the top bar -> settings -> المظهر -> فاتح
    log("tap gear 168,222")
    adb("shell input tap 168 222")
    time.sleep(3)
    texts = dump("m1-settings-dark")
    log("settings opened: %s" % any("الإعدادات" in t for t in texts))
    tap_text("^المظهر$")          # the theme chips live under the المظهر category
    time.sleep(3)
    dump("m1-appearance")
    tap_text("^فاتح$")
    time.sleep(5)

    # proof the theme really switched: read the app's own preference back (google_apis image allows adb root)
    adb("root")
    time.sleep(2)
    prefs = adb("shell cat /data/data/%s/shared_prefs/*.xml" % PKG)
    for line in prefs.splitlines():
        if "theme" in line.lower() or "accent" in line.lower():
            log("prefs:", line.strip())
    # matube's in-app theme switch leaves the content panes on the old colours until the process
    # restarts (found in run 52102035575), so restart the app and reopen settings for the shot.
    adb("shell am force-stop " + PKG)
    time.sleep(2)
    adb("shell am start -n %s/.Main" % PKG)
    time.sleep(9)
    adb("shell input tap 168 222")
    time.sleep(3)
    dump("m1-settings")
    shot("m1-settings")

    page("m3-playlists", NAV["playlists"], ["محمّلة", "مفيش قوايم لسه", "استكمال الموقوف"])
    page("m2-subs", NAV["subs"], ["متابعاتك", "لسه مش متابع"])
    log("=== done ===")


main()
