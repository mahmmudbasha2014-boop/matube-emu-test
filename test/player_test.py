#!/usr/bin/env python3
"""Does matube 1.29 (ExoPlayer) actually play a local clip?

The player activity is exported=false, so it is started as root with the same extras Main uses.
The clip is committed in the repo (fixtures/clip.mp4, a 6s 720x1280 test pattern) - the runner
image has no ffmpeg, and a missing source file is what killed the first attempt, so the file is
pushed and then checked before anything is started.

Then: read the counter off the screen, take two shots 4s apart and compare them byte for byte,
and grep logcat for ExoPlayer and matube's own player lines.
"""
import os, re, subprocess, time

PKG = "app.mahmoud.downloader"
APK = "/tmp/matube.apk"
CLIP = "fixtures/clip.mp4"
OUT = "shots"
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


def shot(n):
    p = os.path.join(OUT, n + ".png")
    for i in range(3):
        with open(p, "wb") as f:
            subprocess.run("adb exec-out screencap -p", shell=True, stdout=f, timeout=180)
        if os.path.exists(p) and os.path.getsize(p) > 5000:
            log("shot", n, os.path.getsize(p))
            return True
        time.sleep(4)
    return False


def main():
    adb("wait-for-device", 400)
    for s in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell settings put global %s 0" % s)
    adb("shell settings put global hide_error_dialogs 1")
    log("root:", adb("root", 120))
    time.sleep(3)
    adb("wait-for-device", 200)
    log("whoami:", adb("shell whoami", 60).strip())
    log("install:", adb("install -r -g " + APK, 500))
    log("version:", adb("shell dumpsys package %s | grep -m1 versionCode" % PKG, 120).strip())
    log("clip on disk:", os.path.getsize(CLIP) if os.path.exists(CLIP) else "MISSING")

    m = re.search(r"uid:(\d+)", adb("shell pm list packages -U | grep %s" % PKG, 120))
    uid = m.group(1) if m else ""
    log("uid:", uid)

    dest = "/data/data/%s/files/clip.mp4" % PKG
    log("push:", adb("push %s /data/local/tmp/clip.mp4" % CLIP, 180))
    log("mkdir+cp:", adb('shell "mkdir -p /data/data/%s/files"' % PKG, 60))
    log("cp:", adb('shell "cp /data/local/tmp/clip.mp4 %s"' % dest, 60))
    log("chmod:", adb("shell chmod 660 %s" % dest, 60))
    if uid:
        log("chown:", adb("shell chown %s:%s %s" % (uid, uid, dest), 60))
    log("restorecon:", adb("shell restorecon %s" % dest, 60))
    log("file:", adb("shell ls -lZ %s" % dest, 60).strip())
    if "No such file" in adb("shell ls %s" % dest, 60):
        log("the clip is not on the device; stopping before the player")
        log("done")
        return

    adb("shell am force-stop " + PKG)
    adb("logcat -c", 60)
    time.sleep(2)
    log("start player:", adb('shell am start -W -n %s/.Player --es uri "file://%s" --es title "clip.mp4"' % (PKG, dest), 180))
    time.sleep(6)
    shot("p1")
    time.sleep(4)
    shot("p2")
    a = open(os.path.join(OUT, "p1.png"), "rb").read()
    b = open(os.path.join(OUT, "p2.png"), "rb").read()
    log("frames moved:", a != b, "(%d vs %d bytes)" % (len(a), len(b)))
    log("== exoplayer + matube log ==")
    log(adb("shell logcat -d | grep -iE 'ExoPlayer|MediaCodec|matube|cannot play' | tail -45", 120)[:4500])
    log("== crash ==")
    log(adb("logcat -d -b crash -t 60", 120)[:1500])
    log("done")


main()
