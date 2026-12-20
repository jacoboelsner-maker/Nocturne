"""Dry-run checks for the people: the look and wardrobe table, and the four editor scripts.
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
    def __init__(self, key):
        self.key = key

    def get_editor_property(self, k):
        return {'item': self.key}[k]


SLOTS = ['Hair', 'Eyebrows', 'Beards', 'Mustaches', 'Top Garment', 'Bottom Garment', 'Shoes']
GROOMS = ['Hair_S_Updo', 'Hair_M_SweptBack', 'Hair_S_WavyTop', 'Hair_L_Braids', 'Hair_S_Buzz', 'Eyebrows_M_Thick', 'Beards_Full']
GARMENTS = ['Top_CrewSweater', 'Top_Hoodie', 'Top_SleevelessTurtleneck', 'Bottom_SlimJeans', 'Bottom_Shorts', 'Shoes_Oxfords', 'Shoes_Sneakers', 'Shoes_Flats']
ITEM_PARAMS = {'Hair': [('Melanin', 0.5), ('Redness', 0.5), ('Whiteness', 0.3), ('Roughness', 0.5), ('DyeColor', '#123456'), ('UseDye', True)],
               'Eyebrows': [('Melanin', 0.5)],
               'Top Garment': [('PrimaryColor', '#444444'), ('ShirtColor', '#555555'), ('ShowLogo', True), ('Roughness', 0.8)],
               'Bottom Garment': [('PantsColor', '#224488')], 'Shoes': [('ShoeColor', '#663311'), ('SoleColor', '#FFFFFF')]}
WARDROBE_ROOT = '/MetaHumanCharacter/Optional/Wardrobe/'
PRESET_ROOT = '/MetaHumanCharacter/Optional/Presets/'


def slot_of(item):
    n = item.split('/')[-1]
    return {'Hair': 'Hair', 'Eyebrows': 'Eyebrows', 'Beards': 'Beards', 'Top': 'Top Garment', 'Bottom': 'Bottom Garment', 'Shoes': 'Shoes'}[n.split('_')[0]]


class Coll(object):
    def __init__(self, wearing):
        self.keys = {}                       # item path -> Key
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
        return list(SLOTS)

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
        self.coll, self.sel, self.assembled = coll, {}, False

    def set_single_slot_selection(self, slot, key):
        if key.item is None:
            self.sel.pop(str(slot), None)
        else:
            self.sel[str(slot)] = key

    def get_instance_parameter_item_paths(self):
        # parameters exist only after a preview assembly; the empty path is the collection itself
        return [Path(Key())] + [Path(k) for k in self.sel.values()] if self.assembled else []

    def get_instance_parameters(self, path):
        return list(getattr(path.key, 'params', []))

    def worn(self):
        return {slot: k.item.split('/')[-1] for slot, k in self.sel.items()}

    def params(self, slot):
        return {p.name: p.value for p in self.sel[slot].params}


def creator(world, presets=('Vivian', 'Irene', 'Valerie', 'Emanuel', 'Ettore', 'Vincent', 'Oskar', 'Wallace', 'Cooper'),
            with_concealer=True, old_assets=(), ready=True):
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
            internal_collection=Coll([WARDROBE_ROOT + w for w in wearing]), fixed_body_type=False)
        ch.locked.update(('internal_collection', 'fixed_body_type'))
        r = __import__('random').Random(seed)
        ch.__dict__.update(coeffs=[r.uniform(-1, 1) for _ in range(40)], rigged=False, textures=False, editing=False,
                           body=[Rec(name=n, min_measurement=lo, max_measurement=hi, target_measurement=(lo + hi) / 2, is_active=False)
                                 for n, lo, hi in (('Height', 150.0, 200.0), ('Bust', 70.0, 130.0), ('Chest', 70.0, 130.0),
                                                   ('Waist', 55.0, 120.0), ('Hips', 75.0, 130.0), ('Shoulder Width', 34.0, 56.0))])
        for c in ch.body:
            c.locked.update(('name', 'min_measurement', 'max_measurement'))
        return ch

    for i, n in enumerate(presets):
        made[PRESET_ROOT + n] = new_char(100 + i, ('Hair_L_Braids', 'Beards_Full', 'Top_Hoodie', 'Bottom_Shorts', 'Shoes_Sneakers'))
    for n in old_assets:
        made['/Game/Nocturne/Characters/%s/MHC_%s' % (n, n)] = new_char(7)
        made['/Game/Nocturne/Characters/%s/MHC_%s' % (n, n)].rigged = True
    items = [WARDROBE_ROOT + n for n in GROOMS + GARMENTS]

    def data(path, cls):
        d = fu.MagicMock()
        d.package_name, d.asset_class_path.asset_name = path, cls
        return d

    def registry():
        return ([data(p, 'MetaHumanCharacter') for p in made] + [data(p, 'MetaHumanWardrobeItem') for p in items] +
                [data(p, 'Blueprint') for p in sorted(world.created) if '/Built/' in p])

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

        def assemble_for_preview(self, ch):
            ch.internal_collection.inst.assembled = True

        def request_texture_sources(self, ch, params):
            ch.textures = True
            calls.append('textures')

        def request_auto_rigging(self, ch, params):
            ch.rigged = True
            calls.append('rig')

        def can_build_meta_human(self, ch, log_error=False):
            return ready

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
    assert r['based'] == {'Lucia': 'Vivian', 'Nico': 'Emanuel', 'Enzo': 'Oskar'}
    for n in ('Lucia', 'Nico', 'Enzo'):
        assert '/Game/Nocturne/Characters/%s/MHC_%s_Blank' % (n, n) in made, 'nothing is deleted'
    assert '/Game/Nocturne/Characters/Arturo/MHC_Arturo_Blank' not in made, 'Arturo is under the sheet (D23): not touched'
    assert not [c for c in calls if c in ('textures', 'rig', 'build')] and r['cloud'] == [] and r['built'] == {}
    assert not r['missed'] and not r['warnings'] and not r['choose'], r
    assert r['switches']['BUILD'] is False
    # a second run finds them, copies nothing, and does not move the faces again
    before = {n: list(mhc(made, n).coeffs) for n in ('Lucia', 'Nico', 'Enzo')}
    n_assets = len(made)
    r2 = run_build(w, u)
    assert r2['made'] == [] and len(r2['found']) == 3 and len(made) == n_assets
    assert all(v == 'already applied' for v in r2['face'].values())
    assert {n: list(mhc(made, n).coeffs) for n in before} == before


def test_no_two_faces_are_alike_and_none_is_a_preset_as_it_comes():
    def faces():
        w = fu.World('none')
        u, made, calls = creator(w)
        run_build(w, u)
        return made
    made = faces()
    got = {n: mhc(made, n).coeffs for n in ('Lucia', 'Nico', 'Enzo')}
    presets = [c.coeffs for p, c in made.items() if p.startswith(PRESET_ROOT)]
    for n, c in got.items():
        assert all(c != p for p in presets), '%s is a preset as it comes (STYLE.md section 6)' % n
    assert got['Lucia'] != got['Nico'] != got['Enzo']
    # the face depends on the recipe alone
    again = faces()
    assert all(mhc(again, n).coeffs == got[n] for n in got)
    # most of the face is still the base preset: the shares toward the others and the variation are small
    base = made[PRESET_ROOT + 'Vivian'].coeffs
    other = made[PRESET_ROOT + 'Oskar'].coeffs
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5
    assert dist(got['Lucia'], base) < 0.6 * dist(got['Lucia'], other)


def test_a_rig_made_for_the_old_face_is_removed_once_and_the_report_says_what_to_redo():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, ONLY='Nico')
    mhc(made, 'Nico').rigged = True                       # the rig comes back from Epic
    r = run_build(w, u, ONLY='Nico')
    assert mhc(made, 'Nico').rigged, 'a second run with the same recipe must not throw the rig away'
    r = run_build(w, u, ONLY='Nico', FORCE=True)
    assert not mhc(made, 'Nico').rigged and 'REQUEST_RIG' in r['face']['Nico']['then']


def test_when_no_named_preset_is_installed_the_script_asks_and_harms_nothing():
    w = fu.World('none')
    u, made, calls = creator(w, presets=('Ada', 'Bo'), old_assets=('Lucia',))
    r = run_build(w, u)
    assert len(r['choose']) == 3 and "FACE['Lucia']['base']" in r['choose'][0] and 'woman' in r['choose'][0]
    assert r['available']['presets'] == ['Ada', 'Bo'], 'the report lists what there is to choose from'
    assert '/Game/Nocturne/Characters/Lucia/MHC_Lucia_Blank' not in made and r['based'] == {}
    # naming one is enough
    r = run_build(w, u, edit="FACE['Lucia']['base'] = ['Ada']", ONLY='Lucia')
    assert r['based'] == {'Lucia': 'Ada'} and '/Game/Nocturne/Characters/Lucia/MHC_Lucia_Blank' in made


def test_makeup_is_committed_with_its_styles_and_the_men_wear_none():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    lucia = mhc(made, 'Lucia').fields['makeup_settings']
    assert lucia.fields['lips'].fields['roughness'] == 0.32 and lucia.fields['lips'].fields['type'] is not None
    assert lucia.fields['eyes'].fields['type'] is not None and lucia.fields['blush'].fields['type'] is not None
    assert 'Lucia.makeup_settings.lips.color' in r['applied'] and 'Lucia.makeup_settings.lips.type' in r['applied']
    assert calls.count('makeup') == 3
    assert mhc(made, 'Nico').fields['makeup_settings'].fields['foundation'].fields['apply_foundation'] is False


def test_a_property_that_cannot_be_found_is_reported_and_the_rest_goes_on():
    w = fu.World('none')
    u, made, calls = creator(w, with_concealer=False)
    r = run_build(w, u, ONLY='Lucia')
    assert [m['name'] for m in r['missed']] == ['Lucia.makeup_settings.foundation.concealer']
    assert 'intensity' in r['missed'][0]['offers'], 'the report says what the object does offer'
    assert 'Lucia.makeup_settings.lips.color' in r['applied'], 'one missing name must not stop the rest'


def test_hair_is_of_the_year_ears_bare_no_beards_and_coloured():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    worn = {n: mhc(made, n).internal_collection.inst.worn() for n in ('Lucia', 'Nico', 'Enzo')}
    assert worn['Lucia']['Hair'] == 'Hair_S_Updo', 'both ears bare: her tell is touching an earring'
    assert worn['Nico']['Hair'] == 'Hair_S_WavyTop' and worn['Enzo']['Hair'] == 'Hair_M_SweptBack'
    assert all('Beards' not in x and 'Mustaches' not in x for x in worn.values()), 'nobody has a beard (D33)'
    hair = {n: mhc(made, n).internal_collection.inst.params('Hair') for n in worn}
    assert hair['Enzo']['Whiteness'] == 1.0 and hair['Enzo']['Melanin'] < 0.2, 'silver'
    assert hair['Lucia']['Whiteness'] == 0.0 and hair['Nico']['Melanin'] > 0.9
    assert all(h['UseDye'] is False and h['DyeColor'] == '#123456' for h in hair.values()), 'a colour the rules do not name is left alone'
    assert r['parameters']['Enzo']['Hair: Hair_M_SweptBack']['Whiteness'] == {'kind': 'float', 'set': 1.0}


def test_the_three_men_are_dressed_alike_in_white_and_nothing_worn_is_red():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u, ONLY='Arturo')            # he can still be made when asked for by name
    r = run_build(w, u)
    inst = {n: mhc(made, n).internal_collection.inst for n in ('Lucia', 'Nico', 'Enzo', 'Arturo')}
    tops = [inst[n].params('Top Garment') for n in ('Nico', 'Enzo', 'Arturo')]
    col = lambda v: v.a if isinstance(v, fu.Simple) else v
    assert len({repr(col(t['PrimaryColor'])) for t in tops}) == 1 and all(isinstance(t['PrimaryColor'], fu.Simple) for t in tops)
    assert all(max(col(t['PrimaryColor'])[:3]) > 0.8 and min(col(t['PrimaryColor'])[:3]) > 0.7 for t in tops), 'one white'
    assert all(t['ShowLogo'] is False for t in tops), 'nothing after August 1962'
    assert {inst[n].worn()['Top Garment'] for n in ('Nico', 'Enzo', 'Arturo')} == {'Top_CrewSweater'}, 'the same garment on all three'
    assert all(inst[n].worn()['Shoes'] == 'Shoes_Oxfords' and inst[n].worn()['Bottom Garment'] == 'Bottom_SlimJeans' for n in ('Nico', 'Enzo'))
    assert all(max(col(inst[n].params('Bottom Garment')['PantsColor'])[:3]) < 0.02 for n in ('Nico', 'Enzo')), 'black trousers'
    lucia = inst['Lucia']
    assert lucia.worn()['Top Garment'] == 'Top_SleevelessTurtleneck' and lucia.worn()['Shoes'] == 'Shoes_Flats'
    r_, g_, b_ = col(lucia.params('Top Garment')['PrimaryColor'])[:3]
    assert b_ > 2 * r_ and b_ > g_, 'midnight blue'
    for n, i in inst.items():
        for slot in i.sel:
            for name, v in i.params(slot).items():
                if isinstance(v, fu.Simple):
                    r_, g_, b_ = v.a[:3]
                    assert not (r_ > 0.3 and r_ > 3 * g_ and r_ > 3 * b_), 'red is on Lucia\'s lips and nowhere else: %s %s' % (n, name)


def test_the_slow_steps_run_only_when_switched_on_and_a_build_waits_until_ready():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, ONLY='Enzo')
    del calls[:]
    r = run_build(w, u, ONLY='Enzo', REQUEST_TEXTURES=True, REQUEST_RIG=True, BUILD=True)
    assert calls == ['textures', 'rig', 'build'], 'and no step that would throw a rig away rides along'
    assert r['built'] == {'Enzo': ['/Game/Nocturne/Characters/Built/Enzo/BP_Enzo']} and len(r['cloud']) == 2
    assert r['switches']['REQUEST_RIG'] is True and any('One step per run' in x for x in r['warnings'])
    w = fu.World('none')
    u, made, calls = creator(w, ready=False)
    r = run_build(w, u, ONLY='Enzo', BUILD=True)
    assert 'build' not in calls and 'not built' in r['built']['Enzo']


def test_steps_can_be_run_one_at_a_time():
    w = fu.World('none')
    u, made, calls = creator(w)
    run_build(w, u, ONLY='Lucia', STEPS=('base',))
    assert calls == [] and mhc(made, 'Lucia').internal_collection.inst.worn()['Hair'] == 'Hair_L_Braids'
    run_build(w, u, ONLY='Lucia', STEPS=('hair',))
    assert mhc(made, 'Lucia').internal_collection.inst.worn()['Hair'] == 'Hair_S_Updo'
    assert mhc(made, 'Lucia').internal_collection.inst.params('Top Garment')['PrimaryColor'] == '#444444', 'the clothes step was not asked for'


# ---------- into the level ----------
def parlor(world, u, built=('Lucia', 'Nico', 'Enzo')):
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
    u.EditorAssetLibrary.rename_asset = staticmethod(lambda a, b: world.created.add(b) or True)
    return suspects


def run_place(world, u, **switches):
    return json.loads(fu.run(world, [VALUES, T + 'place_characters.py'], extra=dict(switches, unreal=u)))


def test_the_built_people_stand_where_the_mannequins_stood():
    w = fu.World('none')
    u, made, calls = creator(w)
    suspects = parlor(w, u)
    r = run_place(w, u)
    assert sorted(r['placed']) == ['Enzo', 'Lucia', 'Nico'] and not r['kept_mannequin'] and not r['warnings'], r
    assert r['idle'] == 'retargeted from the mannequin idle'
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
    run_place(w, u)
    assert len(w.actors) == before, 'a second run replaces, it does not add'
    # the jewellery script finds them by these labels
    assert all('MH_' + n in V['ACTOR_LABELS'][n] for n in suspects)
    # and it can all be taken back
    r = run_place(w, u, UNDO=True)
    assert sorted(r['undone']) == ['Enzo', 'Lucia', 'Nico'] and len(w.actors) == 3
    assert all(s.components[0].visible and not s.components[0].hidden_in_game for s in suspects.values())


def test_a_suspect_who_is_not_built_yet_keeps_the_mannequin():
    w = fu.World('none')
    u, made, calls = creator(w)
    suspects = parlor(w, u, built=('Lucia',))
    r = run_place(w, u)
    assert list(r['placed']) == ['Lucia'] and len(r['kept_mannequin']) == 2
    assert suspects['Nico'].components[0].visible and not suspects['Lucia'].components[0].visible
    assert len([a for a in w.actors if a.label.startswith('MH_')]) == 1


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
    pieces = {a.label: a for a in w.actors if a.folder == 'Characters/Jewellery'}
    assert len(pieces) == 2 * 1 + 2 * 3 + 2 * 1, 'two pearls, two three-part stoppers, two onyx discs'
    want = {'Lucia': ('Face', 'MI_Pearl', {'FACIAL_L_Ear', 'FACIAL_R_Ear'}),
            'Nico': ('Body', 'MI_Gold', {'lowerarm_twist_01_l', 'lowerarm_twist_01_r'}),
            'Enzo': ('Body', 'MI_Onyx', {'lowerarm_twist_01_l', 'lowerarm_twist_01_r'})}
    for name, (mesh, material, bones) in want.items():
        roots = [a for label, a in pieces.items() if label.startswith(name + '_') and label.endswith('_0')]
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
    # the stopper's neck and ball ride on its base, stacked upward
    base, neck, ball = (pieces['Nico_Cufflink_L_%d' % i] for i in range(3))
    assert neck.parent is base and ball.parent is base and 0 < neck.rel.z < ball.rel.z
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
