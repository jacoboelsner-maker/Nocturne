# Makes Lucia, Nico and Enzo as MetaHuman Characters, from what MetaHuman Creator has installed on this PC.
# Prepend character_values.py. Run probe_metahuman.py first. PC steps: docs/CHARACTERS.md section 1.
#
# One run does the steps named in STEPS, for the people in BUILD_PEOPLE (or the one named in ONLY):
#   base     MHC_<Name> becomes a copy of a Creator preset, so the person starts as a finished Epic character
#            (skin, eyes, body, hair, clothes). An asset that is there already and is not such a copy is kept
#            beside it as MHC_<Name>_Blank; nothing is deleted.
#   face     NOT in the default STEPS: it crashed the 5.9 editor on Jacob's PC (character_values.py). When
#            asked for by name, the face model is moved toward other presets by the shares in FACE, plus a
#            small fixed variation. A face rig made for the old face is removed first.
#   body     height and a few measurements (BODY), once per recipe.
#   makeup   the `scripted` settings in CHARACTERS (Lucia's make-up, none for the men), committed.
#   skin     (by name only) lists every preset's skin texture numbers and gives the person those SKIN asks
#            for. There is no age control; textures must be requested again afterwards.
#   hair     the groom whose name fits HAIR best is worn, facial hair is cleared, the hair is coloured.
#   clothes  the garments whose names fit CLOTHES best are worn and coloured (CLOTH_SET).
#   colour   (by name only) the hair and cloth colours again, on whatever is worn. BUILD does this itself
#            before it builds, and reports when the Creator offered no colours to set.
# and, each only when switched on, one per run, without the steps above unless STEPS is given as well:
#   REQUEST_TEXTURES, REQUEST_RIG   Epic's MetaHuman service (the editor must be signed in to MetaHuman)
#   BUILD                           assembles the figure to BUILT_PATH (minutes, and gigabytes of memory)
#
# A person whose base preset is not found is left exactly as they are: no step touches them (`choose`).
# The slow steps want ONLY, an asset that is a copy of a preset, and nothing else in the run.
# Hair, clothes, their colours and the make-up are applied again on every run that includes those steps:
# a piece chosen by hand in the Creator is replaced unless the step is left out of STEPS.
#
# The calls are those of Epic's Python reference for MetaHumanCharacterEditorSubsystem, MetaHumanCharacter,
# MetaHumanCharacterPalette and MetaHumanInstance, and of the example scripts Epic ships in
# Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python/examples (read 2026-12-20). Grooms and
# parameters are not known from the cloud: they are found by the words in character_values.py.
# The script does not stop on something it cannot find or that the engine refuses. It reports what it
# chose, what there was to choose from, and every parameter it saw, so the words can be corrected and the
# step run again.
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


def ranked(names, want, avoid):
    # The names carrying a word of `want` and none of `avoid`, the earliest word first.
    scored = []
    for n in names:
        short = low(n).split('/')[-1].split('.')[0]
        if any(a in short for a in avoid):
            continue
        hits = [i for i, w in enumerate(want) if w in short]
        if hits:
            scored.append((hits[0], len(short), n))
    return [n for _, _, n in sorted(scored)]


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


def listed(folders):
    # The asset registry may not have read a plugin's optional folders: ask for them by path as well.
    out = []
    for d in folders:
        try:
            out += [str(p).split('.')[0] for p in eal.list_assets(d, True, False)]
        except Exception:
            pass
    return out


# Presets are the MetaHuman Characters that are not ours. Wardrobe items are grooms and garments alike.
PRESETS = sorted(set([p for p in assets_of('MetaHumanCharacter') if not p.startswith(CHAR_PATH + '/')] + listed(PRESET_DIRS)))
WARDROBE = sorted(set(assets_of('MetaHumanWardrobeItem') + [p for p in listed(WARDROBE_DIRS) if p.split('/')[-1].startswith('WI_')]))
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
        if str(eal.get_metadata_tag(asset, key) or '') != val:
            raise Exception('not kept')
    except Exception as e:
        if val is not None:
            rep['warnings'].append('the note %s could not be written on the asset (%s): a second run will not know this step was done. Do not run it twice' % (key, str(e)[:40]))
    return ''


def editing(ch, label):
    if sub is None:
        return False
    ok, got = call(label + ' open for editing', lambda: sub.try_add_object_to_edit(ch))
    if ok and got is False:
        rep['warnings'].append('%s: could not be opened for editing. Is it open in the Creator? Close that window and run again' % label)
    return ok and got is not False


def done_editing(ch, label):
    call(label + ' close', lambda: sub.remove_object_to_edit(ch))


# ---------- base: the person starts as a copy of a preset ----------
def character(name):
    # Returns the person's asset, or None when nothing may be done to them in this run.
    folder = '%s/%s' % (CHAR_PATH, name)
    path = '%s/MHC_%s' % (folder, name)
    have = eal.does_asset_exist(path)
    based = tag(unreal.load_asset(path), 'NocturneBase') if have else ''
    # The note does not always stay on the asset on the PC (it read back empty for Lucia on 2026-12-20, twice).
    # ASSUME_BASE = {'Lucia': 'Jelena'} before the script says by hand what a person is a copy of.
    if have and not based:
        based = globals().get('ASSUME_BASE', {}).get(name, '')
    wanted = next((p for p in (preset(n) for n in FACE[name]['base']) if p), None)
    if based:
        rep['found'].append(path)
        rep['based'][name] = based
        if wanted and wanted.split('/')[-1] != based:
            rep['warnings'].append('%s is a copy of %s; FACE now names %s first. To start again from %s, rename or delete MHC_%s by hand and run the base step'
                                   % (name, based, wanted.split('/')[-1], wanted.split('/')[-1], name))
        return unreal.load_asset(path)
    if have and not based:
        # A person already through Epic's service is never set aside and copied afresh because a note went
        # missing (it did, for Nico and Enzo, on 2026-12-20): the note is written again and the person kept.
        try:
            done = bool(unreal.load_asset(path).get_editor_property('has_high_resolution_textures'))
        except Exception:
            done = False
        if done:
            adopted = wanted.split('/')[-1] if wanted else FACE[name]['base'][0]
            tag(unreal.load_asset(path), 'NocturneBase', adopted)
            if SAVE:
                eal.save_asset(path, False)
            rep['found'].append(path)
            rep['based'][name] = adopted
            rep['warnings'].append('%s has textures but had lost its note of which preset it came from; taken to be %s and kept' % (name, adopted))
            return unreal.load_asset(path)
    if have and not based:
        # The note does not always stay on the asset on the PC. ASSUME_BASE = {'Lucia': 'Vivian'} before the
        # script says by hand what a person is a copy of (the PC session's own addition, 2026-12-21).
        based = globals().get('ASSUME_BASE', {}).get(name, '')
        if based:
            rep['found'].append(path)
            rep['based'][name] = based
            return unreal.load_asset(path)
    if 'base' not in STEPS:
        if have:
            rep['found'].append(path)
            return unreal.load_asset(path)
        rep['choose'].append('%s: there is no MHC_%s yet. Run the base step first' % (name, name))
        return None
    if wanted is None:
        rep['choose'].append('%s: none of the presets %s is installed. Put the name of a %s from available.presets first in FACE[%r][\'base\'] and run again. Nothing was done to %s'
                             % (name, FACE[name]['base'], FACE[name]['sex'], name, name))
        return None
    if not CREATE_ASSETS:
        return None
    if have:
        # The asset made on 2026-12-20 has the Creator's default face. It is kept, under another name.
        spare = path + '_Blank'
        moved = not eal.does_asset_exist(spare) and call(name + ' keep the old asset', lambda: eal.rename_asset(path, spare)) == (True, True)
        if not moved or eal.does_asset_exist(path):
            rep['choose'].append('%s: the old MHC_%s could not be set aside as MHC_%s_Blank (it may exist already, or a redirector was left). Move it by hand and run again. Nothing was done to %s'
                                 % (name, name, name, name))
            return None
    ok, a = call(name + ' copy of preset', lambda: eal.duplicate_asset(wanted, path))
    a = unreal.load_asset(path) if ok and eal.does_asset_exist(path) else None
    if a is None:
        rep['choose'].append('%s: the preset %s could not be copied to %s. Nothing else was done to %s' % (name, wanted, path, name))
        return None
    tag(a, 'NocturneBase', wanted.split('/')[-1])
    if SAVE:
        # The copy was saved by the engine before the note was written: save again, dirty or not.
        eal.save_asset(path, False)
    rep['made'].append(path)
    rep['based'][name] = wanted.split('/')[-1]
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
    # Only when STEPS names 'face': this call crashed the 5.9 editor on Jacob's PC (character_values.py).
    recipe = FACE[name]
    base = rep['based'].get(name)
    sig = json.dumps([base, recipe['blend'], recipe['vary'], recipe['seed']])
    if tag(ch, 'NocturneFace') == sig and not FORCE:
        rep['face'][name] = 'already applied'
        return
    # The face is always worked out from the base preset's own numbers, never from the person's current
    # face: varying a varied face again would drift, and an asset that is not a copy of a preset is not ours
    # to change.
    src = preset(base) if base else None
    start = coefficients(src, name + ' base preset') if src else None
    if start is None:
        rep['face'][name] = 'not changed: %s' % ('not a copy of a preset' if not base else 'the face model of its base preset %s could not be read' % base)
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
    # A rig belongs to the face it was made for: it goes before the face moves (the Creator does not let a
    # rigged face be changed).
    call(name + ' remove the old face rig', lambda: sub.remove_face_rig(ch))
    ok = call(name + ' set face model', lambda: sub.set_face_model_coefficients(ch, new))[0] and \
        call(name + ' commit face', lambda: sub.commit_face_state(ch))[0]
    if ok:
        tag(ch, 'NocturneFace', sig)
        rep['face'][name] = {'base': base, 'toward': used, 'share': round(share, 2), 'numbers': len(new),
                             'then': 'textures and the face rig must be asked for again (REQUEST_TEXTURES, then REQUEST_RIG)'}
    else:
        rep['face'][name] = 'not changed, but its face rig was removed: ask for the rig again before a build'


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
    byname = {}
    for c in cons:
        try:
            byname[str(c.get_editor_property('name'))] = c
        except Exception:
            pass
    names, put, chosen = sorted(byname), {}, {}
    # Height is the measurement called Height and no other ("Shoulder Height" is not it). Each other word
    # goes to one measurement: the shortest name that has it.
    tall = next((n for n in names if low(n) == 'height'), None)
    if tall and want.get('height'):
        chosen[tall] = ('cm', float(want['height']))
    for word, share in want.get('shape', {}).items():
        n = next(iter(sorted((n for n in names if word in low(n) and n not in chosen), key=len)), None)
        if n:
            chosen[n] = ('share', share)
    for n, (kind, v) in chosen.items():
        c = byname[n]
        try:
            lo, hi = float(c.get_editor_property('min_measurement')), float(c.get_editor_property('max_measurement'))
            if kind == 'share' and not hi > lo:
                continue
            target = lo + v * (hi - lo) if kind == 'share' else (min(max(v, lo), hi) if hi > lo else v)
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
                continue
        if True:
            # Epic's make-up example writes the struct straight onto the asset.
            try:
                ch.set_editor_property(key, struct)
                rep['applied'].extend(inner)
            except Exception as e:
                rep['missed'].append({'name': '%s.%s' % (name, key), 'error': str(e)[:80], 'lost': inner})


# ---------- skin: which of Epic's scanned skins gives the pores and lines ----------
def skin_numbers(asset):
    sk = asset.get_editor_property('skin_settings').get_editor_property('skin')
    return {k: value(sk.get_editor_property(k)) for k in ('face_texture_index', 'body_texture_index', 'roughness', 'u', 'v')}


def skin(name, ch):
    # There is no age control. The step reports every preset's numbers, so a choice can be made by eye
    # against the sheet of presets, and gives the person the numbers SKIN asks for.
    table = rep.setdefault('skin_of_presets', {})
    for ppath in PRESETS:
        pname = ppath.split('/')[-1]
        if pname not in table:
            ok, got = call('skin of ' + pname, lambda: skin_numbers(unreal.load_asset(ppath)))
            if ok:
                table[pname] = got
    out = rep.setdefault('skin', {}).setdefault(name, {})
    ok, before = call(name + ' skin', lambda: skin_numbers(ch))
    if not ok:
        return
    out['was'] = before
    want = dict((k, v) for k, v in SKIN.get(name, {}).items() if k != 'like' and v is not None)
    like = SKIN.get(name, {}).get('like')
    if like and 'face_texture_index' not in want:
        if like in table:
            want['face_texture_index'] = table[like]['face_texture_index']
            out['like'] = like
        else:
            rep['warnings'].append('%s: the preset %s, whose skin was to be borrowed, is not installed; skin left as it was' % (name, like))
    want = dict((k, v) for k, v in want.items() if before.get(k) != v)
    if not want:
        out['set'] = 'nothing to change'
        return

    def apply():
        st = ch.get_editor_property('skin_settings')
        sk = st.get_editor_property('skin')
        for k, v in want.items():
            sk.set_editor_property(k, v)
        st.set_editor_property('skin', sk)
        sub.commit_skin_settings(ch, st)
    if call(name + ' commit skin', apply)[0]:
        out['set'] = want
        out['then'] = 'REQUEST_TEXTURES again for %s, then BUILD: the downloaded textures were for the old skin' % name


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


WORN = {}      # name -> slot -> the key of what this run put on, for the colours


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
    def select():
        try:
            inst.set_single_slot_selection(unreal.Name(slot), key)
        except Exception:
            # Epic's examples add the selection this way.
            if not inst.try_add_slot_selection(unreal.MetaHumanPipelineSlotSelection(slot_name=slot, selected_item=key)):
                raise Exception('the selection was refused')
    if call('%s wear %s' % (name, item_path.split('/')[-1]), select)[0]:
        into.setdefault('worn', {})[slot] = item_path.split('/')[-1]
        WORN.setdefault(name, {})[slot] = key
        return True
    return False


def slot_for(slots, words, taken=()):
    # The slot whose name has the earliest of the words. The order the engine lists its slots in does not matter.
    for w in words:
        s = next((s for s in slots if w in low(s) and s not in taken), None)
        if s:
            return s
    return None


def hair(name, ch):
    w = wardrobe(name, ch)
    out = rep['hair'].setdefault(name, {})
    if w is None:
        return
    coll, inst, slots = w
    for s in slots:
        if fits(s, CLEAR_SLOTS):
            # Nobody has a beard or a moustache (D33). An unset key clears the slot.
            if call('%s clear %s' % (name, s), lambda: inst.set_single_slot_selection(unreal.Name(s), unreal.MetaHumanPaletteItemKey()))[0]:
                out.setdefault('cleared', []).append(s)
    if not out.get('cleared'):
        rep['warnings'].append('%s: no beard or moustache slot was cleared (slots: %s). Check by eye that the face is bare (D33)' % (name, slots))
    slot = next((s for s in slots if fits(s, HAIR_SLOT) and not fits(s, NOT_HEAD_HAIR)), None)
    grooms = [p for p in WARDROBE if any(d in p for d in HAIR_DIRS)]
    if not grooms:
        grooms = [p for p in WARDROBE if fits(p, ('hair', 'groom')) and not fits(p.split('/')[-1], NOT_HEAD_HAIR + CLEAR_SLOTS + ('goatee', 'stubble'))]
        if grooms:
            rep['warnings'].append('%s: no item is in a folder named %s, so head hair was told from beards by words alone. Check the pick by eye' % (name, HAIR_DIRS))
    rep['available']['hair'] = [p.split('/')[-1] for p in grooms]
    picks = ranked(grooms, HAIR[name]['want'], HAIR[name]['avoid'])
    if slot is None or not any(wear(name, coll, inst, slot, p, out) for p in picks):
        out['kept'] = 'the preset\'s own hair (%s)' % ('no hair slot among %s' % slots if slot is None else 'no groom fits or was accepted; see available.hair')


def clothes(name, ch):
    w = wardrobe(name, ch)
    out = rep['clothes'].setdefault(name, {})
    if w is None:
        return
    coll, inst, slots = w
    if name in TAILORED:
        # Built bare: the tailor cuts this person's clothes from the body, and a build removes the skin under
        # a garment. Every slot that is not hair is emptied.
        for s in [s for s in slots if not fits(s, HAIRISH_SLOTS)]:
            if call('%s empty %s' % (name, s), lambda: inst.set_single_slot_selection(unreal.Name(s), unreal.MetaHumanPaletteItemKey()))[0]:
                out.setdefault('emptied', []).append(s)
        out['bare'] = 'no garment, for tailor_characters.py (TAILORED). BUILD again for it to take effect'
        if not out.get('emptied'):
            rep['warnings'].append('%s: no outfit slot could be emptied (slots: %s); the build will keep the garment and the skin under it will be missing' % (name, slots))
        return
    garments = [p for p in WARDROBE if not fits(p, ('hair', 'groom', 'brow', 'lash', 'beard', 'stache', 'fuzz'))]
    rep['available']['garments'] = [p.split('/')[-1] for p in garments]
    taken = set()
    for row in CLOTHES[name]:
        slot = slot_for([s for s in slots if not fits(s, HAIRISH_SLOTS)], row['slot'], taken)
        if slot is None:
            out.setdefault('no_slot', []).append('/'.join(row['want'][:3]))
            continue
        taken.add(slot)
        # The next best is tried when the engine refuses one (a piece made for another slot, say).
        if not any(wear(name, coll, inst, slot, p, out) for p in ranked(garments, row['want'], row['avoid'])):
            out.setdefault('kept', []).append('%s: what the preset wears' % slot)


def kind_of(p):
    # A getter for the wrong kind returns None, or raises: either way it is not that kind.
    for kind in ('color', 'float', 'bool'):
        try:
            if getattr(p, 'get_' + kind)() is not None:
                return kind
        except Exception:
            pass
    return 'other'


def worn_keys(name, coll):
    # (key, slot, shown name) of what the person may be wearing: what this run put on, then every item of the
    # wardrobe that the person's collection holds. An item that is held but not worn has no parameters.
    out, had = [], set()
    for slot, key in WORN.get(name, {}).items():
        out.append(key)
    for p in WARDROBE:
        try:
            item = unreal.load_asset(p)
            out.extend(list(coll.get_item_keys_for_wardrobe_item(item)) if item is not None else [])
        except Exception:
            pass
    rows = []
    for key in out:
        try:
            slot, shown = str(coll.get_item_slot_name(key)), str(coll.get_item_display_name(key))
        except Exception:
            continue
        if (slot, shown) not in had:
            had.add((slot, shown))
            rows.append((key, slot, shown))
    return rows


def colour(name, ch, everything=False):
    # Colours everything worn, whoever chose it, and returns how many values it set. Parameters exist only
    # after a preview assembly. Each item is asked for by a path made from its own key, as Epic's examples
    # do: on Jacob's PC the instance's own list of paths came back empty for all three (2026-12-20). That
    # list is still read, for anything the wardrobe folders do not hold.
    w = wardrobe(name, ch)
    if w is None:
        return 0
    coll, inst, slots = w
    call(name + ' assemble for preview', lambda: sub.assemble_for_preview(ch))
    todo, had = [], set()
    for key, slot, shown in worn_keys(name, coll):
        try:
            todo.append((unreal.MetaHumanPaletteItemPath(item_key=key), slot, shown))
            had.add((slot, shown))
        except Exception as e:
            rep['missed'].append({'name': '%s path of %s' % (name, shown), 'error': str(e)[:80]})
    ok, paths = call(name + ' parameters', lambda: list(inst.get_instance_parameter_item_paths()))
    for path in (paths or []):
        try:
            key = path.get_editor_property('item')
            slot, shown = str(coll.get_item_slot_name(key)), str(coll.get_item_display_name(key))
        except Exception:
            continue
        if (slot, shown) not in had:
            had.add((slot, shown))
            todo.append((path, slot, shown))
    seen = rep['parameters'].setdefault(name, {})
    count = 0
    for path, slot, shown in todo:
        hairish = fits(slot, HAIRISH_SLOTS)
        if not slot or slot == 'None':
            continue
        if not everything and ((hairish and 'hair' not in STEPS) or (not hairish and 'clothes' not in STEPS)):
            continue
        rules = HAIR[name]['set'] if hairish else CLOTH_SET[name]
        ok, params = call('%s parameters of %s' % (name, shown or slot), lambda: list(inst.get_instance_parameters(path)))
        for p in (params or []):
            try:
                pname = str(p.get_editor_property('name'))
            except Exception:
                continue
            row = {'kind': kind_of(p)}
            try:
                for words, val in rules:
                    # The slot's name counts too: a trouser slot's plain "Color" is the trousers'.
                    if not fits((slot + ' ' + pname) if not hairish else pname, words):
                        continue
                    if row['kind'] == 'color' and isinstance(val, str):
                        row['set'] = val if p.set_color(hexcol(val)) else 'refused'
                    elif row['kind'] == 'float' and isinstance(val, (int, float)) and not isinstance(val, bool):
                        row['set'] = val if p.set_float(float(val)) else 'refused'
                    elif row['kind'] == 'bool' and isinstance(val, bool):
                        row['set'] = val if p.set_bool(val) else 'refused'
                    else:
                        continue                    # the words fit but the kind does not: try the next row
                    count += 1 if row['set'] != 'refused' else 0
                    break
            except Exception as e:
                row['error'] = str(e)[:80]
            seen.setdefault('%s: %s' % (slot, shown), {})[pname] = row
    rep.setdefault('coloured', {})[name] = count
    if not count:
        rep['warnings'].append('%s: no hair or cloth colour was set: the Creator offered no parameters (on the PC it never has, before or after a build). '
                               'Run recolour_built.py after the build: it sets the colours on the built figure\'s own materials' % name)
    return count


# ---------- the three slow steps ----------
def cloud_and_build(name, who, ch):
    if REQUEST_TEXTURES:
        def textures():
            p = unreal.MetaHumanCharacterTextureRequestParams()
            p.set_editor_property('blocking', True)             # Epic's example: required for running in batch
            p.set_editor_property('report_progress', False)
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
            p.set_editor_property('report_progress', False)
            sub.request_auto_rigging(ch, p)
        if call(name + ' rig', rig)[0]:
            rep['cloud'].append(name + ': rig (%s)' % who['rig'])
    if BUILD:
        try:
            textured = bool(ch.get_editor_property('has_high_resolution_textures'))
        except Exception:
            textured = None
        ready = call(name + ' ready to build', lambda: sub.can_build_meta_human(ch, True))
        # The colours belong in the built figure, so they are set again just before it is made: the first
        # runs on the PC found no parameters to set on a person without textures.
        before = colour(name, ch, everything=True)
        if SAVE:
            eal.save_asset('%s/%s/MHC_%s' % (CHAR_PATH, name, name), False)
        if textured is False or (ready[0] and ready[1] is False):
            rep['built'][name] = 'not built: %s' % ('it has no texture sources yet (REQUEST_TEXTURES, which needs Jacob\'s yes to the download)' if textured is False
                                                    else 'the Creator says it is not ready (textures and rig first; the reason is in the Output Log)')
            return

        def build():
            p = unreal.MetaHumanCharacterEditorBuildParameters()
            p.set_editor_property('absolute_build_path', BUILT_PATH)        # a content path, as in Epic's example
            p.set_editor_property('common_folder_path', BUILT_PATH + '/Common')
            p.set_editor_property('name_override', name)
            p.set_editor_property('pipeline_type', unreal.MetaHumanDefaultPipelineType.OPTIMIZED)
            p.set_editor_property('pipeline_quality', getattr(unreal.MetaHumanQualityLevel, who['quality']))
            sub.build_meta_human(ch, p)
        if call(name + ' build', build)[0]:
            # The build must outlive the restart that follows it.
            call(name + ' save the build', lambda: eal.save_directory(BUILT_PATH, False, True))
            made = [p for p in assets_of('Blueprint') if p.startswith(BUILT_PATH + '/') and ('/%s/' % name in p or p.endswith('_' + name)) and '/Common/' not in p]
            rep['built'][name] = made or 'built, but no Blueprint was found under %s: look for it and name it in place_characters.py' % BUILT_PATH
            if not before and colour(name, ch, everything=True):
                # Only now did the Creator offer colours: they are on the person but not in the figure just built.
                rep['warnings'].append('%s: the colours could be set only after the build. Run BUILD for %s once more so the built figure has them' % (name, name))


rep['switches'] = {'STEPS': list(STEPS), 'FORCE': FORCE, 'CREATE_ASSETS': CREATE_ASSETS, 'REQUEST_TEXTURES': REQUEST_TEXTURES,
                   'REQUEST_RIG': REQUEST_RIG, 'BUILD': BUILD, 'ONLY': ONLY, 'SAVE': SAVE}
SLOW = [n for n, on in (('REQUEST_TEXTURES', REQUEST_TEXTURES), ('REQUEST_RIG', REQUEST_RIG), ('BUILD', BUILD)) if on]
if len(SLOW) > 1:
    rep['warnings'].append('more than one slow step in one run: the texture request may not have finished when the next step starts. One step per run is safer.')
PEOPLE = [ONLY] if ONLY else list(BUILD_PEOPLE)
if ONLY and ONLY not in CHARACTERS:
    rep['warnings'].append('ONLY=%r is nobody. The people are %s' % (ONLY, sorted(CHARACTERS)))
    PEOPLE = []
if SLOW and not ONLY:
    rep['warnings'].append('%s wants ONLY=<name>: one person per run. Nothing was done' % ', '.join(SLOW))
    PEOPLE = []


def person(name):
    who = CHARACTERS[name]
    ch = character(name)
    if ch is None or sub is None:
        return
    path = '%s/%s/MHC_%s' % (CHAR_PATH, name, name)
    if SLOW and name not in rep['based']:
        rep['warnings'].append('%s is not a copy of a preset (the base step has not run): no textures, rig or build were asked for' % name)
        return
    # The Creator's subsystem wants a character registered for editing before it is changed or built.
    if not editing(ch, name):
        return
    try:
        if 'face' in STEPS:
            face(name, ch)
        if 'body' in STEPS:
            body(name, ch)
        if 'skin' in STEPS:
            skin(name, ch)
        if 'makeup' in STEPS:
            settings(name, ch, who.get('scripted', {}))
        if 'hair' in STEPS:
            hair(name, ch)
        if 'clothes' in STEPS:
            clothes(name, ch)
            if name in TAILORED and 'hair' not in STEPS:
                # On the PC a person rebuilt bare came out bald until the hair step ran again: it always
                # goes with the bare clothes step.
                hair(name, ch)
        if 'hair' in STEPS or 'clothes' in STEPS or 'colour' in STEPS:
            colour(name, ch, everything='colour' in STEPS)
        if SAVE:
            # Dirty or not: a change of hair did not mark the asset on the PC, and was lost at the restart.
            eal.save_asset(path, False)
        if SLOW:
            cloud_and_build(name, who, ch)
            if SAVE:
                eal.save_asset(path, False)
    finally:
        done_editing(ch, name)
        if SAVE:
            call(name + ' save', lambda: eal.save_asset(path, False))
    try:
        rep.setdefault('state', {})[name] = {'textures': bool(ch.get_editor_property('has_high_resolution_textures'))}
    except Exception:
        pass


try:
    for name in PEOPLE:
        try:
            person(name)
        except Exception as e:
            rep['warnings'].append('%s: stopped at an error nothing expected, and the rest of this person was skipped: %s' % (name, str(e)[:160]))
finally:
    # The editor may keep Python's globals between runs: a switch turned on once must not stay on, and a
    # STEPS left behind must not empty or fill the next run.
    for k in ('REQUEST_TEXTURES', 'REQUEST_RIG', 'BUILD', 'FORCE', 'ONLY', 'STEPS'):
        globals().pop(k, None)

json.dumps(rep)
