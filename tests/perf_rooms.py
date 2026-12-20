# Frame rate per room and per graphics preset (docs/PERF_BUDGET.md).
# Starts Play-in-Editor, and for every preset in INPUTS sets Unreal's quality levels, stands the
# camera at every view in INPUTS, lets the picture settle, then counts frames for a few seconds.
# Reports average, 1 percent low and worst frame for each view under each preset, and checks that
# the required preset holds the target everywhere. Every setting it changes is put back at the end.
# Run through unreal-mcp execute_python (tools\perf.cmd does it). Set OUT_FILE and INPUTS first:
# INPUTS is the content of tools/build/perf_rooms.json.
# Honest limits: this is the editor's game view at the size it has on screen (recorded), and the
# editor may ignore the drawing-size percentage that a packaged game obeys. Read the differences
# between presets and views as the finding; the packaged check gives the true 1440p number.
import json, time

GROUPS = ['sg.ViewDistanceQuality', 'sg.AntiAliasingQuality', 'sg.ShadowQuality', 'sg.GlobalIlluminationQuality',
          'sg.ReflectionQuality', 'sg.PostProcessQuality', 'sg.TextureQuality', 'sg.EffectsQuality',
          'sg.FoliageQuality', 'sg.ShadingQuality']
EXTRA = ['r.ScreenPercentage', 't.MaxFPS']
target = float(INPUTS.get('target_fps', 60))
seconds = float(INPUTS.get('seconds_per_sample', 5))
settle = float(INPUTS.get('settle_seconds', 2.5))
required = INPUTS.get('required')

preset_settle = float(INPUTS.get('preset_settle_seconds', 5))
res = {'checks': [], 'pass': True, 'samples': [], 'not_built': [], 'target_fps': target, 'required': required}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False

def stats(ms, frames, wall):
    s = sorted(ms)
    n = len(s)
    p99 = s[min(n - 1, int(n * 0.99))]
    return {'average': round(frames / wall, 1), 'one_percent_low': round(1000.0 / p99, 1),
            'worst_frame_ms': round(s[-1], 1), 'median_frame_ms': round(s[n // 2], 2), 'frames': frames}

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = None
saved = {}
def command(text):
    unreal.SystemLibrary.execute_console_command(world, text)

try:
    if not les.is_in_play_in_editor():
        les.editor_request_begin_play()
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
        cam = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        pawn.get_movement_component().set_movement_mode(unreal.MovementMode.MOVE_FLYING)
        await asyncio.sleep(1.5)
        eye = cam.get_camera_location() - pawn.get_actor_location()
        try:
            size = unreal.WidgetLayoutLibrary.get_viewport_size(world)
            res['view'] = {'width': int(size.x), 'height': int(size.y)}
        except Exception as e:
            res['view'] = {'width': 0, 'height': 0, 'note': 'size not read: %s' % e}
        # remember every setting this test touches, to put it back
        check('The required preset "%s" is one of the presets' % required, required in [p['name'] for p in INPUTS['presets']])
        touched = list(GROUPS + EXTRA)
        for preset in INPUTS['presets']:              # anything a preset names is saved too, so it is put back
            for name in preset.get('overrides', {}):
                if name not in touched:
                    touched.append(name)
        for name in touched:
            saved[name] = unreal.SystemLibrary.get_console_variable_float_value(name)
        # a view with no floor under it belongs to a room that is not in this level yet
        built = []
        for view in INPUTS['views']:
            x, y, z = view['loc']
            hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, z), unreal.Vector(x, y, z - 600),
                unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [pawn], unreal.DrawDebugTrace.NONE, True)
            if hit is None:
                res['not_built'].append({'room': view['room'], 'view': view['name']})
            else:
                built.append(view)
        res['settings_before'] = dict(saved)
        command('t.MaxFPS 0')            # no frame-rate cap while measuring

        for preset in INPUTS['presets']:
            for name in GROUPS:
                command('%s %d' % (name, int(preset.get('overrides', {}).get(name, preset['quality']))))
            for name, value in preset.get('overrides', {}).items():
                if name not in GROUPS:
                    command('%s %s' % (name, value))
            command('r.ScreenPercentage %d' % int(preset['screen_percentage']))
            await asyncio.sleep(preset_settle)     # textures, shadows and Lumen need time after a change of level
            for view in built:
                pc.set_control_rotation(unreal.Rotator(roll=0, pitch=view['rot'][0], yaw=view['rot'][1]))
                pawn.set_actor_location(unreal.Vector(*view['loc']) - eye, False, True)
                pawn.get_movement_component().set_editor_property('velocity', unreal.Vector(0, 0, 0))
                await asyncio.sleep(settle)
                ms = []
                t0 = time.time()
                f0 = unreal.SystemLibrary.get_frame_count()
                while time.time() - t0 < seconds:
                    await asyncio.sleep(0)
                    ms.append(unreal.GameplayStatics.get_world_delta_seconds(world) * 1000.0)
                wall = time.time() - t0
                frames = unreal.SystemLibrary.get_frame_count() - f0
                if len(ms) >= 2 and frames > 0:
                    s = stats(ms, frames, wall)
                    s.update({'preset': preset['name'], 'room': view['room'], 'view': view['name']})
                    res['samples'].append(s)

        check('At least one view is in this level', len(built) > 0, '%d not built' % len(res['not_built']))
        check('Every built view was measured under every preset',
              len(res['samples']) == len(INPUTS['presets']) * len(built),
              '%d of %d' % (len(res['samples']), len(INPUTS['presets']) * len(built)))
        for s in res['samples']:
            if s['preset'] == required:
                check('%s, %s: %s holds %d fps' % (s['room'], s['view'], required, target), s['average'] >= target - 0.5,
                      'average %.1f fps, 1 percent low %.1f fps, worst frame %.1f ms' % (s['average'], s['one_percent_low'], s['worst_frame_ms']))
        req = [s for s in res['samples'] if s['preset'] == required]
        if req:
            slowest = min(req, key=lambda s: s['average'])
            res['fps'] = {'average': slowest['average'], 'one_percent_low': slowest['one_percent_low'],
                          'worst_frame_ms': slowest['worst_frame_ms'], 'frames': slowest['frames'],
                          'note': 'slowest view under %s: %s, %s' % (required, slowest['room'], slowest['view'])}
except Exception as e:
    import traceback
    check('Test ran without errors', False, traceback.format_exc()[-400:])
finally:
    # Put every setting back, one at a time, and read each back to be sure. If the game was ended
    # part-way its world is gone, so fall back to the editor's own world for the commands.
    wrong = []
    for name, value in saved.items():
        text = '%s %s' % (name, ('%d' % value) if float(value).is_integer() else value)
        for get_world in (lambda: world, lambda: ues.get_game_world(), lambda: ues.get_editor_world()):
            try:
                w = get_world()
                if w is None:
                    continue
                unreal.SystemLibrary.execute_console_command(w, text)
                if abs(unreal.SystemLibrary.get_console_variable_float_value(name) - value) < 0.001:
                    break
            except Exception:
                pass
        try:
            now = unreal.SystemLibrary.get_console_variable_float_value(name)
            if abs(now - value) >= 0.001:
                wrong.append('%s is %s, was %s' % (name, now, value))
        except Exception as e:
            wrong.append('%s could not be read back: %s' % (name, e))
    res['settings_restored'] = bool(saved) and not wrong
    if saved:
        check('Graphics settings were put back', not wrong, '; '.join(wrong))
    if les.is_in_play_in_editor():
        les.editor_request_end_play()
if OUT_FILE:
    open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps({'pass': res['pass'], 'samples': len(res['samples'])})
