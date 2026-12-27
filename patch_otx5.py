p = '/tmp/emu-test/otx/screens.py'
s = open(p).read()

start = s.index('    # The player first:')
end = s.index('    # settings: the gear in the top bar')
note = '''    # No watch page in this run: opening one starts a YouTube video in the WebView and the
    # emulator goes unresponsive within seconds - every screenshot after it came back 0 bytes.
    # The player reference stays the source CSS; the three list screens are what this run takes.
'''
s = s[:start] + note + s[end:]

# subscriptions and playlists first, each from a fresh app, then settings
sub_start = s.index('    # settings: the gear in the top bar')
sub_end = s.index('    log("crash:"')
body = '''    # subscriptions: bottom navigation, second item
    adb("shell am force-stop " + PKG)
    time.sleep(3)
    adb("shell am start -W -n %s/.MainActivity" % PKG, 120)
    time.sleep(12)
    ready("e0")
    tap_and_check("d2-subscriptions", 325, 2193, "subscriptions")
    clear_dialog()
    shot("d2-subscriptions")
    dump("d2-subscriptions")

    # playlists: bottom navigation, third item, from a fresh app again
    adb("shell am force-stop " + PKG)
    time.sleep(3)
    adb("shell am start -W -n %s/.MainActivity" % PKG, 120)
    time.sleep(12)
    ready("g0")
    tap_and_check("d3-playlists", 540, 2193, "playlist")
    clear_dialog()
    shot("d3-playlists")
    dump("d3-playlists")

    # settings last: it is the one screen already captured, so it is the cheapest to lose
    adb("shell am force-stop " + PKG)
    time.sleep(3)
    adb("shell am start -W -n %s/.MainActivity" % PKG, 120)
    time.sleep(12)
    ready("c0")
    tap_and_check("d1-settings", 696, 218, "settings")
    clear_dialog()
    shot("d1-settings")
    dump("d1-settings")

'''
s = s[:sub_start] + body + s[sub_end:]
open(p, 'w').write(s)
print('player removed; subscriptions and playlists first')
