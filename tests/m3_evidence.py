import asyncio
# M3 evidence test: in Play-in-Editor, the player walks up to the programme on the card table, looks
# at it, presses Interact, the examine view opens, closing it works (the Back key itself is NOT
# tested here, see below), and the player
# can walk again. Run through unreal-mcp execute_python. Set SHOT_DIR and OUT_FILE first (path or None).
import json, time, base64, os, traceback

res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:300]})
    if not ok:
        res['pass'] = False

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
if not les.is_in_play_in_editor():
    les.editor_request_begin_play()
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
await asyncio.sleep(1.0)

async def shot(name):
    if not SHOT_DIR:
        return
    os.makedirs(SHOT_DIR, exist_ok=True)
    r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
    img = r['image']; data = img.get('data') if isinstance(img, dict) else img
    open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))

try:
    check('Controller is the Nocturne controller', 'BP_NocturnePlayerController' in pc.get_class().get_name(), pc.get_class().get_name())
    ccls = unreal.load_asset('/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent').generated_class()
    comp = pawn.get_component_by_class(ccls)
    check('Detective has the examine component', comp is not None)
    dcls = unreal.load_asset('/Game/InspectionSystemPro/Blueprints/Core/BP_DocumentInspectionActor').generated_class()
    docs = [d for d in unreal.GameplayStatics.get_all_actors_of_class(world, dcls) if len(d.tags) and str(d.tags[0]) in ('C01', 'C02')]   # the study has its own (tests/m5_study.py)
    check('Two pieces of evidence are in the parlor', len(docs) == 2, len(docs))
    prog = [d for d in docs if 'C01' in str(d.get_editor_property('inspection_content').get_name())][0]
    ploc = prog.get_actor_location()
    stand = unreal.Vector(ploc.x + 62, ploc.y + 62, 92)
    pawn.set_actor_location(stand, False, True)
    eye = pawn.get_actor_eyes_view_point()[0]
    pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, ploc))
    await asyncio.sleep(1.0)
    eye = pawn.get_actor_eyes_view_point()[0]
    pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, ploc))
    await asyncio.sleep(0.8)
    closest = comp.get_editor_property('closest_interactable')
    check('Looking at the programme from arm\'s reach offers it', closest is not None, closest.get_name() if closest else None)
    await shot('e1-prompt')

    ia_inter = unreal.load_asset('/Game/Nocturne/Input/IA_Interact')
    t0 = time.time()
    pawn.call_method('InjectAction', (ia_inter, unreal.Vector(1, 0, 0)))
    opened = False
    for _ in range(80):
        await asyncio.sleep(0.05)
        if comp.get_editor_property('inspection_menu_open'):
            opened = True
            break
    how = 'Interact key'
    if not opened:
        comp.call_method('Interact')
        how = 'direct call (the Interact key did not open it)'
        for _ in range(80):
            await asyncio.sleep(0.05)
            if comp.get_editor_property('inspection_menu_open'):
                opened = True
                break
    check('Interact opens the examine view', opened and how == 'Interact key', '%s, %.2f s' % (how, time.time() - t0))
    await asyncio.sleep(2.0)
    await shot('e2-examine')
    menu = prog.get_editor_property('inspection_menu_widget')
    check('The examine view is on screen', menu is not None and menu.is_in_viewport(), menu.get_class().get_name() if menu else None)
    in_suspect = False
    check('The player is held while examining', pawn.get_velocity().length() < 1.0, pawn.get_velocity().length())

    # close with the system's Back action
    cfg = comp.get_editor_property('global_inspection_config')
    back = cfg.get_editor_property('back_input_action')
    pawn.call_method('InjectAction', (back, unreal.Vector(1, 0, 0)))
    closed = False
    for _ in range(80):
        await asyncio.sleep(0.05)
        if not comp.get_editor_property('inspection_menu_open'):
            closed = True
            break
    how = 'Back key'
    if not closed:
        prog.call_method('EndInspectionClient')
        how = 'direct call (Back did not close it)'
        for _ in range(80):
            await asyncio.sleep(0.05)
            if not comp.get_editor_property('inspection_menu_open'):
                closed = True
                break
    # An injected Back action does not reach the menu (it listens through CommonUI), so the real
    # Back key is on the owner's play-check list; this check covers the close path itself.
    check('Closing the examine view works', closed, how)
    await asyncio.sleep(1.5)
    ia_move = unreal.load_asset('/Game/Input/Actions/IA_Move')
    p0 = pawn.get_actor_location()
    t0 = time.time()
    while time.time() - t0 < 1.0:
        pawn.call_method('InjectAction', (ia_move, unreal.Vector(0, -1, 0)))
        await asyncio.sleep(0)
    check('The player can walk again afterwards', (pawn.get_actor_location() - p0).length() > 80, '%.0f cm' % (pawn.get_actor_location() - p0).length())
    await shot('e3-after')
except Exception as e:
    check('Test ran without errors', False, traceback.format_exc()[-280:])
finally:
    les.editor_request_end_play()
if OUT_FILE:
    open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res)
