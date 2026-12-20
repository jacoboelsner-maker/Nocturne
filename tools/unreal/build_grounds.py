# M5: the terrace made right for the story, the lemon walk, and the garden steps (decision D12).
# Design, dimensions and the reasons are in docs/ROOMS.md.
#   - Lemon walk: 18.3 m of shell path east of the study, lemon trees between the path and the cliff,
#     the ashtray (C12, C16) at its head, Lucia's bench in deep shade at its far end.
#   - Garden steps: six steps down from the west end of the terrace to a walled landing, where Nico stood.
#   - Dinner table laid for five, as the guests left it.
# Run: villa_kit.py + grounds_values.py + this file, through unreal-mcp execute_python, AFTER
# build_parlor_blockout.py and dress_parlor.py, and again every time either of those is rerun: they put
# back the provisional M3 pieces that this script removes (see RETIRED below).
# Idempotent: deletes and rebuilds everything in the outliner folder Grounds/.
# No light is added east of x = 630. The lemon walk is moonlit only: the story needs the dark.
random.seed(1962)
open_level()
clear('Grounds')

# Provisional M3 pieces that this script replaces. They belong to Blockout/, Dressing/ and Lighting/.
RETIRED = ['LemonWalk_Planter_E', 'Blocker_E', 'Planter_Body', 'Terrace_Table', 'Balustrade_W', 'Blocker_W',
           'Lounger_Terrace', 'Candle_Terrace',
           'Pot_2', 'Pot_2_Bush']      # this pot stood in Nico's line of sight from the steps to the study doors
RETIRED_PREFIXES = ('LemonTree_', 'Bench_', 'TerraceTable_', 'Hurricane_', 'Bal_W_', 'Baluster_W_')
retired = retire(RETIRED, delete=True, prefixes=RETIRED_PREFIXES)

G = 'Grounds/'
ensure_mat('MI_Leaf_Dark', '#16261A', 0.6)
ensure_mat('MI_Bottle_Green', '#12261A', 0.12)
ensure_mat('MI_Paper_Ivory', '#E8DFC8', 0.85)
ensure_mat('MI_Paper_Burnt', '#15110E', 0.9)
ensure_mat('MI_Soil_Dark', '#231A14', 0.95)
LW, LIME, WAL, BRASS, STUCCO, PAVE = 'MI_Limestone_Weathered', 'MI_Limestone_Honey', 'MI_Walnut_Dark', 'MI_Brass', 'MI_Stucco_White', 'MI_Paving_Stone'
BALUSTER = unreal.load_asset(ENVP + 'SM_Baluster_65') if eal.does_asset_exist(ENVP + 'SM_Baluster_65') else None
LEMON = '/Game/Fab/Megascans/3D/Lemon_th5jddwva/Medium/th5jddwva_tier_2/StaticMeshes/th5jddwva_tier_2'
IVY = '/Game/Fab/Megascans/Plants/English_Ivy_rkEit/Medium/rkEit_tier_2/StaticMeshes/SM_rkEit_Var'
SHRUB = '/Game/GV_FreeShrubsPack/Meshes/Shrubs/Wind/Shrub_%s/GV_Vol7_Shrub_%s_full_type1'
NS = unreal.load_asset('/Game/Vefects/Candle_VFX/VFX/Candle_Flames/Particles/NS_Candle_Flame_01')
nbal = [0]


def place(label, asset_path, x, y, z, rot, scale, folder, shadow=True):
    sm = unreal.load_asset(asset_path) if eal.does_asset_exist(asset_path) else None
    if sm is None:
        return None
    a = eas.spawn_actor_from_object(sm, unreal.Vector(x, y, z), rot)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.static_mesh_component.set_editor_property('cast_shadow', shadow)
    made[0] += 1
    return a


def baluster(x, y, folder):
    nbal[0] += 1
    if BALUSTER:
        a = eas.spawn_actor_from_object(BALUSTER, unreal.Vector(x, y, 15))
        return _finish(a, 'Baluster_G_%d' % nbal[0], folder, LW, False, True)
    return cyl('Baluster_G_%d' % nbal[0], x, y, 15, 80, 9, LW, folder)


def balustrade(name, x0, y0, x1, y1, folder, pier_every=280.0):
    # A 30 cm wide, 1 m high balustrade over the rectangle: unseen collision and a blocker above it,
    # then plinth, rail, end piers and turned balusters every 24 cm along the long side.
    box(name + '_Collision', x0, y0, 0, x1, y1, 100, LW, G + 'Blockers', collide=True, visible=False)
    box(name + '_Blocker', x0, y0, 100, x1, y1, 300, LW, G + 'Blockers', collide=True, visible=False)
    box(name + '_Plinth', x0, y0, 0, x1, y1, 15, LW, folder)
    box(name + '_Rail', x0, y0, 80, x1, y1, 100, LW, folder)
    along_x = (x1 - x0) > (y1 - y0)
    length = (x1 - x0) if along_x else (y1 - y0)
    n = max(1, int(round(length / pier_every)))
    piers = [i * (length - 40.0) / n for i in range(n + 1)]
    for i, t in enumerate(piers):
        if along_x:
            box('%s_Pier_%d' % (name, i), x0 + t, y0 - 5, 0, x0 + t + 40, y1 + 5, 110, LW, folder)
        else:
            box('%s_Pier_%d' % (name, i), x0 - 5, y0 + t, 0, x1 + 5, y0 + t + 40, 110, LW, folder)
    t = 52.0
    while t < length - 12:
        if not any(p - 8 <= t <= p + 48 for p in piers):
            if along_x:
                baluster(x0 + t, (y0 + y1) / 2.0, folder)
            else:
                baluster((x0 + x1) / 2.0, y0 + t, folder)
        t += 24.0


def flame(label, x, y, z, folder):
    bead = cyl(label, x, y, z, z + 2.7, 1.2, 'MI_Candle_Flame', folder, shadow=False, mesh=SPH)
    if NS:
        fx = eas.spawn_actor_from_object(NS, unreal.Vector(x, y, z))
        fx.set_actor_scale3d(unreal.Vector(FLAME_SCALE, FLAME_SCALE, FLAME_SCALE))
        fx.set_actor_label(label + '_VFX')
        fx.set_folder_path(folder)
        setp(bead.static_mesh_component, visible=False)


def tree(label, x, y, z, height, k, folder, fruit=7):
    # D15: no free lemon tree exists, so a free shrub scaled to tree height carries scanned lemons.
    letter = LEMON_SHRUBS[k % len(LEMON_SHRUBS)]
    path = SHRUB % (letter, letter)
    sm = unreal.load_asset(path) if eal.does_asset_exist(path) else None
    if sm:
        ext = sm.get_bounds().box_extent
        sc = height / max(ext.z * 2, 1.0)
        place(label, path, x, y, z, unreal.Rotator(roll=0, pitch=0, yaw=k * 77.0), sc, folder)
        rad = min(ext.x, ext.y) * sc * 0.7
        used[label] = path
    else:
        fallback.append(label)
        cyl(label + '_Trunk', x, y, z, z + height * 0.5, 9, WAL, folder)
        cyl(label + '_Crown', x, y, z + height * 0.38, z + height, height * 0.62, 'MI_Leaf_Dark', folder, mesh=SPH)
        rad = height * 0.27
    for j in range(fruit):
        ang = random.uniform(0, 6.283)
        r = rad * random.uniform(0.6, 0.98)
        fx, fy, fz = x + r * math.cos(ang), y + r * math.sin(ang), z + height * random.uniform(0.45, 0.8)
        rot = unreal.Rotator(roll=random.uniform(0, 360), pitch=random.uniform(-30, 30), yaw=random.uniform(0, 360))
        if not place('%s_Fruit_%d' % (label, j), LEMON, fx, fy, fz, rot, 1.15, folder, shadow=False):
            cyl('%s_Fruit_%d' % (label, j), fx, fy, fz - 3.5, fz + 3.5, 6, 'MI_Majolica_Yellow', folder, shadow=False, mesh=SPH)


def climber(prefix, x0, x1, y, z0, z1, folder, facing_south=True):
    k = 0
    for x in range(int(x0), int(x1), 110):
        for z in range(int(z0), int(z1), 70):
            if random.random() < 0.3:
                continue
            rot = unreal.MathLibrary.compose_rotators(unreal.Rotator(roll=0, pitch=0, yaw=random.uniform(0, 360)), unreal.Rotator(roll=90 if facing_south else -90, pitch=0, yaw=0))
            if not place('%s_%d' % (prefix, k), IVY + 'ABCDEFGHIJ'[k % 10], x + random.uniform(-30, 30), y, z + random.uniform(-20, 20), rot, random.uniform(1.0, 1.6), folder):
                return 0
            k += 1
    return k


# =====================================================================================================
# 1. THE LEMON WALK: x 1430..3290, y 400..850
# =====================================================================================================
W = G + 'LemonWalk'
WX0, WX1 = 1430.0, 3260.0            # walkable length: 18.3 m
PATH_Y0, PATH_Y1 = 430.0, 700.0      # shell path, 2.7 m wide
BED_Y0, BED_Y1 = 700.0, 790.0        # the lemon bed between the path and the cliff
box('LemonWalk_Floor', WX0, 400, -20, WX1 + 30, 850, 0, PAVE, W, collide=True)
box('LemonWalk_Floor_Return', WX0, 850, -20, WX0 + 30, 930, 0, PAVE, W, collide=True)
box('LemonWalk_Shell', 1400, PATH_Y0, 0, WX1, PATH_Y1, 0.5, 'MI_Shell_White', W, shadow=False)
box('Shell_Path_Apron', 1250, 550, 0, 1400, PATH_Y1, 0.5, 'MI_Shell_White', W, shadow=False)   # the terrace path widens into the walk
# North: the garden wall carries on the line of the study's south wall
box('GardenWall_N', WX0, 400, 0, WX1 + 30, 430, 260, STUCCO, W, collide=True)
box('GardenWall_N_Cap', WX0, 396, 260, WX1 + 34, 434, 268, LW, W)
# East: the end wall. It throws the moon shadow that hides Lucia on her bench.
box('GardenWall_E', WX1, 430, 0, WX1 + 30, 860, 260, STUCCO, W, collide=True)
box('GardenWall_E_Cap', WX1 - 4, 430, 260, WX1 + 34, 854, 268, LW, W)
ivy_n = climber('WalkClimber', WX0 + 90, WX1 - 40, 431, 40, 230, W)
# The lemon bed: a low limestone kerb, dark soil, six trees
box('LemonBed_Kerb', 1470, BED_Y0, 0, WX1, BED_Y1, 55, LW, W, collide=True)      # too high to step onto
box('LemonBed_Soil', 1476, BED_Y0 + 6, 55, WX1 - 6, BED_Y1 - 6, 56, 'MI_Soil_Dark', W, shadow=False)
TREES_X = (1620, 1860, 2100, 2340, 2580, 2820)       # the last stands clear of the pergola
for k, x in enumerate(TREES_X):
    tree('WalkLemon_%d' % k, x, (BED_Y0 + BED_Y1) / 2.0, 55, LEMON_TREE_H, k, W)
# South: balustrade on the cliff edge, and the short return that closes the terrace's south-east corner
balustrade('Bal_Walk_S', WX0, 820, WX1, 850, W)
balustrade('Bal_Walk_Return', WX0, 850, WX0 + 30, 930, W, pier_every=400)
box('LemonBed_Strip_Blocker', 1470, BED_Y1, 0, WX1, 820, 300, LW, G + 'Blockers', collide=True, visible=False)   # nobody walks behind the trees
# The far end: a pergola over the last three metres, and the stone bench under it
PX0 = 2950.0
for i, (px, py) in enumerate(((PX0, 445), (PX0, 688), (WX1 - 22, 445), (WX1 - 22, 688))):
    box('Pergola_Post_%d' % i, px - 11, py - 11, 0, px + 11, py + 11, 232, LIME, W, collide=True)
for i, py in enumerate((445, 688)):
    box('Pergola_Beam_%d' % i, PX0 - 30, py - 7, 232, WX1, py + 7, 248, WAL, W)
for i, px in enumerate(range(int(PX0) - 10, int(WX1) - 10, 48)):
    box('Pergola_Rafter_%d' % i, px - 4, 425, 248, px + 4, 715, 258, WAL, W)
BENCH_Y0, BENCH_Y1 = 500.0, 650.0
box('WalkBench_Seat', WX1 - 52, BENCH_Y0, 39, WX1 - 2, BENCH_Y1, 46, LW, W, collide=True)
box('WalkBench_Leg_N', WX1 - 46, BENCH_Y0 + 10, 0, WX1 - 8, BENCH_Y0 + 26, 39, LW, W)
box('WalkBench_Leg_S', WX1 - 46, BENCH_Y1 - 26, 0, WX1 - 8, BENCH_Y1 - 10, 39, LW, W)
# The ashtray at the head of the walk: a stone pedestal with a majolica dish. Ash and burnt paper only.
# CASE.md C16: there is never a cigarette end in it, so no "used ashtray" mesh goes here.
AX, AY, AT = 1560.0, 662.0, 84.0
cyl('Ashtray_Pedestal', AX, AY, 0, 78, 24, LW, W, collide=True)
cyl('Ashtray_Pedestal_Cap', AX, AY, 78, 80, 30, LW, W)
cyl('Ashtray_Dish', AX, AY, 80, AT, 30, 'MI_Majolica_Blue', W)
cyl('Ashtray_Ash', AX, AY, AT, AT + 0.4, 25, 'MI_Soot_Black', W, shadow=False)
if STAND_INS:
    SI = G + 'StandIns'
    for i, (dx, dy, yaw, sx, sy) in enumerate(((-3, 2, 20, 9, 6), (4, -3, 75, 7, 5), (1, 5, 140, 6, 4))):
        rbox('SI_C12_BurntPaper_%d' % i, AX + dx, AY + dy, AT + 0.4 + i * 0.3, sx, sy, 0.3, yaw, 'MI_Paper_Burnt', SI, shadow=False)
    rbox('SI_C12_Fragment', AX - 5, AY - 4, AT + 1.3, 6.5, 4.5, 0.15, -25, 'MI_Paper_Ivory', SI, shadow=False)   # the part that did not burn

# =====================================================================================================
# 2. THE GARDEN STEPS: down from the west end of the terrace, y 600..760
# =====================================================================================================
ST = G + 'Steps'
SY0, SY1 = 600.0, 760.0
RISE, TREAD, NSTEP = 17.0, 32.0, 6
box('Steps_Head', -660, SY0, -20, -630, SY1, 0, PAVE, ST, collide=True)
for k in range(1, NSTEP + 1):
    xw = -660 - TREAD * k
    box('Step_%d' % k, xw, SY0, -180, xw + TREAD, SY1, -RISE * k, LW, ST, collide=True)
LZ = -RISE * NSTEP                                    # landing level: -102
LX1 = -660 - TREAD * NSTEP                            # -852
LX0 = LX1 - 190                                       # -1042
box('Landing', LX0, SY0 - 40, -180, LX1, SY1 + 40, LZ, PAVE, ST, collide=True)
# Cheek walls beside the steps, and the landing's walls: high to the north (the garden bank), low to the south (the sea)
box('Cheek_N', LX1, SY0 - 30, -180, -660, SY0, 45, LW, ST, collide=True)
box('Cheek_S', LX1, SY1, -180, -660, SY1 + 30, 45, LW, ST, collide=True)
box('Landing_Wall_N', LX0 - 30, SY0 - 70, -180, LX1, SY0 - 40, 120, STUCCO, ST, collide=True)
box('Landing_Wall_S', LX0 - 30, SY1 + 40, -180, LX1, SY1 + 70, LZ + 100, LW, ST, collide=True)
box('Landing_Wall_S_Blocker', LX0 - 30, SY1 + 40, LZ + 100, LX1, SY1 + 70, 200, LW, G + 'Blockers', collide=True, visible=False)
box('Landing_Corner_N', LX1, SY0 - 70, -180, LX1 + 30, SY0 - 30, 120, STUCCO, ST, collide=True)
box('Landing_Corner_S', LX1, SY1 + 30, -180, LX1 + 30, SY1 + 70, LZ + 100, LW, ST, collide=True)
# West: a closed iron gate to the lower garden, which is not part of the game
for nm, y in (('N', SY0 - 40), ('S', SY1 + 10)):
    box('Gate_Pier_' + nm, LX0 - 30, y, -180, LX0, y + 30, LZ + 210, LW, ST, collide=True)
gy = SY0 - 10
while gy < SY1 + 10:
    box('Gate_Bar_%d' % int(gy), LX0 - 16, gy, LZ + 6, LX0 - 13, gy + 3, LZ + 185, 'MI_Iron_Black', ST, shadow=False)
    gy += 12
for i, z in enumerate((LZ + 14, LZ + 100, LZ + 176)):
    box('Gate_Rail_%d' % i, LX0 - 17, SY0 - 10, z, LX0 - 12, SY1 + 10, z + 5, 'MI_Iron_Black', ST, shadow=False)
box('Gate_Blocker', LX0 - 20, SY0 - 10, LZ, LX0 - 10, SY1 + 10, 200, LW, G + 'Blockers', collide=True, visible=False)
# West balustrade of the terrace, rebuilt in two runs with the steps between them
balustrade('Bal_West_N', -660, 430, -630, SY0, ST, pier_every=400)
balustrade('Bal_West_S', -660, SY1, -630, 930, ST, pier_every=400)
# Retaining wall under the terrace's west edge, so nothing shows beneath the terrace from the landing
box('Terrace_Retaining_W', -660, 430, -600, -630, 960, -20, LW, ST)
box('Terrace_Retaining_SW', -660, 930, -600, -200, 960, -20, LW, ST)
# The garden bank north of the steps: earth at terrace level behind a wall, planted. It hides the
# underside of the house from the steps. Not walkable.
GB = G + 'Garden'
box('GardenBank', LX0 - 30, 300, -180, -660, SY0 - 70, 0, 'MI_Soil_Dark', GB, collide=True)
box('GardenBank_Fill', LX1, SY0 - 70, -180, -660, SY0 - 30, 0, 'MI_Soil_Dark', GB, collide=True)
box('GardenBank_East', -660, 300, -180, -630, 430, 0, 'MI_Soil_Dark', GB, collide=True)
box('GardenBank_Wall_N', LX0 - 60, 270, -180, -630, 300, 250, STUCCO, GB, collide=True)
box('GardenBank_Wall_W', LX0 - 60, 300, -180, LX0 - 30, SY0 - 70, 250, STUCCO, GB, collide=True)
box('GardenBank_Blocker', LX1, 430, 0, -660, SY0 - 30, 300, LW, G + 'Blockers', collide=True, visible=False)
for k, (x, y, h) in enumerate(((-760, 380, 260), (-900, 430, 210), (-1010, 360, 300), (-830, 500, 150), (-980, 500, 170))):
    tree('GardenShrub_%d' % k, x, y, 0, h, k + 1, GB, fruit=0)
# Lower garden beyond the gate: dark masses only
box('LowerGarden_Ground', LX0 - 700, SY0 - 300, LZ - 22, LX0 - 30, SY1 + 300, LZ - 2, 'MI_Soil_Dark', GB)
for k, (x, y, h) in enumerate(((LX0 - 150, 620, 330), (LX0 - 200, 760, 280), (LX0 - 330, 680, 420), (LX0 - 120, 520, 260), (LX0 - 140, 850, 300))):
    tree('LowerShrub_%d' % k, x, y, LZ - 2, h, k + 2, GB, fruit=0)

# =====================================================================================================
# 3. THE DINNER TABLE: laid for five, left as it was when the guests rose (dressing only)
# =====================================================================================================
DN = G + 'Dinner'
TX, TY, TT = 150.0, 745.0, 75.0
d = Frame('DinnerTable', TX, TY, 0, DN)
d.box('Top', -130, -55, 72, 130, 55, TT, 'MI_Marble_White')
for i, x in enumerate((-80, 80)):
    d.cyl('Base_%d' % i, x, 0, 0, 3, 50, 'MI_Iron_White')
    d.cyl('Stem_%d' % i, x, 0, 3, 72, 8, 'MI_Iron_White')
d.box('Runner', -120, -18, TT, 120, 18, TT + 0.2, 'MI_Linen_Ivory', shadow=False)
box('DinnerTable_Collision', TX - 130, TY - 55, 0, TX + 130, TY + 55, TT, LW, G + 'Blockers', collide=True, visible=False)
# seats: Arturo at the head (west), two each side. Chairs pushed back unevenly.
SEATS = [(-168, 0, 0), (-65, -92, 90), (65, -98, 90), (-65, 90, -90), (65, 96, -90)]
CHAIR = 'Megascans/3D/Wooden_Chair_uknjbb2bw/Medium/uknjbb2bw_tier_2/StaticMeshes/uknjbb2bw_tier_2'
for i, (sx, sy, face) in enumerate(SEATS):
    cx, cy = TX + sx, TY + sy
    yaw = face + random.uniform(-14, 14)
    if not fab('DinnerChair_%d' % i, CHAIR, cx, cy, 86, YAW_CARD_CHAIR + yaw, 0, DN, collide=True):
        c = Frame('DinnerChair_%d' % i, cx, cy, yaw, DN)
        c.box('Seat', -21, -21, 43, 21, 21, 46, 'MI_Iron_White', collide=True)
        c.box('Back', -21, -21, 46, -18, 21, 88, 'MI_Iron_White')
        for j, (lx, ly) in enumerate(((-21, -21), (18, -21), (-21, 18), (18, 18))):
            c.box('Leg_%d' % j, lx, ly, 0, lx + 3, ly + 3, 43, 'MI_Iron_White')
    # a place setting in front of each seat: plate, glass, napkin
    px, py = TX + sx * (0.62 if sy == 0 else 1.0), TY + (sy / abs(sy) * 36 if sy else 0)
    cyl('Dinner_Plate_%d' % i, px, py, TT, TT + 1.2, 24, 'MI_Linen_Ivory', DN, shadow=False)
    gx, gy_ = (px + 16, py - 12) if sy <= 0 else (px - 16, py + 12)
    cyl('Dinner_Glass_%d' % i, gx, gy_, TT, TT + 13, 6, 'MI_Mirror_Smoked', DN, shadow=False)
    rbox('Dinner_Napkin_%d' % i, px + random.uniform(-6, 6), py + random.uniform(-5, 5), TT + 1.2, 14, 10, 1.5, random.uniform(0, 180), 'MI_Linen_Ivory', DN, shadow=False)
# the fruit dish they passed the note over (the note itself is never found: C04 stays testimony)
cyl('Dinner_FruitDish', TX, TY, TT + 0.2, TT + 5, 34, 'MI_Majolica_Blue', DN)
for i in range(6):
    ang = i * 60.0
    fx, fy = TX + 9 * math.cos(math.radians(ang)), TY + 9 * math.sin(math.radians(ang))
    rot = unreal.Rotator(roll=random.uniform(0, 360), pitch=random.uniform(-40, 40), yaw=random.uniform(0, 360))
    if not place('Dinner_Lemon_%d' % i, LEMON, fx, fy, TT + 8, rot, 1.0, DN):
        cyl('Dinner_Lemon_%d' % i, fx, fy, TT + 5, TT + 11, 6, 'MI_Majolica_Yellow', DN, mesh=SPH)
cyl('Dinner_Bottle', TX - 62, TY + 6, TT + 0.2, TT + 22, 7.5, 'MI_Bottle_Green', DN)
cyl('Dinner_Bottle_Neck', TX - 62, TY + 6, TT + 22, TT + 31, 2.8, 'MI_Bottle_Green', DN)
cyl('Dinner_WaterCarafe', TX + 70, TY + 6, TT + 0.2, TT + 20, 10, 'MI_Mirror_Smoked', DN)       # Nico drinks only water
cyl('Dinner_WaterCarafe_Neck', TX + 70, TY + 6, TT + 20, TT + 26, 5, 'MI_Mirror_Smoked', DN)
CANDLES = [(TX - 38, TY - 4), (TX + 38, TY + 4)]
for i, (x, y) in enumerate(CANDLES):
    cyl('Dinner_Candle_%d_Base' % i, x, y, TT + 0.2, TT + 5, 11, BRASS, DN)
    cyl('Dinner_Candle_%d_Wax' % i, x, y, TT + 5, TT + 11, 2.2, 'MI_Linen_Ivory', DN)
    flame('Dinner_Candle_%d_Flame' % i, x, y, TT + 11.3, DN)
fab('Lounger_Terrace2', 'Bovenkamp_vintage_chair_1950s/Bovenkamp', -400, 800, 76, YAW_LOUNGER - 20, 0, DN)

# =====================================================================================================
# 4. LIGHT, MARKS
# =====================================================================================================
L = G + 'Lights'
for i, (x, y) in enumerate(CANDLES):          # all west of x = 630: the lemon walk and the study doors stay moonlit
    lamp('Candle_Dinner_%d' % i, x, y, TT + 17, 5, 380, 1900, 1, i == 0, L, GROUNDS_LAMP_SCALE)

MK = G + 'Marks'
mark('Mark_C12', AX, AY, AT + 1.0, 0, MK, ['Evidence', 'C12', 'C16'])
mark('Mark_Enzo_2249', AX - 10, AY - 62, 0, 60, MK, ['Staging', 'Enzo'])                      # where he stood to burn the page
mark('Mark_Lucia_2249', WX1 - 62, (BENCH_Y0 + BENCH_Y1) / 2.0, 0, 180, MK, ['Staging', 'Lucia'])   # on the bench, looking west down the walk
mark('Mark_Nico_T1', -660 - TREAD * 3.5, (SY0 + SY1) / 2.0, -RISE * 4, 0, MK, ['Staging', 'Nico'])  # on the steps, looking east to the study doors
mark('Mark_Walk_RoomTone', 2300, 565, 170, 0, MK, ['RoomTone'])

if SAVE:
    les.save_current_level()
report('grounds', retired_actors=retired, climber_pieces=ivy_n, balusters=nbal[0], trees=len(TREES_X))
