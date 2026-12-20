"""Dry-run checks for the room build scripts (tools/unreal/build_study.py, the study as built in the level, build_grounds.py, build_service_passage.py).

Runs outside Unreal against tests/rooms/fake_unreal.py. What it proves and what it does not is written at
the top of that file. Run:  python3 tests/rooms/test_rooms.py   (or pytest tests/rooms)
Also writes the floor plans to docs/rooms/*.svg when run as a script.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import fake_unreal as fu  # noqa: E402

T = os.path.join(ROOT, 'tools', 'unreal') + os.sep
KIT = T + 'villa_kit.py'
ROOMS = {
    'study': [T + 'dress_parlor_values.py', T + 'study_values.py', T + 'build_study.py'],     # stands alone: no kit
    'grounds': [KIT, T + 'grounds_values.py', T + 'build_grounds.py'],
    'passage': [KIT, T + 'passage_values.py', T + 'build_service_passage.py'],
    'vista': [KIT, T + 'vista_values.py', T + 'build_vista.py'],
    'post': [KIT, T + 'build_room_post.py'],
}
ROOMS = {k: v for k, v in ROOMS.items() if os.path.exists(v[-1])}
# the moon in dress_parlor.py: Rotator(pitch=-28, yaw=-115). Unit vector from the ground toward the moon:
_p, _y = math.radians(28.0), math.radians(-115.0)
TO_MOON = (-math.cos(_p) * math.cos(_y), -math.cos(_p) * math.sin(_y), math.sin(_p))
_cache = {}


def build(installed, extra=None):
    key = (installed, json.dumps(extra or {}, sort_keys=True))
    if key not in _cache:
        w = fu.World(installed)
        fu.run(w, [T + 'build_parlor_blockout.py'])
        if not (extra or {}).get('NO_PROP_MESHES'):
            fu.run(w, [T + 'prop_shapes.py', T + 'create_prop_meshes.py'])
        fu.run(w, [T + 'dress_parlor_values.py', T + 'dress_parlor.py'])
        reports = {}
        for room, files in ROOMS.items():
            reports[room] = json.loads(fu.run(w, files, extra))
        _cache[key] = (w, reports)
    return _cache[key]


def visible(a):
    return a.kind == 'mesh' and not a.hidden and a.static_mesh_component.props.get('visible') is not False


def inside(a, x, y, z):
    pts, z0, z1 = a.footprint()
    if not (z0 <= z <= z1):
        return False
    n, c = len(pts), False
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def first_hit(w, p, q, skip=lambda a: False, step=3.0):
    """First visible actor a straight line from p to q passes through, or None."""
    occ = [a for a in w.actors if visible(a) and not skip(a)]
    d = math.dist(p, q)
    n = max(1, int(d / step))
    for i in range(1, n):
        t = i / float(n)
        x, y, z = (p[k] + (q[k] - p[k]) * t for k in range(3))
        for a in occ:
            if inside(a, x, y, z):
                return a.label
    return None


def marks(w):
    return {a.label: a for a in w.actors if a.kind == 'TargetPoint'}


NEW_ROOTS = ('Study', 'Grounds', 'Passage', 'Vista', 'Post')
SOFT = ('Climber', 'Fruit', 'Lemon_', 'Shrub')          # leaves and fruit do not block a view


def soft(a):
    return any(s in a.label for s in SOFT)


# ---------------------------------------------------------------------------------------------------
def test_scripts_run_with_and_without_the_free_meshes_and_rerun_cleanly():
    for installed in ('none', 'all'):
        w, reports = build(installed)
        before = len(w.actors)
        for room, files in ROOMS.items():
            fu.run(w, files)
        assert len(w.actors) == before, 'a rerun changed the actor count (%s)' % installed
        for room, r in reports.items():
            assert r['pieces'] > 20 or room == 'post', room
            if installed == 'none':
                assert not r['fab_used'], room
            elif room == 'study':
                assert len(r['fab_used']) == 13, 'desk, two chairs, lamp, decanter, tree, clock and six bookcases'
        _cache.clear()


def test_labels_are_unique_inside_each_room():
    for installed in ('none', 'all'):
        w, _ = build(installed)
        seen = {}
        for a in w.actors:
            root = a.folder.split('/')[0]
            assert not (a.label in seen and root in NEW_ROOTS), 'duplicate label %s' % a.label
            assert not (a.label in seen and seen[a.label] in NEW_ROOTS), 'duplicate label %s' % a.label
            if a.label:
                seen[a.label] = root


def evidence(w):
    return {a.tags[0]: a for a in w.actors if 'Evidence' in a.tags and a.folder == 'StudyEvidence'}


def test_study_evidence_sits_where_the_level_has_it():
    w, r = build('none')
    ev = evidence(w)
    d = r['study']['desk']
    assert sorted(ev) == ['C05', 'C06', 'C07', 'C08', 'C09', 'C10', 'C11']
    for c, a in ev.items():
        assert 630 < a.loc.x < 1400 and -200 < a.loc.y <= 400, c
        assert [a.loc.x, a.loc.y, a.loc.z] == r['study']['places'][c], c
    on_top = lambda a: d['x0'] <= a.loc.x <= d['x1'] and d['y0'] <= a.loc.y <= d['y1'] and 0 <= a.loc.z - d['top'] < 3
    for c in ('C05', 'C07', 'C08', 'C10'):
        assert on_top(ev[c]), c + ' should be on the desk'
    # D34: the written case follows the level for these two.
    c6 = ev['C06']
    assert c6.loc.z < 2 and d['x0'] < c6.loc.x < d['x1'] and 0 < c6.loc.y - d['y1'] < 20, 'C06 lies on the floor at the foot of the desk, on the terrace side'
    c9 = ev['C09']
    table = [a for a in w.actors if a.label == 'Study_SideTable_Top'][0]
    assert math.dist((c9.loc.x, c9.loc.y), (table.loc.x, table.loc.y)) < 23 and 0 <= c9.loc.z - 55 < 2, 'C09 lies on the side table by the armchair'
    assert ev['C11'].loc.z < 3
    story = {i['id']: i for i in json.load(open(os.path.join(ROOT, 'data', 'story', 'evidence.json'), encoding='utf-8'))['items']}
    assert 'foot of the desk' in story['C06']['place'] and 'side table' in story['C09']['place'] and 'loose sheet' in story['C08']['place']
    # the four objects' captions are the story's own words (D34)
    assert r['study']['captions'] == {c: 'story' for c in ('C05', 'C06', 'C07', 'C11')}
    # nothing lies under the sheet or inside the body's blocker: every clue can be reached
    body = [a for a in w.actors if a.label == 'Study_Body_Collider'][0]
    for c, a in ev.items():
        assert not inside(body, a.loc.x, a.loc.y, a.loc.z), c + ' is inside the body'


def dressing(installed='none', extra=None):
    """The world with the readable dressing placed (tools/unreal/place_dressing.py), on a copy of nothing:
    the script only adds its own folder, so it is run on the shared world and may be run again."""
    w, _ = build(installed)
    r = json.loads(fu.run(w, [T + 'place_dressing.py'], dict({'TEX_SRC': os.path.join(ROOT, 'art', 'textures')}, **(extra or {}))))
    return w, r, {a.tags[0]: a for a in w.actors if 'Evidence' in a.tags and a.folder == 'Readable'}


def test_the_readable_dressing_is_placed_where_the_story_says():
    """D40: the dinner menu, the framed advertisement and the printer's proof. Not clues, but picked up and
    read like one. This proves where they go and that the script runs twice; nothing about Unreal."""
    story = {i['id']: i for i in json.load(open(os.path.join(ROOT, 'data', 'story', 'evidence.json'), encoding='utf-8'))['items']}
    for installed in ('none', 'all'):
        w, r, ev = dressing(installed)
        assert r['ok'] and not r['errors'], r
        assert sorted(ev) == ['D01', 'D02', 'D03']
        for cid, a in ev.items():
            assert story[cid]['status'] == 'dressing' and story[cid]['clue'] is None
            assert r['placed'][cid]['pages'] == len(story[cid]['pages']) == 2
            assert r['placed'][cid]['paper'] == 'printed', cid + ': its picture is in art/textures'
        # D01: on the dinner table's marble, clear of every plate, the dish, the bottle and the carafe
        menu = ev['D01']
        table = [a for a in w.actors if a.label == 'DinnerTable_Collision'][0]
        pts, z0, z1 = table.footprint()
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        assert min(xs) + 8 < menu.loc.x < max(xs) - 8 and min(ys) + 8 < menu.loc.y < max(ys) - 8, 'the menu is on the table'
        assert 0 < menu.loc.z - z1 < 1.0
        for a in w.actors:
            if a.label.startswith(('Dinner_Plate', 'Dinner_FruitDish', 'Dinner_Bottle', 'Dinner_WaterCarafe', 'Dinner_Candle', 'Dinner_Glass')) and visible(a) and not a.label.endswith('_VFX'):   # a flame effect has no size here
                assert not inside(a, menu.loc.x, menu.loc.y, a.loc.z), 'the menu lies under ' + a.label
        assert 'terrace' == story['D01']['room'] and 'dinner table' in story['D01']['place']
        # D03: on the parlor writing desk, with a paperweight on it
        proof = ev['D03']
        assert 100 <= proof.loc.x <= 240 and -400 <= proof.loc.y <= -340 and 76 <= proof.loc.z <= 80
        weight = [a for a in w.actors if a.label == 'Dressing_Proof_Paperweight'][0]
        assert math.dist((weight.loc.x, weight.loc.y), (proof.loc.x, proof.loc.y)) < 12 and weight.loc.z > proof.loc.z
        assert 'paperweight' in story['D03']['place'] and 'writing desk' in story['D03']['place']
        # D02: on the west wall above the radio's cabinet, in a frame, facing the room
        advert = ev['D02']
        frame = [a for a in w.actors if a.label == 'Dressing_Advert_Frame'][0]
        assert -600 < advert.loc.x < -590 and 0 <= advert.loc.y <= 120 and 130 < advert.loc.z < 200
        assert frame.loc.x < advert.loc.x and abs(advert.rot.roll) == 90 and abs(advert.rot.yaw) == 90, 'the page stands in front of its frame'   # upright by roll, turned to the room by yaw: the rotation seen right in the editor
        assert 'wall' in story['D02']['place'] and 'radio' in story['D02']['place']
        # run again: the same three, nothing doubled
        w, r, again = dressing(installed)
        assert sorted(again) == ['D01', 'D02', 'D03']
        assert len([a for a in w.actors if a.folder == 'Readable']) == 7
    # the fallback if the examine pack cannot lift a page off a wall: leaning on the cabinet
    w, r, ev = dressing('none', {'ADVERT_ON_WALL': False})
    assert r['ok'] and 80 < ev['D02'].loc.z < 120 and ev['D02'].loc.x > -600
    dressing('none')                                    # leave the shared world as the other tests expect


def test_the_study_doors_open_by_tag():
    w, _ = build('none')
    tagged = lambda t: sorted(a.label for a in w.actors if t in a.tags)
    # reveal STUDY_OPEN (Lucia's admission): the shut placeholder goes, the two leaves appear
    assert tagged('STUDY_OPEN') == ['Door_Study_French_Closed', 'StudyDoor_Split']
    assert tagged('STUDY_OPEN_ON') == ['Study_DoorLeaf_E', 'Study_DoorLeaf_W']
    assert all(a.hidden for a in w.actors if 'STUDY_OPEN_ON' in a.tags)
    # the hall door: shut and locked for all of play, open on a dark backing only at 23:00 in the opening (D22)
    assert tagged('STUDY_HALL_SHUT') == ['Study_HallDoor', 'Study_HallDoor_Knob']
    assert tagged('STUDY_HALL_OPEN') == ['Study_HallDoor_OpenLeaf']
    shut = [a for a in w.actors if a.label == 'Study_HallDoor'][0]
    dark = [a for a in w.actors if a.label == 'Study_HallDoor_Dark'][0]
    leaf = [a for a in w.actors if a.label == 'Study_HallDoor_OpenLeaf'][0]
    assert leaf.hidden and not shut.hidden and not dark.hidden
    assert dark.footprint()[0][2][1] < shut.footprint()[0][2][1], 'the dark backing is behind the shut door, so it shows only when the door is hidden'
    assert any('Soot_Black' in getattr(m, 'path', '') for m in dark.static_mesh_component.materials.values())


def test_the_small_props_are_solid_things_not_flat_cards():
    # the meshes build_study.py writes for the examine view: read back the OBJ files of a dry run
    import tempfile
    w, r = build('none')
    d = os.path.join(tempfile.gettempdir(), 'nocturne_dry_run', 'meshes')

    def read(name):
        v, f, parts = [], 0, []
        for line in open(os.path.join(d, name + '.obj')):
            t = line.split()
            if t and t[0] == 'v':
                v.append((float(t[1]), float(t[2]), float(t[3])))
            elif t and t[0] == 'f':
                f += 1
            elif t and t[0] == 'usemtl':
                parts.append(t[1])
        return v, f, parts

    v, f, parts = read('SM_Study_ShellCrushed')
    span = lambda v, k: max(p[k] for p in v) - min(p[k] for p in v)
    assert f > 1500 and 20 < span(v, 0) < 40 and 0.4 < span(v, 2) < 2.0, 'a scatter of fragments with real height, about 30 cm across'
    assert min(p[2] for p in v) >= -0.001, 'nothing below the rug'
    v, f, parts = read('SM_Grounds_Ash')
    assert 10 < span(v, 0) < 18 and 0.8 < span(v, 2) < 2.0 and f > 700, 'a low heap of ash that fits the ashtray'
    assert 'lengths of ash' not in open(T + 'build_study.py', encoding='utf-8').read(), 'nothing shaped like a cigarette (C16)'
    v, f, parts = read('SM_Study_BrandyGlass_B')
    assert parts == ['Glass', 'Brandy', 'Lipstick'], 'three material parts: the glass, the brandy left in it, the print on the rim'
    assert r['study']['lip_print_faces'] > 100
    assert 12.3 < span(v, 2) < 12.5 and span(v, 0) < 9.2, 'a balloon glass 12.4 cm high'
    src = open(T + 'build_study.py', encoding='utf-8').read()
    assert "tint_mi('MI_Lipstick_RossoCapri', (0.434, 0.009, 0.025)" in src, 'Rosso Capri, #B0182C in linear values (D33)'


def _moonlit_in_study(w, x, y, z):
    # Holds once the leaves have swung in at the reveal, which is the only time the player is in the room.
    # the ray toward the moon must leave through the French doors (x 932..1088, below the transom at 176)
    t = (400.0 - y) / TO_MOON[1]
    hx, hz = x + TO_MOON[0] * t, z + TO_MOON[2] * t
    if not (934 < hx < 1086 and hz < 174):
        return False
    furniture = lambda a: not a.folder.startswith('Study/Furniture')
    return first_hit(w, (x, y, z), (hx, 400.0, hz), skip=furniture) is None


def _area(o):
    return sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o))) / 2.0


def test_the_parlor_props_are_modelled_and_fall_back_to_boxes():
    """Coffee table, the radio's cabinet and the mantel candelabra (prop_shapes.py, create_prop_meshes.py, dress_parlor.py)."""
    sh = fu.SHAPES
    for name, prof in sh['REVOLVED'].items():
        assert all(r > 0 for r, h in prof), name + ': a lathe profile must stay off the axis'
        assert all(b[1] >= a[1] for a, b in zip(prof, prof[1:])), name + ': heights must not go back down'
    for name, (o, t) in list(sh['SLABS'].items()) + list(sh['EXTRUDED'].items()):
        assert _area(o) > 0 and t > 0, name + ': outline must run counter-clockwise'

    def parlor(installed, meshes):
        w = fu.World(installed)
        fu.run(w, [T + 'build_parlor_blockout.py'])
        if meshes:
            made = json.loads(fu.run(w, [T + 'prop_shapes.py', T + 'create_prop_meshes.py']))
            assert len(made['meshes']) == 10 and all(a.rsplit('/', 1)[1] in made['meshes'] for a in w.created)
        r = json.loads(fu.run(w, [T + 'dress_parlor_values.py', T + 'dress_parlor.py']))
        n = len(w.actors)
        fu.run(w, [T + 'dress_parlor_values.py', T + 'dress_parlor.py'])
        assert len(w.actors) == n, 'a rerun changed the parlor'
        return w, r, {a.label: a for a in w.actors if a.label}

    # before create_prop_meshes.py has run, the room is built as it was: nothing depends on the new meshes
    w, r, by = parlor('none', False)
    assert r['props_modelled'] == [] and sorted(r['props_still_boxes']) == ['coffee table', 'mantel candelabra', 'radio cabinet']
    assert visible(by['Radiogram']) and 'CoffeeTable_Leg_0' in by and 'Radiogram_Dial' in by
    assert (by['Radiogram_Dial_Light'].loc.x, by['Radiogram_Dial_Light'].loc.z) == (-548, 70)

    w, r, by = parlor('none', True)
    assert sorted(r['props_modelled']) == ['coffee table', 'mantel candelabra', 'radio cabinet'] and r['props_still_boxes'] == []
    labels = [a.label for a in w.actors if a.label]
    assert len(labels) == len(set(labels))
    # candelabra: three candles a side on the mantel, each flame just above its own wick, the light among the flames
    for nm, cy in (('N', -90), ('S', 90)):
        stem = by['Mantel_Candelabra_' + nm].footprint()
        assert stem[1] == 155 and abs(stem[2] - 177) < 0.01, 'the stem stands on the mantel and carries the middle cup'
        arm = by['Mantel_Candelabra_%s_Arm' % nm].footprint()
        ys = [p[1] for p in arm[0]]
        assert abs(min(ys) - (cy - 10.7)) < 0.01 and abs(max(ys) - (cy + 10.7)) < 0.01, 'the arms lie along the mantel'
        tips = []
        for k in (-10, 0, 10):
            cup, candle, flame = (by['Mantel_%s_%s_%d' % (kind, nm, k)].footprint() for kind in ('Cup', 'Candle', 'Flame'))
            assert cup[1] == 177 and cup[2] > candle[1] == 180, 'the candle stands in its cup'
            assert abs(flame[1] - candle[2] - 0.3) < 0.01
            tips.append(candle[2])
        assert len(set(tips)) == 3 and max(tips) == 192, 'the tapers have burned to different lengths, none taller than before'
        light = by['Candles_Mantel_' + nm]
        assert abs(light.loc.y - cy) < 0.01 and 0 < light.loc.z - max(tips) < 8
    # the radio's cabinet (D15: a valve radio on a cabinet, not a radiogram): the box stays as the hidden collider,
    # nothing seen stands outside it, and it has no dial, cloth or needle of its own
    assert not visible(by['Radiogram'])
    seen = [a for l, a in by.items() if l.startswith('RadioCabinet_')]
    assert len(seen) == 14 and not [l for l in by if l.startswith('Radiogram_') and l != 'Radiogram_Dial_Light']
    for a in seen:
        pts, z0, z1 = a.footprint()
        assert min(p[0] for p in pts) >= -600 and max(p[0] for p in pts) <= -552, a.label
        assert min(p[1] for p in pts) >= 0 and max(p[1] for p in pts) <= 120 and 0 <= z0 and z1 <= 90.01, a.label
    assert abs(by['RadioCabinet_Top'].footprint()[2] - 90) < 0.01, 'the top is where the radio and the candelabra stand'
    for nm in ('N', 'S'):
        k, d = by['RadioCabinet_Pull_' + nm].footprint(), by['RadioCabinet_Door_' + nm].footprint()
        assert abs(min(p[0] for p in k[0]) - max(p[0] for p in d[0])) < 0.01, 'a pull stands on its door and out into the room'
        assert min(p[1] for p in d[0]) < min(p[1] for p in k[0]) and max(p[1] for p in k[0]) < max(p[1] for p in d[0])
    assert 'Radio' not in by, 'no free meshes in this world, so no radio'
    # a rerun after the meshes are gone shows the box again
    w.created.clear()
    r2 = json.loads(fu.run(w, [T + 'dress_parlor_values.py', T + 'dress_parlor.py']))
    assert sorted(r2['props_still_boxes']) == ['coffee table', 'mantel candelabra', 'radio cabinet']
    assert visible([a for a in w.actors if a.label == 'Radiogram'][0])
    # coffee table: same place and height as the box it replaces, and the lemon bowl stands on it
    top = by['CoffeeTable_Top'].footprint()
    assert abs(top[2] - 42) < 0.01 and by['LemonBowl'].footprint()[1] == 42
    assert (min(p[0] for p in top[0]), max(p[0] for p in top[0]), min(p[1] for p in top[0]), max(p[1] for p in top[0])) == (410, 490, -60, 60)
    for i in range(4):
        leg = by['CoffeeTable_Leg_%d' % i].footprint()
        assert leg[1] == 0 and 34 < leg[2] < 39.6, 'a leg reaches the apron and stops under the marble'


    # with the free Fab meshes in the project: the radio stands on the cabinet with its glow in front of it,
    # and on the writing desk as before while the cabinet is still a box
    w, r, by = parlor('all', True)
    radio, glow = by['Radio'], by['Radiogram_Dial_Light']
    o, e = radio.get_actor_bounds(False)
    assert abs(o.z - e.z - 90) < 0.01 and -600 < o.x - e.x and o.x + e.x < -555 and 0 < o.y - e.y and o.y + e.y < 120
    assert glow.loc.x > o.x + e.x and abs(glow.loc.y - o.y) < 1 and o.z - e.z < glow.loc.z < o.z + e.z
    assert 'CoffeeTable_Top' in by and 'CoffeeTable_Fab' not in by
    w, r, by = parlor('all', False)
    o, e = by['Radio'].get_actor_bounds(False)
    assert abs(o.z - e.z - 76) < 0.01 and o.y < -300


def test_moonlight_through_the_doors_finds_the_shell():
    # The cufflink is not in the moon patch in the room as built (the desk stands too far west and north
    # of it): it is lit by the room's two lights only. Whether it is easy to find is a check for the editor.
    for installed in ('none', 'all'):
        w, _ = build(installed)
        a = evidence(w)['C11']
        assert _moonlit_in_study(w, a.loc.x, a.loc.y, a.loc.z + 1.0), 'the shell is not in the moon patch'
        c6 = evidence(w)['C06']
        assert not _moonlit_in_study(w, c6.loc.x, c6.loc.y, c6.loc.z + 1.0), 'the cufflink is now moonlit: say so in ROOMS.md'


def test_study_has_two_lights_and_the_scarf_is_the_only_red_cloth():
    w, _ = build('none')
    lights = {a.label: a for a in w.actors if a.kind == 'PointLight' and a.folder.startswith('Study')}
    assert sorted(lights) == ['Study_Fill', 'Study_Lamp_Light'], 'the desk lamp and one soft fill, nothing else'
    assert lights['Study_Lamp_Light'].point_light_component.props.get('cast_shadows') is True
    assert lights['Study_Fill'].point_light_component.props.get('cast_shadows') is False
    assert lights['Study_Fill'].point_light_component.intensity < lights['Study_Lamp_Light'].point_light_component.intensity
    red = [a.label for a in w.actors if a.kind == 'mesh' and any('Silk_Red' in getattr(mm, 'path', '') for mm in a.static_mesh_component.materials.values())]
    assert not red, 'red silk on something that is not the scarf: %s' % red
    src = open(T + 'build_study.py', encoding='utf-8').read()
    assert src.count('SILK') == 2 and '(scarf, SILK)' in src, 'the red silk is made once and goes on the scarf only'


def test_nico_can_see_the_study_doors_from_the_garden_steps():
    for installed in ('none', 'all'):
        w, _ = build(installed)
        n = marks(w)['Mark_Nico_T1']
        eye = (n.loc.x, n.loc.y, n.loc.z + 160.0)
        for target in ((1010.0, 470.0, 150.0), (1010.0, 470.0, 60.0)):     # a person's head and knees, one step out of the doors
            hit = first_hit(w, eye, target, skip=soft)
            assert hit is None, 'Nico cannot see the study doors: %s is in the way (%s)' % (hit, installed)


def test_lucia_sees_the_doors_and_the_ashtray_from_the_bench_and_reads_by_moonlight():
    for installed in ('none', 'all'):
        w, _ = build(installed)
        m = marks(w)
        l, e = m['Mark_Lucia_2249'], m['Mark_Enzo_2249']
        eye = (l.loc.x, l.loc.y, 112.0)                                     # seated
        assert math.dist((l.loc.x, l.loc.y), (e.loc.x, e.loc.y)) > 1500, 'the walk is too short for her to sit unseen'
        for name, target in (('Enzo at the ashtray', (e.loc.x, e.loc.y, 165.0)), ('the study doors', (1010.0, 475.0, 150.0))):
            hit = first_hit(w, eye, target, skip=soft)
            assert hit is None, 'Lucia cannot see %s: %s (%s)' % (name, hit, installed)
        far = tuple(eye[k] + TO_MOON[k] * 2500.0 for k in range(3))
        hit = first_hit(w, eye, far, skip=lambda a: soft(a) and 'Crown' not in a.label)
        assert hit is None, 'the bench is not in moonlight (CASE.md: she reads by moonlight): ' + str(hit)


def test_the_lemon_walk_stays_dark_and_the_ashtray_holds_no_cigarette_end():
    w, _ = build('all')
    for a in w.actors:
        if a.kind == 'PointLight' and a.folder.startswith('Grounds'):
            assert a.loc.x < 630, 'no light east of the parlor: ' + a.label
        if a.folder.startswith('Grounds'):
            assert 'cigar' not in a.label.lower() and 'butt' not in a.label.lower()
            assert 'Ashtray' not in getattr(a.obj, 'path', '') or a.label.startswith('Ashtray_'), 'no ashtray mesh from a pack (C16)'
    assert 'Mark_C12' in marks(w)


def test_the_player_can_walk_from_the_parlor_to_every_new_place():
    # flood fill on a 10 cm grid at knee height through everything solid, including unseen blockers
    w, _ = build('none')
    solid = [a for a in w.actors if a.kind == 'mesh' and a.static_mesh_component.collision and not a.folder.startswith('Study/Doors')
             and a.label not in ('Gate_Study_R1', 'Door_Study_French_Closed')]
    boxes = []
    for a in solid:
        pts, z0, z1 = a.footprint()
        if z0 < 60 and z1 > 25:                                     # in the way of a walker's legs or body
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            boxes.append((min(xs) - 17, min(ys) - 17, max(xs) + 17, max(ys) + 17))   # grown by a slim capsule radius
    cell = 10.0
    blocked = lambda x, y: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)
    start = (0, 0)
    goals = {'study desk': (1010, 250), 'behind the study desk': (900, -60), 'the side table': (1060, 230), 'ashtray': (1560, 610), 'bench': (3170, 575), 'top of the steps': (-600, 680), 'dinner table': (150, 620)}
    seen, todo = {start}, [start]
    while todo:
        cx, cy = todo.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (cx + dx, cy + dy)
            x, y = n[0] * cell, n[1] * cell
            if n in seen or not (-950 < x < 3300 and -450 < y < 960) or blocked(x, y):
                continue
            seen.add(n)
            todo.append(n)
    for name, (x, y) in goals.items():
        assert (round(x / cell), round(y / cell)) in seen, 'cannot walk to the ' + name


# ---------------------------------------------------------------------------------------------------
COL = {'Walnut': '#5a3d2a', 'Plaster': '#e6dfcf', 'Stucco': '#ddd5c2', 'Terracotta': '#a8694d', 'Limestone': '#d2c5a8', 'Marble': '#ece3d2',
       'Brass': '#c79a45', 'Linen': '#e3d8bf', 'Plum': '#5a2a49', 'Velvet': '#33407d', 'Shutter': '#6f8f86', 'Iron_Black': '#222', 'Iron_White': '#e4e0d6',
       'Soot': '#1a1616', 'Sea': '#1f4372', 'Lampshade': '#f2c877', 'Baize': '#2c5d46', 'Mirror': '#6d6257', 'Shell': '#f4f0e6', 'Rug': '#27356a',
       'Paving': '#c9bda6', 'Leather': '#4a2f1e', 'Silk_Red': '#b3122b', 'Perfume': '#c98a35', 'Book_Green': '#2c4a3a', 'Book_Navy': '#27335c',
       'Book_Tan': '#8a6a45', 'Paper_Ivory': '#efe7d2', 'Paper_Burnt': '#221b17', 'Leaf': '#27452f', 'Soil': '#3a2c22', 'Bottle': '#1c3a28',
       'Majolica_Blue': '#2a5ca0', 'Majolica_Yellow': '#e8c547', 'Candle_Flame': '#ffc872', 'Rug_Plum': '#4a2040'}


def colour(a):
    for mm in a.static_mesh_component.materials.values():
        name = getattr(mm, 'path', '').split('/')[-1]
        for k in sorted(COL, key=len, reverse=True):
            if k in name:
                return COL[k]
    return '#8d8a80' if a.obj.path.startswith('/Game/Fab') or '/GV_' in a.obj.path else '#b9b4a8'


def plan(w, region, title, out, scale=1.0, notes=(), moon=False, label_marks=True, zmax=330.0):
    x0, y0, x1, y1 = region
    W, H = (x1 - x0) * scale, (y1 - y0) * scale
    px = lambda x, y: ((x - x0) * scale, (y - y0) * scale + 46)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="Helvetica, Arial, sans-serif">' % (W, H + 76, W, H + 76),
         '<rect width="100%" height="100%" fill="#0e1a3a"/>', '<text x="14" y="30" fill="#f2e9d0" font-size="20" font-weight="bold">%s</text>' % title]
    acts = [a for a in w.actors if visible(a) and not any(k in a.label for k in ('Ceiling', 'Beam', 'Rafter', '_Cap', 'Sea', 'Fruit', 'Capri', 'Lampara', 'OverDoor', 'CurtainRod', 'Transom', 'Fanlight', 'Arch_'))]
    drawn = []
    for a in acts:
        pts, z0, z1 = a.footprint()
        if z0 > zmax or max(p[0] for p in pts) < x0 or min(p[0] for p in pts) > x1 or max(p[1] for p in pts) < y0 or min(p[1] for p in pts) > y1:
            continue
        drawn.append((z1, a, pts))
    for z1, a, pts in sorted(drawn, key=lambda t: t[0]):
        round_ = not a.obj.path.endswith('SM_Cube')
        if 'Baluster' in a.label:
            cx, cy = px(a.loc.x, a.loc.y)
            s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#d2c5a8"/>' % (cx, cy, 5 * scale))
        elif round_ and abs(a.scale.x - a.scale.y) < 1e-6:
            cx, cy = px(a.loc.x, a.loc.y)
            s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#000" stroke-opacity=".35" stroke-width=".5"/>' % (cx, cy, a.scale.x * 50 * scale, colour(a)))
        else:
            s.append('<polygon points="%s" fill="%s" stroke="#000" stroke-opacity=".35" stroke-width=".5"/>' % (' '.join('%.1f,%.1f' % px(*p) for p in pts), colour(a)))
    if moon:        # where moonlight through the French doors lands on the floor
        k = 1.0 / math.tan(math.radians(28.0))
        dx, dy = -TO_MOON[0] / math.hypot(TO_MOON[0], TO_MOON[1]), -TO_MOON[1] / math.hypot(TO_MOON[0], TO_MOON[1])
        far = 176 * k
        quad = [(932, 400), (1088, 400), (1088 + dx * far, 400 + dy * far), (932 + dx * far, 400 + dy * far)]
        s.append('<polygon points="%s" fill="#b9d2ff" fill-opacity=".28" stroke="#b9d2ff" stroke-dasharray="4 3"/>' % ' '.join('%.1f,%.1f' % px(*p) for p in quad))
    for a in w.actors:
        if not (x0 <= a.loc.x <= x1 and y0 <= a.loc.y <= y1):
            continue
        cx, cy = px(a.loc.x, a.loc.y)
        if a.kind in ('PointLight', 'SpotLight'):
            r = (a.static_mesh_component.radius or 300) * scale * 0.45
            warm = '#ffb347' if (a.static_mesh_component.props.get('temperature') or 2700) < 2300 else '#ffd88a'
            s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity=".16"/><circle cx="%.1f" cy="%.1f" r="4" fill="%s"/>' % (cx, cy, r, warm, cx, cy, warm))
        elif (a.kind == 'TargetPoint' or 'Evidence' in a.tags) and label_marks and 'RoomTone' not in a.label:
            s.append('<path d="M%.1f %.1f h10 m-5 -5 v10" stroke="#fff" stroke-width="1.6"/>' % (cx - 5, cy))
            s.append('<text x="%.1f" y="%.1f" fill="#fff" font-size="11" stroke="#0e1a3a" stroke-width="2.5" paint-order="stroke">%s</text>' % (cx + 7, cy - 5, a.tags[0] if 'Evidence' in a.tags else a.label.replace('Mark_', '')))
    bx, by = 16, H + 46 + 18
    s.append('<path d="M%d %d h%.1f" stroke="#f2e9d0" stroke-width="3"/><text x="%.1f" y="%d" fill="#f2e9d0" font-size="12">1 m</text>' % (bx, by, 100 * scale, bx + 100 * scale + 8, by + 4))
    s.append('<text x="%.1f" y="%d" fill="#f2e9d0" font-size="12">North is up. The sea is south.</text>' % (bx + 100 * scale + 50, by + 4))
    for i, t in enumerate(notes):
        s.append('<text x="%.1f" y="%d" fill="#f2e9d0" font-size="12" text-anchor="end">%s</text>' % (W - 14, 22 + i * 15, t))
    s.append('</svg>')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as f:
        f.write('\n'.join(s))


def test_the_passage_is_shut_and_has_every_fuse():
    w, _ = build('none')
    caps = [a for a in w.actors if a.label.startswith('Fuse_') and a.label.endswith('_Cap')]
    assert len(caps) == 6, 'all six fuses are in place: the cupboard is not a clue'
    assert [a.label for a in w.actors if a.kind == 'PointLight' and a.folder.startswith('Passage')] == ['Bulb_Passage']
    assert not any(a.label in ('Door_Service_Closed', 'ServiceDoor_Knob') for a in w.actors)
    leaf = [a for a in w.actors if a.label == 'ServiceDoor_Leaf'][0]
    assert abs(leaf.rot.yaw - 90.0) < 0.01 and leaf.static_mesh_component.collision, 'the service door is shut and solid'


JETTY_SET = {'BUILD_JETTY_SET': True}


def capri_lights_seen(w, eye):
    """How many of Capri's lights have a clear straight line to the eye."""
    land = [a for a in w.actors if visible(a) and (a.folder.startswith(('Vista/Cliff', 'Vista/Jetty', 'Blockout', 'Study/Shell', 'Grounds')) and not soft(a))]
    hills = [a for a in w.actors if a.label in ('Capri_Solaro', 'Capri_Tiberio', 'Capri_Saddle')]

    def in_hill(h, x, y, z):
        return ((x - h.loc.x) / (h.scale.x * 50)) ** 2 + ((y - h.loc.y) / (h.scale.y * 50)) ** 2 + ((z - h.loc.z) / (h.scale.z * 50)) ** 2 < 0.98

    seen = 0
    for l in [a for a in w.actors if a.label.startswith('Capri_Light_')]:
        tgt = (l.loc.x, l.loc.y, l.loc.z)
        blocked = False
        for i in range(1, 600):
            t = (i / 600.0) ** 2 if i < 300 else i / 600.0          # fine steps near the eye, where the land is
            x, y, z = (eye[k] + (tgt[k] - eye[k]) * t for k in range(3))
            if (t < 0.12 and any(inside(a, x, y, z) for a in land)) or any(in_hill(h, x, y, z) for h in hills):
                blocked = True
                break
        seen += 0 if blocked else 1
    return seen


def test_the_jetty_set_is_not_built():
    if 'vista' not in ROOMS:
        return
    w, r = build('none')
    assert r['vista']['jetty_set'] is False
    held = [a.label for a in w.actors if a.folder.startswith(('Vista/Jetty', 'Vista/Capri', 'Vista/Lights')) or a.label in ('Post_Jetty', 'Mark_Opening_Jetty', 'Mark_Cam_Jetty_Villa', 'Mark_Launch_Dawn')]
    assert not held, held
    assert any(a.label.startswith('Lampara_') for a in w.actors) and any(a.label == 'Cliff_Main' for a in w.actors)


def test_the_villa_can_be_seen_from_the_jetty_and_the_jetty_is_the_only_new_light():
    if 'vista' not in ROOMS:
        return
    w, r = build('none', JETTY_SET)
    m = marks(w)
    j = m['Mark_Opening_Jetty']
    eye = (j.loc.x, j.loc.y, j.loc.z + 165.0)
    for name, target in (('the terrace lanterns', (200.0, 450.0, 236.0)), ('the fanlight of the middle arch', (0.0, 428.0, 250.0))):
        hit = first_hit(w, eye, target, skip=soft, step=6.0)
        assert hit is None, 'from the jetty, %s is hidden by %s' % (name, hit)
    assert [a.label for a in w.actors if a.kind == 'PointLight' and a.folder.startswith('Vista')] == ['Lamp_Jetty']
    assert r['vista']['capri_lights'] >= 40
    # Capri from the jetty end: most of its lights must be in clear view to the north (CASE.md: "watching the lights of Capri")
    lights = [a for a in w.actors if a.label.startswith('Capri_Light_')]
    seen = capri_lights_seen(w, eye)
    assert seen >= 0.7 * len(lights), 'only %d of %d Capri lights can be seen from the jetty end' % (seen, len(lights))
    # nothing of the cliff rises above the deck where the jetty, its shelf and the boathouse stand
    deck = r['vista']['jetty']['deck']
    for a in w.actors:
        if a.folder.startswith('Vista/Cliff'):
            pts, z0, z1 = a.footprint()
            jx = r['vista']['jetty']['x']
            samples = [(dx, y) for y in range(13000, 14601, 100) for dx in (-150, 0, 150)]
            samples += [(-500, 12600), (500, 12600), (-400, 12200), (300, 12300)]
            for (dx, y) in samples:
                assert not inside(a, jx + dx, y, z1) or z1 <= deck, a.label + ' buries the jetty'
    # nothing of the vista rises into the places the player walks
    for a in w.actors:
        if a.folder.startswith('Vista/Cliff'):
            pts, z0, z1 = a.footprint()
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if max(xs) > -630 and min(xs) < 3290 and max(ys) > -430 and min(ys) < 930:
                assert z1 <= -20, a.label + ' pokes through a floor'
            if max(xs) > -1072 and min(xs) < -630 and max(ys) > 270 and min(ys) < 830:
                assert z1 <= -180, a.label + ' pokes through the garden steps'


def test_darker_places_get_a_wider_locked_exposure_and_few_shadow_lights():
    if 'post' not in ROOMS:
        return
    w0, r0 = build('none')
    assert sorted(r0['post']['exposure']) == ['GardenSteps', 'LemonWalk'], 'Post_Jetty waits with the jetty set'
    w, r = build('none', JETTY_SET)
    e = r['post']['exposure']
    assert -2.2 < e['GardenSteps'] < e['LemonWalk'] < e['Jetty'], 'terrace (-2.2) < steps < walk < jetty'
    vols = [a for a in w.actors if a.kind == 'PostProcessVolume' and a.folder == 'Post']
    assert len(vols) == 3 and all(0 < a.props.get('priority') < 1 for a in vols), 'outdoor volumes rank below the rooms'
    for root in ('Study', 'Grounds', 'Passage', 'Vista'):
        casters = [a.label for a in w.actors if a.kind == 'PointLight' and a.folder.startswith(root) and a.static_mesh_component.props.get('cast_shadows')]
        assert len(casters) <= 2, 'too many shadow-casting lights in %s: %s' % (root, casters)


def draw_plans():
    w, r = build('none')
    out = os.path.join(ROOT, 'docs', 'rooms') + os.sep
    plan(build('all')[0], (590, -240, 1440, 470), 'The study as built: 7.7 m x 6.0 m, ceiling 4.0 m', out + 'study_plan.svg', 1.5,
         ('Crosses are the clues. Pale blue: moonlight through the doors.', 'Warm discs: the desk lamp and the soft fill. No other light.'), moon=True)
    plan(w, (1200, 380, 3320, 960), 'The lemon walk: 18.3 m of shell path, moonlit only', out + 'lemon_walk_plan.svg', 0.62,
         ('Ashtray at the head; Lucia on the bench 15.6 m away, in moonlight past the last tree.',))
    plan(w, (-1130, 250, 700, 960), 'West terrace: the garden steps and the dinner table', out + 'terrace_west_plan.svg', 0.7,
         ('Nico stood on the steps; the study doors are 18 m east along the terrace.',))
    if 'vista' in ROOMS:
        plan(build('none', JETTY_SET)[0], (-10500, -3200, 5500, 15400), 'The island, the cove and the jetty (jetty held back: BUILD_JETTY_SET)', out + 'vista_plan.svg', 0.06,
             ('The jetty end looks north over open water to Capri, and north-north-east across the cove to the villa.',), label_marks=True, zmax=1e9)
    if 'passage' in ROOMS:
        plan(w, (-960, -440, -560, -150), 'The service passage and the fuse cupboard', out + 'passage_plan.svg', 2.2)
    return r


if __name__ == '__main__':
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
                print('PASS', name)
            except AssertionError as e:
                fails += 1
                print('FAIL', name, '-', e)
    rep = draw_plans()
    print(json.dumps({k: {'pieces': v['pieces'], 'from_shapes': len(v.get('built_from_shapes', []))} for k, v in rep.items()}))
    sys.exit(1 if fails else 0)
