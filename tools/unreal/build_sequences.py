# M5: Level Sequences for the scripted scenes the cameras carry: the opening (three parts) and the dawn
# (the arrival, one tail per ending, the last shot). Shot lists: sequence_values.py. Spec: docs/CAMERA.md.
# Run: villa_kit.py + sequence_values.py + this file, through unreal-mcp execute_python, after the room scripts.
# Idempotent: deletes and rebuilds the outliner folder Cameras/Cinematics and the assets under SEQ_PATH that it names.
# What it builds: one cine camera per shot with its move keyed, the camera cuts, fades, a marked frame per
# story beat (label = the beat id in data/story/scenes.json), staging marks for where people stand, and for the
# dawn a low sun, the moon keyed out and a grey launch. What it does not build: people. Characters, their
# animation, the cards and captions, and sound are bound to these marks and marked frames by other work.
# It adds no light to the night: Dawn_Sun has intensity 0 outside the dawn sequences.
open_level()
for a_ in eas.get_all_level_actors():
    if str(a_.get_folder_path()).startswith('Cameras/Cinematics'):
        eas.destroy_actor(a_)
CC = 'Cameras/Cinematics/'
tools_ = unreal.AssetToolsHelpers.get_asset_tools()
LIN = unreal.MovieSceneKeyInterpolation.LINEAR
AUTO = unreal.MovieSceneKeyInterpolation.AUTO
seq_report = {}


def fr(seconds):
    return int(round(seconds * FPS))


def key(channel, frame, value, interp=AUTO):
    channel.add_key(unreal.FrameNumber(frame), value, 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, interp)


def channels(section, least):
    ch = list(section.get_all_channels())
    if len(ch) < least:
        raise Exception('build_sequences: a %s has %d channels, %d wanted' % (type(section).__name__, len(ch), least))
    return ch


def aim(frm, to):
    dx, dy, dz = to[0] - frm[0], to[1] - frm[1], to[2] - frm[2]
    return math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, math.hypot(dx, dy))), math.sqrt(dx * dx + dy * dy + dz * dz)


def near_yaw(yaw, ref):
    while yaw - ref > 180.0:
        yaw -= 360.0
    while yaw - ref < -180.0:
        yaw += 360.0
    return yaw


def float_track(binding, prop, f0, f1, keys, interp=AUTO):
    t = binding.add_track(unreal.MovieSceneFloatTrack)
    t.set_property_name_and_path(prop.split('.')[-1], prop)
    s = t.add_section()
    s.set_range(f0, f1)
    c = channels(s, 1)[0]
    for f, v in keys:
        key(c, f, v, interp)
    return s


def restore(section):
    # when the sequence ends, put back what it changed (the night's light, the launch under the sea)
    try:
        section.set_completion_mode(unreal.MovieSceneCompletionMode.RESTORE_STATE)
    except Exception as e:
        warn.append('restore state not set on a section: %s' % str(e)[:80])


def launch_at(u):
    (x0, y0), (x1, y1) = LAUNCH_PATH
    return (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, SEA_Z + 60.0)


# ---------- staging marks, the dawn sun and the launch ----------
for label, (x, y, z, yaw, tags) in STAGING.items():
    mark(label, x, y, z, yaw, CC + 'Marks', tags)
# First light comes from the east-north-east and low: the light travels west-south-west, 5 degrees down.
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1200), unreal.Rotator(roll=0, pitch=-5, yaw=160))
sun.set_actor_label('Dawn_Sun')
sun.set_folder_path(CC + 'Dawn')
sun.light_component.set_intensity(0.0)
sun.light_component.set_light_color(unreal.LinearColor(1.0, 0.80, 0.66, 1.0))
# the second atmosphere light, so the sky has a sun to scatter at dawn while the moon keeps slot 0 (to be checked in the editor)
setp(sun.light_component, atmosphere_sun_light=True, atmosphere_sun_light_index=1)
ensure_mat('MI_Launch_Grey', '#6E7478', 0.6)
lx0, ly0, lz0 = launch_at(0.0)
lyaw = math.degrees(math.atan2(LAUNCH_PATH[1][1] - LAUNCH_PATH[0][1], LAUNCH_PATH[1][0] - LAUNCH_PATH[0][0]))
L = Frame('Launch', lx0, ly0, lyaw, CC + 'Dawn')
PARK = 600.0                                   # it waits under the sea, out of sight; the dawn sequence lifts it to the surface
LZ = SEA_Z - PARK
L.box('Hull', -450, -130, LZ - 30, 450, 130, LZ + 90, 'MI_Launch_Grey')
L.box('Cabin', -120, -95, LZ + 90, 160, 95, LZ + 250, 'MI_Launch_Grey')
L.cyl('Mast', 60, 0, LZ + 250, LZ + 420, 8, 'MI_Iron_Black')
launch = L.weld(movable=True)
launch.set_actor_label('Dawn_Launch')
launch_home = launch.get_actor_location()
launch_rot = launch.get_actor_rotation()
by = by_label()
moon, sky = by.get('Moon'), by.get('SkyLight')
if moon is None or sky is None:
    warn.append('Moon or SkyLight not found: run dress_parlor.py first. The dawn sequences will not change the light.')

# ---------- the sequences ----------
for name, (shots, dawn_light, show_launch) in SEQUENCES.items():
    path = SEQ_PATH + '/' + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    seq = tools_.create_asset(name, SEQ_PATH, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    if seq is None:
        raise Exception('build_sequences: could not create %s. Close it in the editor if it is open, then run again.' % path)
    tick = seq.get_tick_resolution()
    ticks_per_frame = float(tick.numerator) / float(tick.denominator) / FPS      # marked frames are kept in ticks, not display frames
    seq.set_display_rate(unreal.FrameRate(FPS, 1))
    total = sum(fr(s['s']) for s in shots)
    seq.set_playback_start(0)
    seq.set_playback_end(total)
    cuts = seq.add_track(unreal.MovieSceneCameraCutTrack)
    fade_keys = []
    f0 = 0
    rep = {'frames': total, 'seconds': total / float(FPS), 'shots': [], 'beats': {}}
    for s in shots:
        n = fr(s['s'])
        f1 = f0 + n
        for i, b in enumerate(s['beats']):                      # the beats of a shot are spread evenly along it
            bf = f0 + int(n * i / float(len(s['beats'])))
            mf = unreal.MovieSceneMarkedFrame()
            setp(mf, frame_number=unreal.FrameNumber(int(round(bf * ticks_per_frame))), label=b)
            seq.add_marked_frame(mf)
            rep['beats'][b] = bf
        if s['black']:
            fade_keys += [(f0, 1.0), (f1 - 1, 1.0)]
            rep['shots'].append({'id': s['id'], 'from': f0, 'to': f1, 'black': True})
            f0 = f1
            continue
        look0 = launch_at(0.25) if s['look'] == 'launch' else s['look']
        look1 = launch_at(0.75) if s['look'] == 'launch' else (s['look_to'] or s['look'])
        p0, p1 = s['frm'], (s['to'] or s['frm'])
        yaw0, pitch0, d0 = aim(p0, look0)
        yaw1, pitch1, d1 = aim(p1, look1)
        yaw1 = near_yaw(yaw1, yaw0)
        cam = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*p0), unreal.Rotator(roll=0, pitch=pitch0, yaw=yaw0))
        cam.set_actor_label('SeqCam_%s_%s' % (name[4:], s['id']))
        cam.set_folder_path(CC + name)
        setp(cam, tags=[unreal.Name('SeqCam'), unreal.Name(name), unreal.Name(s['id'])])
        comp = cam.get_cine_camera_component()
        fb = unreal.CameraFilmbackSettings()
        setp(fb, sensor_width=36.0, sensor_height=20.25)
        fs = unreal.CameraFocusSettings()
        setp(fs, focus_method=unreal.CameraFocusMethod.MANUAL, manual_focus_distance=d0)
        setp(comp, filmback=fb, focus_settings=fs, current_focal_length=s['focal'], current_aperture=s['stop'], constrain_aspect_ratio=False)
        b_cam = seq.add_possessable(cam)
        b_comp = seq.add_possessable(comp)
        b_comp.set_parent(b_cam)
        cs = cuts.add_section()
        cs.set_range(f0, f1)
        cs.set_camera_binding_id(seq.get_binding_id(b_cam))
        tt = b_cam.add_track(unreal.MovieScene3DTransformTrack)
        ts = tt.add_section()
        ts.set_range(f0, f1)
        ch = channels(ts, 6)                                    # location x y z, rotation roll pitch yaw
        for f, p, pitch, yaw in ((f0, p0, pitch0, yaw0), (f1 - 1, p1, pitch1, yaw1)):
            for i, v in enumerate((p[0], p[1], p[2], 0.0, pitch, yaw)):
                key(ch[i], f, v)
        float_track(b_comp, 'CurrentFocalLength', f0, f1, [(f0, s['focal']), (f1 - 1, s['focal_to'] or s['focal'])])
        float_track(b_comp, 'FocusSettings.ManualFocusDistance', f0, f1, [(f0, d0), (f1 - 1, d1)])
        fi, fo = fr(s['fade_in']), fr(s['fade_out'])
        fade_keys += [(f0, 1.0 if fi else 0.0)] + ([(f0 + fi, 0.0)] if fi else []) + ([(f1 - 1 - fo, 0.0), (f1 - 1, 1.0)] if fo else [(f1 - 1, 0.0)])
        rep['shots'].append({'id': s['id'], 'from': f0, 'to': f1, 'black': False, 'cam': cam.get_actor_label(),
                             'p0': p0, 'p1': p1, 'look0': look0, 'look1': look1, 'focal': s['focal'], 'focal_to': s['focal_to'] or s['focal']})
        f0 = f1
    if name == 'SEQ_Dawn_LastShot':
        fade_keys.append((total, 1.0))                          # cut to black on the sound of the sea
    ft = seq.add_track(unreal.MovieSceneFadeTrack)
    fsn = ft.add_section()
    fsn.set_range(0, total + 1)
    fc = channels(fsn, 1)[0]
    last = None
    for f, v in sorted(set(fade_keys)):
        if f != last:
            key(fc, f, v, LIN)
        last = f
    if dawn_light and moon is not None and sky is not None:
        for actor, value in ((sun, DAWN_SUN_LUX), (moon, 0.0), (sky, DAWN_SKY_SCALE * SKY_NIGHT)):
            ba = seq.add_possessable(actor)
            bc = seq.add_possessable(actor.light_component)
            bc.set_parent(ba)
            restore(float_track(bc, 'Intensity', 0, total + 1, [(0, value)], LIN))
    if show_launch:
        d3 = [r for r in rep['shots'] if r['id'] == 'D3_Launch'][0]
        bl = seq.add_possessable(launch)
        lt = bl.add_track(unreal.MovieScene3DTransformTrack)
        ls = lt.add_section()
        ls.set_range(0, total + 1)
        restore(ls)
        lch = channels(ls, 6)
        for f, u in ((d3['from'], 0.25), (d3['to'] - 1, 0.75)):
            p = launch_at(u)
            v6 = (launch_home.x + p[0] - lx0, launch_home.y + p[1] - ly0, launch_home.z + PARK, launch_rot.roll, launch_rot.pitch, launch_rot.yaw)
            for i, v in enumerate(v6):
                key(lch[i], f, v, LIN)
        rep['launch'] = {'from': launch_at(0.25), 'to': launch_at(0.75)}
    eal.save_asset(path)
    seq_report[name] = rep

if SAVE:
    les.save_current_level()
report('sequences', sequences=seq_report, fps=FPS)
