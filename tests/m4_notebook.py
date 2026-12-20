import asyncio
# M4 notebook test. Needs the suspect brain running (any provider). Starts Play-in-Editor, checks
# the notebook is on screen and empty, examines the programme with the Interact action and checks
# that the notebook names it and holds it, and that Tab's event opens and closes the panel.
# Set SHOT_DIR and OUT_FILE (paths or None) before running.
import json, time, base64, os

res = {'checks': [], 'pass': True}
def page(nb):
    return ' | '.join(str(c.get_editor_property('RowTitle').get_text()) + ': ' + str(c.get_editor_property('RowText').get_text()) for c in nb.get_editor_property('List').get_all_children())

def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
if not les.is_in_play_in_editor():
    les.editor_request_begin_play()
try:
    world = None
    for _ in range(600):
        await asyncio.sleep(0.05)
        world = ues.get_game_world()
        if world and unreal.GameplayStatics.get_player_pawn(world, 0):
            break
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    for _n in range(15):                      # the title screen comes first: wait for the AI line, then press Begin
        await asyncio.sleep(0.1)
    for _w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_Title').generated_class(), True):
        _w.get_editor_property('BtnBegin').on_clicked.broadcast()
    await asyncio.sleep(0.3)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    # These checks start from what Nico saw and two study clues. The brain's test-only /give hands them over,
    # so the brain itself can run clean (no starting items), as a player's does.
    _gid = str(unreal.GameplayStatics.get_game_mode(world).get_editor_property('GameId'))
    _body = json.dumps({'game': _gid, 'items': ['T1', 'C07', 'C09']}).encode()
    _r, _wr = await asyncio.open_connection('127.0.0.1', 8765)
    _wr.write(b'POST /give HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: ' + str(len(_body)).encode() + b'\r\n\r\n' + _body)
    await _wr.drain()
    await _r.read()
    _wr.close()
    await asyncio.sleep(2.0)
    for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_KeySetup').generated_class(), True):
        w.get_editor_property('BtnClose').on_clicked.broadcast()      # no key saved: put the key screen away
    await asyncio.sleep(0.3)

    nb = pawn.get_editor_property('Notebook')
    check('The notebook is on screen from the start', nb is not None and nb.is_in_viewport())
    panel, body, toast = nb.get_editor_property('Panel'), nb.get_editor_property('Body'), nb.get_editor_property('Toast')
    check('Its panel starts closed', not panel.is_visible())
    nb.call_method('Toggle')
    await asyncio.sleep(1.0)
    # M4: every game starts holding the three stub items (PLAN.md M4), so the page is not empty
    start = page(nb) or str(body.get_text())
    check('Tab opens it, showing only what the game starts with', panel.is_visible() and ('Nothing yet' in start or ('NICO SAW' in start and 'PROGRAMME' not in start)), start[:60])
    nb.call_method('Toggle')
    await asyncio.sleep(0.2)
    check('Tab closes it again', not panel.is_visible())

    dcls = unreal.load_asset('/Game/InspectionSystemPro/Blueprints/Core/BP_DocumentInspectionActor').generated_class()
    docs = list(unreal.GameplayStatics.get_all_actors_of_class(world, dcls))
    prog = [d for d in docs if 'C01' in str(d.get_editor_property('inspection_content').get_name())][0]
    check('The programme carries its clue id', [str(t) for t in prog.tags][:1] == ['C01'], [str(t) for t in prog.tags])
    ploc = prog.get_actor_location()
    pawn.set_actor_location(unreal.Vector(ploc.x + 62, ploc.y + 62, 92), False, True)
    for _ in range(2):
        eye = pawn.get_actor_eyes_view_point()[0]
        pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, ploc))
        await asyncio.sleep(0.9)
    pawn.call_method('InjectAction', (unreal.load_asset('/Game/Nocturne/Input/IA_Interact'), unreal.Vector(1, 0, 0)))
    named = None
    t0 = time.time()
    while time.time() - t0 < 6.0:
        await asyncio.sleep(0.05)
        if str(toast.get_text()):
            named = time.time() - t0
            break
    check('Examining the programme is named by the notebook', named is not None and 'programme' in str(toast.get_text()).lower(), str(toast.get_text()))
    if SHOT_DIR:
        os.makedirs(SHOT_DIR, exist_ok=True)
        await asyncio.sleep(1.5)
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, 'm4-examine-notebook.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
    prog.call_method('EndInspectionClient')
    await asyncio.sleep(1.0)
    nb.call_method('Toggle')
    await asyncio.sleep(1.0)
    check('The notebook now holds the programme', 'PRINTED PROGRAMME' in page(nb), page(nb)[-120:])
    if SHOT_DIR:
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, 'm4-notebook-open.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
    await asyncio.sleep(6.0)
    check('The naming line clears after a few seconds', str(toast.get_text()) == '', str(toast.get_text()))
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)