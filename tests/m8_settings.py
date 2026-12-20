# M8: the Settings screen, from the title and from the pause menu. Presses every tab and checks that its page, and only
# its page, shows (Jacob's play test, 2026-12-20: Controls, Sound and AI service left Picture up). Then, on each tab
# that has rows, steps one harmless row one way and back and checks the value on the screen followed both times, so
# every page is known to reach the helper. Each value is left as it was found. A picture of every page in both places.
import unreal, json, asyncio, os, base64
SHOT_DIR = globals().get('SHOT_DIR', '')
OUT_FILE = globals().get('OUT_FILE', '')
TABS = ['picture', 'ai', 'sound', 'speaking', 'text', 'controls']
# One row per tab that neither asks "Keep this?" nor turns the quality preset to Custom.
ROWS = {'picture': 'motion_blur', 'sound': 'vol_music', 'speaking': 'show_heard', 'text': 'subtitle_size', 'controls': 'mouse_speed'}
res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
try:
    les.editor_request_begin_play()
    world = None
    for _ in range(100):
        await asyncio.sleep(0.1)
        world = ues.get_game_world()
        if world and unreal.GameplayStatics.get_player_pawn(world, 0):
            break
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    async def shot(name):
        if not SHOT_DIR:
            return
        os.makedirs(SHOT_DIR, exist_ok=True)
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
    def screens(name):
        return [w for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/' + name).generated_class(), True) if w.is_in_viewport()]
    def showing(s):
        return [t for t in TABS if s.get_editor_property('Tab_' + t).is_visible()]
    def value(s, key):
        return str(s.get_editor_property('Val_' + key).get_text())
    async def press(s, name):
        s.get_editor_property(name).on_clicked.broadcast()
        await asyncio.sleep(0.15)
    async def step(s, key, way, was):
        """Press a row's Less or More and wait for the helper's answer to change the value shown."""
        s.get_editor_property('Btn%s_%s' % (way, key)).on_clicked.broadcast()
        for _ in range(40):
            await asyncio.sleep(0.1)
            if value(s, key) != was:
                break
        return value(s, key)
    async def whole_screen(where, opener):
        """Open Settings with the menu's own button, walk every tab, try a row on each, close with Done."""
        opener.get_editor_property('BtnSettings').on_clicked.broadcast()
        await asyncio.sleep(1.2)                                   # the helper's first answer fills the rows
        ss = screens('WBP_Settings')
        check('%s: Settings opens' % where, len(ss) == 1, len(ss))
        if not ss:
            return
        s = ss[0]
        check('%s: it opens on Picture' % where, showing(s) == ['picture'], showing(s))
        for t in TABS + TABS[::-1]:                                # along the row and back, so every tab is left and entered
            await press(s, 'BtnTab_' + t)
            check('%s: the %s tab shows its page and only its page' % (where, t), showing(s) == [t], showing(s))
        for t in TABS:
            await press(s, 'BtnTab_' + t)
            await shot('settings-%s-%s' % (where, t))
            key = ROWS.get(t)
            if not key:
                continue
            was = value(s, key)
            check('%s: %s has a value from the helper' % (where, key), was != '', was)
            first = 'More' if s.get_editor_property('BtnMore_' + key).get_is_enabled() else 'Less'
            there = await step(s, key, first, was)
            check('%s: %s on %s changes the value shown' % (where, first, key), there != was, '%s -> %s' % (was, there))
            back = await step(s, key, 'Less' if first == 'More' else 'More', there)
            check('%s: %s is put back as it was' % (where, key), back == was, '%s -> %s -> %s' % (was, there, back))
        check('%s: no "Keep this?" was raised' % where, not s.get_editor_property('KeepPanel').is_visible())
        await press(s, 'BtnTab_picture')
        await press(s, 'BtnDone')
        check('%s: Done puts Settings away' % where, len(screens('WBP_Settings')) == 0)
    await asyncio.sleep(1.5)
    t = screens('WBP_Title')
    check('The title screen is first', len(t) == 1)
    if t:
        await whole_screen('title', t[0])
        check('The title is still there under Settings', len(screens('WBP_Title')) == 1)
        t[0].get_editor_property('BtnBegin').on_clicked.broadcast()
        await asyncio.sleep(0.8)
        for w in screens('WBP_KeySetup'):
            w.get_editor_property('BtnClose').on_clicked.broadcast()
        await asyncio.sleep(0.3)
    pawn.call_method('OpenPause')
    await asyncio.sleep(0.3)
    p = screens('WBP_Pause')
    check('The pause menu opens', len(p) == 1)
    if p:
        await whole_screen('pause', p[0])
        check('The game is still paused under Settings', unreal.GameplayStatics.is_game_paused(world) and len(screens('WBP_Pause')) == 1)
        p[0].get_editor_property('BtnResume').on_clicked.broadcast()
        await asyncio.sleep(0.2)
        check('Resume puts the pause menu away and play goes on', len(screens('WBP_Pause')) == 0 and not unreal.GameplayStatics.is_game_paused(world))
except Exception as e:
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)
