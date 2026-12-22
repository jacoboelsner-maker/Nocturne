# Frames each suspect's interview close-up on the face of the MetaHuman who now stands there.
# The words panel of WBP_Interview covers the lower part of the picture, and BP_Suspect's camera was set for the
# mannequin's height, so a shorter person's mouth sat behind the panel. This keeps each camera where it is in plan,
# levels it, and frames it by INTERVIEW_FRAME: the eyes high in the picture and the lens wide enough that the hands'
# line is above the panel. Run through unreal-mcp execute_python with the parlor open, after place_characters.py
# (prepend `import math, unreal`). Idempotent. A suspect with no figure is left alone and reported.
# With the bodies on the rig, body/frame_seated.py does this from the pose in play instead; this is for after -Undo.
import math
# In play the idle's first pose, held in an interview (FaceDetective), carries the men's heads lower than the
# build pose the editor measures: centimetres to take off, read from pictures of the three close-ups.
POSE_DROP = {'Nico': 7.0, 'Enzo': 7.0}
# Kept equal to body/frame_seated.py (a test compares them); the reasons are written there.
INTERVIEW_FRAME = {'eyes_down': 0.17, 'panel_top': 0.60, 'show_below': 46.0, 'fov_min': 42.0, 'fov_max': 65.0, 'head_room': 16.0, 'aspect': 16.0 / 9.0}


def interview_lens(dist):
    """The lens (horizontal degrees) and how far below the eyes the camera sits, for a camera dist cm from the eyes."""
    k = INTERVIEW_FRAME
    half_v = k['show_below'] / ((k['panel_top'] - k['eyes_down']) * 2.0 * dist)
    fov = 2.0 * math.degrees(math.atan(half_v * k['aspect']))
    fov = max(k['fov_min'], min(k['fov_max'], fov))
    half_v = math.tan(math.radians(fov / 2.0)) / k['aspect']
    # at the clamped lens the picture is shorter: the eyes come down until head_room cm above them is in it
    eyes_down = max(k['eyes_down'], k['head_room'] / (2.0 * dist * half_v))
    return fov, dist * half_v * (1.0 - 2.0 * eyes_down)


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
        fov, drop = interview_lens(dist)
        c.set_editor_property('field_of_view', fov)
        z = eye.z - POSE_DROP.get(name, 0.0) - drop - a.get_actor_location().z
        rl, rr = c.get_editor_property('relative_location'), c.get_editor_property('relative_rotation')
        c.set_editor_property('relative_location', unreal.Vector(rl.x, rl.y, z))
        c.set_editor_property('relative_rotation', unreal.Rotator(roll=0, pitch=0, yaw=rr.yaw))
        out[name] = {'eyes_cm': round(eye.z), 'camera_cm': round(z), 'distance_cm': round(dist), 'lens_deg': round(fov, 1)}
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(out)
