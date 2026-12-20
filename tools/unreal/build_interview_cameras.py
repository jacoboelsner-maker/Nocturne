# M4/M5: the interview camera rigs. For each of the three interview places (docs/CLOSEUPS.md section 3,
# accepted by the director) this places a mark for the suspect and five cine cameras, from one table.
# Grammar (which shot when) is in docs/CAMERA.md and data/camera/interview_grammar.json; this script only builds the rigs.
# Run: villa_kit.py + camera_values.py + this file, through unreal-mcp execute_python. Idempotent:
# deletes and rebuilds the outliner folder Cameras/Interview. It touches nothing else and adds no light.
# Blueprints find the pieces by tag: every camera carries 'InterviewCam', the suspect's name and the shot's name.
open_level()
for a_ in eas.get_all_level_actors():
    if str(a_.get_folder_path()).startswith('Cameras/Interview'):
        eas.destroy_actor(a_)
CI = 'Cameras/Interview/'
rigs = {}


def place_point(p, f, r, z):
    a = math.radians(p['yaw'])
    return (p['x'] + f * math.cos(a) - r * math.sin(a), p['y'] + f * math.sin(a) + r * math.cos(a), p['z'] + z)


def aim(frm, to):
    dx, dy, dz = to[0] - frm[0], to[1] - frm[1], to[2] - frm[2]
    return math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, math.hypot(dx, dy))), math.sqrt(dx * dx + dy * dy + dz * dz)


def cine_camera(label, pos, look, focal, stop, folder, tags):
    yaw, pitch, dist = aim(pos, look)
    a = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*pos), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    setp(a, tags=[unreal.Name(t) for t in tags])
    c = a.get_cine_camera_component()
    fb = unreal.CameraFilmbackSettings()
    setp(fb, sensor_width=SENSOR_W, sensor_height=SENSOR_H)
    fs = unreal.CameraFocusSettings()
    setp(fs, focus_method=unreal.CameraFocusMethod.MANUAL, manual_focus_distance=dist)
    setp(c, filmback=fb, focus_settings=fs, current_focal_length=focal, current_aperture=stop, constrain_aspect_ratio=False)
    return a, dist


for name, p in PLACES.items():
    eyes = place_point(p, 0.0, 0.0, p['eye'])
    hands = place_point(p, *p['hands'])
    mark('Mark_Interview_' + name, p['x'], p['y'], p['z'], p['yaw'], CI + name, ['Interview', name, 'Seated' if p['seated'] else 'Standing'])
    hx, hy, hz = hands
    mark('Mark_Hands_' + name, hx, hy, hz, p['yaw'], CI + name, ['InterviewHands', name])
    o = SHOTS['OTS']
    opos = place_point(p, o['f'], o['r'], p['eye'] + o['dz'])
    oyaw, opitch, odist = aim(opos, (eyes[0], eyes[1], eyes[2] + o['dzl']))
    ca, cp = math.radians(oyaw), math.radians(opitch)
    k = EVIDENCE_HOLD['along']
    # along the line of sight, then to the camera's left (the suspect's side of frame stays clear) and down
    ex = opos[0] + k * math.cos(cp) * math.cos(ca) + EVIDENCE_HOLD['side'] * math.sin(ca)
    ey = opos[1] + k * math.cos(cp) * math.sin(ca) - EVIDENCE_HOLD['side'] * math.cos(ca)
    ez = opos[2] + k * math.sin(cp) - EVIDENCE_HOLD['down']
    mark('Mark_Evidence_' + name, ex, ey, ez, p['yaw'] + 180.0, CI + name, ['InterviewEvidence', name])
    rigs[name] = {'eyes': eyes, 'hands': hands, 'evidence': (ex, ey, ez), 'shots': {}}
    for shot, s0 in SHOTS.items():
        s = dict(s0)
        s.update(SHOT_OVERRIDES.get(name, {}).get(shot, {}))
        pos = place_point(p, s['f'], s['r'], p['eye'] + s['dz'])
        tgt = eyes if s['look'] == 'eyes' else hands
        look = (tgt[0], tgt[1], tgt[2] + s['dzl'])
        cam, dist = cine_camera('Cam_%s_%s' % (name, shot), pos, look, s['focal'], s['stop'], CI + name, ['InterviewCam', name, shot])
        # distance from each camera to the eyes and to the hands, for the rack focus the Blueprint plays
        rigs[name]['shots'][shot] = {'pos': pos, 'look': look, 'focal': s['focal'], 'stop': s['stop'], 'focus': dist,
                                     'focus_eyes': math.dist(pos, eyes), 'focus_hands': math.dist(pos, hands),
                                     'focus_evidence': math.dist(pos, (ex, ey, ez))}

if SAVE:
    les.save_current_level()
report('interview_cameras', rigs=rigs, sensor=[SENSOR_W, SENSOR_H])
