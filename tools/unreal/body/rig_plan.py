# The suspects' body rig, as a plan: which bones move, in what order, by how much, from which controls.
# Spec: docs/ANIMATION.md section 5 (D62). Pure arithmetic, no `unreal`: prepend villa_kit.py, camera_values.py,
# body_values.py and this file before build_body_rig.py. tests/test_body_rig.py plays the plan on stand-in
# skeletons (some with every bone turned at random) and checks what it does: the hands arrive, the feet stay, the back
# leans the right way, the fingers close toward the palm, and nothing moves at the bind pose with every control at rest.
#
# Everything is worked out in the Body mesh's own component space, which is the rig's global space when the rig is
# mapped onto the mesh. The editor script reads three things and passes them in:
#   skel    bone -> {'parent': name or None, 't': (x, y, z), 'q': (x, y, z, w)}   the bind pose, global
#   frame   {'F': forward, 'R': right, 'U': up, 'O': the suspect's floor point}   the suspect's frame, in component space
#   name    'Lucia', 'Nico' or 'Enzo'
#
# The plan is a list of steps run each frame from the bind pose (the rig resets to it before every solve):
#   set_t    put a bone's global translation (the hips)
#   set_q    put a bone's rotation, global or local
#   ik       two-bone IK: a limb's root and middle turn so its end reaches a target, the middle aimed at a pole
# Each step reads values made of expressions: controls, constants, a bone's position or rotation NOW (read fresh for
# every step, so a step sees what the steps before it did), and arithmetic. build_body_rig.py makes one Control Rig node
# per expression and links them; the plan says nothing about Unreal's node names.
#
# Quaternions are (x, y, z, w) with Unreal's product (a * b turns by b first, then by a); rotate(q, v) turns v by q.
import math


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def v_len(a):
    return math.sqrt(v_dot(a, a))


def v_unit(a):
    n = v_len(a)
    return (0.0, 0.0, 0.0) if n < 1e-9 else v_mul(a, 1.0 / n)


def q_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def q_inv(q):
    return (-q[0], -q[1], -q[2], q[3])


def q_axis(axis, radians):
    a = v_unit(axis)
    s = math.sin(radians / 2.0)
    return (a[0] * s, a[1] * s, a[2] * s, math.cos(radians / 2.0))


def q_rotate(q, v):
    p = q_mul(q_mul(q, (v[0], v[1], v[2], 0.0)), q_inv(q))
    return (p[0], p[1], p[2])


def q_unit(q):
    n = math.sqrt(sum(c * c for c in q))
    return (0.0, 0.0, 0.0, 1.0) if n < 1e-12 else tuple(c / n for c in q)


RAD = math.pi / 180.0


class Plan(object):
    """Expressions and steps. An expression is a dict with 'k' (its kind) and its inputs, kept under an id."""

    def __init__(self, name):
        self.name = name
        self.exprs = {}
        self.steps = []
        self.controls = []         # (name, default)
        self.notes = []            # what the editor script should report
        self._n = 0
        self._ctl = {}

    def e(self, k, **kw):
        self._n += 1
        key = 'e%d' % self._n
        kw['k'] = k
        self.exprs[key] = kw
        return key

    # constants and controls
    def num(self, v):
        return self.e('num', v=float(v))

    def vec(self, v):
        return self.e('vec', v=tuple(float(c) for c in v))

    def ctl(self, name):
        if name not in self._ctl:
            self._ctl[name] = self.e('ctl', name=name)
        return self._ctl[name]

    def control(self, name, default):
        self.controls.append((name, float(default)))

    # arithmetic
    def add(self, a, b):
        return self.e('add', a=a, b=b)

    def mul(self, a, b):
        return self.e('mul', a=a, b=b)

    def sin(self, a):
        return self.e('sin', a=a)

    def mx(self, a, b):
        return self.e('max', a=a, b=b)

    def vadd(self, a, b):
        return self.e('vadd', a=a, b=b)

    def vsub(self, a, b):
        return self.e('vsub', a=a, b=b)

    def vscale(self, a, f):
        return self.e('vscale', a=a, b=f)

    def vunit(self, a):
        return self.e('vunit', a=a)

    def qaxis(self, axis, angle):
        return self.e('qaxis', axis=axis, angle=angle)

    def qmul(self, a, b):
        return self.e('qmul', a=a, b=b)

    def bone_t(self, bone):
        return self.e('bone_t', bone=bone)

    def bone_q(self, bone, space='global', initial=False):
        return self.e('bone_q', bone=bone, space=space, initial=bool(initial))

    # steps
    def set_t(self, bone, value, why):
        self.steps.append({'op': 'set_t', 'bone': bone, 'value': value, 'why': why})

    def set_q(self, bone, value, space, why):
        self.steps.append({'op': 'set_q', 'bone': bone, 'value': value, 'space': space, 'why': why})

    def ik(self, a, b, c, target, pole, primary, secondary, len_a, len_b, why):
        self.steps.append({'op': 'ik', 'a': a, 'b': b, 'c': c, 'target': target, 'pole': pole, 'primary': tuple(primary),
                           'secondary': tuple(secondary), 'len_a': float(len_a), 'len_b': float(len_b), 'why': why})

    def as_dict(self):
        return {'name': self.name, 'controls': list(self.controls), 'exprs': dict(self.exprs), 'steps': list(self.steps),
                'notes': list(self.notes)}


def side_name(bone, side):
    return '%s_%s' % (bone, side.lower())


def local_dir(skel, bone, world_dir):
    """A direction given in component space, as seen from the bone at the bind pose."""
    return v_unit(q_rotate(q_inv(skel[bone]['q']), world_dir))


def place_point(frame, f, r, z):
    return v_add(frame['O'], v_add(v_mul(frame['F'], f), v_add(v_mul(frame['R'], r), v_mul(frame['U'], z))))


def frame_offset(frame, f, r, z):
    return v_add(v_mul(frame['F'], f), v_add(v_mul(frame['R'], r), v_mul(frame['U'], z)))


def make_plan(name, skel, frame, seated):
    """The whole rig for one suspect. Bones the skeleton lacks are left out, with a note."""
    P = Plan(name)
    F, R, U = v_unit(frame['F']), v_unit(frame['R']), v_unit(frame['U'])
    frame = dict(frame, F=F, R=R, U=U)
    L = v_mul(R, -1.0)
    rig = RIG
    chans = rig['channels'][name]
    signed = rig['signed']
    have = lambda b: b in skel

    # ---- controls: every channel of the track, at the value that means "nothing": the middle of a signed curve,
    # the resting hand's curl, no weight anywhere (what is left of a hand's weight is its rest place). Then the clock
    # and how much of the rig's own sway to add (1 when no track is coming).
    for c in chans:
        if c in signed:
            P.control(c, 0.5)
        elif c in ('curlR', 'curlL'):
            P.control(c, rig['curl'][name][c[-1]])
        else:
            P.control(c, 0.0)
    P.control('Time', 0.0)
    P.control('Life', 1.0)

    def real(c):
        """A track channel back in degrees or cm (signed) or as it is; a channel this suspect lacks is 0."""
        if c not in chans:
            return P.num(0.0)
        if c in signed:
            r_ = signed[c]
            return P.add(P.mul(P.ctl(c), P.num(2.0 * r_)), P.num(-r_))
        return P.ctl(c)

    T, life = P.ctl('Time'), P.ctl('Life')

    def wave(hz_rad, phase, amount, scale=None):
        """amount * sin(hz_rad * Time + phase), times `scale` if given."""
        w = P.mul(P.sin(P.add(P.mul(T, P.num(hz_rad)), P.num(phase))), P.num(amount))
        return P.mul(w, scale) if scale else w

    sway = LIFE_SWAY[name]
    period = BREATH_S[name]
    breath_cycle = P.add(P.num(0.5), wave(2 * math.pi / period, 0.0, 0.5))          # 0..1, one breath a period
    breath = P.add(breath_cycle, P.mul(real('breath'), P.num(1.6)))                # the track's breath is a deep one on top

    # ---- 1. the hips: down to the seat, or a little down when standing; the track's shift of weight on top
    if have('pelvis'):
        pel = skel['pelvis']['t']
        if seated:
            s = SEATS[name]
            above = v_dot(v_sub(pel, frame['O']), U)
            target = v_add(pel, v_mul(U, s['seat_z'] + s['hip_up'] - above))
        else:
            target = v_add(pel, v_mul(U, -STAND_DROP))
        side = real('pelvisSide')
        if sway[3]:
            side = P.add(side, P.add(wave(0.19, 0.4, sway[3] * 0.55, life), wave(0.071, 1.0, sway[3], life)))
        hip = P.vadd(P.vec(target), P.vadd(P.vscale(P.vec(F), real('pelvisFwd')), P.vscale(P.vec(L), side)))
        P.set_t('pelvis', hip, 'the hips: %s, then the track\'s shift of weight' % ('to the seat' if seated else 'knees soft'))
    else:
        P.notes.append('no pelvis bone: the hips stay where the bind pose has them')

    # ---- 2. the legs: feet held on the floor (seated: on their marks; standing: where they stand), knees aimed forward
    for side in 'lr':
        a, b, c = side_name('thigh', side), side_name('calf', side), side_name('foot', side)
        if not all(have(x) for x in (a, b, c)):
            P.notes.append('leg %s: a bone is missing, the leg is left as it is' % side)
            continue
        if seated:
            f, r = SEATS[name]['feet'][side.upper()]
            foot = P.vec(place_point(frame, f, r, ANKLE_Z))
            s = SEATS[name]
            knee = P.vec(place_point(frame, KNEE_AHEAD, r, s['seat_z'] + s['hip_up']))
        else:
            foot = P.vec(skel[c]['t'])
            if side == 'r' and 'stepR' in chans:
                st = P.ctl('stepR')
                arc = P.mul(P.mul(st, P.add(P.num(1.0), P.mul(st, P.num(-1.0)))), P.num(4.0 * STEP_LIFT))   # 0 at both ends
                foot = P.vadd(foot, P.vadd(P.vscale(P.vec(F), P.mul(st, P.num(rig['step_cm']))), P.vscale(P.vec(U), arc)))
            knee = P.vadd(P.bone_t(a), P.vec(v_mul(F, KNEE_AIM_STANDING)))
        primary = local_dir(skel, a, v_sub(skel[b]['t'], skel[a]['t']))
        secondary = _secondary(skel, a, v_sub(skel[b]['t'], skel[a]['t']), F)
        P.ik(a, b, c, foot, knee, primary, secondary, v_len(v_sub(skel[b]['t'], skel[a]['t'])),
             v_len(v_sub(skel[c]['t'], skel[b]['t'])), 'the %s foot held, the knee bending forward' % ('left' if side == 'l' else 'right'))
        _same_axes(P, skel, a, b, c)

    # ---- 3. the back: the lean, shared between three bones so it curves; the breath lifts the chest
    lean_f = P.add(real('leanFwd'), wave(0.41, 1.3, sway[0], life))
    lean_s = P.add(real('leanSide'), wave(0.31, 0.4, sway[1], life))
    twist = P.add(real('twist'), wave(0.23, 2.1, sway[2], life))
    ax_f, ax_s, ax_t = v_cross(U, F), v_cross(U, L), v_cross(F, L)     # turning up toward forward, up toward left, forward toward left
    spine = [b for b in ('spine_01', 'spine_03', 'spine_05') if have(b)]
    if not spine:
        P.notes.append('no spine bones: the back does not lean')
    for i, bone in enumerate(spine):
        k = P.num(RAD / len(spine))
        fwd = P.mul(lean_f, k)
        if i == len(spine) - 1:
            fwd = P.add(fwd, P.mul(breath, P.num(-BREATH_DEG['chest'] * RAD)))    # a breath in lifts the chest: back a little
        turn = P.qmul(P.qaxis(P.vec(ax_t), P.mul(twist, k)),
                      P.qmul(P.qaxis(P.vec(ax_s), P.mul(lean_s, k)), P.qaxis(P.vec(ax_f), fwd)))
        P.set_q(bone, P.qmul(turn, P.bone_q(bone)), 'global', 'the back: a third of the lean, the side lean and the turn'
                + (', and the breath' if i == len(spine) - 1 else ''))

    # ---- 4. the shoulders: the shrug, and a little with every breath
    for side in 'lr':
        clav, arm = side_name('clavicle', side), side_name('upperarm', side)
        if not (have(clav) and have(arm)):
            continue
        d = v_sub(skel[arm]['t'], skel[clav]['t'])
        axis = v_unit(v_cross(d, U))                  # turns the collarbone's far end up
        amount = P.add(P.mul(real('shrug' + side.upper()), P.num(SHRUG_DEG * RAD)), P.mul(breath, P.num(BREATH_DEG['clavicle'] * RAD)))
        P.set_q(clav, P.qmul(P.qaxis(P.vec(axis), amount), P.bone_q(clav)), 'global', 'the %s shoulder: shrug and breath' % side)

    # ---- 5. the arms: each hand to the weighted mix of its places, the elbow aimed out and down
    places = BODY_ANCHORS[name]
    for S in 'RL':
        side = S.lower()
        a, b, c = side_name('upperarm', side), side_name('lowerarm', side), side_name('hand', side)
        if not all(have(x) for x in (a, b, c)):
            P.notes.append('arm %s: a bone is missing, the arm is left as it is' % side)
            continue
        rest_name = rig['rest'][name][S]
        spec = places.get(rest_name) if rest_name else RIG_REST_PLACES.get(name, {}).get(S)
        rest = _place(P, frame, skel, spec)
        target = rest
        for ch in chans:
            if ch.startswith(S + '_') and ch[2:] != rest_name and ch[2:] in places:
                p = _place(P, frame, skel, places[ch[2:]])
                target = P.vadd(target, P.vscale(P.vsub(p, rest), P.ctl(ch)))
        if ('lift' + S) in chans:
            target = P.vadd(target, P.vscale(P.vec(U), P.mul(P.ctl('lift' + S), P.num(rig['lift_cm']))))
        out = R if S == 'R' else L
        aim = v_add(v_mul(F, ELBOW_AIM[0]), v_add(v_mul(out, ELBOW_AIM[1]), v_mul(U, ELBOW_AIM[2])))
        pole = P.vadd(P.bone_t(a), P.vec(aim))
        d = v_sub(skel[b]['t'], skel[a]['t'])
        P.ik(a, b, c, target, pole, local_dir(skel, a, d), _secondary(skel, a, d, aim), v_len(d),
             v_len(v_sub(skel[c]['t'], skel[b]['t'])), 'the %s hand to its places, the elbow out and down' % ('right' if S == 'R' else 'left'))
        _same_axes(P, skel, a, b, c)
        # the wrist straight: the hand keeps the bind pose's turn from the forearm, whatever the IK did with it
        P.set_q(c, P.bone_q(c, 'local', initial=True), 'local', 'the %s wrist straight' % side)
        # the palm turning up: the forearm turns about its own length
        roll = P.add(real('roll' + S), P.num(PALM_BASE[S]))
        axis = P.vunit(P.vsub(P.bone_t(c), P.bone_t(b)))
        P.set_q(b, P.qmul(P.qaxis(axis, P.mul(roll, P.num(ROLL_SIGN[S] * RAD))), P.bone_q(b)), 'global',
                'the %s palm turning up' % side)

    # ---- 6. the fingers: curl closes all four toward the palm; pinch brings the thumb in
    for S in 'RL':
        side = S.lower()
        hand = side_name('hand', side)
        if not have(hand):
            continue
        palm = _palm(P, skel, side)
        if palm is None:
            P.notes.append('hand %s: no finger bones found, the fingers stay as the bind pose has them' % side)
            continue
        curl = P.ctl('curl' + S) if ('curl' + S) in chans else P.num(rig['curl'][name][S])
        pinch = P.ctl('pinch' + S) if ('pinch' + S) in chans else P.num(0.0)
        thumb = P.add(P.mul(curl, P.num(0.4)), pinch)
        for finger in FINGERS + ('thumb',):
            bends = THUMB_BEND if finger == 'thumb' else FINGER_BEND
            amount = thumb if finger == 'thumb' else curl
            for j in range(3):
                bone = '%s_0%d_%s' % (finger, j + 1, side)
                if not have(bone):
                    continue
                d = _bone_dir(skel, bone)
                axis = v_cross(d, palm)
                if v_len(axis) < 1e-6:
                    P.notes.append('%s lies along the palm\'s normal: left unbent' % bone)
                    continue
                local_axis = local_dir(skel, bone, v_unit(axis))
                turn = P.qaxis(P.vec(local_axis), P.mul(amount, P.num(bends[j] * RAD)))
                P.set_q(bone, P.qmul(P.bone_q(bone, 'local', initial=True), turn), 'local',
                        '%s closing toward the palm' % bone)
    return P.as_dict()


def _place(P, frame, skel, spec):
    """An expression for where a place is now: fixed in the room, or riding a bone."""
    if spec[0] == 'place':
        return P.vec(place_point(frame, *spec[1]))
    bone, off = spec[1], spec[2]
    if bone not in skel:
        P.notes.append('a place rides %s, which this skeleton lacks: it is fixed where that bone would be' % bone)
        return P.vec(place_point(frame, *off))
    return P.vadd(P.bone_t(bone), P.vec(frame_offset(frame, *off)))


def _secondary(skel, bone, along, toward):
    """The limb's second axis, in the bone's own frame: the direction `toward` with the bone's length taken out,
    exactly as it is at the bind pose, so the IK at rest turns nothing about the limb's length."""
    u = v_unit(along)
    t = v_sub(toward, v_mul(u, v_dot(toward, u)))
    if v_len(t) < 1e-6:
        t = v_sub(skel_any_perp(u), (0.0, 0.0, 0.0))
    return local_dir(skel, bone, v_unit(t))


def skel_any_perp(u):
    a = (1.0, 0.0, 0.0) if abs(u[0]) < 0.9 else (0.0, 1.0, 0.0)
    return v_unit(v_cross(u, a))


def _same_axes(P, skel, a, b, c):
    """The IK node takes one pair of axes for both bones. Say so if the middle bone's own axes differ."""
    pa = local_dir(skel, a, v_sub(skel[b]['t'], skel[a]['t']))
    pb = local_dir(skel, b, v_sub(skel[c]['t'], skel[b]['t']))
    if v_dot(pa, pb) < 0.9:
        P.notes.append('%s and %s point along different axes (%s, %s): the IK may twist %s' % (
            a, b, tuple(round(x, 2) for x in pa), tuple(round(x, 2) for x in pb), b))
        return
    # the second axis too: the IK points the SAME local second axis of both bones at the pole, so where the middle
    # bone is rolled about its length against the root at the bind pose (the PC found MetaHuman's lowerarms are), the
    # IK twists it by that much. Give it back: a constant turn about its own length, in its own frame, right after the IK.
    sec = P.steps[-1]['secondary'] if P.steps and P.steps[-1]['op'] == 'ik' else None
    if sec is None:
        return
    angle = _roll_between(skel, a, b, c, sec)
    if abs(angle) > 1.0 * RAD:
        P.set_q(b, P.qmul(P.bone_q(b, 'local'), P.qaxis(P.vec(pb), P.num(angle))), 'local',
                '%s given back its own roll after the IK (%d degrees)' % (b, round(angle / RAD)))


def _roll_between(skel, a, b, c, sec):
    """The turn about b's length, in b's frame, that takes b's own second axis (the root's second axis as the bind
    pose has it in the room, seen from b) onto the local second axis the IK aims at the pole."""
    pb = local_dir(skel, b, v_sub(skel[c]['t'], skel[b]['t']))
    own = local_dir(skel, b, q_rotate(skel[a]['q'], sec))

    def flat(v):
        return v_sub(v, v_mul(pb, v_dot(v, pb)))
    s_own, s_ik = flat(own), flat(sec)
    if v_len(s_own) < 1e-6 or v_len(s_ik) < 1e-6:
        return 0.0
    return math.atan2(v_dot(v_cross(s_own, s_ik), pb), v_dot(s_own, s_ik))


def _bone_dir(skel, bone):
    kids = [k for k, v in skel.items() if v['parent'] == bone]
    if kids:
        return v_unit(v_sub(skel[kids[0]]['t'], skel[bone]['t']))
    par = skel[bone]['parent']
    return v_unit(v_sub(skel[bone]['t'], skel[par]['t']))


def _palm(P, skel, side):
    """The palm's normal at the bind pose, pointing out of the palm (the side the fingers close toward)."""
    hand = side_name('hand', side)
    i1, p1 = 'index_01_' + side, 'pinky_01_' + side
    if not (i1 in skel and p1 in skel):
        return None
    h = skel[hand]['t']
    n = v_unit(v_cross(v_sub(skel[i1]['t'], h), v_sub(skel[p1]['t'], h)))
    # which way is the palm: the relaxed bind-pose fingers already curl a little toward it, and the thumb sits on it
    votes = 0.0
    for finger in FINGERS:
        a, tip = '%s_01_%s' % (finger, side), '%s_03_%s' % (finger, side)
        if a in skel and tip in skel:
            votes += v_dot(v_sub(skel[tip]['t'], skel[a]['t']), n)
    t1 = 'thumb_01_' + side
    thumb = v_dot(v_sub(skel[t1]['t'], h), n) if t1 in skel else 0.0
    if votes == 0.0 and thumb == 0.0:
        P.notes.append('hand %s: the palm\'s side could not be told; fingers close toward one side, check by screenshot' % side)
    if (votes if abs(votes) > 0.5 else thumb) < 0:
        n = v_mul(n, -1.0)
    if votes and thumb and (votes > 0) != (thumb > 0):
        P.notes.append('hand %s: the fingers and the thumb disagree about which side the palm is; the fingers were believed' % side)
    return n
