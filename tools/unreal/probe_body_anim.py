# Read-only. What does this editor offer for the suspects' bodies?
# Run it alone through the editor's Python (unreal-mcp) with the parlor open, then paste the JSON into
# docs/PROGRESS.md. It changes nothing. docs/ANIMATION.md section 7 says what each answer decides.
import json

out = {'engine': str(unreal.SystemLibrary.get_engine_version())}
WANT_BONES = ['pelvis', 'spine_01', 'spine_03', 'spine_04', 'spine_05', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r',
              'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r', 'head',
              'index_01_r', 'thumb_01_r']
PEOPLE = {'Lucia': ['BP_Lucia', 'MH_Lucia', 'Lucia'], 'Nico': ['BP_Nico', 'MH_Nico', 'Nico'], 'Enzo': ['BP_Enzo', 'MH_Enzo', 'Enzo']}

# 1. Classes Python can see. A missing one means a plugin is off or a name changed in 5.9.
names = dir(unreal)
out['classes'] = {n: (n in names) for n in ['AnimBlueprintFactory', 'AnimSequenceFactory', 'AnimationDataController', 'AnimationLibrary',
                                            'PoseAssetFactory', 'IKRetargetBatchOperation', 'IKRetargeterController', 'IKRigController',
                                            'ControlRigBlueprintFactory', 'AnimBlueprint', 'SkeletalMeshComponent']}


def body_of(actor):
    try:
        for c in actor.get_components_by_class(unreal.SkeletalMeshComponent):
            if str(c.get_name()) == 'Body':
                return c
    except Exception:
        pass
    return None


# 2. The people in the level: the body's skeleton, the bones the graph drives, where they are now.
people, skeletons = {}, set()
try:
    eas_ = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = [a for a in eas_.get_all_level_actors() if body_of(a)]
    for name, labels in PEOPLE.items():
        a = next((x for x in actors if x.get_actor_label() in labels), None)
        if a is None:
            people[name] = 'not in the level as an actor with a Body mesh'
            continue
        c = body_of(a)
        row = {'actor': a.get_actor_label(), 'bones': {}, 'missing_bones': []}
        try:
            mesh = c.get_skeletal_mesh_asset()
            sk = mesh.get_editor_property('skeleton')
            row['mesh'], row['skeleton'] = str(mesh.get_path_name()), str(sk.get_path_name())
            skeletons.add(str(sk.get_path_name()))
        except Exception as e:
            row['mesh_error'] = repr(e)
        try:
            row['anim_class'] = str(c.get_editor_property('anim_class'))
            row['animation_mode'] = str(c.get_editor_property('animation_mode'))
        except Exception as e:
            row['anim_error'] = repr(e)
        loc = a.get_actor_location()
        row['actor_at'] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
        row['actor_yaw'] = round(a.get_actor_rotation().yaw, 1)
        for b in WANT_BONES:
            if c.does_socket_exist(unreal.Name(b)):
                p = c.get_socket_location(unreal.Name(b))
                row['bones'][b] = [round(p.x, 1), round(p.y, 1), round(p.z, 1)]
            else:
                row['missing_bones'].append(b)
        people[name] = row
except Exception as e:
    people['error'] = repr(e)
out['people'] = people

# 3. Animations already in the project that could lie underneath: idles, and anything seated.
reg = unreal.AssetRegistryHelpers.get_asset_registry()
idles, seated, finger = [], [], []
try:
    for a in reg.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine', 'AnimSequence'), True):
        name, path = str(a.asset_name), str(a.package_name)
        low = name.lower()
        try:
            sk = str(a.get_tag_value('Skeleton'))
        except Exception:
            sk = ''
        row = {'path': path, 'skeleton': sk, 'plays_on_a_suspect_as_it_is': any(s.split('.')[0] in sk for s in skeletons)}
        if 'idle' in low:
            idles.append(row)
        if any(k in low for k in ('sit', 'seat', 'chair')):
            seated.append(row)
        if any(k in low for k in ('finger', 'hand_pose', 'grip', 'fist')):
            finger.append(row)
except Exception as e:
    out['animations_error'] = repr(e)
out['idles'], out['seated'], out['finger_poses'] = idles[:60], seated[:60], finger[:80]

# 4. Is the blueprint this work makes there yet, and what drives the bodies now?
out['abp_suspect_body_exists'] = bool(unreal.EditorAssetLibrary.does_asset_exist('/Game/Nocturne/Characters/Animation/ABP_Suspect_Body'))
json.dumps(out)
