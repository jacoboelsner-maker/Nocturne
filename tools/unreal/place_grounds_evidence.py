# M5: the lemon walk ashtray as evidence (docs/EVIDENCE.md, clue C12 with C16).
# Before Lucia's third admission the ashtray is only cigarette ash (the brain answers C12_ASH).
# The reveal ASHTRAY (BP_NocturneGameMode.Reveal) removes the ash-only actor and shows the burnt page.
# Folder GroundsEvidence. Idempotent. Run after build_grounds.py and build_study.py (it uses the study's meshes).
# The evidence helpers below are the same as in build_study.py.
import json, math, os

M = '/Game/Nocturne/Materials/'
I = '/Game/InspectionSystemPro/'
E = '/Game/Nocturne/Data/Evidence/'
PROPS = '/Game/Nocturne/Props/Study'
REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
TEX_SRC = globals().get('TEX_SRC') or os.path.join(REPO, 'art', 'textures')
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
out = {'warn': []}
for a in eas.get_all_level_actors():
    if str(a.get_folder_path()).split('/')[0] == 'GroundsEvidence':
        eas.destroy_actor(a)
    if str(a.get_folder_path()) == 'Grounds/StandIns':            # the cloud thread's stand-in page: replaced by the real clue
        a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(True)
EV = 'GroundsEvidence'
doc_src = I + 'ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly'
doc_cls = unreal.load_asset(I + 'Blueprints/Core/BP_DocumentInspectionActor').generated_class()
item_src = I + 'ExampleContent/Data/Items/DA_ItemInspection_Key'
cfg_src = I + 'ExampleContent/Data/Items/Config/DA_ItemInspectionConfig_Key'
item_cls = unreal.load_asset(I + 'Blueprints/Core/BP_ItemInspectionActor').generated_class()

def setany(o, names, value):
    for n in names:
        try:
            o.set_editor_property(n, value); return n
        except Exception:
            pass
    out['warn'].append('no property %s on %s' % (names[0], o.get_name()))

def paper_material(tex_name):
    src = os.path.join(TEX_SRC, tex_name + '.png')
    if not os.path.exists(src):
        return None                                              # the texture has not been made yet: plain paper
    t = unreal.AssetImportTask()
    t.filename = src; t.destination_path = '/Game/Nocturne/Props/Paper'; t.destination_name = tex_name
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    mi_path = '/Game/Nocturne/Props/Paper/MI_' + tex_name[2:]
    if not eal.does_asset_exist(mi_path):
        at.create_asset('MI_' + tex_name[2:], '/Game/Nocturne/Props/Paper', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi = unreal.load_asset(mi_path)
    mi.set_editor_property('parent', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/M_Paper'))
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColor', unreal.load_asset('/Game/Nocturne/Props/Paper/' + tex_name))
    mel.set_material_instance_texture_parameter_value(mi, 'PackedMap', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/Letter1/SM_Paper_Letter1_OcclusionRoughnessMetallic'))
    eal.save_asset(mi_path)
    return mi

def document(cid, name, title, pages, loc, yaw, scale, tex=None):
    path = E + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(doc_src, path)
    da = unreal.load_asset(path)
    story = E + 'DA_' + cid                       # the written text, once tools/unreal/import_story.py has run
    if eal.does_asset_exist(story):
        sda = unreal.load_asset(story)
        title = str(sda.get_editor_property('title')); pages = [str(t) for t in sda.get_editor_property('text')]
    da.set_editor_property('title', unreal.Text(title))
    da.set_editor_property('text', [unreal.Text(p) for p in pages])
    da.set_editor_property('use_sounds', False)
    pm = paper_material(tex) if tex else None
    if pm:
        da.set_editor_property('document_material', pm)
    eal.save_asset(path)
    a = eas.spawn_actor_from_class(doc_cls, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label('Evidence_' + name[3:]); a.set_folder_path(EV)
    a.set_editor_property('inspection_content', da)
    a.set_actor_scale3d(unreal.Vector(scale[0], scale[1], 1.0))
    a.tags = [cid, 'Evidence']; reach(a, 13.0)
    out[cid] = 'doc' + ('' if pm or not tex else ' (plain paper: %s.png not made yet)' % tex)

def item(cid, name, title, text, mesh, loc, rot=(0, 0, 0), zoom=None, turn=(0.0, 0.0, 0.0)):
    cpath = E + name + '_Config'
    if not eal.does_asset_exist(cpath):
        eal.duplicate_asset(cfg_src, cpath)
    cfg = unreal.load_asset(cpath)
    setany(cfg, ['ItemStaticMesh', 'item_static_mesh'], mesh)
    setany(cfg, ['bDestroyActorOnInspectionEnd', 'destroy_actor_on_inspection_end', 'b_destroy_actor_on_inspection_end'], False)
    setany(cfg, ['ItemInitialRotation', 'item_initial_rotation'], unreal.Rotator(roll=turn[0], pitch=turn[1], yaw=turn[2]))
    setany(cfg, ['IntroRotationDegrees', 'intro_rotation_degrees'], 0.0)
    setany(cfg, ['ItemSkeletalMesh'], None)                       # the example key must not show
    setany(cfg, ['ItemMeshCenterPointOffset'], unreal.Vector(0, 0, 0))
    eal.save_asset(cpath)
    path = E + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(item_src, path)
    da = unreal.load_asset(path)
    da.set_editor_property('title', unreal.Text(title))
    da.set_editor_property('text', [unreal.Text(text)])
    da.set_editor_property('use_sounds', False)
    setany(da, ['ItemInspectionConfig', 'item_inspection_config'], cfg)
    setany(da, ['Subtitles'], [unreal.Text(text)])                # what the detective notices, shown under the object
    setany(da, ['DialogueWaves'], [])
    eal.save_asset(path)
    a = eas.spawn_actor_from_class(item_cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label('Evidence_' + name[3:]); a.set_folder_path(EV)
    a.set_editor_property('inspection_content', da)
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        if comp.get_name() == 'LevelStaticMesh':
            comp.set_static_mesh(mesh)
            comp.set_collision_profile_name('NoCollision'); comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for comp in a.get_components_by_class(unreal.PointLightComponent):      # the example's coloured studio lights stay off in the room
        comp.set_editor_property('visible', False)
    a.tags = [cid, 'Evidence']; reach(a, 14.0)
    out[cid] = 'item'

def reach(a, r):
    # the example's 64 cm "look at me" sphere swallows its neighbours on a crowded desk: shrink it to the object
    for comp in a.get_components_by_class(unreal.SphereComponent):
        if comp.get_name() == 'InteractionCollision':
            comp.set_sphere_radius(r)
        elif comp.get_name() == 'InteractionArea':
            comp.set_sphere_radius(64.0)


AX, AY, AZ = 1560.0, 662.0, 84.6
C12_IT = "CASA VA\n          \u00b7  Fire\n\n\n\u2026a mezzanotte\u2026\n\nil ladro che siede alla mia tavola\u2026\n\nDuvall, Parigi\u2026\n\nquarant\u2026"
C12_EN = "A burnt page, Casa Vale paper, Arturo's hand.\n\n\u2026at midnight\u2026 the thief who sits at my own table\u2026 Duvall, Paris\u2026 fort\u2026\n\nThere is no cigarette end in the ashtray. Only ash, and this."
# The ash is its own mesh, made by build_study.py (a soft heap with thin curled flakes, in MI_Ash_Grey). The
# first version reused the flat shell patch in black; that is the fallback if the new mesh is not there.
ash = unreal.load_asset(PROPS + '/SM_Grounds_Ash')
old_ash = ash is None
if old_ash:
    out['warn'].append('SM_Grounds_Ash not found: run build_study.py first. The flat patch is used.')
    ash = unreal.load_asset(PROPS + '/SM_Study_Shell')
item('C12', 'DA_C12_Ash', 'The lemon walk ashtray', "Cigarette ash.", ash, (AX, AY, AZ), turn=(65.0, 0.0, 90.0))   # tilted up to the camera (set by eye in the editor for the first, flat version, 2026-12-20: check it suits the heap)
a = [x for x in eas.get_all_level_actors() if x.get_actor_label() == 'Evidence_C12_Ash'][0]
a.tags = ['C12', 'Evidence', 'ASHTRAY']
for comp in a.get_components_by_class(unreal.StaticMeshComponent):
    if comp.get_name() == 'LevelStaticMesh' and old_ash:
        comp.set_material(0, unreal.load_asset(M + 'MI_Soot_Black')); comp.set_world_scale3d(unreal.Vector(0.8, 0.8, 0.6))
document('C12', 'DA_C12_BurntPage', 'The burnt page', [C12_IT, C12_EN], (AX, AY, AZ + 0.6), 25.0, (0.32, 0.32), 'T_C12_BurntPage')
d = [x for x in eas.get_all_level_actors() if x.get_actor_label() == 'Evidence_C12_BurntPage'][0]
d.tags = ['C12', 'Evidence', 'ASHTRAY_ON']
d.set_actor_hidden_in_game(True)
les.save_current_level()
json.dumps(out)