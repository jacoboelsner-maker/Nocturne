# Screenshots from the real game view (Play-in-Editor), so exposure and grade are what the player sees.
# Set OUT_DIR and SHOTS before running: list of dicts name, loc (x,y,z eye position), rot (pitch,yaw).
# The player is moved so the camera sits at loc. Run through unreal-mcp execute_python.
import base64, os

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
pc = unreal.GameplayStatics.get_player_controller(world, 0)
cam = unreal.GameplayStatics.get_player_camera_manager(world, 0)
pawn.get_movement_component().set_movement_mode(unreal.MovementMode.MOVE_FLYING)
await asyncio.sleep(1.5)
os.makedirs(OUT_DIR, exist_ok=True)
out = []
# the title screen comes first now: press Begin, then put the first-run key screen away, so neither is in the pictures
await asyncio.sleep(1.5)
_tc = unreal.load_asset('/Game/Nocturne/UI/WBP_Title')
if _tc:
    for _w in unreal.WidgetLibrary.get_all_widgets_of_class(world, _tc.generated_class(), True):
        _w.get_editor_property('BtnBegin').on_clicked.broadcast()
    await asyncio.sleep(0.3)
_kc = unreal.load_asset('/Game/Nocturne/UI/WBP_KeySetup')
if _kc:
    for _w in unreal.WidgetLibrary.get_all_widgets_of_class(world, _kc.generated_class(), True):
        _w.get_editor_property('BtnClose').on_clicked.broadcast()
for s in SHOTS:
    target = unreal.Vector(*s['loc'])
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=s['rot'][0], yaw=s['rot'][1]))
    pawn.set_actor_location(target, False, True)
    await asyncio.sleep(0.1)
    # correct for the eye offset so the camera itself sits at loc
    off = cam.get_camera_location() - pawn.get_actor_location()
    pawn.set_actor_location(target - off, False, True)
    pawn.get_movement_component().set_editor_property('velocity', unreal.Vector(0, 0, 0))
    await asyncio.sleep(1.2)
    r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
    img = r['image']; data = img.get('data') if isinstance(img, dict) else img
    open(os.path.join(OUT_DIR, s['name'] + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
    out.append(s['name'])
les.editor_request_end_play()
', '.join(out)
