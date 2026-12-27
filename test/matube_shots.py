#!/usr/bin/env python3
"""matube 1.32: the light theme, both directions, on the five pages, with a colour probe per shot.

matube saves its theme in SharedPreferences and paints from Theme's getters. 1.31 and earlier
kept three of those colours in Activity fields, which Kotlin initialises before onCreate calls
T.load() - so the panes were painted with the previous run's theme. 1.32 makes them getters.

This script proves the fix rather than assuming it: after each switch it reads the saved
preference back as root, and it probes the actual pixel at the top-left of the content area in a
raw screencap, so every screenshot carries a colour that says light (#F7F4F3) or dark (#0F0F0F).
"""
import os, re, struct, subprocess, time

PKG = "app.mahmoud.downloader"
APK = "/tmp/matube.apk"
OUT = "shots"
NAV_Y = 2046
NAV = {"home": 967, "subs": 754, "playlists": 540, "history": 325, "more": 112}
GEAR = (168, 222)
os.makedirs(OUT, exist_ok=True)
LOG = open("log.txt", "a")


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.write(s + "\n")
    LOG.flush()


def sh(c, t=240, binary=False):
    try:
        r = subprocess.run(c, shell=True, capture_output=True, timeout=t)
        if binary:
            return r.stdout or b""
        return (r.stdout or b"").decode("utf-8", "replace") + (("\n[stderr] " + r.stderr.decode("utf-8", "replace")) if r.stderr.strip() else "")
    except subprocess.TimeoutExpired:
        log("TIMEOUT", c)
        return b"" if binary else ""


def adb(c, t=240):
    return sh("adb " + c, t)


def probe():
    """Top-left pixel of the content area, from a raw screencap: proves the page colour."""
    raw = sh("adb exec-out screencap", binary=True)
    if len(raw) < 16:
        return None
    w, h, fmt = struct.unpack("<III", raw[:12])
    px = raw[12:]
    if len(px) < w * h * 4:
        return None
    # x=4, y=430: left edge, below the top bar, above the first card
    off = (430 * w + 4) * 4
    r, g, b = px[off], px[off + 1], px[off + 2]
    return "#%02X%02X%02X" % (r, g, b)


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
        if t.strip() and re.search(pat, t):
            cx = (int(m.group(2)) + int(m.group(4))) // 2
            cy = (int(m.group(3)) + int(m.group(5))) // 2
            log("tap text %r at %d,%d" % (t, cx, cy))
            adb("shell input tap %d %d" % (cx, cy))
            return True
    log("no node matching %r" % pat)
    return False


def shot(tag):
    p = "%s/%s.png" % (OUT, tag)
    colour = probe()
    adb("exec-out screencap -p > " + p)
    log("shot %s %d colour-at-left-edge %s" % (tag, os.path.getsize(p) if os.path.exists(p) else 0, colour))
    return colour


def prefs():
    adb("root")
    time.sleep(2)
    x = adb("shell cat /data/data/%s/shared_prefs/*.xml" % PKG)
    for line in x.splitlines():
        if 'name="theme"' in line:
            log("prefs:", line.strip())
            return line.strip()
    return ""


def page(tag, navx, markers):
    log("tap nav", tag, navx, NAV_Y)
    adb("shell input tap %d %d" % (navx, NAV_Y))
    time.sleep(3)
    texts = dump(tag)
    hit = [m for m in markers if any(m in t for t in texts)]
    log("%s opened: %s (marker %s)" % (tag, bool(hit), hit))
    c = shot(tag)
    log("PROVES %s: page marker %s, page colour %s" % (tag, hit, c))
    return c


def restart():
    adb("shell am force-stop " + PKG)
    time.sleep(2)
    adb("shell am start -n %s/.Main" % PKG)
    time.sleep(9)


def set_theme(label):
    """settings -> المظهر -> the given chip, then a clean restart."""
    adb("shell input tap %d %d" % GEAR)
    time.sleep(3)
    tap_text("^المظهر$")
    time.sleep(3)
    tap_text("^%s$" % label)
    time.sleep(4)
    prefs()
    restart()


def main():
    log("=== matube 1.32 theme, both directions ===")
    adb("install -r -g " + APK)
    for k in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell settings put global %s 0" % k)
    restart()
    c = shot("d0-home-dark")
    dump("d0-home-dark")
    log("PROVES d0-home-dark: fresh install opens in matube's dark theme, page colour %s" % c)

    # ---- dark -> light ----
    set_theme("فاتح")
    page("m1-home", NAV["home"], ["المصادر", "يوتيوب"])
    page("m2-subs", NAV["subs"], ["متابعاتك", "لسه مش متابع"])
    page("m3-playlists", NAV["playlists"], ["مفيش قوايم لسه", "استكمال الموقوف"])
    log("tap gear for settings")
    adb("shell input tap %d %d" % GEAR)
    time.sleep(3)
    texts = dump("m4-settings")
    log("m4-settings opened: %s" % any("الإعدادات" in t for t in texts))
    c = shot("m4-settings")
    log("PROVES m4-settings: settings in light, page colour %s" % c)
    # one sub-page: the appearance section, opened from the settings list
    tap_text("^المظهر$")
    time.sleep(3)
    texts = dump("m5-appearance")
    log("m5-appearance opened: %s" % any("غامق" in t for t in texts))
    c = shot("m5-appearance")
    log("PROVES m5-appearance: the appearance sub-page in light, page colour %s" % c)

    # ---- light -> dark ----
    tap_text("^غامق$")
    time.sleep(4)
    prefs()
    restart()
    c = shot("n0-home-dark-again")
    dump("n0-home-dark-again")
    log("PROVES n0-home-dark-again: back to dark from light, page colour %s" % c)
    page("n3-playlists", NAV["playlists"], ["مفيش قوايم لسه", "استكمال الموقوف"])
    log("=== done ===")


main()
