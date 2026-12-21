# Key remapping, editor step 1 of 3 (docs/KEYS.md section 3, decision D60). Run through unreal-mcp execute_python.
# Idempotent: running it again gives the same assets.
#
# 1. Turns on Enhanced Input's user settings (DefaultInput.ini), which keep each player's keys in their own save.
# 2. Makes IA_Notebook, IA_Pause and IA_Talk, for the three keys that were plain key events (Tab, P, Space Bar):
#    a key event names its key in the graph, so it could never be moved.
# 3. Makes IMC_Nocturne: every key the player can change, each mapping named as tools/suspect_brain/settings.py
#    MAPPINGS names it, so the Settings screen can hand a new key to it. Walking keeps the examine system's own
#    action (IA_InspectionMove) and its modifiers, copied from the examine system's mapping; interact is our IA_Interact,
#    which both TryInteract and the examine system listen to (setup_inspection.py).
# 4. Takes the same keyboard keys off the walking and interact actions in every other mapping context, so a key that
#    has been moved does not still walk. Other actions on those keys are only reported.
import json, os

N = '/Game/Nocturne/Input/'
I = '/Game/InspectionSystemPro/'
IMC_PATH = N + 'IMC_Nocturne'
MOVE = I + 'Blueprints/Input/InspectionCharacter/IA_InspectionMove'
# action: (Unreal's inner key name, input action, label). A test holds these to settings.ACTIONS and MAPPINGS.
KEYS = {
    'forward': ('W', MOVE, 'Walk forward'),
    'back': ('S', MOVE, 'Walk back'),
    'left': ('A', MOVE, 'Walk left'),
    'right': ('D', MOVE, 'Walk right'),
    'interact': ('E', N + 'IA_Interact', 'Look closer, talk'),
    'notebook': ('Tab', N + 'IA_Notebook', 'Notebook'),
    'pause': ('P', N + 'IA_Pause', 'Pause'),
    'talk': ('SpaceBar', N + 'IA_Talk', 'Hold to speak'),
}
MAPPING = 'Nocturne_%s'
NEW_ACTIONS = ('IA_Notebook', 'IA_Pause', 'IA_Talk')
# The actions whose copies of these keys elsewhere are taken off (the template's and the examine system's walking and interact).
TAKE_OFF = ('IA_InspectionMove', 'IA_Move', 'IA_Interact', 'IA_InspectionInteract') + NEW_ACTIONS
LOOK_IN = ('/Game/Input', '/Game/Nocturne/Input', I)      # only if the asset registry cannot list the contexts
# Walking as the third-person template makes it, used only when the examine system's own mapping is not found.
TEMPLATE_MOVE = {'W': ['swizzle'], 'S': ['swizzle', 'negate'], 'A': ['negate'], 'D': []}

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
out = {'config': '', 'actions': [], 'copied': {}, 'taken_off': [], 'also_on_these_keys': [], 'skipped': []}


def safe(what, fn):
    try:
        return fn()
    except Exception as e:
        out['skipped'].append('%s: %s' % (what, str(e)[:160]))
        return None


def key(name):
    k = unreal.Key()
    k.set_editor_property('key_name', name)
    return k


def key_name(k):
    return str(k.get_editor_property('key_name'))


# ---------------------------------------------------------------- 1. user settings on
def enable_user_settings():
    path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_config_dir()), 'DefaultInput.ini')
    head, line = '[/Script/EnhancedInput.EnhancedInputDeveloperSettings]', 'bEnableUserSettings=True'
    text = open(path, encoding='utf-8').read() if os.path.isfile(path) else ''
    lines = text.splitlines()
    if line in lines:
        out['config'] = 'already on in ' + path
    else:
        lines = [l for l in lines if not l.startswith('bEnableUserSettings=')]
        if head in lines:
            lines.insert(lines.index(head) + 1, line)
        else:
            lines += ['', head, line]
        with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
            f.write('\n'.join(lines) + '\n')
        out['config'] = 'turned on in ' + path
    safe('user settings in this editor session', lambda: unreal.get_default_object(unreal.EnhancedInputDeveloperSettings)
         .set_editor_property('enable_user_settings', True))


enable_user_settings()

# ---------------------------------------------------------------- 2. the three new actions
for name in NEW_ACTIONS:
    path = N + name
    if eal.does_asset_exist(path):
        ia = unreal.load_asset(path)
    else:
        ia = at.create_asset(name, N.rstrip('/'), unreal.InputAction, unreal.InputAction_Factory())
    ia.set_editor_property('value_type', unreal.InputActionValueType.BOOLEAN)
    eal.save_loaded_asset(ia)
    out['actions'].append(path)


# ---------------------------------------------------------------- mapping contexts, read and written
def mappings_of(imc):
    try:
        return list(imc.get_editor_property('default_key_mappings').get_editor_property('mappings'))
    except Exception:
        return list(imc.get_editor_property('mappings'))          # engines before the mapping data struct


def set_mappings(imc, maps):
    try:
        data = imc.get_editor_property('default_key_mappings')
        data.set_editor_property('mappings', maps)
        imc.set_editor_property('default_key_mappings', data)
    except Exception:
        imc.set_editor_property('mappings', maps)


def contexts():
    """Every input mapping context in the project but ours: from the asset registry, so a context anywhere under /Game
    that still walks on a moved key is found; the three folders the game is known to use if the registry will not say."""
    paths = []
    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        cls = unreal.TopLevelAssetPath('/Script/EnhancedInput', 'InputMappingContext')
        paths = [str(d.get_editor_property('package_name')) for d in reg.get_assets_by_class(cls, True)
                 if str(d.get_editor_property('package_name')).startswith('/Game/')]
    except Exception as e:
        out['skipped'].append('asset registry: %s (searched %s instead)' % (str(e)[:100], ', '.join(LOOK_IN)))
    if not paths:
        for folder in LOOK_IN:
            paths += [p.split('.')[0] for p in eal.list_assets(folder, recursive=True, include_folder=False)]
    found = []
    for path in dict.fromkeys(paths):
        if path == IMC_PATH:
            continue
        a = unreal.load_asset(path)
        if isinstance(a, unreal.InputMappingContext):
            found.append(a)
    out['contexts'] = [a.get_path_name().split('.')[0] for a in found]
    return found


# The examine system's own walking keys, with their modifiers (swizzle, negate) and triggers.
OTHERS = contexts()
source = {}
for imc in OTHERS:
    for m in mappings_of(imc):
        act = m.get_editor_property('action')
        if act and act.get_path_name().split('.')[0] == MOVE and key_name(m.get_editor_property('key')) in TEMPLATE_MOVE:
            source.setdefault(key_name(m.get_editor_property('key')), (imc.get_name(), m))


def copy_object(obj, outer):
    """A modifier or trigger, made again inside IMC_Nocturne with the same settings."""
    new = unreal.new_object(type(obj), outer=outer)
    for prop in ('order', 'x', 'y', 'z', 'scalar', 'lower_threshold', 'upper_threshold', 'type', 'actuation_threshold',
                 'hold_time_threshold', 'tap_release_time_threshold', 'is_one_shot', 'b_is_one_shot', 'fixed_size'):
        try:
            new.set_editor_property(prop, obj.get_editor_property(prop))
        except Exception:
            pass
    return new


def template_modifiers(imc, name):
    mods = []
    for kind in TEMPLATE_MOVE[name]:
        if kind == 'swizzle':
            mods.append(unreal.new_object(unreal.InputModifierSwizzleAxis, outer=imc))     # its default order is YXZ
        else:
            mods.append(unreal.new_object(unreal.InputModifierNegate, outer=imc))
    return mods


# ---------------------------------------------------------------- 3. IMC_Nocturne
if eal.does_asset_exist(IMC_PATH):
    imc = unreal.load_asset(IMC_PATH)
else:
    imc = at.create_asset('IMC_Nocturne', N.rstrip('/'), unreal.InputMappingContext, unreal.InputMappingContext_Factory())
# On a second run the examine system no longer has the walking keys (step 4 took them): the ones copied the first
# time, already in IMC_Nocturne, are the source then.
for m in mappings_of(imc):
    act = m.get_editor_property('action')
    if act and act.get_path_name().split('.')[0] == MOVE and key_name(m.get_editor_property('key')) in TEMPLATE_MOVE:
        source.setdefault(key_name(m.get_editor_property('key')), ('IMC_Nocturne (copied on an earlier run)', m))
maps = []
for action, (name, ia_path, label) in KEYS.items():
    m = unreal.EnhancedActionKeyMapping()
    m.set_editor_property('action', unreal.load_asset(ia_path))
    m.set_editor_property('key', key(name))
    if ia_path == MOVE and name in source:
        src = source[name][1]
        m.set_editor_property('modifiers', [copy_object(o, imc) for o in src.get_editor_property('modifiers')])
        m.set_editor_property('triggers', [copy_object(o, imc) for o in src.get_editor_property('triggers')])
        out['copied'][action] = 'from ' + source[name][0]
    elif ia_path == MOVE:
        m.set_editor_property('modifiers', template_modifiers(imc, name))
        out['copied'][action] = 'NOT FOUND in the examine system: made as the template makes it (check the direction)'
    else:
        out['copied'][action] = 'new'
    settings = unreal.new_object(unreal.PlayerMappableKeySettings, outer=imc)
    settings.set_editor_property('name', MAPPING % action)
    safe('display name ' + action, lambda: settings.set_editor_property('display_name', unreal.Text(label)))
    safe('display category ' + action, lambda: settings.set_editor_property('display_category', unreal.Text('Keys')))
    # Without these two the mapping has no name, MapPlayerKey has no row to change, and nothing would say so: stop.
    m.set_editor_property('setting_behavior', unreal.PlayerMappableKeySettingBehaviors.OVERRIDE_SETTINGS)
    m.set_editor_property('player_mappable_key_settings', settings)
    maps.append(m)
set_mappings(imc, maps)
eal.save_loaded_asset(imc)

# ---------------------------------------------------------------- 4. the same keys off the other contexts
ours = {name for name, _ia, _l in KEYS.values()}
for other in OTHERS:
    keep, changed = [], False
    for m in mappings_of(other):
        act, k = m.get_editor_property('action'), key_name(m.get_editor_property('key'))
        if k in ours and act and act.get_name() in TAKE_OFF:
            out['taken_off'].append('%s: %s on %s' % (other.get_name(), k, act.get_name()))
            changed = True
            continue
        if k in ours and act:
            out['also_on_these_keys'].append('%s: %s on %s (left alone)' % (other.get_name(), k, act.get_name()))
        keep.append(m)
    if changed:
        set_mappings(other, keep)
        eal.save_loaded_asset(other)

out['imc'] = [(key_name(m.get_editor_property('key')), m.get_editor_property('action').get_name()) for m in mappings_of(imc)]
json.dumps(out, indent=1)
