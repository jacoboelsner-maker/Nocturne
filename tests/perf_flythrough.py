# Frame-rate fly-through (PLAN.md: "60 fps ... stat capture over a scripted fly-through").
# Starts Play-in-Editor in the open level and glides the player's camera along a fixed route:
# a loop of the parlor, then the terrace out to the lemon walk. Records every frame's time and
# reports the average, the 1 percent low and the worst frame, for the whole route and per leg.
# Run through unreal-mcp execute_python. Set OUT_FILE (a path or None) before running.
# Optional: ROUTE (list of legs, see DEFAULT_ROUTE), TARGET_FPS (default 60).
# The average is the engine's frame counter over real time; the 1 percent low and worst frame come
# from each frame's own time. Half a frame per second of tolerance, for a display held at exactly 60.
# Honest limit: this measures the editor's game view at whatever size it is on screen (recorded
# in the result), not full screen at 1440p. tools\build\packaged_check.ps1 measures the packaged game.
import json, time, traceback   # the editor's Python tool takes imports at the top level only

try:
    TARGET_FPS
except NameError:
    TARGET_FPS = 60.0
try:
    ROUTE
except NameError:
    ROUTE = None

# Each leg: a name, seconds, and points (x, y, z, pitch, yaw) the camera glides through in order.
# Coordinates are cm in Lvl_Parlor: parlor x -600..600, y -400..400; terrace x -630..1430, y 430..930.
DEFAULT_ROUTE = [
    {'name': 'parlor', 'seconds': 16.0, 'points': [
        (-450, -250, 170, -5, 30), (0, -200, 170, -5, 0), (350, 150, 170, -8, -60),
        (0, 300, 170, -5, -150), (-400, 200, 170, -5, -20), (-450, -250, 170, -5, 30)]},
    {'name': 'terrace', 'seconds': 14.0, 'points': [
        (-400, 680, 170, -3, 0), (300, 720, 170, -3, 60), (900, 700, 170, -3, 0),
        (1300, 680, 170, -5, 20), (1300, 680, 170, -3, -150), (600, 650, 170, -3, -110)]},
]
route = ROUTE or DEFAULT_ROUTE

res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False

def stats(ms):
    if len(ms) < 2:
        return None
    s = sorted(ms)
    n = len(s)
    total = sum(ms)
    budget = 1000.0 / TARGET_FPS
    p99 = s[min(n - 1, int(n * 0.99))]
    return {'frames': n, 'seconds': round(total / 1000.0, 2), 'average': round(1000.0 * n / total, 1),
            'one_percent_low': round(1000.0 / p99, 1), 'worst_frame_ms': round(s[-1], 1),
            'median_frame_ms': round(s[n // 2], 2),
            'percent_under_target': round(100.0 * len([m for m in ms if m > budget]) / n, 2)}

def lerp(a, b, t):
    return a + (b - a) * t

def lerp_angle(a, b, t):
    d = (b - a + 180.0) % 360.0 - 180.0
    return a + d * t

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
try:
    if not les.is_in_play_in_editor():
        les.editor_request_begin_play()
    world = None
    pawn = None
    for _ in range(600):
        await asyncio.sleep(0.05)
        world = ues.get_game_world()
        if world and unreal.GameplayStatics.get_player_pawn(world, 0):
            break
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
    check('The game starts', pawn is not None)
    if pawn is not None:
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        pawn.get_movement_component().set_movement_mode(unreal.MovementMode.MOVE_FLYING)
        try:
            size = unreal.WidgetLayoutLibrary.get_viewport_size(world)
            res['view'] = {'width': int(size.x), 'height': int(size.y)}
        except Exception as e:
            res['view'] = {'width': 0, 'height': 0, 'note': 'size not read: %s' % e}
        # settle: shaders, streaming and exposure, at the first point of the route
        x, y, z, pitch, yaw = route[0]['points'][0]
        pawn.set_actor_location(unreal.Vector(x, y, z), False, True)
        pc.set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
        await asyncio.sleep(3.0)

        cam = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        # the route gives eye positions: correct for the camera's offset from the player, as capture_pie.py does
        eye = cam.get_camera_location() - pawn.get_actor_location()
        all_ms = []
        res['legs'] = []
        frames_real = 0
        wall = 0.0
        for leg in route:
            pts = leg['points']
            spans = len(pts) - 1
            ms = []
            x, y, z, pitch, yaw = pts[0]
            pawn.set_actor_location(unreal.Vector(x, y, z) - eye, False, True)
            pc.set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
            await asyncio.sleep(0.5)
            t0 = time.time()
            f0 = unreal.SystemLibrary.get_frame_count()
            while True:
                u = (time.time() - t0) / float(leg['seconds'])
                if u >= 1.0:
                    break
                f = u * spans
                i = min(int(f), spans - 1)
                t = f - i
                a, b = pts[i], pts[i + 1]
                pawn.set_actor_location(unreal.Vector(lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)) - eye, False, True)
                pc.set_control_rotation(unreal.Rotator(roll=0, pitch=lerp(a[3], b[3], t), yaw=lerp_angle(a[4], b[4], t)))
                pawn.get_movement_component().set_editor_property('velocity', unreal.Vector(0, 0, 0))
                await asyncio.sleep(0)
                ms.append(unreal.GameplayStatics.get_world_delta_seconds(world) * 1000.0)
            leg_wall = time.time() - t0
            leg_frames = unreal.SystemLibrary.get_frame_count() - f0
            frames_real += leg_frames
            wall += leg_wall
            s = stats(ms)
            if s:
                s['name'] = leg['name']
                # the engine's own frame counter over real time, as tests/m2_walk_fps.py measures it
                s['average'] = round(leg_frames / leg_wall, 1) if leg_wall > 0 else 0.0
                res['legs'].append(s)
            all_ms += ms
        total = stats(all_ms)
        res['fps'] = total
        if total:
            total['average_from_frame_times'] = total['average']
            total['average'] = round(frames_real / wall, 1) if wall > 0 else 0.0
            total['frames'] = frames_real
            total['seconds'] = round(wall, 2)
            check('Average frame rate over the fly-through is %d fps or better' % TARGET_FPS, total['average'] >= TARGET_FPS - 0.5,
                  '%.1f fps over %d frames' % (total['average'], total['frames']))
            check('The slowest 1 percent of frames still reach %d fps' % TARGET_FPS, total['one_percent_low'] >= TARGET_FPS - 0.5,
                  '1 percent low %.1f fps, worst frame %.1f ms' % (total['one_percent_low'], total['worst_frame_ms']))
            for s in res['legs']:
                check('Leg "%s" averages %d fps or better' % (s['name'], TARGET_FPS), s['average'] >= TARGET_FPS - 0.5, '%.1f fps' % s['average'])
        else:
            check('Frames were recorded', False, 'no frames')
except Exception as e:
    check('Test ran without errors', False, traceback.format_exc()[-400:])
finally:
    if les.is_in_play_in_editor():
        les.editor_request_end_play()
if OUT_FILE:
    open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)
