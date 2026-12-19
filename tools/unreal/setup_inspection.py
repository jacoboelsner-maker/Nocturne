# M3-12: wires Jacob's "Inspection System Pro" (Fab) into Nocturne for the examine view (docs/EVIDENCE.md).
# - /Game/Nocturne/Data/DA_NocturneInspectionConfig: the system's global config, using our Interact action
# - BP_NocturnePlayerController (child of the first-person controller) with the inspection controller component
# - BP_Detective gets the inspection character component
# - the game mode uses the new controller
# Idempotent. Run through unreal-mcp execute_python.
import json

I = '/Game/InspectionSystemPro/'
N = '/Game/Nocturne/'
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
out = {}

# 1. config
cfg_path = N + 'Data/DA_NocturneInspectionConfig'
if not eal.does_asset_exist(cfg_path):
    eal.duplicate_asset(I + 'ExampleContent/Config/DA_GlobalInspectionConfig', cfg_path)
cfg = unreal.load_asset(cfg_path)
cfg.set_editor_property('interaction_input_action', unreal.load_asset(N + 'Input/IA_Interact'))
cfg.set_editor_property('discoverable_inspections', [])        # the collectibles menu is outside the loop
eal.save_asset(cfg_path)

def comp_class(path):
    return unreal.load_asset(I + path).generated_class()

def ensure_component(bp, cls, name):
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    for h in handles:
        obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
        if obj and obj.get_class() == cls:
            return obj, False
    params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=cls, blueprint_context=bp)
    new_h, fail = sds.add_new_subobject(params)
    sds.rename_subobject_member_variable(bp, new_h, name)
    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(new_h))
    return obj, True

# 2. player controller
pc_path = N + 'Blueprints/BP_NocturnePlayerController'
if not eal.does_asset_exist(pc_path):
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.load_asset('/Game/FirstPerson/Blueprints/BP_FirstPersonPlayerController').generated_class())
    at.create_asset('BP_NocturnePlayerController', N + 'Blueprints', unreal.Blueprint, f)
pc_bp = unreal.load_asset(pc_path)
c, new = ensure_component(pc_bp, comp_class('Blueprints/Player/BP_InspectionControllerComponent'), 'InspectionController')
c.set_editor_property('global_inspection_config', cfg)
out['pc_component_added'] = new
unreal.BlueprintEditorLibrary.compile_blueprint(pc_bp); eal.save_asset(pc_path)

# 3. detective
det_path = N + 'Blueprints/BP_Detective'
det = unreal.load_asset(det_path)
c, new = ensure_component(det, comp_class('Blueprints/Player/BP_InspectionCharacterComponent'), 'InspectionCharacter')
c.set_editor_property('global_inspection_config', cfg)
c.set_editor_property('use_line_trace_interaction', True)       # look at it, within arm's reach
c.set_editor_property('line_trace_length', 220.0)
out['detective_component_added'] = new
unreal.BlueprintEditorLibrary.compile_blueprint(det); eal.save_asset(det_path)

# 4. game mode
gm_path = N + 'Blueprints/BP_NocturneGameMode'
gm = unreal.load_asset(gm_path)
unreal.get_default_object(gm.generated_class()).set_editor_property('player_controller_class', pc_bp.generated_class())
unreal.BlueprintEditorLibrary.compile_blueprint(gm); eal.save_asset(gm_path)
out['gm_pc'] = str(unreal.get_default_object(gm.generated_class()).get_editor_property('player_controller_class').get_name())
json.dumps(out)
