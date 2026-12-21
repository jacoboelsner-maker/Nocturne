# Frames each suspect's interview close-up on the face of the MetaHuman who now stands there.
# The words panel of WBP_Interview covers the lower 46% of the picture, and BP_Suspect's camera was set for
# the mannequin's height, so a shorter person's mouth sat behind the panel. This keeps each camera where it
# is in plan, levels it, and lowers it until the eyes sit a quarter of the way down the picture: the whole
# face, mouth and chin are then above the panel. Run through unreal-mcp execute_python with the parlor
# open, after place_characters.py. Idempotent. A suspect with no figure is left alone and reported.
EYES_DOWN = 0.25      # where the eyes sit, as a share of the picture's height from the top
# In play the idle's first pose, held in an interview (FaceDetective), carries the men's heads lower than the
# build pose the editor measures: centimetres to take off, read from pictures of the three close-ups.
POSE_DROP = {'Nico': 7.0, 'Enzo': 7.0}
ASPECT = 16.0 / 9.0   # the widest picture the game is played at: a narrower one shows more above and below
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
        half_v = math.tan(math.radians(c.get_editor_property('field_of_view') / 2)) / ASPECT
        z = eye.z - POSE_DROP.get(name, 0.0) - dist * half_v * (1 - 2 * EYES_DOWN) - a.get_actor_location().z
        rl, rr = c.get_editor_property('relative_location'), c.get_editor_property('relative_rotation')
        c.set_editor_property('relative_location', unreal.Vector(rl.x, rl.y, z))
        c.set_editor_property('relative_rotation', unreal.Rotator(roll=0, pitch=0, yaw=rr.yaw))
        out[name] = {'eyes_cm': round(eye.z), 'camera_cm': round(z), 'distance_cm': round(dist)}
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(out)
