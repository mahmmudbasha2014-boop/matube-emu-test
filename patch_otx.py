p = '/tmp/emu-test/otx/screens.py'
s = open(p).read()

helper = '''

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
'''
if 'def clear_dialog' not in s:
    s = s.replace('\n\ndef main():', helper + '\n\ndef main():', 1)

pairs = [
    ('''    time.sleep(14)
    nodes = dump("a0-first")''', '''    time.sleep(14)
    clear_dialog()
    nodes = dump("a0-first")'''),
    ('''    shot("b0-home")''', '''    clear_dialog()
    shot("b0-home")'''),
    ('''    time.sleep(9)
    shot("d1-settings")''', '''    time.sleep(9)
    clear_dialog()
    shot("d1-settings")'''),
    ('''    time.sleep(10)
    shot("d2-subscriptions")''', '''    time.sleep(10)
    clear_dialog()
    shot("d2-subscriptions")'''),
    ('''    time.sleep(10)
    shot("d3-playlists")''', '''    time.sleep(10)
    clear_dialog()
    shot("d3-playlists")'''),
    ('''    time.sleep(10)
    shot("d4-player")''', '''    time.sleep(10)
    clear_dialog()
    shot("d4-player")'''),
]
for old, new in pairs:
    if old in s and 'clear_dialog()\n' not in new.split(old)[0][-30:]:
        s = s.replace(old, new, 1)

open(p, 'w').write(s)
print('clear_dialog calls:', s.count('clear_dialog()'))
