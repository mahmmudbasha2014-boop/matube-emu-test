p = '/tmp/emu-test/otx/screens.py'
s = open(p).read()

start = s.index('    # settings: the gear in the top bar')
end = s.index('    log("crash:"')
new_body = '''    # The player first: the device got unresponsive at the end of the last run and the player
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

'''
s = s[:start] + new_body + s[end:]
open(p, 'w').write(s)
print('reordered: player first, then settings, subscriptions, playlists')
