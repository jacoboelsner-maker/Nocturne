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
import math

UNDO = globals().get('UNDO', False)
SAVE = globals().get('SAVE', True)
ONLY = globals().get('ONLY', None)
REMAKE = globals().get('REMAKE', True)          # False: keep mesh assets that exist and only dress the figures

eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rep = {'made': {}, 'worn': {}, 'hidden': {}, 'components': {}, 'body': {}, 'check': {}, 'how': {}, 'warnings': [], 'undone': [], 'saved': False}
TRIM = 1.5      # cm of body kept past a hem or cuff and drawn back to it, so the edge is a clean line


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
    m['neck'] = pct(z(of('neck')), 0.1) if of('neck') else max(z(of('torso')))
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


def cut(piece, pos, nrm, part, m):
    # For one piece: which points of the body it keeps, and where each kept point goes. Returns (keep, new).
    kind, off = piece['kind'], piece['off']
    keep, new = [False] * len(pos), [list(p) for p in pos]
    for i, p in enumerate(pos):
        name, side = part[i]
        z, n = p[2], nrm[i]
        level = level_of(n)
        lat = sum((p[k] - m['mid'][k]) * m['left'][k] for k in range(3))
        front = sum((p[k] - m['mid'][k]) * m['fwd'][k] for k in range(3))
        push, extra, clamp_z, back = list(n), [0.0, 0.0, 0.0], None, [0.0, 0.0, 0.0]
        # facing the other leg: true on the inside of a thigh or a shin
        inward = sum(level[k] * m['left'][k] for k in range(3)) * (1.0 if lat >= 0 else -1.0) < 0
        if kind == 'top':
            hem = m['hip'] + piece['hem']
            if name in ('torso', 'pelvis', 'thigh'):
                keep[i] = z >= hem - TRIM
                clamp_z = hem
            elif name in ('upperarm', 'forearm'):
                if side not in m['arm']:
                    continue
                share, length = arm_share(p, side, m), arm_length(side, m)
                keep[i] = share <= piece['sleeve'] + TRIM / length
                if keep[i] and share > piece['sleeve']:
                    # past the cuff: drawn back along the arm to the cuff line, so the cuff is a clean ring
                    axis = m['arm'][side][1]
                    back = [-axis[k] * (share - piece['sleeve']) * length for k in range(3)]
            elif name == 'neck':
                keep[i] = 'collar' in piece and z <= m['neck'] + piece['collar']
            if keep[i] and piece.get('open'):
                # The jacket's front stands open in a V from the button to the collar, and the shirt shows.
                button, top = m['hip'] + piece['open']['button'], m['neck']
                if front > 0 and z > button and abs(lat) < piece['open']['width'] * ramp((z - button) / ((top - button) or 1.0)):
                    keep[i] = False
            if keep[i] and name in ('torso', 'pelvis', 'thigh') and piece.get('flare'):
                # a skirted hem stands away from the hip
                f = piece['flare'] * ramp((m['waist'] - z) / ((m['waist'] - hem) or 1.0))
                extra = [level[k] * f for k in range(3)]
            if keep[i] and name == 'thigh' and inward:
                # A skirt of a jacket hangs between the legs as one cloth: the inside of each thigh is barely
                # pushed, or the two sides would pass through each other.
                push, extra = [c * 0.3 for c in n], [0.0, 0.0, 0.0]
        elif kind == 'legs':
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
            new[i] = [p[k] + push[k] * off + extra[k] + back[k] for k in range(3)]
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
            out = sum((new[i][j] - pos[i][j]) * nrm[i][j] for j in range(3))
            moved = math.sqrt(sum((new[i][j] - pos[i][j]) ** 2 for j in range(3)))
            sole = piece['kind'] == 'feet' and pos[i][2] < m['floor'] + 0.8
            if out < 0.05 and not sole and moved < 3.0 * piece['off'] + 0.01:
                inside[piece['name']] = inside.get(piece['name'], 0) + 1
    for i, p in enumerate(pos):
        name = part[i][0]
        ought = name in ('torso', 'pelvis', 'thigh', 'foot', 'toe') or (name == 'shin' and p[2] > m['ankle'] + 4.0)
        if ought and not under[i]:
            bare[name] = bare.get(name, 0) + 1
    return bare, inside


def normals(pos, tris, part):
    # One direction out of the skin per point. Points that share a place share a direction, so a seam in the
    # body does not open when the cloth is pushed out. Without triangles: straight out from the limb's middle.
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
        out = []
        for p in pos:
            n = acc.get(key(p), [0.0, 0.0, 0.0])
            d = math.sqrt(sum(c * c for c in n))
            out.append([c / d for c in n] if d > 1e-12 else [0.0, 0.0, 0.0])
        return out, 'from the triangles'
    groups = {}
    for i, p in enumerate(pos):
        groups.setdefault(part[i], []).append(p)
    mids = {g: centre(pts) for g, pts in groups.items()}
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
        tris = [(t.x, t.y, t.z) for t in (arr or []) if max(t.x, t.y, t.z) < len(pos) and min(t.x, t.y, t.z) >= 0]
    ok, got = call(name + ' bones', lambda: BW.get_all_bones_info(dm))
    info = out_of(got) if ok else []
    names = {}
    for b in (info or []):
        try:
            names[int(b.get_editor_property('index'))] = str(b.get_editor_property('name'))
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
    return pos, tris, part


def write_piece(name, piece, mesh, keep, new):
    # A fresh copy of the body is moved and cut, so it keeps the body's skin weights, then saved as its own mesh.
    AU, MQ, ME, LI = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_MeshEdits, unreal.GeometryScript_List
    path = '%s/%s/SKM_%s_%s' % (CLOTHES_PATH, name, name, piece['name'])
    dm = unreal.DynamicMesh()
    AU.copy_mesh_from_skeletal_mesh(mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    ME.set_all_mesh_vertex_positions(dm, LI.convert_array_to_vector_list([unreal.Vector(p[0], p[1], p[2]) for p in new]))
    gone = [i for i, k in enumerate(keep) if not k]
    try:
        idx = LI.convert_array_to_index_list(gone, unreal.GeometryScriptIndexType.VERTEX)
    except Exception:
        idx = LI.convert_array_to_index_list(gone)
    ME.delete_vertices_from_mesh(dm, idx)
    if hasattr(unreal, 'GeometryScript_Normals'):
        call('%s %s normals' % (name, piece['name']), lambda: unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions()))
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


def cloth(key):
    # One plain material per cloth: a colour and a roughness, seen from both sides (a shell has an inside).
    colour, rough = CLOTHS[key]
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
    for prop, val in (('two_sided', True), ('used_with_skeletal_mesh', True)):
        call('cloth %s %s' % (key, prop), lambda: mat.set_editor_property(prop, val))
    mel.recompile_material(mat)
    eal.save_asset(path, False)
    return mat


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
    mat = cloth(piece['cloth'])
    try:
        slots = max(1, int(comp.get_num_materials()))
    except Exception:
        slots = 1
    for i in range(slots):
        comp.set_material(i, mat)
    how = ['%d material slot%s' % (slots, '' if slots == 1 else 's')]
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
        got = read_body(name, mesh)
        if got is None:
            return False
        pos, tris, part = got
        m, why = measure(pos, part)
        if m is None:
            rep['warnings'].append('%s: %s. No clothes were made' % (name, why))
            return False
        nrm, how = normals(pos, tris, part)
        nrm = facing_out(pos, nrm, part)
        rep['body'][name].update({'directions': how, 'cm': {k: round(m[k] - m['floor'], 1) for k in ('ankle', 'knee', 'hip', 'waist', 'shoulder', 'neck')}})
        cuts = [(piece,) + cut(piece, pos, nrm, part, m) for piece in OUTFIT[name]]
        bare, inside = showing(cuts, pos, nrm, part, m)
        rep['check'][name] = {'body_points_left_bare': bare, 'cloth_points_inside_the_body': inside}
        if sum(bare.values()) > len(pos) // 200 or sum(inside.values()) > len(pos) // 100:
            rep['warnings'].append('%s: the cut leaves skin showing before any pose is applied (see check.%s): bare points %s, cloth inside the body %s'
                                   % (name, name, bare, inside))
        for piece, keep, new in [c for c in cuts if c[0] in todo]:
            if sum(keep) < 12:
                rep['warnings'].append('%s %s: the outline kept only %d points of the body; not made' % (name, piece['name'], sum(keep)))
                continue
            ok, path = call('%s %s' % (name, piece['name']), lambda: write_piece(name, piece, mesh, keep, new))
            if ok:
                made[piece['name']] = {'mesh': path, 'points': sum(keep)}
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
