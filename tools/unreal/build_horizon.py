import json, math, os, random
# The view from the terrace (Jacob, 2026-12-21: "when we look out into the horizon it should be a beautiful view").
# Made from what is installed: no download. Run through execute_python with Lvl_Parlor open; it can be run again.
#   the sky      the star map is drawn again with the Milky Way in it (tools/art/make_night_sky.py) and shown brighter
#   the moon     a larger disc
#   the sea      a moving, rippled surface, so the moon lays a path of light on the water (it follows the moon
#                through the night: the path is the moon's own reflection, not a painted one). "Tint" is kept: the
#                night's clock sets it on everything tagged NIGHT_SEA.
#   the land     the mainland low in the east (the terrace faces south, Capri is behind the house): the point of the
#                Sorrento peninsula and the Amalfi coast behind it, as dark ridge lines with the lamps of their towns.
# Everything it adds is labelled Horizon_* in the folder Vista/Horizon and is removed and remade by a rerun.
REPO = globals().get('REPO') or r'C:\Users\jacob\nocturne'
MATS = '/Game/Nocturne/Materials'
TEX = '/Game/Nocturne/Textures/Beauty'
SEA_Z = -3020.0
LAND_COLOUR = (0.0016, 0.0024, 0.0058, 1)
STARS_BRIGHT = 2.6
MOON_ANGLE = 2.3            # degrees across (the real moon is half a degree; a film moon is larger)
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MP = unreal.MaterialProperty
out = {'warnings': [], 'made': {}}


def safe(label, fn):
    try:
        return fn()
    except Exception as e:
        out['warnings'].append('%s: %s' % (label, str(e)[:160]))
        return None


# ---------- the sky ----------
src = os.path.join(REPO, 'art', 'textures', 'T_Beauty_Stars.png')
if os.path.exists(src):
    t = unreal.AssetImportTask()
    t.filename = src; t.destination_path = TEX; t.destination_name = 'T_Beauty_Stars'
    t.automated = True; t.replace_existing = True; t.save = True
    safe('star map', lambda: at.import_asset_tasks([t]))
mi = unreal.load_asset(MATS + '/MI_Beauty_Stars') if eal.does_asset_exist(MATS + '/MI_Beauty_Stars') else None
if mi is not None:
    mel.set_material_instance_scalar_parameter_value(mi, 'Bright', STARS_BRIGHT)
    mel.update_material_instance(mi); eal.save_asset(MATS + '/MI_Beauty_Stars')
    out['made']['stars_bright'] = STARS_BRIGHT
else:
    out['warnings'].append('MI_Beauty_Stars was not found: the sky keeps its old stars')

# ---------- the sea ----------
def sea_material():
    path = MATS + '/M_Sea_Moon'
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset('M_Sea_Moon', MATS, unreal.Material, unreal.MaterialFactoryNew())
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    def scalar(name, v, y):
        e = E(unreal.MaterialExpressionScalarParameter, -1700, y); e.set_editor_property('parameter_name', name); e.set_editor_property('default_value', v); return e
    tint = E(unreal.MaterialExpressionVectorParameter, -500, -300)
    tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(0.007, 0.03, 0.105, 1))
    mel.connect_material_property(tint, '', MP.MP_BASE_COLOR)
    mel.connect_material_property(scalar('Roughness', 0.14, 0), '', MP.MP_ROUGHNESS)
    mel.connect_material_property(scalar('Specular', 0.9, 80), '', MP.MP_SPECULAR)
    wn = unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/water_n')
    wp = E(unreal.MaterialExpressionWorldPosition, -2100, 300)
    mask = E(unreal.MaterialExpressionComponentMask, -1950, 300)
    mask.set_editor_property('r', True); mask.set_editor_property('g', True); mask.set_editor_property('b', False); mask.set_editor_property('a', False)
    mel.connect_material_expressions(wp, '', mask, '')
    samples = []
    for k, (size, sx, sy) in enumerate(((900.0, 0.011, 0.007), (2600.0, 0.006, 0.004), (9000.0, -0.003, 0.005), (31000.0, 0.002, -0.002))):
        div = E(unreal.MaterialExpressionDivide, -1750, 300 + 220 * k)
        c = E(unreal.MaterialExpressionConstant, -1900, 380 + 220 * k); c.set_editor_property('r', size)
        mel.connect_material_expressions(mask, '', div, 'A'); mel.connect_material_expressions(c, '', div, 'B')
        pan = E(unreal.MaterialExpressionPanner, -1550, 300 + 220 * k)
        pan.set_editor_property('speed_x', sx); pan.set_editor_property('speed_y', sy)
        mel.connect_material_expressions(div, '', pan, 'Coordinate')
        ts = E(unreal.MaterialExpressionTextureSample, -1350, 300 + 220 * k)
        ts.set_editor_property('texture', wn); ts.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        mel.connect_material_expressions(pan, '', ts, 'UVs')
        samples.append(ts)
    a0 = E(unreal.MaterialExpressionAdd, -1150, 300); a1 = E(unreal.MaterialExpressionAdd, -1050, 400); a2 = E(unreal.MaterialExpressionAdd, -900, 500)
    mel.connect_material_expressions(samples[0], 'RGB', a0, 'A'); mel.connect_material_expressions(samples[1], 'RGB', a0, 'B')
    mel.connect_material_expressions(a0, '', a1, 'A'); mel.connect_material_expressions(samples[2], 'RGB', a1, 'B')
    mel.connect_material_expressions(a1, '', a2, 'A'); mel.connect_material_expressions(samples[3], 'RGB', a2, 'B')
    # the waves are kept low: (x, y) of the summed ripples scaled down, z left up
    wav = E(unreal.MaterialExpressionMultiply, -700, 500)
    shape = E(unreal.MaterialExpressionConstant3Vector, -900, 650); shape.set_editor_property('constant', unreal.LinearColor(0.30, 0.30, 0.26, 1))
    mel.connect_material_expressions(a2, '', wav, 'A'); mel.connect_material_expressions(shape, '', wav, 'B')
    nrm = E(unreal.MaterialExpressionNormalize, -500, 500)
    mel.connect_material_expressions(wav, '', nrm, 'VectorInput')
    mel.connect_material_property(nrm, '', MP.MP_NORMAL)
    # The moon's path. The sea mist hides the water's own shine, so the path is worked out here and given off as
    # light: for each point of the sea, how nearly a ripple there would throw the moon into the eye (the same sum a
    # rough mirror uses), in the moon's colour. It follows the moon across the night by itself: it needs no word from the clock.
    glit = E(unreal.MaterialExpressionCustom, -200, 900)
    glit.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ins = []
    for n_ in ('N', 'V', 'L', 'Lux', 'Rough', 'Gain'):
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n_); ins.append(ci)
    glit.set_editor_property('inputs', ins)
    glit.set_editor_property('code',
        'float3 n = normalize(float3(N.x, N.y, max(N.z, 0.05)));\n'
        'float3 h = normalize(normalize(V) + normalize(L));\n'
        'float c = saturate(dot(h, n));\n'
        'float t2 = (1.0 - c * c) / max(c * c, 0.0001);\n'
        'float d = exp(-t2 / (Rough * Rough));\n'
        'float up = saturate(L.z * 6.0);\n'
        'float3 v = normalize(V); float3 l = normalize(L);\n'
        'float3 r = 2.0 * dot(v, n) * n - v;\n'
        'float glint = pow(saturate(dot(r, l)), 90.0);\n'
        'return Lux * (Gain * up * (0.55 * d * d + 3.0 * glint * d));')
    cam = E(unreal.MaterialExpressionCameraVectorWS, -500, 850)
    ldir = E(unreal.MaterialExpressionSkyAtmosphereLightDirection, -500, 950)
    # (the sky's own figure for the moon's light reads as nothing at night, so the path has its own colour: the moon's)
    lux = E(unreal.MaterialExpressionVectorParameter, -500, 1050)
    lux.set_editor_property('parameter_name', 'PathColour'); lux.set_editor_property('default_value', unreal.LinearColor(0.62, 0.75, 1.0, 1))
    mel.connect_material_expressions(nrm, '', glit, 'N'); mel.connect_material_expressions(cam, '', glit, 'V')
    mel.connect_material_expressions(ldir, '', glit, 'L'); mel.connect_material_expressions(lux, '', glit, 'Lux')
    mel.connect_material_expressions(scalar('PathWidth', 0.30, 1150), '', glit, 'Rough')
    mel.connect_material_expressions(scalar('PathGain', 2.3, 1230), '', glit, 'Gain')
    mel.connect_material_property(glit, '', MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); eal.save_asset(path)
    return m

sea = safe('sea material', sea_material)
# The far sea was one cube pulled out to fourteen kilometres, and pictures taken off screen did not draw it. The
# water is now a flat sheet a hand above it; the cube stays underneath, in the same material, for the clock's tint.
n_sea = 0
for a in list(eas.get_all_level_actors()):
    if a.get_actor_label() == 'Horizon_Sea':
        eas.destroy_actor(a)
if sea is not None:
    for a in eas.get_all_level_actors():
        if a.get_actor_label() in ('Sea', 'Sea_Far') and isinstance(a, unreal.StaticMeshActor):
            a.modify(); a.static_mesh_component.set_material(0, sea); n_sea += 1
    sheet = eas.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(0, 0, SEA_Z + 19.0), unreal.Rotator(roll=0, pitch=0, yaw=0))
    sheet.set_actor_scale3d(unreal.Vector(16000.0, 16000.0, 1.0)); sheet.set_actor_label('Horizon_Sea'); sheet.set_folder_path('Vista/Horizon')
    sheet.tags = [unreal.Name('NIGHT_SEA')]
    c = sheet.static_mesh_component
    c.set_material(0, sea); c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for k, v in (('cast_shadow', False), ('generate_overlap_events', False)):
        safe('sea sheet ' + k, lambda k=k, v=v: c.set_editor_property(k, v))
    n_sea += 1
out['made']['sea_surfaces'] = n_sea

# ---------- the moon ----------
for a in eas.get_all_level_actors():
    if a.get_actor_label() == 'Moon':
        a.modify(); safe('moon size', lambda: a.light_component.set_editor_property('light_source_angle', MOON_ANGLE))
        out['made']['moon_degrees'] = a.light_component.get_editor_property('light_source_angle')

# ---------- the land ----------
def unlit(name, colour, two_sided=False):
    path = MATS + '/' + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('two_sided', two_sided)
    c = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 0)
    c.set_editor_property('parameter_name', 'Glow'); c.set_editor_property('default_value', unreal.LinearColor(*colour))
    mel.connect_material_property(c, '', MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); eal.save_asset(path)
    return m

for a in list(eas.get_all_level_actors()):
    if a.get_actor_label().startswith('Horizon_') and a.get_actor_label() != 'Horizon_Sea':
        eas.destroy_actor(a)
land = safe('land material', lambda: unlit('M_Vista_Land', LAND_COLOUR, True))
warm = safe('lamp material', lambda: unlit('M_Vista_Lamp_Warm', (60.0, 33.0, 12.0, 1)))
cool = safe('lamp material', lambda: unlit('M_Vista_Lamp_Pale', (40.0, 43.0, 46.0, 1)))
SPH = unreal.load_asset('/Engine/BasicShapes/Sphere')
rnd = random.Random(1962)
count = {'land': 0, 'lamps': 0}
EYE_Z = 160.0               # the terrace's eye height: the ridges are set out as angles seen from here


def finish(a, label, mat):
    a.set_actor_label(label); a.set_folder_path('Vista/Horizon')
    c = a.static_mesh_component
    c.set_material(0, mat); c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for k, v in (('cast_shadow', False), ('affect_distance_field_lighting', False), ('affect_dynamic_indirect_lighting', False),
                 ('visible_in_ray_tracing', False), ('generate_overlap_events', False)):
        safe(label + ' ' + k, lambda k=k, v=v: c.set_editor_property(k, v))
    c.set_mobility(unreal.ComponentMobility.STATIC)
    return a


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def ridge(seed, pts, rough):
    """The height of a ridge line, in degrees above the eye, by bearing: straight lines through pts, with crags on top."""
    r = random.Random(seed)
    waves = [(r.uniform(0.25, 0.6) * 2 ** k, r.uniform(0, 6.283), 1.0 / 1.7 ** k) for k in range(7)]
    def at(b):
        h = 0.0
        for (b0, h0), (b1, h1) in zip(pts, pts[1:]):
            if b0 <= b <= b1:
                h = h0 + (h1 - h0) * ease((b - b0) / (b1 - b0))
        n = sum(math.sin(b * f + p) * w for f, p, w in waves)
        crag = sum(abs(math.sin(b * f * 2.3 + p * 1.7)) * w for f, p, w in waves[2:]) - 0.5
        return max(0.0, h * (1.0 + rough * (0.5 * n + 0.6 * crag)))
    return at


def ribbon(name, radius, b0, b1, height_at):
    """A ridge as a standing band on a circle round the villa: written as an OBJ and brought in, as the other made shapes are."""
    steps = int((b1 - b0) / 0.12)
    V, F = [], []
    for i in range(steps + 1):
        b = b0 + (b1 - b0) * i / steps
        edge = ease(min(i, steps - i) / 14.0)                      # both ends run down into the sea
        x, y = radius * math.cos(math.radians(b)), radius * math.sin(math.radians(b))
        V.append((x, y, SEA_Z - 400.0)); V.append((x, y, EYE_Z + radius * math.tan(math.radians(height_at(b) * edge)) if height_at(b) * edge > 0.02 else SEA_Z - 400.0))
    for i in range(steps):
        a, b_, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        F.append((a, c, b_)); F.append((b_, c, d))
    folder = os.path.join(REPO, 'art', 'meshes'); os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, name + '.obj')
    with open(p, 'w') as f:
        f.write('# made by tools/unreal/build_horizon.py\n')
        for x, y, z in V:
            f.write('v %.1f %.1f %.1f\n' % (x, -y, z))             # the importer turns y round (build_study.py)
        f.write('vt 0 0\n')
        for a, b_, c in F:
            f.write('f %d/1 %d/1 %d/1\n' % (c + 1, b_ + 1, a + 1))
    t = unreal.AssetImportTask()
    t.filename = p; t.destination_path = '/Game/Nocturne/Props'; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    sm = unreal.load_asset('/Game/Nocturne/Props/' + name)
    a = eas.spawn_actor_from_object(sm, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0, pitch=0, yaw=0))
    finish(a, 'Horizon_' + name[len('SM_Vista_'):], land)
    count['land'] += 1


def lamp(label, radius, bearing, z, size, mat):
    x, y = radius * math.cos(math.radians(bearing)), radius * math.sin(math.radians(bearing))
    a = eas.spawn_actor_from_object(SPH, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=0))
    a.set_actor_scale3d(unreal.Vector(size, size, size))
    finish(a, label, mat)
    count['lamps'] += 1


# The terrace faces south over open sea, and Capri is behind the house (docs/ROOMS.md, section 5). So the land in this
# view is the mainland, low in the east: the point of the Sorrento peninsula, and behind it the Amalfi coast running
# away to the south-east with its towns. Bearings are the level's yaw seen from the villa: 0 is east, 90 is south.
#   (name, how far in cm, from bearing, to bearing, [(bearing, degrees high)], how craggy, seed)
RIDGES = [
    ('SM_Vista_Coast_Far',  330000.0,  2.0, 58.0, [(2, 3.3), (10, 3.6), (18, 2.9), (27, 2.4), (36, 1.7), (46, 1.0), (58, 0.45)], 0.34, 7),
    ('SM_Vista_Coast_Near', 210000.0, -40.0, 21.0, [(-40, 3.0), (-22, 3.6), (-6, 3.1), (6, 2.5), (14, 1.5), (21, 0.5)], 0.30, 3),
    ('SM_Vista_Islets',     250000.0, 36.0, 40.5, [(36, 0.0), (36.8, 0.55), (37.6, 0.1), (38.4, 0.42), (39.2, 0.1), (39.8, 0.3), (40.5, 0.0)], 0.12, 5),
]
# (ridge, middle bearing, spread in degrees, how many, how far up the slope they climb as a share of the ridge, pale ones)
TOWNS = [('SM_Vista_Coast_Near', 11.0, 2.2, 12, 0.30, 1), ('SM_Vista_Coast_Near', -4.0, 5.0, 9, 0.22, 1),
         ('SM_Vista_Coast_Far', 15.5, 1.5, 34, 0.50, 3), ('SM_Vista_Coast_Far', 22.5, 1.2, 14, 0.34, 1), ('SM_Vista_Coast_Far', 29.5, 1.4, 30, 0.42, 3),
         ('SM_Vista_Coast_Far', 37.0, 2.2, 16, 0.25, 2), ('SM_Vista_Coast_Far', 47.0, 5.0, 26, 0.18, 4), ('SM_Vista_Coast_Far', 24.0, 20.0, 22, 0.14, 0)]
if land is not None and warm is not None:
    shapes = {}
    for name, radius, b0, b1, pts, rough, seed in RIDGES:
        h = ridge(seed, pts, rough)
        shapes[name] = (radius, h)
        safe(name, lambda: ribbon(name, radius, b0, b1, h))
    k = 0
    for name, mid, spread, n, climb, pale in TOWNS:
        radius, h = shapes[name]
        for i in range(n):
            b = rnd.gauss(mid, spread / 2.0)
            up = rnd.random() ** 1.8 * climb                       # most of a town sits low, by the water
            top = EYE_Z + radius * math.tan(math.radians(h(b)))
            foot = SEA_Z + 250.0
            if top - foot < 800.0:
                continue
            size = rnd.uniform(1.6, 3.0) * radius / 250000.0 * (1.5 if rnd.random() < 0.08 else 1.0)
            safe('lamp', lambda: lamp('Horizon_Lamp_%d' % k, radius - 400.0, b, foot + (top - foot) * up, size, cool if i < pale else warm))
            k += 1
out['made'].update(count)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dumps(out)
