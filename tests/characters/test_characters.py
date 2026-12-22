"""Dry-run checks for the people: the look and wardrobe table, and the five editor scripts.
Run: python3 tests/characters/test_characters.py   (no Unreal needed)

The table is checked against the case (ages, who wears which cufflinks, where red may appear). The
scripts are run against a stand-in for the `unreal` module. None of this can tell whether MetaHuman
Creator accepts the calls, what its properties are really called, or how anybody looks."""
import colorsys
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'rooms'))
import fake_unreal as fu                      # noqa: E402

T = os.path.join(ROOT, 'tools', 'unreal') + os.sep
VALUES, KIT = T + 'character_values.py', T + 'villa_kit.py'


def read(*parts):
    return open(os.path.join(ROOT, *parts), encoding='utf-8').read()


def values(**switches):
    g = dict(switches)
    exec(compile(read('tools', 'unreal', 'character_values.py'), 'character_values', 'exec'), g)
    return g


V = values()
PEOPLE = V['CHARACTERS']


def hsv(h):
    h = h.lstrip('#')
    return colorsys.rgb_to_hsv(*(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)))


def is_red(h):
    hue, sat, val = hsv(h)
    return (hue < 0.045 or hue > 0.94) and sat > 0.5 and val > 0.3


def colours(x):
    if isinstance(x, str):
        return [x] if re.fullmatch(r'#[0-9A-Fa-f]{6}', x) else []
    if isinstance(x, dict):
        return [c for v in x.values() for c in colours(v)]
    if isinstance(x, (list, tuple)):
        return [c for v in x for c in colours(v)]
    return []


# ---------------------------------------------------------------------------------------------------
def test_the_four_people_are_the_ages_the_case_gives():
    case = read('docs', 'CASE.md')
    for name, pattern in (('Arturo', r'### Arturo Vale \(the victim\), (\d+)'), ('Lucia', r'### Lucia Vale, (\d+)'),
                          ('Nico', r'### Nico Serra, (\d+)'), ('Enzo', r'### Enzo Rinaldi, (\d+)')):
        assert PEOPLE[name]['age'] == int(re.search(pattern, case).group(1)), name
    assert set(PEOPLE) == {'Lucia', 'Nico', 'Enzo', 'Arturo'}


def test_the_three_men_wear_one_white_jacket():
    tops = [next(p for p in PEOPLE[n]['wardrobe'] if p['slot'] == 'top') for n in ('Nico', 'Enzo', 'Arturo')]
    assert len({(t['color'], t['uid'], t['rough']) for t in tops}) == 1, 'from a distance the men must look alike (CASE.md)'
    hue, sat, val = hsv(tops[0]['color'])
    assert sat < 0.12 and val > 0.9, 'the dinner jackets are white'
    assert 'one size up' in PEOPLE['Nico']['wardrobe'][0]['fit'], 'Nico\'s jacket is a little too big (STYLE.md)'
    assert abs(PEOPLE['Nico']['height_cm'] - PEOPLE['Enzo']['height_cm']) <= 8


def test_red_is_on_lucias_lips_and_nowhere_else():
    lips = PEOPLE['Lucia']['scripted']['makeup_settings']['lips']['color']
    assert lips == V['ROSSO_CAPRI'] and is_red(lips)
    for name, who in PEOPLE.items():
        reds = [c for c in colours(who) if is_red(c)]
        assert reds == ([lips] if name == 'Lucia' else []), '%s: %s' % (name, reds)
    assert not [c for c in colours(V['MATERIALS']) if is_red(c)]
    assert not [c for c in colours(V['MEN_WARDROBE']) if is_red(c)]
    # the scarf's red is the study set's own; it is listed in the values so that this check can see it
    tint = re.search(r"tint_mi\('MI_Silk_Red', \(([0-9.]+), ([0-9.]+), ([0-9.]+)\)", read('tools', 'unreal', 'build_study.py'))
    srgb = lambda c: round(255 * (1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c))
    assert '#%02X%02X%02X' % tuple(srgb(float(g)) for g in tint.groups()) == V['SCARF_RED'] and is_red(V['SCARF_RED'])


def test_the_gown_is_blue_and_darker_than_the_sofa_she_sits_on():
    gown = next(p for p in PEOPLE['Lucia']['wardrobe'] if p['slot'] == 'dress')
    hue, sat, val = hsv(gown['color'])
    assert 0.58 < hue < 0.70 and sat > 0.5, 'midnight blue'
    sofa = re.search(r"'MI_Velvet_Ultramarine':\s*\('(#[0-9A-Fa-f]{6})', ([0-9.]+)", read('tools', 'unreal', 'create_materials.py'))
    assert val < hsv(sofa.group(1))[2] - 0.08, 'she must separate from the ultramarine velvet'
    assert gown['rough'] < float(sofa.group(2)) - 0.4, 'silk shines, velvet does not'


def test_cufflinks_and_earrings_are_the_case_s():
    by = {}
    for row in V['JEWELLERY']:
        by.setdefault(row['person'], []).append(row)
    assert set(by) == {'Lucia', 'Nico', 'Enzo'}, 'no pinned cufflink or stud on Arturo or anyone else (CLOSEUPS.md)'
    # Lucia: a pearl on each ear, on the face mesh (her tell is touching one)
    assert sorted(p['name'] for p in by['Lucia']) == ['Earring_L', 'Earring_R']
    assert all(p['mesh'] == 'Face' and p['material'] == 'MI_Pearl' and p['recipe'] is V['PEARL_CLIP'] for p in by['Lucia'])
    assert by['Lucia'][0]['bones'][0] != by['Lucia'][1]['bones'][0]
    # Nico: the pair is complete, both wrists, stoppers (C15), in the same gold build_study.py gives C06
    assert sorted(p['name'] for p in by['Nico']) == ['Cufflink_L', 'Cufflink_R']
    assert all(p['recipe'] is V['STOPPER'] and p['material'] == 'MI_Gold' for p in by['Nico'])
    study = read('tools', 'unreal', 'build_study.py')
    assert "GOLD = tint_mi('MI_Gold', (1.0, 0.72, 0.28), 0.25, metal=1.0)" in study and '(link, GOLD)' in study
    assert V['MATERIALS']['MI_Gold'] == ('#FFDD90', 0.25, 1.0), 'the same gold, if dress_characters.py has to make it'
    # Enzo: plain black onyx, both wrists, no gold and not a stopper (C03)
    assert sorted(p['name'] for p in by['Enzo']) == ['Cufflink_L', 'Cufflink_R']
    assert all(p['recipe'] is V['ONYX_LINK'] and p['material'] == 'MI_Onyx' for p in by['Enzo'])
    tint, rough, metal = V['MATERIALS']['MI_Onyx']
    assert metal == 0.0 and hsv(tint)[2] < 0.1
    assert len(V['ONYX_LINK']) == 1 and len(V['STOPPER']) == 3, 'the two kinds must not be mistaken for each other'
    for who in ('Nico', 'Enzo'):
        # a cuff is on the forearm: the hand bone is only the last fallback, and each side has its own row
        assert {p['bones'][0][-2:] for p in by[who]} == {'_l', '_r'}
        assert all(p['mesh'] == 'Body' and 'lowerarm' in p['bones'][0] and p['bones'][-1].startswith('hand_') for p in by[who])
    for row in V['JEWELLERY']:
        assert all(max(size) <= 1.6 for shape, size, up in row['recipe']), row['name']
        assert len(row['offset']) == 3 and len(row['rot']) == 3


def test_looks_fit_the_people():
    assert PEOPLE['Enzo']['hair']['grey'] == 1.0, 'silver hair (STYLE.md)'
    assert hsv(PEOPLE['Enzo']['hair']['color'])[1] < 0.1
    assert PEOPLE['Lucia']['hair']['grey'] == 0.0 and 'ears bare' in PEOPLE['Lucia']['hair']['note']
    cam = {}
    exec(compile(read('tools', 'unreal', 'camera_values.py'), 'camera_values', 'exec'), cam)
    for name in ('Lucia', 'Nico', 'Enzo'):
        seated = cam['PLACES'][name]['seated'] if isinstance(cam['PLACES'], dict) else None
        assert PEOPLE[name]['posture'] == ('seated' if seated else 'standing'), name
    assert all(who['facial_hair'] is None for who in PEOPLE.values())
    assert PEOPLE['Arturo']['rig'] == 'JOINTS_ONLY' and PEOPLE['Arturo']['quality'] == 'MEDIUM', 'the body needs no face rig'
    for name in ('Lucia', 'Nico', 'Enzo'):
        assert PEOPLE[name]['rig'] == 'JOINTS_AND_BLEND_SHAPES' and PEOPLE[name]['quality'] == 'HIGH'


def test_everything_worn_is_free_and_is_in_the_document():
    doc = read('docs', 'CHARACTERS.md')
    for key, uid in V['LISTINGS'].items():
        assert re.fullmatch(r'[0-9a-f-]{36}', uid), key
        assert uid in doc, 'docs/CHARACTERS.md does not list %s' % key
    for name, who in PEOPLE.items():
        for piece in who['wardrobe']:
            assert piece['source'] in ('builtin', 'fab_free', 'city_sample', 'made'), piece
            assert piece['uid'] in V['LISTINGS'].values(), piece
        assert ('### %s' % name) in doc
    for token in (V['ROSSO_CAPRI'], V['WHITE_JACKET'], V['MIDNIGHT_BLUE']):
        assert token in doc


# ---------- the scripts, against the stand-in ----------
# The stand-in below has the shape of Epic's Python reference for 5.9 (MetaHumanCharacterEditorSubsystem,
# MetaHumanCharacter, MetaHumanCharacterPalette, MetaHumanInstance, MetaHumanCharacterInstanceParameter):
# the same method names, arguments and read-only properties. It cannot show that the engine behaves so.
class Rec(object):
    """A settings object that knows a fixed set of properties, like an Unreal struct."""

    def __init__(self, **fields):
        self.__dict__['fields'] = dict(fields)
        self.__dict__['sets'] = []
        self.__dict__['locked'] = set()

    def __dir__(self):
        return list(self.fields)

    def __getattr__(self, k):
        try:
            return self.__dict__['fields'][k]
        except KeyError:
            raise AttributeError(k)

    def get_editor_property(self, k):
        if k not in self.fields:
            raise Exception('no property ' + k)
        return self.fields[k]

    def set_editor_property(self, k, v):
        if k not in self.fields:
            raise Exception('no property ' + k)
        if k in self.locked:
            raise Exception(k + ' is read-only')
        self.fields[k] = v
        self.sets.append(k)


class Param(object):
    def __init__(self, name, value):
        self.name, self.value, self.was = name, value, value

    def get_editor_property(self, k):
        return {'name': self.name}[k]

    def get_color(self):
        return self.value if isinstance(self.value, (str, fu.Simple)) else None

    def get_float(self):
        return self.value if isinstance(self.value, float) else None

    def get_bool(self):
        return self.value if isinstance(self.value, bool) else None

    def _set(self, v):
        self.value = v
        return True

    set_color = set_float = set_bool = _set


class Key(object):
    def __init__(self, item=None):
        self.item = item


class Path(object):
    def __init__(self, key=None, item_key=None):
        self.key = item_key if item_key is not None else key

    def get_editor_property(self, k):
        return {'item': self.key}[k]


# What Jacob's PC has (project files characters-pc.zip, 2026-12-20): these slots are the ones Epic's examples
# and its hair folders name, the one garment is the Creator's default, and "PrimaryColorShirt" and "Melanin"
# are the two parameter names Epic's examples use. The groom styles and the other parameters are invented.
SLOTS = ['Beards', 'Eyebrows', 'Eyelashes', 'Hair', 'Mustaches', 'Outfits', 'Peachfuzz']
GROOMS = ['Hair/WI_Hair_S_Updo', 'Hair/WI_Hair_M_SweptBack', 'Hair/WI_Hair_S_WavyTop', 'Hair/WI_Hair_L_StraightBangs', 'Hair/WI_Hair_S_Buzz',
          'Eyebrows/WI_Eyebrows_M_Thick', 'Beards/WI_Goatee_L_Wavy', 'Beards/WI_Beards_Full', 'Mustaches/WI_Mustaches_Handlebar']
GARMENTS = ['WI_DefaultGarment']
ITEM_PARAMS = {'Hair': [('Melanin', 0.5), ('Redness', 0.5), ('Whiteness', 0.3), ('Roughness', 0.5), ('DyeColor', '#123456'), ('UseDye', True)],
               'Eyebrows': [('Melanin', 0.5)], 'Beards': [('Melanin', 0.5)], 'Mustaches': [('Melanin', 0.5)],
               'Outfits': [('PrimaryColorShirt', '#444444'), ('SecondaryColorShirt', '#C02020'), ('ShowLogo', True), ('Roughness', 0.8),
                           ('PrimaryColorPants', '#224488'), ('PrimaryColorShoes', '#663311'), ('SoleColor', '#FFFFFF')]}
GROOM_ROOT = '/MetaHumanCharacter/Optional/Grooms/Bindings/'
CLOTHING_ROOT = '/MetaHumanCharacter/Optional/Clothing/'
PRESET_ROOT = '/MetaHumanCharacter/Optional/Presets/'
PC_PRESETS = ('Ada Aera Aoi Asha Bo Bruce Cameron Celeste Dominic Etta Grace Isaiah Jelena Jorge Kelvin Lani Lorenzo Mateo Mikel '
              'Omari Orlando Sook-ja Sunita Trey Tuya Victor Vivian Walter Zuri').split()
PRESET_WEARS = ('Hair/WI_Hair_L_StraightBangs', 'Beards/WI_Beards_Full', 'Mustaches/WI_Mustaches_Handlebar', 'WI_DefaultGarment')


def item_path(short):
    return (CLOTHING_ROOT if short.startswith('WI_Default') else GROOM_ROOT) + short


def slot_of(item):
    return 'Outfits' if '/Clothing/' in item else item.split('/')[-2]


class Coll(object):
    def __init__(self, wearing, slots=None):
        self.keys = {}                       # item path -> Key
        self.slots = list(slots or SLOTS)
        self.inst = Inst(self)
        for item in wearing:
            self.inst.sel[slot_of(item)] = self._key(item)

    def _key(self, item):
        if item not in self.keys:
            k = Key(item)
            k.params = [Param(n, v) for n, v in ITEM_PARAMS.get(slot_of(item), [])]
            self.keys[item] = k
        return self.keys[item]

    def get_editor_property(self, k):
        return {'default_instance': self.inst}[k]

    def get_slot_names(self):
        return list(self.slots)

    def get_item_keys_for_wardrobe_item(self, item):
        return [self.keys[item.path]] if item.path in self.keys else []

    def try_add_item_from_wardrobe_item(self, slot, item):
        if slot_of(item.path) != str(slot):
            return None
        return self._key(item.path)

    def get_item_slot_name(self, key):
        return slot_of(key.item) if key.item else 'None'

    def get_item_display_name(self, key):
        return key.item.split('/')[-1] if key.item else ''


class Inst(object):
    def __init__(self, coll):
        self.coll, self.sel, self.assembled, self.lists_paths, self.bare = coll, {}, False, False, False

    def set_single_slot_selection(self, slot, key):
        if key.item is None:
            self.sel.pop(str(slot), None)
        else:
            self.sel[str(slot)] = key

    def get_instance_parameter_item_paths(self):
        # On Jacob's PC this list came back empty for all three (2026-12-20), so the stand-in's is empty
        # too unless a test says otherwise; the empty path is the collection itself.
        return [Path(Key())] + [Path(k) for k in self.sel.values()] if self.assembled and self.lists_paths else []

    def get_instance_parameters(self, path):
        # parameters exist only after a preview assembly, and only for what is worn
        if not self.assembled or path.key not in self.sel.values() or self.bare:
            return []
        return list(getattr(path.key, 'params', []))

    def worn(self):
        return {slot: k.item.split('/')[-1] for slot, k in self.sel.items()}

    def params(self, slot):
        return {p.name: p.value for p in self.sel[slot].params}


def creator(world, presets=PC_PRESETS, with_concealer=True, old_assets=(), ready=True, registry_sees_plugin=True, slots=None):
    """The stand-in `unreal`, with a MetaHuman Creator that records what is asked of it."""
    u = fu.make(world)
    made, calls, tags = {}, [], {}

    def new_char(seed, wearing=()):
        f = {'apply_foundation': False, 'intensity': 0.0, 'roughness': 0.0}
        if with_concealer:
            f['concealer'] = 0.0
        ch = Rec(makeup_settings=Rec(
            foundation=Rec(**f),
            eyes=Rec(type=None, primary_color=None, secondary_color=None, roughness=0.0, opacity=0.0, metalness=0.0),
            blush=Rec(type=None, color=None, intensity=0.0, roughness=0.0),
            lips=Rec(type=None, color=None, roughness=0.0, opacity=0.0, metalness=0.0)),
            internal_collection=Coll([item_path(w) for w in wearing], slots), fixed_body_type=False, has_high_resolution_textures=False)
        ch.locked.update(('internal_collection', 'fixed_body_type', 'has_high_resolution_textures'))
        r = __import__('random').Random(seed)
        ch.__dict__.update(coeffs=[r.uniform(-1, 1) for _ in range(40)], rigged=False, textures=False, editing=False,
                           body=[Rec(name=n, min_measurement=lo, max_measurement=hi, target_measurement=(lo + hi) / 2, is_active=False)
                                 for n, lo, hi in (('Height', 150.0, 200.0), ('Shoulder Height', 120.0, 170.0), ('Bust', 70.0, 130.0), ('Chest', 70.0, 130.0),
                                                   ('Waist', 55.0, 120.0), ('Front Waist Length', 30.0, 50.0), ('Hips', 75.0, 130.0), ('Shoulder Width', 34.0, 56.0))])
        for c in ch.body:
            c.locked.update(('name', 'min_measurement', 'max_measurement'))
        return ch

    for i, n in enumerate(presets):
        made[PRESET_ROOT + n] = new_char(100 + i, PRESET_WEARS)
    for n in old_assets:
        made['/Game/Nocturne/Characters/%s/MHC_%s' % (n, n)] = new_char(7)
        made['/Game/Nocturne/Characters/%s/MHC_%s' % (n, n)].rigged = True
    items = [item_path(n) for n in GROOMS + GARMENTS]

    def data(path, cls):
        d = fu.MagicMock()
        d.package_name, d.asset_class_path.asset_name = path, cls
        return d

    def registry():
        plugin = [data(p, 'MetaHumanCharacter') for p in made if p.startswith(PRESET_ROOT)] + [data(p, 'MetaHumanWardrobeItem') for p in items]
        return ([data(p, 'MetaHumanCharacter') for p in made if not p.startswith(PRESET_ROOT)] + (plugin if registry_sees_plugin else []) +
                [data(p, 'Blueprint') for p in sorted(world.created) if '/Built/' in p] +
                [data(p, 'AnimSequence') for p in sorted(world.created) if '/Animation/' in p and '/MetaHumanCharacter/' in p])

    reg = u.AssetRegistryHelpers.get_asset_registry.return_value
    reg.get_all_assets = registry
    reg.get_assets_by_path = lambda path, recursive: [d for d in registry() if d.package_name.startswith(str(path) + '/')]

    tools = u.AssetToolsHelpers.get_asset_tools.return_value

    def create_asset(name, folder, cls, factory):
        path = folder.rstrip('/') + '/' + name
        assert path not in made, 'created twice: ' + path
        made[path] = new_char(1)
        return made[path]

    tools.create_asset = create_asset
    plain_load = u.load_asset

    def load_asset(p):
        if p in made:
            return made[p]
        if p in items:
            return fu.FakeMesh(p)
        return plain_load(p)

    u.load_asset = load_asset
    eal = u.EditorAssetLibrary
    plain_exists = eal.does_asset_exist
    eal.does_asset_exist = staticmethod(lambda p: p in made or plain_exists(p))

    def rename(a, b):
        made[b] = made.pop(a)
        return True

    def duplicate(src, dst):
        import copy
        made[dst] = copy.deepcopy(made[src])
        return made[dst]

    eal.rename_asset, eal.duplicate_asset = staticmethod(rename), staticmethod(duplicate)
    eal.list_assets = staticmethod(lambda d, recursive=True, include_folder=False:
                                   ['%s.%s' % (q, q.split('/')[-1]) for q in list(made) + items if q.startswith(d + '/')])
    eal.save_directory = staticmethod(lambda d, only_dirty=False, recursive=True: calls.append('saved ' + d))
    eal.set_metadata_tag = staticmethod(lambda a, k, v: tags.__setitem__((id(a), k), v))
    eal.get_metadata_tag = staticmethod(lambda a, k: tags.get((id(a), k), ''))

    class Sub(object):
        def try_add_object_to_edit(self, ch):
            ch.editing = True
            return True

        def remove_object_to_edit(self, ch):
            ch.editing = False

        def get_face_model_coefficients(self, ch):
            assert ch.editing, 'a character must be registered for editing first'
            return list(ch.coeffs)

        def set_face_model_coefficients(self, ch, c):
            assert ch.editing and len(c) == len(ch.coeffs)
            ch.coeffs = list(c)

        def commit_face_state(self, ch):
            calls.append('face')

        def remove_face_rig(self, ch):
            if ch.rigged:
                calls.append('rig removed')
            ch.rigged = False

        def get_body_constraints(self, ch):
            return ch.body

        def set_body_constraints(self, ch, cons):
            pass

        def commit_body_state(self, ch):
            calls.append('body')

        def commit_makeup_settings(self, ch, settings):
            ch.fields['makeup_settings'] = settings
            calls.append('makeup')

        def commit_skin_settings(self, ch, st):
            calls.append('skin %d' % st.skin.face_texture_index)

        def assemble_for_preview(self, ch):
            ch.internal_collection.inst.assembled = True

        def request_texture_sources(self, ch, params):
            ch.fields['has_high_resolution_textures'] = True
            calls.append('textures')

        def request_auto_rigging(self, ch, params):
            ch.rigged = True
            calls.append('rig')

        def can_build_meta_human(self, ch, log_error=False):
            return ready and ch.fields['has_high_resolution_textures']

        def build_meta_human(self, ch, params):
            assert ch.editing, 'the character must be open for edit'
            sets = dict(c.args for c in params.set_editor_property.call_args_list)
            world.created.add('%s/%s/BP_%s' % (sets['absolute_build_path'], sets['name_override'], sets['name_override']))
            calls.append('build')

    plain_sub = u.get_editor_subsystem
    marker = type('MetaHumanCharacterEditorSubsystem', (), {})
    u.MetaHumanCharacterEditorSubsystem = marker
    u.get_editor_subsystem = lambda c: Sub() if c is marker else plain_sub(c)
    u.MetaHumanPaletteItemKey = Key
    u.MetaHumanPaletteItemPath = Path

    def enum(*members):
        return type('Enum', (), {m: m for m in members})

    # real enums: a member that is not there must not be found (the two spellings of the rig type)
    u.MetaHumanRigType = enum('JOINTS_ONLY', 'JOINTS_AND_BLENDSHAPES')
    u.MetaHumanCharacterLipsMakeupType = enum('NONE', 'NATURAL', 'HOLLYWOOD', 'CUPID')
    u.MetaHumanCharacterEyeMakeupType = enum('NONE', 'THIN_LINER', 'SOFT_SMOKEY', 'FULL_THIN_LINER', 'CAT_EYE', 'PANDA_SMUDGE', 'DRAMATIC_SMUDGE', 'DOUBLE_MOD', 'CLASSIC_BAR')
    u.MetaHumanCharacterBlushMakeupType = enum('NONE', 'ANGLED', 'APPLE', 'LOW_SWEEP', 'HIGH_CURVE')
    return u, made, calls


def run_build(world, u, edit='', **switches):
    # `edit` stands for a line the PC session changes in character_values.py
    import tempfile
    f = tempfile.NamedTemporaryFile('w', suffix='.py', delete=False, encoding='utf-8')
    f.write(edit + '\n')
    f.close()
    try:
        return json.loads(fu.run(world, [VALUES, f.name, T + 'build_characters.py'], extra=dict(switches, unreal=u)))
    finally:
        os.unlink(f.name)


def mhc(made, name):
    return made['/Game/Nocturne/Characters/%s/MHC_%s' % (name, name)]


def test_each_suspect_starts_as_a_copy_of_a_preset_and_the_old_asset_is_kept():
    w = fu.World('none')
    u, made, calls = creator(w, old_assets=('Lucia', 'Nico', 'Enzo', 'Arturo'))
    r = run_build(w, u)
    assert r['based'] == {'Lucia': 'Vivian', 'Nico': 'Mateo', 'Enzo': 'Walter'}, 'presets this PC has'
    for n in ('Lucia', 'Nico', 'Enzo'):
        assert '/Game/Nocturne/Characters/%s/MHC_%s_Blank' % (n, n) in made, 'nothing is deleted'
    assert '/Game/Nocturne/Characters/Arturo/MHC_Arturo_Blank' not in made, 'Arturo is under the sheet (D23): not touched'
    assert not [c for c in calls if c in ('textures', 'rig', 'build')] and r['cloud'] == [] and r['built'] == {}
    assert not r['missed'] and not r['warnings'] and not r['choose'], r
    assert r['switches']['BUILD'] is False
    # a second run finds them, copies nothing, and does not move the faces or bodies again
    before = {n: list(mhc(made, n).coeffs) for n in ('Lucia', 'Nico', 'Enzo')}
    n_assets, n_body = len(made), calls.count('body')
    r2 = run_build(w, u)
    assert r2['made'] == [] and len(r2['found']) == 3 and len(made) == n_assets
    assert all(v == 'already applied' for v in r2['face'].values()) and all(v == 'already applied' for v in r2['body'].values())
    assert {n: list(mhc(made, n).coeffs) for n in before} == before and calls.count('body') == n_body


def test_the_presets_and_wardrobe_are_found_even_if_the_registry_has_not_read_the_plugin():
    w = fu.World('none')
    u, made, calls = creator(w, registry_sees_plugin=False)
    r = run_build(w, u, ONLY='Lucia')
    assert r['based'] == {'Lucia': 'Vivian'} and len(r['available']['presets']) == 29
    assert r['hair']['Lucia']['worn'] == {'Hair': 'WI_Hair_S_Updo'}


# The face step is asked for by name: it crashed the 5.9 editor on Jacob's PC and is out of the default run.
WITH_FACE = ('base', 'face', 'body', 'makeup', 'hair', 'clothes')


def test_a_plain_run_never_touches_the_face_model():
    # set_face_model_coefficients brought the editor down on the PC (2026-12-20): no default run calls it
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    presets = {p.split('/')[-1]: c.coeffs for p, c in made.items() if p.startswith(PRESET_ROOT)}
    for n, base in (('Lucia', 'Vivian'), ('Nico', 'Mateo'), ('Enzo', 'Walter')):
        assert mhc(made, n).coeffs == presets[base], '%s keeps the face of the base preset' % n
    assert r['face'] == {} and 'rig removed' not in calls
    assert 'face' not in read('tools', 'unreal', 'character_values.py').split("else ('base'")[1].split('\n')[0]


def test_a_goatee_is_never_head_hair_and_colours_are_set_without_the_engine_s_list():
    # the PC's first run: Nico got WI_Goatee_L_Wavy for hair, and the instance listed no parameter paths
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    assert all('Goatee' not in x and 'Beards' not in x for x in r['available']['hair'])
    assert mhc(made, 'Nico').internal_collection.inst.worn()['Hair'].startswith('WI_Hair_')
    assert not mhc(made, 'Nico').internal_collection.inst.lists_paths, 'the stand-in lists no paths, like the PC'
    assert r['coloured']['Nico'] > 3 and mhc(made, 'Nico').internal_collection.inst.params('Hair')['Melanin'] == 0.98
    # an engine that does list them gives the same result, once each
    w2 = fu.World('none')
    u2, made2, calls2 = creator(w2)
    run_build(w2, u2, STEPS=('base',))
    for n in ('Lucia', 'Nico', 'Enzo'):
        mhc(made2, n).internal_collection.inst.lists_paths = True
    r2 = run_build(w2, u2, STEPS=('body', 'makeup', 'hair', 'clothes'))
    assert r2['coloured'] == r['coloured'] and r2['parameters'] == r['parameters']


def test_colours_that_cannot_be_set_yet_are_said_and_tried_again_at_the_build():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, edit='TAILORED = ()', STEPS=('base',))
    enzo = mhc(made, 'Enzo')
    enzo.internal_collection.inst.bare = True                 # no parameters before the textures, as on the PC
    r = run_build(w, u, edit='TAILORED = ()', ONLY='Enzo', STEPS=('hair', 'clothes'))
    assert r['coloured']['Enzo'] == 0 and any('no hair or cloth colour was set' in x for x in r['warnings'])
    assert enzo.internal_collection.inst.params('Outfits')['PrimaryColorShirt'] == '#444444'
    enzo.internal_collection.inst.bare = False
    # the colour step alone, on what is already worn
    r = run_build(w, u, edit='TAILORED = ()', ONLY='Enzo', STEPS=('colour',))
    assert r['coloured']['Enzo'] > 3 and enzo.internal_collection.inst.params('Hair')['Whiteness'] == 1.0
    assert r['hair'] == {} and r['clothes'] == {}, 'nothing was put on again'
    # and a build colours first, whatever the steps
    nico = mhc(made, 'Nico')
    assert nico.internal_collection.inst.params('Outfits')['PrimaryColorShirt'] == '#444444'
    r = run_build(w, u, edit='TAILORED = ()', ONLY='Nico', BUILD=True)
    assert 'build' not in calls and r['coloured']['Nico'] > 0
    assert nico.internal_collection.inst.params('Outfits')['PrimaryColorShirt'] != '#444444'


def test_no_two_faces_are_alike_and_none_is_a_preset_as_it_comes():
    def faces(**k):
        w = fu.World('none')
        u, made, calls = creator(w)
        run_build(w, u, STEPS=WITH_FACE, **k)
        return made
    made = faces()
    got = {n: mhc(made, n).coeffs for n in ('Lucia', 'Nico', 'Enzo')}
    presets = {p.split('/')[-1]: c.coeffs for p, c in made.items() if p.startswith(PRESET_ROOT)}
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5
    for n, c in got.items():
        nearest = min(dist(c, p) for p in presets.values())
        assert nearest > 0.3, '%s is a preset as it comes (STYLE.md section 6)' % n
    assert got['Lucia'] != got['Nico'] and got['Nico'] != got['Enzo'] and got['Lucia'] != got['Enzo']
    # the face depends on the recipe alone
    again = faces()
    assert all(mhc(again, n).coeffs == got[n] for n in got)
    # most of the face is still the base preset: the shares toward the others and the variation are small
    assert dist(got['Lucia'], presets['Vivian']) < 0.6 * dist(got['Lucia'], presets['Walter'])
    # without the variation the face is exactly the stated blend
    plain = faces(edit="FACE['Lucia']['vary'] = 0.0", ONLY='Lucia')
    want = [v + 0.25 * (c - v) + 0.15 * (g - v) for v, c, g in zip(presets['Vivian'], presets['Celeste'], presets['Grace'])]
    assert max(abs(a - b) for a, b in zip(mhc(plain, 'Lucia').coeffs, want)) < 1e-9


def test_a_rig_is_not_thrown_away_by_a_second_run_and_a_forced_face_is_the_same_face():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, ONLY='Nico', STEPS=WITH_FACE)
    first = list(mhc(made, 'Nico').coeffs)
    mhc(made, 'Nico').rigged = True                       # the rig comes back from Epic
    run_build(w, u, ONLY='Nico', STEPS=WITH_FACE)
    assert mhc(made, 'Nico').rigged and 'rig removed' not in calls, 'a second run with the same recipe must not throw the rig away'
    r = run_build(w, u, ONLY='Nico', STEPS=WITH_FACE, FORCE=True)
    assert not mhc(made, 'Nico').rigged and calls.count('rig removed') == 1 and 'REQUEST_RIG' in r['face']['Nico']['then']
    assert mhc(made, 'Nico').coeffs == first, 'forcing works from the base preset again: no drift'
    # a changed recipe is worked out from the base too
    r = run_build(w, u, edit="FACE['Nico']['blend'] = []", ONLY='Nico', STEPS=WITH_FACE)
    assert r['face']['Nico']['toward'] == [] and mhc(made, 'Nico').coeffs != first


def test_when_no_named_preset_is_installed_the_script_asks_and_harms_nothing():
    w = fu.World('none')
    u, made, calls = creator(w, presets=('Ada', 'Bo'), old_assets=('Lucia',))
    old = mhc(made, 'Lucia')
    face_before, worn_before = list(old.coeffs), dict(old.internal_collection.inst.worn())
    r = run_build(w, u)
    assert len(r['choose']) == 3 and "FACE['Lucia']['base']" in r['choose'][0] and 'woman' in r['choose'][0]
    assert r['available']['presets'] == ['Ada', 'Bo'], 'the report lists what there is to choose from'
    assert '/Game/Nocturne/Characters/Lucia/MHC_Lucia_Blank' not in made and r['based'] == {}
    assert mhc(made, 'Lucia') is old and old.rigged and old.coeffs == face_before, 'the rig Epic returned and the face are untouched'
    assert old.internal_collection.inst.worn() == worn_before and calls == [], 'no step ran on anybody'
    assert '/Game/Nocturne/Characters/Nico/MHC_Nico' not in made, 'and no blank character is made in place of a preset'
    # naming one is enough
    r = run_build(w, u, edit="FACE['Lucia']['base'] = ['Ada']", ONLY='Lucia')
    assert r['based'] == {'Lucia': 'Ada'} and '/Game/Nocturne/Characters/Lucia/MHC_Lucia_Blank' in made
    # changing one's mind afterwards is said, not silently ignored
    r = run_build(w, u, edit="FACE['Lucia']['base'] = ['Bo']", ONLY='Lucia')
    assert r['based'] == {'Lucia': 'Ada'} and any('is a copy of Ada' in x for x in r['warnings'])


def test_makeup_is_committed_with_its_styles_and_the_men_wear_none():
    w = fu.World('none')
    u, made, calls = creator(w)
    for p, c in made.items():                         # a preset may come made up
        c.fields['makeup_settings'].fields['lips'].fields.update(type='CUPID', color='#C02020')
        c.fields['makeup_settings'].fields['foundation'].fields['apply_foundation'] = True
    r = run_build(w, u)
    lucia = mhc(made, 'Lucia').fields['makeup_settings']
    assert lucia.fields['lips'].fields['roughness'] == 0.32 and lucia.fields['lips'].fields['type'] == 'HOLLYWOOD'
    assert lucia.fields['eyes'].fields['type'] == 'CAT_EYE' and lucia.fields['blush'].fields['type'] == 'HIGH_CURVE'
    assert 'Lucia.makeup_settings.lips.color' in r['applied'] and 'Lucia.makeup_settings.lips.type' in r['applied']
    assert calls.count('makeup') == 3
    for n in ('Nico', 'Enzo'):
        m = mhc(made, n).fields['makeup_settings'].fields
        assert m['foundation'].fields['apply_foundation'] is False
        assert m['lips'].fields['type'] == 'NONE' and m['eyes'].fields['type'] == 'NONE' and m['blush'].fields['type'] == 'NONE', \
            'red is on Lucia\'s lips and nowhere else, whatever the preset brought'


def test_a_property_that_cannot_be_found_is_reported_and_the_rest_goes_on():
    w = fu.World('none')
    u, made, calls = creator(w, with_concealer=False)
    r = run_build(w, u, ONLY='Lucia')
    assert [m['name'] for m in r['missed']] == ['Lucia.makeup_settings.foundation.concealer']
    assert 'intensity' in r['missed'][0]['offers'], 'the report says what the object does offer'
    assert 'Lucia.makeup_settings.lips.color' in r['applied'], 'one missing name must not stop the rest'
    # an enum member this engine does not have is reported the same way
    r = run_build(w, u, edit="CHARACTERS['Lucia']['scripted']['makeup_settings']['lips']['type'] = 'enum:MetaHumanCharacterLipsMakeupType.VAMP'", ONLY='Lucia')
    assert any(m['name'] == 'Lucia.makeup_settings.lips.type' and 'VAMP' in m.get('error', '') for m in r['missed'])


def test_the_body_is_set_by_measurements_that_mean_what_the_recipe_means():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    body = {c.name: c for c in mhc(made, 'Lucia').body}
    assert body['Height'].target_measurement == 166.0 and body['Height'].is_active
    assert not body['Shoulder Height'].is_active, 'only the measurement called Height is the height'
    assert body['Waist'].is_active and not body['Front Waist Length'].is_active, 'one measurement per word: the shortest name'
    assert abs(body['Waist'].target_measurement - (55.0 + 0.2 * 65.0)) < 1e-6, 'a share of the measurement\'s own range'
    assert r['body']['Lucia']['set']['Height'] == 166.0 and 'Shoulder Width' in r['body']['Lucia']['measurements']
    for n in ('Lucia', 'Nico', 'Enzo'):
        assert V['BODY'][n]['height'] == PEOPLE[n]['height_cm'], n
    # a height outside what the Creator allows is held to its range
    r = run_build(w, u, edit="BODY['Enzo']['height'] = 230", ONLY='Enzo')
    assert r['body']['Enzo']['set']['Height'] == 200.0


def test_hair_is_of_the_year_ears_bare_no_beards_and_coloured():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    worn = {n: mhc(made, n).internal_collection.inst.worn() for n in ('Lucia', 'Nico', 'Enzo')}
    assert worn['Lucia']['Hair'] == 'WI_Hair_S_Updo', 'both ears bare: her tell is touching an earring'
    assert worn['Nico']['Hair'] == 'WI_Hair_S_WavyTop' and worn['Enzo']['Hair'] == 'WI_Hair_M_SweptBack'
    assert all('Beards' not in x and 'Mustaches' not in x for x in worn.values()), 'the presets came bearded; nobody is now (D33)'
    assert all(sorted(r['hair'][n]['cleared']) == ['Beards', 'Mustaches'] for n in worn)
    hair = {n: mhc(made, n).internal_collection.inst.params('Hair') for n in worn}
    assert hair['Enzo']['Whiteness'] == 1.0 and hair['Enzo']['Melanin'] < 0.2, 'silver'
    assert hair['Lucia']['Whiteness'] == 0.0 and hair['Nico']['Melanin'] > 0.9
    assert all(h['UseDye'] is False and h['DyeColor'] == '#123456' for h in hair.values()), 'a colour the rules do not name is left alone'
    assert r['parameters']['Enzo']['Hair: WI_Hair_M_SweptBack']['Whiteness'] == {'kind': 'float', 'set': 1.0}
    assert 'WI_Hair_S_Buzz' in r['available']['hair'] and 'WI_Beards_Full' not in r['available']['hair']


def test_a_groom_the_engine_refuses_is_reported_and_a_missing_beard_slot_is_said():
    w = fu.World('none')
    u, made, calls = creator(w, slots=['Hair', 'Outfits'])
    orig = Coll.try_add_item_from_wardrobe_item
    try:
        Coll.try_add_item_from_wardrobe_item = lambda self, slot, item: None if 'SweptBack' in item.path else orig(self, slot, item)
        r = run_build(w, u, ONLY='Enzo')
    finally:
        Coll.try_add_item_from_wardrobe_item = orig
    assert r['hair']['Enzo']['refused'] == ['WI_Hair_M_SweptBack in Hair']
    assert 'kept' in r['hair']['Enzo'] and 'worn' not in r['hair']['Enzo'], 'a buzz cut is ruled out for him: the preset\'s hair stays and the report says so'
    assert mhc(made, 'Enzo').internal_collection.inst.worn()['Hair'] == 'WI_Hair_L_StraightBangs'
    assert any('no beard or moustache slot was cleared' in x for x in r['warnings']), 'a clean report must not hide a beard'


def test_the_men_are_dressed_alike_in_white_over_black_and_nothing_worn_is_red():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u, edit='TAILORED = ()')         # people who keep the Creator's garment
    inst = {n: mhc(made, n).internal_collection.inst for n in ('Lucia', 'Nico', 'Enzo')}
    col = lambda v: v.a[:3]
    assert {i.worn()['Outfits'] for i in inst.values()} == {'WI_DefaultGarment'}, 'the one garment this PC has'
    men = [inst[n].params('Outfits') for n in ('Nico', 'Enzo')]
    assert repr(col(men[0]['PrimaryColorShirt'])) == repr(col(men[1]['PrimaryColorShirt'])), 'one white: from a distance the men look alike'
    for m in men:
        assert min(col(m['PrimaryColorShirt'])) > 0.7 and min(col(m['SecondaryColorShirt'])) > 0.7, 'white, and the preset\'s red trim is gone'
        assert max(col(m['PrimaryColorPants'])) < 0.02 and max(col(m['PrimaryColorShoes'])) < 0.02 and max(col(m['SoleColor'])) < 0.02, 'black below (D53)'
        assert m['ShowLogo'] is False, 'nothing after August 1962'
    lucia = inst['Lucia'].params('Outfits')
    for k in ('PrimaryColorShirt', 'SecondaryColorShirt', 'PrimaryColorPants'):
        r_, g_, b_ = col(lucia[k])
        assert b_ > 2 * r_ and b_ > g_, 'midnight blue, all of it'
    for n, i in inst.items():
        for slot in i.sel:
            for name, v in i.params(slot).items():
                if name == 'DyeColor':
                    continue                           # switched off by UseDye
                assert isinstance(v, fu.Simple) or not (isinstance(v, str) and v.startswith('#')), 'a cloth colour the rules missed: %s %s' % (n, name)
                if isinstance(v, fu.Simple):
                    r_, g_, b_ = v.a[:3]
                    assert not (r_ > 0.3 and r_ > 3 * g_ and r_ > 3 * b_), 'red is on Lucia\'s lips and nowhere else: %s %s' % (n, name)
    # the colours that are written are free of red as data too
    for rules in list(V['CLOTH_SET'].values()) + [h['set'] for h in V['HAIR'].values()]:
        assert not [c for c in colours(rules) if is_red(c)]


def test_a_trouser_slot_s_plain_colour_is_the_trousers():
    # an engine with separate slots and parameters all called Color: the slot's name decides
    w = fu.World('none')
    u, made, calls = creator(w)
    g = {}
    exec(compile(read('tools', 'unreal', 'character_values.py'), 'v', 'exec'), g)
    fits = lambda name, words: any(x in name.lower() for x in words)
    pick = lambda slot, pname: next(v for words, v in g['MEN_CLOTH_SET'] if fits(slot + ' ' + pname, words) and isinstance(v, str))
    assert pick('Bottom Garment', 'Color') == g['BLACK_CLOTH'] and pick('Shoes', 'BaseColor') == g['BLACK_CLOTH']
    assert pick('Top Garment', 'Color') == g['WHITE_JACKET'] and pick('Outfits', 'PrimaryColorShirt') == g['WHITE_JACKET']
    assert pick('Outfits', 'PrimaryColorPants') == g['BLACK_CLOTH']
    assert "fits((slot + ' ' + pname) if not hairish else pname, words)" in read('tools', 'unreal', 'build_characters.py')


def test_the_slow_steps_want_one_named_person_and_a_build_waits_for_textures():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, ONLY='Enzo')
    del calls[:]
    r = run_build(w, u, BUILD=True)
    assert calls == [] and any('wants ONLY' in x for x in r['warnings']), 'never all three in one editor session'
    r = run_build(w, u, ONLY='Enzzo', BUILD=True)
    assert calls == [] and any('is nobody' in x for x in r['warnings'])
    r = run_build(w, u, ONLY='Nico', REQUEST_RIG=True)
    assert calls == [] and '/Game/Nocturne/Characters/Nico/MHC_Nico' not in made, 'a slow step makes no blank character'
    r = run_build(w, u, ONLY='Enzo', BUILD=True)
    assert 'build' not in calls and 'no texture sources' in r['built']['Enzo'], 'what the PC met on 2026-12-20, said plainly'
    r = run_build(w, u, ONLY='Enzo', REQUEST_TEXTURES=True, REQUEST_RIG=True, BUILD=True)
    assert [c for c in calls if not c.startswith('saved')] == ['textures', 'rig', 'build'], 'and no step that would throw a rig away rides along'
    assert 'saved /Game/Nocturne/Characters/Built' in calls, 'the build must outlive the restart that follows'
    assert r['built'] == {'Enzo': ['/Game/Nocturne/Characters/Built/Enzo/BP_Enzo']} and len(r['cloud']) == 2
    assert r['cloud'][1] == 'Enzo: rig (JOINTS_AND_BLEND_SHAPES)', 'asked for under the spelling this engine has'
    assert r['switches']['REQUEST_RIG'] is True and any('One step per run' in x for x in r['warnings'])
    assert r['state']['Enzo'] == {'textures': True}


def test_switches_do_not_outlive_the_run_if_the_editor_keeps_python_s_globals():
    import ast
    w = fu.World('none')
    u, made, calls = creator(w)
    g = {'unreal': u, '__name__': 'room_script', 'ONLY': 'Enzo', 'BUILD': True, 'FORCE': True}
    src = read('tools', 'unreal', 'character_values.py') + '\n' + read('tools', 'unreal', 'build_characters.py')
    exec(compile(ast.parse(src), 'kept', 'exec'), g)
    assert not [k for k in ('REQUEST_TEXTURES', 'REQUEST_RIG', 'BUILD', 'FORCE', 'ONLY', 'STEPS') if k in g]
    exec(compile(ast.parse(src), 'kept', 'exec'), g)          # the next plain run is a plain run
    assert g['rep']['switches']['BUILD'] is False and g['rep']['switches']['STEPS'] == ['base', 'body', 'makeup', 'hair', 'clothes']
    assert sorted(g['rep']['based']) == ['Enzo', 'Lucia', 'Nico']


def test_steps_can_be_run_one_at_a_time():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, ONLY='Lucia', STEPS=('base',))
    assert calls == [] and mhc(made, 'Lucia').internal_collection.inst.worn()['Hair'] == 'WI_Hair_L_StraightBangs'
    run_build(w, u, ONLY='Lucia', STEPS=('hair',))
    assert mhc(made, 'Lucia').internal_collection.inst.worn()['Hair'] == 'WI_Hair_S_Updo'
    assert mhc(made, 'Lucia').internal_collection.inst.params('Outfits')['PrimaryColorShirt'] == '#444444', 'the clothes step was not asked for'
    r = run_build(w, u, ONLY='Nico', STEPS=('hair',))
    assert any('Run the base step first' in x for x in r['choose']) and '/Game/Nocturne/Characters/Nico/MHC_Nico' not in made


def test_the_no_download_trial_works_on_a_copy_and_says_what_to_do_next():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, ONLY='Lucia')
    lucia = mhc(made, 'Lucia')
    face, worn, n_calls = list(lucia.coeffs), dict(lucia.internal_collection.inst.worn()), len(calls)
    r = json.loads(fu.run(w, [VALUES, T + 'try_local_build.py'], extra=dict(unreal=u, ONLY='Lucia')))
    assert r['who'] == 'Lucia' and r['next'] and r['state']['has_high_resolution_textures'] is False
    assert set(r) >= {'unbaked', 'override', 'geometry', 'warnings'}
    assert mhc(made, 'Lucia') is lucia and lucia.coeffs == face and lucia.internal_collection.inst.worn() == worn
    assert not lucia.editing and '/Game/Nocturne/Characters/Lucia/MHC_Lucia_Trial' in made, 'the person is untouched; a copy took the trial'
    assert not [c for c in calls[n_calls:] if c in ('textures', 'rig')], 'it asks Epic for nothing'
    assert not [p for p in w.created if '/Built/' in p], 'and writes nothing where the real figures go'
    r = json.loads(fu.run(w, [VALUES, T + 'try_local_build.py'], extra=dict(unreal=u)))
    assert 'set ONLY' in r['warnings'][0]


# ---------- into the level ----------
def parlor(world, u, built=('Lucia', 'Nico', 'Enzo'), shipped_idle=False):
    class Mesh(object):
        def __init__(self, n):
            self.n, self.visible, self.hidden_in_game, self.props = n, True, False, {}

        def get_name(self):
            return self.n

        def set_visibility(self, v, children):
            self.visible = v

        def set_hidden_in_game(self, v, children):
            self.hidden_in_game = v

        def does_socket_exist(self, b):
            return True

        def get_editor_property(self, k):
            return fu.FakeMesh('/Game/x/SKM_Body') if k == 'skeletal_mesh_asset' else self.props.get(k)

        def set_editor_property(self, k, v):
            self.props[k] = v

        def set_animation_mode(self, m):
            self.props['mode'] = m

        def get_socket_location(self, n):
            return fu.Vector(0, 0, 160)

    suspects = {}
    for i, n in enumerate(('Lucia', 'Nico', 'Enzo')):
        a = fu.FakeActor('BP_Suspect', object(), fu.Vector(100 * i, 50, 0), fu.Rotator(yaw=110))
        a.label, a.folder, a.components = 'Suspect_' + n, 'Gameplay', [Mesh('Mannequin')]
        world.actors.append(a)
        suspects[n] = a
    world.created.update((V['IDLE_SOURCE'], V['IDLE_SOURCE_MESH']))
    if shipped_idle:
        world.created.add('/MetaHumanCharacter/Optional/Animation/TemplateAnimations/AS_MetaHuman_Idle_Standing')
    for n in built:
        world.created.add('/Game/Nocturne/Characters/Built/%s/BP_%s' % (n, n))
        world.created.add('/Game/Nocturne/Characters/Built/%s/Face/BP_Part_%s' % (n, n))
    eas = u.get_editor_subsystem(u.EditorActorSubsystem)
    plain = eas.spawn_actor_from_object

    def spawn(obj, loc, rot=None):
        a = plain(obj, loc, rot)
        a.components = [Mesh('Body'), Mesh('Face')]
        a.set_actor_enable_collision = lambda v: a.props.__setitem__('collision', v)
        return a

    eas.spawn_actor_from_object = spawn
    u.IKRetargetBatchOperation.duplicate_and_retarget = lambda assets, *a: [type('D', (), {'package_name': '/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle_MetaHuman'})()]
    u.EditorAssetLibrary.duplicate_asset = staticmethod(lambda a, b: world.created.add(b) or object())
    return suspects


def run_place(world, u, **switches):
    return json.loads(fu.run(world, [VALUES, T + 'place_characters.py'], extra=dict(switches, unreal=u)))


def test_the_built_people_stand_where_the_mannequins_stood():
    w = fu.World('none')
    u, made, calls = creator(w)
    suspects = parlor(w, u)
    r = run_place(w, u)
    assert sorted(r['placed']) == ['Enzo', 'Lucia', 'Nico'] and not r['kept_mannequin'] and not r['warnings'], r
    assert r['idle'] == 'retargeted from the mannequin idle' and r['saved'] is True
    assert V['IDLE_PATH'] in w.created, 'kept in the project under the name docs/ANIMATION.md asks for'
    for n, s in suspects.items():
        fig = next(a for a in w.actors if a.label == 'MH_' + n)
        assert r['placed'][n]['figure'] == '/Game/Nocturne/Characters/Built/%s/BP_%s' % (n, n), 'the person, not a part of them'
        assert fig.parent is s and fig.folder == 'Characters/People'
        assert (fig.loc.x, fig.loc.y, fig.loc.z) == (s.loc.x, s.loc.y, s.loc.z) and fig.rot.yaw == 110 - 90
        assert fig.props['collision'] is False, 'the detective\'s aim must still land on the suspect'
        assert fig.components[0].props.get('animation_data') is not None, 'not left in the build pose'
        m = s.components[0]
        assert m.visible is False and m.hidden_in_game is True
        assert s.label == 'Suspect_' + n and s.folder == 'Gameplay', 'the suspect itself is untouched'
    before = len(w.actors)
    assert run_place(w, u)['idle'] == 'found'
    assert len(w.actors) == before, 'a second run replaces, it does not add'
    # the jewellery script finds them by these labels, and its pieces go when the figure they are pinned to goes
    assert all('MH_' + n in V['ACTOR_LABELS'][n] for n in suspects)
    for label in ('Lucia_Earring_L_0', 'Nico_Cufflink_L_0', 'Nico_Cufflink_L_1'):
        j = fu.FakeActor('mesh', object(), fu.Vector(0, 0, 0), None)
        j.label, j.folder = label, 'Characters/Jewellery'
        w.actors.append(j)
    run_place(w, u, ONLY='Lucia')
    assert sorted(a.label for a in w.actors if a.folder == 'Characters/Jewellery') == ['Nico_Cufflink_L_0', 'Nico_Cufflink_L_1'], \
        'no pearl left hanging in the air, and Nico was not asked about'
    # and it can all be taken back
    r = run_place(w, u, UNDO=True)
    assert sorted(r['undone']) == ['Enzo', 'Lucia', 'Nico'] and len(w.actors) == 3, 'figures and jewellery both'
    assert all(s.components[0].visible and not s.components[0].hidden_in_game for s in suspects.values())


def test_a_suspect_who_is_not_built_yet_keeps_the_mannequin():
    w = fu.World('none')
    u, made, calls = creator(w)
    suspects = parlor(w, u, built=('Lucia',))
    r = run_place(w, u)
    assert list(r['placed']) == ['Lucia'] and len(r['kept_mannequin']) == 2
    assert suspects['Nico'].components[0].visible and not suspects['Lucia'].components[0].visible
    assert len([a for a in w.actors if a.label.startswith('MH_')]) == 1
    # if her Blueprint cannot be found on a later run, she is not swapped back for a mannequin
    w.created = {p for p in w.created if '/Built/' not in p}
    r = run_place(w, u)
    assert len([a for a in w.actors if a.label == 'MH_Lucia']) == 1 and not suspects['Lucia'].components[0].visible
    assert any('already standing was kept' in x for x in r['warnings'])


def test_an_idle_the_creator_ships_is_used_before_any_retargeting():
    w = fu.World('none')
    u, made, calls = creator(w)
    parlor(w, u, shipped_idle=True)
    u.IKRetargetBatchOperation.duplicate_and_retarget = None       # must not be needed
    r = run_place(w, u)
    assert r['idle'] == 'a copy of the Creator\'s own AS_MetaHuman_Idle_Standing' and not r['warnings']


def test_placing_refuses_the_wrong_level_and_puts_the_mannequin_back_if_it_fails_half_way():
    w = fu.World('none')
    u, made, calls = creator(w)
    suspects = parlor(w, u)
    ues = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    plain = ues.get_editor_world
    ues.get_editor_world = lambda: type('W', (), {'get_name': lambda self: 'Lvl_Study'})()
    r = run_place(w, u)
    assert not r['placed'] and r['saved'] is False and len(w.actors) == 3 and 'Lvl_Parlor' in r['warnings'][0]
    type(ues).get_editor_world = lambda self: type('W', (), {'get_name': lambda self: 'Lvl_Parlor'})()
    del ues.get_editor_world
    eas = u.get_editor_subsystem(u.EditorActorSubsystem)
    spawn = eas.spawn_actor_from_object

    def broken(obj, loc, rot=None):
        a = spawn(obj, loc, rot)
        a.set_actor_enable_collision = None                 # calling it raises
        return a
    eas.spawn_actor_from_object = broken
    r = run_place(w, u)
    assert not r['placed'] and len(r['kept_mannequin']) == 3 and len(w.actors) == 3, 'no half-made figure is left'
    assert all(s.components[0].visible for s in suspects.values())


def person(world, name, face_bones, body_bones=('lowerarm_twist_01_l', 'lowerarm_twist_01_r', 'hand_l', 'hand_r')):
    class Mesh(object):
        def __init__(self, n, bones):
            self.n, self.bones = n, set(bones)

        def get_name(self):
            return self.n

        def does_socket_exist(self, b):
            return str(b) in self.bones

    a = fu.FakeActor('person', object(), fu.Vector(0, 0, 0), None)
    a.label = 'BP_' + name
    a.components = [Mesh('Face', face_bones), Mesh('Body', body_bones)]
    world.actors.append(a)
    return a


def run_dress(world):
    return json.loads(fu.run(world, [KIT, VALUES, T + 'dress_characters.py']))


def test_dress_characters_pins_every_piece_and_reruns_cleanly():
    w = fu.World('none')
    # the interview marks and cameras carry the people's names as tags, and come first in the level
    for n in ('Lucia', 'Nico', 'Enzo'):
        m = fu.FakeActor('TargetPoint', object(), fu.Vector(0, 0, 0), None)
        m.label, m.props['tags'] = 'Mark_Interview_' + n, ['Interview', n]
        w.actors.append(m)
    who = {n: person(w, n, ('FACIAL_L_Ear', 'FACIAL_R_Ear', 'head')) for n in ('Lucia', 'Nico', 'Enzo')}
    r = run_dress(w)
    assert len(r['pinned']) == 6 and not r['skipped'] and not r['warnings'], r
    made = {a.label: a for a in w.actors if a.folder == 'Characters/Jewellery'}
    # each piece hangs on an empty full-size pin on the bone: a shape pinned to the bone itself came back a
    # hundred times its size when the level was loaded again (PC, 2026-12-20)
    pins = {l: a for l, a in made.items() if l.endswith('_Pin')}
    pieces = {l: a for l, a in made.items() if not l.endswith('_Pin')}
    assert len(pins) == 6 and all(max(a.scale.x, a.scale.y, a.scale.z) == 1.0 for a in pins.values())
    assert len(pieces) == 2 * 1 + 2 * 3 + 2 * 1, 'two pearls, two three-part stoppers, two onyx discs'
    want = {'Lucia': ('Face', 'MI_Pearl', {'FACIAL_L_Ear', 'FACIAL_R_Ear'}),
            'Nico': ('Body', 'MI_Gold', {'lowerarm_twist_01_l', 'lowerarm_twist_01_r'}),
            'Enzo': ('Body', 'MI_Onyx', {'lowerarm_twist_01_l', 'lowerarm_twist_01_r'})}
    for name, (mesh, material, bones) in want.items():
        roots = [a for label, a in pins.items() if label.startswith(name + '_')]
        assert len(roots) == 2 and {a.socket for a in roots} == bones, name
        for a in roots:
            assert a.parent in who[name].components and a.parent.get_name() == mesh, 'pinned to the right person\'s mesh'
            assert hasattr(a, 'rel') and hasattr(a, 'rel_rot'), 'placed and turned in the bone\'s axes'
    for a in pieces.values():
        assert max(a.scale.x, a.scale.y, a.scale.z) <= 0.016, 'jewellery is under 1.6 cm'
        assert a.static_mesh_component.props.get('cast_shadow') is False
        assert 'mobility' in a.static_mesh_component.props, 'must be movable to follow a bone'
        owner = a.label.split('_')[0]
        assert a.static_mesh_component.materials[0].get_path_name().endswith(want[owner][1]), a.label
    # the stopper's base, neck and ball ride on the pin, stacked upward
    base, neck, ball = (pieces['Nico_Cufflink_L_%d' % i] for i in range(3))
    pin = pins['Nico_Cufflink_L_Pin']
    assert all(getattr(x, 'parent', None) is pin or getattr(x, 'parent_actor', None) is pin for x in (base, neck, ball)) and base.rel.z == 0 < neck.rel.z < ball.rel.z
    before = len(w.actors)
    run_dress(w)
    assert len(w.actors) == before


def test_dress_characters_skips_who_is_missing_and_says_so():
    w = fu.World('none')
    m = fu.FakeActor('TargetPoint', object(), fu.Vector(0, 0, 0), None)
    m.label, m.props['tags'] = 'Mark_Interview_Nico', ['Interview', 'Nico']
    w.actors.append(m)
    person(w, 'Lucia', ('head',))            # a face rig without ear bones
    r = run_dress(w)
    assert [p['person'] for p in r['pinned']] == ['Lucia', 'Lucia']
    assert all(p['bone'] == 'head' for p in r['pinned'])
    assert len(r['warnings']) == 2 and 'not FACIAL_L_Ear' in r['warnings'][0]
    assert len(r['skipped']) == 4 and all('is not in the level' in s for s in r['skipped']), 'a tagged mark is not a person'


def test_the_probe_runs_and_changes_nothing():
    w = fu.World('none')
    r = json.loads(fu.run(w, [T + 'probe_metahuman.py']))
    assert set(r) >= {'metahuman_classes', 'has_subsystem', 'assets', 'notes'}
    assert not w.actors and not w.created and not w.saved



# ---------- made clothes (tailor_characters.py) and colours on the built figures ----------
def toy_body():
    """A body of rings: two legs, hips, a trunk, a neck and a head, two arms held out a little (A pose).
    Returns (positions, bone index of each point, bone names, triangles). Z is up, +Y is the front, +X is the
    left. Like a MetaHuman body it has no neck or head: it ends open at the top of the trunk, and only the
    trunk has triangles (enough to find that opening)."""
    import math
    pos, bone, names = [], [], ['root', 'pelvis', 'spine_03', 'neck_01', 'head', 'thigh_l', 'calf_l', 'foot_l', 'ball_l',
                                'thigh_r', 'calf_r', 'foot_r', 'indextoe_01_r', 'upperarm_l', 'lowerarm_twist_01_l', 'hand_l',
                                'upperarm_r', 'lowerarm_twist_01_r', 'hand_r']
    b = names.index

    def ring(cx, cy, z, r, which, n=12):
        for k in range(n):
            a = 2 * math.pi * k / n
            pos.append([cx + r * math.cos(a), cy + r * math.sin(a), z])
            bone.append(b(which))
    for side, sx in (('l', 9.0), ('r', -9.0)):
        for z in range(0, 9, 2):
            ring(sx, 4.0, z, 4.5, 'foot_' + side)
            ring(sx, 13.0, min(z, 4), 3.5, 'ball_l' if side == 'l' else 'indextoe_01_r')     # a toe bone with a finger's word in it
        for z in range(10, 48, 3):
            ring(sx, 0.0, z, 5.0, 'calf_' + side)
        for z in range(48, 90, 3):
            ring(sx, 0.0, z, 7.5, 'thigh_' + side)
        for i in range(0, 60, 3):                      # the arm, down and out from the shoulder at x = 20
            x, z = sx / 9.0 * (20.0 + 0.4 * i), 140.0 - 0.9 * i
            which = ('upperarm_' if i < 28 else 'lowerarm_twist_01_' if i < 54 else 'hand_') + side
            for k in range(8):
                a = 2 * math.pi * k / 8
                pos.append([x, 3.5 * math.cos(a), z + 3.5 * math.sin(a)])
                bone.append(b(which))
    trunk_rows = []
    for z in range(90, 104, 3):
        trunk_rows.append(len(pos))
        ring(0.0, 0.0, z, 17.0, 'pelvis', 40)
    for z in range(104, 146, 3):
        trunk_rows.append(len(pos))
        ring(0.0, 0.0, z, 16.0, 'spine_03', 40)
    tris = []
    for row in range(len(trunk_rows) - 1):
        a0, b0 = trunk_rows[row], trunk_rows[row + 1]
        for k in range(40):
            a, a2, b, b2 = a0 + k, a0 + (k + 1) % 40, b0 + k, b0 + (k + 1) % 40
            tris += [(a, a2, b), (a2, b2, b)]
    return pos, bone, names, tris


def toy_head():
    """The part of a MetaHuman's head mesh that matters to a tailor: the neck, and the upper chest and
    shoulders that fill the opening at the top of the body, with a collarbone standing proud in front."""
    import math
    pts = []
    for z in range(140, 161):
        for k in range(24):
            a = 2 * math.pi * k / 24
            pts.append([5.5 * math.cos(a), -2.0 + 5.5 * math.sin(a), float(z)])
    for r in range(6, 17):
        for k in range(48):
            a = 2 * math.pi * k / 48
            bone = 1.5 if (math.sin(a) > 0.5 and 9 <= r <= 11) else 0.0
            pts.append([r * math.cos(a), r * math.sin(a), 141.0 + 3.0 * (16 - r) / 10.0 + bone])
    for z in range(144, 156):                          # the throat leans forward and up to the chin: a wall, not ground
        for x in (-2, -1, 0, 1, 2):
            pts.append([float(x), 4.0 + (z - 144) * 0.2, float(z)])
    return pts


def tailor(world, u, hair_on_figure=True, head=True):
    """Adds to the stand-in what tailor_characters.py asks of Geometry Script, on the toy body."""
    pos0, bone0, names, tris0 = toy_body()
    written = {}

    class DM(object):
        def __init__(self):
            self.pos, self.bone, self.alive, self.added, self.tris = [], [], [], [], []
    u.DynamicMesh = DM

    class AU(object):
        @staticmethod
        def copy_mesh_from_skeletal_mesh(mesh, dm, opts, lod):
            if 'Face' in mesh.path:
                if not head:
                    raise Exception('no head mesh to read')
                dm.pos = toy_head()
                dm.bone, dm.alive = [None] * len(dm.pos), [True] * len(dm.pos)
                return dm, 'ok'
            dm.pos, dm.bone, dm.alive = [list(p) for p in pos0], list(bone0), [True] * len(pos0)
            return dm, 'ok'

        @staticmethod
        def copy_mesh_to_skeletal_mesh(dm, mesh, opts, lod):
            written[mesh.path] = dm
            return dm, 'ok'
    u.GeometryScript_AssetUtils = AU

    class NA(object):
        @staticmethod
        def create_new_skeletal_mesh_asset_from_mesh(dm, skeleton, path, opts):
            written[path] = dm
            world.created.add(path)
            return fu.FakeMesh(path), 'ok'
    u.GeometryScript_NewAssetUtils = NA

    class MQ(object):
        @staticmethod
        def get_all_vertex_positions(dm, skip):
            return dm, [fu.Vector(*p) for p in dm.pos], False

        @staticmethod
        def get_all_triangle_indices(dm, skip):
            return dm, [fu.Vector(*t) for t in tris0], False
    u.GeometryScript_MeshQueries = MQ

    class LI(object):
        convert_vector_list_to_array = staticmethod(lambda l: l)
        convert_array_to_vector_list = staticmethod(lambda a: list(a))
        convert_array_to_index_list = staticmethod(lambda a, kind=None: list(a))
        convert_triangle_list_to_array = staticmethod(lambda l: l)
        convert_array_to_triangle_list = staticmethod(lambda a: list(a))
        convert_index_list_to_array = staticmethod(lambda l: l)
    u.GeometryScript_List = LI

    class Info(object):
        def __init__(self, i, n):
            self.d = {'index': i, 'name': n}

        def get_editor_property(self, k):
            return self.d[k]

    class BW(object):
        @staticmethod
        def get_all_bones_info(dm):
            return dm, [Info(i, n) for i, n in enumerate(names)]

        @staticmethod
        def get_vertex_bone_weights(dm, i):
            return dm, [dm.bone[i]], True

        @staticmethod
        def set_vertex_bone_weights(dm, i, w):
            dm.bone[i] = w[0]
            return dm, True

        @staticmethod
        def get_largest_vertex_bone_weight(dm, i):
            w = Info(0, '')
            w.d = {'bone_index': dm.bone[i], 'weight': 1.0}
            return dm, w, True
    u.GeometryScript_BoneWeights = BW

    class ME(object):
        @staticmethod
        def set_all_mesh_vertex_positions(dm, vlist):
            assert len(vlist) == len(dm.pos), 'one position per point, before anything is deleted'
            dm.pos = [[v.x, v.y, v.z] for v in vlist]

        @staticmethod
        def add_vertices_to_mesh(dm, vlist):
            ids = list(range(len(dm.pos), len(dm.pos) + len(vlist)))
            dm.pos += [[v.x, v.y, v.z] for v in vlist]
            dm.bone += [None] * len(vlist)
            dm.alive += [True] * len(vlist)
            dm.added += ids
            return dm, ids

        @staticmethod
        def add_triangles_to_mesh(dm, tl):
            dm.tris += [(int(t.x), int(t.y), int(t.z)) for t in tl]
            return dm, []

        @staticmethod
        def delete_vertices_from_mesh(dm, idx):
            for i in idx:
                dm.alive[i] = False
            return dm, len(idx)
    u.GeometryScript_MeshEdits = ME
    u.GeometryScript_Normals = None
    del u.GeometryScript_Normals
    u.IntVector = fu.Vector
    u.SkeletalMeshActor = type('SkeletalMeshActor', (), {'_kind': 'SkeletalMeshActor'})
    from unittest.mock import MagicMock
    def new_asset(n, folder, cls, factory):
        world.created.add(folder.rstrip('/') + '/' + n)
        return MagicMock()
    u.AssetToolsHelpers.get_asset_tools = lambda: MagicMock(create_asset=new_asset)
    notes = {}
    where = lambda a: getattr(a, 'path', None) or id(a)
    u.EditorAssetLibrary.set_metadata_tag = staticmethod(lambda a, k, v: notes.__setitem__((where(a), k), v))
    u.EditorAssetLibrary.get_metadata_tag = staticmethod(lambda a, k: notes.get((where(a), k), ''))
    eas = u.get_editor_subsystem(u.EditorActorSubsystem)
    plain = eas.spawn_actor_from_class

    class Part(object):
        def __init__(self, n):
            self.n, self.visible, self.props, self.mats, self.leader = n, True, {}, {}, None

        def get_name(self):
            return self.n

        def set_visibility(self, v, children):
            self.visible = v

        def set_hidden_in_game(self, v, children):
            pass

        def get_editor_property(self, k):
            if k == 'skeletal_mesh_asset' and k not in self.props:
                return fu.FakeMesh('/Game/x/SKM_%s' % self.n)
            return self.props.get(k)

        def set_editor_property(self, k, v):
            self.props[k] = v

        def get_num_materials(self):
            return 1

        def set_forced_lod(self, n):
            self.props['forced_lod'] = n

        def set_material(self, i, m):
            self.mats[i] = m

        def set_leader_pose_component(self, c):
            self.leader = c

        def set_animation_mode(self, m):
            self.props['mode'] = m

    def spawn(cls, loc, rot=None):
        a = plain(cls, loc, rot)
        a.skeletal_mesh_component = Part('SkeletalMeshComponent0')
        a.set_actor_enable_collision = lambda v: a.props.__setitem__('collision', v)
        a.attach_to_component = lambda comp, *k: setattr(a, 'parent', comp)
        return a
    eas.spawn_actor_from_class = spawn
    for a in world.actors:
        if a.label.startswith('MH_'):
            body = Part('Body')
            body.props['animation_data'] = 'the idle'
            a.components = [body, Part('Face'), Part('Outfits_DefaultGarment'), Part('Hair')]
            a.get_components_by_class = lambda cls, a=a: list(a.components)
    return written, [pos0, bone0, names, tris0]


def run_tailor(world, u, **switches):
    return json.loads(fu.run(world, [VALUES, T + 'tailor_characters.py'], extra=dict(switches, unreal=u)))


def dressed():
    w = fu.World('none')
    u, made, calls = creator(w)
    parlor(w, u)
    run_place(w, u)
    written, toy = tailor(w, u)
    return w, u, written, toy


def kept(dm, toy, bone_word):
    names = toy[2]
    return [dm.pos[i] for i in range(len(dm.pos)) if dm.alive[i] and dm.bone[i] is not None and i not in dm.added and bone_word in names[dm.bone[i]]]


def test_the_men_get_a_shirt_tie_trousers_an_open_jacket_and_shoes_cut_from_their_own_body():
    w, u, written, toy = dressed()
    r = run_tailor(w, u)
    assert not r['warnings'], r['warnings']
    assert sorted(r['made']['Nico']) == ['Jacket', 'Shirt', 'Shoes', 'Tie', 'Trousers'] and sorted(r['made']['Lucia']) == ['Slippers', 'Trousers', 'Tunic']
    base = '/Game/Nocturne/Characters/Clothes/Enzo/SKM_Enzo_'
    jacket, shirt, tie, trousers, shoes = (written[base + n] for n in ('Jacket', 'Shirt', 'Tie', 'Trousers', 'Shoes'))
    far = lambda p: (p[0] ** 2 + p[1] ** 2) ** 0.5
    chest = lambda dm, front: [p for p in kept(dm, toy, 'spine') if 128 < p[2] < 140 and abs(p[0]) < 3.5 and (p[1] > 0) == front]
    out = lambda dm: max(far(p) for p in kept(dm, toy, 'spine') if 110 < p[2] < 120)
    # nothing made covers a hand, and trousers leave the feet to the shoes
    for dm in (jacket, shirt, tie, trousers, shoes):
        assert not kept(dm, toy, 'hand')
    assert not kept(trousers, toy, 'foot') and not kept(trousers, toy, 'spine') and kept(trousers, toy, 'calf') and kept(trousers, toy, 'pelvis')
    assert kept(shoes, toy, 'ball') and kept(shoes, toy, 'indextoe') and not kept(shoes, toy, 'thigh'), 'no bare toe: indextoe is a toe, not a finger'
    # the shirt cuff shows below the jacket sleeve; the tie has no sleeves
    low = lambda dm: min(p[2] for p in kept(dm, toy, 'lowerarm'))
    assert low(shirt) < low(jacket) and not kept(tie, toy, 'upperarm')
    # the body is open at the top; each top is closed over the shoulders in to the neck, the shirt with a
    # collar band standing on it (Nico stood with his collarbones bare from shoulder to shoulder)
    assert r['body']['Enzo']['neck_opening_edges'] == 40
    grown = lambda dm: [dm.pos[i] for i in dm.added]
    assert len(grown(shirt)) == 40 * 7 and len(shirt.tris) == 40 * 2 * 7
    assert max(p[2] for p in grown(shirt)) > 143.0 + 3.5, 'a collar band above the shoulder line'
    ring, band = grown(shirt)[5::7], grown(shirt)[6::7]
    assert max((p[0] ** 2 + (p[1] + 2.0) ** 2) ** 0.5 for p in ring + band) < 9.5, 'which closes in round the neck'
    # the cloth is laid over the head's mesh, which holds the neck and collarbones: none of that skin stands
    # above the cloth beside it (a crescent of skin showed at Nico's throat), and the band clears the neck
    near = lambda q, pts: [p for p in pts if abs(p[0] - q[0]) < 1.7 and abs(p[1] - q[1]) < 1.7]
    chest_skin = [q for q in toy_head() if far(q) > 8.0 and q[2] < 146.0]
    assert r['body']['Enzo']['head_points_near_the_neck'] > 500
    for q in chest_skin:
        cloth = near(q, grown(shirt))
        assert not cloth or max(p[2] for p in cloth) > q[2], q
    assert min(((p[0]) ** 2 + (p[1] + 2.0) ** 2) ** 0.5 for p in ring + band) > 5.5 + 0.4, 'no neck through the collar'
    assert max(p[2] for p in grown(shirt)) <= 144.0 + 0.4 + 3.0 + 1e-6 and max(p[2] for p in grown(jacket)) <= 144.0 + 2.6 + 1.5 + 1e-6 and max(p[2] for p in grown(jacket)[5::6]) <= 144.0 + 1.5 + 1e-6, \
        'a collar has a level top at the height of the nape: the throat is a wall, and cloth laid to its top stood as a cone over Lucia\'s mouth'
    spread = [((p[0]) ** 2 + (p[1] + 2.0) ** 2) ** 0.5 for p in band]
    assert max(spread) - min(spread) < 3.0, 'a round band, a little fuller round the throat'
    a, b, c = next(t for t in shirt.tris if sum(1 for i in t if i in shirt.added) == 1)
    body_way = [t for t in toy[3] if a in t and b in t][0]
    assert (body_way.index(a) + 1) % 3 != body_way.index(b), 'and faces the same side as the body it grew from'
    assert all(shirt.bone[i] == toy[2].index('spine_03') for i in shirt.added), 'and moves with the chest it grew from'
    assert 0 < len(grown(jacket)) < len(grown(shirt)) and not [p for p in grown(jacket) if abs(p[0]) < 2.0 and p[1] > 0], 'the jacket\'s stays open in front'
    assert max(p[2] for p in grown(jacket)[5::6]) < max(p[2] for p in grown(shirt)) - 1.0, 'and has no stand: a centimetre of shirt collar shows above it'
    assert grown(tie) and all(p[1] > 0 and abs(p[0]) < 3.5 for p in grown(tie)), 'the tie runs up to the collar'
    # the lapel is painted into the jacket's cloth, beside the V as it was cut (three times a lapel of cloth
    # read as ragged braces): the numbers the material is made from, and the jacket wears that material
    line = r['made']['Enzo']['Jacket']['lapel']
    assert line['button'] == 84.0 + 13.0 and line['button'] + 25 < line['top'] < 143.0 and line['width'] == 6.5
    assert 0.1 < line['slope'] < 0.6, 'the V\'s edge leans out as it rises'
    assert line['left'][:2] in ([1.0, 0.0], [-1.0, 0.0]) and line['fwd'][:2] == [0.0, 1.0] and abs(line['mid_left']) < 0.5
    assert 'lapel painted in' in r['worn']['Enzo']['Jacket'] and 'lapel' not in r['made']['Enzo']['Shirt']
    paints = [x for x in w.created if 'M_Cloth_JacketWhite_Enzo_L' in x]
    assert len(paints) == 1, sorted(w.created)
    # the jacket stands open in front in a V and the shirt and tie show in it; the back is whole
    assert chest(shirt, True) and chest(tie, True) and not chest(jacket, True)
    assert chest(jacket, False) and not chest(tie, False), 'the back of the jacket is closed, and a tie has no back'
    assert max(abs(p[0]) for p in kept(tie, toy, 'spine')) < 3.5, 'a narrow tie of 1962'
    assert 84.0 + 5.0 <= min(p[2] for p in kept(tie, toy, 'spine') + kept(tie, toy, 'pelvis')) < 84.0 + 8.0, 'it runs down to the waistband'
    low_v = [p for p in kept(jacket, toy, 'pelvis') if 97 < p[2] < 101 and abs(p[0]) < 3.5 and p[1] > 0]
    assert low_v, 'at the button the jacket is closed nearly to the middle'
    front = [p for p in kept(jacket, toy, 'spine') + kept(jacket, toy, 'pelvis') if p[1] > 0 and p[2] > 84.0 + 13.0]
    assert front and min(abs(p[0]) for p in front) > 0.25, \
        'no point of the jacket stays on the middle line above the button: the triangles across it closed the front and the jacket read as a smock'
    edges = sorted(set(round(abs(p[0]), 3) for p in kept(tie, toy, 'spine') if p[1] > 0 and abs(p[0]) > 2.0))
    assert edges == [2.4], 'the tie is one width all the way down, its edges straight'
    # each layer stands off the one under it, and none stands far off the body
    # (measured at the front, where the tie is: Enzo's trunk is taken in there to a man's line, BODY_TRIM, so the
    # front of him is no longer the widest of him and a measure taken all the way round would compare front with side)
    front_of = lambda dm, wide: max(p[1] for p in kept(dm, toy, 'spine') if 110 < p[2] < 120 and abs(p[0]) < wide)
    assert front_of(jacket, 8.0) > front_of(tie, 3.5) + 0.5 > front_of(shirt, 3.5) + 0.9 > 13.0 + 1.2 and out(jacket) < 16.0 + 3.3
    # a hem is a level line, and the skirt of the jacket hangs round both thighs as one cloth
    hem = 84.0 - 7.0
    skirt = kept(jacket, toy, 'thigh')
    assert len([p for p in skirt if abs(p[2] - hem) < 1e-6]) >= 12 and min(p[2] for p in skirt) == hem
    assert min(far(p) for p in skirt) > 8.5, 'no cloth between the legs: it hangs from the outside of the thighs'
    # the soles stay on the floor
    assert min(p[2] for p in kept(shoes, toy, 'foot')) == 0.0
    assert r['check']['Enzo'] == {'body_points_left_bare': {}, 'cloth_points_inside_the_body': {}}
    assert r['how']['Enzo Jacket'].startswith('a copy of the body mesh'), 'the body\'s own bones, not the shared skeleton\'s'
    assert V['CLOTHS']['ShirtWhite'][0] != V['CLOTHS']['JacketWhite'][0], 'two whites were one under the lamps'


def test_without_the_head_mesh_the_collar_is_laid_by_rule_and_the_report_says_so():
    w = fu.World('none')
    u, made, calls = creator(w)
    parlor(w, u)
    run_place(w, u)
    written, toy = tailor(w, u, head=False)
    r = run_tailor(w, u, ONLY='Nico')
    assert sorted(r['made']['Nico']) == ['Jacket', 'Shirt', 'Shoes', 'Tie', 'Trousers']
    assert r['body']['Nico']['head_points_near_the_neck'] == 0 and r['made']['Nico']['Shirt']['shoulder_and_collar_points'] == 40 * 7
    assert [x for x in r['warnings'] if 'head mesh was not read' in x] and [x for x in r['warnings'] if 'read the head mesh' in x]


def test_lucia_wears_evening_pyjamas_wide_at_the_hem_and_the_legs_do_not_meet():
    w, u, written, toy = dressed()
    run_tailor(w, u, ONLY='Lucia')
    base = '/Game/Nocturne/Characters/Clothes/Lucia/SKM_Lucia_'
    trousers, tunic = written[base + 'Trousers'], written[base + 'Tunic']
    hem = [p for p in kept(trousers, toy, 'calf') if p[2] < 14]
    knee = [p for p in kept(trousers, toy, 'calf') if p[2] > 44]
    wide = lambda pts: max(abs(p[0]) for p in pts) - min(abs(p[0]) for p in pts)
    assert wide(hem) > wide(knee) + 6.0, 'palazzo: the leg widens from the knee down'
    assert min(abs(p[0]) for p in hem) > 0.5, 'the two legs never cross the middle'
    # the sleeve stops above the elbow, the tunic ends at the hip and is not open in front
    assert not kept(tunic, toy, 'lowerarm') and kept(tunic, toy, 'upperarm')
    assert 60 < min(p[2] for p in kept(tunic, toy, 'thigh')) < 75
    assert [p for p in kept(tunic, toy, 'spine') if abs(p[0]) < 3.5 and p[1] > 0 and p[2] > 128]
    worn = set(c[0] for c in (V['CLOTHS'][p['cloth']] for p in V['OUTFIT']['Lucia']))
    assert worn == {V['MIDNIGHT_BLUE'], V['TUNIC_DUSK']}, 'one blue, lifted on the matt cloth (it read black under the lamps)'
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    assert all(rgb(c)[2] > 1.8 * rgb(c)[0] and rgb(c)[2] > rgb(c)[1] for c in worn) and sum(rgb(V['TUNIC_DUSK'])) > 1.5 * sum(rgb(V['MIDNIGHT_BLUE']))
    assert not [c for c in colours(V['CLOTHS']) if is_red(c)]


def test_made_clothes_hang_on_the_figure_follow_the_body_and_can_be_taken_off():
    w, u, written, toy = dressed()
    r = run_tailor(w, u)
    fig = next(a for a in w.actors if a.label == 'MH_Nico')
    pieces = [a for a in w.actors if a.folder == 'Characters/Clothes' and a.label.startswith('Nico_Clothes_')]
    assert sorted(a.label for a in pieces) == ['Nico_Clothes_Jacket', 'Nico_Clothes_Shirt', 'Nico_Clothes_Shoes', 'Nico_Clothes_Tie', 'Nico_Clothes_Trousers']
    for a in pieces:
        c = a.skeletal_mesh_component
        assert a.parent is fig.components[0] and c.leader is fig.components[0] and c.props['animation_data'] == 'the idle'
        assert a.props['collision'] is False and c.mats, 'no cloth stops the detective\'s aim, and every piece has its cloth'
    assert r['worn']['Nico']['Jacket'][-2:] == ['follows the Body', 'plays the Body\'s idle']
    # the Creator's T-shirt is hidden, the hair is not
    parts = {c.n: c.visible for c in fig.components}
    assert parts == {'Body': True, 'Face': True, 'Outfits_DefaultGarment': False, 'Hair': True} and r['hidden']['Nico'] == ['Outfits_DefaultGarment']
    # a second run replaces; the meshes are written again in place
    before = len(w.actors)
    run_tailor(w, u)
    assert len(w.actors) == before
    # placing a person again takes their clothes with the old figure, and leaves the others'
    run_place(w, u, ONLY='Nico')
    left = sorted(set(a.label.split('_')[0] for a in w.actors if a.folder == 'Characters/Clothes'))
    assert left == ['Enzo', 'Lucia']
    tailor(w, u)
    r = run_tailor(w, u, UNDO=True)
    assert not [a for a in w.actors if a.folder == 'Characters/Clothes']
    assert next(a for a in w.actors if a.label == 'MH_Enzo').components[2].visible is True


def test_the_tailor_says_what_is_missing_and_makes_nothing_by_halves():
    w, u, written, toy = dressed()
    del u.GeometryScript_MeshEdits                    # the plug-in is not switched on
    r = run_tailor(w, u)
    assert not written and any('Geometry Script is not loaded' in x for x in r['warnings'])
    assert not [a for a in w.actors if a.folder == 'Characters/Clothes']
    w2 = fu.World('none')
    u2, made2, calls2 = creator(w2)
    parlor(w2, u2)
    r = run_tailor(w2, u2)
    assert any('place_characters.py first' in x for x in r['warnings']), 'no figure, no clothes'
    # bones named in a way nobody expected: said, with nothing made and the T-shirt left on
    w3, u3, written3, toy3 = dressed()
    toy3[2][:] = ['b%d' % i for i in range(len(toy3[2]))]
    r = run_tailor(w3, u3)
    assert not written3 and any('bones are not named as expected' in x for x in r['warnings'])
    assert r['body']['Enzo']['bones_seen'][:2] == ['b0', 'b1'], 'the names are in the report, to mend PARTS from'
    # a run that fails after a good one does not leave the person in nothing: the old pieces go, the T-shirt returns
    w4, u4, written4, toy4 = dressed()
    run_tailor(w4, u4, ONLY='Enzo')
    enzo = next(a for a in w4.actors if a.label == 'MH_Enzo')
    assert enzo.components[2].visible is False
    toy4[2][:] = ['b%d' % i for i in range(len(toy4[2]))]
    r = run_tailor(w4, u4, ONLY='Enzo')
    assert enzo.components[2].visible is True and not [a for a in w4.actors if a.label.startswith('Enzo_Clothes_')]
    assert any('left in the Creator' in x for x in r['warnings'])
    assert next(a for a in w3.actors if a.label == 'MH_Enzo').components[2].visible is True


def test_hair_colour_on_a_built_figure_touches_only_the_three_numbers():
    w = fu.World('none')
    u, made, calls = creator(w)
    values = {'hairMelanin': 0.4, 'hairRedness': 0.4, 'WhiteAmount': 0.2, 'MelaninVariation': 0.33, 'WhiteMelinin': 0.44, 'Roughness': 0.5}

    class MI(object):
        def __init__(self, name):
            self.name, self.scalars, self.vectors = name, dict(values), {}

        def get_name(self):
            return self.name
    u.MaterialInstanceConstant = MI
    assets = {'/Game/Nocturne/Characters/Built/Enzo/Grooms/MI_WI_Hair_M_SweptUp': MI('MI_WI_Hair_M_SweptUp'),
              '/Game/Nocturne/Characters/Built/Enzo/Grooms/MI_WI_Eyelashes': MI('MI_WI_Eyelashes'),
              '/Game/Nocturne/Characters/Built/Enzo/Clothing/MI_WI_DefaultGarment_0_Shirt': MI('MI_WI_DefaultGarment_0_Shirt')}
    u.EditorAssetLibrary.list_assets = staticmethod(lambda folder, rec, dirs: [p + '.' + p.split('/')[-1] for p in assets if p.startswith(folder + '/')])
    u.EditorAssetLibrary.save_loaded_asset = staticmethod(lambda a, only_if_is_dirty=True: True)
    u.load_asset = lambda p: assets.get(p)
    mel = u.MaterialEditingLibrary
    mel.get_scalar_parameter_names = lambda a: list(a.scalars)
    mel.get_material_instance_scalar_parameter_value = lambda a, n: a.scalars[str(n)]
    mel.set_material_instance_scalar_parameter_value = lambda a, n, v: a.scalars.__setitem__(str(n), v)
    mel.set_material_instance_vector_parameter_value = lambda a, n, v: a.vectors.__setitem__(str(n), v)
    r = json.loads(fu.run(w, [VALUES, T + 'recolour_built.py'], extra={'unreal': u, 'ONLY': 'Enzo'}))
    hair = assets['/Game/Nocturne/Characters/Built/Enzo/Grooms/MI_WI_Hair_M_SweptUp'].scalars
    assert (hair['hairMelanin'], hair['hairRedness'], hair['WhiteAmount']) == (0.5, 0.0, 0.3)
    assert hair['MelaninVariation'] == 0.33 and hair['WhiteMelinin'] == 0.44 and hair['Roughness'] == 0.5, 'left as Epic set them'
    assert assets['/Game/Nocturne/Characters/Built/Enzo/Grooms/MI_WI_Eyelashes'].scalars == values
    assert sorted(assets['/Game/Nocturne/Characters/Built/Enzo/Clothing/MI_WI_DefaultGarment_0_Shirt'].vectors) == sorted(V['BUILT_CLOTH_PARAMS'])
    assert r['left_alone']['Enzo/MI_WI_Hair_M_SweptUp'] == ['MelaninVariation', 'WhiteMelinin'] and r['cloth'] == {'Enzo': ['MI_WI_DefaultGarment_0_Shirt']}


def test_a_built_person_who_lost_the_note_is_kept_not_copied_afresh():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u)
    nico = mhc(made, 'Nico')
    nico.fields['has_high_resolution_textures'] = True
    nico.rigged = True
    u.EditorAssetLibrary.set_metadata_tag(nico, 'NocturneBase', '')            # the note went missing on the PC
    r = run_build(w, u)
    assert mhc(made, 'Nico') is nico and '/Game/Nocturne/Characters/Nico/MHC_Nico_Blank' not in made
    assert r['based']['Nico'] == 'Mateo' and any('lost its note' in x for x in r['warnings'])


def test_directions_out_of_the_skin_come_from_the_triangles_whichever_way_they_are_wound():
    from unittest.mock import MagicMock
    g = dict(V, unreal=MagicMock())
    exec(compile(read('tools', 'unreal', 'tailor_characters.py').split('# ---------- the engine ----------')[0], 'tailor', 'exec'), g)
    # a square tube round the Z axis, two triangles a side
    ring = [(5.0, 5.0), (-5.0, 5.0), (-5.0, -5.0), (5.0, -5.0)]
    pos = [[x, y, z] for z in (0.0, 10.0) for x, y in ring]
    part = [('shin', 'l')] * len(pos)
    tris = []
    for k in range(4):
        a, b = k, (k + 1) % 4
        tris += [(a, b, a + 4), (b, b + 4, a + 4)]
    for winding in (tris, [(c, b, a) for a, b, c in tris]):
        nrm, how = g['normals'](pos, winding, part)
        nrm = g['facing_out'](pos, nrm, part)
        assert how == 'from the triangles'
        assert all(n[0] * p[0] + n[1] * p[1] > 0 for n, p in zip(nrm, pos)), 'out of the tube, not into it'
    # skin that faces straight up is hardly pushed sideways
    assert g['level_of']([0.0, 0.03, 1.0])[1] < 0.2 and abs(g['level_of']([0.0, 1.0, 0.0])[1] - 1.0) < 1e-9


def test_tailored_people_are_built_bare_and_a_body_with_its_trunk_cut_away_is_named():
    # Nico's first built body had no torso, hips or neck: a build removes the skin under a garment (2026-12-21)
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    for n in ('Lucia', 'Nico', 'Enzo'):
        worn = mhc(made, n).internal_collection.inst.worn()
        assert 'Outfits' not in worn and worn['Hair'].startswith('WI_Hair_'), 'no garment, hair kept'
        assert r['clothes'][n]['emptied'] == ['Outfits']
    assert V['TAILORED'] == V['BUILD_PEOPLE']
    # the tailor, given a body with arms and legs and almost no trunk, says what happened and what to do
    w2, u2, written, toy = dressed()
    pos, bone, names = toy[:3]
    trunk = [i for i, b in enumerate(bone) if names[b] in ('pelvis', 'spine_03', 'neck_01')]
    for i in trunk[5:]:
        bone[i] = names.index('thigh_l')
    r = run_tailor(w2, u2, ONLY='Nico')
    assert not written and any('removed the skin under the Creator' in x and 'TAILORED' in x for x in r['warnings'])
    # and the garment part of the PC's figures, named plainly SkeletalMesh, is known
    assert 'SkeletalMesh' in V['GARMENT_NAMES']


def test_the_cut_checks_itself_for_skin_showing():
    from unittest.mock import MagicMock
    g = dict(V, unreal=MagicMock())
    exec(compile(read('tools', 'unreal', 'tailor_characters.py').split('# ---------- the engine ----------')[0], 'tailor', 'exec'), g)
    pos, bone, names, tris0 = toy_body()
    part = [g['part_of'](names[b]) for b in bone]
    m, why = g['measure'](pos, part)
    nrm, how = g['normals'](pos, [], part)
    men = V['OUTFIT']['Nico']
    cuts = [(p,) + g['cut'](p, pos, nrm, part, m) for p in men]
    assert g['showing'](cuts, pos, nrm, part, m) == ({}, {})
    # without the trousers the legs and hips are bare, and it says so
    bare, inside = g['showing']([c for c in cuts if c[0]['name'] != 'Trousers'], pos, nrm, part, m)
    assert bare.get('shin', 0) > 100 and bare.get('thigh', 0) > 50 and not inside
    # directions that point into the body put the cloth inside it, and it says so
    wrong = [[-c for c in n] for n in nrm]
    cuts = [(p,) + g['cut'](p, pos, wrong, part, m) for p in men]
    bare, inside = g['showing'](cuts, pos, nrm, part, m)
    assert inside.get('Shirt', 0) > 200 and inside.get('Trousers', 0) > 200
    # the ankle is the foot's, not dragged to the floor by the toes' many points
    assert 6.0 <= m['ankle'] - m['floor'] <= 9.0


def test_the_bare_build_keeps_the_hair():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, STEPS=('base',))
    r = run_build(w, u, ONLY='Nico', STEPS=('clothes',))
    worn = mhc(made, 'Nico').internal_collection.inst.worn()
    assert 'Outfits' not in worn and worn['Hair'] == r['hair']['Nico']['worn']['Hair'] and worn['Hair'].startswith('WI_Hair_')


def test_a_piece_is_ironed_but_its_edges_stay_and_it_never_sinks_into_the_skin():
    from unittest.mock import MagicMock
    import math
    g = dict(V, unreal=MagicMock())
    exec(compile(read('tools', 'unreal', 'tailor_characters.py').split('# ---------- the engine ----------')[0], 'tailor', 'exec'), g)
    # a tube of skin, radius 10, and cloth 2 cm off it with a rib every other ring (a lumpy jacket)
    n, rows = 24, 12
    pos, nrm, new, tris = [], [], [], []
    for r in range(rows):
        for k in range(n):
            a = 2 * math.pi * k / n
            pos.append([10 * math.cos(a), 10 * math.sin(a), 3.0 * r])
            nrm.append([math.cos(a), math.sin(a), 0.0])
            out = 12.0 + (1.5 if r % 2 else 0.0)
            new.append([out * math.cos(a), out * math.sin(a), 3.0 * r])
    for r in range(rows - 1):
        for k in range(n):
            a0, a1, b0, b1 = r * n + k, r * n + (k + 1) % n, (r + 1) * n + k, (r + 1) * n + (k + 1) % n
            tris += [(a0, a1, b0), (a1, b1, b0)]
    keep = [i >= n for i in range(len(pos))]             # the lowest ring is cut away: the next one is a hem
    far = lambda p: math.hypot(p[0], p[1])
    ironed = g['relax']({'off': 2.0, 'smooth': 12}, pos, new, keep, nrm, tris)
    rough = lambda pts: max(far(pts[r * n]) for r in range(3, rows - 2)) - min(far(pts[r * n]) for r in range(3, rows - 2))
    assert rough(new) == 1.5 and rough(ironed) < 0.3, 'the ribs are gone'
    assert ironed[n] == new[n], 'the hem stays where the cut put it'
    assert min(far(ironed[i]) for i in range(n, len(pos))) >= 10.0 + 0.7 * 2.0 - 1e-6, 'and no point comes closer to the skin than most of its thickness'
    assert g['relax']({'off': 2.0}, pos, new, keep, nrm, tris) is new, 'a piece that asks for no ironing is not touched'


def test_cloth_hangs_across_a_hollow_and_the_skin_step_only_reports_and_borrows():
    from unittest.mock import MagicMock
    g = dict(V, unreal=MagicMock())
    exec(compile(read('tools', 'unreal', 'tailor_characters.py').split('# ---------- the engine ----------')[0], 'tailor', 'exec'), g)
    # a chest with a groove down the middle of the front: the taut outline bridges it
    import math
    ring = []
    for k in range(40):
        a = 2 * math.pi * k / 40
        r = 15.0 - (6.0 if abs(a - math.pi / 2) < 0.3 else 0.0)          # the groove faces +Y
        ring.append((r * math.cos(a), r * math.sin(a)))
    outline = g['hull'](ring)
    assert abs(g['reach']([0.0, 0.0], [0.0, 1.0], outline) - 15.0) < 0.8, 'bridged (a chord across it), not followed 6 cm in'
    assert abs(g['reach']([0.0, 0.0], [1.0, 0.0], outline) - 15.0) < 1e-6
    # the skin step: no age control exists, so it lists the presets' numbers and borrows the one asked for
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u)

    def skin_of(asset, face):
        asset.fields['skin_settings'] = Rec(skin=Rec(face_texture_index=face, body_texture_index=1, roughness=0.5, u=0.3, v=0.4))
    for i, (path, asset) in enumerate(sorted(made.items())):
        skin_of(asset, i)
    etta = made[PRESET_ROOT + 'Etta'].fields['skin_settings'].skin.face_texture_index
    lucia = mhc(made, 'Lucia')
    was = lucia.fields['skin_settings'].skin.face_texture_index
    del calls[:]
    r = run_build(w, u, STEPS=('skin',))
    assert r['skin_of_presets']['Etta']['face_texture_index'] == etta and len(r['skin_of_presets']) == 29
    assert r['skin']['Lucia']['was']['face_texture_index'] == was and r['skin']['Lucia']['set'] == {'face_texture_index': etta}
    assert [c for c in calls if c.startswith('skin')] == ['skin %d' % etta] and 'REQUEST_TEXTURES' in r['skin']['Lucia']['then']
    assert r['skin']['Enzo']['set'] == 'nothing to change' and r['skin']['Nico']['set'] == 'nothing to change'
    assert 'skin' not in read('tools', 'unreal', 'character_values.py').split("else ('base'")[1].split('\n')[0], 'never in a plain run'

if __name__ == '__main__':
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
                print('PASS', name)
            except Exception as e:
                fails += 1
                print('FAIL', name, '-', repr(e)[:300])
    sys.exit(1 if fails else 0)
