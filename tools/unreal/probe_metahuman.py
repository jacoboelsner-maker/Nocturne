# Run this first, on its own, in the Nocturne editor (execute_python). It changes nothing.
# It lists what Python can see of this engine's MetaHuman Creator and what is in the project: the classes
# and the member names dir() shows for each (not always every property), and the assets whose class is one
# of the names in WANTED below (those class names are guesses; add to them if the lists come back empty). The full list is written to Saved/metahuman_probe.json; a summary is
# returned. docs/CHARACTERS.md section 7 says what to do with the answer.
import json
import os

out = {'classes': sorted(n for n in dir(unreal) if 'MetaHuman' in n), 'members': {}, 'assets': {}, 'notes': []}


def members(o):
    return sorted(n for n in dir(o) if not n.startswith('_'))


for name in out['classes']:
    try:
        out['members'][name] = members(getattr(unreal, name))
    except Exception as e:
        out['notes'].append('%s: %s' % (name, str(e)[:80]))

try:
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    out['subsystem'] = members(sub) if sub else None
except Exception as e:
    out['subsystem'] = None
    out['notes'].append('no MetaHumanCharacterEditorSubsystem: enable the MetaHuman Creator plugin. %s' % str(e)[:80])

# What is in the project and the plugins: presets, wardrobe items, grooms, outfits.
WANTED = ('MetaHumanCharacter', 'MetaHumanWardrobeItem', 'MetaHumanCollection', 'GroomAsset', 'GroomBindingAsset',
          'ChaosOutfitAsset', 'ChaosClothAsset')
try:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for d in reg.get_all_assets():
        cls = str(d.asset_class_path.asset_name)
        if cls in WANTED:
            out['assets'].setdefault(cls, []).append(str(d.package_name))
    for k in out['assets']:
        out['assets'][k].sort()
except Exception as e:
    out['notes'].append('asset registry: %s' % str(e)[:80])

path = ''
try:
    path = os.path.join(unreal.Paths.project_saved_dir(), 'metahuman_probe.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
except Exception as e:
    path = ''
    out['notes'].append('could not write the file: %s' % str(e)[:80])

json.dumps({
    'written_to': path,
    'metahuman_classes': len(out['classes']),
    'has_subsystem': bool(out.get('subsystem')),
    'settings_structs': [n for n in out['classes'] if n.endswith(('Settings', 'Properties', 'Params', 'Parameters'))],
    'assets': {k: len(v) for k, v in out['assets'].items()},
    'notes': out['notes'],
})
