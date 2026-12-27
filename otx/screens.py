#!/usr/bin/env python3
"""Photograph the four OpenTubeX screens that were still missing: player, settings,
subscriptions, playlists.

The app is a Capacitor shell with a WebView UI, so everything is read off the screen: a
uiautomator dump names the nodes, text matching taps them, and the bottom navigation is
tapped at its known positions when the dump has no labels. Every screen gets a screenshot
and a dump next to it, so a shot without a label is still traceable.
"""
import os, re, subprocess, time
import xml.etree.ElementTree as ET

PKG = "org.opentubex.app"
APK = "/tmp/otx.apk"
VIDEO = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
OUT = "shots"
os.makedirs(OUT, exist_ok=True)
LOG = open("otx-log.txt", "a")
W, H = 1080, 2340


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
    log("EMPTY shot", n)
    return False


def dump(n):
    adb("shell uiautomator dump /data/local/tmp/ui.xml", 120)
    adb("pull /data/local/tmp/ui.xml %s/%s.xml" % (OUT, n), 120)
    try:
        root = ET.parse("%s/%s.xml" % (OUT, n)).getroot()
    except Exception as e:
        log("xml failed", n, e)
        return []
    out = []
    for nd in root.iter("node"):
        m = re.findall(r"\d+", nd.get("bounds") or "")
        if len(m) != 4:
            continue
        x1, y1, x2, y2 = map(int, m)
        out.append(dict(text=nd.get("text", ""), desc=nd.get("content-desc", ""),
                        cx=(x1 + x2) // 2, cy=(y1 + y2) // 2))
    log("--- %s (%d nodes)" % (n, len(out)))
    for x in out:
        if x["text"] or x["desc"]:
            log("   %r %r c=(%d,%d)" % (x["text"][:45], x["desc"][:30], x["cx"], x["cy"]))
    return out


def tap_text(nodes, pat):
    for x in nodes:
        for v in (x["text"], x["desc"]):
            if v and re.search(pat, v, re.I):
                log("tap %r" % v[:40])
                adb("shell input tap %d %d" % (x["cx"], x["cy"]))
                return True
    return False


def tapxy(fx, fy, label):
    log("tapxy", label)
    adb("shell input tap %d %d" % (int(W * fx), int(H * fy)))


def clear_dialog(n=3):
    """The api 35 image ANRs the launcher and its dialog covers everything: tap Wait until gone."""
    for i in range(n):
        nodes = dump("z%d-dialog" % i)
        hit = None
        for x in nodes:
            t = (x["text"] or "")
            if "isn't responding" in t or "not responding" in t:
                hit = x
                break
        if hit is None:
            return
        log("ANR dialog on screen:", hit["text"][:40])
        for x in nodes:
            if (x["text"] or "").strip() in ("Wait", "Close app"):
                log("tap", x["text"], x["cx"], x["cy"])
                adb("shell input tap %d %d" % (x["cx"], x["cy"]))
                break
        time.sleep(3)


def ready(tag):
    """Clear dialogs until OpenTubeX is the screen in front; return its nodes."""
    for i in range(4):
        clear_dialog(1)
        nodes = dump("%s-ready%d" % (tag, i))
        texts = " ".join((x["text"] or "") + " " + (x["desc"] or "") for x in nodes)
        if "OpenTubeX" in texts:
            return nodes
        time.sleep(4)
    return nodes


def tap_and_check(tag, x, y, marker):
    log("tap", tag, x, y)
    adb("shell input tap %d %d" % (x, y))
    time.sleep(9)
    nodes = dump(tag + "-after")
    texts = " ".join((n["text"] or "") + " " + (n["desc"] or "") for n in nodes)
    log(tag, "opened:" , marker.lower() in texts.lower())
    return nodes


def main():
    adb("wait-for-device", 400)
    for s in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell settings put global %s 0" % s)
    adb("shell settings put global hide_error_dialogs 1")
    log("webview:", adb("shell dumpsys webviewupdate | grep -m1 'Current WebView package'", 60).strip())
    log("install:", adb("install -r -g " + APK, 500))
    log("version:", adb("shell dumpsys package %s | grep -m1 versionName" % PKG, 120).strip())

    log("start:", adb("shell am start -W -n %s/.MainActivity" % PKG, 180))
    time.sleep(14)
    clear_dialog()
    nodes = dump("a0-first")
    if tap_text(nodes, r"start fresh|get started|continue"):
        time.sleep(8)
        nodes = dump("a1-after-start")
    for _ in range(4):
        if tap_text(nodes, r"^skip$"):
            time.sleep(5)
            nodes = dump("a2-skip")
            break
        if tap_text(nodes, r"^next$"):
            time.sleep(4)
            nodes = dump("a2-next")
            continue
        break
    shot("b0-home")

    # The player first: the device got unresponsive at the end of the last run and the player
    # shots came back empty, so the screen that matters most is captured while it is fresh.
    log("deeplink:", adb('shell am start -W -n %s/.ExternalMediaLinkActivity -a android.intent.action.VIEW -d "%s"' % (PKG, VIDEO), 180))
    time.sleep(20)
    ready("f0")
    nodes = dump("f0-watch")
    tap_text(nodes, r"^play$|تشغيل")
    time.sleep(12)
    clear_dialog()
    shot("d4-player")
    dump("d4-player")
    time.sleep(5)
    shot("d5-player-later")

    # settings: the gear in the top bar
    adb("shell am force-stop " + PKG)
    time.sleep(3)
    adb("shell am start -W -n %s/.MainActivity" % PKG, 120)
    time.sleep(12)
    ready("c0")
    tap_and_check("d1-settings", 696, 218, "settings")
    clear_dialog()
    shot("d1-settings")
    dump("d1-settings")

    # subscriptions and playlists: back to home first, then the bottom navigation
    adb("shell am force-stop " + PKG)
    time.sleep(3)
    adb("shell am start -W -n %s/.MainActivity" % PKG, 120)
    time.sleep(12)
    ready("e0")
    tap_and_check("d2-subscriptions", 325, 2193, "subscriptions")
    clear_dialog()
    shot("d2-subscriptions")
    dump("d2-subscriptions")

    tap_and_check("d3-playlists", 540, 2193, "playlist")
    clear_dialog()
    shot("d3-playlists")
    dump("d3-playlists")

    log("crash:", adb("logcat -d -b crash -t 60", 120)[:1200])
    log("done")


main()
