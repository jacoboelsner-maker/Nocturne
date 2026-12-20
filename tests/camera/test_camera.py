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
    # no clock face behind anyone in the shots that are close-ups (the wide is not one)
    for name, rig in cam['rigs'].items():
        for shot in ('OTS', 'Close', 'Push', 'Hands'):
            s = rig['shots'][shot]
            for clock, pt in (('Mantel_Clock', (572, 0, 175)), ('Longcase_Clock', (330, -383, 150))):
                assert not in_frame(s['pos'], s['look'], s['focal'], pt, 1.15), '%s %s has the %s in frame' % (name, shot, clock)
    # Enzo: the drinks cart is behind him (its sconce lights it from just above the frame)
    e = cam['rigs']['Enzo']
    for shot in ('OTS', 'Close'):
        s = e['shots'][shot]
        pt = (-80.0, -355.0, 95.0)
        assert in_frame(s['pos'], s['look'], s['focal'], pt, 1.0), 'Enzo %s: the decanters on the cart are out of frame' % shot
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
    from tools.suspect_brain import case_data as case
    owners = {}
    for name, sheet in case.SUSPECTS.items():
        for layer in sheet['layers']:
            owners[layer['id']] = name
    # one hands insert each: no suspect gets a camera move the others do not
    assert sorted(owners[l] for l in director.RULES['insert_layers']) == ['enzo', 'lucia', 'nico']


def _turn(beat, pressure=0, state=None):
    st = state or director.new_state()
    if not st['in_interview']:
        director.begin(st)
    return director.turn(st, beat, pressure), st


def test_grammar_rules():
    st = director.new_state()
    b = director.begin(st)
    assert b[0]['shot'] == 'Two' and b[1]['shot'] == 'OTS' and st['shot'] == 'OTS'
    # unpressed talk: nothing moves
    assert _turn({'beat': 'talk'})[0] == []
    # pressure alone: the close shot, then a slow creep that never reaches the full push
    cmds, st = _turn({'beat': 'talk'}, 55)
    assert cmds[0] == {'at': 'beat', 'do': 'cut', 'shot': 'Close', 'focus': 'eyes', 'push_at': 0.0}
    push = [c for c in cmds if c['do'] == 'push'][0]
    assert 0 < push['to'] < director.RULES['creep_max'] and push['seconds'] >= 4.0
    assert _turn({'beat': 'talk'}, 100)[0][-1]['to'] == director.RULES['creep_max']
    # high pressure with no admission is still only the creep: the engine's "caught" register at
    # pressure 60 and over is composure, not a lie exposed
    cmds, _ = _turn({'beat': 'talk', 'register': 'caught', 'pause_ms': 900}, 75)
    assert max(c.get('to', 0) for c in cmds) <= director.RULES['creep_max'] and all(c.get('seconds', 9) >= 4.0 for c in cmds if c['do'] == 'push')
    # an admission: close, the 1.5 s push STYLE.md asks for, a hold, and a slow release after the last word
    # (in play every admission is won with evidence, so the evidence shot comes first and the rest lands on the first word)
    for layer in ('L1', 'N2', 'E1', 'L3'):
        cmds, st = _turn({'beat': 'crack', 'layer': layer, 'presented': ['C09'], 'pause_ms': 900})
        assert [c['do'] for c in cmds] == ['rack', 'rack', 'cut', 'push', 'hold', 'push'], cmds
        assert cmds[0]['focus'] == 'evidence' and cmds[1]['focus'] == 'eyes'
        assert cmds[2]['shot'] == 'Close' and cmds[2]['at'] == 'speech'
        assert cmds[3] == {'at': 'speech', 'do': 'push', 'to': 1.0, 'seconds': 1.5}
        assert cmds[-1] == {'at': 'done', 'after_s': 1.0, 'do': 'push', 'to': director.RULES['creep_max'], 'seconds': 3.0}
        assert not any(c.get('shot') == 'Hands' for c in cmds) and st['shot'] == 'Close'
    # the three admissions that are an action of the hand: the insert once the words are out, then back
    for layer in ('L2', 'N4', 'E4'):
        cmds, _ = _turn({'beat': 'crack', 'layer': layer, 'presented': ['C13']})
        i = [k for k, c in enumerate(cmds) if c.get('shot') == 'Hands']
        assert len(i) == 1 and cmds[i[0]]['at'] == 'done' and cmds[i[0] + 1]['shot'] == 'Close' and cmds[i[0] + 1]['after_s'] == 2.0
        assert cmds[-1]['after_s'] == 3.0
    # evidence: the thing sharp first, then the focus goes to the eyes
    cmds, st = _turn({'beat': 'evidence', 'presented': ['C09'], 'pause_ms': 0}, 20)
    assert cmds[0] == {'at': 'beat', 'do': 'rack', 'focus': 'evidence', 'seconds': 0.3, 'item': 'C09'}        # already on OTS: no cut
    assert cmds[1] == {'at': 'beat', 'after_s': 0.8, 'do': 'rack', 'focus': 'eyes', 'seconds': 0.6}
    assert cmds[2]['shot'] == 'Close' and cmds[2]['at'] == 'speech'
    # from Close, part-way in: out to the evidence shot and back to the same point of the creep
    director.turn(st, {'beat': 'talk'}, 55)
    at = st['creep']
    cmds = director.turn(st, {'beat': 'evidence', 'presented': ['C12']}, 55)
    assert cmds[0]['do'] == 'cut' and cmds[0]['shot'] == 'OTS' and cmds[0]['focus'] == 'evidence'
    assert cmds[2] == {'at': 'speech', 'do': 'cut', 'shot': 'Close', 'focus': 'eyes', 'push_at': at} and at > 0
    # a bluff gets nothing: the engine calls it a bluff only when the words match a real clue
    assert _turn({'beat': 'bluff', 'unbacked': ['C06']}, 0)[0] == []
    # leaving and coming back starts clean
    director.end(st)
    assert st['shot'] is None and director.begin(st)[0]['shot'] == 'Two' and st['creep'] == 0.0


def test_commands_come_in_an_order_that_can_be_played():
    order = {'beat': 0, 'speech': 1, 'done': 2}
    st = director.new_state()
    director.begin(st)
    script = [({'beat': 'talk'}, 0), ({'beat': 'evidence', 'presented': ['C01']}, 0), ({'beat': 'bluff'}, 10), ({'beat': 'talk'}, 40), ({'beat': 'evidence', 'presented': ['C12']}, 50),
              ({'beat': 'crack', 'layer': 'E4', 'presented': ['C12'], 'pause_ms': 2500}, 60), ({'beat': 'talk'}, 85), ({'beat': 'talk'}, 20),
              ({'beat': 'crack', 'layer': 'L2', 'pause_ms': 1800}, 20), ({'beat': 'talk'}, 0)]
    for beat, pressure in script:
        shot = st['shot']
        cmds = director.turn(st, beat, pressure)
        keys = [(order[c['at']], c.get('after_s', 0.0)) for c in cmds]
        assert keys == sorted(keys), cmds
        for c in cmds:
            assert c['at'] in director.RULES['cut_points']
            if c['do'] == 'cut':
                assert c['shot'] != shot, 'a cut to the shot already up: %s' % cmds
                shot = c['shot']
            if c['do'] == 'push':
                assert shot == 'Close', 'a push on a shot that is not Close: %s' % cmds
        assert shot == st['shot'] and shot in ('OTS', 'Close')


def test_the_camera_cannot_be_used_as_a_lie_detector():
    """Same pressure, same kind of question: the camera does the same whether or not the question
    touched a standing lie, whatever register and gesture the engine chose."""
    for pressure in (0, 25, 40, 70, 95):
        for kind, shown in (('talk', []), ('bluff', []), ('evidence', ['C09'])):
            plain = _turn({'beat': kind, 'presented': shown, 'register': 'calm', 'gesture': 'still', 'tell': False, 'pause_ms': 0}, pressure)[0]
            for gesture, pause in (('reach_lighter', 700), ('touch_earring', 350), ('rub_fingertips', 2500), ('hold_smile', 5000)):
                sore = _turn({'beat': kind, 'presented': shown, 'register': 'evasive', 'gesture': gesture, 'tell': True, 'pause_ms': pause}, pressure)[0]
                assert sore == plain, 'the camera reacts to a tell at pressure %d: %s' % (pressure, sore)
            # and a bluff is not told apart from plain talk
            assert kind == 'evidence' or plain == _turn({'beat': 'talk'}, pressure)[0]
    src = open(os.path.join(ROOT, 'tools', 'camera', 'director.py'), encoding='utf-8').read()
    body = src[src.index('def turn('):src.index('def write_grammar')]
    import re
    for field in ('tell', 'register', 'gesture', 'emotion', 'pause_ms', 'premise', 'unbacked'):
        assert not re.search(r'''["']%s["']''' % field, body), 'director.turn reads ' + field


def test_with_the_real_engine_a_sore_question_and_a_plain_one_look_the_same():
    from tools.suspect_brain import Engine
    from tools.suspect_brain.providers.mock import MockProvider
    asks = {'lucia': ('Tell me about your debts and the money.', 'Tell me about your films.'),
            'nico': ('Where were you during the blackout?', 'Tell me about Naples.'),
            'enzo': ('What happened at a quarter to eleven, in the blackout?', 'Tell me about Milan.')}
    seen_tell = 0
    for suspect, (sore, plain) in asks.items():
        got, after = [], []
        for text in (sore, plain):
            e = Engine(MockProvider())
            events = list(e.turn(suspect, text))
            beat = [ev for ev in events if ev['type'] == 'beat'][0]
            for k in ('beat', 'layer', 'presented', 'pause_ms', 'tell', 'register'):
                assert k in beat, 'the engine no longer emits ' + k
            after.append([ev for ev in events if ev['type'] == 'done'][0]['pressure'])
            seen_tell += 1 if beat['tell'] else 0
            got.append((beat['tell'], _turn(beat, 0)[0]))
        assert got[0][0] and not got[1][0], '%s: the test questions no longer split into sore and plain' % suspect
        assert got[0][1] == got[1][1] == [], suspect
        assert after[0] == after[1], '%s: pressure now follows a sore question, so the slow push would too' % suspect
    assert seen_tell == 3


def test_the_grammar_treats_the_three_suspects_alike():
    import inspect
    assert 'suspect' not in inspect.signature(director.turn).parameters, 'the camera must not know who it is looking at'
    rules = dict(director.RULES)
    rules.pop('insert_layers')                 # one each, checked above
    assert not any(n in json.dumps(rules).lower() for n in ('enzo', 'lucia', 'nico', 'lighter', 'cigarette', 'earring'))


def test_hands_and_evidence_are_in_the_working_shot():
    w, cam, _ = world()
    for name, rig in cam['rigs'].items():
        s = rig['shots']['OTS']
        assert in_frame(s['pos'], s['look'], s['focal'], rig['hands'], 0.92), '%s: the hands are out of the working shot' % name
        assert in_frame(s['pos'], s['look'], s['focal'], rig['evidence'], 0.85), '%s: the presented item is out of frame' % name
        d = math.dist(s['pos'], rig['evidence'])
        assert 45 <= d <= 80 and not inside_any(w, tuple(rig['evidence'])), name
        dh, _ = off_axis(s['pos'], s['look'], rig['evidence'])
        dh_eyes, _ = off_axis(s['pos'], s['look'], rig['eyes'])
        assert abs(dh - dh_eyes) > 4.0, '%s: the item is in front of the face' % name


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
        # marked frames are kept in ticks (24000 a second here): each must land on its beat's display frame
        assert [(f // 1000, l) for f, l in marked] == sorted((f, l) for l, f in S[name]['beats'].items()), name
        assert marked[-1][0] > 24000, 'marked frames are bunched in the first second: wrong time base'
        got += [label for _, label in marked]
        if name == 'SEQ_Opening_A':
            got += first_person
    assert got + prompts == beats, 'beats missing or out of order: %s' % (sorted(set(beats) ^ set(got + prompts)))
    # nothing of the jetty is shown: the jetty beats play over black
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


LIVE = {'SEQ_Opening_A': ('Drinks', 'Arch', 'Nico_Hall', 'Threshold'), 'SEQ_Opening_B': ('_In',), 'SEQ_Opening_C': ('Key', '2310')}


def test_people_have_room_to_stand_and_no_camera_is_in_their_faces():
    w, _, seq = world()
    marks = {a.label: a for a in w.actors if a.kind == 'TargetPoint' and a.folder.startswith('Cameras/Cinematics')}
    for group in (('Threshold',), ('_In',)):
        g = [m for l, m in marks.items() if any(k in l for k in group)]
        assert len(g) == 3
        for i, a in enumerate(g):
            for b in g[i + 1:]:
                assert math.dist((a.loc.x, a.loc.y), (b.loc.x, b.loc.y)) >= 60, 'two people overlap: %s %s' % (a.label, b.label)
    study = [a for a in solids(w) if a.label != 'Study_HallDoor']                 # that door stands open in the opening
    for l, m in marks.items():
        hit = [a.label for a in (study if 'Threshold' in l else solids(w)) if tr.inside(a, m.loc.x, m.loc.y, m.loc.z + 90)]
        assert not hit, '%s stands inside %s' % (l, hit)
    # a camera is never within 60 cm of where somebody stands, unless that somebody is its subject
    for name, rep in seq['sequences'].items():
        for r in rep['shots']:
            if r['black']:
                continue
            for p, look in ((r['p0'], r['look0']), (r['p1'], r['look1'])):
                for l, m in marks.items():
                    near = math.dist((p[0], p[1]), (m.loc.x, m.loc.y))
                    subject = math.dist((look[0], look[1]), (m.loc.x, m.loc.y)) < 30
                    live = any(k in l for k in LIVE.get(name, ('Dawn',)))        # is anybody on that mark during this sequence?
                    assert near >= 60 or subject or not live, '%s %s: the camera is on top of %s' % (name, r['id'], l)
    # from the desk, each of the three faces can be taken alone
    b = {r['id']: r for r in seq['sequences']['SEQ_Opening_B']['shots']}
    faces = {'B1_Lucia_Reads': 'Mark_Open_Lucia_In', 'B2_Nico_Reads': 'Mark_Open_Nico_In', 'B3_Enzo_Reads': 'Mark_Open_Enzo_In'}
    for shot, own in faces.items():
        r = b[shot]
        for l in faces.values():
            m = marks[l]
            seen = in_frame(r['p0'], r['look0'], r['focal'], (m.loc.x, m.loc.y, 160.0), 1.05)
            assert seen == (l == own), '%s: %s is %s frame' % (shot, l, 'in' if seen else 'out of')


def test_the_study_shots_clear_the_furniture_blockers_and_the_open_door():
    # The dry-run world has no furniture meshes, and solids() skips hidden actors, so the study's shots are
    # also held clear of the hidden blockers for the desk, the body, the armchair and the bookcases, and of
    # the hall door's open leaf, which is showing during the opening.
    w, _, seq = world()
    names = ('Study_Desk_Collider', 'Study_Body_Collider', 'Study_Armchair_Collider', 'Study_Bookcase_Collider', 'Study_HallDoor_OpenLeaf')
    blocks = [a for a in w.actors if a.label in names]
    assert len(blocks) == len(names)
    marks = {a.label: a for a in w.actors if a.kind == 'TargetPoint' and a.folder.startswith('Cameras/Cinematics')}
    for l, m in marks.items():
        if 'Threshold' in l or l.endswith('_In'):
            for a in blocks + [x for x in w.actors if x.label in ('Study_Wall_N', 'Study_HallDoor_Dark')]:
                pts, _, _ = a.footprint()
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                gap = max(min(xs) - m.loc.x, m.loc.x - max(xs), min(ys) - m.loc.y, m.loc.y - max(ys))
                assert gap >= 25, '%s has no room for a body beside %s (%.0f cm)' % (l, a.label, gap)
    shots = [r for n in ('SEQ_Opening_A', 'SEQ_Opening_B') for r in seq['sequences'][n]['shots'] if r['id'].startswith(('A7', 'B'))]
    assert len(shots) == 4
    for r in shots:
        for p, look in ((tuple(r['p0']), tuple(r['look0'])), (tuple(r['p1']), tuple(r['look1']))):
            d = math.dist(p, look)
            for i in range(0, int((d - 45.0) / 3.0)):
                q = tuple(p[k] + (look[k] - p[k]) * (i * 3.0 / d) for k in range(3))
                hit = [a.label for a in blocks if tr.inside(a, *q)]
                assert not hit, '%s: %s is in the way' % (r['id'], hit)
    # B1: the line through Lucia ends in the open doorway (x 704..820 at the north wall), not on the leaf or the wall
    b1 = [r for r in shots if r['id'].startswith('B1')][0]
    p, look = b1['p0'], b1['look0']
    t = (-200.0 - p[1]) / (look[1] - p[1])
    assert 704 < p[0] + (look[0] - p[0]) * t < 820, 'the dark doorway is not behind Lucia'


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
