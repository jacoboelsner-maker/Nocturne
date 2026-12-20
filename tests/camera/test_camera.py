"""Dry-run checks for the cinematic camera: the interview rigs, the grammar and the Level Sequences.
Run: python3 tests/camera/test_camera.py   (no Unreal needed)

Like tests/rooms, this runs the editor scripts against a stand-in for the `unreal` module. It checks
geometry (where each camera stands and what lies between it and its subject), the rules, and that the
sequences cover the story's beats. It cannot check that Unreal's Sequencer accepts the calls, or how
anything looks."""
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'rooms'))
sys.path.insert(0, ROOT)
import fake_unreal as fu                      # noqa: E402
import test_rooms as tr                       # noqa: E402
from tools.camera import director             # noqa: E402
from tools.suspect_brain import voice         # noqa: E402

T = os.path.join(ROOT, 'tools', 'unreal') + os.sep
KIT = T + 'villa_kit.py'
CAM = [KIT, T + 'camera_values.py', T + 'build_interview_cameras.py']
SEQ = [KIT, T + 'sequence_values.py', T + 'build_sequences.py']
_w = {}


def world():
    if 'w' not in _w:
        w = fu.World('none')
        fu.run(w, [T + 'build_parlor_blockout.py'])
        fu.run(w, [T + 'dress_parlor_values.py', T + 'dress_parlor.py'])
        for room, files in tr.ROOMS.items():
            fu.run(w, files)
        _w['cam'] = json.loads(fu.run(w, CAM))
        _w['seq'] = json.loads(fu.run(w, SEQ))
        _w['w'] = w
    return _w['w'], _w['cam'], _w['seq']


def solids(w):
    return [a for a in w.actors if a.kind == 'mesh' and tr.visible(a) and not tr.soft(a) and not a.folder.startswith('Cameras')]


def inside_any(w, p):
    return [a.label for a in solids(w) if tr.inside(a, *p)]


def clear_line(w, p, q, stop_short=25.0):
    """First solid between p and q, ignoring the last stop_short cm (the subject itself and what it sits on)."""
    d = math.dist(p, q)
    t = max(0.0, (d - stop_short) / d)
    q2 = tuple(p[k] + (q[k] - p[k]) * t for k in range(3))
    return tr.first_hit(w, p, q2, skip=lambda a: tr.soft(a) or a.folder.startswith('Cameras'), step=4.0)


def off_axis(pos, look, point):
    """Horizontal and vertical angle (degrees) between a camera's aim and a point."""
    def ang(v):
        return math.degrees(math.atan2(v[1], v[0])), math.degrees(math.atan2(v[2], math.hypot(v[0], v[1])))
    a = ang([look[k] - pos[k] for k in range(3)])
    b = ang([point[k] - pos[k] for k in range(3)])
    dh = (b[0] - a[0] + 180.0) % 360.0 - 180.0
    return dh, b[1] - a[1]


def half_fov(focal, sensor=36.0):
    return math.degrees(math.atan(sensor / 2.0 / focal))


def in_frame(pos, look, focal, point, margin=1.0):
    dh, dv = off_axis(pos, look, point)
    return abs(dh) < half_fov(focal) * margin and abs(dv) < half_fov(focal, 20.25) * margin


# ---------------------------------------------------------------------------------------------------
def test_scripts_run_and_rerun_cleanly():
    w, cam, seq = world()
    n, s = len(w.actors), len(w.sequences)
    fu.run(w, CAM)
    fu.run(w, SEQ)
    assert len(w.actors) == n and len(w.sequences) == s == 10, 'a rerun changed the level'
    assert not cam['warnings'] and not seq['warnings'], (cam['warnings'], seq['warnings'])


def test_every_interview_camera_stands_in_free_air_with_a_clear_view_of_the_face():
    w, cam, _ = world()
    assert sorted(cam['rigs']) == ['Enzo', 'Lucia', 'Nico']
    for name, rig in cam['rigs'].items():
        assert sorted(rig['shots']) == sorted(director.SHOTS), name
        for shot, s in rig['shots'].items():
            pos = tuple(s['pos'])
            assert -600 < pos[0] < 600 and -400 < pos[1] < 400 and 60 < pos[2] < 230, '%s %s stands outside the parlor: %s' % (name, shot, pos)
            hit = inside_any(w, pos)
            assert not hit, '%s %s stands inside %s' % (name, shot, hit)
            target = tuple(rig['eyes']) if shot != 'Hands' else tuple(rig['hands'])
            hit = clear_line(w, pos, target)
            assert hit is None, '%s %s: %s is between the camera and the %s' % (name, shot, hit, 'hands' if shot == 'Hands' else 'eyes')
            if shot != 'Hands':
                assert in_frame(pos, s['look'], s['focal'], rig['eyes'], 0.6), '%s %s: the eyes are near the edge of frame' % (name, shot)


def test_a_seated_face_is_framed_as_well_as_a_standing_one():
    w, cam, _ = world()
    for name, rig in cam['rigs'].items():
        for shot in ('OTS', 'Close', 'Push'):
            s = rig['shots'][shot]
            assert abs(s['pos'][2] - rig['eyes'][2]) <= 10, '%s %s: camera is not at the eye line' % (name, shot)
    # same lens and distance for all three: nobody is shot bigger, lower or closer than the others
    for shot in director.SHOTS:
        d = {n: round(math.dist(r['shots'][shot]['pos'], r['eyes'])) for n, r in cam['rigs'].items()}
        f = {r['shots'][shot]['focal'] for r in cam['rigs'].values()}
        assert len(set(d.values())) == 1 and len(f) == 1, 'the three are not shot alike in %s: %s' % (shot, d)


def test_the_camera_stays_on_one_side_of_the_line_and_the_push_moves_straight_in():
    w, cam, _ = world()
    for name, rig in cam['rigs'].items():
        mark = [a for a in w.actors if a.label == 'Mark_Interview_' + name][0]
        yaw = math.radians(mark.rot.yaw)
        right = (-math.sin(yaw), math.cos(yaw))
        for shot, s in rig['shots'].items():
            side = (s['pos'][0] - mark.loc.x) * right[0] + (s['pos'][1] - mark.loc.y) * right[1]
            assert side > 0, '%s %s crosses the line' % (name, shot)
        c, p = rig['shots']['Close'], rig['shots']['Push']
        assert math.dist(p['pos'], rig['eyes']) < math.dist(c['pos'], rig['eyes']) - 40
        dh, dv = off_axis(c['pos'], c['look'], p['pos'])
        assert abs(dh) < 4 and abs(dv) < 4, '%s: the push drifts sideways' % name


def test_what_is_behind_each_suspect():
    w, cam, _ = world()
    by = {a.label: a for a in w.actors}
    # no clock face in any of Lucia's frames
    for shot, s in cam['rigs']['Lucia']['shots'].items():
        for clock, pt in (('Mantel_Clock', (572, 0, 175)), ('Longcase_Clock', (330, -383, 150))):
            assert not in_frame(s['pos'], s['look'], s['focal'], pt, 1.15), 'Lucia %s has the %s in frame' % (shot, clock)
    # Enzo: the drinks cart and its sconce are behind him in the close shots
    e = cam['rigs']['Enzo']
    sconce = by['Sconce_Trolley']
    for shot, pt, what in (('OTS', (sconce.loc.x, sconce.loc.y, sconce.loc.z), 'sconce'), ('Close', (-80.0, -355.0, 95.0), 'decanters on the cart')):
        s = e['shots'][shot]
        assert in_frame(s['pos'], s['look'], s['focal'], pt, 1.0), 'Enzo %s: the %s is out of frame' % (shot, what)
        assert math.dist(s['pos'], pt) > math.dist(s['pos'], e['eyes']) + 100
    # Nico: the line through his eyes leaves by the west arch (x -480..-320 at y 400)
    n = cam['rigs']['Nico']
    for shot in ('OTS', 'Close', 'Push'):
        p, q = n['shots'][shot]['pos'], n['eyes']
        t = (400.0 - p[1]) / (q[1] - p[1])
        x, z = p[0] + (q[0] - p[0]) * t, p[2] + (q[2] - p[2]) * t
        assert t > 1 and -480 < x < -320 and z < 220, 'Nico %s: the arch is not behind him (x %.0f)' % (shot, x)


def test_grammar_file_matches_the_code_and_speaks_the_engine_s_language():
    path = os.path.join(ROOT, 'data', 'camera', 'interview_grammar.json')
    doc = json.load(open(path, encoding='utf-8'))
    assert doc['rules'] == json.loads(json.dumps(director.RULES)), 'run: python -m tools.camera.director'
    assert tuple(doc['registers']) == tuple(voice.STATES)
    gestures = set()
    for v in voice.VOICES.values():
        for st in v['states'].values():
            gestures |= set(st['gestures'])
    for g in director.RULES['insert_gestures']:
        assert g in gestures, 'the grammar names a gesture the voice bible does not have: ' + g
    src = open(os.path.join(ROOT, 'tools', 'suspect_brain', 'engine.py')).read()
    for k in ('"register"', '"gesture"', '"pause_ms"', '"tell"', '"presented"', '"layer"', '"pressure"'):
        assert k in src, 'the engine no longer emits ' + k


def _turn(beat, pressure=0, state=None):
    st = state or director.new_state()
    if not st['in_interview']:
        director.begin(st)
    return director.turn(st, beat, pressure), st


def test_grammar_rules():
    st = director.new_state()
    b = director.begin(st)
    assert b[0]['shot'] == 'Two' and b[1]['shot'] == 'OTS' and st['shot'] == 'OTS'
    # calm and unpressed: nothing moves
    assert _turn({'register': 'calm', 'gesture': 'still'})[0] == []
    # pressure alone: the close shot, then a slow creep that never reaches the full push
    cmds, st = _turn({'register': 'calm'}, 55)
    assert cmds[0] == {'at': 'beat', 'do': 'cut', 'shot': 'Close', 'focus': 'eyes'}
    push = [c for c in cmds if c['do'] == 'push'][0]
    assert 0 < push['to'] <= director.RULES['creep_max'] and push['seconds'] >= 4.0
    assert _turn({'register': 'calm'}, 100)[0][-1]['to'] == director.RULES['creep_max']
    # a lie exposed: close, and the 1.5 s push STYLE.md asks for
    cmds, st = _turn({'register': 'caught', 'pause_ms': 900})
    assert cmds[0]['shot'] == 'Close' and cmds[1] == {'at': 'beat', 'do': 'push', 'to': 1.0, 'seconds': 1.5}
    # the truth: the camera stops
    cmds, st = _turn({'register': 'cracking', 'layer': 'L3', 'pause_ms': 1800}, 70, st)
    assert any(c['do'] == 'hold' for c in cmds) and not any(c['do'] == 'cut' for c in cmds)
    # Lucia hands over the letter, Nico shows his cufflinks: the hands, once the words are out
    for layer in ('L2', 'N4'):
        cmds, _ = _turn({'register': 'cracking', 'layer': layer})
        ins = [c for c in cmds if c.get('shot') == 'Hands']
        assert len(ins) == 1 and ins[0]['at'] == 'done' and ins[0]['then'] == 'Close'
    # evidence: the thing sharp first, then the focus goes to the eyes
    cmds, _ = _turn({'register': 'evasive', 'presented': ['C09'], 'pause_ms': 0}, 20)
    assert cmds[0]['focus'] == 'evidence' and cmds[0]['item'] == 'C09' and cmds[0]['shot'] == 'OTS'
    assert cmds[1]['do'] == 'rack' and cmds[1]['focus'] == 'eyes' and cmds[1]['after_s'] >= 0.8
    # every cut lands on a joint of the answer
    for beat in ({'register': 'calm', 'gesture': 'light_cigarette'}, {'register': 'caught', 'presented': ['C12']}, {'register': 'cracking', 'layer': 'L2'}):
        for c in _turn(beat, 50)[0]:
            assert c['at'] in director.RULES['cut_points'], c


def test_a_tell_is_never_pointed_at():
    for gesture in ('reach_lighter', 'touch_earring', 'rub_fingertips', 'light_cigarette', 'stub_cigarette'):
        for pressure in (0, 40, 90):
            cmds, st = _turn({'register': 'evasive', 'tell': True, 'gesture': gesture, 'pause_ms': 300}, pressure)
            assert st['shot'] == 'Close', 'a tell must be seen from close'
            assert not any(c.get('shot') == 'Hands' or c['do'] in ('rack', 'push') for c in cmds), 'the camera gives the tell away: %s' % cmds
            assert any(c['do'] == 'hold' for c in cmds)


def test_the_grammar_treats_the_three_suspects_alike():
    import inspect
    assert 'suspect' not in inspect.signature(director.turn).parameters, 'the camera must not know who it is looking at'
    assert not any(n in json.dumps(director.RULES).lower() for n in ('enzo', 'lucia', 'nico'))


def test_optional_inserts_are_rationed():
    st = director.new_state()
    director.begin(st)
    seen = [any(c.get('shot') == 'Hands' for c in director.turn(st, {'register': 'calm', 'gesture': 'light_cigarette'}, 0)) for _ in range(8)]
    assert seen == [True, False, False, False, True, False, False, False], seen


# ---------------------------------------------------------------------------------------------------
def _scene(scene_id):
    d = json.load(open(os.path.join(ROOT, 'data', 'story', 'scenes.json'), encoding='utf-8'))
    return [s for s in d['scenes'] if s['id'] == scene_id][0]['beats']


def test_the_opening_sequences_carry_every_beat_in_order():
    w, _, seq = world()
    S = seq['sequences']
    beats = [b['id'] for b in _scene('OPENING')]
    first_person = ['OPEN_220', 'OPEN_230', 'OPEN_240', 'OPEN_250', 'OPEN_260']       # the player at the desk
    prompts = ['OPEN_420', 'OPEN_430', 'OPEN_440']                                    # shown once play has begun
    got = []
    for name in ('SEQ_Opening_A', 'SEQ_Opening_B', 'SEQ_Opening_C'):
        marked = sorted(w.sequences['/Game/Nocturne/Cinematics/' + name].marked)
        assert [f for f, _ in marked] == sorted(f for f, _ in marked)
        got += [label for _, label in marked]
        if name == 'SEQ_Opening_A':
            got += first_person
    assert got + prompts == beats, 'beats missing or out of order: %s' % (sorted(set(beats) ^ set(got + prompts)))
    # nothing of the jetty is shown (D20): the jetty beats play over black
    a = {s['id']: s for s in S['SEQ_Opening_A']['shots']}
    assert a['A1_Black_Toast']['black'] and a['A2_Black_2245']['black']
    assert not [x.label for x in w.actors if x.folder.startswith('Vista/Jetty')]


def test_the_dawn_sequences_carry_every_beat_for_every_ending():
    w, _, seq = world()
    tails = {'THE_TRUTH': ['SEQ_Dawn_Truth'], 'ENOUGH': ['SEQ_Dawn_Enough'], 'NOT_ENOUGH': ['SEQ_Dawn_NotEnough'],
             'WRONG_LUCIA': ['SEQ_Dawn_WrongLucia', 'SEQ_Dawn_LastShot'], 'WRONG_NICO': ['SEQ_Dawn_WrongNico', 'SEQ_Dawn_LastShot']}
    beats = _scene('DAWN_ARRIVAL')
    shared = [b['id'] for b in beats if 'for' not in b]
    assert [l for _, l in sorted(w.sequences['/Game/Nocturne/Cinematics/SEQ_Dawn'].marked)] == shared
    for ending, names in tails.items():
        want = [b['id'] for b in beats if ending in b.get('for', '').split(',')]
        got = [l for n in names for _, l in sorted(w.sequences['/Game/Nocturne/Cinematics/' + n].marked)]
        assert got == want, '%s: %s' % (ending, sorted(set(got) ^ set(want)))


def test_each_sequence_is_well_formed():
    w, _, seq = world()
    for path, s in w.sequences.items():
        name = path.split('/')[-1]
        rep = seq['sequences'][name]
        assert s.start == 0 and s.end == rep['frames'] and s.end == rep['shots'][-1]['to'], name
        cuts = [t for t in s.tracks if t.kind == 'MovieSceneCameraCutTrack'][0]
        ranges = sorted(c.range for c in cuts.sections)
        lit = [(r['from'], r['to']) for r in rep['shots'] if not r['black']]
        assert ranges == lit and all(c.camera is not None for c in cuts.sections), name + ': camera cuts do not match the shots'
        for a, b in zip(rep['shots'], rep['shots'][1:]):
            assert a['to'] == b['from'], name
        fade = [t for t in s.tracks if t.kind == 'MovieSceneFadeTrack'][0].sections[0].channels[0].keys
        assert fade == sorted(fade) and len({f for f, _ in fade}) == len(fade), name + ': fade keys collide'
        for r in rep['shots']:                      # black where black is asked for, clear in the middle of a lit shot
            mid = (r['from'] + r['to']) // 2
            before = [v for f, v in fade if f <= mid]
            after = [v for f, v in fade if f >= mid]
            assert before and after and before[-1] == after[0] == (1.0 if r['black'] else 0.0), '%s %s: fade is wrong at its middle' % (name, r['id'])
        for b in s.bindings:
            for t in b.tracks:
                for sec in t.sections:
                    for ch in sec.channels:
                        for f, v in ch.keys:
                            assert sec.range[0] <= f < sec.range[1], '%s: a key lies outside its section' % name
                            assert not isinstance(v, float) or math.isfinite(v)
        assert 3.0 <= rep['seconds'] <= 90.0


def test_every_sequence_camera_stands_in_free_air_and_sees_its_subject():
    w, _, seq = world()
    for name, rep in seq['sequences'].items():
        for r in rep['shots']:
            if r['black']:
                continue
            for p, look in ((tuple(r['p0']), tuple(r['look0'])), (tuple(r['p1']), tuple(r['look1']))):
                hit = inside_any(w, p)
                assert not hit, '%s %s: the camera is inside %s' % (name, r['id'], hit)
                hit = clear_line(w, p, look, stop_short=45.0)
                assert hit is None, '%s %s: %s hides the subject' % (name, r['id'], hit)


def test_the_dawn_adds_no_light_to_the_night_and_the_launch_keeps_to_open_water():
    w, _, seq = world()
    lights = [a for a in w.actors if a.folder.startswith('Cameras') and 'Light' in str(a.kind)]
    assert [a.label for a in lights] == ['Dawn_Sun'] and lights[0].light_component.intensity == 0.0
    launch = [a for a in w.actors if a.label == 'Dawn_Launch'][0]
    assert launch.footprint()[2] < -3000.0, 'the launch must wait out of sight, under the sea'
    lp = seq['sequences']['SEQ_Dawn']['launch']
    rock = [a for a in w.actors if a.folder.startswith('Vista/Cliff')]
    for i in range(41):
        u = i / 40.0
        x, y = (lp['from'][k] + (lp['to'][k] - lp['from'][k]) * u for k in range(2))
        hit = [a.label for a in rock if tr.inside(a, x, y, -2990.0)]
        assert not hit, 'the launch sails through %s' % hit
    night = [n for n, s in w.sequences.items() if 'Opening' in n and any(isinstance(b.obj, fu.FakeActor) and b.obj.label in ('Dawn_Sun', 'Moon') for b in s.bindings)]
    assert not night, 'an opening sequence changes the light'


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
    sys.exit(1 if fails else 0)
