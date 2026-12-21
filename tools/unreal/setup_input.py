# M2: Nocturne input. Removes jumping (not part of the loop) and adds IA_Interact
# on left mouse and gamepad A (E moved to IMC_Nocturne, D59). Idempotent.
at = unreal.AssetToolsHelpers.get_asset_tools()
IA_PATH = '/Game/Nocturne/Input/IA_Interact'
if unreal.EditorAssetLibrary.does_asset_exist(IA_PATH):
    ia = unreal.load_asset(IA_PATH)
else:
    ia = at.create_asset('IA_Interact', '/Game/Nocturne/Input', unreal.InputAction, unreal.InputAction_Factory())
ia.set_editor_property('value_type', unreal.InputActionValueType.BOOLEAN)

imc = unreal.load_asset('/Game/Input/IMC_Default')
jump = unreal.load_asset('/Game/Input/Actions/IA_Jump')
imc.unmap_all_keys_from_action(jump)
imc.unmap_all_keys_from_action(ia)
# E is not here since D59: it is the player's key now, in IMC_Nocturne (tools/unreal/keys/setup_keys.py). Putting it
# back here would make E interact even after the player moved Interact to another key.
for k in ('Gamepad_FaceButton_Bottom', 'LeftMouseButton'):
    key = unreal.Key()
    key.set_editor_property('key_name', k)
    imc.map_key(ia, key)
unreal.EditorAssetLibrary.save_loaded_asset(ia)
unreal.EditorAssetLibrary.save_loaded_asset(imc)
rows = []
for m in imc.get_editor_property('default_key_mappings').get_editor_property('mappings'):
    rows.append('%s <- %s' % (m.action.get_name(), m.key.get_editor_property('key_name')))
'\n'.join(rows)
