# Makes Lucia, Nico and Enzo as MetaHuman Characters, from what MetaHuman Creator has installed on this PC.
# Prepend character_values.py. Run probe_metahuman.py first. PC steps: docs/CHARACTERS.md section 1.
#
# One run does the steps named in STEPS, for the people in BUILD_PEOPLE (or the one named in ONLY):
#   base     MHC_<Name> becomes a copy of a Creator preset, so the person starts as a finished Epic character
#            (skin, eyes, body, hair, clothes). An asset that is there already and is not such a copy is kept
#            beside it as MHC_<Name>_Blank; nothing is deleted.
#   face     the face model is moved toward other presets by the shares in FACE, plus a small fixed variation.
#            The result depends only on the recipe, so running twice gives the same face. A face rig made for
#            the old face is removed first, and the step is skipped if this recipe was already applied.
#   body     height and a few measurements (BODY), once per recipe.
#   makeup   the `scripted` settings in CHARACTERS (Lucia's make-up, none for the men), committed.
#   hair     the groom whose name fits HAIR best is worn, facial hair is cleared, the hair is coloured.
#   clothes  the garments whose names fit CLOTHES best are worn and coloured (CLOTH_SET).
# and, each only when switched on, one per run, without the steps above unless STEPS is given as well:
#   REQUEST_TEXTURES, REQUEST_RIG   Epic's MetaHuman service (the editor must be signed in to MetaHuman)
#   BUILD                           assembles the figure to BUILT_PATH (minutes, and gigabytes of memory)
#
# The calls are those of Epic's Python reference for MetaHumanCharacterEditorSubsystem, MetaHumanCharacter,
# MetaHumanCharacterPalette and MetaHumanInstance (read 2026-12-20). Names of presets, grooms, garments,
# slots and parameters are not known from the cloud: they are found by the words in character_values.py.
# The script never stops on something it cannot find. It reports what it chose, what there was to choose
# from, and every parameter it saw, so the words can be corrected and the step run again.
import json
import random

eal = unreal.EditorAssetLibrary
rep = {'made': [], 'found': [], 'based': {}, 'face': {}, 'body': {}, 'applied': [], 'missed': [], 'hair': {}, 'clothes': {},
       'parameters': {}, 'cloud': [], 'built': {}, 'choose': [], 'by_hand': [], 'warnings': [], 'available': {}}


def hexcol(h):
    h = h.lstrip('#')

    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)


def offers(obj):
    return sorted(n for n in dir(obj) if not n.startswith('_') and not callable(getattr(obj, n, None)))[:40]


def value(val):
    # '#RRGGBB' is a colour; 'enum:<Enum>.<MEMBER>' is looked up in unreal; anything else is itself.
    if isinstance(val, str) and val.startswith('#'):
        return hexcol(val)
    if isinstance(val, str) and val.startswith('enum:'):
        enum, member = val[5:].split('.')
        return getattr(getattr(unreal, enum), member)
    return val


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
        else:
            try:
                new = value(val)
            except Exception:
                rep['missed'].append({'name': where + key, 'error': 'unreal has no %s' % val})
                ok = False
                continue
            inner.append(where + key)
        try:
            obj.set_editor_property(key, new)
            done.extend(inner)
        except Exception as e:
            rep['missed'].append({'name': where + key, 'error': str(e)[:80], 'lost': inner if isinstance(val, dict) else []})
            ok = False
    return ok


def call(label, fn):
    try:
        return True, fn()
    except Exception as e:
        rep['warnings'].append('%s: %s' % (label, str(e)[:120]))
        return False, None


def low(x):
    return str(x).lower()


def fits(name, words):
    return any(w in low(name) for w in words)


def best(names, want, avoid):
    # The name carrying the earliest word of `want`, and none of `avoid`. None if no name fits.
    scored = []
    for n in names:
        short = low(n).split('/')[-1].split('.')[0]
        if any(a in short for a in avoid):
            continue
        hits = [i for i, w in enumerate(want) if w in short]
        if hits:
            scored.append((hits[0], len(short), n))
    return sorted(scored)[0][2] if scored else None


# ---------- what is installed ----------
def assets_of(*classes):
    out = []
    try:
        for d in unreal.AssetRegistryHelpers.get_asset_registry().get_all_assets():
            if str(d.asset_class_path.asset_name) in classes:
                out.append(str(d.package_name))
    except Exception as e:
        rep['warnings'].append('asset registry: %s' % str(e)[:80])
    return sorted(out)


# Presets are the MetaHuman Characters that are not ours. Wardrobe items are grooms and garments alike.
PRESETS = [p for p in assets_of('MetaHumanCharacter') if not p.startswith(CHAR_PATH + '/')]
WARDROBE = assets_of('MetaHumanWardrobeItem')
rep['available']['presets'] = [p.split('/')[-1] for p in PRESETS]
rep['available']['wardrobe_items'] = WARDROBE


def preset(name):
    # An exact asset name first, then a name that contains the word. A full path is taken as it is.
    if name.startswith('/'):
        return name if name in PRESETS or eal.does_asset_exist(name) else None
    exact = [p for p in PRESETS if low(p.split('/')[-1]) in (low(name), 'mhc_' + low(name))]
    loose = [p for p in PRESETS if low(name) in low(p.split('/')[-1])]
    return (exact or loose or [None])[0]


try:
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
except Exception as e:
    sub = None
    rep['warnings'].append('MetaHumanCharacterEditorSubsystem is not available: %s' % str(e)[:80])


def tag(asset, key, val=None):
    # A note kept on the asset itself, so that a second run knows what the first one did.
    try:
        if val is None:
            return str(eal.get_metadata_tag(asset, key) or '')
        eal.set_metadata_tag(asset, key, val)
    except Exception:
        pass
    return ''


def editing(ch, label):
    return sub is not None and call(label + ' open for editing', lambda: sub.try_add_object_to_edit(ch))[0]


def done_editing(ch, label):
    call(label + ' close', lambda: sub.remove_object_to_edit(ch))


# ---------- base: the person starts as a copy of a preset ----------
def character(name):
    folder = '%s/%s' % (CHAR_PATH, name)
    path = '%s/MHC_%s' % (folder, name)
    have = eal.does_asset_exist(path)
    based = tag(unreal.load_asset(path), 'NocturneBase') if have else ''
    if 'base' in STEPS and not based and CREATE_ASSETS:
        src = next((p for p in (preset(n) for n in FACE[name]['base']) if p), None)
        if src is None:
            rep['choose'].append('%s: none of the presets %s is installed. Put the name of a %s from available.presets first in FACE[%r][\'base\'] and run again'
                                 % (name, FACE[name]['base'], FACE[name]['sex'], name))
        else:
            if have:
                # The asset made on 2026-12-20 has the Creator's default face. It is kept, under another name.
                spare = path + '_Blank'
                if eal.does_asset_exist(spare) or not call(name + ' keep the old asset', lambda: eal.rename_asset(path, spare))[0]:
                    rep['warnings'].append('%s: the old asset could not be set aside as %s; it was left as it is and not rebased' % (name, spare))
                    rep['found'].append(path)
                    return unreal.load_asset(path)
            ok, a = call(name + ' copy of preset', lambda: eal.duplicate_asset(src, path))
            if ok and a is not None:
                a = unreal.load_asset(path) or a
                tag(a, 'NocturneBase', src.split('/')[-1])
                rep['made'].append(path)
                rep['based'][name] = src.split('/')[-1]
                return a
            rep['warnings'].append('%s: the preset %s could not be copied' % (name, src))
    if have:
        rep['found'].append(path)
        if based:
            rep['based'][name] = based
        return unreal.load_asset(path)
    if not CREATE_ASSETS:
        return None
    # No preset to copy: an empty MetaHuman Character, as before. It has the Creator's default face.
    cls = getattr(unreal, 'MetaHumanCharacter', None)
    fac = next((getattr(unreal, n) for n in ('MetaHumanCharacterFactoryNew', 'MetaHumanCharacterFactory') if getattr(unreal, n, None)), None)
    if cls is None or fac is None:
        rep['by_hand'].append('%s: create the MetaHuman Character asset by hand (class or factory not offered to Python)' % path)
        return None
    ok, a = call(path, lambda: unreal.AssetToolsHelpers.get_asset_tools().create_asset('MHC_%s' % name, folder, cls, fac()))
    if a is None:
        rep['by_hand'].append('%s: create the MetaHuman Character asset by hand' % path)
        return None
    rep['made'].append(path)
    return a


# ---------- face: toward other presets, and a little of its own ----------
def coefficients(path, label):
    c = unreal.load_asset(path)
    if c is None or not editing(c, label):
        return None
    ok, v = call(label + ' face model', lambda: [float(x) for x in sub.get_face_model_coefficients(c)])
    done_editing(c, label)
    return v if ok and v else None


def face(name, ch):
    recipe = FACE[name]
    base = rep['based'].get(name)
    sig = json.dumps([base, recipe['blend'], recipe['vary'], recipe['seed']])
    if tag(ch, 'NocturneFace') == sig and not FORCE:
        rep['face'][name] = 'already applied'
        return
    src = preset(base) if base else None
    start = coefficients(src, name + ' base preset') if src else None
    if start is None:
        ok, start = call(name + ' face model', lambda: [float(x) for x in sub.get_face_model_coefficients(ch)])
        if not start:
            rep['face'][name] = 'not changed: the face model could not be read'
            return
        if tag(ch, 'NocturneFace'):
            rep['face'][name] = 'not changed: its base preset is gone, and varying a varied face again would drift'
            return
    new, spread, used, share = list(start), [0.0] * len(start), [], 0.0
    for other, w in recipe['blend']:
        p = preset(other)
        c = coefficients(p, name + ' blend ' + other) if p and p != src else None
        if c is None or len(c) != len(start):
            rep['warnings'].append('%s: blend preset %s not used (%s)' % (name, other, 'not installed' if not p else 'is the base, or its face model differs'))
            continue
        for i in range(len(start)):
            new[i] += w * (c[i] - start[i])
            spread[i] = max(spread[i], abs(c[i] - start[i]))
        used.append(other)
        share += w
    # The variation is drawn once from the person's own seed. Its size follows how far the presets differ on
    # each number, or the number's own size where no second preset was found.
    rnd = random.Random(recipe['seed'])
    for i in range(len(new)):
        new[i] += recipe['vary'] * rnd.gauss(0.0, 1.0) * (spread[i] or abs(start[i]) or 1.0)
    # A rig belongs to the face it was made for: remove it before the face moves.
    call(name + ' remove the old face rig', lambda: sub.remove_face_rig(ch))
    ok = call(name + ' set face model', lambda: sub.set_face_model_coefficients(ch, new))[0] and \
        call(name + ' commit face', lambda: sub.commit_face_state(ch))[0]
    if ok:
        tag(ch, 'NocturneFace', sig)
        rep['face'][name] = {'base': base, 'toward': used, 'share': round(share, 2), 'numbers': len(new),
                             'then': 'textures and the face rig must be asked for again (REQUEST_TEXTURES, then REQUEST_RIG)'}
    else:
        rep['face'][name] = 'not changed'


# ---------- body ----------
def body(name, ch):
    want = BODY[name]
    sig = json.dumps(want, sort_keys=True)
    if tag(ch, 'NocturneBody') == sig and not FORCE:
        rep['body'][name] = 'already applied'
        return
    fixed = False
    try:
        fixed = bool(ch.get_editor_property('fixed_body_type'))
    except Exception:
        pass
    if fixed:
        rep['body'][name] = 'a fixed body type: measurements cannot be set'
        return
    ok, cons = call(name + ' body measurements', lambda: list(sub.get_body_constraints(ch)))
    if not ok or not cons:
        rep['body'][name] = 'no measurements offered'
        return
    names, put = [], {}
    for c in cons:
        n = str(c.get_editor_property('name'))
        names.append(n)
        try:
            lo, hi = float(c.get_editor_property('min_measurement')), float(c.get_editor_property('max_measurement'))
        except Exception:
            lo, hi = None, None
        target = None
        if 'height' in low(n) and want.get('height'):
            target = float(want['height'])
            if lo is not None and hi is not None and hi > lo:
                target = min(max(target, lo), hi)
        else:
            word = next((w for w in want.get('shape', {}) if w in low(n)), None)
            if word and lo is not None and hi is not None and hi > lo:
                target = lo + want['shape'][word] * (hi - lo)
        if target is None:
            continue
        try:
            c.set_editor_property('target_measurement', target)
            c.set_editor_property('is_active', True)
            put[n] = round(target, 1)
        except Exception as e:
            rep['warnings'].append('%s body %s: %s' % (name, n, str(e)[:80]))
    if put and call(name + ' set body', lambda: sub.set_body_constraints(ch, cons))[0] and \
            call(name + ' commit body', lambda: sub.commit_body_state(ch))[0]:
        tag(ch, 'NocturneBody', sig)
    rep['body'][name] = {'set': put, 'measurements': names}


# ---------- make-up and any other settings struct ----------
COMMIT = {'makeup_settings': 'commit_makeup_settings', 'skin_settings': 'commit_skin_settings',
          'eyes_settings': 'commit_eyes_settings', 'head_model_settings': 'commit_head_model_settings'}


def settings(name, ch, table):
    for key, spec in table.items():
        try:
            struct = ch.get_editor_property(key)
        except Exception:
            rep['missed'].append({'name': '%s.%s' % (name, key), 'offers': offers(ch), 'note': 'names under it were not tried'})
            continue
        inner = []
        write(struct, spec, '%s.%s.' % (name, key), inner)
        # skin_settings and head_model_settings are read-only on the asset: the commit is what writes them.
        if key in COMMIT and sub is not None:
            if call('%s commit %s' % (name, key), lambda: getattr(sub, COMMIT[key])(ch, struct))[0]:
                rep['applied'].extend(inner)
            else:
                rep['missed'].append({'name': '%s.%s' % (name, key), 'error': 'the commit was refused', 'lost': inner})
        else:
            try:
                ch.set_editor_property(key, struct)
                rep['applied'].extend(inner)
            except Exception as e:
                rep['missed'].append({'name': '%s.%s' % (name, key), 'error': str(e)[:80], 'lost': inner})


# ---------- hair and clothes ----------
def wardrobe(name, ch):
    # Returns the character's own collection, its instance and the slot names, or None.
    try:
        coll = ch.get_editor_property('internal_collection')
        inst = coll.get_editor_property('default_instance')
        slots = [str(s) for s in coll.get_slot_names()]
    except Exception as e:
        rep['warnings'].append('%s wardrobe: %s' % (name, str(e)[:100]))
        return None
    rep['available'].setdefault('slots', slots)
    return coll, inst, slots


def wear(name, coll, inst, slot, item_path, into):
    item = unreal.load_asset(item_path)
    if item is None:
        return False
    key = None
    try:
        have = list(coll.get_item_keys_for_wardrobe_item(item))
        key = have[0] if have else None
    except Exception:
        pass
    if key is None:
        ok, key = call('%s add %s to %s' % (name, item_path.split('/')[-1], slot), lambda: coll.try_add_item_from_wardrobe_item(unreal.Name(slot), item))
        if not ok or key is None:
            into.setdefault('refused', []).append('%s in %s' % (item_path.split('/')[-1], slot))
            return False
    if call('%s wear %s' % (name, item_path.split('/')[-1]), lambda: inst.set_single_slot_selection(unreal.Name(slot), key))[0]:
        into.setdefault('worn', {})[slot] = item_path.split('/')[-1]
        return True
    return False


def hair(name, ch):
    w = wardrobe(name, ch)
    out = rep['hair'].setdefault(name, {})
    if w is None:
        return
    coll, inst, slots = w
    for s in slots:
        if fits(s, CLEAR_SLOTS):
            # Nobody has a beard or a moustache (D33). An unset key clears the slot.
            call('%s clear %s' % (name, s), lambda: inst.set_single_slot_selection(unreal.Name(s), unreal.MetaHumanPaletteItemKey()))
            out.setdefault('cleared', []).append(s)
    slot = next((s for s in slots if fits(s, HAIR_SLOT) and not fits(s, NOT_HEAD_HAIR)), None)
    grooms = [p for p in WARDROBE if fits(p, ('hair', 'groom')) and not fits(p.split('/')[-1], NOT_HEAD_HAIR)]
    pick = best(grooms, HAIR[name]['want'], HAIR[name]['avoid'])
    if slot is None or pick is None or not wear(name, coll, inst, slot, pick, out):
        out['kept'] = 'the preset\'s own hair (%s)' % ('no hair slot among %s' % slots if slot is None else 'no groom fits; see available.hair')
        rep['available']['hair'] = [p.split('/')[-1] for p in grooms]


def clothes(name, ch):
    w = wardrobe(name, ch)
    out = rep['clothes'].setdefault(name, {})
    if w is None:
        return
    coll, inst, slots = w
    garments = [p for p in WARDROBE if not fits(p, ('hair', 'groom', 'brow', 'lash', 'beard', 'stache', 'fuzz'))]
    rep['available']['garments'] = [p.split('/')[-1] for p in garments]
    taken = set()
    for row in CLOTHES[name]:
        slot = next((s for s in slots if fits(s, row['slot']) and not fits(s, HAIRISH_SLOTS) and s not in taken), None)
        if slot is None:
            out.setdefault('no_slot', []).append('/'.join(row['want'][:3]))
            continue
        taken.add(slot)
        pick = best(garments, row['want'], row['avoid'])
        if pick is None or not wear(name, coll, inst, slot, pick, out):
            out.setdefault('kept', []).append('%s: what the preset wears' % slot)


def colour(name, ch):
    # Colours everything worn, whoever chose it. Parameters exist only after a preview assembly.
    w = wardrobe(name, ch)
    if w is None:
        return
    coll, inst, slots = w
    call(name + ' assemble for preview', lambda: sub.assemble_for_preview(ch))
    ok, paths = call(name + ' parameters', lambda: list(inst.get_instance_parameter_item_paths()))
    seen = rep['parameters'].setdefault(name, {})
    for path in (paths or []):
        try:
            key = path.get_editor_property('item')
            slot, shown = str(coll.get_item_slot_name(key)), str(coll.get_item_display_name(key))
        except Exception:
            slot, shown = '', ''
        hairish = fits(slot, HAIRISH_SLOTS)
        if (hairish and 'hair' not in STEPS) or (not hairish and 'clothes' not in STEPS) or not slot or slot == 'None':
            continue
        rules = HAIR[name]['set'] if hairish else CLOTH_SET[name]
        ok, params = call('%s parameters of %s' % (name, shown or slot), lambda: list(inst.get_instance_parameters(path)))
        for p in (params or []):
            pname = str(p.get_editor_property('name'))
            kind = 'color' if p.get_color() is not None else 'float' if p.get_float() is not None else 'bool' if p.get_bool() is not None else 'other'
            row = {'kind': kind}
            for words, val in rules:
                if not fits(pname, words):
                    continue
                if kind == 'color' and isinstance(val, str):
                    row['set'] = val if p.set_color(hexcol(val)) else 'refused'
                elif kind == 'float' and isinstance(val, (int, float)) and not isinstance(val, bool):
                    row['set'] = val if p.set_float(float(val)) else 'refused'
                elif kind == 'bool' and isinstance(val, bool):
                    row['set'] = val if p.set_bool(val) else 'refused'
                else:
                    continue                    # the words fit but the kind does not: try the next row
                break
            seen.setdefault('%s: %s' % (slot, shown), {})[pname] = row


# ---------- the three slow steps ----------
def cloud_and_build(name, who, ch):
    if REQUEST_TEXTURES:
        def textures():
            p = unreal.MetaHumanCharacterTextureRequestParams()
            p.set_editor_property('blocking', True)
            sub.request_texture_sources(ch, p)
        if call(name + ' textures', textures)[0]:
            rep['cloud'].append(name + ': textures')
    if REQUEST_RIG:
        def rig():
            p = unreal.MetaHumanCharacterAutoRiggingRequestParams()
            kind = next((getattr(unreal.MetaHumanRigType, n) for n in RIG_NAMES[who['rig']] if hasattr(unreal.MetaHumanRigType, n)), None)
            if kind is None:
                raise Exception('MetaHumanRigType has none of %s' % (RIG_NAMES[who['rig']],))
            p.set_editor_property('rig_type', kind)
            p.set_editor_property('blocking', True)
            sub.request_auto_rigging(ch, p)
        if call(name + ' rig', rig)[0]:
            rep['cloud'].append(name + ': rig (%s)' % who['rig'])
    if BUILD:
        ready = call(name + ' ready to build', lambda: sub.can_build_meta_human(ch, True))
        if ready[0] and ready[1] is False:
            rep['built'][name] = 'not built: the Creator says it is not ready (textures and rig first; the reason is in the Output Log)'
            return

        def build():
            p = unreal.MetaHumanCharacterEditorBuildParameters()
            p.set_editor_property('absolute_build_path', BUILT_PATH)
            p.set_editor_property('name_override', name)
            p.set_editor_property('pipeline_type', unreal.MetaHumanDefaultPipelineType.OPTIMIZED)
            p.set_editor_property('pipeline_quality', getattr(unreal.MetaHumanQualityLevel, who['quality']))
            sub.build_meta_human(ch, p)
        if call(name + ' build', build)[0]:
            made = [p for p in assets_of('Blueprint') if p.startswith(BUILT_PATH + '/') and ('/%s/' % name in p or p.endswith('_' + name))]
            rep['built'][name] = made or 'built, but no Blueprint was found under %s: look for it and name it in place_characters.py' % BUILT_PATH


rep['switches'] = {'STEPS': list(STEPS), 'FORCE': FORCE, 'CREATE_ASSETS': CREATE_ASSETS, 'REQUEST_TEXTURES': REQUEST_TEXTURES,
                   'REQUEST_RIG': REQUEST_RIG, 'BUILD': BUILD, 'ONLY': ONLY, 'SAVE': SAVE}
if sum(1 for x in (REQUEST_TEXTURES, REQUEST_RIG, BUILD) if x) > 1:
    rep['warnings'].append('more than one slow step in one run: the texture request may not have finished when the next step starts. One step per run is safer.')

for name, who in CHARACTERS.items():
    if (ONLY and name != ONLY) or (not ONLY and name not in BUILD_PEOPLE):
        continue
    ch = character(name)
    if ch is None:
        continue
    path = '%s/%s/MHC_%s' % (CHAR_PATH, name, name)
    if sub is None:
        continue
    # The Creator's subsystem wants a character registered for editing before it is changed or built.
    opened = editing(ch, name)
    if 'face' in STEPS:
        face(name, ch)
    if 'body' in STEPS:
        body(name, ch)
    if 'makeup' in STEPS:
        settings(name, ch, who.get('scripted', {}))
    if 'hair' in STEPS:
        hair(name, ch)
    if 'clothes' in STEPS:
        clothes(name, ch)
    if 'hair' in STEPS or 'clothes' in STEPS:
        colour(name, ch)
    if SAVE:
        eal.save_asset(path)
    cloud_and_build(name, who, ch)
    if SAVE and (REQUEST_TEXTURES or REQUEST_RIG or BUILD):
        eal.save_asset(path)
    if opened:
        done_editing(ch, name)

# If the editor keeps Python's globals between runs, a switch turned on once would stay on. Turn them off.
REQUEST_TEXTURES = REQUEST_RIG = BUILD = FORCE = False
ONLY = None

json.dumps(rep)
