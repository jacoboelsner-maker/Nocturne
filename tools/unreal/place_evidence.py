# M3-12: examinable evidence in the parlor (docs/EVIDENCE.md). Texts from docs/PROPS_TEXT.md.
# Creates the inspection content assets under /Game/Nocturne/Data/Evidence and places the actors
# in the level folder Evidence/. Idempotent. Run after setup_inspection.py.
import json

I = '/Game/InspectionSystemPro/'
E = '/Game/Nocturne/Data/Evidence/'
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
out = {}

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
C02_IT = "L'ASSASSINO\n\nLA VEDOVA\n\nIL TESTIMONE\n\nL'ISPETTORE"
C02_EN = "Four role cards.\n\nThe Assassin. The Widow. The Witness. The Inspector.\n\nNothing on them says who drew which."

DOCS = [
    ('DA_C01_Programme', 'The programme', [C01_IT, C01_EN], (-252.0, -52.0, 74.8), 25.0),
    ('DA_C02_RoleCards', 'The role cards', [C02_IT, C02_EN], (-305.0, -100.0, 74.8), -20.0),
]
src = I + 'ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly'
doc_cls = unreal.load_asset(I + 'Blueprints/Core/BP_DocumentInspectionActor').generated_class()

for a in eas.get_all_level_actors():
    if str(a.get_folder_path()).startswith('Evidence'):
        eas.destroy_actor(a)

for name, title, pages, loc, yaw in DOCS:
    path = E + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(src, path)
    da = unreal.load_asset(path)
    da.set_editor_property('title', unreal.Text(title))
    da.set_editor_property('text', [unreal.Text(p) for p in pages])
    da.set_editor_property('use_sounds', False)
    eal.save_asset(path)
    actor = eas.spawn_actor_from_class(doc_cls, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    actor.set_actor_label('Evidence_' + name[3:]); actor.set_folder_path('Evidence')
    actor.set_editor_property('inspection_content', da)
    out[name] = {'cfg': str(da.get_editor_property('document_inspection_config').get_name()), 'bounds': str(actor.get_actor_bounds(False)[1])}
les.save_current_level()
json.dumps(out)
