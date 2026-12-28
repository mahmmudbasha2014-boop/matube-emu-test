#!/usr/bin/env python3
"""matube 1.32: the six screens, and a real clip through the player.

Answers three questions with evidence, not status:

  1. does a real video play (name, how far it got, any crash)
  2. did ExoPlayer's setDataSource pass or fail (0x80000000 = no decoder in this image)
  3. six screens: home, playlists (القوايم), player, settings, search, subscriptions

Each shot is written to shots/ and its page marker logged. The player gets two frames four
seconds apart: identical bytes mean the picture never changed.
"""
import os, re, struct, subprocess, time

PKG = "app.mahmoud.downloader"
APK = "/tmp/matube.apk"
CLIP = "fixtures/clip.mp4"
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
        out = (r.stdout or b"").decode("utf-8", "replace")
        err = r.stderr.decode("utf-8", "replace")
        return out + (("\n[stderr] " + err) if err.strip() else "")
    except subprocess.TimeoutExpired:
        log("TIMEOUT", c)
        return b"" if binary else ""


def adb(c, t=240):
    return sh("adb " + c, t)


def xml(tag):
    adb("shell uiautomator dump /sdcard/w.xml")
    x = adb("shell cat /sdcard/w.xml")
    open("%s/dump-%s.xml" % (OUT, tag), "w").write(x)
    return x


def dump(tag):
    x = xml(tag)
    texts = [t for t in re.findall(r'text="([^"]+)"', x) if t.strip()]
    descs = [d for d in re.findall(r'content-desc="([^"]+)"', x) if d.strip()]
    log("--- dump %s (%d text nodes, %d descriptions)" % (tag, len(texts), len(descs)))
    for t in texts:
        log("   %r" % t[:60])
    for d in descs:
        log("   desc %r" % d[:60])
    return texts, descs, x


def tap_node(x, pat):
    for m in re.finditer(r'(?:text|content-desc)="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        label = m.group(1)
        if label.strip() and re.search(pat, label):
            cx = (int(m.group(2)) + int(m.group(4))) // 2
            cy = (int(m.group(3)) + int(m.group(5))) // 2
            log("tap %r at %d,%d" % (label, cx, cy))
            adb("shell input tap %d %d" % (cx, cy))
            return True
    log("no node matching %r" % pat)
    return False


def shot(tag):
    p = "%s/%s.png" % (OUT, tag)
    for _ in range(3):
        adb("exec-out screencap -p > " + p)
        if os.path.exists(p) and os.path.getsize(p) > 5000:
            log("shot %s %d" % (tag, os.path.getsize(p)))
            return os.path.getsize(p)
        time.sleep(3)
    log("shot %s FAILED" % tag)
    return 0


def page(tag, navx, markers):
    adb("shell input tap %d %d" % (navx, NAV_Y))
    time.sleep(3)
    texts, _, _ = dump(tag)
    hit = [m for m in markers if any(m in t for t in texts)]
    shot(tag)
    log("PROVES %s: markers %s" % (tag, hit))
    return hit


def restart():
    adb("shell am force-stop " + PKG)
    time.sleep(2)
    adb("shell am start -n %s/.Main" % PKG)
    time.sleep(9)


def main():
    log("=== matube 1.32: six screens and a real clip ===")
    log("install:", adb("install -r -g " + APK, 500))
    log("version:", adb("shell dumpsys package %s | grep -m1 versionCode" % PKG, 120).strip())
    for k in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell settings put global %s 0" % k)
    adb("shell settings put global hide_error_dialogs 1")
    restart()

    # 1. home
    shot("s1-home")
    dump("s1-home")

    # 2. subscriptions
    page("s2-subs", NAV["subs"], ["متابعاتك", "لسه مش متابع", "متابعة"])

    # 3. playlists / القوايم
    page("s3-playlists", NAV["playlists"], ["مفيش قوايم لسه", "استكمال الموقوف", "قايمة جديدة"])

    # 4. settings, from the gear in the top bar
    adb("shell input tap %d %d" % GEAR)
    time.sleep(3)
    texts, _, _ = dump("s4-settings")
    shot("s4-settings")
    log("PROVES s4-settings: settings open %s" % any("الإعدادات" in t for t in texts))
    adb("shell input keyevent 4")  # back to home
    time.sleep(3)

    # 5. search: the magnifier in the top bar calls show(9). The bar's icons carry no
    # content-desc, so try the positions that the 1080-wide header puts them at and verify
    # each attempt by looking for the search box itself (hint: ابحث أو الصق رابط).
    opened = False
    for (x, y) in ((384, 219), (344, 219), (424, 219), (384, 240), (384, 200)):
        adb("shell input tap %d %d" % (x, y))
        time.sleep(3)
        probe = xml("s5-search-probe")
        if "EditText" in probe or "ابحث أو الصق رابط" in probe:
            log("search pane opened by tapping %d,%d" % (x, y))
            opened = True
            break
        log("no search box after tapping %d,%d" % (x, y))
    time.sleep(1)
    texts2, descs2, x2 = dump("s5-search")
    shot("s5-search")
    log("PROVES s5-search: opened=%s, box=%s"
        % (opened, "ابحث أو الصق رابط" in x2 or "EditText" in x2))
    adb("shell input keyevent 4")
    time.sleep(2)

    # 6. player with a real clip
    adb("root")
    time.sleep(3)
    log("whoami:", adb("shell whoami", 60).strip())
    log("clip on disk:", os.path.getsize(CLIP) if os.path.exists(CLIP) else "MISSING")
    m = re.search(r"uid:(\d+)", adb("shell pm list packages -U | grep %s" % PKG, 120))
    uid = m.group(1) if m else ""
    log("uid:", uid)
    dest = "/data/data/%s/files/clip.mp4" % PKG
    adb("push %s /data/local/tmp/clip.mp4" % CLIP, 180)
    adb('shell "mkdir -p /data/data/%s/files"' % PKG, 60)
    adb('shell "cp /data/local/tmp/clip.mp4 %s"' % dest, 60)
    adb("shell chmod 660 " + dest, 60)
    if uid:
        adb("shell chown %s:%s %s" % (uid, uid, dest), 60)
    adb("shell restorecon " + dest, 60)
    log("file:", adb("shell ls -lZ " + dest, 60).strip())
    if "No such file" in adb("shell ls " + dest, 60):
        log("the clip is not on the device; stopping before the player")
        log("=== done ===")
        return

    adb("shell am force-stop " + PKG)
    adb("logcat -c", 60)
    time.sleep(2)
    log("start player:", adb('shell am start -W -n %s/.Player --es uri "file://%s" --es title "clip.mp4"' % (PKG, dest), 180))
    time.sleep(6)
    shot("s6-player-a")
    time.sleep(4)
    shot("s6-player-b")
    a = open(os.path.join(OUT, "s6-player-a.png"), "rb").read()
    b = open(os.path.join(OUT, "s6-player-b.png"), "rb").read()
    log("frames moved:", a != b, "(%d vs %d bytes)" % (len(a), len(b)))
    texts, _, _ = dump("s6-player")
    clocks = [t for t in texts if re.match(r"^\d{1,2}:\d{2}", t) or ":" in t]
    log("player time labels:", clocks[:8])

    log("== exoplayer + matube log ==")
    log(adb("shell logcat -d | grep -iE 'ExoPlayer|MediaCodec|setDataSource|cannot play|matube' | tail -50", 120)[:5000])
    log("== crash ==")
    crash = adb("logcat -d -b crash -t 60", 120)[:1500]
    log(crash if crash.strip() else "(empty)")
    log("=== done ===")


main()
