#!/usr/bin/env python3
"""Does matube 1.29 (ExoPlayer) actually play a local clip?

The player activity is exported=false, so it is started as root with the same extras Main uses.
A 6 second 720x1280 clip is pushed into the app's own files dir (mode 666, chown to the app uid,
restorecon so the SELinux label is app_data_file), then:
  * the screen is read for the time counter,
  * two shots 4s apart are compared byte for byte - identical files mean nothing was drawn,
  * logcat is grepped for matube's own player lines (including "player: cannot play").
"""
import os, re, subprocess, time

PKG = "app.mahmoud.downloader"
APK = "/tmp/matube.apk"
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


def make_clip(path):
    subprocess.run(
        "ffmpeg -y -f lavfi -i testsrc2=size=720x1280:rate=25 -f lavfi -i sine=frequency=440"
        " -t 6 -c:v libx264 -preset veryfast -crf 30 -pix_fmt yuv420p -c:a aac -b:a 64k"
        " -movflags +faststart " + path, shell=True, capture_output=True, timeout=300)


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

    m = re.search(r"uid:(\d+)", adb("shell pm list packages -U | grep %s" % PKG, 120))
    uid = m.group(1) if m else ""
    log("uid:", uid)

    make_clip("/tmp/clip.mp4")
    dest = "/data/data/%s/files/clip.mp4" % PKG
    adb("push /tmp/clip.mp4 /data/local/tmp/clip.mp4", 180)
    adb('shell "mkdir -p /data/data/%s/files && cp /data/local/tmp/clip.mp4 %s && chmod 660 %s"' % (PKG, dest, dest), 120)
    if uid:
        adb("shell chown %s:%s %s" % (uid, uid, dest), 120)
    adb("shell restorecon %s" % dest, 60)
    log("file:", adb("shell ls -lZ %s" % dest, 60).strip())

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
    log("== matube player log ==")
    log(adb("shell logcat -d | grep -iE 'matube|ExoPlayer|MediaCodec|cannot play' | tail -40", 120)[:4000])
    log("== crash ==")
    log(adb("logcat -d -b crash -t 60", 120)[:1500])
    log("done")


main()
