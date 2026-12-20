# M5: Nico and Enzo as child Blueprints of BP_Suspect (own id and name), placed in the parlor. Idempotent.
import unreal, json
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
parent = unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class()
out = []
SPOTS = {'Nico': ('nico', 'Nico Serra', (-470, 90, 0), -20), 'Enzo': ('enzo', 'Enzo Rinaldi', (300, -200, 0), 110)}
for name, (sid, disp, loc, yaw) in SPOTS.items():
    path = '/Game/Nocturne/Blueprints/BP_Suspect_' + name
    if not eal.does_asset_exist(path):
        f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', parent)
        at.create_asset('BP_Suspect_' + name, '/Game/Nocturne/Blueprints', unreal.Blueprint, f)
    bp = unreal.load_asset(path)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    cdo.set_editor_property('SuspectId', sid); cdo.set_editor_property('DisplayName', disp)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_asset(path)
    label = 'Suspect_' + name
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == label:
            eas.destroy_actor(a)
    a = eas.spawn_actor_from_class(bp.generated_class(), unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(label); a.set_folder_path('Gameplay')
    out.append('%s %s %s' % (label, a.get_editor_property('SuspectId'), a.get_editor_property('DisplayName')))
for a in eas.get_all_level_actors():
    if a.get_actor_label() == 'Suspect_Placeholder':
        a.set_actor_label('Suspect_Lucia')
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
json.dumps(out)