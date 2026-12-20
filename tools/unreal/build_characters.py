# Makes the four MetaHuman Character assets and writes the settings that MetaHuman Creator lets a script
# write. Prepend character_values.py. Run probe_metahuman.py first.
#
# What this does: one MetaHuman Character asset per person under /Game/Nocturne/Characters/<Name>/, with
# the make-up (and any other entry under `scripted`) written through the asset's properties. With the
# switches on it also asks Epic's servers for the textures and the face rig, and builds the character.
# What it does not do: choose a preset, sculpt the face, set the body, hair or clothes. Those are done by
# hand in the Creator, following docs/CHARACTERS.md.
#
# The property names in character_values.py are guesses from Epic's documentation, not from a run. The
# script never stops on a name it cannot find: it reports the name and what the object does offer.
# Rerunning is safe: an asset that exists is opened, not replaced.
import json

eal = unreal.EditorAssetLibrary
rep = {'made': [], 'found': [], 'applied': [], 'missed': [], 'cloud': [], 'built': [], 'by_hand': [], 'warnings': []}


def hexcol(h):
    h = h.lstrip('#')

    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)


def offers(obj):
    return sorted(n for n in dir(obj) if not n.startswith('_') and not callable(getattr(obj, n, None)))[:40]


def write(obj, spec, where, done):
    # Writes a nested table of properties. A struct is read, changed and written back, since Python gets a
    # copy. Returns True if every write at this level was accepted. Names written go into `done`; the
    # caller counts them as applied only if the struct that holds them was itself written back.
    ok = True
    for key, val in spec.items():
        try:
            cur = obj.get_editor_property(key)
        except Exception:
            rep['missed'].append({'name': where + key, 'offers': offers(obj),
                                  'note': 'names under it were not tried' if isinstance(val, dict) else ''})
            ok = False
            continue
        inner = []
        if isinstance(val, dict):
            write(cur, val, where + key + '.', inner)
            new = cur
        elif isinstance(val, str) and val.startswith('#'):
            new = hexcol(val)
            inner.append(where + key)
        else:
            new = val
            inner.append(where + key)
        try:
            obj.set_editor_property(key, new)
            done.extend(inner)
        except Exception as e:
            rep['missed'].append({'name': where + key, 'error': str(e)[:80], 'lost': inner if isinstance(val, dict) else []})
            ok = False
    return ok


def first(names):
    for n in names:
        c = getattr(unreal, n, None)
        if c is not None:
            return c
    return None


def character(name):
    folder = '%s/%s' % (CHAR_PATH, name)
    path = '%s/MHC_%s' % (folder, name)
    if eal.does_asset_exist(path):
        rep['found'].append(path)
        return unreal.load_asset(path)
    if not CREATE_ASSETS:
        return None
    cls = getattr(unreal, 'MetaHumanCharacter', None)
    fac = first(['MetaHumanCharacterFactoryNew', 'MetaHumanCharacterFactory'])
    if cls is None or fac is None:
        rep['by_hand'].append('%s: create the MetaHuman Character asset by hand (class or factory not offered to Python)' % path)
        return None
    try:
        a = unreal.AssetToolsHelpers.get_asset_tools().create_asset('MHC_%s' % name, folder, cls, fac())
    except Exception as e:
        rep['by_hand'].append('%s: %s' % (path, str(e)[:80]))
        return None
    if a is None:
        rep['by_hand'].append('%s: create_asset returned nothing; create the MetaHuman Character asset by hand' % path)
        return None
    rep['made'].append(path)
    return a


def call(label, fn):
    try:
        fn()
        return True
    except Exception as e:
        rep['warnings'].append('%s: %s' % (label, str(e)[:100]))
        return False


try:
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
except Exception as e:
    sub = None
    rep['warnings'].append('MetaHumanCharacterEditorSubsystem is not available: %s' % str(e)[:80])

rep['switches'] = {'CREATE_ASSETS': CREATE_ASSETS, 'REQUEST_TEXTURES': REQUEST_TEXTURES, 'REQUEST_RIG': REQUEST_RIG,
                   'BUILD': BUILD, 'ONLY': ONLY, 'SAVE': SAVE}
if sum(1 for x in (REQUEST_TEXTURES, REQUEST_RIG, BUILD) if x) > 1:
    rep['warnings'].append('more than one slow step in one run: the texture request may not have finished when the next step starts. One step per run is safer.')

for name, who in CHARACTERS.items():
    if ONLY and name != ONLY:
        continue
    ch = character(name)
    if ch is None:
        continue
    # Epic's page says the Creator's subsystem wants a character registered for editing before it is changed.
    opened = sub is not None and call(name + ' open for editing', lambda: sub.try_add_object_to_edit(ch))
    write(ch, who.get('scripted', {}), name + '.', rep['applied'])
    if who.get('scripted', {}).get('makeup_settings') and sub is not None:
        call(name + ' commit make-up', lambda: sub.commit_makeup_settings(ch, ch.get_editor_property('makeup_settings')))
    if name == 'Lucia':
        rep['by_hand'].append('Lucia: choose the lips, eyes and blush styles by hand; a colour may not show until a style is chosen')
    if SAVE:
        eal.save_asset('%s/%s/MHC_%s' % (CHAR_PATH, name, name))
    if sub is None:
        continue
    # The three slow steps. Each reaches Epic's servers or takes minutes; all are off by default.
    if REQUEST_TEXTURES and call(name + ' textures', lambda: sub.request_texture_sources(
            ch, unreal.MetaHumanCharacterTextureRequestParams())):
        rep['cloud'].append(name + ': textures')
    if REQUEST_RIG:
        def rig():
            p = unreal.MetaHumanCharacterAutoRiggingRequestParams()
            p.set_editor_property('rig_type', getattr(unreal.MetaHumanRigType, who['rig']))
            p.set_editor_property('blocking', True)
            sub.request_auto_rigging(ch, p)
        if call(name + ' rig', rig):
            rep['cloud'].append(name + ': rig (%s)' % who['rig'])
    if BUILD:
        def build():
            p = unreal.MetaHumanCharacterEditorBuildParameters()
            p.set_editor_property('absolute_build_path', '%s/%s/Built' % (CHAR_PATH, name))
            p.set_editor_property('pipeline_type', unreal.MetaHumanDefaultPipelineType.OPTIMIZED)
            p.set_editor_property('pipeline_quality', getattr(unreal.MetaHumanQualityLevel, who['quality']))
            sub.build_meta_human(ch, p)
        if call(name + ' build', build):
            rep['built'].append(name)
    if opened:
        call(name + ' close', lambda: sub.remove_object_to_edit(ch))

# If the editor keeps Python's globals between runs, a switch turned on once would stay on. Turn them off.
REQUEST_TEXTURES = REQUEST_RIG = BUILD = False
ONLY = None

json.dumps(rep)
