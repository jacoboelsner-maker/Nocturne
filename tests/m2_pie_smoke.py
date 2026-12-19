# M2 PIE smoke test: starts Play-in-Editor in Lvl_Parlor and checks, through real Enhanced Input
# injection, that the player walks, that Interact on the placeholder suspect enters the interview
# camera within 0.5 s with the interview UI up, that a typed question gets the canned reply, and
# that leaving returns control. Writes results to RESULT (a dict) and returns it as JSON text.
# Run through unreal-mcp execute_python. Set SHOT_DIR and OUT_FILE (paths or None) before running.
import json, time, base64, os

res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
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
pc = unreal.GameplayStatics.get_player_controller(world, 0)
check('PIE starts with the detective pawn', pawn and 'BP_Detective' in pawn.get_class().get_name(), pawn.get_class().get_name() if pawn else None)
for _ in range(20):
    await asyncio.sleep(0.05)

async def shot(name):
    if not SHOT_DIR:
        return
    os.makedirs(SHOT_DIR, exist_ok=True)
    r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
    img = r['image']; data = img.get('data') if isinstance(img, dict) else img
    open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))

await shot('02-player-view')
cam_mgr = unreal.GameplayStatics.get_player_camera_manager(world, 0)
check('Camera field of view is 80', abs(cam_mgr.get_fov_angle() - 80.0) < 0.5, cam_mgr.get_fov_angle())

ia_move = unreal.load_asset('/Game/Input/Actions/IA_Move')
ia_inter = unreal.load_asset('/Game/Nocturne/Input/IA_Interact')

async def hold_move(vec, seconds):
    t0 = time.time()
    top = 0.0
    while time.time() - t0 < seconds:
        pawn.call_method('InjectAction', (ia_move, unreal.Vector(vec[0], vec[1], 0)))
        await asyncio.sleep(0)
        top = max(top, pawn.get_velocity().length())
    return top

# 1. Walking: forward for 1.5 s
p0 = pawn.get_actor_location()
top_speed = await hold_move((0, 1), 1.5)
p1 = pawn.get_actor_location()
moved = (p1 - p0).length()
check('Player walks forward (>200 cm in 1.5 s)', moved > 200, '%.0f cm' % moved)
check('Walk speed is a stroll (top speed 250 to 330 cm/s)', 250 <= top_speed <= 330, '%.0f cm/s' % top_speed)

# 2. Interaction: stand 150 cm in front of the suspect, facing it
suspect = [a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class())][0]
sloc = suspect.get_actor_location()
fwd = suspect.get_actor_forward_vector()
stand = sloc + fwd * 150.0 + unreal.Vector(0, 0, 92)
pawn.set_actor_location(stand, False, True)
look = unreal.MathLibrary.find_look_at_rotation(stand + unreal.Vector(0, 0, 60), sloc + unreal.Vector(0, 0, 150))
pc.set_control_rotation(look)
await asyncio.sleep(0.2)

cams = suspect.get_components_by_class(unreal.CameraComponent)
icam = cams[0]
t0 = time.time()
pawn.call_method('InjectAction', (ia_inter, unreal.Vector(1, 0, 0)))
entered = None
for _ in range(200):
    await asyncio.sleep(0)
    if pc.get_view_target() == suspect and (cam_mgr.get_camera_location() - icam.get_world_location()).length() < 2.0:
        entered = time.time() - t0
        break
check('Interact enters the interview camera within 0.5 s', entered is not None and entered <= 0.5, 'never' if entered is None else '%.3f s' % entered)
check('Suspect is in interview', suspect.get_editor_property('bInInterview'))
widget = suspect.get_editor_property('ActiveWidget')
check('Interview UI is on screen', widget is not None and widget.is_in_viewport())

if widget is None:
    les.editor_request_end_play()
    raise SystemExit(json.dumps(res, indent=1))
check('Mouse cursor is shown for typing', pc.get_editor_property('show_mouse_cursor'))
pq = pawn.get_actor_location()
await hold_move((0, 1), 0.6)
check('Player cannot walk during the interview', (pawn.get_actor_location() - pq).length() < 5, '%.0f cm' % (pawn.get_actor_location() - pq).length())
await shot('04-interview-view')

# 3. Canned reply to a typed line: type into the box and commit as the Enter key does
box = widget.get_editor_property('PlayerInput')
line = widget.get_editor_property('SuspectLine')
box.set_text(unreal.Text('Where were you at a quarter to eleven?'))
reply = suspect.call_method('ReplyTo', (unreal.Text('Where were you at a quarter to eleven?'),))
check('Typed line gets a canned reply', 'placeholder' in str(reply).lower(), str(reply)[:80])
RESULT_REPLY = str(reply)
# the same path the Enter key takes: the text box's commit event
box.on_text_committed.broadcast(unreal.Text('Where were you at a quarter to eleven?'), unreal.TextCommit.ON_ENTER)
await asyncio.sleep(0.1)
check('Pressing Enter shows the reply on screen and clears the box', str(line.get_text()) == str(reply) and str(box.get_text()) == '', str(line.get_text())[:60])
await asyncio.sleep(0.3)
await shot('05-interview-reply')

# 4. Leaving the interview returns control
# the same path the Esc key takes
box.on_text_committed.broadcast(unreal.Text(''), unreal.TextCommit.ON_CLEARED)
back = None
t0 = time.time()
for _ in range(200):
    await asyncio.sleep(0)
    if pc.get_view_target() == pawn:
        back = time.time() - t0
        break
await asyncio.sleep(0.5)
check('Leaving returns the camera to the player', back is not None, back)
check('Interview UI is gone', not widget.is_in_viewport())
check('Mouse cursor is hidden again', not pc.get_editor_property('show_mouse_cursor'))
p2 = pawn.get_actor_location()
await hold_move((0, -1), 0.6)
check('Player can move again after the interview', (pawn.get_actor_location() - p2).length() > 50)

les.editor_request_end_play()
if OUT_FILE:
    open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)
