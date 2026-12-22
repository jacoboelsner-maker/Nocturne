# Frames each suspect's interview close-up on the face of the MetaHuman who now stands there.
# The words panel of WBP_Interview covers the lower part of the picture, and BP_Suspect's camera was set for the
# mannequin's height, so a shorter person's mouth sat behind the panel. This keeps each camera on its line to the face,
# levels it, moves it along its line to the eyes to INTERVIEW_FRAME's distance, and sets the lens so the hands'
# line is above the panel (D63). Run through unreal-mcp execute_python with the parlor open, after place_characters.py
# (prepend `import math, unreal`). Idempotent. A suspect with no figure is left alone and reported.
# With the bodies on the rig, body/frame_seated.py does this from the pose in play instead; this is for after -Undo.
import math
# In play the idle's first pose, held in an interview (FaceDetective), carries the men's heads lower than the
# build pose the editor measures: centimetres to take off, read from pictures of the three close-ups.
POSE_DROP = {'Nico': 7.0, 'Enzo': 7.0}
# Kept equal to body/frame_seated.py (a test compares them); the reasons are written there (and D63).
INTERVIEW_FRAME = {'dist': 205.0, 'eyes_down': 0.15, 'panel_top': 0.58, 'show_below': 46.0, 'head_room': 16.0, 'aspect': 16.0 / 9.0}


def interview_lens():
    """The interview view (D63): the lens (horizontal degrees) and how far below the eyes the camera sits, the
    camera standing INTERVIEW_FRAME['dist'] cm from the eyes in plan. The same for all three suspects."""
    k = INTERVIEW_FRAME
    dist = k['dist']
    half_v = k['show_below'] / ((k['panel_top'] - k['eyes_down']) * 2.0 * dist)        # tan of half the vertical view
    eyes_down = max(k['eyes_down'], k['head_room'] / (2.0 * dist * half_v))
    if eyes_down > k['eyes_down']:                                                     # the head needs more room: widen to keep the hands
        half_v = k['show_below'] / ((k['panel_top'] - eyes_down) * 2.0 * dist)
    fov = 2.0 * math.degrees(math.atan(half_v * k['aspect']))
    return fov, dist * half_v * (1.0 - 2.0 * eyes_down)


def place_camera(eye_x, eye_y, cam_x, cam_y):
    """The camera moved along its own line to the eyes until it stands INTERVIEW_FRAME['dist'] cm from them (x, y)."""
    d = math.hypot(cam_x - eye_x, cam_y - eye_y) or 1.0
    k = INTERVIEW_FRAME['dist'] / d
    return eye_x + (cam_x - eye_x) * k, eye_y + (cam_y - eye_y) * k


eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
figs, out = {}, {}
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if lab.startswith('MH_'):
        for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
            if str(c.get_name()) == 'Face':
                l, r = c.get_socket_location(unreal.Name('FACIAL_L_Eye')), c.get_socket_location(unreal.Name('FACIAL_R_Eye'))
                figs[lab[3:]] = unreal.Vector((l.x + r.x) / 2, (l.y + r.y) / 2, (l.z + r.z) / 2)
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if not lab.startswith('Suspect_'):
        continue
    name = lab[8:]
    if name not in figs:
        out[name] = 'no figure: left as it was'
        continue
    for c in a.get_components_by_class(unreal.CameraComponent):
        if str(c.get_name()) != 'InterviewCam':
            continue
        eye, w = figs[name], c.get_world_location()
        dist = math.hypot(eye.x - w.x, eye.y - w.y)
        fov, drop = interview_lens()
        nx, ny = place_camera(eye.x, eye.y, w.x, w.y)
        c.set_editor_property('field_of_view', fov)
        z = eye.z - POSE_DROP.get(name, 0.0) - drop - a.get_actor_location().z
        rr = c.get_editor_property('relative_rotation')
        c.set_world_location(unreal.Vector(nx, ny, a.get_actor_location().z + z), False, True)
        c.set_editor_property('relative_rotation', unreal.Rotator(roll=0, pitch=0, yaw=rr.yaw))
        out[name] = {'eyes_cm': round(eye.z), 'camera_cm': round(z), 'distance_was_cm': round(dist),
                     'distance_cm': INTERVIEW_FRAME['dist'], 'lens_deg': round(fov, 1)}
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(out)
