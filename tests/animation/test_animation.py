"""Dry-run checks for the suspects' bodies: where the hands can go, where the seated ones sit, and the
two editor scripts. Run: python3 tests/animation/test_animation.py   (no Unreal needed)

Like tests/camera, this runs the editor scripts against a stand-in for the `unreal` module and checks
geometry on bodies of the right height drawn from a few proportions. It cannot tell whether a
MetaHuman's arm really reaches, whether the animation graph does what the data says, or how any of it
looks: nobody has seen it."""
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'rooms'))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'camera'))
sys.path.insert(0, ROOT)
import fake_unreal as fu                      # noqa: E402
import test_camera as tc                      # noqa: E402
from tools.suspect_voice import body          # noqa: E402

T = os.path.join(ROOT, 'tools', 'unreal') + os.sep
FILES = [T + 'villa_kit.py', T + 'camera_values.py', T + 'body_values.py', T + 'build_suspect_anim.py']


def values():
    g = {}
    for f in ('camera_values.py', 'body_values.py'):
        with open(T + f, encoding='utf-8') as fh:
            exec(compile(fh.read(), f, 'exec'), g)
    return g


V = values()
PLACES, ANCHORS = V['PLACES'], V['BODY_ANCHORS']


def room_point(p, f, r, z):
    a = math.radians(p['yaw'])
    return (p['x'] + f * math.cos(a) - r * math.sin(a), p['y'] + f * math.sin(a) + r * math.cos(a), p['z'] + z)


def at(name, anchor):
    return V['anchor_point'](name, anchor, PLACES[name])


def reach(name, side, anchor):
    return math.dist(at(name, anchor), V['nominal_bones'](name, PLACES[name])['shoulder_' + side.lower()])


def lean_of(who, side, anchor):
    """The most any script that sends this hand there leans the body forward, in degrees."""
    most = 0.0
    scripts = list(body.BODY[who].values()) + [s for (w, _, _), s in body.OTHERWISE.items() if w == who] + list(body.FIDGET[who].values())
    for steps in scripts:
        if any(s[0] == body.H and s[1] == side and s[2] == anchor for s in steps):
            most = max([most] + [s[2] for s in steps if s[0] == body.E and s[1] == 'leanFwd'])
    return most


# ---------------------------------------------------------------------------------------------------
def test_the_values_name_the_places_the_body_track_sends_weights_for():
    for name in PLACES:
        want = set(body.ANCHORS[name.lower()]['R']) | set(body.ANCHORS[name.lower()]['L'])
        assert set(ANCHORS[name]) == want, (name, set(ANCHORS[name]) ^ want)
        assert PLACES[name]['seated'] == (body.POSTURE[name.lower()] == 'seated'), name
        assert (name in V['SEATS']) == PLACES[name]['seated'], name
        for prop, spec in V['PROPS'].get(name, {}).items():
            curve = spec['in'][1]
            assert curve is None or curve in body.PROPS[name.lower()], (name, prop, curve)
            assert spec['at'] is None or spec['at'] in ANCHORS[name], (name, prop)
        for spec in ANCHORS[name].values():
            assert spec[0] in ('place', 'bone') and (spec[0] == 'place' or spec[1] in V['BODY_BONES']), (name, spec)


def test_a_seated_body_of_that_height_has_its_eyes_where_the_camera_expects_them():
    for name, p in PLACES.items():
        eye = V['nominal_bones'](name, p)['eye'][2]
        assert abs(eye - p['eye']) <= 10.0, '%s: eyes at %.0f cm by height, the cameras assume %.0f' % (name, eye, p['eye'])


def test_every_place_a_hand_goes_is_within_reach_and_in_front_of_the_body():
    for name in PLACES:
        arm = V['nominal_bones'](name, PLACES[name])['arm']
        for side in 'RL':
            for anchor in body.ANCHORS[name.lower()][side]:
                d = reach(name, side, anchor)
                # leaning forward brings the shoulder about 0.7 cm nearer for each degree
                allowed = arm * 1.02 + 0.7 * lean_of(name.lower(), side, anchor)
                # Lucia's earring place was set by picture in play (2026-12-21): the real head bone stands higher than
                # nominal_bones puts it, so by this rule of thumb her ear reads nearer the shoulder than it is
                least = 4.0 if (name, anchor) == ('Lucia', 'ear') else 10.0
                assert least <= d <= allowed, '%s %s: %.0f cm from the shoulder, the arm is %.0f' % (name, anchor, d, arm)
                f, r, z = at(name, anchor)
                assert f > (-6.0 if (name, anchor) == ('Lucia', 'ear') else 0), '%s %s is behind the body' % (name, anchor)
                if anchor != 'breast':
                    assert (r > -12) if side == 'R' else (r < 12), '%s %s: the hand crosses the body' % (name, anchor)


def test_seated_people_sit_on_their_seat_with_their_feet_on_the_floor_in_front():
    w, _, _ = tc.world()
    for name, s in V['SEATS'].items():
        p = PLACES[name]
        hip = room_point(p, 0, 0, s['seat_z'] + s['hip_up'])
        under = [a.label for a in tc.solids(w) if tc.tr.inside(a, hip[0], hip[1], s['seat_z'] - 2)]
        assert under, '%s: nothing to sit on under the hips' % name
        assert not tc.inside_any(w, (hip[0], hip[1], s['seat_z'] + s['hip_up'] + 25)), '%s sits inside something' % name
        for side, (f, r) in s['feet'].items():
            foot = room_point(p, f, r, V['ANKLE_Z'])
            assert not tc.inside_any(w, foot), '%s: the %s foot is inside %s' % (name, side, tc.inside_any(w, foot))
            thigh_and_shin = math.dist((0, 0, s['seat_z'] + s['hip_up']), (f, r, V['ANKLE_Z']))
            leg = 0.49 * V['HEIGHT_CM'][name]
            assert 0.55 * leg <= thigh_and_shin <= 0.92 * leg, '%s: the %s leg cannot fold to that foot' % (name, side)
            assert (r < 0) == (side == 'L'), name


def test_enzos_table_hand_and_ashtray_are_on_the_card_table():
    """The table is round, a metre across, centre (-280, -80), top at 74.4 cm (dress_parlor.py)."""
    p = PLACES['Enzo']
    for anchor, edge in (('table_l', 48.0), ('near', 52.0), ('set', 46.0), ('ashtray', 46.0)):
        x, y, z = room_point(p, *at('Enzo', anchor))
        assert math.hypot(x + 280, y + 80) <= edge, '%s is off the table' % anchor
        assert 76.0 <= z <= 86.0, anchor
    x, y, z = room_point(p, *V['ASHTRAY']['Enzo'])
    assert math.hypot(x + 280, y + 80) <= 42.0 and abs(z - 74.4) < 0.1, 'the ashtray stands on the baize, clear of the edge'
    assert math.hypot(x + 280, y + 80) >= 12.0, 'and clear of the candlestick'
    fx, fy, _ = room_point(p, *at('Enzo', 'ashtray'))
    assert 4.0 <= math.dist((x, y), (fx, fy)) <= 16.0, 'the wrist stops short of the dish and the fingers reach it'


def test_enzos_tell_is_the_size_of_a_breath_and_lucias_and_nicos_are_not():
    """CASE.md: his tells are tiny and only visible up close."""
    def travel(name, gesture):
        steps = body.BODY[name.lower()][gesture]
        (side, place), = {(s[1], s[2]) for s in steps if s[0] == body.H and s[2]}
        rest = body.REST[name.lower()][side]
        home = at(name, rest) if rest else V['nominal_bones'](name, PLACES[name])['pelvis']
        return math.dist(home, at(name, place))
    assert travel('Enzo', 'reach_lighter') <= 10.0
    assert travel('Lucia', 'touch_earring') >= 40.0
    assert travel('Nico', 'rub_fingertips') >= 20.0


def test_each_tell_can_be_seen_in_the_working_shot_and_the_close_one():
    """CLOSEUPS.md 7.2: Lucia's hand at her earring, Enzo's hand on the lighter, Nico's fingertips."""
    _, cam, _ = tc.world()
    tells = {'Lucia': 'ear', 'Enzo': 'near', 'Nico': 'waist'}
    for name, anchor in tells.items():
        shots = cam['rigs'][name]['shots']
        point = room_point(PLACES[name], *at(name, anchor))
        assert tc.in_frame(shots['OTS']['pos'], shots['OTS']['look'], shots['OTS']['focal'], point, 0.95), '%s: the tell is out of the working shot' % name
    ear = room_point(PLACES['Lucia'], *at('Lucia', 'ear'))
    c = cam['rigs']['Lucia']['shots']['Close']
    assert tc.in_frame(c['pos'], c['look'], c['focal'], ear, 0.95), 'her earring hand is out of the close shot'


def test_enzos_lighter_is_what_the_hands_insert_looks_at():
    """C14 is on screen in every interview: the Hands camera aims at the lighter in his left hand, and
    the working shot holds it."""
    _, cam, _ = tc.world()
    rig = cam['rigs']['Enzo']
    wrist = room_point(PLACES['Enzo'], *at('Enzo', 'table_l'))
    assert 8.0 <= math.dist(rig['hands'], wrist) <= 16.0, 'the mark is at the fingers, a hand past the wrist'
    for shot in ('OTS', 'Hands'):
        s = rig['shots'][shot]
        assert tc.in_frame(s['pos'], s['look'], s['focal'], rig['hands'], 0.92), shot
    s = rig['shots']['Hands']
    assert tc.in_frame(s['pos'], s['look'], s['focal'], room_point(PLACES['Enzo'], *at('Enzo', 'set')), 0.95), 'where he sets it down is in the insert too'
    # E4 is played on this insert (CAMERA.md 2.2): the cigarette going out in the ashtray must be in it as well
    assert tc.in_frame(s['pos'], s['look'], s['focal'], room_point(PLACES['Enzo'], *V['ASHTRAY']['Enzo']), 0.95), 'the ashtray is out of the insert'


# --------------------------------------------------------------------------------------------------- the scripts
BONES = ('pelvis', 'spine_03', 'head', 'hand_l', 'hand_r')


def person(world, name, bones=BONES):
    p = PLACES[name]
    nominal = V['nominal_bones'](name, dict(p, seated=False))      # in the editor they stand on their marks

    class Mesh(object):
        def get_name(self):
            return 'Body'

        def does_socket_exist(self, b):
            return str(b) in bones

        def get_socket_location(self, b):
            return fu.Vector(*room_point(p, *nominal.get(str(b), (0.0, 0.0, 100.0))))

        def get_skeletal_mesh_asset(self):
            from unittest.mock import MagicMock
            return MagicMock()

    a = fu.FakeActor('person', object(), fu.Vector(p['x'], p['y'], p['z']), fu.Rotator(0, 0, p['yaw']))
    a.label = 'BP_' + name
    a.components = [Mesh()]
    world.actors.append(a)
    return a


def run_build(world):
    return json.loads(fu.run(world, FILES))


def body_actors(world):
    return [a for a in world.actors if a.folder.startswith('Characters/Body')]


def test_the_script_marks_every_place_and_reruns_cleanly():
    w = fu.World('none')
    who = {n: person(w, n) for n in PLACES}
    r = run_build(w)
    labels = sorted(a.label for a in body_actors(w))
    for name in PLACES:
        for anchor, spec in ANCHORS[name].items():
            a = next(x for x in body_actors(w) if x.label == 'Anchor_%s_%s' % (name, anchor))
            assert [str(t) for t in a.tags] == ['BodyAnchor', name, anchor]
            if spec[0] == 'bone':
                assert a.parent in who[name].components and a.socket == spec[1], 'rides the bone of the right person'
                assert r['anchors'][name][anchor]['rides'] == spec[1]
            else:
                assert a.parent is None and math.dist((a.loc.x, a.loc.y, a.loc.z), room_point(PLACES[name], *spec[1])) < 0.01
    assert {'Seat_Lucia', 'Foot_Lucia_L', 'Foot_Lucia_R', 'Knee_Lucia', 'Seat_Enzo', 'Foot_Enzo_L', 'Foot_Enzo_R', 'Knee_Enzo',
            'Prop_Enzo_Lighter', 'Prop_Enzo_Cigarette', 'Prop_Nico_Letter'} <= set(labels)
    assert not any(l.startswith(('Seat_Nico', 'Foot_Nico')) for l in labels), 'Nico stands'
    assert r['animation_blueprint'] == 'made' and V['ABP_BODY'] in w.created
    assert not r['warnings'] or all('idle' in x for x in r['warnings']), r['warnings']
    others = [a for a in w.actors if not a.folder.startswith('Characters/Body')]
    r2 = run_build(w)
    assert sorted(a.label for a in body_actors(w)) == labels, 'a second run makes the same pieces, once'
    assert [a for a in w.actors if not a.folder.startswith('Characters/Body')] == others, 'and touches nothing else'
    assert r2['animation_blueprint'] == 'kept'


def test_a_bone_riding_place_is_measured_from_the_bone_where_it_is_now():
    """In the editor the people stand, though two of them will sit: the ear's anchor must be at the
    standing head, not where the head will be."""
    w = fu.World('none')
    person(w, 'Lucia')
    r = run_build(w)
    standing = V['nominal_bones']('Lucia', dict(PLACES['Lucia'], seated=False))['head']
    f, r_, up = ANCHORS['Lucia']['ear'][2]
    want = room_point(PLACES['Lucia'], standing[0] + f, standing[1] + r_, standing[2] + up)
    assert math.dist(r['anchors']['Lucia']['ear']['at'], want) < 0.2


def test_without_the_people_it_still_runs_and_says_what_it_could_not_do():
    w = fu.World('none')
    r = run_build(w)
    assert all(v is None for v in r['people'].values())
    assert sum('is not in the level' in x for x in r['warnings']) == 3
    assert r['animation_blueprint'].startswith('not made'), r['animation_blueprint']
    assert V['ABP_BODY'] not in w.created
    for name in PLACES:
        for anchor in ANCHORS[name]:
            a = next(x for x in body_actors(w) if x.label == 'Anchor_%s_%s' % (name, anchor))
            assert a.parent is None
    assert r['base_idle'] is None and any('no standing idle' in x for x in r['warnings'])


def test_a_missing_bone_is_reported_and_the_place_is_still_marked():
    w = fu.World('none')
    person(w, 'Nico', bones=('pelvis', 'head'))
    r = run_build(w)
    assert any('Nico offer_r: no bone spine_03' in x for x in r['warnings']), r['warnings']
    assert r['anchors']['Nico']['offer_r']['rides'] is None and r['anchors']['Nico']['waist']['rides'] == 'pelvis'


def test_the_probe_runs_and_changes_nothing():
    w = fu.World('none')
    person(w, 'Enzo')
    before = len(w.actors)
    r = json.loads(fu.run(w, [T + 'probe_body_anim.py']))
    assert set(r) >= {'classes', 'people', 'idles', 'seated', 'finger_poses', 'abp_suspect_body_exists'}
    assert r['people']['Lucia'].startswith('not in the level')
    assert set(r['people']['Enzo']['bones']) == set(BONES) and 'foot_l' in r['people']['Enzo']['missing_bones']
    assert len(w.actors) == before and not w.created and not w.saved



def _frame_script(rel):
    """INTERVIEW_FRAME and interview_lens from one of the two framing scripts, without the editor."""
    src = open(T + rel, encoding='utf-8').read()
    start = src.index('INTERVIEW_FRAME = ')
    end = src.index('\n\n\n', src.index('def place_camera'))
    g = {'math': math}
    exec(compile('import math\n' + src[start:end], rel, 'exec'), g)
    return g


# Each tell's place, and the lighter at rest (C14: on screen in every interview), must be above the words panel.
SEEN = {'Lucia': ['ear'], 'Nico': ['waist', 'offer_r', 'offer_l'], 'Enzo': ['table_l', 'near', 'set']}


def test_both_framing_scripts_frame_the_interview_the_same_way():
    a, b = _frame_script('frame_interviews.py'), _frame_script(os.path.join('body', 'frame_seated.py'))
    assert a['INTERVIEW_FRAME'] == b['INTERVIEW_FRAME']
    assert a['interview_lens']() == b['interview_lens']()
    for cam in ((100.0, 0.0), (0.0, 250.0), (-120.0, -90.0)):
        assert a['place_camera'](10.0, 20.0, *cam) == b['place_camera'](10.0, 20.0, *cam)
        x, y = b['place_camera'](10.0, 20.0, *cam)
        assert abs(math.hypot(x - 10.0, y - 20.0) - b['INTERVIEW_FRAME']['dist']) < 1e-6


def test_the_interview_lens_stays_a_working_shot_the_same_for_all():
    # D63: one distance and one lens for all three (no one framed bigger: CAMERA.md 2.1), 32 to 50 mm equivalent,
    # looking down no more than 15 degrees from the eyes' own height
    g = _frame_script(os.path.join('body', 'frame_seated.py'))
    fov, tilt = g['interview_lens']()
    mm = 18.0 / math.tan(math.radians(fov / 2.0))          # 36 mm sensor width
    assert 32.0 <= mm <= 50.0, mm
    assert 0.0 < tilt <= 15.0, tilt


def _picture_height(g, bearing, point):
    """Where a point (f, r, z from the eyes, in the suspect's frame) lands down the picture, 0 top to 1 bottom, for the
    interview camera at the eyes' height, dist cm away at `bearing` degrees to the suspect's right of straight ahead."""
    k = g['INTERVIEW_FRAME']
    fov, tilt = g['interview_lens']()
    half_v = math.tan(math.radians(fov / 2.0)) / k['aspect']
    b, t = math.radians(bearing), math.radians(tilt)
    cam = (k['dist'] * math.cos(b), k['dist'] * math.sin(b), 0.0)
    flat = (-math.cos(b), -math.sin(b))                    # the camera faces the eyes in plan, then looks down
    fwd = (flat[0] * math.cos(t), flat[1] * math.cos(t), -math.sin(t))
    up = (flat[0] * math.sin(t), flat[1] * math.sin(t), math.cos(t))
    v = tuple(point[i] - cam[i] for i in range(3))
    depth = sum(v[i] * fwd[i] for i in range(3))
    return 0.5 - sum(v[i] * up[i] for i in range(3)) / (depth * 2.0 * half_v)


def test_the_tells_are_above_the_words_panel_and_the_head_is_in_the_picture():
    g = _frame_script(os.path.join('body', 'frame_seated.py'))
    k = g['INTERVIEW_FRAME']
    for bearing in (0.0, 8.3, 13.0):                       # the Close camera's bearing, and BP_Suspect's first camera's
        assert _picture_height(g, bearing, (0.0, 0.0, k['head_room'])) >= -0.005, 'the top of the head is cut'
        for name, places in SEEN.items():
            p = PLACES[name]
            nb = V['nominal_bones'](name, p)
            # a seated person's eyes as the cameras know them (nearer what play measures than the proportions are)
            eye_z = p['eye'] if p['seated'] else nb['eye'][2]
            for place in places:
                f, r, z = at(name, place)
                y = _picture_height(g, bearing, (f - nb['eye'][0], r, z - eye_z))
                assert y <= k['panel_top'] - 0.01, '%s %s at %.3f down the picture, behind the words panel (%.2f)' % (
                    name, place, y, k['panel_top'])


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
