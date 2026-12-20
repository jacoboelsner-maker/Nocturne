"""Dry-run checks for the people: the look and wardrobe table, and the three editor scripts.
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
class Rec(object):
    """A settings object that knows a fixed set of properties, like an Unreal struct."""

    def __init__(self, **fields):
        self.fields = dict(fields)
        self.sets = []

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
        self.fields[k] = v
        self.sets.append(k)


def creator(world, with_concealer=True):
    """The stand-in `unreal`, with a MetaHuman Creator that records what is asked of it."""
    u = fu.make(world)
    made, calls = {}, []

    def new_char():
        f = {'apply_foundation': False, 'intensity': 0.0, 'roughness': 0.0}
        if with_concealer:
            f['concealer'] = 0.0
        return Rec(makeup_settings=Rec(
            foundation=Rec(**f),
            eyes=Rec(primary_color=None, secondary_color=None, roughness=0.0, opacity=0.0, metalness=0.0),
            blush=Rec(color=None, intensity=0.0, roughness=0.0),
            lips=Rec(color=None, roughness=0.0, opacity=0.0, metalness=0.0)))

    tools = u.AssetToolsHelpers.get_asset_tools.return_value

    def create_asset(name, folder, cls, factory):
        path = folder.rstrip('/') + '/' + name
        assert path not in made, 'created twice: ' + path
        world.created.add(path)
        made[path] = new_char()
        return made[path]

    tools.create_asset = create_asset
    plain_load = u.load_asset
    u.load_asset = lambda p: made.get(p) or plain_load(p)

    class Sub(object):
        def try_add_object_to_edit(self, ch):
            pass

        def remove_object_to_edit(self, ch):
            pass

        def commit_makeup_settings(self, ch, settings):
            pass

        def request_texture_sources(self, ch, params):
            calls.append('textures')

        def request_auto_rigging(self, ch, params):
            calls.append('rig')

        def build_meta_human(self, ch, params):
            calls.append('build')

    plain_sub = u.get_editor_subsystem
    marker = type('MetaHumanCharacterEditorSubsystem', (), {})
    u.MetaHumanCharacterEditorSubsystem = marker
    u.get_editor_subsystem = lambda c: Sub() if c is marker else plain_sub(c)
    return u, made, calls


def run_build(world, u, **switches):
    return json.loads(fu.run(world, [VALUES, T + 'build_characters.py'], extra=dict(switches, unreal=u)))


def test_build_characters_makes_four_assets_and_never_calls_epic_unasked():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u)
    assert sorted(r['made']) == ['/Game/Nocturne/Characters/%s/MHC_%s' % (n, n) for n in sorted(PEOPLE)]
    assert calls == [] and r['cloud'] == [] and r['built'] == [], 'textures, rig and build are off until asked for'
    assert not r['missed'] and not r['warnings'], r
    assert r['by_hand'] == ['Lucia: choose the lips, eyes and blush styles by hand; a colour may not show until a style is chosen']
    assert r['switches']['BUILD'] is False
    lucia = made['/Game/Nocturne/Characters/Lucia/MHC_Lucia']
    assert lucia.fields['makeup_settings'].fields['lips'].fields['roughness'] == 0.32
    assert 'Lucia.makeup_settings.lips.color' in r['applied']
    assert 'makeup_settings' in lucia.sets, 'a changed struct must be written back'
    # a second run opens what is there and makes nothing
    r2 = run_build(w, u)
    assert r2['made'] == [] and len(r2['found']) == 4 and len(made) == 4


def test_build_characters_reports_a_property_it_cannot_find_and_goes_on():
    w = fu.World('none')
    u, made, calls = creator(w, with_concealer=False)
    r = run_build(w, u, ONLY='Lucia')
    assert [m['name'] for m in r['missed']] == ['Lucia.makeup_settings.foundation.concealer']
    assert 'intensity' in r['missed'][0]['offers'], 'the report says what the object does offer'
    assert 'Lucia.makeup_settings.lips.color' in r['applied'], 'one missing name must not stop the rest'
    assert len(made) == 1


def test_build_characters_runs_the_slow_steps_only_when_switched_on():
    w = fu.World('none')
    u, made, calls = creator(w)
    r = run_build(w, u, ONLY='Enzo', REQUEST_TEXTURES=True, REQUEST_RIG=True, BUILD=True)
    assert calls == ['textures', 'rig', 'build']
    assert r['built'] == ['Enzo'] and len(r['cloud']) == 2
    assert r['switches']['REQUEST_RIG'] is True and any('One step per run' in x for x in r['warnings'])


def test_build_characters_counts_nothing_as_applied_that_the_asset_refused():
    w = fu.World('none')
    u, made, calls = creator(w)
    plain = u.AssetToolsHelpers.get_asset_tools.return_value.create_asset

    def read_only(name, folder, cls, factory):
        ch = plain(name, folder, cls, factory)
        inner = ch.fields['makeup_settings']

        class Locked(Rec):
            def set_editor_property(self, k, v):
                raise Exception('read-only')
        ch.__class__ = Locked
        return ch

    u.AssetToolsHelpers.get_asset_tools.return_value.create_asset = read_only
    r = run_build(w, u, ONLY='Lucia')
    assert r['applied'] == [], 'the make-up never reached the asset, so nothing was applied'
    assert r['missed'][-1]['name'] == 'Lucia.makeup_settings' and 'Lucia.makeup_settings.lips.color' in r['missed'][-1]['lost']


def test_build_characters_says_so_when_the_asset_cannot_be_created():
    w = fu.World('none')
    u, made, calls = creator(w)
    u.AssetToolsHelpers.get_asset_tools.return_value.create_asset = lambda *a: None
    r = run_build(w, u)
    assert len(r['by_hand']) == 4 and r['made'] == [] and r['applied'] == []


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
