# Evening clothes for the three built people, made on this PC from each person's own body. Nothing is
# downloaded or bought. Prepend character_values.py. Run with Lvl_Parlor open, after place_characters.py.
# PC steps: docs/CHARACTERS.md section 11.
#
# Why: the only garment MetaHuman Creator has installed is a T-shirt and shorts, and the people are barefoot.
# How: a garment is a copy of the person's body mesh, cut to the garment's outline and pushed out from the
# skin by a centimetre or two. It keeps the body's own skin weights, so it bends where the body bends and
# fits whoever it was cut from. Geometry Script, which ships with the engine, does the copying and cutting.
#   men    dress shirt, black trousers, white dinner jacket open in a V over the shirt, black shoes
#   Lucia  evening pyjamas of 1962 (a hip-length tunic over wide palazzo trousers), slippers
# What each piece covers, and by how much it stands off the skin, is OUTFIT in character_values.py.
#
# For each person this script
#   - reads the Body mesh of the figure MH_<Name>, and learns from the skin weights which part of the body
#     every point belongs to (no bone position is needed, only bone names);
#   - writes one skeletal mesh per piece to CLOTHES_PATH/<Name>/SKM_<Name>_<Piece>, on the body's skeleton;
#   - stands each piece on the figure as an actor <Name>_Clothes_<Piece> in the folder Characters/Clothes,
#     following the Body's pose and playing the Body's idle;
#   - hides the Creator's T-shirt and shorts on the figure (they stay in the Blueprint).
# UNDO = True removes the pieces from the level and shows the Creator's garment again; the mesh assets stay.
# Rerun after every place_characters.py (which removes the pieces with the figure they hang on).
# The script reports what it found and made and does not stop on what the engine refuses.
import json
import zlib
import math

UNDO = globals().get('UNDO', False)
SAVE = globals().get('SAVE', True)
ONLY = globals().get('ONLY', None)
REMAKE = globals().get('REMAKE', True)          # False: keep mesh assets that exist and only dress the figures

eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rep = {'made': {}, 'worn': {}, 'hidden': {}, 'components': {}, 'body': {}, 'check': {}, 'how': {}, 'warnings': [], 'undone': [], 'saved': False}
TRIM = 1.5      # cm of body kept past a hem or cuff and drawn back to it, so the edge is a clean line
HEM_TRIM = 3.0  # cm for the hem of a top: the points of a thigh lie further apart than those of a wrist
EDGE_TRIM = 2.2 # cm for the edges of a V, a lapel and a tie
SLACK = 5.0     # cm: how far hung cloth may leave the trunk to bridge a hollow (between the shoulder blades, under the chest)


def low(x):
    return str(x).lower()


def call(label, fn):
    try:
        return True, fn()
    except Exception as e:
        rep['warnings'].append('%s: %s' % (label, str(e)[:140]))
        return False, None


# ---------- the body, as numbers (no engine below this line until `engine`) ----------
def part_of(bone):
    # (part, side) from a bone's name. MetaHuman bodies carry many helper bones (twists, correctives): each
    # is named after the limb it helps, so words are enough. Fingers before hands, toes before feet.
    b = low(bone)
    side = 'l' if b.endswith('_l') else 'r' if b.endswith('_r') else ''
    for part, words in PARTS:
        if any(w in b for w in words):
            return part, side
    return 'torso', side


def pct(vals, q):
    vals = sorted(vals)
    return vals[min(len(vals) - 1, max(0, int(round(q * (len(vals) - 1)))))] if vals else None


def centre(points):
    n = float(len(points)) or 1.0
    return [sum(p[i] for p in points) / n for i in range(3)]


def flat(v):
    # the level part of a direction, at length one
    d = math.hypot(v[0], v[1])
    return [v[0] / d, v[1] / d, 0.0] if d > 1e-9 else [0.0, 0.0, 0.0]


def level_of(n):
    # The level part of a direction out of the skin. Where the skin faces nearly straight up or down (the
    # fork of the legs, under a fold) there is hardly a level part, and the cloth is hardly pushed.
    d = math.hypot(n[0], n[1])
    w = min(1.0, d / 0.3)
    return [n[0] / d * w, n[1] / d * w, 0.0] if d > 1e-9 else [0.0, 0.0, 0.0]


def measure(pos, part):
    # The landmarks every outline is drawn from, taken from where the parts of the body are. Heights in cm.
    def of(name, side=None):
        return [pos[i] for i in range(len(pos)) if part[i][0] == name and (side is None or part[i][1] == side)]
    m, missing = {}, [n for n in ('thigh', 'shin', 'foot', 'upperarm', 'forearm', 'torso') if not of(n)]
    trunk = len(of('torso')) + len(of('pelvis'))
    if of('shin') and of('forearm') and trunk * 10 < len(pos):
        # Arms and legs but next to no trunk: the build cut away the skin its garment covered.
        return None, ('the body has %d points and only %d on the trunk: the build removed the skin under the Creator\'s garment. '
                      'Build this person with no garment (the name in TAILORED, then STEPS=(\'clothes\',), then BUILD, recolour_built.py, place_characters.py) and run again'
                      % (len(pos), trunk))
    if missing:
        return None, 'no point of the body belongs to %s: the bones are not named as expected (their names are under body.<Name>.bones_seen; put a word of the right ones in PARTS)' % ', '.join(missing)
    z = lambda pts: [p[2] for p in pts]
    m['floor'] = min(z(pos))
    m['ankle'] = pct(z(of('foot')), 0.9)           # the foot alone: the many points of the toes would drag it to the floor
    m['knee'] = pct(z(of('shin')), 0.9)
    m['hip'] = pct(z(of('thigh')), 0.9)
    m['shoulder'] = pct(z(of('upperarm')), 0.9)
    m['top'] = max(z(of('torso')))                 # where the body mesh ends at the neck: the head is another mesh
    m['waist'] = m['hip'] + 0.35 * (m['shoulder'] - m['hip'])
    m['mid'] = centre(of('torso'))
    toes = of('toe') or [p for p in of('foot') if p[2] < m['floor'] + 3.0]
    m['fwd'] = flat([a - b for a, b in zip(centre(toes), centre(of('shin')))])
    m['left'] = flat([a - b for a, b in zip(centre(of('upperarm', 'l')), centre(of('upperarm', 'r')))])
    # Each arm has its own line from shoulder to wrist; a sleeve ends at a share of it.
    m['arm'] = {}
    for s in ('l', 'r'):
        up, fore = of('upperarm', s), of('forearm', s)
        if not up or not fore:
            continue
        a, b = centre(up), centre(fore)
        d = [y - x for x, y in zip(a, b)]
        n = math.sqrt(sum(c * c for c in d)) or 1.0
        axis = [c / n for c in d]
        along = lambda p: sum((p[i] - a[i]) * axis[i] for i in range(3))
        m['arm'][s] = (a, axis, min(along(p) for p in up), max(along(p) for p in fore))
    return m, ''


def arm_length(side, m):
    a, axis, s0, s1 = m['arm'][side]
    return (s1 - s0) or 1.0


def arm_share(p, side, m):
    if side not in m['arm']:
        return 0.0
    a, axis, s0, s1 = m['arm'][side]
    s = sum((p[i] - a[i]) * axis[i] for i in range(3))
    return (s - s0) / ((s1 - s0) or 1.0)


def ramp(x):
    return max(0.0, min(1.0, x))


def hull(pts):
    # the convex outline of points on the floor plan, anticlockwise
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in pts))
    if len(pts) < 3:
        return pts
    turn = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and turn(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and turn(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def reach(c, d, outline):
    # how far from c, going the way d, the outline is. None if it is never met.
    best = None
    for k in range(len(outline)):
        a, b = outline[k], outline[(k + 1) % len(outline)]
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        t = ((a[0] - c[0]) * ey - (a[1] - c[1]) * ex) / den
        u = ((a[0] - c[0]) * d[1] - (a[1] - c[1]) * d[0]) / den
        if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t > best):
            best = t
    return best


SECTORS = 72


def hang(pos, idx, step=1.5, drop_from=None, taper=0.0):
    # Cloth does not follow the hollows of a body: it hangs from the points that stand out. For each height,
    # the outline cloth would take round the given points (chest, hips, both thighs together): a taut band.
    # With drop_from, cloth below that height also falls from whatever stands out above it (a jacket falls
    # from the chest and the shoulder blades and does not come in at the waist), coming in by `taper` cm
    # for each cm it falls.
    # Returns at(z) -> (centre, outline below, outline above, share of the one above, fall below, fall above).
    if not idx:
        return lambda z: None
    z0 = min(pos[i][2] for i in idx)
    bins = {}
    for i in idx:
        bins.setdefault(int((pos[i][2] - z0) // step), []).append((pos[i][0], pos[i][1]))
    rings = {}
    for k, pts in bins.items():
        h = hull(pts)
        if len(h) >= 3:
            rings[k] = [[sum(q[0] for q in h) / len(h), sum(q[1] for q in h) / len(h)], h, None]
    keys = sorted(rings)
    if drop_from is not None:
        above = None
        for k in reversed(keys):
            if z0 + (k + 0.5) * step > drop_from:
                continue
            c, h = rings[k][0], rings[k][1]
            own = [reach(c, [math.cos(2 * math.pi * t / SECTORS), math.sin(2 * math.pi * t / SECTORS)], h) or 0.0 for t in range(SECTORS)]
            fall = own if above is None else [max(own[t], above[1][t] - taper * step * (above[0] - k)) for t in range(SECTORS)]
            rings[k][2] = fall
            above = (k, fall)

    def at(z):
        if not keys:
            return None
        x = (z - z0) / step - 0.5
        lo = max([k for k in keys if k <= x] or [keys[0]])
        hi = min([k for k in keys if k > x] or [keys[-1]])
        f = ramp((x - lo) / float(hi - lo)) if hi != lo else 0.0
        (ca, ha, fa), (cb, hb, fb) = rings[lo], rings[hi]
        return [ca[0] + (cb[0] - ca[0]) * f, ca[1] + (cb[1] - ca[1]) * f], ha, hb, f, fa, fb
    return at


def neck_loop(pos, tris, part, m):
    # A MetaHuman body is open at the top in a wide scoop from shoulder to shoulder: the neck and the upper
    # chest belong to the head's mesh. Returns the edges round that opening, as pairs of point numbers in the
    # order their one triangle goes round them, each point standing for all that share its place.
    key = lambda i: (round(pos[i][0], 2), round(pos[i][1], 2), round(pos[i][2], 2))
    first, count, way = {}, {}, {}
    for a, b, c in tris:
        for u, v in ((a, b), (b, c), (c, a)):
            ku, kv = key(u), key(v)
            first.setdefault(ku, u)
            first.setdefault(kv, v)
            e = (ku, kv) if ku < kv else (kv, ku)
            count[e] = count.get(e, 0) + 1
            way[e] = (ku, kv)
    edges = []
    for e, n in count.items():
        if n != 1 or e[0] == e[1]:
            continue
        u, v = first[way[e][0]], first[way[e][1]]
        if all(part[i][0] in ('torso', 'neck', 'upperarm') and pos[i][2] > m['shoulder'] - 14.0 for i in (u, v)):
            edges.append((u, v))
    return edges


def skin_near(skin, m):
    # The head's mesh near the neck (it holds the neck, the collarbones and the upper chest), in a grid of
    # 2 cm squares, so cloth can be laid over it. None when no head was read.
    grid = {}
    for p in skin or []:
        if m['shoulder'] - 18.0 < p[2] < m['top'] + 14.0:
            grid.setdefault((int(math.floor(p[0] / 2.0)), int(math.floor(p[1] / 2.0))), []).append(p)
    return grid or None


def skin_top(grid, q, reach_cm, ceiling, keep=None, steep=2.0):
    # The height of the skin under q: the highest within reach_cm of q across the floor and below the
    # ceiling, but no more than `steep` cm above the lowest there. A shoulder or a chest slopes; the neck and
    # the throat are a wall, and cloth laid to the top of a wall stood as a cone over Lucia's mouth.
    best = lowest = None
    cx, cy, n = int(math.floor(q[0] / 2.0)), int(math.floor(q[1] / 2.0)), int(reach_cm // 2.0) + 1
    for ix in range(cx - n, cx + n + 1):
        for iy in range(cy - n, cy + n + 1):
            for p in grid.get((ix, iy), ()):
                if p[2] <= ceiling and math.hypot(p[0] - q[0], p[1] - q[1]) <= reach_cm and (keep is None or keep(p)):
                    best = p[2] if best is None else max(best, p[2])
                    lowest = p[2] if lowest is None else min(lowest, p[2])
    return None if best is None else min(best, lowest + steep)


def neck_radius(grid, centre, d, lo, hi):
    # How far the neck stands out from its middle in direction d, between two heights that are above the
    # shoulders (lower down the chest and the shoulders would be taken for neck). None if no skin is there.
    best = None
    for pts in grid.values():
        for p in pts:
            if not lo <= p[2] <= hi:
                continue
            v = [p[0] - centre[0], p[1] - centre[1]]
            r = math.hypot(v[0], v[1])
            if 1.0 < r < 11.0 and (v[0] * d[0] + v[1] * d[1]) / r > 0.94 and (best is None or r > best):
                best = r
    return best


def yoke(piece, pos, new, keep, edges, m, bones, skin=None):
    # Closes a top over the shoulders, from the edge of the body's neck opening in to a ring round the neck,
    # and for a shirt stands a collar band on that ring. Made only where the piece has kept both ends of an
    # edge, so a jacket's stays open in front and a tie's is a strip. Where the head's mesh was read (`skin`,
    # from skin_near) the cloth is laid over it: no row lies lower than the skin under it, and the ring is
    # as wide as the neck there. Returns (points, triangles): a point is (place, the body point whose skin
    # weights it takes); a triangle names body points by number and new points as ('n', k).
    spec = piece.get('collar')
    whole = sorted(set(i for e in edges for i in e))         # the whole opening, whatever this piece keeps of it
    edges = [(u, v) for u, v in edges if keep[u] and keep[v]]
    if not spec or not edges:
        return [], []
    fwd, off = m['fwd'], piece['off']
    loop = sorted(set(i for e in edges for i in e))
    if 'neck_01' in bones:
        nx, ny, back = bones['neck_01'][0], bones['neck_01'][1], bones['neck_01'][2] + 0.5
    else:
        # no bone was read: the neck stands a little behind the middle of the opening, at its highest edge
        cx, cy = sum(pos[i][0] for i in whole) / len(whole), sum(pos[i][1] for i in whole) / len(whole)
        nx, ny, back = cx - 2.0 * fwd[0], cy - 2.0 * fwd[1], max(pos[i][2] for i in whole) + 1.0
    ease, height = spec.get('ease', 0.5), spec.get('height', 0.0)
    # the ring, point by point: its direction from the neck, its width, its height, the width of the band's top
    ring = {}
    for i in loop:
        d = flat([new[i][0] - nx, new[i][1] - ny, 0.0])
        ahead = d[0] * fwd[0] + d[1] * fwd[1]                    # 1 in front of the neck, -1 behind it
        lift = min(off, 1.5)                                     # a thick jacket still lets the shirt collar show
        z = back - spec.get('drop', 4.0) * (ahead + 1.0) / 2.0 + lift     # lower at the throat than at the nape
        r = top_r = spec['radius']
        if skin:
            got = neck_radius(skin, (nx, ny), d, back + 1.0, back + 4.0)
            if got is not None:
                r = top_r = min(max(spec['radius'] - 1.5, got + ease + off), spec['radius'] + spec.get('wide', 3.0))
            # the chest and the shoulder just outside the ring must be under it
            under = skin_top(skin, [nx + d[0] * r, ny + d[1] * r], 1.6, back + 1.0,
                             keep=lambda p, r=r: math.hypot(p[0] - nx, p[1] - ny) >= r - 0.3)
            if under is not None:
                # never above the nape's own height: a collar is a level-topped ring, not a funnel
                z = min(max(z, under + lift + 0.3), back + lift)
        ring[i] = [d, r, z, top_r, math.atan2(d[1], d[0])]
    # a ring is a smooth line: each point takes the mean of itself and its two neighbours on each side
    order = sorted(loop, key=lambda i: ring[i][4])
    if len(order) >= 5:
        was = {i: list(ring[i]) for i in order}
        for k, i in enumerate(order):
            near = [was[order[(k + j) % len(order)]] for j in (-2, -1, 0, 1, 2)]
            near = [x for x in near if abs(math.atan2(math.sin(x[4] - was[i][4]), math.cos(x[4] - was[i][4]))) < 0.5]
            for f in (1, 3):
                ring[i][f] = sum(x[f] for x in near) / len(near)
            ring[i][2] = max(was[i][2], sum(x[2] for x in near) / len(near))
    # the top of a collar band is a level line that only tilts from nape to throat: the ring's height
    # smoothed three times over (Enzo's band stood notched like a battlement)
    level = {i: ring[i][2] for i in order}
    for _ in range(3 if len(order) >= 5 else 0):
        was = dict(level)
        for k, i in enumerate(order):
            near = [order[(k + j) % len(order)] for j in (-3, -2, -1, 0, 1, 2, 3)]
            near = [was[j] for j in near if abs(math.atan2(math.sin(ring[j][4] - ring[i][4]), math.cos(ring[j][4] - ring[i][4]))) < 0.7]
            level[i] = sum(near) / len(near)
    rows = spec.get('rows', 6)
    pts, tri, made = [], [], {}

    def add(place, src):
        pts.append((place, src))
        return ('n', len(pts) - 1)
    for i in loop:
        p = new[i]
        d, r, z, top_r, _ = ring[i]
        end = [nx + d[0] * r, ny + d[1] * r, z]
        column = [i]
        for row in range(1, rows + 1):
            t = row / float(rows)
            swell = spec.get('swell', 1.5) * 4.0 * t * (1.0 - t)     # the shoulder is round, not a straight line
            q = [p[k] + (end[k] - p[k]) * t for k in range(3)]
            q = [q[0] + d[0] * swell * 0.5, q[1] + d[1] * swell * 0.5, q[2] + swell]
            if skin and row < rows:
                # skin outside the ring only (inside it is the neck itself), and not the chin above
                under = skin_top(skin, q, 1.6, back + 1.0, keep=lambda s, r=r: math.hypot(s[0] - nx, s[1] - ny) >= r - 0.3)
                if under is not None:
                    q[2] = min(max(q[2], under + off + 0.3), back + off + 1.5)
            column.append(add(q, i))
        if height:
            column.append(add([nx + d[0] * top_r, ny + d[1] * top_r, max(level[i] + height, z + 1.5)], i))
        made[i] = column
    # each row is a smooth line round the neck, as the ring is (Enzo's shoulders were angular plates)
    # and each column a smooth line from the shoulder in to the neck (without the lapel the men wore a lumpy
    # ring of cloth round the neck). Three times over; the ring itself and the band stay.
    for _ in range(3 if len(order) >= 5 else 0):
        for row in range(1, rows):
            was = {i: pts[made[i][row][1]][0][2] for i in order}
            for k, i in enumerate(order):
                near = [order[(k + j) % len(order)] for j in (-3, -2, -1, 0, 1, 2, 3)]
                near = [was[j] for j in near if abs(math.atan2(math.sin(ring[j][4] - ring[i][4]), math.cos(ring[j][4] - ring[i][4]))) < 0.7]
                pts[made[i][row][1]][0][2] = sum(near) / len(near)
        for i in order:
            col = [new[i][2]] + [pts[made[i][row][1]][0][2] for row in range(1, rows + 1)]
            for row in range(1, rows):
                pts[made[i][row][1]][0][2] = 0.5 * col[row] + 0.25 * (col[row - 1] + col[row + 1])
    for u, v in edges:
        cu, cv = made[u], made[v]
        for r in range(len(cu) - 1):
            # the other way round the shared edge than the body's own triangle, so both face the same side
            tri.append((cv[r], cu[r], cu[r + 1]))
            tri.append((cv[r], cu[r + 1], cv[r + 1]))
    return pts, tri


def relax(piece, pos, new, keep, nrm, tris, hold=()):
    # Irons a piece: each point of the cloth moves toward the middle of its neighbours, `smooth` times
    # over, so the lumps of the body under it (ribs, chest, belly) and the steps of the cut are gone. Points
    # on an edge of the piece (hem, cuff, the V, the neck) stay where they are, and no point comes closer to
    # the skin than 70% of the piece's thickness. Points that share a place move as one.
    turns = int(piece.get('smooth') or 0)
    if not turns or not tris:
        return new
    key = lambda i: (round(pos[i][0], 2), round(pos[i][1], 2), round(pos[i][2], 2))
    group, members = {}, {}
    for i in range(len(pos)):
        if keep[i]:
            g = group.setdefault(key(i), len(group))
            members.setdefault(g, []).append(i)
    of = lambda i: group[key(i)]
    near, fixed = {g: set() for g in members}, set(of(i) for i in hold if keep[i])
    for a, b, c in tris:
        ks = [keep[a], keep[b], keep[c]]
        if not all(ks):
            for i, k in zip((a, b, c), ks):
                if k:
                    fixed.add(of(i))                 # beside something cut away: an edge of the piece
            continue
        ga, gb, gc = of(a), of(b), of(c)
        for u, v in ((ga, gb), (gb, gc), (gc, ga)):
            if u != v:
                near[u].add(v)
                near[v].add(u)
    at = {g: list(new[ms[0]]) for g, ms in members.items()}
    least = 0.7 * piece['off']
    for g, ms in members.items():
        i = ms[0]
        if sum((new[i][k] - pos[i][k]) * nrm[i][k] for k in range(3)) < least:
            fixed.add(g)        # hung cloth that does not stand out along its own skin (between the thighs): left alone
    for _ in range(turns):
        was = at
        at = {}
        for g, ms in members.items():
            if g in fixed or len(near[g]) < 3:
                at[g] = was[g]
                continue
            mean = [sum(was[n][k] for n in near[g]) / len(near[g]) for k in range(3)]
            q = [was[g][k] + 0.5 * (mean[k] - was[g][k]) for k in range(3)]
            i = ms[0]
            out = sum((q[k] - pos[i][k]) * nrm[i][k] for k in range(3))
            if out < least:
                q = [q[k] + nrm[i][k] * (least - out) for k in range(3)]
            at[g] = q
    out = [list(p) for p in new]
    for g, ms in members.items():
        for i in ms:
            out[i] = list(at[g])
    return out


def lapel_line(piece, new, keep, part, m):
    # Where a lapel is to be painted on a jacket, measured on the jacket as cut: the edge of its V as a
    # straight line from the button (`slope` cm sideways per cm up), from the innermost cloth at each height.
    # Returns the numbers the material needs, or None if the jacket has no V to paint beside.
    spec, opening = piece.get('paint'), piece.get('open')
    if not spec or not opening:
        return None
    fwd, left, mid = m['fwd'], m['left'], m['mid']
    zb, zt = m['hip'] + opening['button'], m['shoulder'] - spec.get('below_shoulder', 1.0)
    inner = {}
    for i, k in enumerate(keep):
        p = new[i]
        if not k or part[i][0] not in ('torso', 'pelvis') or not zb + 2.0 < p[2] < zt:
            continue
        if (p[0] - mid[0]) * fwd[0] + (p[1] - mid[1]) * fwd[1] <= 0:
            continue
        lat = abs((p[0] - mid[0]) * left[0] + (p[1] - mid[1]) * left[1])
        b = int((p[2] - zb) // 2.0)
        if b not in inner or lat < inner[b][0]:
            inner[b] = (lat, p[2] - zb)
    if len(inner) < 4:
        return None
    slope = sum(lat * h for lat, h in inner.values()) / sum(h * h for lat, h in inner.values())
    under = opening.get('under', 1.0)
    slope = slope / under                 # the V as it is to be seen; the cloth was cut `under` times as wide
    return {'button': round(zb, 2), 'top': round(zt, 2), 'slope': round(slope, 4), 'width': spec['width'],
            **({'edge': opening.get('edge', 0.6)} if under < 1.0 else {}),
            'left': [round(left[0], 4), round(left[1], 4), 0.0], 'fwd': [round(fwd[0], 4), round(fwd[1], 4), 0.0],
            'mid_left': round(mid[0] * left[0] + mid[1] * left[1], 3), 'mid_fwd': round(mid[0] * fwd[0] + mid[1] * fwd[1], 3),
            'colour': spec['colour'], 'rough': spec['rough']}


def tidy(pos, part, m):
    # A point high on the trunk, inside the shoulders, is trunk whatever bone moves it most. (On Nico the
    # collar and upper chest answered to some bone that is not named like a trunk bone, and his shirt had a
    # scoop from shoulder to shoulder.) Returns how many points were put right.
    lat = lambda p: abs(sum((p[k] - m['mid'][k]) * m['left'][k] for k in range(3)))
    arms = sorted(lat(pos[i]) for i in range(len(pos)) if part[i][0] == 'upperarm')
    inside = arms[len(arms) // 10] if arms else 0.0
    moved = 0
    for i, p in enumerate(pos):
        if part[i][0] not in ('torso', 'pelvis', 'upperarm', 'forearm') and p[2] > m['waist'] and lat(p) < inside:
            part[i] = ('torso', part[i][1])
            moved += 1
    return moved


def cut_top(piece, pos, nrm, part, m):
    # A shirt, jacket, tunic or tie. The trunk and skirt hang (see `hang`); the sleeves follow the arm.
    off = piece['off']
    keep, new = [False] * len(pos), [list(p) for p in pos]
    hem = m['hip'] + piece['hem']
    top = m['top'] - piece.get('neck', 0.0)
    trunk = [i for i in range(len(pos)) if part[i][0] in ('torso', 'pelvis', 'thigh') and pos[i][2] >= hem - HEM_TRIM]
    drop = piece.get('drop')
    at = hang(pos, trunk, drop_from=(m['shoulder'] - 6.0) if drop is not None else None, taper=drop or 0.0)
    fwd, left = m['fwd'], m['left']
    opening, strip, band = piece.get('open') or piece.get('band'), piece.get('strip'), piece.get('band')
    for i in trunk:
        p = pos[i]
        z = p[2]
        if z > top:
            continue
        low = m['hip'] + strip['low'] if strip else hem
        if z < low - HEM_TRIM:
            continue
        got = at(z)
        if got is None:
            continue
        c, ha, hb, f, fa, fb = got
        d = [p[0] - c[0], p[1] - c[1]]
        r = math.hypot(d[0], d[1])
        if r < 1e-6:
            continue
        d = [d[0] / r, d[1] / r]
        ang = math.atan2(d[0] * left[0] + d[1] * left[1], d[0] * fwd[0] + d[1] * fwd[1])     # 0 is straight ahead
        edge = None
        if band and z <= m['hip'] + band['button'] - HEM_TRIM:
            continue                                 # a lapel begins at the button
        if band and z < m['hip'] + band['button']:
            low = m['hip'] + band['button']
        if opening and z > m['hip'] + opening['button'] - (HEM_TRIM if band else 0.0):
            # The jacket stands open in a V from the button to the collar: the shirt and tie show in it.
            up = ramp((z - (m['hip'] + opening['button'])) / ((top - m['hip'] - opening['button']) or 1.0))
            # `under`: the cloth is cut narrower than the V, and the jacket's material cuts the V itself as a
            # straight line (painted()). A V cut in the mesh can only be as clean as the body's triangles.
            wide = math.radians(opening['angle']) * up * (1.0 if band else opening.get('under', 1.0))
            # The body has a line of points down its middle, and triangles that cross it. Where the V is
            # narrower than the trim every point near the middle was kept and drawn to an edge, and those
            # triangles closed the front: the jacket read as a smock. The middle line always goes.
            if abs(ang) < wide - EDGE_TRIM / r or abs(ang) * r < 0.3:
                continue
            if abs(ang) < wide:
                edge = math.copysign(wide, ang)
            if band:
                # the lapel: a band along the edge of the V and nothing else of the jacket. It is a point
                # at the button and widens to the collar (a band of one width read as a pair of braces)
                outer = wide + math.radians(band['width']) * (0.15 + 0.85 * up)
                if abs(ang) > outer + EDGE_TRIM / r:
                    continue
                if abs(ang) > outer:
                    edge = math.copysign(outer, ang)
        lat = None
        if strip:
            # a tie is a straight strip of one width, measured in cm from the middle of the body (by angle
            # it grew and shrank with the chest and its edges waved)
            lat = (p[0] - m['mid'][0]) * left[0] + (p[1] - m['mid'][1]) * left[1]
            if abs(ang) > 1.2 or abs(lat) > strip['half'] + EDGE_TRIM:
                continue
        if edge is not None:
            # a point just past an edge is drawn onto it, so the edge is a clean line
            d = [fwd[0] * math.cos(edge) + left[0] * math.sin(edge), fwd[1] * math.cos(edge) + left[1] * math.sin(edge)]
        ta, tb = reach(c, d, ha), reach(c, d, hb)
        if ta is None and tb is None:
            taut = r
        else:
            ta, tb = (ta if ta is not None else tb), (tb if tb is not None else ta)
            taut = ta + (tb - ta) * f
        if part[i][0] != 'thigh':
            taut = min(taut, r + SLACK)             # cloth bridges a hollow, it does not leave the body
        if fa is not None or fb is not None:
            # falling from what stands out above: the chest, the shoulder blades
            # between two neighbouring directions of the table, so the cloth is not stepped (a tunic read as quilted)
            t = math.atan2(d[1], d[0]) / (2 * math.pi) * SECTORS
            t0, tf = int(math.floor(t)) % SECTORS, t - math.floor(t)
            t1 = (t0 + 1) % SECTORS
            la, lb = (fa if fa is not None else fb), (fb if fb is not None else fa)
            ga, gb = la[t0] + (la[t1] - la[t0]) * tf, lb[t0] + (lb[t1] - lb[t0]) * tf
            taut = max(taut, min(ga + (gb - ga) * f, r + 2.0 * SLACK))
        out = max(taut, r) + off
        if piece.get('flare'):
            out += piece['flare'] * ramp((m['waist'] - z) / ((m['waist'] - hem) or 1.0))
        keep[i] = True
        new[i] = [c[0] + d[0] * out, c[1] + d[1] * out, max(z, low)]
        if lat is not None:
            now = (new[i][0] - m['mid'][0]) * left[0] + (new[i][1] - m['mid'][1]) * left[1]
            if abs(now) > strip['half']:
                back = now - math.copysign(strip['half'], now)
                new[i][0] -= left[0] * back
                new[i][1] -= left[1] * back
    board = piece.get('board')
    if board:
        # A dinner jacket has a canvas front: from the chest down it is one flat fall of cloth, and does not
        # follow the chest in over the stomach and out again. Cut from the body alone, a stout man's jacket
        # showed a chest above a belly and read as a woman's jumper (Enzo, 2026-12-21). So the front is made
        # a board: in each strip of the front, from the chest line down to the hem, every point stands as far
        # forward as the foremost point of that strip. Above the chest line the cloth slopes back to the collar.
        zc = m['shoulder'] - board['below']
        mid = m['mid']
        f_of = lambda q: (q[0] - mid[0]) * fwd[0] + (q[1] - mid[1]) * fwd[1]
        l_of = lambda q: (q[0] - mid[0]) * left[0] + (q[1] - mid[1]) * left[1]
        front = [i for i in trunk if keep[i] and f_of(new[i]) > board.get('from', 4.0)]
        w = board.get('strip', 3.0)
        most = {}
        for i in front:
            if new[i][2] <= zc + 2.0:
                k = int(math.floor(l_of(new[i]) / w))
                most[k] = max(most.get(k, 0.0), f_of(new[i]))
        # each strip also takes a share of its neighbours, so the board is not stepped from strip to strip
        even = {k: max(v, 0.5 * (v + max(most.get(k - 1, v), most.get(k + 1, v)))) for k, v in most.items()}
        for i in front:
            x = l_of(new[i]) / w - 0.5
            k0 = int(math.floor(x))
            if k0 not in even and k0 + 1 not in even:
                continue
            a0, a1 = even.get(k0, even.get(k0 + 1)), even.get(k0 + 1, even.get(k0))
            want = a0 + (a1 - a0) * (x - k0)
            if new[i][2] > zc:
                want -= board.get('slope', 0.9) * (new[i][2] - zc)
            push = want - f_of(new[i])
            if push > 0.0:
                new[i][0] += fwd[0] * push
                new[i][1] += fwd[1] * push
    if piece.get('sleeve'):
        for i, p in enumerate(pos):
            name, side = part[i]
            if name not in ('upperarm', 'forearm') or side not in m['arm']:
                continue
            share, length = arm_share(p, side, m), arm_length(side, m)
            if share > piece['sleeve'] + TRIM / length:
                continue
            keep[i] = True
            back = 0.0
            if share > piece['sleeve']:
                # past the cuff: drawn back along the arm to the cuff line, so the cuff is a clean ring
                back = (share - piece['sleeve']) * length
            axis = m['arm'][side][1]
            new[i] = [p[k] + nrm[i][k] * off - axis[k] * back for k in range(3)]
    return keep, new


def cut(piece, pos, nrm, part, m):
    # For one piece: which points of the body it keeps, and where each kept point goes. Returns (keep, new).
    kind, off = piece['kind'], piece['off']
    if kind == 'top':
        return cut_top(piece, pos, nrm, part, m)
    keep, new = [False] * len(pos), [list(p) for p in pos]
    for i, p in enumerate(pos):
        name, side = part[i]
        z, n = p[2], nrm[i]
        level = level_of(n)
        lat = sum((p[k] - m['mid'][k]) * m['left'][k] for k in range(3))
        push, extra, clamp_z = list(n), [0.0, 0.0, 0.0], None
        # facing the other leg: true on the inside of a thigh or a shin
        inward = sum(level[k] * m['left'][k] for k in range(3)) * (1.0 if lat >= 0 else -1.0) < 0
        if kind == 'legs':
            if name in ('thigh', 'shin'):
                keep[i] = z >= m['ankle'] + piece['ankle'] - TRIM
                clamp_z = m['ankle'] + piece['ankle']
            elif name in ('torso', 'pelvis'):
                keep[i] = z <= m['hip'] + piece['rise']
            if keep[i] and name in ('thigh', 'shin'):
                # A trouser leg hangs: it leaves the leg level, never up or down, and widens below the knee.
                # The inside of the leg widens least, or the two legs would run into each other.
                push = level
                f = piece.get('flare', 0.0) * ramp((m['knee'] - z) / ((m['knee'] - m['ankle']) or 1.0))
                extra = [level[k] * f * (0.25 if inward else 1.0) for k in range(3)]
        elif kind == 'feet':
            if name in ('foot', 'toe'):
                keep[i] = True
            elif name == 'shin':
                keep[i] = z <= m['ankle'] + piece['top']
            if keep[i] and name == 'toe':
                # toes become the toe of a shoe
                extra = [n[k] * piece.get('toe', 0.0) for k in range(3)]
            if keep[i] and z < m['floor'] + 0.8:
                push, extra = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]           # the sole stays on the floor
        if keep[i]:
            new[i] = [p[k] + push[k] * off + extra[k] for k in range(3)]
            if clamp_z is not None and new[i][2] < clamp_z:
                # below the hem: lifted to the hem line. The edge of the cloth is then level, not the
                # zigzag of the body's triangles.
                new[i][2] = clamp_z
    return keep, new


def showing(pieces, pos, nrm, part, m):
    # A check on the cut itself, before anything is made: which points of the body that ought to be under
    # cloth are under none, and which points of a piece ended up inside the body instead of outside it.
    # `pieces` is [(piece, keep, new)]. It cannot see what the pose does to the cloth afterwards.
    bare, inside = {}, {}
    under = [False] * len(pos)
    for piece, keep, new in pieces:
        for i, k in enumerate(keep):
            if not k:
                continue
            under[i] = True
            if piece['kind'] == 'top' and part[i][0] in ('torso', 'pelvis', 'thigh'):
                # hung cloth: it must not be nearer the middle of the body than the skin it covers
                gone_in = math.hypot(new[i][0] - m['mid'][0], new[i][1] - m['mid'][1]) < math.hypot(pos[i][0] - m['mid'][0], pos[i][1] - m['mid'][1]) - 0.5
                if gone_in and part[i][0] != 'thigh':
                    inside[piece['name']] = inside.get(piece['name'], 0) + 1
                continue
            out = sum((new[i][j] - pos[i][j]) * nrm[i][j] for j in range(3))
            moved = math.sqrt(sum((new[i][j] - pos[i][j]) ** 2 for j in range(3)))
            sole = piece['kind'] == 'feet' and pos[i][2] < m['floor'] + 0.8
            if out < 0.05 and not sole and moved < 3.0 * piece['off'] + 0.01:
                inside[piece['name']] = inside.get(piece['name'], 0) + 1
    for i, p in enumerate(pos):
        name = part[i][0]
        ought = (name in ('torso', 'pelvis', 'thigh', 'foot', 'toe') and p[2] < m['top'] - 6.0) or (name == 'shin' and p[2] > m['ankle'] + 4.0)
        if ought and not under[i]:
            bare[name] = bare.get(name, 0) + 1
    return bare, inside


def normals(pos, tris, part):
    # One direction out of the skin per point. Points that share a place share a direction, so a seam in the
    # body does not open when the cloth is pushed out. Without triangles: straight out from the limb's middle.
    groups = {}
    for i, p in enumerate(pos):
        groups.setdefault(part[i], []).append(p)
    mids = {g: centre(pts) for g, pts in groups.items()}
    if tris:
        acc = {}
        key = lambda p: (round(p[0], 2), round(p[1], 2), round(p[2], 2))
        for a, b, c in tris:
            pa, pb, pc = pos[a], pos[b], pos[c]
            u, v = [pb[k] - pa[k] for k in range(3)], [pc[k] - pa[k] for k in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            for p in (pa, pb, pc):
                s = acc.setdefault(key(p), [0.0, 0.0, 0.0])
                for k in range(3):
                    s[k] += n[k]
        out, lone = [], 0
        for i, p in enumerate(pos):
            n = acc.get(key(p), [0.0, 0.0, 0.0])
            d = math.sqrt(sum(c * c for c in n))
            if d > 1e-12:
                out.append([c / d for c in n])
            else:                                       # a point no triangle uses: straight out from its limb
                lone += 1
                out.append(flat([p[k] - mids[part[i]][k] for k in range(3)]))
        return out, 'from the triangles' + (' (%d points in no triangle: straight out from the limb)' % lone if lone else '')
    return [flat([p[k] - mids[part[i]][k] for k in range(3)]) for i, p in enumerate(pos)], 'straight out from each limb (no triangles were read)'


def facing_out(pos, nrm, part):
    # Triangle order differs between engines' meshes: if the directions point into the body, turn them.
    groups = {}
    for i, p in enumerate(pos):
        groups.setdefault(part[i], []).append(p)
    mids = {g: centre(pts) for g, pts in groups.items()}
    out = sum(1 for i, p in enumerate(pos) if sum((p[k] - mids[part[i]][k]) * nrm[i][k] for k in range(2)) > 0)
    return nrm if out * 2 >= len(pos) else [[-c for c in n] for n in nrm]


# ---------- the engine ----------
def engine():
    need = ('GeometryScript_AssetUtils', 'GeometryScript_BoneWeights', 'GeometryScript_MeshQueries', 'GeometryScript_MeshEdits',
            'GeometryScript_List', 'GeometryScript_NewAssetUtils', 'DynamicMesh')
    missing = [n for n in need if not hasattr(unreal, n)]
    if missing:
        rep['warnings'].append('Geometry Script is not loaded (%s missing). It ships with the engine: Edit > Plugins > "Geometry Script", tick, restart the editor, run again. Nothing was made'
                               % ', '.join(missing))
    return not missing


def body_of(fig):
    try:
        for c in fig.get_components_by_class(unreal.SkeletalMeshComponent):
            if str(c.get_name()) == 'Body':
                return c
    except Exception:
        pass
    return None


def head_of(fig):
    try:
        for c in fig.get_components_by_class(unreal.SkeletalMeshComponent):
            if str(c.get_name()) == 'Face':
                return c
    except Exception:
        pass
    return None


def read_skin(name, fig):
    # The points of the head's mesh (which holds the neck, the collarbones and the upper chest), or [].
    face = head_of(fig)
    mesh = face.get_editor_property('skeletal_mesh_asset') if face is not None else None
    if mesh is None:
        return []
    AU, MQ, LI = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_List
    dm = unreal.DynamicMesh()
    ok, _ = call(name + ' read the head mesh', lambda: AU.copy_mesh_from_skeletal_mesh(mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD()))
    if not ok:
        return []
    ok, got = call(name + ' head points', lambda: MQ.get_all_vertex_positions(dm, False))
    if not ok:
        return []
    return [[v.x, v.y, v.z] for v in LI.convert_vector_list_to_array(out_of(got))]


def out_of(got):
    # A Geometry Script call hands back the mesh it was given, flags, and the thing asked for, in an order
    # that differs from call to call: the thing asked for is whatever is neither the mesh nor a flag.
    if not isinstance(got, tuple):
        return got
    rest = [g for g in got if not isinstance(g, (bool, unreal.DynamicMesh))]
    return rest[0] if rest else None


def read_body(name, mesh):
    # (positions, triangles, part of each point) of the body's finest level of detail, or None.
    AU, BW, MQ, LI = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_BoneWeights, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_List
    dm = unreal.DynamicMesh()
    ok, _ = call(name + ' read the body mesh', lambda: AU.copy_mesh_from_skeletal_mesh(mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD()))
    if not ok:
        return None
    ok, got = call(name + ' points', lambda: MQ.get_all_vertex_positions(dm, False))
    if not ok:
        return None
    pos = [[v.x, v.y, v.z] for v in LI.convert_vector_list_to_array(out_of(got))]
    tris = []
    ok, got = call(name + ' triangles', lambda: MQ.get_all_triangle_indices(dm, False))
    if ok:
        ok, arr = call(name + ' triangle list', lambda: LI.convert_triangle_list_to_array(out_of(got)))
        tris = [(int(t.x), int(t.y), int(t.z)) for t in (arr or []) if max(t.x, t.y, t.z) < len(pos) and min(t.x, t.y, t.z) >= 0]
    ok, got = call(name + ' bones', lambda: BW.get_all_bones_info(dm))
    info = out_of(got) if ok else []
    names, bones = {}, {}
    for b in (info or []):
        try:
            names[int(b.get_editor_property('index'))] = str(b.get_editor_property('name'))
        except Exception:
            continue
        try:
            t = b.get_editor_property('world_transform').translation
            bones[str(b.get_editor_property('name'))] = [t.x, t.y, t.z]
        except Exception:
            pass
    part, unknown = [], 0
    for i in range(len(pos)):
        try:
            w = out_of(BW.get_largest_vertex_bone_weight(dm, i))
            part.append(part_of(names[int(w.get_editor_property('bone_index'))]))
        except Exception:
            part.append(('torso', ''))
            unknown += 1
    rep['body'][name] = {'points': len(pos), 'triangles': len(tris), 'bones': len(names), 'points_without_a_bone': unknown,
                         'bones_seen': sorted(names.values())[:400],
                         'parts': {p: sum(1 for x in part if x[0] == p) for p in sorted(set(x[0] for x in part))}}
    if not names or unknown > len(pos) // 2:
        rep['warnings'].append('%s: the body mesh came without usable skin weights (%d bones, %d of %d points without one). No clothes were made'
                               % (name, len(names), unknown, len(pos)))
        return None
    rep['body'][name]['neck_bone_at'] = [round(c, 1) for c in bones['neck_01']] if 'neck_01' in bones else 'not read'
    return pos, tris, part, bones


def write_piece(name, piece, mesh, keep, new, extra=([], [])):
    # A fresh copy of the body is moved and cut, so it keeps the body's skin weights, then saved as its own mesh.
    AU, MQ, ME, LI = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_MeshEdits, unreal.GeometryScript_List
    path = '%s/%s/SKM_%s_%s' % (CLOTHES_PATH, name, name, piece['name'])
    dm = unreal.DynamicMesh()
    AU.copy_mesh_from_skeletal_mesh(mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    ME.set_all_mesh_vertex_positions(dm, LI.convert_array_to_vector_list([unreal.Vector(p[0], p[1], p[2]) for p in new]))
    pts, tri = extra
    if pts:
        # the shoulders and collar: new points, each moving with the body point it grew from. If the engine
        # refuses, the piece is still made, open at the neck as before, and the report says so.
        def grow():
            BW = unreal.GeometryScript_BoneWeights
            ids = list(LI.convert_index_list_to_array(out_of(ME.add_vertices_to_mesh(dm, LI.convert_array_to_vector_list([unreal.Vector(p[0][0], p[0][1], p[0][2]) for p in pts])))))
            num = lambda x: ids[x[1]] if isinstance(x, tuple) else x
            ME.add_triangles_to_mesh(dm, LI.convert_array_to_triangle_list([unreal.IntVector(num(a), num(b), num(c)) for a, b, c in tri]))
            weights = {}
            for k, (place, src) in enumerate(pts):
                if src not in weights:
                    weights[src] = out_of(BW.get_vertex_bone_weights(dm, src))
                BW.set_vertex_bone_weights(dm, ids[k], weights[src])
            return len(ids)
        ok, got = call('%s %s shoulders and collar' % (name, piece['name']), grow)
        if not ok:
            rep['warnings'].append('%s %s: the shoulders and collar could not be added (see the line before); the piece is open at the neck' % (name, piece['name']))
    gone = [i for i, k in enumerate(keep) if not k]
    try:
        idx = LI.convert_array_to_index_list(gone, unreal.GeometryScriptIndexType.VERTEX)
    except Exception:
        idx = LI.convert_array_to_index_list(gone)
    ME.delete_vertices_from_mesh(dm, idx)
    if hasattr(unreal, 'GeometryScript_Normals'):
        NO = unreal.GeometryScript_Normals
        # Added triangles carry no normals of their own (the fourth cut's shoulders came out pale and flat):
        # give every point of the piece one normal, then work them out.
        if pts and hasattr(NO, 'set_per_vertex_normals'):
            call('%s %s one normal per point' % (name, piece['name']), lambda: NO.set_per_vertex_normals(dm))
        call('%s %s normals' % (name, piece['name']), lambda: NO.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions()))
    # The piece is a COPY OF THE BODY'S OWN MESH ASSET with its geometry replaced, so it has the body's own
    # bones at this person's own proportions. (The first cut made a new mesh on the shared skeleton: its bones
    # were an average person's, and on Nico the jacket stood 10 to 15 cm off him and the trousers tore.)
    how = 'a copy of the body mesh'
    old = unreal.load_asset(path) if eal.does_asset_exist(path) else None
    if old is not None and str(eal.get_metadata_tag(old, 'NocturneCut') or '') != 'copy':
        eal.delete_asset(path)                       # one of the first cut's: made the wrong way
        old = None
    if old is None:
        try:
            eal.duplicate_asset(mesh.get_path_name().split('.')[0], path)
        except Exception as e:
            rep['warnings'].append('%s %s: the body mesh could not be copied (%s)' % (name, piece['name'], str(e)[:80]))
        old = unreal.load_asset(path) if eal.does_asset_exist(path) else None
        if old is not None:
            eal.set_metadata_tag(old, 'NocturneCut', 'copy')
    if old is not None:
        # every level of detail is the garment: none may fall back to the body it was copied from
        try:
            lods = max(1, int(unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(old)))
        except Exception:
            lods = 1
        for i in range(lods):
            lod = unreal.GeometryScriptMeshWriteLOD()
            if i:
                lod.set_editor_property('lod_index', i)
            AU.copy_mesh_to_skeletal_mesh(dm, old, unreal.GeometryScriptCopyMeshToAssetOptions(), lod)
        how += ', %d level%s of detail' % (lods, '' if lods == 1 else 's')
    else:
        # Second best: a new mesh, told to take its bones' proportions from the mesh and not from the skeleton.
        opts = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions()
        ok, _ = call('%s %s bone proportions' % (name, piece['name']), lambda: opts.set_editor_property('use_mesh_bone_proportions', True))
        unreal.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(dm, mesh.get_editor_property('skeleton'), path, opts)
        how = 'a new mesh on the skeleton%s' % ('' if ok else ' WITH THE SKELETON\'S OWN PROPORTIONS: it will stand off the body')
    if not eal.does_asset_exist(path):
        raise Exception('the engine made no asset at %s' % path)
    rep['how'][name + ' ' + piece['name']] = how
    eal.save_asset(path, False)
    return path


def trim_body(name, mesh, pos, part, m, trim):
    # A figure the Creator made stout carries its weight in front, chest over stomach, and clothes cut from it
    # carry the same line (Enzo read as a woman in a jumper, 2026-12-21). Everything of the trunk is under
    # cloth, so the trunk itself is taken in: the stomach most, the chest a little, nothing at the hips or the
    # neck, and never the back. `pos` is changed in place, and the body's own mesh is written with it, so the
    # body and the clothes cut from it agree.
    fwd, left, mid = m['fwd'], m['left'], m['mid']
    hip, sh, waist = m['hip'], m['shoulder'], m['waist']
    marks = [(hip - 6.0, 0.0), (hip + 4.0, 0.7), (waist, 1.0), (sh - 16.0, 0.45), (sh - 6.0, 0.0)]

    def share(z):
        if z <= marks[0][0] or z >= marks[-1][0]:
            return 0.0
        for (z0, w0), (z1, w1) in zip(marks, marks[1:]):
            if z <= z1:
                return w0 + (w1 - w0) * (z - z0) / ((z1 - z0) or 1.0)
        return 0.0
    most_before = max([(p[0] - mid[0]) * fwd[0] + (p[1] - mid[1]) * fwd[1] for i, p in enumerate(pos) if part[i][0] in ('torso', 'pelvis')] or [0.0])
    # `line`: the front the trunk is given, as (cm below the shoulder, cm forward of the trunk's middle), read
    # down to the hips: a man's front, sloping gently out from the collar to the chest and falling straight
    # from there. At each height everything in front is drawn in by the share that brings the foremost point
    # onto the line; a height already behind the line is left alone.
    line = [(sh - a, b) for a, b in trim.get('line', [])]
    f_of = lambda q: (q[0] - mid[0]) * fwd[0] + (q[1] - mid[1]) * fwd[1]
    by, STEP = {}, 2.0
    if line:
        top, low = line[0][0], hip - 8.0
        line = line + [(hip, line[-1][1])]

        def cap(z):
            for (z0, c0), (z1, c1) in zip(line, line[1:]):
                if z >= z1:
                    return c0 + (c1 - c0) * (z0 - z) / ((z0 - z1) or 1.0)
            return line[-1][1]
        for i, q in enumerate(pos):
            if part[i][0] in ('torso', 'pelvis') and low <= q[2] <= top:
                k = int(q[2] // STEP)
                by[k] = max(by.get(k, 0.0), f_of(q))

        def keep_share(z):
            if z > top or z < low:
                return 1.0
            x = z / STEP - 0.5
            k0 = int(math.floor(x))
            a0, a1 = by.get(k0, by.get(k0 + 1)), by.get(k0 + 1, by.get(k0))
            if not a0 or not a1:
                return 1.0
            fore = a0 + (a1 - a0) * (x - k0)
            k = min(1.0, cap(z) / fore) if fore > 0.0 else 1.0
            edge = min(1.0, (top - z) / 4.0, (z - low) / 8.0)      # eased in at the collar and below the hips
            return 1.0 - (1.0 - k) * max(0.0, edge)
    n = 0
    for i, p in enumerate(pos):
        if part[i][0] not in ('torso', 'pelvis', 'thigh'):
            continue
        w = share(p[2])
        if w <= 0.0 and not line:
            continue
        f = (p[0] - mid[0]) * fwd[0] + (p[1] - mid[1]) * fwd[1]
        l = (p[0] - mid[0]) * left[0] + (p[1] - mid[1]) * left[1]
        df = -f * trim.get('front', 0.0) * w if f > 0.0 else 0.0
        if line and f > 0.0:
            df = -f * (1.0 - keep_share(p[2]))
        dl = -l * trim.get('side', 0.0) * w
        p[0] += fwd[0] * df + left[0] * dl
        p[1] += fwd[1] * df + left[1] * dl
        n += 1
    most_after = max([(p[0] - mid[0]) * fwd[0] + (p[1] - mid[1]) * fwd[1] for i, p in enumerate(pos) if part[i][0] in ('torso', 'pelvis')] or [0.0])
    out = {'points': n, 'foremost_cm_before': round(most_before, 1), 'foremost_cm_after': round(most_after, 1), 'written': False}

    def write():
        AU, ME, LI = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshEdits, unreal.GeometryScript_List
        dm = unreal.DynamicMesh()
        AU.copy_mesh_from_skeletal_mesh(mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
        ME.set_all_mesh_vertex_positions(dm, LI.convert_array_to_vector_list([unreal.Vector(q[0], q[1], q[2]) for q in pos]))
        if hasattr(unreal, 'GeometryScript_Normals'):
            unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
        try:
            lods = max(1, int(unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(mesh)))
        except Exception:
            lods = 1
        for k in range(lods):
            lod = unreal.GeometryScriptMeshWriteLOD()
            if k:
                lod.set_editor_property('lod_index', k)
            AU.copy_mesh_to_skeletal_mesh(dm, mesh, unreal.GeometryScriptCopyMeshToAssetOptions(), lod)
        eal.save_asset(mesh.get_path_name().split('.')[0], False)
        return lods
    ok, lods = call(name + ' write the trimmed body', write)
    out['written'] = bool(ok)
    out['levels_of_detail'] = lods
    return out


def cloth(key):
    # One plain material per cloth: a colour and a roughness, seen from both sides (a shell has an inside).
    colour, rough = CLOTHS[key][:2]
    path = '%s/Materials/M_Cloth_%s' % (CLOTHES_PATH, key)
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    mel = unreal.MaterialEditingLibrary
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Cloth_' + key, CLOTHES_PATH + '/Materials', unreal.Material, unreal.MaterialFactoryNew())
    h = colour.lstrip('#')
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property('constant', unreal.LinearColor(lin(int(h[0:2], 16) / 255.0), lin(int(h[2:4], 16) / 255.0), lin(int(h[4:6], 16) / 255.0), 1.0))
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 200)
    r.set_editor_property('r', rough)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    if len(CLOTHS[key]) > 2:
        # A third number is a faint glow of the cloth's own colour: the lamps are orange and have almost no
        # blue in them, so a blue cloth lit only by them is black whatever its colour is.
        g = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 400)
        k = CLOTHS[key][2]
        g.set_editor_property('constant', unreal.LinearColor(lin(int(h[0:2], 16) / 255.0) * k, lin(int(h[2:4], 16) / 255.0) * k, lin(int(h[4:6], 16) / 255.0) * k, 1.0))
        mel.connect_material_property(g, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    for prop, val in (('two_sided', True), ('used_with_skeletal_mesh', True)):
        call('cloth %s %s' % (key, prop), lambda: mat.set_editor_property(prop, val))
    mel.recompile_material(mat)
    eal.save_asset(path, False)
    return mat


def painted(name, key, line):
    # A jacket's cloth with its lapel painted in: a satin band along the edge of the V, a point at the button
    # and widening to the shoulder, drawn by where each point of the jacket was cut (its place before the
    # body moves it), so its edge is a clean line whatever the mesh is. Three times a lapel made of cloth
    # read as ragged braces. One material per person and per set of numbers; None if the engine refuses.
    colour, rough = CLOTHS[key][:2]
    tag = '%s_%s_L%04d' % (key, name, zlib.crc32(json.dumps(line, sort_keys=True).encode('utf-8')) % 10000)
    path = '%s/Materials/M_Cloth_%s' % (CLOTHES_PATH, tag)
    if eal.does_asset_exist(path):
        return path
    mel = unreal.MaterialEditingLibrary
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Cloth_' + tag, CLOTHES_PATH + '/Materials', unreal.Material, unreal.MaterialFactoryNew())
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    rgb = lambda h: unreal.LinearColor(lin(int(h[1:3], 16) / 255.0), lin(int(h[3:5], 16) / 255.0), lin(int(h[5:7], 16) / 255.0), 1.0)
    spot = [0]

    def node(cls, **props):
        spot[0] += 1
        e = mel.create_material_expression(mat, getattr(unreal, 'MaterialExpression' + cls), -1400 + 160 * (spot[0] % 8), 140 * (spot[0] // 8))
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def wire(a, b, pin):
        if not mel.connect_material_expressions(a, '', b, pin):
            raise Exception('could not join %s to %s.%s' % (type(a).__name__, type(b).__name__, pin))
        return b

    def two(cls, a, b=None, **props):
        e = node(cls, **props)
        wire(a, e, 'A')
        if b is not None:
            wire(b, e, 'B')
        return e
    one = lambda cls, a: wire(a, node(cls), '')
    # where this point of the jacket was cut, carried from the corners of each triangle to every pixel
    place = wire(node('PreSkinnedPosition'), node('VertexInterpolator'), '')
    side = one('Abs', two('Subtract', two('DotProduct', place, node('Constant3Vector', constant=unreal.LinearColor(line['left'][0], line['left'][1], 0.0, 1.0))),
                          const_b=line['mid_left']))
    ahead = two('Subtract', two('DotProduct', place, node('Constant3Vector', constant=unreal.LinearColor(line['fwd'][0], line['fwd'][1], 0.0, 1.0))),
                const_b=line['mid_fwd'])
    up = two('Subtract', wire(place, node('ComponentMask', r=False, g=False, b=True, a=False), ''), const_b=line['button'])
    span = max(1.0, line['top'] - line['button'])
    # the band's outer edge: the V's own edge plus a width that grows from nothing at the button
    outer = two('Multiply', up, const_b=line['slope'] + line['width'] / span)
    if line.get('edge') is not None:
        outer = two('Add', outer, const_b=line['edge'])
    mask = one('Saturate', two('Multiply', two('Subtract', outer, side), const_b=4.0))
    for gate in (one('Saturate', two('Multiply', up, const_b=2.0)),
                 one('Saturate', two('Multiply', two('Subtract', node('Constant', r=span), up), const_b=2.0)),
                 one('Saturate', ahead)):
        mask = two('Multiply', mask, gate)
    for a, b, prop in ((node('Constant3Vector', constant=rgb(colour)), node('Constant3Vector', constant=rgb(line['colour'])), unreal.MaterialProperty.MP_BASE_COLOR),
                       (node('Constant', r=rough), node('Constant', r=line['rough']), unreal.MaterialProperty.MP_ROUGHNESS)):
        mix = two('LinearInterpolate', a, b)
        wire(mask, mix, 'Alpha')
        if not mel.connect_material_property(mix, '', prop):
            raise Exception('could not join the mix to the material')
    if line.get('edge') is not None:
        # the V itself: nothing of the jacket is drawn inside a straight line from the button to the shoulder
        inside = two('Subtract', two('Add', two('Multiply', two('Min', up, const_b=span), const_b=line['slope']), const_b=line['edge']), side)
        gone = one('Saturate', two('Multiply', inside, const_b=60.0))
        for gate in (one('Saturate', two('Multiply', up, const_b=60.0)), one('Saturate', two('Multiply', ahead, const_b=60.0))):
            gone = two('Multiply', gone, gate)
        call('cloth %s masked' % tag, lambda: mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED))
        if not mel.connect_material_property(one('OneMinus', gone), '', unreal.MaterialProperty.MP_OPACITY_MASK):
            raise Exception('could not join the V to the material')
    for prop, val in (('two_sided', True), ('used_with_skeletal_mesh', True)):
        call('cloth %s %s' % (tag, prop), lambda: mat.set_editor_property(prop, val))
    mel.recompile_material(mat)
    eal.save_asset(path, False)
    return path


def pieces_in_level(name):
    return [a for a in eas.get_all_level_actors()
            if str(a.get_folder_path()).startswith(CLOTH_FOLDER) and a.get_actor_label().startswith(name + '_Clothes_')]


def creators_garment(name, fig, show):
    # The Creator's T-shirt and shorts are parts of the figure. They are hidden, not removed.
    seen, done = [], []
    try:
        comps = list(fig.get_components_by_class(unreal.MeshComponent))
    except Exception:
        comps = []
    for c in comps:
        n = str(c.get_name())
        seen.append('%s (%s)' % (n, type(c).__name__))
        words = low(n) + ' ' + low(type(c).__name__)
        try:
            words += ' ' + low(c.get_editor_property('skeletal_mesh_asset').get_path_name())
        except Exception:
            pass
        if n in ('Body', 'Face') or any(w in words for w in KEEP_WORDS) or not (n in GARMENT_NAMES or any(w in words for w in GARMENT_WORDS)):
            continue
        c.set_visibility(show, False)
        c.set_hidden_in_game(not show, False)
        done.append(n)
    rep['components'][name] = seen
    if show:
        if UNDO:
            rep['undone'].append('%s: shown again %s' % (name, done))
    else:
        rep['hidden'][name] = done
    if not show and not done:
        # Expected for a person built bare. Otherwise the T-shirt would show through: the parts are listed.
        rep['hidden'][name] = 'nothing: the figure has no garment part (see components if a T-shirt shows; GARMENT_WORDS, GARMENT_NAMES)'


def wear(name, fig, body, piece, path):
    mesh = unreal.load_asset(path)
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, fig.get_actor_location(), fig.get_actor_rotation())
    a.set_actor_label('%s_Clothes_%s' % (name, piece['name']))
    a.set_folder_path(CLOTH_FOLDER)
    a.tags = [unreal.Name(name), unreal.Name('Clothes')]
    comp = a.skeletal_mesh_component
    comp.set_editor_property('skeletal_mesh_asset', mesh)
    snap, keep = unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_WORLD
    a.attach_to_component(body, unreal.Name(''), snap, snap, keep, False)
    a.set_actor_enable_collision(False)
    mat, lapel = cloth(piece['cloth']), str(eal.get_metadata_tag(mesh, 'NocturnePaint') or '')
    if piece.get('paint') and lapel and eal.does_asset_exist(lapel):
        mat = unreal.load_asset(lapel)
    try:
        slots = max(1, int(comp.get_num_materials()))
    except Exception:
        slots = 1
    for i in range(slots):
        comp.set_material(i, mat)
    how = ['%d material slot%s' % (slots, '' if slots == 1 else 's')]
    if piece.get('paint'):
        how.append('lapel painted in' if lapel and eal.does_asset_exist(lapel) else 'plain cloth, no lapel painted')
    call('%s %s finest detail' % (name, piece['name']), lambda: comp.set_forced_lod(1))
    # The piece must be the size of the body it sits on. A piece far bigger was bound to the wrong bones.
    try:
        mine, bodys = mesh.get_bounds().box_extent, body.get_editor_property('skeletal_mesh_asset').get_bounds().box_extent
        over = max(mine.x - bodys.x, mine.y - bodys.y, mine.z - bodys.z)
        if over > 10.0:
            rep['warnings'].append('%s %s is %d cm larger than the body it was cut from: it is not sitting on the skin' % (name, piece['name'], round(over)))
    except Exception:
        pass
    # Two ways to move with the body, both asked for: following the Body's pose outright, and playing the
    # Body's own idle from the same moment. If the first does not outlive a saved level the second still holds.
    if call('%s %s follow the body' % (name, piece['name']), lambda: comp.set_leader_pose_component(body))[0]:
        how.append('follows the Body')
    try:
        data = body.get_editor_property('animation_data')
        if data is not None:
            comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            comp.set_editor_property('animation_data', data)
            how.append('plays the Body\'s idle')
    except Exception:
        pass
    call('%s %s always animate' % (name, piece['name']),
         lambda: comp.set_editor_property('visibility_based_anim_tick_option', unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES))
    return how


def dress(name):
    fig = next((a for a in eas.get_all_level_actors() if a.get_actor_label() == 'MH_' + name), None)
    if fig is None:
        rep['warnings'].append('%s: no figure MH_%s in the level. Run place_characters.py first' % (name, name))
        return
    if not dress_figure(name, fig) and not UNDO:
        # Never half dressed: the pieces of an earlier run are gone, so the Creator's garment shows again.
        for a in pieces_in_level(name):
            eas.destroy_actor(a)
        creators_garment(name, fig, True)
        rep['warnings'].append('%s: left in the Creator\'s own garment' % name)


def dress_figure(name, fig):
    # True when the person stands fully dressed (or, with UNDO, undressed as asked).
    for a in pieces_in_level(name):
        eas.destroy_actor(a)
    if UNDO:
        creators_garment(name, fig, True)
        return True
    body = body_of(fig)
    mesh = body.get_editor_property('skeletal_mesh_asset') if body is not None else None
    if mesh is None:
        rep['warnings'].append('%s: the figure has no Body mesh; nothing was made' % name)
        return False
    paths = {p['name']: '%s/%s/SKM_%s_%s' % (CLOTHES_PATH, name, name, p['name']) for p in OUTFIT[name]}
    todo = [p for p in OUTFIT[name] if REMAKE or not eal.does_asset_exist(paths[p['name']])]
    made = rep['made'].setdefault(name, {})
    if todo:
        trim = globals().get('BODY_TRIM', {}).get(name)
        before = None
        if trim:
            # The figure as the Creator made it is kept beside the body mesh, and is what is read: a second
            # run trims the same figure again and not the trimmed one.
            keep_at = mesh.get_path_name().split('.')[0] + '_Before'
            if not eal.does_asset_exist(keep_at):
                call(name + ' keep the body as it was', lambda: eal.duplicate_asset(mesh.get_path_name().split('.')[0], keep_at))
                call(name + ' save the kept body', lambda: eal.save_asset(keep_at, False))
            before = unreal.load_asset(keep_at) if eal.does_asset_exist(keep_at) else None
            if before is None:
                rep['warnings'].append('%s: the body could not be kept aside, so it was not trimmed' % name)
                trim = None
        got = read_body(name, before if trim else mesh)
        if got is None:
            return False
        pos, tris, part, bones = got
        m, why = measure(pos, part)
        if m is None:
            rep['warnings'].append('%s: %s. No clothes were made' % (name, why))
            return False
        if trim:
            rep['body'][name]['trim'] = trim_body(name, mesh, pos, part, m, trim)
            m, why = measure(pos, part)
        moved = tidy(pos, part, m)
        if moved:
            m, why = measure(pos, part)
        rep['body'][name]['points_taken_for_trunk'] = moved
        nrm, how = normals(pos, tris, part)
        nrm = facing_out(pos, nrm, part)
        rep['body'][name].update({'directions': how, 'cm': {k: round(m[k] - m['floor'], 1) for k in ('ankle', 'knee', 'hip', 'waist', 'shoulder', 'top')}})
        cuts = [(piece,) + cut(piece, pos, nrm, part, m) for piece in OUTFIT[name]]
        edges = neck_loop(pos, tris, part, m)
        rep['body'][name]['neck_opening_edges'] = len(edges)
        hold = set(i for e in edges for i in e)
        cuts = [(piece, keep, relax(piece, pos, new, keep, nrm, tris, hold)) for piece, keep, new in cuts]
        skin = skin_near(read_skin(name, fig), m) if edges else None
        rep['body'][name]['head_points_near_the_neck'] = sum(len(v) for v in skin.values()) if skin else 0
        if skin:
            rep['body'][name]['head_lowest_cm'] = round(min(p[2] for v in skin.values() for p in v) - m['floor'], 1)
        if edges and not skin:
            rep['warnings'].append('%s: the head mesh was not read, so the shoulders and collar are laid by rule and not over the skin: '
                                   'skin may show at the throat' % name)
        if not edges and any(p.get('collar') for p in OUTFIT[name]):
            rep['warnings'].append('%s: the opening of the body at the neck was not found (%d triangles read), so no top is closed over the shoulders: '
                                   'the collarbones will show' % (name, len(tris)))
        bare, inside = showing(cuts, pos, nrm, part, m)
        rep['check'][name] = {'body_points_left_bare': bare, 'cloth_points_inside_the_body': inside}
        if sum(bare.values()) > len(pos) // 200 or sum(inside.values()) > len(pos) // 100:
            rep['warnings'].append('%s: the cut leaves skin showing before any pose is applied (see check.%s): bare points %s, cloth inside the body %s'
                                   % (name, name, bare, inside))
        for piece, keep, new in [c for c in cuts if c[0] in todo]:
            if sum(keep) < 12:
                rep['warnings'].append('%s %s: the outline kept only %d points of the body; not made' % (name, piece['name'], sum(keep)))
                continue
            extra = yoke(piece, pos, new, keep, edges, m, bones, skin)
            ok, path = call('%s %s' % (name, piece['name']), lambda: write_piece(name, piece, mesh, keep, new, extra))
            if ok:
                made[piece['name']] = {'mesh': path, 'points': sum(keep), 'shoulder_and_collar_points': len(extra[0])}
                line = lapel_line(piece, new, keep, part, m)
                if line:
                    made[piece['name']]['lapel'] = line
                    ok, paint = call('%s %s painted lapel' % (name, piece['name']), lambda: painted(name, piece['cloth'], line))
                    if ok and paint:
                        eal.set_metadata_tag(unreal.load_asset(path), 'NocturnePaint', paint)
                        eal.save_asset(path, False)
                    else:
                        rep['warnings'].append('%s %s: the lapel could not be painted into the cloth (see the line before); the jacket is plain' % (name, piece['name']))
                elif piece.get('paint'):
                    rep['warnings'].append('%s %s: no V was found on the jacket to paint a lapel beside; the jacket is plain' % (name, piece['name']))
    worn = rep['worn'].setdefault(name, {})
    for piece in OUTFIT[name]:
        if not eal.does_asset_exist(paths[piece['name']]):
            continue
        ok, how = call('%s wear %s' % (name, piece['name']), lambda: wear(name, fig, body, piece, paths[piece['name']]))
        if ok:
            worn[piece['name']] = how
    if len(worn) != len(OUTFIT[name]):
        rep['warnings'].append('%s: not every piece could be made and worn (%s of %d)' % (name, sorted(worn), len(OUTFIT[name])))
        return False
    creators_garment(name, fig, False)
    return True


try:
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    if world != 'Lvl_Parlor':
        rep['warnings'].append('the open level is %s, not Lvl_Parlor: open the parlor and run again. Nothing was done' % world)
    elif UNDO or engine():
        for name in ([ONLY] if ONLY else list(BUILD_PEOPLE)):
            if name not in OUTFIT:
                rep['warnings'].append('%r has no outfit. The people are %s' % (name, sorted(OUTFIT)))
                continue
            try:
                dress(name)
            except Exception as e:
                rep['warnings'].append('%s: stopped at an error nothing expected: %s' % (name, str(e)[:160]))
        if SAVE:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
            rep['saved'] = True
finally:
    for k in ('UNDO', 'ONLY', 'REMAKE'):
        globals().pop(k, None)

json.dumps(rep)
