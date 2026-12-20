# Puts the built MetaHumans in the parlor in place of the three mannequins. Prepend character_values.py.
# Run with Lvl_Parlor open, after build_characters.py has built the person (BUILD). PC steps:
# docs/CHARACTERS.md section 1.
#
# BP_Suspect stays exactly as it is: the interview, the notebook, the voice and the save all hang on it. For
# each suspect this script
#   - stands the built figure (the Blueprint the build wrote under BUILT_PATH) on the suspect's spot, facing
#     the suspect's way, attached to the suspect so it moves with it, labelled MH_<Name>;
#   - turns off the figure's collision, so the detective's aim still lands on the suspect and not on a sleeve;
#   - gives its body the standing idle the mannequin plays, carried over to the MetaHuman skeleton once and
#     saved as IDLE_PATH (docs/ANIMATION.md step 2 asks for the same asset);
#   - hides the suspect's mannequin, which stays in the Blueprint untouched.
# A suspect whose figure is not built yet keeps its mannequin and is reported. To undo: UNDO = True removes
# the figures and shows the mannequins again. Rerunning replaces only the outliner folder Characters/People.
# Then run dress_characters.py for the earrings and cufflinks: it looks for the labels MH_<Name>.
import json

UNDO = globals().get('UNDO', False)
SAVE = globals().get('SAVE', True)
ONLY = globals().get('ONLY', None)
# name -> the built Blueprint's path, if the search under BUILT_PATH picks the wrong one or none
FIGURES = globals().get('FIGURES', {})
FOLDER = 'Characters/People'

eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rep = {'placed': {}, 'kept_mannequin': [], 'idle': '', 'warnings': [], 'undone': []}


def comp_named(actor, cls, name):
    try:
        for c in actor.get_components_by_class(cls):
            if str(c.get_name()) == name:
                return c
    except Exception:
        pass
    return None


def mannequin(actor, show):
    m = comp_named(actor, unreal.SkeletalMeshComponent, MANNEQUIN_COMPONENT)
    if m is None:
        rep['warnings'].append('%s: no %s component to %s' % (actor.get_actor_label(), MANNEQUIN_COMPONENT, 'show' if show else 'hide'))
        return
    m.set_visibility(show, False)
    m.set_hidden_in_game(not show, False)


def figure_blueprint(name):
    if FIGURES.get(name):
        return FIGURES[name]
    found = []
    try:
        for d in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(unreal.Name(BUILT_PATH), True):
            p = str(d.package_name)
            if str(d.asset_class_path.asset_name) == 'Blueprint' and ('/%s/' % name in p or p.endswith('_' + name)):
                found.append(p)
    except Exception as e:
        rep['warnings'].append('asset registry: %s' % str(e)[:80])
    # The actor Blueprint is named for the person; anything deeper in the folder is a part of it.
    found.sort(key=lambda p: (p.count('/'), len(p)))
    return found[0] if found else None


def idle(body_mesh):
    # One idle serves all three: MetaHuman bodies share a skeleton. Made once, then found.
    if eal.does_asset_exist(IDLE_PATH):
        return unreal.load_asset(IDLE_PATH), 'found'
    src, src_mesh = unreal.load_asset(IDLE_SOURCE), unreal.load_asset(IDLE_SOURCE_MESH)
    if src is None or src_mesh is None or body_mesh is None:
        return None, 'the mannequin idle or a mesh is missing'
    # 1. The engine's own retargeting, with the retargeter it makes for the two meshes when none is given.
    try:
        made = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
            [unreal.AssetRegistryHelpers.create_asset_data(src)], src_mesh, body_mesh, None, '', '', '', '_MetaHuman', False, True)
        if made:
            got = str(made[0].package_name)
            if got != IDLE_PATH:
                eal.rename_asset(got, IDLE_PATH)
            if eal.does_asset_exist(IDLE_PATH):
                return unreal.load_asset(IDLE_PATH), 'retargeted from the mannequin idle'
    except Exception as e:
        rep['warnings'].append('retarget: %s' % str(e)[:120])
    # 2. The two skeletons name their bones alike: let the MetaHuman skeleton play the mannequin's idle as it is.
    try:
        body_mesh.get_editor_property('skeleton').add_compatible_skeleton(src.get_editor_property('skeleton'))
        return src, 'the mannequin idle itself, through a compatible skeleton (proportions are the mannequin\'s: check the hands and feet)'
    except Exception as e:
        rep['warnings'].append('compatible skeleton: %s' % str(e)[:120])
    return None, 'no idle: the figure stands in its build pose. Make %s by hand (Retarget Animations on MM_Idle) and run again' % IDLE_PATH


for a in list(eas.get_all_level_actors()):
    if str(a.get_folder_path()).startswith(FOLDER) and (not ONLY or a.get_actor_label() == 'MH_' + ONLY):
        eas.destroy_actor(a)

for name, label in SUSPECT_LABELS.items():
    if ONLY and name != ONLY:
        continue
    suspect = next((a for a in eas.get_all_level_actors() if a.get_actor_label() == label), None)
    if suspect is None:
        rep['warnings'].append('%s is not in the level' % label)
        continue
    if UNDO:
        mannequin(suspect, True)
        rep['undone'].append(name)
        continue
    path = figure_blueprint(name)
    bp = unreal.load_asset(path) if path else None
    if bp is None:
        mannequin(suspect, True)
        rep['kept_mannequin'].append('%s: no built figure under %s yet' % (name, BUILT_PATH))
        continue
    loc, rot = suspect.get_actor_location(), suspect.get_actor_rotation()
    fig = eas.spawn_actor_from_object(bp, loc, unreal.Rotator(roll=0.0, pitch=0.0, yaw=rot.yaw + FIGURE_YAW))
    if fig is None:
        rep['kept_mannequin'].append('%s: %s could not be placed' % (name, path))
        continue
    fig.set_actor_label('MH_' + name)
    fig.set_folder_path(FOLDER)
    fig.tags = [unreal.Name(name), unreal.Name('Figure')]
    fig.attach_to_actor(suspect, unreal.Name(''), unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                        unreal.AttachmentRule.KEEP_WORLD, False)
    fig.set_actor_enable_collision(False)
    row = {'figure': path, 'at': [round(loc.x), round(loc.y), round(loc.z)], 'yaw': rot.yaw + FIGURE_YAW}
    body = comp_named(fig, unreal.SkeletalMeshComponent, 'Body')
    face = comp_named(fig, unreal.SkeletalMeshComponent, 'Face')
    if body is None or face is None:
        rep['warnings'].append('%s: the figure has no %s mesh by that name; dress_characters.py will not find it'
                               % (name, 'Body' if body is None else 'Face'))
    if body is not None:
        mesh = body.get_editor_property('skeletal_mesh_asset')
        anim, how = idle(mesh)
        rep['idle'] = rep['idle'] or how
        if anim is not None:
            try:
                body.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                play = unreal.SingleAnimationPlayData()
                play.set_editor_property('anim_to_play', anim)
                play.set_editor_property('saved_looping', True)
                play.set_editor_property('saved_playing', True)
                body.set_editor_property('animation_data', play)
                row['idle'] = True
            except Exception as e:
                rep['warnings'].append('%s idle: %s' % (name, str(e)[:120]))
        # Where the eyes came out, for the interview camera (BP_Suspect's own looks at about 160 cm).
        try:
            head = body.get_socket_location(unreal.Name('head'))
            row['head_above_floor'] = round(head.z - loc.z)
        except Exception:
            pass
    mannequin(suspect, False)
    rep['placed'][name] = row

if SAVE:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
UNDO = False
ONLY = None
json.dumps(rep)
