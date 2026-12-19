# M2: creates the Nocturne Blueprint assets (empty graphs; logic is written with the Blueprint DSL).
# BP_Suspect (placeholder suspect), BP_Detective (player), BP_NocturneGameMode. Idempotent.
at = unreal.AssetToolsHelpers.get_asset_tools()
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
BP_DIR = '/Game/Nocturne/Blueprints'
log = []

def make_bp(name, parent):
    path = BP_DIR + '/' + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        log.append('exists ' + path)
        return unreal.load_asset(path)
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', parent)
    bp = at.create_asset(name, BP_DIR, unreal.Blueprint, f)
    log.append('created ' + path)
    return bp

def add_comp(bp, cls, name, parent_handle=None):
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    for h in handles:
        d = sds.k2_find_subobject_data_from_handle(h)
        if str(unreal.SubobjectDataBlueprintFunctionLibrary.get_variable_name(d)) == name:
            return h
    root = parent_handle or handles[0]
    params = unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls, blueprint_context=bp)
    h, fail = sds.add_new_subobject(params)
    sds.rename_subobject(h, unreal.Text(name))
    log.append('  + %s %s %s' % (bp.get_name(), name, fail))
    return h

def template(bp, handle):
    d = sds.k2_find_subobject_data_from_handle(handle)
    return unreal.SubobjectDataBlueprintFunctionLibrary.get_object_for_blueprint(d, bp)

# --- BP_Suspect: an Actor with a capsule root, a mannequin and an interview camera ---
sus = make_bp('BP_Suspect', unreal.Actor)
cap_h = add_comp(sus, unreal.CapsuleComponent, 'Body')
handles = sds.k2_gather_subobject_data_for_blueprint(sus)
# make the capsule the root: attach scene root replacement by reparenting is fiddly; the default
# scene root stays, capsule is its child at origin, which is fine for a placeholder.
mesh_h = add_comp(sus, unreal.SkeletalMeshComponent, 'Mannequin', cap_h)
cam_h = add_comp(sus, unreal.CameraComponent, 'InterviewCam')
cap = template(sus, cap_h)
cap.set_editor_property('capsule_half_height', 90.0)
cap.set_editor_property('capsule_radius', 35.0)
cap.set_relative_location(unreal.Vector(0, 0, 90), False, False)
cap.set_collision_profile_name('Pawn')
mesh = template(sus, mesh_h)
mesh.set_skeletal_mesh_asset(unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple'))
mesh.set_relative_location(unreal.Vector(0, 0, -90), False, False)
mesh.set_relative_rotation(unreal.Rotator(0, 0, -90), False, False)
mesh.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
anim = unreal.SingleAnimationPlayData()
anim.set_editor_property('anim_to_play', unreal.load_asset('/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle'))
anim.set_editor_property('saved_looping', True)
anim.set_editor_property('saved_playing', True)
mesh.set_editor_property('animation_data', anim)
cam = template(sus, cam_h)
# Over-the-shoulder close-up: camera in front of the suspect (+X is the suspect's facing), slightly
# off-axis, looking back at the face at about 160 cm.
cam.set_relative_location(unreal.Vector(175, 40, 152), False, False)
cam.set_relative_rotation(unreal.Rotator(roll=0, pitch=3, yaw=-167), False, False)
cam.set_editor_property('field_of_view', 42.0)

# --- BP_Detective: child of the template first-person character ---
det = make_bp('BP_Detective', unreal.load_asset('/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter').generated_class())
# --- Game mode ---
gm = make_bp('BP_NocturneGameMode', unreal.load_asset('/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode').generated_class())

for bp in (sus, det, gm):
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)

gm_cdo = unreal.get_default_object(gm.generated_class())
gm_cdo.set_editor_property('default_pawn_class', det.generated_class())
det_cdo = unreal.get_default_object(det.generated_class())
det_cdo.character_movement.set_editor_property('max_walk_speed', 320.0)
det_cdo.character_movement.set_editor_property('jump_z_velocity', 0.0)

for bp in (sus, det, gm):
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    unreal.EditorAssetLibrary.save_loaded_asset(bp)
'\n'.join(log)
