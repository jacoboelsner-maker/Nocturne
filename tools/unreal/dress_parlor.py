# M3 first dressing pass on Lvl_Parlor (docs/M3_ART_PLAN.md): Look A materials on the greybox,
# architectural detail from simple shapes (beams, skirting, door surrounds, shutters, balustrade,
# hearth, mirror, shell path), the night lighting plan and the camera grade.
# Run after build_parlor_blockout.py and create_materials.py. Idempotent: deletes and rebuilds the
# Dressing/ and Lighting/ outliner folders and re-applies materials. Does not touch Gameplay/.
# Run through unreal-mcp execute_python. Set the tuning values first (see tools/unreal/dress_parlor_values.py).
# Optional step before this one: prop_shapes.py + create_prop_meshes.py make the modelled props (mantel candelabra,
# coffee table, radio cabinet); without them those three are built from boxes as before.
import json, math, random

M = '/Game/Nocturne/Materials/'
CUBE = unreal.load_asset('/Game/LevelPrototyping/Meshes/SM_Cube')          # pivot at the min corner, 100 cm
CYL = unreal.load_asset('/Engine/BasicShapes/Cylinder')                    # pivot at the centre, 100 x 100
SPH = unreal.load_asset('/Engine/BasicShapes/Sphere')
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
_mat = {}
def mat(name):
    if name not in _mat:
        # prefer the Megascans-backed instance when tools/unreal/create_surface_materials.py has made one
        ms = M + name + '_MS'
        _mat[name] = unreal.load_asset(ms) if unreal.EditorAssetLibrary.does_asset_exist(ms) else unreal.load_asset(M + name)
        if _mat[name] is None:
            raise Exception('missing material ' + name)
    return _mat[name]

# Refuse to run half-configured: nothing is deleted until the tuning values and the built meshes are present
_need = ['MOON_LUX', 'LAMP_SCALE', 'YAW_SOFA', 'YAW_ARMCHAIR', 'YAW_CHAIR', 'TROLLEY_H', 'TERRACE_POTS', 'LEMON_SHRUBS', 'FLAME_SCALE']
_missing = [n for n in _need if n not in globals()]
_missing += [m for m in ('SM_ArchWall_160', 'SM_ArchFrame_160', 'SM_ArchFanlight_Ring', 'SM_Baluster_65') if not unreal.EditorAssetLibrary.does_asset_exist('/Game/Nocturne/Environment/' + m)]
if _missing:
    raise Exception('dress_parlor: prepend dress_parlor_values.py and run create_meshes.py first; missing ' + ', '.join(_missing))
for a in eas.get_all_level_actors():
    if str(a.get_folder_path()).split('/')[0] in ('Dressing', 'Lighting'):
        eas.destroy_actor(a)
# built after the delete, so labels reused by Fab furniture (Sofa, Armchair_N, CardChair_0...) always mean the greybox actor
actors = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
warn = []

# ---------- 1. materials on the greybox ----------
ASSIGN = {
    'MI_Terracotta': ['Parlor_Floor'],
    'MI_Plaster_White': ['Parlor_Ceiling', 'Wall_N_West', 'Wall_N_East', 'Wall_N_OverDoor', 'Wall_W_North', 'Wall_W_South',
                         'Wall_W_OverDoor', 'Wall_E', 'Door_Service_Closed'] + ['Wall_S_Pier_%d' % i for i in range(4)] + ['Wall_S_OverDoor_%d' % i for i in range(3)],
    'MI_Stucco_White': ['Study_Wall_W', 'Study_Wall_E', 'Study_Wall_OverDoor'],
    'MI_Walnut_Dark': ['Door_Hall_Closed', 'CoffeeTable', 'CardTable', 'Radiogram', 'WritingDesk'] + ['CardChair_%d' % i for i in range(4)],
    'MI_Limestone_Honey': ['Fireplace_Surround', 'Fireplace_Mantel'],
    'MI_Paving_Stone': ['Terrace_Floor'],
    'MI_Limestone_Weathered': ['LemonWalk_Planter_E'],
    'MI_Shutter_Green': ['Door_Study_French_Closed'],
    'MI_Velvet_Ultramarine': ['Sofa'],
    'MI_Linen_Ivory': ['Armchair_N', 'Armchair_S'],
    'MI_Brass': ['DrinksTrolley', 'Lamp_Standard_NE', 'Lamp_Standard_SW'],
    'MI_Rug_Navy': ['Rug'],
    'MI_Iron_White': ['Terrace_Table'],
    'MI_Sea_Night': ['Sea'],
}
for m, labels in ASSIGN.items():
    for l in labels:
        if l in actors:
            actors[l].static_mesh_component.set_material(0, mat(m))
        else:
            warn.append('no actor ' + l)

def resize(label, x0, y0, z0, x1, y1, z1):
    a = actors.get(label)
    if a:
        a.set_actor_location(unreal.Vector(x0, y0, z0), False, True)
        a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
resize('Rug', -100, -200, 0, 520, 200, 1)                      # clear of the hearth
resize('Lamp_Standard_NE', 552, -348, 0, 558, -342, 150)       # the box becomes the brass stem
resize('Lamp_Standard_SW', -548, 342, 0, -542, 348, 150)
# The solid greybox balustrades stay as collision only; the visible balustrade is built below.
for l in ('Balustrade_S', 'Balustrade_W'):
    if l in actors:
        actors[l].static_mesh_component.set_editor_property('visible', False)
        actors[l].static_mesh_component.set_editor_property('cast_shadow', False)

# ---------- 2. dressing from simple shapes ----------
made = [0]
def box(label, x0, y0, z0, x1, y1, z1, m, folder='Dressing/Architecture', collide=False, shadow=True):
    a = eas.spawn_actor_from_object(CUBE, unreal.Vector(min(x0, x1), min(y0, y1), min(z0, z1)))
    a.set_actor_scale3d(unreal.Vector(abs(x1 - x0) / 100.0, abs(y1 - y0) / 100.0, abs(z1 - z0) / 100.0))
    a.set_actor_label(label); a.set_folder_path(folder)
    c = a.static_mesh_component
    c.set_material(0, mat(m))
    c.set_editor_property('cast_shadow', shadow)
    if not collide:
        c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    made[0] += 1
    return a

def cyl(label, x, y, z0, z1, dia, m, folder='Dressing/Architecture', shadow=True, mesh=None):
    a = eas.spawn_actor_from_object(mesh or CYL, unreal.Vector(x, y, (z0 + z1) / 2.0))
    a.set_actor_scale3d(unreal.Vector(dia / 100.0, dia / 100.0, (z1 - z0) / 100.0))
    a.set_actor_label(label); a.set_folder_path(folder)
    c = a.static_mesh_component
    c.set_material(0, mat(m))
    c.set_editor_property('cast_shadow', shadow)
    c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    made[0] += 1
    return a

A = 'Dressing/Architecture'
# Ceiling beams, north to south
for i, x in enumerate((-500, -250, 0, 250, 500)):
    box('Beam_%d' % i, x - 10, -400, 375, x + 10, 400, 400, 'MI_Walnut_Dark')
# Majolica border band in the floor, 40 wide, 60 in from the walls (1 mm proud of the floor)
box('Floor_Border_N', -540, -340, 0, 540, -300, 0.3, 'MI_Majolica_Blue', shadow=False)
box('Floor_Border_S', -540, 300, 0, 540, 340, 0.3, 'MI_Majolica_Blue', shadow=False)
box('Floor_Border_W', -540, -300, 0, -500, 300, 0.3, 'MI_Majolica_Blue', shadow=False)
box('Floor_Border_E', 500, -300, 0, 540, 300, 0.3, 'MI_Majolica_Blue', shadow=False)
# Skirting 15 high x 2 deep, broken at the doors and the fireplace
SK = 'MI_Limestone_Honey'
box('Skirt_N_W', -600, -400, 0, -72, -398, 15, SK); box('Skirt_N_E', 72, -400, 0, 600, -398, 15, SK)
box('Skirt_W_N', -600, -400, 0, -598, -320, 15, SK); box('Skirt_W_S', -600, -220, 0, -598, 400, 15, SK)
box('Skirt_E_N', 598, -400, 0, 600, -110, 15, SK); box('Skirt_E_S', 598, 110, 0, 600, 400, 15, SK)
openings = [(-480, -320), (-80, 80), (320, 480)]
xs = [-600] + [v for o in openings for v in o] + [600]
for i in range(0, len(xs), 2):
    box('Skirt_S_%d' % (i // 2), xs[i], 398, 0, xs[i + 1], 400, 15, SK)
# Hall door: limestone architrave, brass knobs
box('HallDoor_Arch_W', -72, -402, 0, -60, -398, 232, SK); box('HallDoor_Arch_E', 60, -402, 0, 72, -398, 232, SK)
box('HallDoor_Arch_Top', -72, -402, 220, 72, -398, 232, SK)
box('HallDoor_Split', -0.5, -415.5, 0, 0.5, -414.5, 220, 'MI_Soot_Black', shadow=False)
cyl('HallDoor_Knob_W', -8, -412, 97, 103, 6, 'MI_Brass', mesh=SPH); cyl('HallDoor_Knob_E', 8, -412, 97, 103, 6, 'MI_Brass', mesh=SPH)
cyl('ServiceDoor_Knob', -612, -230, 97, 103, 5, 'MI_Brass', mesh=SPH)
# Arched heads over the south doors and the study doors (meshes from create_meshes.py); the flat
# greybox lintels stay as invisible collision.
ENVP = '/Game/Nocturne/Environment/'
def mesh_actor(label, asset, x, y, z, m, folder=A):
    a = eas.spawn_actor_from_object(unreal.load_asset(ENVP + asset), unreal.Vector(x, y, z))
    a.set_actor_label(label); a.set_folder_path(folder)
    a.static_mesh_component.set_material(0, mat(m))
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    made[0] += 1
    return a
TRANSOM_Z = 215.0
def arch(label, cx, lintel, wall_mat):
    if lintel in actors:
        actors[lintel].static_mesh_component.set_editor_property('visible', False)
        actors[lintel].static_mesh_component.set_editor_property('cast_shadow', False)
    mesh_actor(label + '_Wall', 'SM_ArchWall_160', cx, 400, 0, wall_mat)
    mesh_actor(label + '_Frame', 'SM_ArchFrame_160', cx, 398, 0, 'MI_Shutter_Green')
    # The crossbar and the fanlight sit at 215, clear of a walker's eyes (it was at 177 to 183: Jacob's play
    # test, 2026-12-20, "the doors are too short"). The ring's own centre is at 180, so it is raised by 35 and
    # made three quarters size to stay inside the arch.
    fan = mesh_actor(label + '_Fanlight', 'SM_ArchFanlight_Ring', cx, 413, TRANSOM_Z - 180 * 0.75, 'MI_Shutter_Green')
    fan.set_actor_scale3d(unreal.Vector(0.75, 1.0, 0.75))
    box(label + '_Transom', cx - 65, 411, TRANSOM_Z - 3, cx + 65, 419, TRANSOM_Z + 3, 'MI_Shutter_Green')
arch('Arch_Study', 1010, 'Study_Wall_OverDoor', 'MI_Stucco_White')
# South doors: limestone thresholds and surrounds, shutters folded back outside, linen curtains inside
for j, (a0, a1) in enumerate(openings):
    box('Threshold_%d' % j, a0, 400, 0, a1, 430, 2, SK, collide=False, shadow=False)
    box('DoorFrame_%d_W' % j, a0, 398, 0, a0 + 6, 432, 180, 'MI_Shutter_Green')
    box('DoorFrame_%d_E' % j, a1 - 6, 398, 0, a1, 432, 180, 'MI_Shutter_Green')
    arch('Arch_%d' % j, (a0 + a1) / 2.0, 'Wall_S_OverDoor_%d' % j, 'MI_Plaster_White')
    box('Shutter_%d_W' % j, a0 - 80, 430, 0, a0 - 2, 434, 260, 'MI_Shutter_Green')
    box('Shutter_%d_E' % j, a1 + 2, 430, 0, a1 + 80, 434, 260, 'MI_Shutter_Green')
    box('Curtain_%d_W' % j, a0 - 34, 388, 20, a0 - 4, 396, 320, 'MI_Linen_Ivory')
    box('Curtain_%d_E' % j, a1 + 4, 388, 20, a1 + 34, 396, 320, 'MI_Linen_Ivory')
    box('CurtainRod_%d' % j, a0 - 45, 390, 320, a1 + 45, 393, 323, 'MI_Brass', shadow=False)
# Study French doors (closed, dark): frame and shutters
box('StudyDoor_Split', 1009.5, 409.5, 0, 1010.5, 420.5, 260, 'MI_Soot_Black', shadow=False)
box('StudyShutter_W', 850, 430, 0, 928, 434, 260, 'MI_Shutter_Green'); box('StudyShutter_E', 1092, 430, 0, 1170, 434, 260, 'MI_Shutter_Green')
box('StudyThreshold', 930, 420, 0, 1090, 432, 2, SK, shadow=False)
# Fireplace: unlit. Firebox, marble hearth, smoked mirror in a brass frame over the mantel
box('Firebox', 556, -55, 0, 561, 55, 90, 'MI_Brick_Soot', shadow=False)
box('Hearth_Slab', 520, -120, 0, 600, 120, 3, 'MI_Marble_White', shadow=False)
box('Mirror_Frame', 596, -84, 161, 600, 84, 289, 'MI_Brass')
box('Mirror_Glass', 595, -80, 165, 597, 80, 285, 'MI_Mirror_Smoked', shadow=False)
# Shell path outside the study doors (clue C11 needs this surface)
box('Shell_Path', 630, 430, 0, 1400, 550, 0.5, 'MI_Shell_White', 'Dressing/Terrace', shadow=False)
# Planter widened to 90 cm for the lemon trees (keeps collision)
box('Planter_Body', 1340, 430, 0, 1400, 900, 120, 'MI_Limestone_Weathered', 'Dressing/Terrace', collide=True)
# Balustrade: plinth, rail, piers and turned balusters along the south and west edges
T = 'Dressing/Terrace'
LW = 'MI_Limestone_Weathered'
def balu(label, x, y):
    a = eas.spawn_actor_from_object(unreal.load_asset('/Game/Nocturne/Environment/SM_Baluster_65'), unreal.Vector(x, y, 15))
    a.set_actor_label(label); a.set_folder_path(T)
    a.static_mesh_component.set_material(0, mat(LW))
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    made[0] += 1
box('Bal_S_Plinth', -630, 900, 0, 1430, 930, 15, LW, T); box('Bal_S_Rail', -630, 900, 80, 1430, 930, 100, LW, T)
box('Bal_W_Plinth', -660, 430, 0, -630, 930, 15, LW, T); box('Bal_W_Rail', -660, 430, 80, -630, 930, 100, LW, T)
pier_x = list(range(-630, 1431, 294))
for i, x in enumerate(pier_x):
    px = min(x, 1390)
    box('Bal_S_Pier_%d' % i, px, 895, 0, px + 40, 935, 110, LW, T)
n = 0
x = -610
while x < 1425:
    if not any(px - 5 <= x <= px + 45 for px in pier_x):
        balu('Baluster_S_%d' % n, x, 915); n += 1
    x += 24
y = 450
while y < 895:
    balu('Baluster_W_%d' % n, -645, y); n += 1
    y += 24
# Stone bench on the lemon walk (the ashtray clue sits here later)
box('Bench_Seat', 1125, 850, 39, 1275, 895, 45, LW, T, collide=True); box('Bench_Leg_W', 1135, 855, 0, 1150, 890, 39, LW, T); box('Bench_Leg_E', 1250, 855, 0, 1265, 890, 39, LW, T)

# Props modelled by script (prop_shapes.py + create_prop_meshes.py). have() is False until those have run,
# and each use then falls back to the plain box version, so this script never depends on them.
PROPP = '/Game/Nocturne/Props/'
props_made, props_boxes = [], []
def have(*names):
    return all(unreal.EditorAssetLibrary.does_asset_exist(PROPP + n) for n in names)
def prop(label, asset, x, y, z, m, folder, rot=None, scale=(1.0, 1.0, 1.0), shadow=True):
    a = eas.spawn_actor_from_object(unreal.load_asset(PROPP + asset), unreal.Vector(x, y, z), rot or unreal.Rotator(roll=0, pitch=0, yaw=0))
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.set_actor_label(label); a.set_folder_path(folder)
    c = a.static_mesh_component
    c.set_material(0, mat(m))
    c.set_editor_property('cast_shadow', shadow)
    c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    made[0] += 1
    return a

# Simple set dressing that carries the light: shades, candles, clock, baize, wall lanterns
P = 'Dressing/Props'
cyl('Shade_NE', 555, -345, 125, 160, 45, 'MI_Lampshade_Cream', P, shadow=False); cyl('Shade_SW', -545, 345, 125, 160, 45, 'MI_Lampshade_Cream', P, shadow=False)
cyl('CardTable_Baize', -280, -80, 74, 74.4, 100, 'MI_Baize_Green', P, shadow=False)   # round: the Fab card table is round
cyl('Candlestick', -280, -80, 74.4, 84, 6, 'MI_Brass', P); cyl('Candle', -280, -80, 84, 92, 2.2, 'MI_Linen_Ivory', P); cyl('Candle_Flame', -280, -80, 92.3, 95, 1.2, 'MI_Candle_Flame', P, shadow=False, mesh=SPH)
MANTEL_CLOCK_DEFERRED = True
actors_face = eas.get_all_level_actors()
# Mantel candelabra, one each side of the clock: a turned brass stem, a half hoop for the two arms, three cups
# and three tapers burned to different lengths. The flames stay where the two candle lights expect them.
CANDELABRA = have('SM_Parlor_Candelabra_Stem', 'SM_Parlor_Candelabra_Arms', 'SM_Parlor_Candle_Cup', 'SM_Parlor_Candle_Taper')
(props_made if CANDELABRA else props_boxes).append('mantel candelabra')
for sgn, nm in ((-1, 'N'), (1, 'S')):
    cy = 90 * sgn
    if CANDELABRA:
        prop('Mantel_Candelabra_%s' % nm, 'SM_Parlor_Candelabra_Stem', 572, cy, 155, 'MI_Brass', P)
        # the arms are cut in the x-z plane and pushed along y; a quarter turn lays them along the mantel
        prop('Mantel_Candelabra_%s_Arm' % nm, 'SM_Parlor_Candelabra_Arms', 572.7, cy, 155, 'MI_Brass', P, unreal.Rotator(roll=0, pitch=0, yaw=90))
    else:
        cyl('Mantel_Candelabra_%s' % nm, 572, cy, 155, 180, 5, 'MI_Brass', P)
        box('Mantel_Candelabra_%s_Arm' % nm, 571, cy - 11, 178, 573, cy + 11, 180, 'MI_Brass', P)
    for k, burn in ((-10, 1.0), (0, 0.88), (10, 0.95)):
        tip = 192.0
        if CANDELABRA:
            tip = 180 + 12 * burn
            prop('Mantel_Cup_%s_%d' % (nm, k), 'SM_Parlor_Candle_Cup', 572, cy + k, 177, 'MI_Brass', P)
            prop('Mantel_Candle_%s_%d' % (nm, k), 'SM_Parlor_Candle_Taper', 572, cy + k, 180, 'MI_Linen_Ivory', P, scale=(1.0, 1.0, burn))
        else:
            cyl('Mantel_Candle_%s_%d' % (nm, k), 572, cy + k, 180, 192, 2, 'MI_Linen_Ivory', P)
        cyl('Mantel_Flame_%s_%d' % (nm, k), 572, cy + k, tip + 0.3, tip + 3.0, 1.2, 'MI_Candle_Flame', P, shadow=False, mesh=SPH)
DESK_LAMP_DEFERRED = True
box('Sconce_Plate', -84, -400, 172, -76, -398, 188, 'MI_Brass', P); cyl('Sconce_Shade', -80, -392, 172, 188, 12, 'MI_Lampshade_Cream', P, shadow=False)
for nm, x in (('W', -200), ('E', 200)):
    box('Lantern_%s' % nm, x - 10, 431, 215, x + 10, 446, 250, 'MI_Iron_Black', P); box('Lantern_%s_Glass' % nm, x - 7, 446, 220, x + 7, 447, 245, 'MI_Lampshade_Cream', P, shadow=False)
cyl('Hurricane_Base', 250, 670, 75, 80, 12, 'MI_Brass', T); cyl('Hurricane_Flame', 250, 670, 84, 88, 1.5, 'MI_Candle_Flame', T, shadow=False, mesh=SPH)
box('Painting_Frame', -600, 140, 135, -597, 260, 225, 'MI_Brass', P); box('Painting_Canvas', -597, 146, 141, -596.5, 254, 219, 'MI_Sea_Night', P, shadow=False)
BOOKCASE = box('Bookcase', -450, -400, 0, -210, -365, 220, 'MI_Walnut_Dark', P, collide=True)

# ---------- 2b. furniture built from parts; the greybox boxes stay as invisible collision ----------
F = 'Dressing/Furniture'
def hide(label):
    a = actors.get(label)
    if a:
        a.static_mesh_component.set_editor_property('visible', False)
        a.static_mesh_component.set_editor_property('cast_shadow', False)
def legs(name, x0, y0, x1, y1, h, t, m='MI_Walnut_Dark', inset=3):
    for i, (lx, ly) in enumerate(((x0 + inset, y0 + inset), (x1 - inset - t, y0 + inset), (x0 + inset, y1 - inset - t), (x1 - inset - t, y1 - inset - t))):
        box('%s_Leg_%d' % (name, i), lx, ly, 0, lx + t, ly + t, h, m, F)
for l in ['Sofa', 'Armchair_N', 'Armchair_S', 'CoffeeTable', 'CardTable', 'DrinksTrolley', 'WritingDesk', 'Terrace_Table'] + ['CardChair_%d' % i for i in range(4)]:
    hide(l)
# Free Fab furniture (tools/unreal/setup_fab_props.py wires its materials; docs/CREDITS.md lists sources).
# fab() scales a mesh to a target height, stands it on z0 and centres it on (x, y). Returns None when
# the asset is not installed, so each use falls back to the built-from-boxes version.
FAB = '/Game/Fab/'
def fab(label, asset, x, y, height, yaw, z0=0.0, folder=F, shadow=True):
    sm = unreal.load_asset(FAB + asset)
    if sm is None:
        warn.append('fab missing ' + asset.split('/')[-1])
        return None
    s = height / max(sm.get_bounds().box_extent.z * 2, 0.0001)
    a = eas.spawn_actor_from_object(sm, unreal.Vector(x, y, z0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    o, e = a.get_actor_bounds(False)
    a.set_actor_location(unreal.Vector(2 * x - o.x, 2 * y - o.y, 2 * z0 - (o.z - e.z)), False, False)
    a.set_actor_label(label); a.set_folder_path(folder)
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.static_mesh_component.set_editor_property('cast_shadow', shadow)
    made[0] += 1
    return a
ARMCHAIR = 'Mid-Century_Modern_Armchair/Couch'
LOUNGER = 'Bovenkamp_vintage_chair_1950s/Bovenkamp'
V = 'MI_Velvet_Ultramarine'
# Sofa, low and long, facing the fireplace (east)
if not fab('Sofa', 'Vintage_Retro_Sofa/Armchair_Long', 325, 0, 84, YAW_SOFA):
    legs('Sofa', 280, -110, 370, 110, 18, 5)
    box('Sofa_Base', 280, -110, 18, 370, 110, 30, V, F); box('Sofa_Seat', 298, -94, 30, 370, 94, 44, V, F)
    box('Sofa_Back', 280, -110, 30, 298, 110, 80, V, F); box('Sofa_Arm_N', 298, -110, 30, 370, -94, 60, V, F); box('Sofa_Arm_S', 298, 94, 30, 370, 110, 60, V, F)
# Armchairs, cream linen, turned toward the coffee table
for nm, y0, y1, back_lo in (('N', -260, -170, True), ('S', 170, 260, False)):
    LN = 'MI_Linen_Ivory'
    if fab('Armchair_' + nm, ARMCHAIR, 465, (y0 + y1) / 2.0, 80, YAW_ARMCHAIR + (90 if back_lo else -90)):
        continue
    legs('Armchair_' + nm, 420, y0, 510, y1, 18, 5)
    box('Armchair_%s_Base' % nm, 420, y0, 18, 510, y1, 30, LN, F)
    by0, by1 = (y0, y0 + 16) if back_lo else (y1 - 16, y1)
    sy0, sy1 = (y0 + 16, y1) if back_lo else (y0, y1 - 16)
    box('Armchair_%s_Back' % nm, 420, by0, 30, 510, by1, 85, LN, F)
    box('Armchair_%s_Seat' % nm, 434, sy0, 30, 496, sy1, 44, LN, F)
    box('Armchair_%s_Arm_W' % nm, 420, sy0, 30, 434, sy1, 62, LN, F); box('Armchair_%s_Arm_E' % nm, 496, sy0, 30, 510, sy1, 62, LN, F)
# Coffee table, 80 x 120 and 42 high, its long side toward the sofa: a rounded marble top on a brass band,
# walnut apron, tapered legs in brass ferrules. (The Fab marble table in the project is too ornate and heavy,
# docs/CREDITS.md, so it is not used.) The old boxes are the fallback.
if have('SM_Parlor_CoffeeTop', 'SM_Parlor_CoffeeApron', 'SM_Parlor_Leg_Taper'):
    props_made.append('coffee table')
    for i, (lx, ly) in enumerate(((419, -51), (481, -51), (419, 51), (481, 51))):
        prop('CoffeeTable_Leg_%d' % i, 'SM_Parlor_Leg_Taper', lx, ly, 0, 'MI_Walnut_Dark', F, scale=(1.0, 1.0, 3.5))
        cyl('CoffeeTable_Ferrule_%d' % i, lx, ly, 0, 2.6, 3.1, 'MI_Brass', F, shadow=False)
    prop('CoffeeTable_Frame', 'SM_Parlor_CoffeeApron', 450, 0, 34, 'MI_Walnut_Dark', F)
    prop('CoffeeTable_Band', 'SM_Parlor_CoffeeTop', 450, 0, 38.4, 'MI_Brass', F, scale=(0.985, 0.99, 0.5))
    prop('CoffeeTable_Top', 'SM_Parlor_CoffeeTop', 450, 0, 39.6, 'MI_Marble_White', F)
else:
    props_boxes.append('coffee table')
    legs('CoffeeTable', 410, -60, 490, 60, 36, 5)
    box('CoffeeTable_Frame', 412, -58, 34, 488, 58, 39, 'MI_Walnut_Dark', F); box('CoffeeTable_Top', 410, -60, 39, 490, 60, 42, 'MI_Marble_White', F)
# Card table and four chairs
if not fab('CardTable_Fab', 'Megascans/3D/Wooden_Table_uc1kebzfa/Raw/uc1kebzfa_tier_0/StaticMeshes/uc1kebzfa_tier_0', -280, -80, 74, YAW_CARDTABLE):
    legs('CardTable', -330, -130, -230, -30, 68, 6)
    box('CardTable_Top', -330, -130, 68, -230, -30, 74, 'MI_Walnut_Dark', F)
for k, (cx, cy, bx, by) in enumerate([(-280, -170, 0, -1), (-280, 10, 0, 1), (-370, -80, -1, 0), (-190, -80, 1, 0)]):
    nm = 'CardChair_%d' % k
    if fab(nm, 'Megascans/3D/Wooden_Chair_uknjbb2bw/Medium/uknjbb2bw_tier_2/StaticMeshes/uknjbb2bw_tier_2', cx, cy, 86, YAW_CHAIR + math.degrees(math.atan2(-by, -bx))):
        continue
    legs(nm, cx - 22, cy - 22, cx + 22, cy + 22, 43, 4, inset=1)
    box(nm + '_Seat', cx - 22, cy - 22, 43, cx + 22, cy + 22, 47, 'MI_Linen_Ivory', F)
    if bx:
        x0 = cx + bx * 22 - (4 if bx > 0 else 0)
        box(nm + '_Back', x0, cy - 22, 47, x0 + 4, cy + 22, 90, 'MI_Walnut_Dark', F)
    else:
        y0 = cy + by * 22 - (4 if by > 0 else 0)
        box(nm + '_Back', cx - 22, y0, 47, cx + 22, y0 + 4, 90, 'MI_Walnut_Dark', F)
# The radio's cabinet against the west wall (D15: the radiogram became a 1940s valve radio on a cabinet), 120 wide
# and 90 high like the greybox 'Radiogram', which stays as the collider. Walnut, rounded front corners, four
# tapered legs in brass ferrules, an overhanging top, two plain doors with brass pulls. The radio itself is the
# Fab set, placed further down: on this cabinet when it is modelled, on the writing desk as before when it is not.
RX = -555.0                                    # the cabinet's front face
CABINET = have('SM_Parlor_Cabinet_Body', 'SM_Parlor_Cabinet_Lid', 'SM_Parlor_Leg_Taper', 'SM_Parlor_Knob')
if CABINET:
    props_made.append('radio cabinet')
    hide('Radiogram')
    for i, (lx, ly) in enumerate(((-593, 9), (-562, 9), (-593, 111), (-562, 111))):
        prop('RadioCabinet_Leg_%d' % i, 'SM_Parlor_Leg_Taper', lx, ly, 0, 'MI_Walnut_Dark', F, scale=(1.0, 1.0, 1.7))
        cyl('RadioCabinet_Ferrule_%d' % i, lx, ly, 0, 2.4, 3.1, 'MI_Brass', F, shadow=False)
    prop('RadioCabinet_Body', 'SM_Parlor_Cabinet_Body', -599, 60, 16, 'MI_Walnut_Dark', F)
    prop('RadioCabinet_Top', 'SM_Parlor_Cabinet_Lid', -599.5, 60, 86.5, 'MI_Walnut_Dark', F)
    for nm, y0, y1, py in (('N', 9, 59.6, 55), ('S', 60.4, 111, 65)):
        box('RadioCabinet_Door_' + nm, RX, y0, 21, RX + 0.7, y1, 82, 'MI_Walnut_Dark', F, shadow=False)
        # a pull is turned about its own z axis; pitched a quarter turn down, that axis points into the room (+x)
        prop('RadioCabinet_Pull_' + nm, 'SM_Parlor_Knob', RX + 0.7, py, 54, 'MI_Brass', F, unreal.Rotator(roll=0, pitch=-90, yaw=0), (0.8, 0.8, 1.0), shadow=False)
else:
    props_boxes.append('radio cabinet')
    g = actors.get('Radiogram')
    if g:                                      # a run without the meshes after a run with them: show the box again
        g.static_mesh_component.set_editor_property('visible', True); g.static_mesh_component.set_editor_property('cast_shadow', True)
    box('Radiogram_Grille', -555, 8, 18, -554.4, 112, 58, 'MI_Linen_Ivory', F, shadow=False)
    box('Radiogram_Dial', -555, 50, 66, -554.5, 70, 72, 'MI_Lampshade_Cream', P, shadow=False)
# Drinks trolley: brass frame, two smoked-glass tiers, ice bucket and decanters
if not fab('Trolley', 'Modern_Serving_Cart/Cart', -80, -355, TROLLEY_H, YAW_CART):
    legs('Trolley', -120, -380, -40, -330, 85, 2, 'MI_Brass', inset=0)
    box('Trolley_Tier_Low', -120, -380, 28, -40, -330, 30, 'MI_Mirror_Smoked', F); box('Trolley_Tier_Top', -120, -380, 78, -40, -330, 80, 'MI_Mirror_Smoked', F)
cyl('Trolley_IceBucket', -60, -355, 80, 98, 16, 'MI_Brass', F)
for i, x in enumerate((-105, -90)):
    if not fab('Trolley_Decanter_%d' % i, 'Faceted_Glass_Decanter_with_Stopper/Decanter', x, -352, 27, i * 40, DECANTER_Z, F):
        cyl('Trolley_Decanter_%d' % i, x, -352, 80, 100, 9, 'MI_Mirror_Smoked', F); cyl('Trolley_Stopper_%d' % i, x, -352, 100, 106, 4, 'MI_Mirror_Smoked', F, mesh=SPH)
# Writing desk
if not fab('WritingDesk_Fab', 'Antique_Desk/model', 170, -366, DESK_H, YAW_DESK):
    legs('WritingDesk', 100, -400, 240, -340, 60, 5)
    box('WritingDesk_Drawers', 102, -398, 60, 238, -342, 72, 'MI_Walnut_Dark', F); box('WritingDesk_Top', 100, -400, 72, 240, -340, 76, 'MI_Walnut_Dark', F)
    box('WritingDesk_Blotter', 140, -392, 76, 200, -352, 76.4, 'MI_Baize_Green', F, shadow=False)
# Terrace table: white iron pedestal, marble top
cyl('TerraceTable_Base', 250, 670, 0, 3, 50, 'MI_Iron_White', F); cyl('TerraceTable_Stem', 250, 670, 3, 72, 8, 'MI_Iron_White', F)
box('TerraceTable_Top', 200, 620, 72, 300, 720, 75, 'MI_Marble_White', F)

# Loungers, desk lamp, radio and candelabra from Fab
fab('Lounger_Parlor', LOUNGER, -470, 250, 76, YAW_LOUNGER - 45)
fab('Lounger_Terrace', LOUNGER, 120, 640, 76, YAW_LOUNGER + 15)
if not fab('DeskLamp', 'Vintage_desk_lamp/desk_lamp1', 170, -372, 38, YAW_LAMP, 76, P):
    cyl('DeskLamp_Stem', 170, -370, 76, 100, 3, 'MI_Brass', P); cyl('DeskLamp_Shade', 170, -370, 98, 116, 20, 'MI_Lampshade_Cream', P, shadow=False)
RADIO_ON_CABINET = CABINET and globals().get('RADIO_ON_CABINET', True)
if RADIO_ON_CABINET:
    fab('Radio', 'Vintage_Mid_Century_Wooden_Radio_-_Game_Ready_PBR/radio/StaticMeshes/radio', -577, 84, 30, YAW_RADIO, 90, P)
else:
    fab('Radio', 'Vintage_Mid_Century_Wooden_Radio_-_Game_Ready_PBR/radio/StaticMeshes/radio', 118, -372, 30, YAW_RADIO, 76, P)
# Bookcases and the mantel clock from Fab; the plain box stays as the invisible collider
cases = [fab('Bookcase_Fab_%d' % i, 'Antique_Bookcase/sm_bookcase', bx, -374, 215, YAW_BOOKCASE) for i, bx in enumerate((-414, -330, -246))]
if all(cases):
    BOOKCASE.static_mesh_component.set_editor_property('visible', False); BOOKCASE.static_mesh_component.set_editor_property('cast_shadow', False)
    # Books: find each shelf by tracing down through the case, then stand a row of leather books on it
    BOOKCASE.static_mesh_component.set_collision_profile_name('NoCollision'); BOOKCASE.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    books = [unreal.load_asset(FAB + 'Leather_Books/SM_Book_%d' % k) for k in range(1, 9)]
    rnd = random.Random(1962)
    ew = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for ci, (case, bx) in enumerate(zip(cases, (-414, -330, -246))):
        case.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
        o, e = case.get_actor_bounds(False)
        shelves, z = [], 200.0
        for _ in range(12):
            hit = unreal.SystemLibrary.line_trace_single(ew, unreal.Vector(bx, BOOK_Y, z), unreal.Vector(bx, BOOK_Y, 1.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
            if not hit:
                break
            hz = hit.to_tuple()[4].z
            if hz < 185:
                shelves.append(hz)
            z = hz - 1.0
        case.static_mesh_component.set_collision_profile_name('NoCollision'); case.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        warn.append('note: bookcase %d shelves %s' % (ci, [round(v) for v in shelves]))
        if not all(books):
            continue
        half = e.x - 9.0
        for si, sz in enumerate(shelves):
            x = bx - half + rnd.uniform(0, 4)
            stop = bx + half - (0 if rnd.random() < 0.6 else rnd.uniform(8, 26))
            nb = 0
            while x + 6 < stop:
                b = rnd.choice(books)
                sc = rnd.uniform(0.95, 1.2)
                a = eas.spawn_actor_from_object(b, unreal.Vector(x + 2.5 * sc, BOOK_Y, sz + 0.1), unreal.Rotator(roll=0, pitch=0, yaw=YAW_BOOK))
                a.set_actor_scale3d(unreal.Vector(sc, 1.0, sc))
                a.set_actor_label('Book_%d_%d_%d' % (ci, si, nb)); a.set_folder_path('Dressing/Books')
                a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                a.static_mesh_component.set_editor_property('cast_shadow', False)
                made[0] += 1; nb += 1
                x += 5.2 * sc
if not fab('Mantel_Clock', 'Antique_Mantel_Clock/ClockOpen_low', 572, 0, 38, YAW_MANTELCLOCK, 155, P):
    box('Mantel_Clock', 565, -15, 155, 580, 15, 195, 'MI_Walnut_Dark', P); cyl('Mantel_Clock_Face', 564.6, 0, 170, 190, 20, 'MI_Brass', P, shadow=False, mesh=SPH)
fab('Candelabra_Radiogram', 'Candlestick___Chandelier___Candle_Holder/Object002', -575, 30, 42, 90, 62, P)
# ---------- 2c. plants and fruit from Megascans (skipped quietly if not installed yet) ----------
random.seed(1962)
G = 'Dressing/Plants'
def place(label, asset_path, loc, rot, scale=1.0, folder=G, shadow=True):
    sm = unreal.load_asset(asset_path)
    if sm is None:
        warn.append('missing ' + asset_path.split('/')[-1])
        return None
    a = eas.spawn_actor_from_object(sm, unreal.Vector(*loc), rot)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_actor_label(label); a.set_folder_path(folder)
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.static_mesh_component.set_editor_property('cast_shadow', shadow)
    made[0] += 1
    return a
LEMON = '/Game/Fab/Megascans/3D/Lemon_th5jddwva/Medium/th5jddwva_tier_2/StaticMeshes/th5jddwva_tier_2'
IVY = '/Game/Fab/Megascans/Plants/English_Ivy_rkEit/Medium/rkEit_tier_2/StaticMeshes/SM_rkEit_Var'
# Bowl of lemons on the coffee table (no cut flowers in the parlor: tuberose is a clue elsewhere)
cyl('LemonBowl', 450, -25, 42, 47, 30, 'MI_Majolica_Blue', P); cyl('LemonBowl_Foot', 450, -25, 42, 43, 14, 'MI_Majolica_Yellow', P)
for i in range(7):
    ang = i * 60.0
    r = 0 if i == 6 else 8.5
    place('Lemon_%d' % i, LEMON, (450 + r * math.cos(math.radians(ang)), -25 + r * math.sin(math.radians(ang)), 50 if i < 6 else 55),
          unreal.Rotator(roll=random.uniform(0, 360), pitch=random.uniform(-40, 40), yaw=random.uniform(0, 360)), 1.0, P)
# Climber on the study's outside wall, west of the study doors (stand-in for the bougainvillea)
k = 0
for x in range(655, 915, 55):
    for z in range(30, 340, 62):
        if random.random() < 0.18:
            continue
        rot = unreal.MathLibrary.compose_rotators(unreal.Rotator(roll=0, pitch=0, yaw=random.uniform(0, 360)), unreal.Rotator(roll=90, pitch=0, yaw=0))
        place('Climber_%d' % k, IVY + 'ABCDEFGHIJ'[k % 10], (x + random.uniform(-15, 15), 431, z + random.uniform(-15, 15)), rot, random.uniform(1.0, 1.5))
        k += 1

# Longcase clock (Megascans Historic Mansion) on the north wall: the room's timekeeper
fab('Longcase_Clock', 'Megascans/3D/Historic_Mansion_Decorative_Clock_Mixed_Old_ybmjahx/Medium/SM_ybmjahx_tier_2/StaticMeshes/SM_ybmjahx_tier_2', 330, -383, 205, YAW_CLOCK, 0, P)
# Terrace pots: Megascans ceramic pot with a dry Mediterranean bush (Project Nature)
POT = 'Megascans/3D/Ceramic_Flower_Pot_uirgdihiw/Medium/uirgdihiw_tier_2/StaticMeshes/uirgdihiw_tier_2'
for k, (px, py) in enumerate(TERRACE_POTS):
    if fab('Pot_%d' % k, POT, px, py, 34, k * 70, 0, G):
        b = unreal.load_asset('/Game/PN_mediterraneanPlants_II/Meshes/bush_02_0%d' % (2 + k % 2))
        if b:
            a = eas.spawn_actor_from_object(b, unreal.Vector(px, py, 30), unreal.Rotator(roll=0, pitch=0, yaw=k * 110))
            a.set_actor_scale3d(unreal.Vector(1.1, 1.1, 1.3)); a.set_actor_label('Pot_%d_Bush' % k); a.set_folder_path(G)
            a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); made[0] += 1
# Lemon walk (D15): no free lemon tree exists, so the planter carries free shrubs hung with Megascans lemons
SHRUB = '/Game/GV_FreeShrubsPack/Meshes/Shrubs/Wind/Shrub_%s/GV_Vol7_Shrub_%s_full_type1'
for k, y in enumerate(range(480, 900, 100)):
    letter = LEMON_SHRUBS[k % len(LEMON_SHRUBS)]
    sm = unreal.load_asset(SHRUB % (letter, letter))
    if sm is None:
        warn.append('shrub missing ' + letter); continue
    ext = sm.get_bounds().box_extent
    sc = LEMON_TREE_H / max(ext.z * 2, 1.0)
    t = place('LemonTree_%d' % k, SHRUB % (letter, letter), (1368, y, 116), unreal.Rotator(roll=0, pitch=0, yaw=k * 77.0), sc)
    rad = min(ext.x, ext.y) * sc * 0.7
    for j in range(7):
        ang = random.uniform(0, 6.283); r = rad * random.uniform(0.55, 0.95)
        place('LemonTree_%d_Fruit_%d' % (k, j), LEMON, (1368 + r * math.cos(ang), y + r * math.sin(ang), 116 + LEMON_TREE_H * random.uniform(0.35, 0.8)),
              unreal.Rotator(roll=random.uniform(0, 360), pitch=random.uniform(-30, 30), yaw=random.uniform(0, 360)), 1.15, shadow=False)
# Real candle flames (Vefects Candle VFX) in place of the glowing beads, when the pack is installed
NS = unreal.load_asset('/Game/Vefects/Candle_VFX/VFX/Candle_Flames/Particles/NS_Candle_Flame_01')
if NS:
    for a in eas.get_all_level_actors():
        if str(a.get_folder_path()).startswith('Dressing') and 'Flame' in a.get_actor_label() and isinstance(a, unreal.StaticMeshActor):
            o, e = a.get_actor_bounds(False)
            fx = eas.spawn_actor_from_object(NS, unreal.Vector(o.x, o.y, o.z - e.z))
            fx.set_actor_scale3d(unreal.Vector(FLAME_SCALE, FLAME_SCALE, FLAME_SCALE))
            fx.set_actor_label(a.get_actor_label() + '_VFX'); fx.set_folder_path(a.get_folder_path())
            a.static_mesh_component.set_editor_property('visible', False); made[0] += 1
# ---------- 3. lighting, Look A, night ----------
L = 'Lighting'
def setp(obj, **kw):
    for k, v in kw.items():
        try:
            obj.set_editor_property(k, v)
        except Exception as e:
            warn.append('%s.%s: %s' % (type(obj).__name__, k, str(e)[:60]))

moon = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(roll=0, pitch=-28, yaw=-115))
moon.set_actor_label('Moon'); moon.set_folder_path(L)
mc = moon.light_component
mc.set_intensity(MOON_LUX); mc.set_light_color(unreal.LinearColor(0.62, 0.75, 1.0, 1.0))
setp(mc, atmosphere_sun_light=True, light_source_angle=0.6, volumetric_scattering_intensity=1.0)
sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 800))
sky.set_actor_label('SkyLight'); sky.set_folder_path(L)
setp(sky.light_component, real_time_capture=True)
sky.light_component.set_intensity(SKY_INTENSITY)
atmo = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
atmo.set_actor_label('SkyAtmosphere'); atmo.set_folder_path(L)
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -200))
fog.set_actor_label('HeightFog'); fog.set_folder_path(L)
setp(fog.component, fog_density=0.008, fog_height_falloff=0.2, volumetric_fog=True, volumetric_fog_scattering_distribution=0.3)

def lamp(label, x, y, z, cd, radius, kelvin, src, shadows, aim=None, cone=None):
    # aim (pitch, yaw) makes it a spot light: the light a shade lets out one way. cone is (inner, outer) half angles.
    if aim:
        l = eas.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=aim[0], yaw=aim[1]))
        c = l.light_component
    else:
        l = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
        c = l.point_light_component
    l.set_actor_label(label); l.set_folder_path(L)
    setp(c, intensity_units=unreal.LightUnits.CANDELAS)
    c.set_intensity(cd * LAMP_SCALE); c.set_attenuation_radius(radius)
    setp(c, use_temperature=True, temperature=kelvin, source_radius=src, cast_shadows=shadows)
    if aim:
        setp(c, inner_cone_angle=cone[0], outer_cone_angle=cone[1])
    return l
# A bare point light inside a shade is not a shaded lamp: at 45 cm it put 200 lux on the corner's plaster, thirty
# times what reaches a face on the sofa, and the wall burned out at the room's locked exposure (Jacob's play test,
# D52). So each shaded lamp is two lights. The KEY keeps the lamp's old name and its shadows: a wide spot that
# throws the lamp's light into the room, where the faces are, and none on the wall behind it. The GLOW is a small
# shadowless point that warms the wall beside the shade and stays under the burn-out line. Numbers: values file.
# tests/rooms/test_exposure.py works out the brightest plaster and the three faces from what is placed here.
for _name, _x, _y, _z, _radius, _src in (('Lamp_NE', 555, -345, 140, 900, 8), ('Lamp_SW', -545, 345, 140, 900, 8)):
    _cd, _pitch, _yaw = LAMP_KEYS[_name]
    lamp(_name, _x, _y, _z, _cd, _radius, 2700, _src, True, aim=(_pitch, _yaw), cone=LAMP_KEY_CONE)
    lamp(_name + '_Glow', _x, _y, _z, LAMP_GLOW_CD, 300, 2700, _src, False)
lamp('Candle_CardTable', -280, -80, 97, 8, 350, 1900, 1, True)
# the banker's lamp has a metal shade: its light goes down onto the desk and leans away from the wall 30 cm behind it
lamp('Lamp_Desk', 170, -370, 104, DESK_LAMP_CD, 450, 2700, 3, False, aim=DESK_LAMP_AIM, cone=DESK_LAMP_CONE)
# the sconce: its key leaves the wall for the drinks trolley and Enzo's shoulder; its glow sits just in front of the shade
lamp('Sconce_Trolley', -80, -388, 180, SCONCE_KEY_CD, 500, 2700, 5, False, aim=SCONCE_AIM, cone=SCONCE_CONE)
lamp('Sconce_Trolley_Glow', -80, -378, 180, SCONCE_GLOW_CD, 200, 2700, 3, False)
lamp('Candles_Mantel_N', 566, -90, 197, 6, 300, 1900, 2, False)
lamp('Candles_Mantel_S', 566, 90, 197, 6, 300, 1900, 2, False)
# the radio is on: a small glow at its dial, in front of the set wherever it stands
if RADIO_ON_CABINET:
    lamp('Radiogram_Dial_Light', -560, 84, 104, 1.5, 150, 2200, 2, False)
else:
    lamp('Radiogram_Dial_Light', -548, 60, 70, 1.5, 150, 2200, 2, False)
# the lantern lights stand 32 cm off the terrace wall (they were 25 cm off it, and the plaster behind them burned)
lamp('Lantern_W_Light', -200, LANTERN_LIGHT_Y, 232, 2.86, 600, 2700, 5, False)   # 2.0 in the level: at 3.5 the wall beside the lantern was a white patch (PC, 2026-12-21)
lamp('Lantern_E_Light', 200, LANTERN_LIGHT_Y, 232, 2.86, 600, 2700, 5, False)
lamp('Candle_Terrace', 250, 670, 92, 6, 400, 1900, 1, True)
# No light east of x = 630: the lemon walk and study doors are moonlit only (the story needs it).

def ppv(label, loc, scale, unbound, bias, priority):
    v = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(*loc))
    v.set_actor_label(label); v.set_folder_path(L)
    v.set_actor_scale3d(unreal.Vector(*scale))
    setp(v, unbound=unbound, blend_radius=150.0, priority=priority)
    s = v.settings
    setp(s, override_auto_exposure_method=True, auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,
         override_auto_exposure_bias=True, auto_exposure_bias=bias,
         override_auto_exposure_apply_physical_camera_exposure=True, auto_exposure_apply_physical_camera_exposure=False)
    return v, s
g, s = ppv('PPV_Global', (0, 0, 0), (1, 1, 1), True, EXPOSURE_TERRACE, 0.0)
setp(s, override_bloom_intensity=True, bloom_intensity=BLOOM, override_bloom_threshold=True, bloom_threshold=-1.0,
     override_film_slope=True, film_slope=0.85, override_film_toe=True, film_toe=0.5, override_film_shoulder=True, film_shoulder=0.35,
     override_color_saturation=True, color_saturation=unreal.Vector4(1.10, 1.10, 1.10, 1.0),
     override_color_gain_shadows=True, color_gain_shadows=unreal.Vector4(0.94, 0.96, 1.08, 1.0),
     override_color_gain_highlights=True, color_gain_highlights=unreal.Vector4(1.05, 1.00, 0.92, 1.0),
     override_film_grain_intensity=True, film_grain_intensity=0.25,
     override_vignette_intensity=True, vignette_intensity=0.35,
     override_scene_fringe_intensity=True, scene_fringe_intensity=0.0,
     override_motion_blur_amount=True, motion_blur_amount=0.0,
     override_white_temp=True, white_temp=WHITE_TEMP)
g.set_editor_property('settings', s)
# PostProcessVolume's default brush is a 200 cm cube centred on the actor
p, s = ppv('PPV_Parlor', (0, 0, 200), (6.0, 4.0, 2.0), False, EXPOSURE_PARLOR, 1.0)
p.set_editor_property('settings', s)

les.save_current_level()
json.dumps({'dressing_pieces': made[0], 'balusters': n, 'props_modelled': props_made, 'props_still_boxes': props_boxes, 'warnings': warn})
