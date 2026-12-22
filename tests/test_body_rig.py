"""The suspects' body rig (tools/unreal/body/rig_plan.py, D62), played on stand-in skeletons.

The rig is a plan of steps the editor script turns into Control Rig nodes. Here the same plan is played by a small
evaluator of its own (forward kinematics, the same two-bone IK idea: the root's first axis to the middle joint, its
second axis toward the pole), on a skeleton laid out like a MetaHuman's: arms in the A pose, the fingers relaxed toward
the palm. Every bone of the second skeleton is turned at random, so a plan that took a bone's axes for granted fails.

What this proves: the plan's own arithmetic (hands arrive at their places, the feet stay on their marks, the back
leans and turns the way body.py means, the shrug lifts, curl closes toward the palm, the palm's turn brings the thumb
up, nothing jumps between two moments) and that the builder links only what it made. What it cannot prove: that
Unreal's nodes do what the evaluator does, that the axes on the real skeleton are the ones read, and how it looks.

    python -m unittest tests.test_body_rig -v
"""
import json
import math
import os
import random
import runpy
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)
from tools.suspect_voice import body as engine     # noqa: E402

U = os.path.join(ROOT, 'tools', 'unreal')


def load():
    g = {}
    for f in ('camera_values.py', 'body_values.py', os.path.join('body', 'rig_plan.py')):
        with open(os.path.join(U, f), encoding='utf-8') as fh:
            exec(compile(fh.read(), f, 'exec'), g)
    return g


G = load()
q_mul, q_inv, q_rotate, q_axis, q_unit = G['q_mul'], G['q_inv'], G['q_rotate'], G['q_axis'], G['q_unit']
v_add, v_sub, v_mul, v_dot, v_cross, v_len, v_unit = G['v_add'], G['v_sub'], G['v_mul'], G['v_dot'], G['v_cross'], G['v_len'], G['v_unit']


# ----------------------------------------------------------------------------------------------- a stand-in skeleton
def skeleton(height=170.0, turn_bones=False, seed=1, face=(0.0, 1.0, 0.0), forearm_roll=0.0):
    """A MetaHuman-like body in component space: facing `face` (MetaHumans face +Y), left at +X when facing +Y
    (Unreal's axes), the floor at z = 0. Bone frames are the identity, or turned at random (turn_bones)."""
    k = height / 170.0
    F = v_unit(face)
    Uv = (0.0, 0.0, 1.0)
    Lv = v_mul(v_cross(Uv, F), -1.0)       # cross(U, F) is the right in Unreal's axes
    rng = random.Random(seed)

    def P(f, l, z):
        return v_add(v_mul(F, f * k), v_add(v_mul(Lv, l * k), v_mul(Uv, z * k)))
    pos = {'root': P(0, 0, 0), 'pelvis': P(0, 0, 95), 'spine_01': P(0, 0, 101), 'spine_02': P(0, 0, 108), 'spine_03': P(0, 0, 116),
           'spine_04': P(0, 0, 124), 'spine_05': P(0, 0, 132), 'neck_01': P(0, 0, 145), 'head': P(1, 0, 155)}
    parent = {'root': None, 'pelvis': 'root', 'spine_01': 'pelvis', 'spine_02': 'spine_01', 'spine_03': 'spine_02', 'spine_04': 'spine_03',
              'spine_05': 'spine_04', 'neck_01': 'spine_05', 'head': 'neck_01'}
    for side, s in (('l', 1.0), ('r', -1.0)):
        pos['clavicle_' + side] = P(1, 3 * s, 140)
        pos['upperarm_' + side] = P(-2, 18 * s, 141)
        d = (0.0, 0.7071 * s, -0.7071)                    # the A pose: down and out at 45 degrees
        ua = pos['upperarm_' + side]
        pos['lowerarm_' + side] = v_add(ua, P(0, 29 * d[1], 29 * d[2]))
        pos['hand_' + side] = v_add(pos['lowerarm_' + side], P(0, 27 * d[1], 27 * d[2]))
        h = pos['hand_' + side]
        palm = v_add(v_mul(Lv, -0.7071 * s), v_mul(Uv, -0.7071))       # palms face down and in
        for finger, across, length in (('index', 2.6, 9.0), ('middle', 0.8, 9.6), ('ring', -0.9, 9.0), ('pinky', -2.6, 8.0)):
            prev = h
            base = v_add(h, P(across, 9.5 * d[1] * (length / 9.6), 9.5 * d[2] * (length / 9.6)))
            for j, seg in enumerate((0.0, 4.5, 2.8)):
                if j == 0:
                    p = base
                else:
                    p = v_add(pos['%s_0%d_%s' % (finger, j, side)], v_add(P(0, seg * d[1], seg * d[2]), v_mul(palm, 0.3 * k * j)))
                pos['%s_0%d_%s' % (finger, j + 1, side)] = p
                parent['%s_0%d_%s' % (finger, j + 1, side)] = 'hand_' + side if j == 0 else '%s_0%d_%s' % (finger, j, side)
                prev = p
        t1 = v_add(h, v_add(P(3.5, 2.5 * d[1], 2.5 * d[2]), v_mul(palm, 1.5 * k)))
        pos['thumb_01_' + side] = t1
        pos['thumb_02_' + side] = v_add(t1, P(2.5, 2.5 * d[1], 2.5 * d[2]))
        pos['thumb_03_' + side] = v_add(pos['thumb_02_' + side], P(2.0, 2.0 * d[1], 2.0 * d[2]))
        parent.update({'clavicle_' + side: 'spine_05', 'upperarm_' + side: 'clavicle_' + side, 'lowerarm_' + side: 'upperarm_' + side,
                       'hand_' + side: 'lowerarm_' + side, 'thumb_01_' + side: 'hand_' + side, 'thumb_02_' + side: 'thumb_01_' + side,
                       'thumb_03_' + side: 'thumb_02_' + side})
        pos['thigh_' + side] = P(0, 9 * s, 92)
        pos['calf_' + side] = P(1, 9 * s, 50)
        pos['foot_' + side] = P(0, 9 * s, 8)
        pos['ball_' + side] = P(13, 9 * s, 2)
        parent.update({'thigh_' + side: 'pelvis', 'calf_' + side: 'thigh_' + side, 'foot_' + side: 'calf_' + side, 'ball_' + side: 'foot_' + side})
    # Each bone's first axis runs along it (to its child; on the right side back toward its parent, as Unreal's own
    # skeletons do), its second axis is square to that toward the chain's reference, and with turn_bones each chain is
    # rolled about its length by its own random angle. Bones of one limb share their roll, as on a real rig.
    child = {'root': 'pelvis', 'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'spine_04',
             'spine_04': 'spine_05', 'spine_05': 'neck_01', 'neck_01': 'head'}
    for side in 'lr':
        child.update({'clavicle_' + side: 'upperarm_' + side, 'upperarm_' + side: 'lowerarm_' + side, 'lowerarm_' + side: 'hand_' + side,
                      'hand_' + side: 'middle_01_' + side, 'thigh_' + side: 'calf_' + side, 'calf_' + side: 'foot_' + side,
                      'foot_' + side: 'ball_' + side, 'thumb_01_' + side: 'thumb_02_' + side, 'thumb_02_' + side: 'thumb_03_' + side})
        for finger in ('index', 'middle', 'ring', 'pinky'):
            child.update({'%s_01_%s' % (finger, side): '%s_02_%s' % (finger, side), '%s_02_%s' % (finger, side): '%s_03_%s' % (finger, side)})
    rolls = {}
    skel = {}
    for b, p in pos.items():
        if b in child:
            d = v_unit(v_sub(pos[child[b]], p))
        elif parent[b]:
            d = v_unit(v_sub(p, pos[parent[b]]))
        else:
            d = Uv
        limb = {'upperarm': 'arm', 'lowerarm': 'arm', 'thigh': 'leg', 'calf': 'leg', 'foot': 'foot', 'ball': 'foot'}
        chain = limb.get(b.split('_')[0], b.split('_')[0]) + b[-2:] if b[-2:] in ('_l', '_r') else 'spine'
        ref = Uv if chain.startswith('foot') else (F if abs(v_dot(d, F)) < 0.9 else Uv)
        y = v_unit(v_sub(ref, v_mul(d, v_dot(ref, d))))
        if turn_bones:
            ang = rolls.setdefault(chain, rng.uniform(-math.pi, math.pi))
            y = q_rotate(q_axis(d, ang), y)
        if forearm_roll and b.startswith('lowerarm'):
            # MetaHuman's own lowerarms are rolled against their upperarms (the PC's first run, 2026-12-22)
            y = q_rotate(q_axis(d, forearm_roll), y)
        x = d
        if b.endswith('_r'):
            x, y = v_mul(x, -1.0), v_mul(y, -1.0)
        q = from_columns(x, y, v_cross(x, y))
        skel[b] = {'parent': parent[b], 't': p, 'q': q}
    return skel


# ----------------------------------------------------------------------------------------------------- the evaluator
class Pose(object):
    """Bones kept as local transforms under their parents; a global is worked out when read."""

    def __init__(self, skel):
        self.skel = skel
        self.order = []
        seen = set()

        def visit(b):
            if b in seen:
                return
            p = skel[b]['parent']
            if p:
                visit(p)
            seen.add(b)
            self.order.append(b)
        for b in skel:
            visit(b)
        self.bind_local = {}
        for b in self.order:
            p = skel[b]['parent']
            if p:
                pq, pt = skel[p]['q'], skel[p]['t']
                self.bind_local[b] = (q_rotate(q_inv(pq), v_sub(skel[b]['t'], pt)), q_mul(q_inv(pq), skel[b]['q']))
            else:
                self.bind_local[b] = (skel[b]['t'], skel[b]['q'])
        self.local = dict(self.bind_local)

    def glob(self, b):
        lt, lq = self.local[b]
        p = self.skel[b]['parent']
        if not p:
            return lt, lq
        pt, pq = self.glob(p)
        return v_add(pt, q_rotate(pq, lt)), q_mul(pq, lq)

    def set_global(self, b, t=None, q=None):
        gt, gq = self.glob(b)
        t = gt if t is None else t
        q = gq if q is None else q
        p = self.skel[b]['parent']
        if p:
            pt, pq = self.glob(p)
            self.local[b] = (q_rotate(q_inv(pq), v_sub(t, pt)), q_mul(q_inv(pq), q))
        else:
            self.local[b] = (t, q)

    def set_local_q(self, b, q):
        self.local[b] = (self.local[b][0], q)


def play(plan, skel, values):
    """Run the plan once from the bind pose with these control values (missing ones at their defaults)."""
    pose = Pose(skel)
    ctl = dict(plan['controls'])
    ctl.update(values)
    ex = plan['exprs']

    def ev(key):
        e = ex[key]
        k = e['k']
        if k == 'num':
            return e['v']
        if k == 'vec':
            return e['v']
        if k == 'ctl':
            return ctl[e['name']]
        if k == 'add':
            return ev(e['a']) + ev(e['b'])
        if k == 'mul':
            return ev(e['a']) * ev(e['b'])
        if k == 'sin':
            return math.sin(ev(e['a']))
        if k == 'max':
            return max(ev(e['a']), ev(e['b']))
        if k == 'vadd':
            return v_add(ev(e['a']), ev(e['b']))
        if k == 'vsub':
            return v_sub(ev(e['a']), ev(e['b']))
        if k == 'vscale':
            return v_mul(ev(e['a']), ev(e['b']))
        if k == 'vunit':
            return v_unit(ev(e['a']))
        if k == 'qaxis':
            return q_axis(ev(e['axis']), ev(e['angle']))
        if k == 'qmul':
            return q_mul(ev(e['a']), ev(e['b']))
        if k == 'bone_t':
            return pose.glob(e['bone'])[0]
        if k == 'bone_q':
            if e['space'] == 'local':
                return pose.bind_local[e['bone']][1] if e['initial'] else pose.local[e['bone']][1]
            return skel[e['bone']]['q'] if e['initial'] else pose.glob(e['bone'])[1]
        raise AssertionError(k)

    for st in plan['steps']:
        if st['op'] == 'set_t':
            pose.set_global(st['bone'], t=ev(st['value']))
        elif st['op'] == 'set_q':
            if st['space'] == 'local':
                pose.set_local_q(st['bone'], ev(st['value']))
            else:
                pose.set_global(st['bone'], q=ev(st['value']))
        else:
            two_bone(pose, st, ev(st['target']), ev(st['pole']))
    return pose


def frame_rot(primary, secondary):
    """A rotation as three columns: primary, the secondary made square to it, and their cross."""
    x = v_unit(primary)
    y = v_unit(v_sub(secondary, v_mul(x, v_dot(secondary, x))))
    z = v_cross(x, y)
    return x, y, z


def from_columns(x, y, z):
    m = [[x[0], y[0], z[0]], [x[1], y[1], z[1]], [x[2], y[2], z[2]]]
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        return q_unit(((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, 0.25 * s))
    if m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        return q_unit((0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s))
    if m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        return q_unit(((m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s))
    s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
    return q_unit(((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s, (m[1][0] - m[0][1]) / s))


def aim(primary_local, secondary_local, primary_world, secondary_world):
    """The rotation that takes the bone's local axes onto the wanted world directions."""
    a = from_columns(*frame_rot(primary_local, secondary_local))
    b = from_columns(*frame_rot(primary_world, secondary_world))
    return q_mul(b, q_inv(a))


def two_bone(pose, st, target, pole):
    a, b = st['a'], st['b']
    A = pose.glob(a)[0]
    la, lb = st['len_a'], st['len_b']
    to = v_sub(target, A)
    d = min(v_len(to), la + lb - 1e-4)
    u = v_unit(to)
    pv = v_sub(pole, A)
    side = v_unit(v_sub(pv, v_mul(u, v_dot(pv, u))))
    cos_a = max(-1.0, min(1.0, (la * la + d * d - lb * lb) / (2 * la * d)))
    knee = v_add(A, v_add(v_mul(u, la * cos_a), v_mul(side, la * math.sqrt(1 - cos_a * cos_a))))
    end = v_add(A, v_mul(u, d))
    pose.set_global(a, q=aim(st['primary'], st['secondary'], v_sub(knee, A), side))
    pose.set_global(b, q=aim(st['primary'], st['secondary'], v_sub(end, knee), side))


# ----------------------------------------------------------------------------------------------------------- helpers
def frame_for(skel, name, seated):
    p = G['PLACES'][name]
    F = v_unit(v_sub(skel['ball_l']['t'], skel['foot_l']['t']))
    F = v_unit((F[0], F[1], 0.0))
    Uv = (0.0, 0.0, 1.0)
    return {'F': F, 'R': v_cross(Uv, F), 'U': Uv, 'O': (0.0, 0.0, 0.0)}


def unit(curve, real):
    return engine._unit(curve, real)


SETUPS = [('plain', dict(turn_bones=False)), ('turned bones', dict(turn_bones=True, seed=7)),
          ('turned bones, facing +X', dict(turn_bones=True, seed=11, face=(1.0, 0.0, 0.0))),
          ('forearms rolled against the upper arms', dict(turn_bones=True, seed=3, forearm_roll=math.radians(70.0)))]


class Plans(unittest.TestCase):
    def each(self):
        for label, kw in SETUPS:
            for name in ('Lucia', 'Nico', 'Enzo'):
                h = G['HEIGHT_CM'][name]
                skel = skeleton(height=h, **kw)
                seated = G['PLACES'][name]['seated']
                fr = frame_for(skel, name, seated)
                yield label, name, skel, fr, G['make_plan'](name, skel, fr, seated)

    def test_mirrors_of_the_body_engine_are_equal(self):
        R = G['RIG']
        for name in ('Lucia', 'Nico', 'Enzo'):
            self.assertEqual(R['channels'][name], engine.channels(name.lower()))
            self.assertEqual(R['rest'][name], engine.REST[name.lower()])
            self.assertEqual(R['curl'][name], engine.CURL[name.lower()])
        self.assertEqual(R['signed'], engine.SIGNED)
        self.assertEqual((R['lift_cm'], R['step_cm']), (engine.LIFT_CM, engine.STEP_CM))

    def test_every_channel_is_a_control_and_every_reference_exists(self):
        for label, name, skel, fr, plan in self.each():
            names = [c for c, _ in plan['controls']]
            self.assertEqual(names[:-2], engine.channels(name.lower()), name)
            self.assertEqual(names[-2:], ['Time', 'Life'])
            for key, e in plan['exprs'].items():
                for arg in ('a', 'b', 'axis', 'angle'):
                    if arg in e:
                        self.assertIn(e[arg], plan['exprs'], (name, key, arg))
                if 'bone' in e:
                    self.assertIn(e['bone'], skel)
                if e['k'] == 'ctl':
                    self.assertIn(e['name'], names)
            for st in plan['steps']:
                for k in ('value', 'target', 'pole'):
                    if k in st:
                        self.assertIn(st[k], plan['exprs'])
            self.assertEqual(plan['notes'], [], (label, name, plan['notes']))

    def test_a_bone_read_is_never_shared_between_two_steps(self):
        # Control Rig works a pure node out once, before the first step that needs it: a shared read of a bone
        # would give a later step the pose from before the steps in between.
        for label, name, skel, fr, plan in self.each():
            owner = {}
            for i, st in enumerate(plan['steps']):
                seen = set()
                stack = [st[k] for k in ('value', 'target', 'pole') if k in st]
                while stack:
                    key = stack.pop()
                    if key in seen:
                        continue
                    seen.add(key)
                    e = plan['exprs'][key]
                    if e['k'] in ('bone_t', 'bone_q') and not e.get('initial'):
                        self.assertEqual(owner.setdefault(key, i), i, (name, key))
                    stack += [e[a] for a in ('a', 'b', 'axis', 'angle') if a in e]

    def test_hands_arrive_at_their_places(self):
        for label, name, skel, fr, plan in self.each():
            places = G['BODY_ANCHORS'][name]
            for S in 'RL':
                for place in engine.ANCHORS[name.lower()][S]:
                    vals = {'Life': 0.0}
                    vals[S + '_' + place] = 1.0
                    pose = play(plan, skel, vals)
                    hand = pose.glob('hand_' + S.lower())[0]
                    spec = places[place]
                    if spec[0] == 'place':
                        want = G['place_point'](fr, *spec[1])
                    else:
                        want = v_add(pose.glob(spec[1])[0], G['frame_offset'](fr, *spec[2]))
                    reach = v_len(v_sub(want, pose.glob('upperarm_' + S.lower())[0]))
                    arm = v_len(v_sub(skel['lowerarm_r']['t'], skel['upperarm_r']['t'])) + v_len(v_sub(skel['hand_r']['t'], skel['lowerarm_r']['t']))
                    if reach < arm - 1.0:
                        self.assertLess(v_len(v_sub(hand, want)), 1.0, (label, name, S, place))
                    else:
                        self.assertLess(v_len(v_sub(hand, want)), reach - arm + 1.5, (label, name, S, place, 'out of reach'))

    def test_the_ik_leaves_a_rolled_forearm_untwisted(self):
        # The IK aims one local second axis of both bones at the pole; a forearm rolled against its upper arm at the
        # bind pose would be twisted by that roll. Right after the IK and its correction, the forearm's turn from
        # its bind pose (in its own frame) must have no part about its own length.
        for roll in (70.0, -40.0):
            skel = skeleton(height=G['HEIGHT_CM']['Nico'], turn_bones=True, seed=3, forearm_roll=math.radians(roll))
            fr = frame_for(skel, 'Nico', False)
            plan = G['make_plan']('Nico', skel, fr, False)
            for side in 'lr':
                b, c = 'lowerarm_' + side, 'hand_' + side
                fix = [i for i, st in enumerate(plan['steps']) if st['op'] == 'set_q' and st['bone'] == b and 'own roll' in st['why']]
                self.assertEqual(len(fix), 1, (roll, side))
                reach = [ch for ch, _ in plan['controls'] if ch.startswith(side.upper() + '_')][:1]
                for vals in [{'Life': 0.0}] + [{'Life': 0.0, ch: 1.0} for ch in reach]:
                    cut = dict(plan, steps=plan['steps'][:fix[0] + 1])
                    pose = play(cut, skel, vals)
                    bind_q = pose.bind_local[b][1]
                    r = q_mul(q_inv(bind_q), pose.local[b][1])
                    along = G['local_dir'](skel, b, v_sub(skel[c]['t'], skel[b]['t']))
                    twist = math.degrees(2 * math.atan2(v_dot(r[:3], along), r[3]))
                    twist = (twist + 180.0) % 360.0 - 180.0
                    self.assertLess(abs(twist), 2.0, (roll, side, twist))
                    # and without the correction it would have been twisted
                    raw = play(dict(plan, steps=plan['steps'][:fix[0]]), skel, vals)
                    r0 = q_mul(q_inv(bind_q), raw.local[b][1])
                    t0 = (math.degrees(2 * math.atan2(v_dot(r0[:3], along), r0[3])) + 180.0) % 360.0 - 180.0
                    self.assertGreater(abs(t0), 20.0, (roll, side, t0))

    def test_nicos_hands_hang_at_his_sides_with_no_weight(self):
        for label, name, skel, fr, plan in self.each():
            if name != 'Nico':
                continue
            pose = play(plan, skel, {'Life': 0.0})
            for S, s in (('R', 1), ('L', -1)):
                hand = pose.glob('hand_' + S.lower())[0]
                pel = pose.glob('pelvis')[0]
                self.assertGreater(v_dot(v_sub(hand, pel), fr['R']) * s, 15.0, (label, S))
                self.assertLess(v_dot(v_sub(hand, pel), fr['U']), 0.0, (label, S))

    def test_seated_feet_stay_on_their_marks_and_knees_go_forward(self):
        for label, name, skel, fr, plan in self.each():
            seated = G['PLACES'][name]['seated']
            for vals in ({'Life': 0.0}, {'Life': 1.0, 'Time': 13.7, 'leanFwd': 1.0, 'pelvisSide': 0.0, 'pelvisFwd': 0.8}):
                pose = play(plan, skel, vals)
                for side in 'lr':
                    foot = pose.glob('foot_' + side)[0]
                    if seated:
                        f, r = G['SEATS'][name]['feet'][side.upper()]
                        want = G['place_point'](fr, f, r, G['ANKLE_Z'])
                    else:
                        want = skel['foot_' + side]['t']
                    self.assertLess(v_len(v_sub(foot, want)), 0.6, (label, name, side, vals))
                    knee, hip = pose.glob('calf_' + side)[0], pose.glob('thigh_' + side)[0]
                    if seated:
                        self.assertGreater(v_dot(v_sub(knee, hip), fr['F']), 25.0, (label, name, side))
                    else:       # standing, the knee is never behind the line from the hip to the foot
                        u = v_unit(v_sub(foot, hip))
                        off = v_sub(v_sub(knee, hip), v_mul(u, v_dot(v_sub(knee, hip), u)))
                        self.assertGreater(v_dot(off, fr['F']), -0.01, (label, name, side))
            if seated:
                pel = play(plan, skel, {'Life': 0.0}).glob('pelvis')[0]
                s = G['SEATS'][name]
                self.assertAlmostEqual(v_dot(pel, fr['U']), s['seat_z'] + s['hip_up'], delta=0.01)

    def test_the_back_leans_and_turns_as_the_track_means(self):
        for label, name, skel, fr, plan in self.each():
            base = play(plan, skel, {'Life': 0.0})
            head0, pel0 = base.glob('head')[0], base.glob('pelvis')[0]
            fwd = play(plan, skel, {'Life': 0.0, 'leanFwd': unit('leanFwd', 15.0)}).glob('head')[0]
            self.assertGreater(v_dot(v_sub(fwd, head0), fr['F']), 6.0, (label, name, 'forward'))
            left = play(plan, skel, {'Life': 0.0, 'leanSide': unit('leanSide', 8.0)}).glob('head')[0]
            self.assertGreater(v_dot(v_sub(left, head0), v_mul(fr['R'], -1.0)), 3.0, (label, name, 'to their left'))
            tw = play(plan, skel, {'Life': 0.0, 'twist': unit('twist', 15.0)})
            moved = v_dot(v_sub(tw.glob('clavicle_r')[0], base.glob('clavicle_r')[0]), fr['F'])
            self.assertGreater(moved, 0.3, (label, name, 'a turn to their left brings the right shoulder forward'))
            self.assertLess(v_len(v_sub(play(plan, skel, {'Life': 0.0}).glob('pelvis')[0], pel0)), 1e-6)

    def test_shrug_and_breath_lift_the_shoulders(self):
        for label, name, skel, fr, plan in self.each():
            base = play(plan, skel, {'Life': 0.0, 'Time': 0.0})
            up = play(plan, skel, {'Life': 0.0, 'Time': 0.0, 'shrugR': 1.0})
            self.assertGreater(v_dot(v_sub(up.glob('upperarm_r')[0], base.glob('upperarm_r')[0]), fr['U']), 2.0, (label, name))
            self.assertLess(abs(v_dot(v_sub(up.glob('upperarm_l')[0], base.glob('upperarm_l')[0]), fr['U'])), 1e-6)
            period = G['BREATH_S'][name]
            inn = play(plan, skel, {'Life': 0.0, 'Time': period / 4.0})
            out = play(plan, skel, {'Life': 0.0, 'Time': 3 * period / 4.0})
            self.assertGreater(v_dot(v_sub(inn.glob('upperarm_l')[0], out.glob('upperarm_l')[0]), fr['U']), 0.2, (label, name, 'breathing'))

    def test_curl_closes_toward_the_palm(self):
        for label, name, skel, fr, plan in self.each():
            for S in 'RL':
                s = S.lower()
                op = play(plan, skel, {'Life': 0.0, 'curl' + S: 0.0})
                cl = play(plan, skel, {'Life': 0.0, 'curl' + S: 1.0})
                h, ht = op.glob('hand_' + s)
                # the palm's side, in the hand's frame at the bind pose (palms face down and in on the stand-in)
                Lw = v_mul(fr['R'], -1.0)
                palm_w = v_add(v_mul(Lw, -0.7071 * (1 if s == 'l' else -1)), v_mul((0.0, 0.0, 1.0), -0.7071))
                palm_local = q_rotate(q_inv(skel['hand_' + s]['q']), palm_w)
                palm = q_rotate(ht, palm_local)
                tip_o, tip_c = op.glob('middle_03_' + s)[0], cl.glob('middle_03_' + s)[0]
                self.assertGreater(v_dot(v_sub(tip_c, tip_o), palm), 3.0, (label, name, S))
                self.assertLess(v_len(v_sub(tip_c, h)), v_len(v_sub(tip_o, h)), (label, name, S))

    def test_turning_the_palm_up_brings_the_thumb_up(self):
        for label, name, skel, fr, plan in self.each():
            for S in 'RL':
                s = S.lower()
                rest = {'Life': 0.0}
                flat = play(plan, skel, rest)
                up = play(plan, skel, dict(rest, **{'roll' + S: unit('roll' + S, 60.0)}))
                down = play(plan, skel, dict(rest, **{'roll' + S: unit('roll' + S, -60.0)}))
                hand = flat.glob('hand_' + s)[0]
                self.assertLess(v_len(v_sub(up.glob('hand_' + s)[0], hand)), 1e-6, 'the turn is about the forearm: the wrist stays put')
                t0 = flat.glob('thumb_01_' + s)[0]
                self.assertGreater(v_dot(v_sub(up.glob('thumb_01_' + s)[0], t0), fr['U']),
                                   v_dot(v_sub(down.glob('thumb_01_' + s)[0], t0), fr['U']), (label, name, S))

    def test_nicos_half_step_and_weight(self):
        for label, name, skel, fr, plan in self.each():
            if name != 'Nico':
                continue
            pose = play(plan, skel, {'Life': 0.0, 'stepR': 1.0, 'pelvisFwd': unit('pelvisFwd', 14.0)})
            moved = v_sub(pose.glob('foot_r')[0], skel['foot_r']['t'])
            self.assertAlmostEqual(v_dot(moved, fr['F']), engine.STEP_CM, delta=0.6)
            self.assertLess(v_len(v_sub(pose.glob('foot_l')[0], skel['foot_l']['t'])), 0.6)
            mid = play(plan, skel, {'Life': 0.0, 'stepR': 0.5})
            self.assertGreater(v_dot(v_sub(mid.glob('foot_r')[0], skel['foot_r']['t']), fr['U']), 4.0, 'the foot is lifted mid-step')
            side = play(plan, skel, {'Life': 0.0, 'pelvisSide': unit('pelvisSide', 6.0)})
            self.assertAlmostEqual(v_dot(v_sub(side.glob('pelvis')[0], play(plan, skel, {'Life': 0.0}).glob('pelvis')[0]),
                                         v_mul(fr['R'], -1.0)), 6.0, delta=0.01)

    def test_nothing_jumps_across_a_track(self):
        # Each suspect's own body track through a few gestures, played thirty times a second: no bone of the arms
        # or hands moves more than 15 cm between two frames (4.5 m/s, past any gesture; a jump is far more).
        for label, name, skel, fr, plan in list(self.each())[:3]:
            b = engine.Body(name.lower(), seed=3)
            b.attend(True)
            gestures = [g for g in engine.BODY[name.lower()] if g not in engine.tells(name.lower())][:3]
            frames = []
            for i, g in enumerate(gestures + [None]):
                b.react(register='calm', emotion='calm', gesture=g)
                tr = b.chunk(2.5)
                frames += [dict(zip(tr.channels, f)) for f in tr.frames]
            last = None
            for i, f in enumerate(frames):
                vals = dict(f, Time=i / 30.0, Life=0.0)
                pose = play(plan, skel, vals)
                now = {k: pose.glob(k)[0] for k in ('hand_r', 'hand_l', 'head', 'lowerarm_r')}
                if last:
                    for k in now:
                        self.assertLess(v_len(v_sub(now[k], last[k])), 15.0, (name, k, i))
                last = now


# ---------------------------------------------------------------------------------------------- the builder, dry
class FakeController(object):
    """Records nodes, pin values and links, with a pin table of what each unit is believed to have."""

    def __init__(self, pins):
        self.pins = pins
        self.nodes = {}
        self.links = []
        self.values = {}
        test = self

        class Graph(object):
            def find_node_by_name(self, n):
                return test.nodes.get(n)

            def find_node(self, n):
                return test.nodes.get(n)

            def get_nodes(self):
                return list(test.nodes.values())
        self.graph = Graph()

    def get_graph(self):
        return self.graph

    def add_unit_node_from_struct_path(self, path, method, pos, title):
        names = self.pins[path.rsplit('.', 1)[1]]
        self.nodes[title] = FakeNode(title, path, names)
        return self.nodes[title]

    def set_pin_default_value(self, pin, value, resize):
        self.values[pin] = value
        return True

    def add_link(self, a, b):
        self.links.append((a, b))
        return True

    def remove_node(self, n, *a):
        self.nodes.pop(n.get_name(), None)


class FakePin(object):
    def __init__(self, path, subs=()):
        self.path, self.subs = path, [FakePin(path + '.' + s) for s in subs]

    def get_name(self):
        return self.path.split('.')[-1]

    def get_pin_path(self):
        return self.path

    def get_sub_pins(self):
        return self.subs


class FakeNode(object):
    def __init__(self, title, path, names):
        self.title, self.path = title, path
        self.pins = [FakePin(title + '.' + n.split(':')[0], n.split(':')[1].split('|') if ':' in n else ()) for n in names]

    def get_name(self):
        return self.title

    def get_pins(self):
        return self.pins

    def get_script_struct(self):
        class S(object):
            def __init__(s, n):
                s.n = n

            def get_name(s):
                return s.n
        return S(self.path.rsplit('.', 1)[1])


XFORM = 'Transform:Translation|Rotation|Scale3D'
PINS = {
    'RigUnit_GetControlFloat': ['Control', 'FloatValue'],
    'RigVMFunction_MathFloatAdd': ['A', 'B', 'Result'], 'RigVMFunction_MathFloatMul': ['A', 'B', 'Result'],
    'RigVMFunction_MathFloatSin': ['Value', 'Result'], 'RigVMFunction_MathFloatMax': ['A', 'B', 'Result'],
    'RigVMFunction_MathVectorAdd': ['A', 'B', 'Result'], 'RigVMFunction_MathVectorSub': ['A', 'B', 'Result'],
    'RigVMFunction_MathVectorScale': ['Value', 'Factor', 'Result'], 'RigVMFunction_MathVectorUnit': ['Value', 'Result'],
    'RigVMFunction_MathQuaternionFromAxisAndAngle': ['Axis', 'Angle', 'Result'], 'RigVMFunction_MathQuaternionMul': ['A', 'B', 'Result'],
    'RigUnit_GetTransform': ['Item', 'Space', 'bInitial', XFORM, 'CachedIndex'],
    'RigUnit_SetTranslation': ['ExecutePin', 'Item', 'Space', 'bInitial', 'Value', 'Weight', 'bPropagateToChildren'],
    'RigUnit_SetRotation': ['ExecutePin', 'Item', 'Space', 'bInitial', 'Value', 'Weight', 'bPropagateToChildren'],
    'RigUnit_TwoBoneIKSimplePerItem': ['ExecutePin', 'ItemA', 'ItemB', 'EffectorItem', 'Effector:Translation|Rotation|Scale3D', 'PrimaryAxis',
                                       'SecondaryAxis', 'SecondaryAxisWeight', 'PoleVector', 'PoleVectorKind', 'PoleVectorSpace', 'bEnableStretch',
                                       'StretchStartRatio', 'StretchMaximumRatio', 'Weight', 'ItemALength', 'ItemBLength', 'bPropagateToChildren'],
    'RigUnit_BeginExecution': ['ExecutePin'],
}


class Builder(unittest.TestCase):
    def run_build(self, name):
        src = open(os.path.join(U, 'body', 'build_body_rig.py'), encoding='utf-8').read()
        start, end = src.index('# ---------------------------------------------------------------------------------------------------- RigVM units'), \
            src.index('# ---------------------------------------------------------------------------------------------------- the editor side')
        g = dict(G)

        class V2(object):
            def __init__(self, x, y):
                pass
        g['unreal'] = type('U', (), {'Vector2D': V2})
        g['warn'] = []
        exec(compile("rep = {'how': {}}\n" + src[start:end], 'build_body_rig.py', 'exec'), g)
        skel = skeleton(height=G['HEIGHT_CM'][name], turn_bones=True, seed=5)
        seated = G['PLACES'][name]['seated']
        plan = G['make_plan'](name, skel, frame_for(skel, name, seated), seated)
        ctrl = FakeController(PINS)
        graph = g['Graph'](ctrl, name)
        g['build_graph'](graph, plan)
        return ctrl, graph, plan

    def test_every_pin_is_found_and_every_link_joins_made_nodes(self):
        for name in ('Lucia', 'Nico', 'Enzo'):
            ctrl, graph, plan = self.run_build(name)
            self.assertEqual(graph.misses, [], name)
            made = set(ctrl.nodes)
            for a, b in ctrl.links:
                self.assertIn(a.split('.')[0], made)
                self.assertIn(b.split('.')[0], made)
            steps = [n for n in ctrl.nodes if n.startswith('step')]
            self.assertEqual(len(steps), len(plan['steps']))
            chain = [(a, b) for a, b in ctrl.links if a.endswith('ExecutePin')]
            self.assertEqual(len(chain), len(plan['steps']), 'one execution link into every step, in order')
            order = [b.split('.')[0] for a, b in chain]
            self.assertEqual(order, sorted(steps))
            for n in ctrl.nodes:
                if n.startswith('ctl_'):
                    self.assertIn(ctrl.values[n + '.Control'], [c for c, _ in plan['controls']])
            # a read of the bind pose is marked initial; a read of the pose now is not
            for e_key, e in plan['exprs'].items():
                if e['k'] in ('bone_t', 'bone_q'):
                    node = '%s_%s' % (e['k'], e_key)
                    if node in ctrl.nodes:
                        self.assertEqual(ctrl.values[node + '.bInitial'], 'True' if e.get('initial') else 'False')

    def test_the_driver_graph_names_what_the_builder_and_the_door_make(self):
        dsl = open(os.path.join(U, 'body', 'bpc_suspect_body.dsl'), encoding='utf-8').read()
        ps1 = open(os.path.join(U, 'body', 'run_body.ps1'), encoding='utf-8').read()
        import re
        used = set(re.findall(r'`self\.([A-Za-z]+)`', dsl)) - {'AskBody', 'FollowTheBody', 'ReceiveBeginPlay', 'ReceiveTick'}
        declared = set(re.findall(r"@\('([A-Za-z]+)','", ps1))
        self.assertEqual(used - declared, set(), 'every variable the graph uses is added by run_body.ps1')
        self.assertIn('"/bp/body?game="', dsl)
        self.assertIn('"Time"', dsl)
        self.assertIn('"Life"', dsl)
        for f in ('villa_kit.py', 'camera_values.py', 'body_values.py', 'body\\rig_plan.py', 'body\\build_body_rig.py'):
            self.assertIn("'%s'" % f, ps1)
        self.assertLess(ps1.index("'body\\rig_plan.py'"), ps1.index("'body\\build_body_rig.py'"))


if __name__ == '__main__':
    unittest.main()
