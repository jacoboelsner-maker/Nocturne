# M8 (D60): the Keys list changes the game's real input. In Play mode, from the title's Settings: every key row is
# shown with its Change button; a key caught for the notebook is taken, shown, and given to the game's input
# (Enhanced Input reports it on IA_Notebook and Tab no longer is); a key another action has is refused, shown with
# why, and the input is left alone; UnmapKey puts a mapping back on the key it ships with. Every key is put back
# as it was found, so the player's own keys survive the test. Docs: docs/KEYS.md section 4.
import unreal, json, asyncio, os, base64
SHOT_DIR = globals().get('SHOT_DIR', '')
OUT_FILE = globals().get('OUT_FILE', '')
N = '/Game/Nocturne/Input/'
ACTIONS = ['forward', 'back', 'left', 'right', 'interact', 'notebook', 'pause', 'talk']     # settings.ACTIONS (a test keeps them alike)
TRY = 'F7'              # a key nothing in the game uses
res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False
def key(name):
    k = unreal.Key()
    k.set_editor_property('key_name', name)
    return k
def chord(k):
    c = unreal.InputChord()
    c.set_editor_property('key', k)
    return c
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
found = {}
try:
    les.editor_request_begin_play()
    world = None
    for _ in range(100):
        await asyncio.sleep(0.1)
        world = ues.get_game_world()
        if world and unreal.GameplayStatics.get_player_pawn(world, 0):
            break
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    await asyncio.sleep(1.0)                                   # the controller adds and registers IMC_Nocturne a frame after BeginPlay
    # 5.9's Python has no SubsystemBlueprintLibrary and will not hand out a controller's LocalPlayer: the one
    # subsystem of the player in this play session is found among the live objects instead.
    subs = [o for o in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem) if 'Default__' not in o.get_name() and o.get_world() == world]
    subs = subs or [o for o in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem) if 'Default__' not in o.get_name()]
    sub = subs[-1]
    us = sub.get_user_settings()
    check('Enhanced Input user settings are on (DefaultInput.ini)', us is not None)
    imc = unreal.load_asset(N + 'IMC_Nocturne')
    check('IMC_Nocturne is registered with them', us is not None and us.is_mapping_context_registered(imc))
    def keys_on(action):
        return sorted(str(k.get_editor_property('key_name')) for k in sub.query_keys_mapped_to_action(unreal.load_asset(N + action)))
    def current(mapping):
        rows = list(us.find_mappings_in_row(mapping)) if us else []
        def cur(m):                                # the method is not in 5.9's Python; the property may be
            for how in (lambda: m.get_current_key(), lambda: m.get_editor_property('current_key'), lambda: m.get_editor_property('default_key')):
                try:
                    return how()
                except Exception:
                    pass
            return key('Tab') if mapping.endswith('notebook') else None
        return [cur(m) for m in rows]
    for a in ACTIONS:
        found[a] = current('Nocturne_' + a)
        check('%s has a mapping named Nocturne_%s' % (a, a), len(found[a]) >= 1, found[a])
    async def shot(name):
        if not SHOT_DIR:
            return
        os.makedirs(SHOT_DIR, exist_ok=True)
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
    def screens(name):
        return [w for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/' + name).generated_class(), True) if w.is_in_viewport()]
    async def until(fn, tries=40):
        for _ in range(tries):
            await asyncio.sleep(0.1)
            if fn():
                return True
        return False
    t = screens('WBP_Title')
    check('The title screen is first', len(t) == 1)
    t[0].get_editor_property('BtnSettings').on_clicked.broadcast()
    await asyncio.sleep(1.2)
    s = screens('WBP_Settings')[0]
    s.get_editor_property('BtnTab_controls').on_clicked.broadcast()
    await asyncio.sleep(0.3)
    val = lambda a: str(s.get_editor_property('Val_key_' + a).get_text())
    note = lambda: str(s.get_editor_property('Note_controls').get_text())
    for a in ACTIONS:
        check('The %s row and its Change button are shown' % a,
              s.get_editor_property('KeyPick_' + a).is_visible() and val(a) != '', val(a))
    await shot('keys-list')
    was = val('notebook')
    s.get_editor_property('KeyPick_notebook').on_key_selected.broadcast(chord(key(TRY)))
    check('A key caught for the notebook is shown', await until(lambda: val('notebook') == TRY), '%s -> %s' % (was, val('notebook')))
    check('and given to the game\'s input', await until(lambda: TRY in keys_on('IA_Notebook')), keys_on('IA_Notebook'))
    check('and the old key no longer opens the notebook', 'Tab' not in keys_on('IA_Notebook'), keys_on('IA_Notebook'))
    await shot('keys-notebook-changed')
    s.get_editor_property('KeyPick_notebook').on_key_selected.broadcast(chord(key('W')))
    check('A key another action has is refused, and the screen says why', await until(lambda: 'already' in note()), note())
    check('and the notebook keeps its key', val('notebook') == TRY and keys_on('IA_Notebook') == [TRY], keys_on('IA_Notebook'))
    pawn.call_method('UnmapKey', args=('Nocturne_notebook',))
    check('UnmapKey puts the notebook back on Tab', await until(lambda: keys_on('IA_Notebook') == ['Tab']), keys_on('IA_Notebook'))
    s.get_editor_property('BtnDone').on_clicked.broadcast()
except Exception as e:
    res['pass'] = False
    res['error'] = repr(e)
finally:
    # The player's own keys, as they were found: given back through the screen's own way in, so the helper agrees.
    try:
        ss = screens('WBP_Settings') if world else []
        if not ss and screens('WBP_Title'):
            screens('WBP_Title')[0].get_editor_property('BtnSettings').on_clicked.broadcast()
        # Only the notebook was changed. One at a time: the screen holds one caught key while the helper answers.
        ss = screens('WBP_Settings')
        if ss and found.get('notebook'):
            ss[0].get_editor_property('KeyPick_notebook').on_key_selected.broadcast(chord(found['notebook'][0]))
            await asyncio.sleep(1.0)
        res['keys_found'] = {a: [str(k.get_editor_property('key_name')) for k in v] for a, v in found.items()}
    except Exception as e:
        res['put_back_error'] = repr(e)
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)
