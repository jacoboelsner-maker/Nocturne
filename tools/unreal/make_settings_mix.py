# The sound mix the Settings volumes act through (BP_Detective.ApplySetting, bp_detective_ui.dsl): an empty mix that
# the game gives one override a group (everything, voices, music, room). Run through execute_python; leaves an existing one alone.
PATH = '/Game/Nocturne/Audio/Mixes/Mix_Settings'
made = False
if not unreal.EditorAssetLibrary.does_asset_exist(PATH):
    unreal.AssetToolsHelpers.get_asset_tools().create_asset('Mix_Settings', '/Game/Nocturne/Audio/Mixes', unreal.SoundMix, unreal.SoundMixFactory())
    unreal.EditorAssetLibrary.save_asset(PATH)
    made = True
str({'mix': PATH, 'made': made, 'exists': unreal.EditorAssetLibrary.does_asset_exist(PATH)})
