# M5: THE STUDY, AS IT STANDS IN THE LEVEL (docs/ROOMS.md section 3, docs/CASE.md, docs/EVIDENCE.md).
# One script. It is the one the PC session ran in the editor to build the room; the rooms thread's earlier
# reference version (a different layout, never built) was folded into it on 2026-12-20 and is in Git history.
# Builds the room north of the study's French doors, the desk scene, the body under its sheet (D23) and the
# seven study clues (C05 to C11) as examinable evidence.
# Run: dress_parlor_values.py + study_values.py + this file, through unreal-mcp execute_python, after
# dress_parlor.py (it needs the dressed study doors). It stands alone: it does not use villa_kit.py.
# Folders: Study/... and StudyEvidence. Idempotent: rerunning deletes those folders and rebuilds.
# Units cm, +X east, +Y south, +Z up. Interior: x 630..1400 (7.7 m), y -200..400 (6.0 m), z 0..400.
#
# NOT YET IN THE LEVEL (added in the merge, appears on the next run): section 1b, the hall door standing
# open on a dark backing for the opening at 23:00 (D22), and the north skirting now stops either side of that
# door (it ran across the doorway). Everything else is what the level holds.
#
# The written case follows this room (D34): the cheque book (C09) on the side table, the cufflink (C06) at the
# foot of the desk, the carbon copy (C08) loose on the desk.
# The body is under a linen sheet (D23): free assets hold no convincing dead man, and a covered shape with
# the red scarf trailing out reads better than a posed mannequin.
import json, math, random, os

M = '/Game/Nocturne/Materials/'
FAB = '/Game/Fab/'
I = '/Game/InspectionSystemPro/'
E = '/Game/Nocturne/Data/Evidence/'
PROPS = '/Game/Nocturne/Props/Study'
REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
OBJ_DIR = globals().get('OBJ_DIR') or os.path.join(REPO, 'art', 'meshes')
TEX_SRC = globals().get('TEX_SRC') or os.path.join(REPO, 'art', 'textures')
CUBE = unreal.load_asset('/Game/LevelPrototyping/Meshes/SM_Cube')
CYL = unreal.load_asset('/Engine/BasicShapes/Cylinder')
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
out = {'warn': [], 'fab_used': []}
H = 400.0
X0, X1, Y0, Y1 = 630.0, 1430.0, -230.0, 430.0     # outer footprint; inner faces at 630, 1400, -200, 400
DX, DY = 1010.0, 60.0                             # desk centre
DESK_H = 78.0

for a in eas.get_all_level_actors():
    if str(a.get_folder_path()).split('/')[0] in ('Study', 'StudyEvidence'):
        eas.destroy_actor(a)

def mat(name):
    ms = M + name + '_MS'
    return unreal.load_asset(ms) if eal.does_asset_exist(ms) else unreal.load_asset(M + name)

def tint_mi(name, rgb, rough, metal=0.0, two_sided=False, spec=0.5):
    path = M + name
    if not eal.does_asset_exist(path):
        at.create_asset(name, M[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi = unreal.load_asset(path)
    mi.set_editor_property('parent', unreal.load_asset(M + 'M_Nocturne_Base'))
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
    mel.set_material_instance_scalar_parameter_value(mi, 'Metallic', metal)
    mel.set_material_instance_scalar_parameter_value(mi, 'Specular', spec)
    if two_sided:
        o = mi.get_editor_property('base_property_overrides')
        o.set_editor_property('override_two_sided', True); o.set_editor_property('two_sided', True)
        mi.set_editor_property('base_property_overrides', o)
    mel.update_material_instance(mi)
    eal.save_asset(path)
    return mi

SILK = tint_mi('MI_Silk_Red', (0.55, 0.02, 0.03), 0.38, two_sided=True)
SHEET = tint_mi('MI_Sheet_Linen', (0.60, 0.58, 0.53), 0.9, two_sided=True)
GOLD = tint_mi('MI_Gold', (1.0, 0.72, 0.28), 0.25, metal=1.0)
GLASS = unreal.load_asset(FAB + 'Faceted_Glass_Decanter_with_Stopper/Cut_crystal') or mat('MI_Marble_White')

def box(label, x0, y0, z0, x1, y1, z1, m, folder='Study/Shell', collide=True, shadow=True, hidden=False):
    a = eas.spawn_actor_from_object(CUBE, unreal.Vector(min(x0, x1), min(y0, y1), min(z0, z1)))
    a.set_actor_scale3d(unreal.Vector(abs(x1 - x0) / 100.0, abs(y1 - y0) / 100.0, abs(z1 - z0) / 100.0))
    a.set_actor_label(label); a.set_folder_path(folder)
    c = a.static_mesh_component
    if m:
        c.set_material(0, m if not isinstance(m, str) else mat(m))
    c.set_editor_property('cast_shadow', shadow and not hidden)
    if not collide:
        c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if hidden:
        a.set_actor_hidden_in_game(True); c.set_editor_property('visible', False)
    return a

def cyl(label, x, y, z0, z1, dia, m, folder='Study/Furniture'):
    a = eas.spawn_actor_from_object(CYL, unreal.Vector(x, y, (z0 + z1) / 2.0))
    a.set_actor_scale3d(unreal.Vector(dia / 100.0, dia / 100.0, (z1 - z0) / 100.0))
    a.set_actor_label(label); a.set_folder_path(folder)
    a.static_mesh_component.set_material(0, m if not isinstance(m, str) else mat(m))
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a

def fab(label, asset, x, y, height, yaw, z0=0.0, folder='Study/Furniture'):
    sm = unreal.load_asset(FAB + asset)
    if sm is None:
        out['warn'].append('fab missing ' + asset); return None
    s = height / max(sm.get_bounds().box_extent.z * 2, 0.0001)
    a = eas.spawn_actor_from_object(sm, unreal.Vector(x, y, z0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    o, e = a.get_actor_bounds(False)
    a.set_actor_location(unreal.Vector(2 * x - o.x, 2 * y - o.y, 2 * z0 - (o.z - e.z)), False, False)
    a.set_actor_label(label); a.set_folder_path(folder)
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    out['fab_used'].append(label)
    return a

# ---------- 1. the room ----------
box('Study_Floor', X0, Y0, -20, X1, Y1, 0, 'MI_Terracotta')
box('Study_Ceiling', X0, Y0, H, X1, Y1, H + 20, 'MI_Plaster_White')
box('Study_Wall_N', X0, Y0, 0, X1, Y0 + 30, H, 'MI_Plaster_White')
box('Study_Wall_East', X1 - 30, Y0, 0, X1, Y1, H, 'MI_Plaster_White')
box('Study_Wall_WestFace', 630, -200, 0, 632, 400, H, 'MI_Plaster_White', collide=False)   # the parlor's east wall, seen from here
for i, x in enumerate((830, 1015, 1200)):
    box('Study_Beam_%d' % i, x - 10, -200, 375, x + 10, 400, 400, 'MI_Walnut_Dark', collide=False)
# The hall door, locked by Enzo at 23:10 (he keeps the key): a closed walnut door in the north wall
hall_door = box('Study_HallDoor', 700, -200, 0, 820, -195, 220, 'MI_Walnut_Dark', collide=False)
box('Study_HallDoor_Arch_W', 690, -200, 0, 700, -193, 230, 'MI_Limestone_Honey', collide=False)
box('Study_HallDoor_Arch_E', 820, -200, 0, 830, -193, 230, 'MI_Limestone_Honey', collide=False)
box('Study_HallDoor_Arch_Top', 690, -200, 220, 830, -193, 230, 'MI_Limestone_Honey', collide=False)
knob = cyl('Study_HallDoor_Knob', 810, -192, 97, 103, 6, 'MI_Brass', 'Study/Shell')
# 1b. The same door at 23:00, when the three guests come in by it (D22, docs/CAMERA.md shots A7 and B): it
# stands open onto a dark backing, because the hall is not built. Tagged like the French doors: the game hides
# STUDY_HALL_SHUT and shows STUDY_HALL_OPEN for the opening, and puts them back at 23:10 and for all of play.
hall_door.tags = ['STUDY_HALL_SHUT']; knob.tags = ['STUDY_HALL_SHUT']
box('Study_HallDoor_Dark', 700, -200, 0, 820, -199.6, 220, 'MI_Soot_Black', collide=False, shadow=False)   # behind the shut door, unseen until it opens
hall_leaf = box('Study_HallDoor_OpenLeaf', 700, -195, 0, 704, -75, 220, 'MI_Walnut_Dark', 'Study/Doors', collide=False)   # swung in against the west jamb
hall_leaf.tags = ['STUDY_HALL_OPEN']; hall_leaf.set_actor_hidden_in_game(True)
# Skirting
for nm, (a0, b0, a1, b1) in {'N_W': (630, -200, 690, -197), 'N': (830, -200, 1400, -197), 'E': (1397, -200, 1400, 400), 'W': (632, -200, 635, 400)}.items():
    box('Study_Skirt_' + nm, a0, b0, 0, a1, b1, 12, 'MI_Walnut_Dark', collide=False, shadow=False)

# The French doors: shut until Lucia admits she left by them (reveal STUDY_OPEN, BP_NocturneGameMode.Reveal).
# Actors tagged STUDY_OPEN are removed by the reveal; actors tagged STUDY_OPEN_ON appear.
for a in eas.get_all_level_actors():
    if a.get_actor_label() in ('Door_Study_French_Closed', 'StudyDoor_Split'):
        a.tags = ['STUDY_OPEN']
for a in eas.get_all_level_actors():
    if a.get_actor_label().startswith('Arch_Study_'):          # the arch dressing must never stop the player's head
        a.static_mesh_component.set_collision_profile_name('NoCollision')
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        a.static_mesh_component.set_editor_property('can_character_step_up_on', unreal.CanBeCharacterBase.ECB_NO)
for nm, x0 in (('W', 930), ('E', 1086)):
    leaf = box('Study_DoorLeaf_' + nm, x0, 320, 0, x0 + 4, 400, 260, 'MI_Shutter_Green', 'Study/Doors', collide=False)
    leaf.tags = ['STUDY_OPEN_ON']; leaf.set_actor_hidden_in_game(True)

# ---------- 2. furniture ----------
F = 'Study/Furniture'
box('Study_Rug', 850, -60, 0, 1170, 330, 1, 'MI_Rug_Navy', F, collide=False, shadow=False)
desk = fab('Study_Desk', 'Antique_Desk/model', DX, DY, DESK_H, 180.0)
box('Study_Desk_Collider', DX - 77, DY - 31, 0, DX + 77, DY + 31, DESK_H, None, F, hidden=True)
fab('Study_Chair', 'Megascans/3D/Wooden_Chair_uknjbb2bw/Medium/uknjbb2bw_tier_2/StaticMeshes/uknjbb2bw_tier_2', DX, DY - 58, 86, globals().get('YAW_STUDY_CHAIR', 90.0))
fab('Study_Armchair', 'Mid-Century_Modern_Armchair/Couch', 1185, 190, 80, globals().get('YAW_STUDY_ARMCHAIR', 135.0))
box('Study_Armchair_Collider', 1140, 145, 0, 1230, 235, 60, None, F, hidden=True)
# Side table by the visitor's chair: walnut top on a brass stem
cyl('Study_SideTable_Top', 1110, 230, 52, 55, 46, 'MI_Walnut_Dark'); cyl('Study_SideTable_Stem', 1110, 230, 2, 52, 5, 'MI_Brass'); cyl('Study_SideTable_Foot', 1110, 230, 0, 2, 30, 'MI_Brass')
fab('Study_Lamp', 'Vintage_desk_lamp/desk_lamp1', DX - 62, DY - 14, 38, globals().get('YAW_STUDY_LAMP', 180.0), DESK_H)
fab('Study_Decanter', 'Faceted_Glass_Decanter_with_Stopper/Decanter', 1104, 236, 27, 20, 55)
fab('Study_Tree', 'Potted_Tree/PottedTree', 1345, 340, 190, 30)
fab('Study_Clock', 'Megascans/3D/Historic_Mansion_Decorative_Clock_Mixed_Old_ybmjahx/Medium/SM_ybmjahx_tier_2/StaticMeshes/SM_ybmjahx_tier_2', 1378, 60, 205, -90)
# Bookcases along the north wall, filled with leather books
books = [unreal.load_asset(FAB + 'Leather_Books/SM_Book_%d' % k) for k in range(1, 9)]
rnd = random.Random(1962)
for ci, bx in enumerate((905, 989, 1073, 1157, 1241, 1325)):
    case = fab('Study_Bookcase_%d' % ci, 'Antique_Bookcase/sm_bookcase', bx, -174, 215, 0.0)
    if not case or not all(books):
        continue
    o, e = case.get_actor_bounds(False)
    half = e.x - 9.0
    for sz in (157.0, 109.0, 66.0, 19.0):
        x = bx - half + rnd.uniform(0, 4)
        stop = bx + half - (0 if rnd.random() < 0.6 else rnd.uniform(8, 26))
        n = 0
        while x + 6 < stop:
            b = rnd.choice(books); sc = rnd.uniform(0.95, 1.2)
            ext = b.get_bounds().box_extent
            ba = eas.spawn_actor_from_object(b, unreal.Vector(x, -172, sz), unreal.Rotator(roll=0, pitch=0, yaw=0))
            ba.set_actor_scale3d(unreal.Vector(sc, sc, sc))
            bo, be = ba.get_actor_bounds(False)
            ba.set_actor_location(unreal.Vector(x + be.x + (x - (bo.x - be.x)) - be.x, -172 + (-172 - bo.y), sz + (sz - (bo.z - be.z))), False, False)
            ba.set_actor_label('Study_Book_%d_%d_%d' % (ci, int(sz), n)); ba.set_folder_path('Study/Books')
            ba.static_mesh_component.set_collision_profile_name('NoCollision'); ba.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            ba.static_mesh_component.set_editor_property('cast_shadow', False)
            x += be.x * 2 + 0.3; n += 1
box('Study_Bookcase_Collider', 860, -200, 0, 1370, -150, 215, None, F, hidden=True)

# ---------- 3. light: one desk lamp, and the moon through the doors ----------
def setp(obj, **kw):
    for k, v in kw.items():
        obj.set_editor_property(k, v)
LS = globals().get('LAMP_SCALE', 0.7)
l = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(DX - 62, DY - 6, DESK_H + 34))
l.set_actor_label('Study_Lamp_Light'); l.set_folder_path('Study/Lighting')
c = l.point_light_component
setp(c, intensity_units=unreal.LightUnits.CANDELAS)
c.set_intensity(globals().get('STUDY_LAMP_CD', 11.0) * LS); c.set_attenuation_radius(700)
setp(c, use_temperature=True, temperature=2600.0, source_radius=5.0, cast_shadows=True)
# a faint glow from the hall light over the door, so the bookcases read
l2 = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(1150, 120, 330))
l2.set_actor_label('Study_Fill'); l2.set_folder_path('Study/Lighting')
c2 = l2.point_light_component
setp(c2, intensity_units=unreal.LightUnits.CANDELAS)
c2.set_intensity(globals().get('STUDY_FILL_CD', 5.0) * LS); c2.set_attenuation_radius(1100)
setp(c2, use_temperature=True, temperature=3000.0, source_radius=40.0, cast_shadows=False)
v = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(1015, 100, 200))
v.set_actor_label('PPV_Study'); v.set_folder_path('Study/Lighting'); v.set_actor_scale3d(unreal.Vector(3.85, 3.0, 2.0))
setp(v, unbound=False, blend_radius=150.0, priority=1.0)
s = v.settings
setp(s, override_auto_exposure_method=True, auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,
     override_auto_exposure_bias=True, auto_exposure_bias=globals().get('EXPOSURE_STUDY', -2.6),
     override_auto_exposure_apply_physical_camera_exposure=True, auto_exposure_apply_physical_camera_exposure=False)
v.set_editor_property('settings', s)

# ---------- 4. meshes made here (OBJ files written to art/meshes, then imported) ----------
os.makedirs(OBJ_DIR, exist_ok=True)
def obj_mesh(name, V, UV, Fc, parts=None):
    # V in Unreal cm. The importer maps OBJ (x, y, z) to Unreal (x, -y, z), so y is written negated
    # and each face's winding is reversed to stay facing the same way.
    # parts: [(material name, first face, one past the last face)] gives the mesh one material slot per part.
    p = os.path.join(OBJ_DIR, name + '.obj')
    if eal.does_asset_exist(PROPS + '/' + name) and name not in globals().get('REMAKE', ()):
        return unreal.load_asset(PROPS + '/' + name)
    with open(p, 'w') as f:
        f.write('# made by tools/unreal/build_study.py\n')
        for x, y, z in V:
            f.write('v %.3f %.3f %.3f\n' % (x, -y, z))
        for u, w in UV:
            f.write('vt %.4f %.4f\n' % (u, w))
        if parts:
            f.write('mtllib %s.mtl\n' % name)
            with open(os.path.join(OBJ_DIR, name + '.mtl'), 'w') as fm:
                for pn, _, _ in parts:
                    fm.write('newmtl %s\nKd 0.8 0.8 0.8\n' % pn)
        for k, face in enumerate(Fc):
            for pn, f0, f1 in parts or ():
                if k == f0:
                    f.write('usemtl %s\n' % pn)     # no 'g' line: the 5.9 importer makes one mesh per group (found on the PC, 2026-12-20)
            f.write('f ' + ' '.join('%d/%d' % (i + 1, i + 1) for i in reversed(face)) + '\n')
    t = unreal.AssetImportTask()
    t.filename = p; t.destination_path = PROPS; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    sm = unreal.load_asset(PROPS + '/' + name)
    if sm is None:
        out['warn'].append('import failed ' + name)
    return sm

def grid_mesh(name, nx, ny, fn):
    # fn(i, j) -> (x, y, z); a sheet of nx by ny points
    V = [fn(i, j) for j in range(ny) for i in range(nx)]
    UV = [(i / (nx - 1.0), j / (ny - 1.0)) for j in range(ny) for i in range(nx)]
    Fc = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            Fc.append((a, a + 1, a + nx + 1)); Fc.append((a, a + nx + 1, a + nx))
    return obj_mesh(name, V, UV, Fc)

def lathe_mesh(name, profile, seg=28):
    # profile: (radius, z) from bottom to top, revolved round z
    V, UV, Fc = [], [], []
    n = len(profile)
    for s_ in range(seg + 1):
        a = 2 * math.pi * s_ / seg
        for k, (r, z) in enumerate(profile):
            V.append((r * math.cos(a), r * math.sin(a), z)); UV.append((s_ / float(seg), k / (n - 1.0)))
    for s_ in range(seg):
        for k in range(n - 1):
            a = s_ * n + k; b = a + n
            Fc.append((a, b, b + 1)); Fc.append((a, b + 1, a + 1))
    return obj_mesh(name, V, UV, Fc)

# 4a. the sheet over Arturo: a height field draped over the chair, the body and the desk top.
# Local frame: desk centre on the floor. He sits north of the desk (-y) and lies forward across it.
def ell(x, y, cx, cy, rx, ry, top, thick):
    d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    return top - thick * (1 - math.sqrt(1 - d)) if d < 1 else -1e9
def support(x, y):
    h = -1e9
    if abs(x) <= 77 and -31 <= y <= 31:
        h = DESK_H + 0.6                                         # desk top
    if abs(x) <= 23 and -84 <= y <= -78:
        h = max(h, 90.0)                                         # chair back rail
    if abs(x) <= 22 and -80 <= y <= -36:
        h = max(h, 47.0)                                         # chair seat
    h = max(h, ell(x, y, 0, -52, 21, 20, 66, 16))                # hips
    for k in range(6):                                           # the back, rising from the seat to the shoulders on the desk
        t = k / 5.0
        h = max(h, ell(x, y, 0, -46 + t * 34, 22 + 2 * t, 15, 72 + t * 29, 12))
    h = max(h, ell(x, y, 0, -12, 25, 13, 101, 12))               # shoulders
    h = max(h, ell(x, y, 5, 9, 10.5, 12, 98, 10))                # head, turned on its cheek
    for k in range(5):                                           # left arm flung forward, right arm folded in
        t = k / 4.0
        h = max(h, ell(x, y, -24 - 4 * t, -6 + t * 30, 6.5, 9, 88 - 3 * t, 5))
        h = max(h, ell(x, y, 23 - 6 * t, -4 + t * 16, 6.5, 9, 88 - 2 * t, 5))
    return h
NX, NY, STEP = 35, 47, 3.0
SX0, SY0 = -51.0, -108.0
HANG = 34.0
hf = [[max(support(SX0 + i * STEP, SY0 + j * STEP), HANG) for i in range(NX)] for j in range(NY)]
rs = random.Random(7)
for _ in range(3):                                               # relax: cloth cannot follow sharp steps
    nh = [row[:] for row in hf]
    for j in range(NY):
        for i in range(NX):
            acc, cnt = 0.0, 0
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < NY and 0 <= ii < NX:
                        acc += hf[jj][ii]; cnt += 1
            nh[j][i] = max(acc / cnt, support(SX0 + i * STEP, SY0 + j * STEP) + 0.4)   # never sink into what holds it up
    hf = nh
def sheet_pt(i, j):
    x, y = SX0 + i * STEP, SY0 + j * STEP
    z = hf[j][i]
    if z < DESK_H - 6:                                           # hanging cloth: soft vertical folds
        z += 1.6 * math.sin(x * 0.21 + y * 0.13) * min(1.0, (DESK_H - z) / 30.0)
        x += 1.5 * math.sin(y * 0.35); y += 1.5 * math.sin(x * 0.31)
    else:
        z += 0.5 * math.sin(x * 0.4) * math.sin(y * 0.33)        # small wrinkles
    return (x, y, z)
sheet = grid_mesh('SM_Study_Sheet', NX, NY, sheet_pt)
# 4b. the red silk scarf: a ribbon that leaves the sheet, crosses the desk top and falls over its south edge
def scarf_pt(i, j):
    t = j / 39.0                                                 # along the scarf, 44 cm
    w = (i / 6.0 - 0.5) * 11.0                                   # across, 11 cm
    along = t * 44.0
    if along < 12:
        y, z = along, 0.5 + 0.7 * math.sin(along * 0.5) ** 2 + 0.25 * math.sin(w * 1.1 + along * 0.3)
    else:                                                        # over the edge, hanging
        d = along - 12
        y, z = 12 + 1.2 * (1 - math.exp(-d / 3.0)), 0.5 - d + 0.0
    return (w + 2.5 * math.sin(along * 0.09) + (0.6 * math.sin(w * 0.9 + along * 0.4) if along >= 12 else 0), y, z)
scarf = grid_mesh('SM_Study_Scarf', 7, 40, scarf_pt)
# 4c. the brandy glass (a balloon on a short stem), the gold cufflink shaped like a perfume stopper
# The glass has three parts, each with its own material slot: the glass, a finger of brandy left in it, and the
# lipstick print on the rim (Rosso Capri, the value in character_values.py: D33). New mesh names, so the first
# flat versions already in the project are not picked up again.
def lathe_part(V, UV, Fc, profile, seg=28):
    n, base = len(profile), len(V)
    for s_ in range(seg + 1):
        a = 2 * math.pi * s_ / seg
        for k, (r, z) in enumerate(profile):
            V.append((r * math.cos(a), r * math.sin(a), z)); UV.append((s_ / float(seg), k / (n - 1.0)))
    for s_ in range(seg):
        for k in range(n - 1):
            a = base + s_ * n + k; b = a + n
            Fc.append((a, b, b + 1)); Fc.append((a, b + 1, a + 1))

GLASS_PROFILE = [(0.0, 0.0), (3.2, 0.0), (3.2, 0.25), (0.5, 0.6), (0.45, 3.4), (2.2, 4.4), (4.1, 6.4), (4.5, 8.4), (4.1, 10.6), (3.3, 12.4), (3.15, 12.4), (3.95, 10.6), (4.35, 8.4), (3.95, 6.5), (2.1, 4.7), (0.0, 4.4)]
def rounded(run, steps=5):
    # a smooth curve through the points of a profile run (Catmull-Rom), so the bowl is round and not banded
    res = []
    for k in range(len(run) - 1):
        p0, p1, p2, p3 = run[max(k - 1, 0)], run[k], run[k + 1], run[min(k + 2, len(run) - 1)]
        for q in range(steps):
            t = q / float(steps)
            res.append(tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    return res + [run[-1]]
BOWL_OUT = rounded(GLASS_PROFILE[4:10])
BOWL_IN = rounded(GLASS_PROFILE[10:16])
GLASS_PROFILE = GLASS_PROFILE[:4] + BOWL_OUT + BOWL_IN
def glass_radius(z):
    # the outside of the bowl at height z
    run = [p_ for p_ in BOWL_OUT if p_[1] >= 6.4]
    for (r0, z0), (r1, z1) in zip(run, run[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return run[-1][0]
gV, gUV, gF = [], [], []
lathe_part(gV, gUV, gF, GLASS_PROFILE, seg=40)
g_glass = len(gF)
lathe_part(gV, gUV, gF, [(0.0, 4.43)] + [(r_ - 0.04, z_ + 0.02) for r_, z_ in reversed(BOWL_IN) if 4.5 < z_ < 5.8] + [(3.36, 5.8), (0.0, 5.8)], seg=40)          # the brandy: it fills the bowl's foot to 5.8 cm
g_brandy = len(gF)
# the print of a lower lip, a crescent 2.6 cm wide just under the rim, lying a hair outside the glass
LW, LN = 27, 17
lip0 = len(gV)
for jj in range(LN):
    for ii in range(LW):
        u, w = ii / (LW - 1.0) * 2 - 1, jj / (LN - 1.0) * 2 - 1          # -1..1 across, -1..1 up
        z = 11.9 + w * 0.5
        a = math.radians(u * 21.0)
        r = glass_radius(z) + 0.03
        gV.append((r * math.cos(a), r * math.sin(a), z)); gUV.append((ii / (LW - 1.0), jj / (LN - 1.0)))
def in_print(u, w):
    edge = math.sqrt(max(0.0, 1 - u * u))
    return -0.95 * edge <= w <= 0.9 - 0.75 * (1 - edge) and not (w > 0.55 and abs(u) < 0.12)   # full in the middle, thin at the corners
for jj in range(LN - 1):
    for ii in range(LW - 1):
        u, w = (ii + 0.5) / (LW - 1.0) * 2 - 1, (jj + 0.5) / (LN - 1.0) * 2 - 1
        if in_print(u, w):
            a = lip0 + jj * LW + ii
            gF.append((a, a + 1, a + LW + 1)); gF.append((a, a + LW + 1, a + LW))
glass = obj_mesh('SM_Study_BrandyGlass_B', gV, gUV, gF, parts=[('Glass', 0, g_glass), ('Brandy', g_glass, g_brandy), ('Lipstick', g_brandy, len(gF))])
out['lip_print_faces'] = len(gF) - g_brandy
# The same three shapes as STOPPER in character_values.py (base disc 1.5 cm, neck 0.6 cm, flattened ball 1.15 cm), so C06 and the pair on Nico (C15) read as one object (M5-P10).
link = lathe_mesh('SM_Study_Cufflink', [(0.0, 0.0), (0.75, 0.0), (0.75, 0.25), (0.3, 0.25), (0.3, 0.566), (0.44, 0.661), (0.54, 0.796), (0.575, 0.95), (0.54, 1.104), (0.44, 1.239), (0.288, 1.34), (0.1, 1.393), (0.0, 1.4)], seg=24)
# Crushed shell (C11) and cigarette ash (C12) are built as small solid things, not as a flat patch: seen close in
# the examine view a patch reads as a card.
def put(V, UV, Fc, verts, faces):
    b = len(V)
    V.extend(verts); UV.extend([(0.5, 0.5)] * len(verts)); Fc.extend(tuple(b + k for k in f) for f in faces)

def turned(pts, tilt, tilt_dir, yaw, at_xy):
    # tip the piece by `tilt` degrees about a level axis, turn it, rest its lowest point on the ground, move it
    t, d, y = math.radians(tilt), math.radians(tilt_dir), math.radians(yaw)
    res = []
    for x, yy, z in pts:
        x1, y1 = x * math.cos(-d) - yy * math.sin(-d), x * math.sin(-d) + yy * math.cos(-d)
        x2, z2 = x1 * math.cos(t) - z * math.sin(t), x1 * math.sin(t) + z * math.cos(t)
        x3, y3 = x2 * math.cos(d + y) - y1 * math.sin(d + y), x2 * math.sin(d + y) + y1 * math.cos(d + y)
        res.append((x3, y3, z2))
    low = min(p[2] for p in res)
    return [(px + at_xy[0], py + at_xy[1], pz - low) for px, py, pz in res]

def shard(rnd, size):
    # a broken piece of shell: an uneven outline, a shallow dome, a real thickness
    n = rnd.choice((5, 6, 7))
    cup = rnd.choice((1.0, 1.0, -1.0)) * rnd.uniform(0.12, 0.32) * size
    thick = max(0.05, 0.07 * size)
    rim = [(size * rnd.uniform(0.55, 1.0), 2 * math.pi * (k + rnd.uniform(-0.25, 0.25)) / n) for k in range(n)]
    top = [(0.0, 0.0, cup)] + [(r * math.cos(a), r * math.sin(a), cup * (1 - (r / size) ** 2)) for r, a in rim]
    bot = [(x, y, z - thick) for x, y, z in top]
    faces = []
    for k in range(n):
        a, b = 1 + k, 1 + (k + 1) % n
        faces.append((0, a, b))                                          # upper face
        faces.append((n + 1, n + 1 + b, n + 1 + a))                      # under face
        faces.append((n + 1 + a, n + 1 + b, b)); faces.append((n + 1 + a, b, a))   # the broken edge
    return top + bot, faces

def grain(rnd, size):
    b = [(size * math.cos(a), size * math.sin(a), 0.0) for a in (0.3, 1.9, 3.4, 5.0)]
    return b + [(0.0, 0.0, size * rnd.uniform(0.5, 1.1))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2), (0, 2, 1)]

rs2 = random.Random(11)
sV, sUV, sF = [], [], []
for _ in range(70):                                                      # shards, thickest in the middle of the scatter
    rr, aa = 11.0 * rs2.random() ** 0.8, rs2.uniform(0, 2 * math.pi)
    v_, f_ = shard(rs2, rs2.uniform(0.3, 0.95) * (1.25 - rr / 22.0))
    put(sV, sUV, sF, turned(v_, rs2.uniform(0, 28), rs2.uniform(0, 360), rs2.uniform(0, 360), (rr * math.cos(aa) * 1.25, rr * math.sin(aa))), f_)
for _ in range(150):                                                     # grit between them, thinning outward
    rr, aa = 14.0 * rs2.random() ** 0.7, rs2.uniform(0, 2 * math.pi)
    v_, f_ = grain(rs2, rs2.uniform(0.08, 0.26))
    put(sV, sUV, sF, turned(v_, 0, 0, rs2.uniform(0, 360), (rr * math.cos(aa) * 1.25, rr * math.sin(aa))), f_)
shell = obj_mesh('SM_Study_ShellCrushed', sV, sUV, sF)

# The ash in the lemon walk ashtray (place_grounds_evidence.py uses it): a low soft grey heap with a few thin
# curled flakes. It is paper ash that passes for cigarette ash at a glance: no cigarette end, no match, no
# tobacco, nothing shaped like a cigarette (C12, C16).
rs3 = random.Random(16)
aV, aUV, aF = [], [], []
AR, AS = 9, 36                                                           # rings and spokes of the heap
edge = [1.0 + 0.10 * math.sin(k * 0.9 + 1.0) + 0.06 * math.sin(k * 2.3) for k in range(AS)]
def ash_z(x, y):
    d2 = (x / 7.0) ** 2 + (y / 5.5) ** 2
    if d2 >= 1:
        return 0.0
    return (1 - d2) ** 1.3 * (0.9 + 0.14 * math.sin(x * 0.9 + 0.6) * math.sin(y * 1.1))
heap, hf_ = [(0.0, 0.0, ash_z(0.0, 0.0))], []
for ri in range(1, AR + 1):
    for k in range(AS):
        a_ = 2 * math.pi * k / AS
        f_ = (ri / float(AR)) * edge[k]
        x_, y_ = 7.0 * f_ * math.cos(a_), 5.5 * f_ * math.sin(a_)
        heap.append((x_, y_, 0.0 if ri == AR else ash_z(x_ / edge[k], y_ / edge[k])))
for k in range(AS):
    hf_.append((0, 1 + k, 1 + (k + 1) % AS))
    for ri in range(1, AR):
        a_, b_ = 1 + (ri - 1) * AS + k, 1 + (ri - 1) * AS + (k + 1) % AS
        hf_.append((a_, a_ + AS, b_ + AS)); hf_.append((a_, b_ + AS, b_))
put(aV, aUV, aF, heap, hf_)
for _ in range(9):                                                       # thin curled flakes of burnt paper ash lying on the heap
    cx, cy = rs3.uniform(-4.5, 4.5), rs3.uniform(-3.5, 3.5)
    v_, f_ = shard(rs3, rs3.uniform(0.35, 0.9))
    placed = turned(v_, rs3.uniform(5, 40), rs3.uniform(0, 360), rs3.uniform(0, 360), (cx, cy))
    put(aV, aUV, aF, [(x, y, z + ash_z(cx, cy) * 0.85) for x, y, z in placed], f_)
ash = obj_mesh('SM_Grounds_Ash', aV, aUV, aF)

BRANDY = tint_mi('MI_Brandy', (0.42, 0.16, 0.03), 0.08)
LIPSTICK = tint_mi('MI_Lipstick_RossoCapri', (0.434, 0.009, 0.025), 0.45, two_sided=True)      # #B0182C, Lucia's (D33)
ASH = tint_mi('MI_Ash_Grey', (0.20, 0.19, 0.18), 1.0, two_sided=True, spec=0.1)

def slots(sm, table, first):
    # gives each named part of a mesh its material: one material per slot, the slot's name must be the part's name
    # or end with it. If the import did not keep every part, the whole mesh gets `first` and the report says so.
    try:
        names = [str(sl.material_slot_name) for sl in sm.get_editor_property('static_materials')]
    except Exception:
        names = []
    found = {}
    for k, nm in enumerate(names):
        for key in table:
            if nm.lower() == key.lower() or nm.lower().endswith('_' + key.lower()):
                found.setdefault(key, k)
                break
    if len(found) == len(table):
        for key, k in found.items():
            sm.set_material(k, table[key])
    else:
        for k in range(max(1, len(names))):
            sm.set_material(k, first)
        out['warn'].append('%s: %d of %d material parts found after import (%s); it has the plain glass material' % (sm.get_name(), len(found), len(table), names))
    return len(found)

if glass:
    out['glass_parts'] = slots(glass, {'Glass': GLASS, 'Brandy': BRANDY, 'Lipstick': LIPSTICK}, GLASS)
    eal.save_loaded_asset(glass)
if ash:
    ash.set_material(0, ASH); eal.save_loaded_asset(ash)
for sm_, m_ in ((sheet, SHEET), (scarf, SILK), (link, GOLD), (shell, mat('MI_Shell_White'))):
    if sm_:
        sm_.set_material(0, m_); eal.save_loaded_asset(sm_)

if sheet:
    a = eas.spawn_actor_from_object(sheet, unreal.Vector(DX, DY, 0), unreal.Rotator(roll=0, pitch=0, yaw=0))
    a.set_actor_label('Study_Sheet'); a.set_folder_path('Study/Body')
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
box('Study_Body_Collider', DX - 40, DY - 110, 0, DX + 40, DY - 31, 100, None, 'Study/Body', hidden=True)

# ---------- 5. the evidence ----------
EV = 'StudyEvidence'
doc_src = I + 'ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly'
doc_cls = unreal.load_asset(I + 'Blueprints/Core/BP_DocumentInspectionActor').generated_class()
item_src = I + 'ExampleContent/Data/Items/DA_ItemInspection_Key'
cfg_src = I + 'ExampleContent/Data/Items/Config/DA_ItemInspectionConfig_Key'
item_cls = unreal.load_asset(I + 'Blueprints/Core/BP_ItemInspectionActor').generated_class()

def setany(o, names, value):
    for n in names:
        try:
            o.set_editor_property(n, value); return n
        except Exception:
            pass
    out['warn'].append('no property %s on %s' % (names[0], o.get_name()))

def paper_material(tex_name):
    src = os.path.join(TEX_SRC, tex_name + '.png')
    if not os.path.exists(src):
        return None                                              # the texture has not been made yet: plain paper
    t = unreal.AssetImportTask()
    t.filename = src; t.destination_path = '/Game/Nocturne/Props/Paper'; t.destination_name = tex_name
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    mi_path = '/Game/Nocturne/Props/Paper/MI_' + tex_name[2:]
    if not eal.does_asset_exist(mi_path):
        at.create_asset('MI_' + tex_name[2:], '/Game/Nocturne/Props/Paper', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi = unreal.load_asset(mi_path)
    mi.set_editor_property('parent', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/M_Paper'))
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColor', unreal.load_asset('/Game/Nocturne/Props/Paper/' + tex_name))
    mel.set_material_instance_texture_parameter_value(mi, 'PackedMap', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/Letter1/SM_Paper_Letter1_OcclusionRoughnessMetallic'))
    eal.save_asset(mi_path)
    return mi

def document(cid, name, title, pages, loc, yaw, scale, tex=None):
    path = E + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(doc_src, path)
    da = unreal.load_asset(path)
    story = E + 'DA_' + cid                       # the written text, once tools/unreal/import_story.py has run
    if eal.does_asset_exist(story):
        sda = unreal.load_asset(story)
        title = str(sda.get_editor_property('title')); pages = [str(t) for t in sda.get_editor_property('text')]
    da.set_editor_property('title', unreal.Text(title))
    da.set_editor_property('text', [unreal.Text(p) for p in pages])
    da.set_editor_property('use_sounds', False)
    pm = paper_material(tex) if tex else None
    if pm:
        da.set_editor_property('document_material', pm)
    eal.save_asset(path)
    a = eas.spawn_actor_from_class(doc_cls, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label('Evidence_' + name[3:]); a.set_folder_path(EV)
    a.set_editor_property('inspection_content', da)
    a.set_actor_scale3d(unreal.Vector(scale[0], scale[1], 1.0))
    a.tags = [cid, 'Evidence']; reach(a, 13.0)
    out[cid] = 'doc' + ('' if pm or not tex else ' (plain paper: %s.png not made yet)' % tex)

# The words for the four objects come from data/story/evidence.json (D34): the title, and `look`, what the
# detective sees. The lines written at the calls below are only a fallback for when that file cannot be read.
STORY = {}
try:
    with open(os.path.join(REPO, 'data', 'story', 'evidence.json'), encoding='utf-8') as f_:
        STORY = {i_['id']: i_ for i_ in json.load(f_)['items']}
except Exception as ex_:
    out['warn'].append('data/story/evidence.json not read (%s): the objects keep the fallback captions' % ex_)
out['captions'] = {}

def item(cid, name, title, text, mesh, loc, rot=(0, 0, 0), zoom=None, turn=(0.0, 0.0, 0.0), centre=(0.0, 0.0, 0.0)):
    # turn: (roll, pitch, yaw) the object starts at in the examine view. centre: the offset that centres it there,
    # in the mesh's scaled units. Both were set by eye in the editor on 2026-12-20 and written back here.
    if mesh is None:
        out['warn'].append('%s not placed: its mesh was not imported' % cid); return
    told = STORY.get(cid, {})
    title, text = told.get('title', title), told.get('look', text)
    out['captions'][cid] = 'story' if told.get('look') else 'fallback'
    cpath = E + name + '_Config'
    if not eal.does_asset_exist(cpath):
        eal.duplicate_asset(cfg_src, cpath)
    cfg = unreal.load_asset(cpath)
    setany(cfg, ['ItemStaticMesh', 'item_static_mesh'], mesh)
    setany(cfg, ['bDestroyActorOnInspectionEnd', 'destroy_actor_on_inspection_end', 'b_destroy_actor_on_inspection_end'], False)
    setany(cfg, ['ItemInitialRotation', 'item_initial_rotation'], unreal.Rotator(roll=turn[0], pitch=turn[1], yaw=turn[2]))
    setany(cfg, ['IntroRotationDegrees', 'intro_rotation_degrees'], 0.0)
    setany(cfg, ['ItemSkeletalMesh'], None)                       # the example key must not show
    setany(cfg, ['ItemMeshCenterPointOffset'], unreal.Vector(*centre))
    eal.save_asset(cpath)
    path = E + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(item_src, path)
    da = unreal.load_asset(path)
    da.set_editor_property('title', unreal.Text(title))
    da.set_editor_property('text', [unreal.Text(text)])
    da.set_editor_property('use_sounds', False)
    setany(da, ['ItemInspectionConfig', 'item_inspection_config'], cfg)
    setany(da, ['Subtitles'], [unreal.Text(text)])                # what the detective notices, shown under the object
    setany(da, ['DialogueWaves'], [])
    eal.save_asset(path)
    a = eas.spawn_actor_from_class(item_cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label('Evidence_' + name[3:]); a.set_folder_path(EV)
    a.set_editor_property('inspection_content', da)
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        if comp.get_name() == 'LevelStaticMesh':
            comp.set_static_mesh(mesh)
            comp.set_collision_profile_name('NoCollision'); comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for comp in a.get_components_by_class(unreal.PointLightComponent):      # the example's coloured studio lights stay off in the room
        comp.set_editor_property('visible', False)
    a.tags = [cid, 'Evidence']; reach(a, 14.0)
    out[cid] = 'item'

def reach(a, r):
    # the example's 64 cm "look at me" sphere swallows its neighbours on a crowded desk: shrink it to the object
    for comp in a.get_components_by_class(unreal.SphereComponent):
        if comp.get_name() == 'InteractionCollision':
            comp.set_sphere_radius(r)
        elif comp.get_name() == 'InteractionArea':
            comp.set_sphere_radius(64.0)

T = DESK_H + 0.9
# Where each clue lies, as built: (x, y, z). One table, so the dry-run tests and the director can read it.
PLACES = {
    'C05': (DX + 20, DY + 21, DESK_H + 1.2),      # the scarf, out from under the sheet, across the desk top and over its south edge
    'C06': (DX - 44, DY + 44, 0.8),               # the cufflink, on the floor just south of the desk
    'C07': (DX + 64, DY - 20, DESK_H + 0.6),      # Lucia's brandy glass, east end of the desk
    'C08': (DX + 60, DY + 6, T),                  # the carbon copy
    'C09': (1118, 222, 55.6),                     # the cheque book, on the side table by the visitor's armchair
    'C10': (DX - 60, DY + 18, T),                 # the desk calendar, by the lamp
    'C11': (1012, 322, 1.2),                      # crushed shell on the rug, inside the French doors
}
PLACES.update(globals().get('STUDY_PLACES', {}))
C08 = ("Isola di Vale, 18 August 1962\n\nSignor Nico Serra\n\nCaro Nico,\n\n"
       "Nocturne will be presented in October as the work of Arturo Vale. No other name will appear on it, in print or in conversation. That includes yours.\n\n"
       "Your contract with Casa Vale ends on 31 December 1962. It will not be renewed. You will be paid to the last day.\n\n"
       "You have a fine nose. Find a house that needs one.\n\nA. V.")
C08_NOTE = "A carbon copy, typed today, loose on the desk. Carbons are not signed. The signed original is not in this room."
C09 = "BANCO MERCANTILE TOSCANO \u00b7 FIRENZE\n\nData:  18/8\n\nA favore di:  L.\n\nLit.:  2.000.000"
C09_NOTE = "The last stub in Arturo's cheque book, in his hand. 18 August. Payable to \"L.\" Two million lire. The cheque itself has been torn out."
C10 = "AGOSTO 1962\n\n18\n\nSABATO\nS. Elena\n\n\nMezzanotte \u2014 la verit\u00e0."
C10_NOTE = "Saturday 18 August. In Arturo's hand, underlined once: \"Midnight. The truth.\""
document('C08', 'DA_C08_CarbonLetter', 'The carbon copy', [C08, C08_NOTE], PLACES['C08'], 172.0, (0.62, 0.62), 'T_C08_CarbonLetter')
document('C10', 'DA_C10_Calendar', 'The desk calendar', [C10, C10_NOTE], PLACES['C10'], 188.0, (0.36, 0.36), 'T_C10_Calendar')
document('C09', 'DA_C09_ChequeStub', 'The cheque book', [C09, C09_NOTE], PLACES['C09'], 150.0, (0.5, 0.3), 'T_C09_ChequeStub')
item('C05', 'DA_C05_Scarf', 'The red silk scarf',
     "The scarf from the game. It was really used: the silk is twisted and marked. It smells of leather, smoke and bergamot. A man's cologne.",
     scarf, PLACES['C05'], (0, 0, 6), turn=(0.0, 0.0, 90.0), centre=(-0.5, -6.6, 15.0))   # the cloth faces the camera
item('C07', 'DA_C07_BrandyGlass', 'The brandy glass',
     "A brandy glass with red lipstick on the rim, Rosso Capri. Someone wearing tuberose sat here.",
     glass, PLACES['C07'], centre=(0.0, 0.0, -10.0))
item('C06', 'DA_C06_Cufflink', 'A gold cufflink',
     "A gold cufflink, torn off, the post bent. It is shaped like a perfume stopper.",
     link, PLACES['C06'], (90, 0, 35), centre=(0.0, 0.0, -9.0))   # its pivot is its base: lowered to the middle of the view (scaled units, 15.6x)
item('C11', 'DA_C11_Shell', 'Crushed shell on the rug',
     "Crushed white shell from the terrace path, lying dry on the rug. The study's terrace doors are unlatched.",
     shell, PLACES['C11'], turn=(65.0, 0.0, 90.0))   # tilted up to the camera
# A clue's examine camera follows its actor's own rotation, so a clue laid on its side by rolling the actor (C06
# above) is examined sideways. Run tools/unreal/place_examine_stages.py after this script: it stands each actor
# upright, keeps the mesh where it lies and picks a clear direction.
out['then_run'] = 'place_examine_stages.py'
if globals().get('SAVE', True):
    les.save_current_level()
mine = [a for a in eas.get_all_level_actors() if str(a.get_folder_path()).split('/')[0] in ('Study', 'StudyEvidence')]
out['pieces'] = len(mine)
out['desk'] = {'x0': DX - 77, 'x1': DX + 77, 'y0': DY - 31, 'y1': DY + 31, 'top': DESK_H}
out['places'] = {k: list(v) for k, v in PLACES.items()}
out['sheet_bounds'] = str(sheet.get_bounding_box().max) if sheet else 'none'
json.dumps(out)
