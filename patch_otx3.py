p = '/tmp/emu-test/otx/screens.py'
s = open(p).read()

# Before every tap: clear any ANR dialog and prove the app is the screen in front. The earlier
# runs tapped straight into a dialog that was sitting on top, so the taps never reached the app.
helper = '''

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
'''
if 'def ready(' not in s:
    s = s.replace('\n\ndef main():', helper + '\n\ndef main():', 1)

s = s.replace('''    nodes = dump("c0-before-settings")
    adb("shell input tap 696 218")   # Settings in the top bar
    time.sleep(9)
    clear_dialog()
    shot("d1-settings")
    dump("d1-settings")''',
'''    ready("c0")
    tap_and_check("d1-settings", 696, 218, "settings")
    clear_dialog()
    shot("d1-settings")
    dump("d1-settings")''')

s = s.replace('''    adb("shell am start -W -n %s/.MainActivity" % PKG, 120)
    time.sleep(10)
    nodes = dump("e0-home")
    adb("shell input tap 325 2193")   # Subscriptions in the bottom navigation
    time.sleep(10)
    clear_dialog()
    shot("d2-subscriptions")
    dump("d2-subscriptions")''',
'''    adb("shell am start -W -n %s/.MainActivity" % PKG, 120)
    time.sleep(10)
    ready("e0")
    tap_and_check("d2-subscriptions", 325, 2193, "subscriptions")
    clear_dialog()
    shot("d2-subscriptions")
    dump("d2-subscriptions")''')

s = s.replace('''    adb("shell input tap 540 2193")   # Playlists in the bottom navigation
    time.sleep(10)
    clear_dialog()
    shot("d3-playlists")
    dump("d3-playlists")''',
'''    tap_and_check("d3-playlists", 540, 2193, "playlists")
    clear_dialog()
    shot("d3-playlists")
    dump("d3-playlists")''')

open(p, 'w').write(s)
print('ready()/tap_and_check() wired:', s.count('tap_and_check('))
