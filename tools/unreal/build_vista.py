# M5: what lies around the villa: the cliff it stands on, the cove and the jetty (a set for the opening),
# the fishing lamps out at sea, and Capri's lights two kilometres north. Design in docs/ROOMS.md, section 5.
# Everything here is seen from a distance. Only the jetty deck can be stood on.
# By default this builds what the terrace sees: the sea, the cliff, the rock arm and the fishing lamps.
# The jetty, Capri and their marks wait for the director's call: set BUILD_JETTY_SET = True to build them.
# Run: villa_kit.py + vista_values.py + this file, through unreal-mcp execute_python, after build_grounds.py.
# Idempotent: deletes and rebuilds everything in the outliner folder Vista/. It removes nothing else.
# The cliff masses are plain limestone blocks: right as dark shapes at night, and the place to stand
# Megascans Limestone Rocks (FAB_SHORTLIST.md, item 8) when someone dresses them in the editor.
random.seed(1962)
open_level()
clear('Vista')
V = 'Vista/'
SEA_Z = -3000.0
ensure_mat('MI_Capri_Night', '#0B1226', 1.0)
ensure_mat('MI_Light_Warm', '#FFC872', 0.9, 0.0, 60.0, '#FFB45A')
ensure_mat('MI_Lamp_Acetylene', '#FFF1D0', 0.9, 0.0, 90.0, '#FFF1D0')
ensure_mat('MI_Roof_Terracotta', '#7A4630', 0.8)
LW, STUCCO, WAL, IRON = 'MI_Limestone_Weathered', 'MI_Stucco_White', 'MI_Walnut_Dark', 'MI_Iron_Black'

# ---------- 1. the sea, all the way round (the M2 sea only lies to the south) ----------
# The M2 sea slab lies 4 cm above this one and showed as a pale rectangle from the terrace (first editor run): hide it.
for _a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if _a.get_actor_label() == 'Sea' and str(_a.get_folder_path()) == 'Blockout/Terrace':
        _a.set_actor_hidden_in_game(True); _a.set_is_temporarily_hidden_in_editor(True)
box('Sea_Far', -700000, -700000, SEA_Z - 24, 700000, 700000, SEA_Z - 4, 'MI_Sea_Night', V + 'Sea', shadow=False)

# ---------- 2. the island: the cliff under the house and terrace ----------
C = V + 'Cliff'
box('Cliff_Main', -630, -2600, SEA_Z, 3400, 960, -21, LW, C)                 # under the house, terrace and lemon walk
box('Cliff_West', -1800, -2600, SEA_Z, -630, 1100, -181, LW, C)              # under the garden steps and the lower garden
for i in range(9):                                                           # buttresses that break up the south face
    x = -1500 + i * 560 + random.uniform(-120, 120)
    w, d = random.uniform(420, 760), random.uniform(260, 520)
    rbox('Cliff_Buttress_%d' % i, x, 980 + d * 0.3, SEA_Z, w, d, random.uniform(1500, 2800), random.uniform(-14, 14), LW, C)
for i in range(12):                                                          # fallen rock at the waterline
    x = -1900 + i * 450 + random.uniform(-150, 150)
    s = random.uniform(160, 420)
    rbox('Cliff_Rock_%d' % i, x, 1250 + random.uniform(-80, 260), SEA_Z - 40, s, s * random.uniform(0.6, 1.0), s * random.uniform(0.5, 0.9), random.uniform(0, 90), LW, C)

# ---------- 3. the arm of rock that curls from the island's south-east round to the jetty ----------
# It runs EAST of the jetty, so the view north from the jetty is open water all the way to Capri, and
# the view north-north-east to the villa crosses the cove. It ends in a low causeway at deck height.
# The jetty stands 90 m west of the villa's line, so the villa's own island hides only Capri's eastern hill.
JX, JY, DECK = -9000.0, 13000.0, SEA_Z + 130.0
ARM = [(3000, 3200, -600), (2400, 7200, -1300), (0, 11000, -2100), (-3300, 13600, -2700), (-6200, 13300, DECK - 8), (-8200, 12900, DECK - 8)]
prev = (2900, 700)
for i, (x, y, top) in enumerate(ARM):
    yaw = math.degrees(math.atan2(y - prev[1], x - prev[0]))
    length = math.hypot(x - prev[0], y - prev[1]) + 900
    rbox('Cliff_Arm_%d' % i, (x + prev[0]) / 2.0, (y + prev[1]) / 2.0, SEA_Z, length, max(900, 2000 - i * 250), top - SEA_Z, yaw, LW, C)
    prev = (x, y)

# Held back: the jetty, Capri and their marks are built only when BUILD_JETTY_SET is True (vista_values.py).
# Nobody has decided that the jetty is ever shown (ROOMS.md section 4, open call 7), and none of it is seen from the three rooms.
if BUILD_JETTY_SET:
    # ---------- 4. the jetty: where the detective stood at 22:45, and where the police launch ties up at dawn ----------
    # Local +X runs out to sea (south). With yaw 90, local +Y is WEST and local -Y is EAST.
    J = V + 'Jetty'
    j = Frame('Jetty', JX, JY, 90.0, J)                                          # local +X runs out to sea (south)
    j.box('Shelf', -900, -600, SEA_Z - 0, 80, 700, DECK - 2, LW, collide=True)   # the rock it springs from
    j.box('Deck', 0, -150, DECK - 30, 1600, 150, DECK, 'MI_Paving_Stone', collide=True)
    for i, x in enumerate(range(200, 1601, 350)):
        for side in (-1, 1):
            j.cyl('Pile_%d_%s' % (i, 'E' if side < 0 else 'W'), x, side * 135, SEA_Z - 40, DECK - 30, 38, LW)
    for i, (x, y) in enumerate(((500, -120), (500, 120), (1450, -120), (1450, 120))):
        j.cyl('Bollard_%d' % i, x, y, DECK, DECK + 38, 22, IRON)
        j.cyl('Bollard_%d_Cap' % i, x, y, DECK + 38, DECK + 44, 30, IRON)
    for nm, y0, y1, x0, x1 in (('E', -165, -150, 0, 1600), ('W', 150, 165, 0, 1600), ('End', -165, 165, 1600, 1615)):
        j.box('Blocker_' + nm, x0, y0, DECK, x1, y1, DECK + 200, LW, collide=True).set_actor_hidden_in_game(True)
    for a in j.parts[-3:]:
        setp(a.static_mesh_component, visible=False, cast_shadow=False)
    j.box('Blocker_Shore', -40, -700, DECK, -20, 700, DECK + 200, LW, collide=True)
    setp(j.parts[-1].static_mesh_component, visible=False, cast_shadow=False)
    # one iron lamp post at the root of the jetty, an oil lantern
    j.cyl('Lamp_Post', 60, -120, DECK, DECK + 270, 8, IRON)
    j.box('Lamp_Arm', 60, -122, DECK + 262, 100, -118, DECK + 266, IRON)
    j.box('Lamp_Lantern', 88, -132, DECK + 228, 112, -108, DECK + 262, 'MI_Lampshade_Cream', shadow=False)
    lx, ly = j.pt(100, -120)
    lamp('Lamp_Jetty', lx, ly, DECK + 222, 6, 700, 2200, 4, True, V + 'Lights', VISTA_LAMP_SCALE)
    # the boathouse, shut and dark (CASE.md: the radio-telephone is in the boathouse; it is not a room of the game)
    j.box('Boathouse_Walls', -620, 220, DECK - 2, -120, 620, DECK + 300, STUCCO, collide=True)
    j.box('Boathouse_Roof', -650, 190, DECK + 300, -90, 650, DECK + 318, 'MI_Roof_Terracotta')
    j.box('Boathouse_Door', -119.5, 340, DECK - 2, -116, 500, DECK + 230, WAL)
    for i in range(6):                                                           # the first flight of the cliff steps, climbing north into the dark
        j.box('CliffStep_%d' % i, -160 - i * 60, -420, DECK - 2, -100 - i * 60, -240, DECK + 20 + i * 22, LW)

# ---------- 5. lampare: fishing boats out to the south, each with one hard white lamp ----------
B = V + 'Boats'
for i in range(FISHING_BOATS):
    ang = math.radians(random.uniform(35, 145))                              # a fan across the southern horizon
    dist = random.uniform(45000, 160000)
    bx, by = dist * math.cos(ang), 2000 + dist * math.sin(ang)
    yaw = random.uniform(0, 180)
    rbox('Lampara_%d_Hull' % i, bx, by, SEA_Z - 10, 520, 170, 70, yaw, WAL, B, shadow=False)
    lx_, ly_ = bx + 230 * math.cos(math.radians(yaw)), by + 230 * math.sin(math.radians(yaw))
    cyl('Lampara_%d_Post' % i, lx_, ly_, SEA_Z + 60, SEA_Z + 150, 6, IRON, B, shadow=False)
    cyl('Lampara_%d_Lamp' % i, lx_, ly_, SEA_Z + 150, SEA_Z + 150 + BOAT_LAMP_SIZE, BOAT_LAMP_SIZE, 'MI_Lamp_Acetylene', B, shadow=False, mesh=SPH)

if BUILD_JETTY_SET:
    # ---------- 6. Capri, two kilometres north: two dark hills, a saddle, and its lights ----------
    K = V + 'Capri'
    CY = -280000.0                                                               # the island's spine; the saddle's south shore is 2 km from the villa
    HILLS = [('Solaro', -170000.0, CY, 190000.0, 110000.0, 58900.0),             # name, x, y, half-length, half-depth, height
             ('Tiberio', 210000.0, CY - 20000, 130000.0, 90000.0, 33500.0),
             ('Saddle', 30000.0, CY, 150000.0, 80000.0, 15000.0)]
    for nm, hx, hy, rx, ry, hh in HILLS:
        a = eas.spawn_actor_from_object(SPH, unreal.Vector(hx, hy, SEA_Z))
        a.set_actor_scale3d(unreal.Vector(rx / 50.0, ry / 50.0, hh / 50.0))
        _finish(a, 'Capri_' + nm, K, 'MI_Capri_Night', False, False)
    n = 0
    while n < CAPRI_LIGHTS:
        hi = (0, 2, 2, 1, 2)[n % 5]                                              # most lights on the saddle: the town and Marina Piccola
        nm, hx, hy, rx, ry, hh = HILLS[hi]
        u = random.uniform(*((-0.85, 0.5), (-0.2, 0.85), (-0.3, 0.3))[hi])       # along the island; the saddle's lights are the town, bunched at its middle
        up = random.uniform(0.03, 0.55) ** 1.4                                   # fraction of the hill's height; thicker near the shore
        r = math.sqrt(max(0.0, 1.0 - up * up))
        px = hx + rx * u * r
        py = hy + ry * math.sqrt(max(0.0, 1.0 - u * u)) * r                      # the south face, toward the villa
        cyl('Capri_Light_%d' % n, px, py + 600, SEA_Z + hh * up, SEA_Z + hh * up + CAPRI_LIGHT_SIZE, CAPRI_LIGHT_SIZE,
            'MI_Light_Warm', K, shadow=False, mesh=SPH)
        n += 1

# ---------- 7. marks for the opening, the dawn and the cameras ----------
MK = V + 'Marks'
mark('Mark_Cam_Terrace_South', 0, 880, 165, 90, MK, ['Camera', 'Vista'])                       # from the balustrade, out to the fishing lamps
if BUILD_JETTY_SET:
    ex, ey = j.pt(1420, 0)
    mark('Mark_Opening_Jetty', ex, ey, DECK, -90, MK, ['Staging', 'Opening'])     # at the jetty's end, facing north to Capri
    mark('Mark_Cam_Jetty_Villa', ex, ey, DECK + 165, math.degrees(math.atan2(432 - ey, 0 - ex)), MK, ['Camera', 'Opening'])   # turns to the villa as it goes dark
    wx, wy = j.pt(800, 330)
    mark('Mark_Launch_Dawn', wx, wy, SEA_Z, 90, MK, ['Staging', 'Dawn'])                           # the Carabinieri launch, west side of the jetty

if SAVE:
    les.save_current_level()
report('vista', jetty_set=BUILD_JETTY_SET, capri_lights=n if BUILD_JETTY_SET else 0, boats=FISHING_BOATS, jetty={'x': JX, 'y': JY, 'deck': DECK})
