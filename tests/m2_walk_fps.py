import asyncio
# M2 walk-coverage and frame-rate test. Starts Play-in-Editor in Lvl_Parlor and checks that
# (a) every point of the parlor and terrace floor has ground under it, (b) the player, walking
# hard in eight directions from three start points, never falls or leaves the playable area,
# and (c) the frame rate over a 5 s sample. Returns results as JSON text.
# Run through unreal-mcp execute_python. Set OUT_FILE (a path or None) before running.
import json, time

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
for _n in range(15):                      # the title screen comes first: wait for the AI line, then press Begin
    await asyncio.sleep(0.1)
for _w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_Title').generated_class(), True):
    _w.get_editor_property('BtnBegin').on_clicked.broadcast()
await asyncio.sleep(0.3)
pc = unreal.GameplayStatics.get_player_controller(world, 0)
await asyncio.sleep(1.0)

# Playable area (cm): parlor interior and terrace, with a small margin for wall thickness.
AREAS = {'parlor': (-600, 600, -400, 400), 'terrace': (-630, 1430, 430, 930)}
def inside(p, margin=60):
    for (x0, x1, y0, y1) in AREAS.values():
        if x0 - margin <= p.x <= x1 + margin and y0 - margin <= p.y <= y1 + margin:
            return True
    # the three door openings join the two areas between y 400 and 430
    return -600 <= p.x <= 600 and 340 <= p.y <= 490

# (a) ground under every grid point
holes = []
n = 0
for (x0, x1, y0, y1) in AREAS.values():
    x = x0 + 40
    while x <= x1 - 40:
        y = y0 + 40
        while y <= y1 - 40:
            n += 1
            hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 300), unreal.Vector(x, y, -200),
                unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [pawn], unreal.DrawDebugTrace.NONE, True)
            if hit is None:
                holes.append((x, y))
            y += 80
        x += 80
check('Ground under every floor grid point', not holes, '%d points, %d holes %s' % (n, len(holes), holes[:5]))

# (a2) stand the player on every grid point: they must settle on solid ground inside the area
bad = []
stood = 0
for (x0, x1, y0, y1) in AREAS.values():
    x = x0 + 40
    while x <= x1 - 40:
        y = y0 + 40
        while y <= y1 - 40:
            pawn.set_actor_location(unreal.Vector(x, y, 200), False, True)
            await asyncio.sleep(0.05)
            ts = time.time()
            while time.time() - ts < 2.0 and pawn.get_movement_component().is_falling():
                await asyncio.sleep(0)
            p = pawn.get_actor_location()
            stood += 1
            stairhead = -470 <= x <= -390 and 830 <= y <= 910     # M5: the garden steps go down from here, so the player is meant to descend
            if not stairhead and (pawn.get_movement_component().is_falling() or p.z < 50 or not inside(p)):
                bad.append((x, y, round(p.x), round(p.y), round(p.z)))
            y += 80
        x += 80
check('Player can stand at every floor grid point without falling out', not bad, '%d points, %d bad %s' % (stood, len(bad), bad[:5]))

# (b) walk hard in eight directions from three start points
ia_move = unreal.load_asset('/Game/Input/Actions/IA_Move')
STARTS = [(-350, 250), (300, -200), (400, 680)]
min_z = 1e9
escapes = []
dist_total = 0.0
for (sx, sy) in STARTS:
    for yaw in range(0, 360, 45):
        pawn.set_actor_location(unreal.Vector(sx, sy, 100), False, True)
        pc.set_control_rotation(unreal.Rotator(0, yaw, 0))
        await asyncio.sleep(0.15)
        p0 = pawn.get_actor_location()
        t0 = time.time()
        while time.time() - t0 < 3.0:
            pawn.call_method('InjectAction', (ia_move, unreal.Vector(0, 1, 0)))
            await asyncio.sleep(0)
            p = pawn.get_actor_location()
            min_z = min(min_z, p.z)
            if not inside(p) or p.z < 50:
                escapes.append((sx, sy, yaw, round(p.x), round(p.y), round(p.z)))
                break
        dist_total += (pawn.get_actor_location() - p0).length()
check('Player never falls (lowest height stays on the floor)', min_z > 50, 'lowest z %.0f cm' % min_z)
check('Player never leaves the parlor and terrace', not escapes, '%d walks, %.0f m walked, escapes %s' % (len(STARTS) * 8, dist_total / 100.0, escapes[:5]))

# (c) frame rate: stand at the player start looking across the room
pawn.set_actor_location(unreal.Vector(-350, 250, 100), False, True)
pc.set_control_rotation(unreal.Rotator(0, 0, 0))
await asyncio.sleep(1.0)
dts = []
t0 = time.time()
f0 = unreal.SystemLibrary.get_frame_count()
while time.time() - t0 < 5.0:
    await asyncio.sleep(0)
    dts.append(unreal.GameplayStatics.get_world_delta_seconds(world))
elapsed = time.time() - t0
frames = unreal.SystemLibrary.get_frame_count() - f0
fps = frames / elapsed
worst = max(dts) * 1000.0
res['fps'] = {'average': round(fps, 1), 'frames': frames, 'seconds': round(elapsed, 2), 'worst_frame_ms': round(worst, 1)}
# Capped at 60 the engine measures 59.96 to 60.04: judge the figure that is printed, so
# a line reading "60.0 fps" can never fail a 60 fps check.
check('Average frame rate is 60 fps or better', round(fps, 1) >= 60.0, '%.1f fps, worst frame %.1f ms' % (fps, worst))

les.editor_request_end_play()
if OUT_FILE:
    open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)
