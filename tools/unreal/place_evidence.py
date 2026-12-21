# M3-12: examinable evidence in the parlor (docs/EVIDENCE.md). Texts from docs/PROPS_TEXT.md.
# Creates the inspection content assets under /Game/Nocturne/Data/Evidence and places the actors
# in the level folder Evidence/. Idempotent. Run after setup_inspection.py.
import json, os

I = '/Game/InspectionSystemPro/'
E = '/Game/Nocturne/Data/Evidence/'
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
out = {}
CARD_SCALE = 0.4

C01_IT = ("CASA VALE\n\nDELITTO A VILLA NOTTURNA\nOttava edizione\n\nIsola di Vale\nSabato 18 agosto 1962\n\n"
          "PROGRAMMA DELLA SERATA\n\n"
          "20:00   Cena in terrazza. Si pescano le carte.\n\n"
          "21:30   La vittima si ritira nello studio.\n\n"
          "22:45   L'Assassino spegne le luci: cinque minuti di buio.\n\n"
          "23:00   La scoperta: la vittima, strangolata con la sciarpa rossa, riversa sulla scrivania.\n\n"
          "24:00   La soluzione.")
C01_EN = ("The evening's programme.\n\n"
          "20:00. Dinner on the terrace. The cards are drawn.\n\n"
          "21:30. The victim retires to the study.\n\n"
          "22:45. The Assassin cuts the lights. Five minutes of darkness.\n\n"
          "23:00. The discovery: the victim, strangled with the red scarf, slumped across the desk.\n\n"
          "Midnight. The solution.")
C02_IT = "LA VEDOVA\n\nIL TESTIMONE\n\nL'ISPETTORE"
C02_EN = "Three role cards.\n\nThe Widow. The Witness. The Inspector.\n\nThere were four at dinner. The Assassin's card is not on the table. Nothing on these says who drew which."

DOCS = [
    ('DA_C01_Programme', 'The programme', [C01_IT, C01_EN], (-252.0, -52.0, 74.8), 25.0, 'T_C01_Programme'),
    ('DA_C02_RoleCards', 'The role cards', [C02_IT, C02_EN], (-305.0, -100.0, 74.8), -20.0, 'T_C02_Vedova'),
]
src = I + 'ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly'
doc_cls = unreal.load_asset(I + 'Blueprints/Core/BP_DocumentInspectionActor').generated_class()

for a in eas.get_all_level_actors():
    if str(a.get_folder_path()).startswith('Evidence'):
        eas.destroy_actor(a)

REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
TEX_SRC = globals().get('TEX_SRC') or os.path.join(REPO, 'art', 'textures')
PROPS = '/Game/Nocturne/Props/Paper'
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
def paper_material(tex_name):
    # imports art/textures/<tex_name>.png and makes a paper material instance that shows it
    t = unreal.AssetImportTask()
    t.filename = TEX_SRC + '\\' + tex_name + '.png'; t.destination_path = PROPS; t.destination_name = tex_name
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    tex = unreal.load_asset(PROPS + '/' + tex_name)
    mi_path = PROPS + '/MI_' + tex_name[2:]
    if not eal.does_asset_exist(mi_path):
        at.create_asset('MI_' + tex_name[2:], PROPS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi = unreal.load_asset(mi_path)
    mi.set_editor_property('parent', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/M_Paper'))
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColor', tex)
    mel.set_material_instance_texture_parameter_value(mi, 'PackedMap', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/Letter1/SM_Paper_Letter1_OcclusionRoughnessMetallic'))
    eal.save_asset(mi_path)
    return mi

for name, title, pages, loc, yaw, tex_name in DOCS:
    path = E + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(src, path)
    da = unreal.load_asset(path)
    da.set_editor_property('title', unreal.Text(title))
    da.set_editor_property('text', [unreal.Text(p) for p in pages])
    da.set_editor_property('use_sounds', False)
    if tex_name:
        da.set_editor_property('document_material', paper_material(tex_name))
    eal.save_asset(path)
    actor = eas.spawn_actor_from_class(doc_cls, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    actor.set_actor_label('Evidence_' + name[3:]); actor.set_folder_path('Evidence')
    actor.set_editor_property('inspection_content', da)
    actor.tags = [name[3:6], 'Evidence']   # the clue id first (C01, C02): BP_Detective tells the notebook what was examined
    if name == 'DA_C02_RoleCards':
        actor.set_actor_scale3d(unreal.Vector(CARD_SCALE, CARD_SCALE, 1.0))
    out[name] = {'cfg': str(da.get_editor_property('document_inspection_config').get_name()), 'bounds': str(actor.get_actor_bounds(False)[1])}
# Two more role cards lie beside the examinable one (dressing only). Enzo keeps the fourth, the Assassin (CASE.md)
paper = unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/SM_Paper')
for k, (nm, dx, dy, yaw) in enumerate((('Testimone', -3, 13, -38.0), ('Ispettore', 14, -6, 55.0))):
    if paper is None:
        out['cards'] = 'SM_Paper not found'; break
    c = eas.spawn_actor_from_object(paper, unreal.Vector(-305.0 + dx, -100.0 + dy, 74.8 + 0.05 * (k + 1)), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    c.set_actor_scale3d(unreal.Vector(CARD_SCALE, CARD_SCALE, 1.0)); c.set_actor_label('RoleCard_' + nm); c.set_folder_path('Evidence')
    c.static_mesh_component.set_material(0, paper_material('T_C02_' + nm))
    c.static_mesh_component.set_collision_profile_name('NoCollision'); c.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
les.save_current_level()
json.dumps(out)
