# Sets the hair and garment colours on the BUILT figures' own material instances. Prepend character_values.py.
# Run after every BUILD of a person (a build writes the instances afresh), before place_characters.py or
# after it, in any level. PC steps: docs/CHARACTERS.md section 1, step 6.
#
# Why here: on this PC the Creator offers no colour parameters on a character, before or after a build
# (2026-12-20), so build_characters.py can set none. The build writes material instances under
# BUILT_PATH/<Name>/Grooms and /Clothing, and those take the values. First written on the PC; this version
# reads its values from character_values.py and matches a hair number by how its name ends or by its whole
# name, so "MelaninVariation" and "WhiteMelinin" are left as Epic set them.
import json

ONLY = globals().get('ONLY', None)
SAVE = globals().get('SAVE', True)
mel, eal = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
rep = {'hair': {}, 'cloth': {}, 'left_alone': {}, 'warnings': []}


def lin(h):
    h = h.lstrip('#')
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(f(int(h[0:2], 16) / 255.0), f(int(h[2:4], 16) / 255.0), f(int(h[4:6], 16) / 255.0), 1.0)


def instances(folder):
    out = []
    try:
        for p in eal.list_assets(folder, True, False):
            a = unreal.load_asset(str(p).split('.')[0])
            if isinstance(a, unreal.MaterialInstanceConstant):
                out.append(a)
    except Exception as e:
        rep['warnings'].append('%s: %s' % (folder, str(e)[:100]))
    return out


def hair_value(pname, vals):
    n = str(pname).lower()
    if any(w in n for w in BUILT_HAIR_NOT):
        return None
    for word, i in BUILT_HAIR_ENDS.items():
        if n.endswith(word):
            return vals[i]
    return vals[2] if n in BUILT_HAIR_WHITE else None


try:
    for who in ([ONLY] if ONLY else list(BUILD_PEOPLE)):
        if who not in BUILT_HAIR:
            rep['warnings'].append('%r is nobody' % who)
            continue
        for a in instances('%s/%s/Grooms' % (BUILT_PATH, who)):
            name = str(a.get_name())
            if any(w in name.lower() for w in BUILT_HAIR_NOT):
                continue
            done, left = {}, []
            for n in mel.get_scalar_parameter_names(a):
                v = hair_value(n, BUILT_HAIR[who])
                if v is None:
                    left.append(str(n))
                    continue
                done[str(n)] = [round(mel.get_material_instance_scalar_parameter_value(a, n), 2), v]
                mel.set_material_instance_scalar_parameter_value(a, n, v)
            mel.update_material_instance(a)
            if SAVE:
                eal.save_loaded_asset(a, False)
            rep['hair']['%s/%s' % (who, name)] = done
            rep['left_alone']['%s/%s' % (who, name)] = sorted(n for n in left if 'melan' in n.lower() or 'white' in n.lower() or 'red' in n.lower())
        for a in instances('%s/%s/Clothing' % (BUILT_PATH, who)):
            name = str(a.get_name())
            for part, col in BUILT_CLOTH[who].items():
                if name.split('_')[-1].lower().startswith(part.lower()):          # ..._Shirt, ..._Short or ..._Shorts
                    for n in BUILT_CLOTH_PARAMS:
                        mel.set_material_instance_vector_parameter_value(a, n, lin(col))
                    mel.update_material_instance(a)
                    if SAVE:
                        eal.save_loaded_asset(a, False)
                    rep['cloth'].setdefault(who, []).append(name)
        if not [k for k in rep['hair'] if k.startswith(who + '/')]:
            rep['warnings'].append('%s: no hair material instance under %s/%s/Grooms. Is the person built?' % (who, BUILT_PATH, who))
finally:
    globals().pop('ONLY', None)

json.dumps(rep)
