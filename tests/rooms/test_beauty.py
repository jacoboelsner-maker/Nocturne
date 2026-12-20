"""Dry-run checks for the art-direction pass (tools/unreal/beauty_pass.py, docs/BEAUTY.md).

Runs outside Unreal against tests/rooms/fake_unreal.py, on top of the whole level as test_rooms.py builds it.
It proves the pass runs, reruns cleanly, stays inside its budget and its rules (no light, no collision, no clue,
no red but the bougainvillea, nothing near evidence, nothing across a sightline or a path). It proves nothing
about how any of it looks: that is the PC's first run and its screenshots.
Run:  python3 tests/rooms/test_beauty.py   (or through tests/test_scene_dry_runs.py)
"""
import json, math, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import fake_unreal as fu  # noqa: E402
import test_rooms as tr  # noqa: E402

T = os.path.join(ROOT, 'tools', 'unreal') + os.sep
FILES = [T + 'villa_kit.py', T + 'beauty_shapes.py', T + 'beauty_values.py', T + 'beauty_pass.py']
TEXTURES = os.path.join(ROOT, 'art', 'textures')
BUDGET = 140                      # actors this pass may add (docs/BEAUTY.md, section 4)
_cache = {}


def dressed(installed='all', pictures=True, values=None):
    """The level with the pass run on it. Its own copy of the level: the pass hides other scripts' curtains.
    values: tuning values changed for this run, written as one more values file after beauty_values.py."""
    key = (installed, pictures, json.dumps(values or {}, sort_keys=True))
    if key not in _cache:
        g = {'BEAUTY_TEST': len(_cache) + 1}                       # a key of its own in test_rooms' cache
        w, _ = tr.build(installed, g)
        files = list(FILES)
        if values:
            d = os.path.join(tempfile.gettempdir(), 'nocturne_dry_run')
            os.makedirs(d, exist_ok=True)
            over = os.path.join(d, 'beauty_values_%d.py' % len(_cache))
            with open(over, 'w', encoding='utf-8') as f:
                f.write(''.join('%s = %r\n' % kv for kv in values.items()))
            files.insert(3, over)
        x = {'TEX_SRC': TEXTURES} if pictures else {}
        _cache[key] = (w, json.loads(fu.run(w, files, x)), (files, x))
    return _cache[key]


def mine(w):
    return [a for a in w.actors if a.folder.startswith('Beauty')]


def test_the_pass_runs_with_and_without_meshes_and_pictures_and_reruns_cleanly():
    for installed in ('none', 'all'):
        for pictures in (False, True):
            w, r, (files, x) = dressed(installed, pictures)
            n, total = len(mine(w)), len(w.actors)
            assert 20 < n <= BUDGET, 'the pass made %d actors (%s, pictures %s)' % (n, installed, pictures)
            assert r['removed'] == [], r['removed']
            assert r['lights'] == 0
            again = json.loads(fu.run(w, files, x))
            assert len(w.actors) == total and len(mine(w)) == n, 'a rerun changed the actor count'
            assert again['counts'] == r['counts']
            labels = [a.label for a in mine(w)]
            assert len(labels) == len(set(labels)), 'duplicate labels'
            others = {a.label for a in w.actors if not a.folder.startswith('Beauty')}
            assert not (set(labels) & others), 'a label of another script is used again: %s' % sorted(set(labels) & others)
            if not pictures:
                assert len(r['skipped']) >= 5 and 'rug' not in r['found'], 'with no pictures the rug must be left as it was'
            else:
                assert not [s for s in r['skipped'] if '.png' in s], r['skipped']
                assert r['counts']['stars'] == 1 and r['counts']['damp'] == 8
    w, r, _ = dressed('all', True)
    assert r['counts']['bougainvillea'] == 14 and r['counts']['jars'] == 4 and r['counts']['windfall_lemons'] == 10
    assert 'Parlor_Palm' in r['found'], 'the potted tree is in the project: it stands in the parlor corner'
    w, r, _ = dressed('none', True)
    assert r['counts']['windfall_lemons'] == 0 and not r['plants'], 'no free mesh, no plant: jars stand empty'


def test_it_makes_no_light_no_wall_no_clue_and_no_red_but_the_bougainvillea():
    for installed in ('none', 'all'):
        w, r, _ = dressed(installed, True)
        before = tr.build(installed)[0]
        count = lambda world, kind: sum(1 for a in world.actors if a.kind == kind)
        for kind in ('PointLight', 'SpotLight', 'RectLight', 'DirectionalLight', 'SkyLight'):
            assert count(w, kind) == count(before, kind), 'the pass changed the %ss' % kind
        for a in mine(w):
            assert a.kind in ('mesh', 'DecalActor'), a.label
            if a.label.endswith('_Blocker'):                         # the unseen block round each pair of jars
                assert a.label in ('Jar_W_Blocker', 'Jar_E_Blocker') and a.static_mesh_component.collision and not tr.visible(a)
            else:
                assert a.kind != 'mesh' or not a.static_mesh_component.collision, a.label + ' can be walked into'
            assert 'Evidence' not in a.tags, a.label
            low = a.label.lower()
            for word in ('ashtray', 'cigar', 'butt', 'flower', 'knife', 'phone', 'glass', 'decanter', 'candle', 'lamp_'):
                assert word not in low, '%s: not a thing this pass may add' % a.label
            for m in a.static_mesh_component.materials.values():
                name = str(getattr(m, 'path', ''))
                if 'Red' in name or 'Rosso' in name or 'Plum' in name:
                    raise AssertionError('%s wears %s' % (a.label, name))
        sprays = [a for a in mine(w) if a.label.startswith('Bougainvillea_')]
        assert all(630 < a.loc.x < 930 and 430 <= a.loc.y <= 436 for a in sprays), 'bougainvillea only on the study wall, west of the doors'
        # other scripts' actors: only hidden, never moved or removed
        gone = {a.label for a in before.actors if a.label} - {a.label for a in w.actors}
        assert not gone, 'actors of another script were removed: %s' % sorted(gone)[:5]


def test_nothing_stands_near_evidence_or_a_staging_mark():
    for installed in ('none', 'all'):
        w, _, _ = dressed(installed, True)
        ev = [a for a in w.actors if 'Evidence' in a.tags]
        assert len(ev) >= 8, 'the level has its evidence'
        marks = [a for a in w.actors if a.kind == 'TargetPoint' and a.label.startswith('Mark_') and 'RoomTone' not in a.label]
        for a in mine(w):
            if a.label == 'Stars' or a.kind != 'mesh':
                continue
            pts, z0, z1 = a.footprint()
            cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            for e in ev:
                d = math.dist((cx, cy, (z0 + z1) / 2.0), (e.loc.x, e.loc.y, e.loc.z))
                assert d >= 70.0, '%s is %.0f cm from %s' % (a.label, d, e.label)
            for m in marks:
                assert math.dist((cx, cy), (m.loc.x, m.loc.y)) >= 100.0 or z0 > 250.0, '%s stands on %s' % (a.label, m.label)
        ash = tr.marks(w)['Mark_C12']
        for a in mine(w):
            if a.folder.endswith('Walk'):
                assert a.loc.x - ash.loc.x > 200.0, a.label + ' is by the ashtray'
                assert 700.0 <= a.loc.y <= 790.0, a.label + ' is not in the lemon bed'
            elif a.label != 'Stars':
                assert a.loc.x < 1430.0, a.label + ' is on the lemon walk'


def test_the_sightlines_and_the_moonlight_of_the_case_still_hold():
    # Every piece of the pass counts as solid here, leaves and all.
    for installed in ('none', 'all'):
        w, _, _ = dressed(installed, True)
        skip = lambda a: a.label == 'Stars' or (not a.folder.startswith('Beauty') and tr.soft(a))
        m = tr.marks(w)
        n = m['Mark_Nico_T1']
        for target in ((1010.0, 470.0, 150.0), (1010.0, 470.0, 60.0)):
            hit = tr.first_hit(w, (n.loc.x, n.loc.y, n.loc.z + 160.0), target, skip=skip)
            assert hit is None, 'Nico cannot see the study doors: %s (%s)' % (hit, installed)
        l, e = m['Mark_Lucia_2249'], m['Mark_Enzo_2249']
        eye = (l.loc.x, l.loc.y, 112.0)
        for target in ((e.loc.x, e.loc.y, 165.0), (1010.0, 475.0, 150.0)):
            hit = tr.first_hit(w, eye, target, skip=skip)
            assert hit is None, 'Lucia cannot see: %s (%s)' % (hit, installed)
        only = lambda a: not a.folder.startswith('Beauty') or a.label == 'Stars'
        far = tuple(eye[k] + tr.TO_MOON[k] * 2500.0 for k in range(3))
        assert tr.first_hit(w, eye, far, skip=only) is None, 'the pass shades the bench'
        c11 = tr.evidence(w)['C11']
        p = (c11.loc.x, c11.loc.y, c11.loc.z + 1.0)
        t = (400.0 - p[1]) / tr.TO_MOON[1]
        door = (p[0] + tr.TO_MOON[0] * t, 400.0, p[2] + tr.TO_MOON[2] * t)
        beyond = tuple(door[k] + tr.TO_MOON[k] * 1500.0 for k in range(3))
        assert tr.first_hit(w, p, beyond, skip=only) is None, 'the pass shades the shell in the study'
        assert tr._moonlit_in_study(w, c11.loc.x, c11.loc.y, c11.loc.z + 1.0)
        # the terrace's view of the sea: nothing of the pass stands above the balustrade rail south of y = 800
        for a in mine(w):
            if a.kind == 'mesh' and a.label != 'Stars':
                pts, z0, z1 = a.footprint()
                assert not (max(p[1] for p in pts) > 800.0 and z1 > 100.0 and a.loc.x < 1430.0), a.label + ' stands in the view of the sea'


def test_the_player_can_still_walk_everywhere_even_if_every_piece_were_solid():
    # As test_rooms does, on the level without the free meshes (the stand-in gives those no true size). The
    # plants stand in the jars, which are here, and the palm's corner is checked by itself.
    full = dressed('all', True)[0]
    palm = [a for a in mine(full) if a.label == 'Parlor_Palm'][0]
    assert 600 - palm.loc.x < 60 and 400 - palm.loc.y < 60, 'the palm stands in the corner'
    for a in mine(full):
        if a.label.endswith('_Plant'):
            jar = [j for j in mine(full) if j.label == a.label[:-6]][0]
            assert (a.loc.x, a.loc.y) == (jar.loc.x, jar.loc.y), a.label + ' is not in its jar'
    w, _, _ = dressed('none', True)
    solid = [a for a in w.actors if a.kind == 'mesh' and not a.folder.startswith('Study/Doors') and a.label not in ('Gate_Study_R1', 'Door_Study_French_Closed', 'Stars')
             and (a.static_mesh_component.collision or a.folder.startswith('Beauty'))]
    boxes = []
    for a in solid:
        pts, z0, z1 = a.footprint()
        if a.folder.startswith('Beauty') and not getattr(a.obj, 'sized', False) and not getattr(a.obj, 'path', '').endswith(('SM_Cube', 'Sphere', 'Cylinder')):
            # a free mesh: the stand-in knows only that it is "a 1 m cube". A plant in its pot is taken as 60 cm across.
            pts, z0, z1 = [(a.loc.x - 30, a.loc.y - 30), (a.loc.x + 30, a.loc.y + 30)], 0.0, 100.0
        if z0 < 60 and z1 > 25:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            boxes.append((min(xs) - 17, min(ys) - 17, max(xs) + 17, max(ys) + 17))
    blocked = lambda x, y: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)
    goals = {'study desk': (1010, 250), 'behind the study desk': (900, -60), 'the side table': (1060, 230), 'ashtray': (1560, 610), 'bench': (3170, 575),
             'top of the steps': (-600, 680), 'dinner table': (150, 620), 'card table': (-280, 90), 'writing desk': (170, -300), 'the sofa': (230, 0),
             'west arch': (-400, 415), 'middle arch': (0, 415), 'east arch': (400, 415), 'the study doors, outside': (1010, 470)}
    seen, todo = {(0, 0)}, [(0, 0)]
    while todo:
        cx, cy = todo.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (cx + dx, cy + dy)
            x, y = n[0] * 10.0, n[1] * 10.0
            if n in seen or not (-950 < x < 3300 and -450 < y < 960) or blocked(x, y):
                continue
            seen.add(n)
            todo.append(n)
    for name, (x, y) in goals.items():
        assert (round(x / 10.0), round(y / 10.0)) in seen, 'cannot walk to the ' + name


def test_every_camera_of_the_interviews_and_the_sequences_still_sees_its_subject():
    # The camera scripts run on the dressed level; the checks are those of tests/camera/test_camera.py.
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'camera'))
    import test_camera as tc
    w, _, _ = dressed('none', True, {'SAVE': True})                  # a level of its own: the camera scripts add to it
    w.actors[:] = [a for a in w.actors if a.label != 'Stars']       # the sky is not in anyone's way; the stand-in sees its box
    cam, seq = json.loads(fu.run(w, tc.CAM)), json.loads(fu.run(w, tc.SEQ))
    assert [a for a in tc.solids(w) if a.folder.startswith('Beauty')], 'the pass counts as solid here'
    for name, rig in cam['rigs'].items():
        for shot, sh in rig['shots'].items():
            pos = tuple(sh['pos'])
            assert not tc.inside_any(w, pos), '%s %s stands inside %s' % (name, shot, tc.inside_any(w, pos))
            hit = tc.clear_line(w, pos, tuple(rig['eyes']) if shot != 'Hands' else tuple(rig['hands']))
            assert hit is None, '%s %s: %s is in the way' % (name, shot, hit)
    for name, rep in seq['sequences'].items():
        for r in rep['shots']:
            if r['black']:
                continue
            for q, look in ((tuple(r['p0']), tuple(r['look0'])), (tuple(r['p1']), tuple(r['look1']))):
                assert not tc.inside_any(w, q), '%s %s: the camera is inside %s' % (name, r['id'], tc.inside_any(w, q))
                hit = tc.clear_line(w, q, look, stop_short=45.0)
                assert hit is None, '%s %s: %s hides the subject' % (name, r['id'], hit)


def test_the_study_gets_a_cornice_and_curtains_and_nothing_else():
    w, _, _ = dressed('all', True)
    study = [a for a in mine(w) if a.folder == 'Beauty/Study']
    assert sorted({a.label.split('_')[1].rstrip('0123456789') for a in study}) == ['Cornice', 'Curtain', 'CurtainRod', 'CurtainTie'], sorted(a.label for a in study)
    for a in study:
        pts, z0, z1 = a.footprint()
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        on_wall = min(xs) < 642 or max(xs) > 1388 or min(ys) < -188 or max(ys) > 384
        assert on_wall, a.label + ' is out in the room'
        if 'Curtain' in a.label and z0 < 300:
            assert max(xs) <= 930.0 or min(xs) >= 1090.0, a.label + ' hangs across the French doors'
            # the leaves that swing in at the reveal stand at x 930..934 and 1086..1090
            assert max(xs) < 930.0 or min(xs) > 1090.0
    for j, (a0, a1) in enumerate([(-480, -320), (-80, 80), (320, 480)]):
        for a in mine(w):
            if a.label.startswith('Parlor_Curtain_%d_' % j):
                xs = [p[0] for p in a.footprint()[0]]
                assert max(xs) <= a0 or min(xs) >= a1, a.label + ' hangs across a doorway'
    hidden = [a for a in w.actors if a.label.startswith('Curtain_') and a.label[-1] in 'WE' and 'Rod' not in a.label]
    assert len(hidden) == 6 and all(a.static_mesh_component.props.get('visible') is False for a in hidden), 'the flat curtain boxes are hidden once the folds hang'


def test_a_later_run_that_cannot_make_a_replacement_shows_the_old_piece_again():
    w, _, (files, x) = dressed('all', True, {'SAVE': False})
    flat = [a for a in w.actors if a.label == 'Painting_Canvas' or (a.label.startswith('Curtain_') and a.label[-1] in 'WE')]
    assert len(flat) == 7 and all(a.static_mesh_component.props.get('visible') is False for a in flat)
    w.created.discard('/Game/Nocturne/Textures/Beauty/T_Beauty_Painting_Sea')     # the picture is gone from the project
    fu.run(w, files, {})                                                    # and its file is not there to import again
    assert not [a for a in mine(w) if a.label == 'Parlor_Painting']
    canvas = [a for a in flat if a.label == 'Painting_Canvas'][0]
    assert canvas.static_mesh_component.props.get('visible') is True, 'no painting this run: the canvas is back'
    w2, _, (files2, x2) = dressed('all', True, {'SAVE': False, 'REMAKE': ()})
    for a in w2.actors:
        if a.label.startswith('Damp_'):
            for a0, a1 in ((-480, -320), (-80, 80), (320, 480), (930, 1090)):
                assert not (a0 - 10 < a.loc.x < a1 + 10 and a.loc.y < 520), a.label + ' lies in a doorway'
    ties = [a for a in mine(w2) if 'CurtainTie' in a.label]
    assert ties and all(a.loc.y < 391.0 for a in ties), 'the tie-backs are on the room side of the cloth'


def test_without_the_shapes_or_the_pictures_nothing_of_another_script_is_hidden():
    w, r, _ = dressed('all', False)
    canvas = [a for a in w.actors if a.label == 'Painting_Canvas']
    assert canvas and canvas[0].static_mesh_component.props.get('visible') is not False, 'no painting, so the old canvas stays'
    assert not [a for a in mine(w) if a.label.startswith('Parlor_Print')], 'no picture, no empty frame'


def test_every_picture_the_pass_asks_for_is_in_the_repository():
    src = open(T + 'beauty_pass.py', encoding='utf-8').read()
    asked = set(re.findall(r"'(T_Beauty_\w+)'", src)) | {'T_Beauty_' + n for n in re.findall(r"'(Print_\w+)'", src)}
    asked.discard('T_Beauty_')
    assert len(asked) == 9, sorted(asked)
    for name in asked:
        p = os.path.join(TEXTURES, name + '.png')
        assert os.path.exists(p) and os.path.getsize(p) > 10000, name + '.png is missing: python -m tools.art.make_beauty_textures'
    tool = open(os.path.join(ROOT, 'tools', 'art', 'make_beauty_textures.py'), encoding='utf-8').read()
    names = re.search(r'NAMES = \(([^)]*)\)', tool).group(1)
    assert {'T_Beauty_' + n for n in re.findall(r'"(\w+)"', names)} == asked, 'the drawing tool and the pass disagree on the pictures'


def test_the_shapes_are_the_sizes_the_script_places_them_at():
    b = fu.BEAUTY
    lo, hi = b['beauty_bounds']('SM_Beauty_Curtain')
    assert hi[0] - lo[0] < 52 and abs(hi[2] - 300) < 0.01 and lo[2] == 0 and hi[1] - lo[1] < 12, 'the curtain'
    lo, hi = b['beauty_bounds']('SM_Beauty_Jar')
    assert abs(hi[2] - 70) < 0.01 and lo[2] == 0 and hi[0] < 30, 'the jar'
    lo, hi = b['beauty_bounds']('SM_Beauty_Plate')
    assert lo[0] == 0 and hi[0] <= 3.0 and abs(hi[1] - 16) < 0.01, 'the plate sits flat on its wall'
    lo, hi = b['beauty_bounds']('SM_Beauty_FireFan')
    assert lo[2] >= 0 and hi[2] < 60 and hi[1] < 50, 'the fan fits the hearth (110 wide, 90 high)'
    for name in ('SM_Beauty_Bougainvillea_A', 'SM_Beauty_Bougainvillea_B'):
        lo, hi = b['beauty_bounds'](name)
        assert hi[1] < 20.5 and lo[1] > -4, 'a spray stands out less than 21 cm from its wall'
    for name, fn in b['BEAUTY_SHAPES'].items():
        V, UV, F = fn()
        assert len(V) == len(UV) and len(F) < 4000, name
        assert all(0 <= i < len(V) for f in F for i in f), name
    V, UV, F = b['star_dome']()
    V2, UV2, F2 = b['star_dome'](True)
    assert UV[0][1] == 0.0 and UV2[0][1] == 1.0 and V == V2, 'STARS_FLIP_V turns the map over and nothing else'


def test_the_values_can_switch_pieces_off_and_pin_a_plant():
    w, r, _ = dressed('all', True, {'BUILD_STARS': False, 'BUILD_DECALS': False, 'BOUGAINVILLEA': False})
    assert r['counts']['stars'] == 0 and r['counts']['damp'] == 0 and r['counts']['bougainvillea'] == 0
    assert not [a for a in mine(w) if a.kind == 'DecalActor' or a.label == 'Stars' or a.label.startswith('Bougainvillea')]
    pins = {'lavender': '/Game/Fab/Megaplants/Lavender/SM_Lavender_A', 'agave': '/Game/PN_mediterraneanPlants/Meshes/agave_01', 'palm': '', 'shrub': '', 'lemon': ''}
    w, r, _ = dressed('all', True, {'BEAUTY_ASSETS': pins})
    labels = {a.label for a in mine(w)}
    assert {'Jar_W_Small_Plant', 'Jar_E_Small_Plant', 'WalkLavender_0', 'WalkLavender_3', 'Jar_W_Tall_Plant'} <= labels, 'pinned plants are placed'
    assert r['found']['Jar_W_Tall_Plant'].endswith('agave_01'), 'agave, when Jacob has added the pack, takes the tall jars'
    assert 'Parlor_Palm' not in labels and r['counts']['windfall_lemons'] == 0, "'' switches a piece off"


if __name__ == '__main__':
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            print('ok  ' + name)
