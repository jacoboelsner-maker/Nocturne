# M5: the study (studio), the crime scene. Design, dimensions and the reasons are in docs/ROOMS.md.
# Builds the room north of the existing study wall in Lvl_Parlor: shell, panelling, doors, furniture,
# two lights, locked exposure, evidence marks and (optionally) stand-ins for the body and clue objects.
# Run: villa_kit.py + study_values.py + this file, through unreal-mcp execute_python, after
# build_parlor_blockout.py, create_materials.py and dress_parlor.py.
# Idempotent: deletes and rebuilds everything in the outliner folder Study/. It hides two placeholder
# actors it does not own (see retire() below) and nothing in Blockout/, Dressing/, Lighting/ or Gameplay/.
#
# Interior: x 630..1400 (7.7 m), y -150..400 (5.5 m), z 0..400. West wall is the parlor's east wall.
# South wall and the French doors (x 930..1090) already exist from the parlor blockout.
random.seed(1962)
open_level()
clear('Study')

X0, X1, Y0, Y1, H = 630.0, 1400.0, -150.0, 400.0, 400.0
S = 'Study/'
ensure_mat('MI_Rug_Plum', '#3A1830', 0.95)
ensure_mat('MI_Leather_Brown', '#3A2416', 0.45)
ensure_mat('MI_Silk_Red', '#B3122B', 0.35)                      # the scarf: the only red in the room (STYLE.md)
ensure_mat('MI_Lampshade_Green', '#1E5C3F', 0.30, 0.0, 3.0, '#4FBF86')
ensure_mat('MI_Perfume_Amber', '#B8762A', 0.08)
ensure_mat('MI_Book_Green', '#22382C', 0.7)
ensure_mat('MI_Book_Navy', '#1B2440', 0.7)
ensure_mat('MI_Book_Tan', '#7A5A38', 0.7)
ensure_mat('MI_Paper_Ivory', '#E8DFC8', 0.85)
WAL, BRASS, LIME = 'MI_Walnut_Dark', 'MI_Brass', 'MI_Limestone_Honey'

# ---------- 1. the French doors: hand over from the M2 placeholder ----------
# The closed placeholder door and its painted split line give way to two real leaves. The game opens the
# study at reveal R1 by removing Gate_Study_R1 and swinging the leaves (both are found by tag).
retire(['Door_Study_French_Closed', 'StudyDoor_Split'])
D = S + 'Doors'
glass = GLASS_MATERIAL if (GLASS_MATERIAL and eal.does_asset_exist(GLASS_MATERIAL)) else None
if GLASS_MATERIAL and not glass:
    warn.append('GLASS_MATERIAL not found, door frames left unglazed')
SG = 'MI_Shutter_Green'


def leaf(name, ox, oy, yaw):
    # local: hinge at the origin, the leaf runs 77 along +X, 5 thick along +Y, 2..176 high
    f = Frame(name, ox, oy, yaw, D)
    f.box('Stile_Hinge', 0, 0, 2, 7, 5, 176, SG, collide=True)
    f.box('Stile_Lock', 70, 0, 2, 77, 5, 176, SG, collide=True)
    f.box('Rail_Top', 7, 0, 168, 70, 5, 176, SG)
    f.box('Rail_Bottom', 7, 0, 2, 70, 5, 22, SG, collide=True)
    for i, z in enumerate((70, 119)):
        f.box('Bar_%d' % i, 7, 1.5, z, 70, 3.5, z + 2.5, SG)
    if glass:
        f.box('Glass', 7, 2, 22, 70, 3, 168, glass, shadow=False)
    f.cyl('Handle_In', 73.5, -2.5, 97, 102, 3.5, BRASS, mesh=SPH)
    f.cyl('Handle_Out', 73.5, 7.5, 97, 102, 3.5, BRASS, mesh=SPH)
    root = f.weld(movable=True)
    setp(root, tags=[unreal.Name('StudyDoor'), unreal.Name(name)])
    return root


swing = 95.0 if STUDY_DOORS_OPEN else 0.0
leaf('StudyDoor_W', 932, 411, -swing)
leaf('StudyDoor_E', 1088, 416, 180.0 + (swing if STUDY_DOORS_OPEN else STUDY_DOOR_AJAR))
if not STUDY_DOORS_OPEN:
    g = box('Gate_Study_R1', 930, 402, 0, 1090, 410, 260, WAL, S + 'Gates', collide=True, visible=False)
    setp(g, tags=[unreal.Name('Gate.R1')])

# ---------- 2. shell ----------
SH = S + 'Shell'
box('Study_Floor', X0, Y0 - 30, -20, X1 + 30, Y1 + 30, 0, 'MI_Terracotta', SH, collide=True)
box('Study_Ceiling', X0 - 30, Y0 - 30, H, X1 + 30, Y1 + 30, H + 20, 'MI_Plaster_White', SH, collide=True)
HD0, HD1 = 1180.0, 1280.0                      # hall door: open at 23:00 in the opening, locked by Enzo at 23:10 and for all of play
box('StudyN_Wall_W', X0, Y0 - 30, 0, HD0, Y0, H, 'MI_Plaster_White', SH, collide=True)
box('StudyN_Wall_E', HD1, Y0 - 30, 0, X1 + 30, Y0, H, 'MI_Plaster_White', SH, collide=True)
box('StudyN_Wall_OverDoor', HD0, Y0 - 30, 220, HD1, Y0, H, 'MI_Plaster_White', SH, collide=True)
box('StudyE_Wall', X1, Y0, 0, X1 + 30, Y1, H, 'MI_Stucco_White', SH, collide=True)
box('Door_StudyHall_Locked', HD0, Y0 - 12, 0, HD1, Y0 - 6, 220, WAL, D, collide=True)

# ---------- 3. architecture: walnut panelling to 240, beams, door surround, curtains ----------
A = S + 'Architecture'
PH = 240.0
runs = [('W', X0, Y0, X0 + 3, Y1), ('E', X1 - 3, Y0, X1, Y1), ('N_W', X0 + 3, Y0, HD0 - 12, Y0 + 3), ('N_E', HD1 + 12, Y0, X1 - 3, Y0 + 3),
        ('S_W', X0 + 3, Y1 - 3, 925, Y1), ('S_E', 1095, Y1 - 3, X1 - 3, Y1)]
for nm, x0, y0, x1, y1 in runs:
    box('Study_Panel_' + nm, x0, y0, 18, x1, y1, PH, WAL, A)
    along_x = (x1 - x0) > (y1 - y0)
    length = (x1 - x0) if along_x else (y1 - y0)
    # skirting and cap rail stand 1.5 cm proud of the panel, into the room
    inx0, inx1 = (x0, x1) if along_x else ((x0, x1 + 1.5) if nm == 'W' else (x0 - 1.5, x1))
    iny0, iny1 = (y0, y1) if not along_x else ((y0, y1 + 1.5) if nm.startswith('N') else (y0 - 1.5, y1))
    box('Study_Skirt_' + nm, inx0, iny0, 0, inx1, iny1, 18, WAL, A)
    box('Study_CapRail_' + nm, inx0, iny0, PH, inx1, iny1, PH + 6, WAL, A)
    n = max(1, int(round(length / 80.0)))
    for i in range(n + 1):
        t = i * length / n
        if along_x:
            bx = min(max(x0 + t - 2, x0), x1 - 4)
            box('Study_Batten_%s_%d' % (nm, i), bx, iny0, 18, bx + 4, iny1, PH, WAL, A, shadow=False)
        else:
            by = min(max(y0 + t - 2, y0), y1 - 4)
            box('Study_Batten_%s_%d' % (nm, i), inx0, by, 18, inx1, by + 4, PH, WAL, A, shadow=False)
for i, x in enumerate((760, 1015, 1270)):
    box('Study_Beam_%d' % i, x - 10, Y0, 372, x + 10, Y1, H, WAL, A)
# Hall door surround, knob and keyhole plate
box('HallDoor2_Arch_W', HD0 - 12, Y0, 0, HD0, Y0 + 4, 232, LIME, A)
box('HallDoor2_Arch_E', HD1, Y0, 0, HD1 + 12, Y0 + 4, 232, LIME, A)
box('HallDoor2_Arch_Top', HD0 - 12, Y0, 220, HD1 + 12, Y0 + 4, 232, LIME, A)
cyl('HallDoor2_Knob', HD1 - 10, Y0 - 4, 97, 103, 6, BRASS, A, mesh=SPH)
box('HallDoor2_Keyplate', HD1 - 11.5, Y0 - 6.4, 80, HD1 - 8.5, Y0 - 6, 90, BRASS, A, shadow=False)
# Curtains drawn back beside the French doors, plum velvet on a brass rod
for nm, x0, x1 in (('W', 882, 924), ('E', 1096, 1138)):
    box('StudyCurtain_' + nm, x0, 387, 12, x1, 396, 300, 'MI_Velvet_Plum', A)
box('StudyCurtainRod', 870, 390, 300, 1150, 393, 303, BRASS, A, shadow=False)
box('Study_Rug', 740, -40, 0, 1180, 340, 1, 'MI_Rug_Plum', A, shadow=False)

# ---------- 4. the desk ----------
F = S + 'Furniture'
P = S + 'Props'
DX0, DX1, DY0, DY1, T = 810.0, 990.0, 80.0, 165.0, 76.0     # footprint and top height of the desk built from shapes
desk = fab('Desk', 'Antique_Desk/', 900, 122.5, DESK_H, YAW_DESK, 0, F) if USE_FAB_DESK else None
if desk:
    o, e = desk.get_actor_bounds(False)
    DX0, DX1, DY0, DY1, T = o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z + e.z
    warn.append('Fab desk footprint x %.0f..%.0f y %.0f..%.0f top %.0f: check the kneehole is open to the south (clue C06 lies under its south edge) and that the added open drawer on the north-east meets a real drawer' % (DX0, DX1, DY0, DY1, T))
else:
    d = Frame('Desk', 900, 122.5, 0, F)
    d.box('Top', -90, -42.5, 72, 90, 42.5, 76, WAL)
    d.box('Inlay', -72, -30, 76, 72, 30, 76.3, 'MI_Baize_Green', shadow=False)
    for nm, x0, x1 in (('W', -88, -30), ('E', 30, 88)):
        d.box('Pedestal_' + nm, x0, -40, 8, x1, 40, 72, WAL)
        d.box('Plinth_' + nm, x0 + 2, -38, 0, x1 - 2, 38, 8, WAL)
        for k, z in enumerate((22, 42, 62)):
            if nm == 'E' and k == 2:
                continue                          # this drawer stands open, built below
            d.cyl('Pull_%s_%d' % (nm, k), (x0 + x1) / 2.0, -41, z - 1.5, z + 1.5, 3, BRASS, mesh=SPH)
    d.box('Frieze', -30, -40, 64, 30, -36, 72, WAL)        # shallow rail on the sitter's side; the kneehole is open right through
# The top drawer of the east pedestal stands open on the sitter's (north) side: the cheque book (C09) is in it.
dr = Frame('DeskDrawer', DX1 - 30, DY0, 0, F)
dr.box('Bottom', -26, -24, T - 18, 26, 2, T - 16.5, WAL)
dr.box('Front', -26, -25.5, T - 18, 26, -24, T - 6, WAL)
dr.box('Side_W', -26, -24, T - 16.5, -24.5, 2, T - 8, WAL)
dr.box('Side_E', 24.5, -24, T - 16.5, 26, 2, T - 8, WAL)
dr.cyl('Pull', 0, -26.5, T - 13.5, T - 10.5, 3, BRASS, mesh=SPH)
box('Desk_Collision', DX0, DY0, 0, DX1, DY1, T, WAL, F, collide=True, visible=False)
CX = (DX0 + DX1) / 2.0                                       # the sitter's centre line

# Arturo's chair, pushed in at the north side, facing south across the desk to the sea
ch = Frame('DeskChair', CX, DY0 - 30, 90, F)
LB = 'MI_Leather_Brown'
ch.box('Seat', -28, -30, 38, 30, 30, 48, LB, collide=True)
ch.box('Back', -34, -30, 48, -24, 30, 104, LB)
ch.box('Arm_L', -24, -34, 48, 22, -28, 66, WAL)
ch.box('Arm_R', -24, 28, 48, 22, 34, 66, WAL)
ch.cyl('Column', 0, 0, 8, 38, 7, BRASS)
ch.cyl('Base', 0, 0, 0, 8, 56, WAL)
# The visitor's chair south of the desk, where Lucia sat with her brandy, left a little askew
vx, vy, vyaw = CX - 52, DY1 + 78, -70.0      # west of the moon's path to the kneehole
if not fab('VisitorChair', 'Megascans/3D/Wooden_Chair_uknjbb2bw/Medium/uknjbb2bw_tier_2/StaticMeshes/uknjbb2bw_tier_2', vx, vy, 86, YAW_CARD_CHAIR + vyaw, 0, F, collide=True):
    v = Frame('VisitorChair', vx, vy, vyaw, F)
    v.box('Seat', -22, -22, 43, 22, 22, 47, 'MI_Linen_Ivory', collide=True)
    v.box('Back', -22, -22, 47, -18, 22, 90, WAL)
    for i, (lx, ly) in enumerate(((-21, -21), (17, -21), (-21, 17), (17, 17))):
        v.box('Leg_%d' % i, lx, ly, 0, lx + 4, ly + 4, 43, WAL)

# ---------- 5. north wall: credenza with the blackout candle, decanter and clock; the 1949 poster ----------
CR = Frame('Credenza', 900, -124.5, 0, F)
CR.box('Body', -100, -22.5, 8, 100, 22.5, 85, WAL, collide=True)
CR.box('Plinth', -96, -20, 0, 96, 20, 8, WAL)
CR.box('Top', -102, -23, 85, 102, 24, 87, 'MI_Marble_White')
for i, x in enumerate((-75, -25, 25, 75)):
    CR.cyl('Pull_%d' % i, x, 23.5, 55, 58, 3, BRASS, mesh=SPH)
CT = 87.0
# The single candle Arturo kept for the blackout. Out by default: CASE.md does not say it was left burning
# (STUDY_CANDLE_LIT is a director's call).
cnx, cny = 870.0, -122.0
cyl('StudyCandle_Dish', cnx, cny, CT, CT + 1.5, 11, BRASS, P)
cyl('StudyCandle_Stem', cnx, cny, CT + 1.5, CT + 5, 3.2, BRASS, P)
cyl('StudyCandle_Wax', cnx, cny, CT + 5, CT + 10, 2.2, 'MI_Linen_Ivory', P)
NS = unreal.load_asset('/Game/Vefects/Candle_VFX/VFX/Candle_Flames/Particles/NS_Candle_Flame_01') if STUDY_CANDLE_LIT else None
if STUDY_CANDLE_LIT:
    bead = cyl('StudyCandle_Flame', cnx, cny, CT + 10.3, CT + 13, 1.2, 'MI_Candle_Flame', P, shadow=False, mesh=SPH)
if NS:
    fx = eas.spawn_actor_from_object(NS, unreal.Vector(cnx, cny, CT + 10.3))
    fx.set_actor_label('StudyCandle_Flame_VFX')
    fx.set_folder_path(P)
    setp(bead.static_mesh_component, visible=False)
if not fab('Study_Decanter', 'Faceted_Glass_Decanter_with_Stopper/Decanter', 935, -124, 27, 20, CT, P):
    cyl('Study_Decanter', 935, -124, CT, CT + 20, 9, 'MI_Perfume_Amber', P)
    cyl('Study_Decanter_Stopper', 935, -124, CT + 20, CT + 26, 4, 'MI_Mirror_Smoked', P, mesh=SPH)
cyl('Arturo_Glass', 960, -116, CT, CT + 8, 6.5, 'MI_Mirror_Smoked', P)          # his own brandy, no lipstick: not a clue
if not fab('Study_Clock', 'Antique_Mantel_Clock/', 822, -126, 30, YAW_MANTEL_CLOCK, CT, P):
    box('Study_Clock', 808, -136, CT, 836, -118, CT + 30, WAL, P)
    cyl('Study_Clock_Face', 822, -117.6, CT + 9, CT + 25, 16, BRASS, P, shadow=False, mesh=SPH)
# Framed advertising poster for Notturno, 1949 (Lucia was its face). The picture itself is owed: see docs/ROOMS.md.
box('Poster_Notturno_Frame', 846, Y0 + 3, 118, 954, Y0 + 5.5, 262, BRASS, P)
box('Poster_Notturno_Canvas', 850, Y0 + 5.5, 122, 950, Y0 + 6, 258, 'MI_Sea_Night', P, shadow=False)

# ---------- 6. west wall: the perfume cabinet ----------
VC = Frame('PerfumeCabinet', X0 + 3, 170, 0, F)          # local +X points into the room (east)
VC.box('Base', 0, -100, 0, 40, 100, 80, WAL, collide=True)
VC.box('Back', 0, -100, 80, 2, 100, 210, WAL)
VC.box('Side_N', 0, -100, 80, 40, -97, 210, WAL, collide=True)
VC.box('Side_S', 0, 97, 80, 40, 100, 210, WAL, collide=True)
VC.box('Top', 0, -102, 210, 42, 102, 215, WAL)
k = 0
for z in (80.0, 122.0, 164.0):
    if z > 80:
        VC.box('Shelf_%d' % int(z), 2, -97, z - 1.2, 38, 97, z, 'MI_Mirror_Smoked', shadow=False)
    for y in range(-80, 81, 32):
        h = random.choice((9, 11, 13, 15))
        dia = random.choice((5, 6, 7))
        jx = random.uniform(14, 24)
        VC.cyl('Bottle_%d' % k, jx, y, z, z + h, dia, 'MI_Perfume_Amber', shadow=False)
        VC.cyl('Bottle_%d_Stopper' % k, jx, y, z + h, z + h + 3.5, 3.2, BRASS if k % 3 == 0 else 'MI_Mirror_Smoked', shadow=False, mesh=SPH)
        k += 1

# ---------- 7. east wall: bookcases ----------
units = [(1378, 5), (1378, 225)] if USE_FAB_BOOKCASE else []
got = [fab('Bookcase_%d' % i, 'Antique_Bookcase/', x, y, 232, YAW_BOOKCASE, 0, F, collide=True) for i, (x, y) in enumerate(units)]
if got and all(got):
    warn.append('Fab bookcases placed: fill the shelves by hand from Leather_Books, or set USE_FAB_BOOKCASE = False')
else:
    for g in got:
        if g:
            eas.destroy_actor(g)
    BK = Frame('Bookcase', X1 - 3, 115, 180, F)           # local +X points into the room (west)
    BK.box('Carcass_Back', 0, -220, 0, 2, 220, 236, WAL)
    BK.box('Carcass_Base', 0, -220, 0, 36, 220, 14, WAL, collide=True)
    BK.box('Carcass_Top', 0, -222, 236, 38, 222, 242, WAL)
    for i, y in enumerate((-220, -73, 73, 217)):
        BK.box('Upright_%d' % i, 0, y, 14, 36, y + 3, 236, WAL, collide=True)
    cols = ('MI_Book_Green', 'MI_Book_Navy', 'MI_Book_Tan', 'MI_Leather_Brown')
    nb = 0
    for si, z in enumerate((14, 52, 90, 128, 166, 202)):
        if si:
            BK.box('Shelf_%d' % si, 2, -217, z - 2.5, 36, 217, z, WAL)
        for bay0, bay1 in ((-217, -73), (-70, 73), (76, 217)):
            y = bay0 + random.uniform(0, 6)
            while y < bay1 - 14:
                w = min(random.uniform(14, 44), bay1 - y - 1)
                if random.random() < 0.14:
                    y += w * 0.6                       # a gap, or books leaning away
                    continue
                BK.box('Books_%d' % nb, random.uniform(8, 13), y, z, 34, y + w, z + random.uniform(22, 31), cols[nb % 4])
                nb += 1
                y += w + 0.6

# ---------- 8. reading corner by the doors (unlit) ----------
if not fab('ReadingChair', ['Leather_Chair/', 'Mid-Century_Modern_Armchair/Couch'], 1285, 285, 82, 215, 0, F, collide=True):
    rc = Frame('ReadingChair', 1285, 285, 215, F)
    rc.box('Base', -38, -38, 12, 38, 38, 42, LB, collide=True)
    rc.box('Back', -38, -38, 42, -24, 38, 92, LB)
    rc.box('Arm_L', -24, -38, 42, 34, -26, 62, LB)
    rc.box('Arm_R', -24, 26, 42, 34, 38, 62, LB)
cyl('ReadingTable', 1205, 345, 0, 54, 42, WAL, F, collide=True)
box('ReadingTable_Book', 1193, 335, 54, 1215, 350, 57, 'MI_Book_Navy', P)
cyl('ReadingLamp_Stem', 1340, 368, 0, 148, 4, BRASS, F)
cyl('ReadingLamp_Shade', 1340, 368, 126, 160, 42, 'MI_Linen_Ivory', F, shadow=False)      # switched off: no glow

# ---------- 9. on the desk: lamp and a perfumer's working things (dressing, not clues) ----------
lx, ly = DX1 - 20, DY0 + 18
if not fab('StudyDeskLamp', 'Vintage_desk_lamp/desk_lamp1', lx, ly, 38, YAW_DESK_LAMP, T, P):
    cyl('StudyDeskLamp_Base', lx, ly, T, T + 2, 16, BRASS, P)
    cyl('StudyDeskLamp_Stem', lx, ly, T + 2, T + 26, 2.5, BRASS, P)
    box('StudyDeskLamp_Shade', lx - 17, ly - 7, T + 26, lx + 17, ly + 7, T + 34, 'MI_Lampshade_Green', P, shadow=False)
for i in range(5):                                           # smelling strips fanned out
    rbox('SmellingStrip_%d' % i, DX0 + 22, DY1 - 16, T + 0.3 + i * 0.05, 14, 0.8, 0.1, -40 + i * 20, 'MI_Paper_Ivory', P, shadow=False)
for i, (bx, by) in enumerate(((DX0 + 12, DY1 - 30), (DX0 + 19, DY1 - 33))):
    cyl('SampleVial_%d' % i, bx, by, T + 0.3, T + 7, 2.6, 'MI_Perfume_Amber', P, shadow=False)

# ---------- 10. evidence marks (docs/EVIDENCE.md) and stand-ins ----------
MK = S + 'Marks'
E = {
    'Body': (CX, DY0 - 30, 0.0, 90.0),                        # seated in the desk chair, fallen forward across the desk
    'C05': (CX + 2, DY0 + 52, T + 12, 0.0),                   # the red scarf, round his neck
    'C06': (CX - 12, DY1 - 12, 0.8, 0.0),                     # the cufflink, on the floor under the desk's south edge
    'C07': (DX1 - 32, DY1 - 12, T + 0.3, 0.0),                # Lucia's brandy glass, the visitor's side of the desk
    'C08': (DX0 + 26, DY0 + 30, T + 0.3, 12.0),               # the letter file, west end of the desk
    'C09': (DX1 - 30, DY0 - 12, T - 16.5, 0.0),               # the cheque book, in the open drawer
    'C10': (DX1 - 52, DY0 + 12, T + 0.3, -100.0),             # the desk calendar, turned to the sitter
    'C11': (1010.0, 396.0, 100.0, -90.0),                     # the latch of the French doors
    'C11_Shell': (990.0, 318.0, 1.2, 0.0),                    # crushed shell on the rug inside the doors
}
for k_, (x, y, z, yaw) in E.items():
    mark('Mark_' + k_, x, y, z, yaw, MK, ['Evidence', k_.split('_')[0]] if k_ != 'Body' else ['Body'])
mark('Mark_Study_Entry', 1010, 360, 0, -90, MK, ['PlayerEntry'])
mark('Mark_Study_RoomTone', 1015, 125, 180, 0, MK, ['RoomTone'])

if STAND_INS:
    SI = S + 'StandIns'
    IV = 'MI_Linen_Ivory'                                       # white dinner jacket
    bx_, by_ = E['Body'][0], DY0
    box('SI_Body_Torso', bx_ - 22, by_ - 22, T, bx_ + 22, by_ + 44, T + 20, IV, SI)
    cyl('SI_Body_Head', bx_ + 2, by_ + 56, T + 1, T + 21, 21, 'MI_Limestone_Weathered', SI, mesh=SPH)
    box('SI_Body_Arm_L', bx_ - 40, by_ + 20, T, bx_ - 27, by_ + 78, T + 8, IV, SI)
    box('SI_Body_Arm_R', bx_ + 27, by_ + 10, T, bx_ + 40, by_ + 62, T + 8, IV, SI)
    box('SI_C05_Scarf_Neck', bx_ - 12, by_ + 42, T + 0.4, bx_ + 16, by_ + 47, T + 19, 'MI_Silk_Red', SI)
    rbox('SI_C05_Scarf_Tail', bx_ + 34, by_ + 58, T + 0.3, 46, 9, 0.6, 28, 'MI_Silk_Red', SI, shadow=False)
    x, y, z, _ = E['C06']
    cyl('SI_C06_Cufflink', x, y, 0.2, 1.8, 1.6, BRASS, SI, shadow=False, mesh=SPH)
    x, y, z, _ = E['C07']
    cyl('SI_C07_BrandyGlass', x, y, z, z + 9, 7, 'MI_Mirror_Smoked', SI, shadow=False)
    x, y, z, yaw = E['C08']
    rbox('SI_C08_LetterFile', x, y, z, 34, 25, 5, yaw, 'MI_Leather_Brown', SI)
    rbox('SI_C08_Carbon', x + 2, y - 1, z + 5, 21, 29.7, 0.2, yaw + 6, 'MI_Paper_Ivory', SI, shadow=False)
    x, y, z, _ = E['C09']
    box('SI_C09_ChequeBook', x - 9, y - 4, z, x + 9, y + 4, z + 1, 'MI_Book_Navy', SI, shadow=False)
    x, y, z, yaw = E['C10']
    rbox('SI_C10_Calendar_Base', x, y, z, 12, 7, 1.5, yaw, BRASS, SI)
    rbox('SI_C10_Calendar_Page', x, y, z + 1.5, 10, 1, 9, yaw, 'MI_Paper_Ivory', SI, shadow=False)
    x, y, z, _ = E['C11_Shell']
    for i in range(9):                                        # grit, thinning out toward the desk
        t = i / 8.0
        gx = x + (CX + 10 - x) * t * 0.8 + random.uniform(-9, 9)
        gy = y + (DY1 + 20 - y) * t * 0.8 + random.uniform(-7, 7)
        sz = random.uniform(2.0, 6.0) * (1.0 - 0.5 * t)
        rbox('SI_C11_Shell_%d' % i, gx, gy, 1.0, sz, sz * 0.7, 0.3, random.uniform(0, 180), 'MI_Shell_White', SI, shadow=False)

# ---------- 11. light: the desk lamp and the moon through the doors. Nothing else. ----------
L = S + 'Lights'
lamp('Lamp_Study_Desk', lx, ly, T + 30, 14, 420, 2700, 4, True, L, STUDY_LAMP_SCALE)
if STUDY_CANDLE_LIT:
    lamp('Candle_Study', cnx, cny, CT + 16, 5, 320, 1900, 1, True, L, STUDY_LAMP_SCALE)
exposure_volume('PPV_Study', X0, Y0, 0, X1, Y1, H, EXPOSURE_STUDY, 1.0, L)

if SAVE:
    les.save_current_level()
report('study', desk={'x0': DX0, 'x1': DX1, 'y0': DY0, 'y1': DY1, 'top': T}, marks=sorted(E.keys()), doors_open=STUDY_DOORS_OPEN)
