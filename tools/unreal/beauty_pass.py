# The art-direction pass (docs/BEAUTY.md, decision D50, task M6-P3): what read plain or unfinished in each room,
# dressed in Look A with what the project already has and with pictures and shapes the studio made itself.
#
#   Parlor       a patterned rug, majolica tiles in the floor border, a plaster cornice, curtains that hang in
#                folds, a brass fan screen in the summer hearth, three painted plates, two botanical prints over
#                the writing desk, a real picture in the west wall's frame, a palm in the corner, books on the
#                coffee table
#   Study        the cornice, and curtains at the French doors. Nothing else: the room is the case's
#   Terrace      bougainvillea over the ivy on the study's wall (Look A's third red, missing until now), the wall
#                lanterns given caps and brackets, terracotta oil jars with plants under each lantern, damp
#                marks on the paving, and stars
#   Lemon walk   fallen lemons and lavender in the bed. Nothing on the path, at the ashtray or by the bench
#
# It makes NO light, NO clue and nothing that can be examined, and nothing solid but one unseen block round each
# pair of terrace jars. It never moves or removes an actor of
# another script: it hides the six flat curtain boxes and the flat canvas once their replacements exist, and it
# changes the material on the rug and the floor border. A guard at the end removes any piece of its own that has
# come within KEEP_CLEAR of a piece of evidence, and says so.
#
# Run in the Nocturne editor's Python after every other room script and before tools/unreal/night/place_night.py:
#   villa_kit.py + beauty_shapes.py + beauty_values.py + beauty_pass.py     (docs/BEAUTY.md, section 5)
# Rerun it after any rerun of dress_parlor.py, build_grounds.py or build_study.py. Folder Beauty/. Idempotent.
# Pictures come from art/textures/T_Beauty_*.png (python -m tools.art.make_beauty_textures); a missing picture
# leaves that piece as it was and says so.
#
# NOT RUN IN THE EDITOR YET. Dry-run only, outside Unreal (tests/rooms/test_beauty.py).
import os

REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
TEX_SRC = globals().get('TEX_SRC') or os.path.join(REPO, 'art', 'textures')
OBJ_DIR = globals().get('OBJ_DIR') or os.path.join(REPO, 'art', 'meshes')
PROPS = '/Game/Nocturne/Props'
TEX = '/Game/Nocturne/Textures/Beauty'
B = 'Beauty/'
KEEP_CLEAR = 70.0                    # cm, from the middle of any actor tagged Evidence
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
found, skipped = {}, []

open_level()
clear('Beauty')
ACT = by_label()
# What an earlier run of this pass hid is shown again first, so a run that cannot make a replacement (a shape that
# does not import, a picture that is missing) never leaves a bare doorway or an empty frame behind it.
OLD_FLAT = ['Curtain_%d_%s' % (j, s_) for j in range(3) for s_ in 'WE'] + ['Painting_Canvas']
for l_ in OLD_FLAT:
    if l_ in ACT:
        setp(ACT[l_].static_mesh_component, visible=True, cast_shadow=l_ != 'Painting_Canvas')

ensure_mat('MI_Terracotta_Pot', '#A65B3C', 0.82)
ensure_mat('MI_Bougainvillea', '#C2375B', 0.55)              # STYLE.md's bougainvillea, one of the three reds
ensure_mat('MI_Beauty_Cloth_Green', '#2C4A3A', 0.7)
ensure_mat('MI_Beauty_Cloth_Tan', '#8A6A45', 0.7)
ensure_mat('MI_Beauty_Cloth_Navy', '#27335C', 0.7)
ensure_mat('MI_Paper_Ivory', '#E8DFC8', 0.85)


# ---------- pictures: textures, three small master materials, one instance per picture ----------
def texture(name):
    path = TEX + '/' + name
    src = os.path.join(TEX_SRC, name + '.png')
    if os.path.exists(src):
        t = unreal.AssetImportTask()
        t.filename = src; t.destination_path = TEX; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
    if not eal.does_asset_exist(path):
        skipped.append('%s.png not found in %s' % (name, TEX_SRC))
        return None
    return unreal.load_asset(path)


def master(name, kind):
    # kind: 'uv' (the mesh's own UVs), 'world' (laid on the floor by world position: Origin and Size in cm),
    # 'stars' (unlit, added to the sky), 'decal'
    path = M + name
    if eal.does_asset_exist(path) and name not in REMAKE:
        return unreal.load_asset(path)
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, M.rstrip('/'), unreal.Material, unreal.MaterialFactoryNew())

    def E(cls, x, y):
        return mel.create_material_expression(m, cls, x, y)

    def scalar(pname, default, y):
        e = E(unreal.MaterialExpressionScalarParameter, -700, y)
        setp(e, parameter_name=pname, default_value=default)
        return e

    def vector(pname, default, y):
        e = E(unreal.MaterialExpressionVectorParameter, -1300, y)
        setp(e, parameter_name=pname, default_value=unreal.LinearColor(*default))
        return e

    tex = E(unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
    setp(tex, parameter_name='Tex', texture=unreal.load_asset('/Engine/EngineResources/DefaultTexture'))
    if kind == 'world':
        wp = E(unreal.MaterialExpressionWorldPosition, -1500, -200)
        sub = E(unreal.MaterialExpressionSubtract, -1100, -200)
        div = E(unreal.MaterialExpressionDivide, -950, -200)
        mel.connect_material_expressions(wp, '', sub, 'A'); mel.connect_material_expressions(vector('Origin', (0, 0, 0, 1), -100), '', sub, 'B')
        mel.connect_material_expressions(sub, '', div, 'A'); mel.connect_material_expressions(vector('Size', (100, 100, 100, 1), 60), '', div, 'B')
        mask = E(unreal.MaterialExpressionComponentMask, -850, -200)
        setp(mask, r=True, g=True, b=False, a=False)
        mel.connect_material_expressions(div, '', mask, '')
        if not mel.connect_material_expressions(mask, '', tex, 'UVs'):
            warn.append('%s: the floor mapping did not connect; the picture will follow the mesh UVs' % name)
    if kind == 'stars':
        setp(m, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE)
        mul = E(unreal.MaterialExpressionMultiply, -400, 0)
        mel.connect_material_expressions(tex, 'RGB', mul, 'A'); mel.connect_material_expressions(scalar('Bright', 1.0, 200), '', mul, 'B')
        mel.connect_material_property(mul, '', MP.MP_EMISSIVE_COLOR)
    else:
        if kind == 'decal':
            setp(m, material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
            op = E(unreal.MaterialExpressionMultiply, -400, 300)
            mel.connect_material_expressions(tex, 'A', op, 'A'); mel.connect_material_expressions(scalar('Opacity', 0.5, 400), '', op, 'B')
            mel.connect_material_property(op, '', MP.MP_OPACITY)
        tint = E(unreal.MaterialExpressionVectorParameter, -700, -250)
        setp(tint, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1))
        mul = E(unreal.MaterialExpressionMultiply, -400, -100)
        mel.connect_material_expressions(tex, 'RGB', mul, 'A'); mel.connect_material_expressions(tint, '', mul, 'B')
        mel.connect_material_property(mul, '', MP.MP_BASE_COLOR)
        mel.connect_material_property(scalar('Roughness', 0.7, 200), '', MP.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def picture(name, kind, tex_name, rough=0.7, tint=None, **params):
    # Returns the instance's name for mat(), or None when its picture is missing.
    t = texture(tex_name)
    if t is None:
        return None
    try:
        parent = master({'uv': 'M_Beauty_Picture', 'world': 'M_Beauty_Floor', 'stars': 'M_Beauty_Stars', 'decal': 'M_Beauty_Decal'}[kind], kind)
        path = M + name
        mi = unreal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(name, M.rstrip('/'), unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, parent)
        mel.set_material_instance_texture_parameter_value(mi, 'Tex', t)
        if kind not in ('stars',):
            mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
            mel.set_material_instance_vector_parameter_value(mi, 'Tint', _hexcol(tint or '#FFFFFF'))
        for k, v in params.items():
            if isinstance(v, tuple):
                mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], 0.0, 1.0))
            else:
                mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        mel.update_material_instance(mi)
        eal.save_asset(path)
        return name
    except Exception as e:
        warn.append('%s: material not made (%s: %s)' % (name, type(e).__name__, str(e)[:80]))
        return None


# ---------- shapes: written as OBJ and imported, as build_study.py does ----------
def shape(name):
    path = PROPS + '/' + name
    if eal.does_asset_exist(path) and name not in REMAKE:
        return unreal.load_asset(path)
    try:
        V, UV, F = star_dome(STARS_FLIP_V) if name == 'SM_Beauty_StarDome' else BEAUTY_SHAPES[name]()
        os.makedirs(OBJ_DIR, exist_ok=True)
        p = os.path.join(OBJ_DIR, name + '.obj')
        # The importer maps OBJ (x, y, z) to Unreal (x, -y, z) (found by the PC session, build_study.py), so y is
        # written negated and each face turned round to keep facing the same way. No "g" lines: one mesh per file.
        with open(p, 'w') as f:
            f.write('# made by tools/unreal/beauty_pass.py from beauty_shapes.py\n')
            for x, y, z in V:
                f.write('v %.3f %.3f %.3f\n' % (x, -y, z))
            for u, w in UV:
                f.write('vt %.4f %.4f\n' % (u, w))
            for a, b, c in F:
                f.write('f %d/%d %d/%d %d/%d\n' % (c + 1, c + 1, b + 1, b + 1, a + 1, a + 1))
        t = unreal.AssetImportTask()
        t.filename = p; t.destination_path = PROPS; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
    except Exception as e:
        warn.append('%s: not written (%s: %s)' % (name, type(e).__name__, str(e)[:80]))
    sm = unreal.load_asset(path) if eal.does_asset_exist(path) else None
    if sm is None:
        skipped.append(name + ' did not import')
    return sm


def piece(label, sm, x, y, z, m, folder, yaw=0.0, scale=(1.0, 1.0, 1.0), shadow=False):
    a = eas.spawn_actor_from_object(sm, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(*scale))
    _finish(a, label, folder, m, False, shadow)
    setp(a.static_mesh_component, affect_distance_field_lighting=shadow)       # small dressing stays out of Lumen's scene (PERF_BUDGET.md)
    return a


def have_mat(name):
    return name is not None and (eal.does_asset_exist(M + name) or eal.does_asset_exist(M + name + '_MS'))


def search_mesh(key, word, roots):
    # BEAUTY_ASSETS[key] wins: a path (or a kit spec under /Game/Fab/), '' to switch the piece off, None to search.
    fixed = BEAUTY_ASSETS.get(key)
    if fixed == '':
        return None
    if fixed:
        return fixed if find_mesh(fixed) is not None else None
    best, size = None, -1.0
    for root in roots:
        try:
            if not eal.does_directory_exist(root):
                continue
            for p in eal.list_assets(root, True, False):
                if word not in p.lower():
                    continue
                d = eal.find_asset_data(p)
                try:
                    cls = str(d.asset_class_path.asset_name)
                except Exception:
                    cls = str(getattr(d, 'asset_class', ''))
                if cls != 'StaticMesh':
                    continue
                sm = unreal.load_asset(p.split('.')[0])
                e = sm.get_bounds().box_extent
                if e.x * e.y * e.z > size:
                    best, size = p.split('.')[0], e.x * e.y * e.z
        except Exception as e:
            warn.append('search for %s under %s failed (%s)' % (word, root, type(e).__name__))
    return best


def plant(label, key, x, y, z0, height, yaw, folder):
    spec = PLANTS.get(key)
    if not spec:
        return None
    a = fab(label, spec, x, y, height, yaw, z0, folder, shadow=False)
    if a is not None:
        found[label] = used.pop(label)
    elif label in fallback:
        fallback.remove(label)
    return a


PLANTS = {
    'lavender': search_mesh('lavender', 'lavender', ['/Game/Megaplants', '/Game/Fab/Megaplants', '/Game/Fab']),
    'agave': search_mesh('agave', 'agave', ['/Game/PN_mediterraneanPlants', '/Game/PN_mediterraneanPlants_I', '/Game/PN_MediterraneanPlants', '/Game/Fab']),
    'palm': search_mesh('palm', 'pottedtree', ['/Game/Fab']),
    'shrub': search_mesh('shrub', 'shrub', []),
    'lemon': search_mesh('lemon', 'lemon', []),
}
SM = {n: shape(n) for n in ('SM_Beauty_Curtain', 'SM_Beauty_Jar', 'SM_Beauty_Plate', 'SM_Beauty_Card', 'SM_Beauty_FireFan',
                            'SM_Beauty_Bougainvillea_A', 'SM_Beauty_Bougainvillea_B')}
MIRROR = -1.0 if PICTURE_MIRROR else 1.0


def card(label, x, y, z, w, h, yaw, m, folder):
    # a flat picture w wide and h high, its middle at (x, y, z), facing the way yaw turns +X
    return piece(label, SM['SM_Beauty_Card'], x, y, z, m, folder, yaw, (1.0, w * MIRROR, h * (-1.0 if PICTURE_FLIP else 1.0)))


def cornice(room, x0, y0, x1, y1, top, folder, steps=((10.0, 10.0), (5.0, 5.0))):
    # a stepped plaster cornice round a room's inner faces, under the ceiling
    z = top
    for k, (d, h) in enumerate(steps):
        box('%s_Cornice_N_%d' % (room, k), x0, y0, z - h, x1, y0 + d, z, 'MI_Plaster_White', folder, shadow=False)
        box('%s_Cornice_S_%d' % (room, k), x0, y1 - d, z - h, x1, y1, z, 'MI_Plaster_White', folder, shadow=False)
        box('%s_Cornice_W_%d' % (room, k), x0, y0 + d, z - h, x0 + d, y1 - d, z, 'MI_Plaster_White', folder, shadow=False)
        box('%s_Cornice_E_%d' % (room, k), x1 - d, y0 + d, z - h, x1, y1 - d, z, 'MI_Plaster_White', folder, shadow=False)
        z -= h


def curtains(room, openings, y, folder, old=()):
    # One drawn-back curtain each side of each opening, hung from 320 to the floor against the wall face at y.
    if SM['SM_Beauty_Curtain'] is None:
        return 0
    n = 0
    for j, (a0, a1) in enumerate(openings):
        for side, x in (('W', a0 - 27.0), ('E', a1 + 27.0)):
            piece('%s_Curtain_%d_%s' % (room, j, side), SM['SM_Beauty_Curtain'], x, y, 0.0, 'MI_Linen_Ivory', folder,
                  180.0 if side == 'E' else 0.0, (1.0, 1.0, 320.0 / CURTAIN_H), shadow=True)
            cyl('%s_CurtainTie_%d_%s' % (room, j, side), x, y - 4.5, CURTAIN_WAIST * 320.0 / CURTAIN_H - 2.0, CURTAIN_WAIST * 320.0 / CURTAIN_H + 2.0, 5.0, 'MI_Brass', folder, shadow=False, mesh=SPH)
            n += 1
    retire(old)                       # the flat boxes go only now that the folds are in their place
    return n


# =====================================================================================================
# 1. The parlor (interior x -600..600, y -400..400, ceiling 400)
# =====================================================================================================
P = B + 'Parlor'
rug = ACT.get('Rug')
if rug is not None:
    o, s = rug.get_actor_location(), rug.get_actor_scale3d()
    m = picture('MI_Beauty_Rug_Parlor', 'world', 'T_Beauty_Rug_Parlor', 0.92, RUG_TINT, Origin=(o.x, o.y), Size=(s.x * 100.0, s.y * 100.0))
    if m:
        rug.static_mesh_component.set_material(0, mat(m))
        found['rug'] = m
m = picture('MI_Beauty_Majolica', 'world', 'T_Beauty_Majolica_Tile', 0.28, '#E4DED2', Origin=(0.0, 0.0), Size=(20.0, 20.0))
if m:
    for side in 'NSWE':
        if 'Floor_Border_' + side in ACT:
            ACT['Floor_Border_' + side].static_mesh_component.set_material(0, mat(m))
    found['floor border'] = m
cornice('Parlor', -600, -400, 600, 400, 400, P)
SOUTH_DOORS = [(-480, -320), (-80, 80), (320, 480)]
curtains('Parlor', SOUTH_DOORS, 391.0, P, ['Curtain_%d_%s' % (j, s) for j in range(3) for s in 'WE'])
# The hearth: unlit in August, so a brass fan screen stands before its mouth. It covers the middle of the flat
# firebox (95 x 57 cm against 110 x 90), not all of it.
if SM['SM_Beauty_FireFan'] is not None:
    piece('Parlor_FireFan', SM['SM_Beauty_FireFan'], 544.0, 0.0, 3.0, 'MI_Brass', P, shadow=True)
# Three painted plates on the west wall, between the service door and the radio's cabinet.
if SM['SM_Beauty_Plate'] is not None:
    pa = picture('MI_Beauty_Plate_A', 'uv', 'T_Beauty_Plate_A', 0.22) or 'MI_Majolica_Blue'
    pb = picture('MI_Beauty_Plate_B', 'uv', 'T_Beauty_Plate_B', 0.22) or 'MI_Majolica_Yellow'
    for k, (y, z, sc, m) in enumerate(((-110.0, 192.0, 1.0, pa), (-148.0, 152.0, 0.8, pb), (-72.0, 152.0, 0.8, pb))):
        piece('Parlor_Plate_%d' % k, SM['SM_Beauty_Plate'], -600.0, y, z, m, P, 0.0, (sc, sc, sc))
if SM['SM_Beauty_Card'] is not None:
    # Two botanical plates over the writing desk (north wall, facing south): a perfumer's plants.
    for k, (x, tex) in enumerate(((138.0, 'Print_Lemon'), (202.0, 'Print_Lavender'))):
        m = picture('MI_Beauty_' + tex, 'uv', 'T_Beauty_' + tex, 0.55)
        if m:
            box('Parlor_Print_%d_Back' % k, x - 18.5, -400, 147.5, x + 18.5, -398.6, 196.5, 'MI_Walnut_Dark', P, shadow=False)
            card('Parlor_Print_%d' % k, x, -398.4, 172.0, 36.0, 48.0, 90.0, m, P)
    # The west wall's frame held a flat blue canvas. Now a painting: the sea stacks off Capri by day.
    m = picture('MI_Beauty_Painting_Sea', 'uv', 'T_Beauty_Painting_Sea', 0.5)
    if m and 'Painting_Canvas' in ACT:
        card('Parlor_Painting', -596.3, 200.0, 180.0, 108.0, 78.0, 0.0, m, P)
        retire(['Painting_Canvas'])
# A palm in the south-east corner, out of every path.
plant('Parlor_Palm', 'palm', 566.0, 366.0, 0.0, 190.0, 40.0, P)
# Three books left on the coffee table, beside the lemons.
for k, (cover, sx, sy, yaw) in enumerate((('MI_Beauty_Cloth_Navy', 23.0, 16.0, 8.0), ('MI_Beauty_Cloth_Tan', 21.0, 14.5, -11.0), ('MI_Beauty_Cloth_Green', 18.5, 13.0, 21.0))):
    z = 42.0 + k * 3.1
    rbox('Parlor_Book_%d_Cover' % k, 452.0, 32.0, z, sx, sy, 3.0, yaw, cover, P, shadow=False)
    rbox('Parlor_Book_%d_Pages' % k, 452.0, 32.0, z + 0.35, sx - 0.8, sy - 0.8, 2.3, yaw, 'MI_Paper_Ivory', P, shadow=False)

# =====================================================================================================
# 2. The study (interior x 630..1400, y -200..400). The cornice and the curtains only: the room is the case's.
# =====================================================================================================
S = B + 'Study'
if any(str(a.get_folder_path()).startswith('Study') for a in ACT.values()):
    cornice('Study', 630, -200, 1400, 400, 400, S, steps=((10.0, 10.0),))
    if curtains('Study', [(930, 1090)], 391.0, S):
        box('Study_CurtainRod', 885, 390, 320, 1135, 393, 323, 'MI_Brass', S, shadow=False)
else:
    skipped.append('the study is not in the level: its cornice and curtains were not made')

# =====================================================================================================
# 3. The terrace
# =====================================================================================================
T = B + 'Terrace'
# The wall lanterns were plain boxes: a cap, a finial, a foot plate and a bracket make them carriage lanterns.
for nm, x in (('W', -200.0), ('E', 200.0)):
    if 'Lantern_' + nm not in ACT:
        continue
    box('Lantern_%s_Cap' % nm, x - 13, 429, 250, x + 13, 449, 252.5, 'MI_Iron_Black', T, shadow=False)
    box('Lantern_%s_Roof' % nm, x - 8, 433, 252.5, x + 8, 445, 256.5, 'MI_Iron_Black', T, shadow=False)
    cyl('Lantern_%s_Finial' % nm, x, 439, 256.5, 261.5, 5.0, 'MI_Iron_Black', T, shadow=False, mesh=SPH)
    box('Lantern_%s_Foot' % nm, x - 12, 430, 212.5, x + 12, 448, 215, 'MI_Iron_Black', T, shadow=False)
    box('Lantern_%s_Bracket' % nm, x - 1.5, 430, 196, x + 1.5, 441, 212.5, 'MI_Iron_Black', T, shadow=False)
# Bougainvillea over the ivy on the study's outer wall, west of the French doors, where the east lantern and
# the parlor's light find it. It hangs on the wall and stands out less than 20 cm: the shell path stays clear.
nspray = 0
if BOUGAINVILLEA and SM['SM_Beauty_Bougainvillea_A'] is not None and SM['SM_Beauty_Bougainvillea_B'] is not None:
    rnd = random.Random(1962)
    for z, xs in ((338.0, (672, 730, 788, 846, 902)), (284.0, (700, 760, 818, 876)), (226.0, (676, 742, 852)), (166.0, (690, 880))):
        for x in xs:
            sc = rnd.uniform(0.9, 1.22)
            piece('Bougainvillea_%d' % nspray, SM['SM_Beauty_Bougainvillea_' + 'AB'[nspray % 2]], x + rnd.uniform(-8, 8), 432.0, z + rnd.uniform(-8, 8),
                  'MI_Bougainvillea', T, 0.0, (sc * (-1.0 if nspray % 3 == 0 else 1.0), 1.0, sc))
            nspray += 1
# Terracotta oil jars under each lantern, on the piers between the arches: a tall one planted, a small one beside it.
njar = 0
if SM['SM_Beauty_Jar'] is not None:
    for nm, x in (('W', -200.0), ('E', 200.0)):
        sgn = -1.0 if nm == 'W' else 1.0
        piece('Jar_%s_Tall' % nm, SM['SM_Beauty_Jar'], x - sgn * 24.0, 464.0, 0.0, 'MI_Terracotta_Pot', T, 0.0, (1.0, 1.0, 1.0), shadow=True)
        piece('Jar_%s_Small' % nm, SM['SM_Beauty_Jar'], x + sgn * 30.0, 458.0, 0.0, 'MI_Terracotta_Pot', T, 0.0, (0.58, 0.58, 0.58), shadow=True)
        # the one solid thing this pass makes: nobody walks through a jar. An unseen block round the pair.
        box('Jar_%s_Blocker' % nm, x - 52, 432, 0, x + 52, 492, 70, 'MI_Terracotta_Pot', T, collide=True, shadow=False, visible=False)
        njar += 2
        plant('Jar_%s_Tall_Plant' % nm, 'agave' if PLANTS.get('agave') else 'shrub', x - sgn * 24.0, 464.0, JAR_SOIL - 4.0, 85.0, 30.0 if nm == 'W' else 200.0, T)
        plant('Jar_%s_Small_Plant' % nm, 'lavender', x + sgn * 30.0, 458.0, JAR_SOIL * 0.58 - 3.0, 46.0, 80.0, T)
# Damp on the paving: round the jars, under the folded shutters (never in a doorway: a wet patch where people
# pass could be taken for a trace), along the balustrade's plinth.
ndecal = 0
if BUILD_DECALS:
    dm = picture('MI_Beauty_Damp', 'decal', 'T_Beauty_Damp', 0.5, None, Opacity=DECAL_OPACITY)
    if dm:
        try:
            for (x, y, w, h, yaw) in ((-224, 466, 120, 90, 20), (224, 466, 130, 95, 200), (-521, 444, 80, 40, 0), (-121, 444, 80, 40, 180), (521, 444, 80, 40, 0),
                                      (-470, 885, 200, 70, 10), (330, 885, 240, 70, 185), (760, 885, 200, 70, 0)):
                d = eas.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, 4.0), unreal.Rotator(roll=0, pitch=-90, yaw=yaw))
                d.set_actor_label('Damp_%d' % ndecal); d.set_folder_path(T)
                c = d.get_component_by_class(unreal.DecalComponent)
                c.set_decal_material(mat(dm))
                setp(c, decal_size=unreal.Vector(16.0, w / 2.0, h / 2.0))
                made[0] += 1; ndecal += 1
        except Exception as e:
            warn.append('damp marks stopped at %d (%s: %s)' % (ndecal, type(e).__name__, str(e)[:80]))
# Stars. One dome 4.5 km out, unlit and added to the sky: it lights nothing and hides nothing. place_night.py
# finds it by its label and the night's data hides it at 05:20, before the sky greys (data/night/atmosphere.json).
stars = None
if BUILD_STARS:
    sm = shape('SM_Beauty_StarDome')
    m = picture('MI_Beauty_Stars', 'stars', 'T_Beauty_Stars', Bright=STARS_BRIGHT)
    if sm is not None and m:
        stars = piece('Stars', sm, 0.0, 0.0, -200.0, m, B + 'Sky', 0.0, (4500.0, 4500.0, 4500.0))
        setp(stars.static_mesh_component, visible_in_ray_tracing=False, affect_dynamic_indirect_lighting=False)
        # The dome encloses the whole villa. Left solid, the player's start point counts as blocked and no player
        # appears at all (seen on the PC: set_collision_enabled alone did not hold on this mesh, the profile did).
        stars.static_mesh_component.set_collision_profile_name('NoCollision')
        stars.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        setp(stars.static_mesh_component, generate_overlap_events=False)

# =====================================================================================================
# 4. The lemon walk: the bed only (kerb top 55, soil 56). The path, the ashtray and the bench are left alone.
# =====================================================================================================
W = B + 'Walk'
nlemon = 0
if 'LemonBed_Soil' in ACT:
    rnd = random.Random(1949)
    if PLANTS.get('lemon'):
        lemon = find_mesh(PLANTS['lemon'])
        for tx in (1920, 2120, 2340, 2580, 2820):                   # not under the first tree: nothing new near the ashtray
            for _ in range(2):
                a = eas.spawn_actor_from_object(lemon, unreal.Vector(tx + rnd.uniform(-70, 70), rnd.uniform(714, 776), 59.0),
                                                unreal.Rotator(roll=rnd.uniform(0, 360), pitch=rnd.uniform(-60, 60), yaw=rnd.uniform(0, 360)))
                _finish(a, 'Windfall_%d' % nlemon, W, None, False, False)
                nlemon += 1
    for k, x in enumerate((2020, 2230, 2460, 2700)):                # between the trees, low
        plant('WalkLavender_%d' % k, 'lavender', x, 748.0, 56.0, 42.0, k * 67.0, W)

# =====================================================================================================
# 5. The guard: nothing of this pass may sit on a piece of evidence, and it makes no light and no wall
# =====================================================================================================
mine = [a for a in eas.get_all_level_actors() if str(a.get_folder_path()).startswith('Beauty')]
evidence = [a for a in eas.get_all_level_actors() if any(str(t) == 'Evidence' for t in (a.tags or []))]
removed = []
for a in mine:
    if a is stars:
        continue
    p = a.get_actor_bounds(False)[0]              # the middle of the piece, not its pivot (a box's pivot is a corner)
    for e in evidence:
        q = e.get_actor_location()
        if ((p.x - q.x) ** 2 + (p.y - q.y) ** 2 + (p.z - q.z) ** 2) ** 0.5 < KEEP_CLEAR:
            removed.append('%s (too near %s)' % (a.get_actor_label(), e.get_actor_label()))
            eas.destroy_actor(a)
            break
if removed:
    warn.append('removed for standing too near evidence: ' + ', '.join(removed))
if SAVE:
    les.save_current_level()
report('beauty', found=found, skipped=skipped, removed=removed, plants={k: v for k, v in PLANTS.items() if v},
       counts={'bougainvillea': nspray, 'jars': njar, 'damp': ndecal, 'windfall_lemons': nlemon, 'stars': 1 if stars else 0}, lights=0)
