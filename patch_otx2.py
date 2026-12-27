p = '/tmp/emu-test/otx/screens.py'
s = open(p).read()

# Exact coordinates read off the api 35 dump: the top bar Settings at (696,218) and the bottom
# navigation at y=2193 (Home 112, Subscriptions 325, Playlists 540, History 754, More 969).
s = s.replace('''    nodes = dump("c0-before-settings")
    if not tap_text(nodes, r"settings|إعدادات"):
        tapxy(0.645, 0.094, "gear")''',
'''    nodes = dump("c0-before-settings")
    adb("shell input tap 696 218")   # Settings in the top bar''')

s = s.replace('''    nodes = dump("e0-home")
    if not tap_text(nodes, r"^subs$|subscriptions|اشتراكات"):
        tapxy(0.30, 0.928, "subs")''',
'''    nodes = dump("e0-home")
    adb("shell input tap 325 2193")   # Subscriptions in the bottom navigation''')

s = s.replace('''    if not tap_text(nodes, r"playlists|قوايم"):
        tapxy(0.50, 0.928, "playlists")''',
'''    adb("shell input tap 540 2193")   # Playlists in the bottom navigation''')

open(p, 'w').write(s)
print('taps now use the dumped coordinates')
