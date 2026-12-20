# M5: the service passage off the parlor's west wall, with the fuse cupboard (CASE.md section 1 and
# step 6: Enzo, as the Assassin, pulls the main fuse here at 22:45). Design in docs/ROOMS.md.
# A plain whitewashed back passage, 2.7 m x 1.4 m x 2.6 m, one bare bulb. It holds no clue and writes
# nothing in the notebook: every fuse is in place, because Enzo put the lights back at 22:50.
# Run: villa_kit.py + passage_values.py + this file, AFTER build_parlor_blockout.py and dress_parlor.py,
# and again whenever either is rerun (they put back the closed placeholder door).
# Idempotent: deletes and rebuilds everything in the outliner folder Passage/.
open_level()
clear('Passage')
retire(['Door_Service_Closed', 'ServiceDoor_Knob'], delete=True)
PS = 'Passage/'
ensure_mat('MI_Porcelain', '#EFEAE0', 0.25)
PL, WAL, BRASS = 'MI_Plaster_White', 'MI_Walnut_Dark', 'MI_Brass'
X0, X1, Y0, Y1, H = -900.0, -630.0, -340.0, -200.0, 260.0     # the doorway is y -320..-220 in the parlor wall at x -630..-600

SH = PS + 'Shell'
box('Passage_Floor', X0 - 30, Y0 - 30, -20, X1, Y1 + 30, 0, 'MI_Terracotta', SH, collide=True)
box('Passage_Ceiling', X0 - 30, Y0 - 30, H, X1, Y1 + 30, H + 20, PL, SH, collide=True)
box('Passage_Wall_N', X0 - 30, Y0 - 30, 0, X1, Y0, H, PL, SH, collide=True)
box('Passage_Wall_S', X0 - 30, Y1, 0, X1, Y1 + 30, H, PL, SH, collide=True)
box('Passage_Wall_W', X0 - 30, Y0, 0, X0, Y1, H, PL, SH, collide=True)
box('Passage_Wall_E_N', X1 - 1, Y0, 0, X1, -320, H, PL, SH)                       # skins the back of the parlor wall beside the doorway
box('Passage_Wall_E_S', X1 - 1, -220, 0, X1, Y1, H, PL, SH)
box('Passage_Wall_E_Over', X1 - 1, -320, 220, X1, -220, H, PL, SH)
box('Passage_Skirt_N', X0, Y0, 0, X1, Y0 + 2, 12, 'MI_Limestone_Honey', SH, shadow=False)
box('Passage_Skirt_S', X0, Y1 - 2, 0, X1, Y1, 12, 'MI_Limestone_Honey', SH, shadow=False)

# The service door: a plain painted door, hinged on the north jamb, standing open into the passage
D = PS + 'Doors'
f = Frame('ServiceDoor', -617, -320, 90.0 + PASSAGE_DOOR_OPEN, D)
f.box('Leaf', 0, 0, 0, 98, 4, 218, PL, collide=True)
f.cyl('Knob_Out', 90, -2.5, 97, 102, 5, BRASS, mesh=SPH)
f.cyl('Knob_In', 90, 6.5, 97, 102, 5, BRASS, mesh=SPH)
setp(f.weld(movable=True), tags=[unreal.Name('ServiceDoor')])

# The fuse cupboard on the end wall, facing the doorway: backboard, frame, open doors, six porcelain fuses, the main fuse
C = PS + 'FuseCupboard'
CY0, CY1, CZ0, CZ1 = -310.0, -230.0, 105.0, 195.0     # centred on the end wall
box('Fuse_Backboard', X0, CY0, CZ0, X0 + 2, CY1, CZ1, WAL, C)
box('Fuse_Frame_N', X0, CY0 - 3, CZ0 - 3, X0 + 12, CY0, CZ1 + 3, WAL, C)
box('Fuse_Frame_S', X0, CY1, CZ0 - 3, X0 + 12, CY1 + 3, CZ1 + 3, WAL, C)
box('Fuse_Frame_Top', X0, CY0, CZ1, X0 + 12, CY1, CZ1 + 3, WAL, C)
box('Fuse_Frame_Bottom', X0, CY0, CZ0 - 3, X0 + 12, CY1, CZ0, WAL, C)
for nm, hy, yaw, side in (('N', CY0 - 3, -30.0, 1), ('S', CY1 + 3, 30.0, -1)):      # two leaves, both swung clear of the fuses
    cd = Frame('Fuse_Door_' + nm, X0 + 12, hy, yaw, C)
    cd.box('Leaf', 0, 0 if side > 0 else -2, CZ0 - 3, 43, 2 if side > 0 else 0, CZ1 + 3, WAL)
    cd.cyl('Catch', 39, 3.5 * side, 148, 152, 3, BRASS, mesh=SPH)
k = 0
for z in (172.0, 148.0):
    for y in (CY0 + 14, CY0 + 32, CY0 + 50):
        box('Fuse_%d_Base' % k, X0 + 2, y - 5, z - 8, X0 + 5, y + 5, z + 8, 'MI_Porcelain', C, shadow=False)
        cyl('Fuse_%d_Cap' % k, X0 + 7, y, z - 3.5, z + 3.5, 7, 'MI_Porcelain', C, shadow=False, mesh=SPH)
        k += 1
box('Fuse_Main_Base', X0 + 2, CY0 + 60, 136, X0 + 5, CY0 + 78, 184, 'MI_Iron_Black', C, shadow=False)
box('Fuse_Main_Carrier', X0 + 5, CY0 + 63, 142, X0 + 12, CY0 + 75, 178, 'MI_Porcelain', C, shadow=False)   # the main fuse, pushed home: the lights are on
box('Fuse_Main_Handle', X0 + 12, CY0 + 67, 150, X0 + 15, CY0 + 71, 170, BRASS, C, shadow=False)
box('Fuse_Conduit', X0, CY0 + 38, CZ1 + 3, X0 + 3, CY0 + 42, H, 'MI_Iron_Black', C, shadow=False)
box('Fuse_Label', X0 + 2, CY0 + 14, 122, X0 + 2.3, CY0 + 52, 132, 'MI_Linen_Ivory', C, shadow=False)   # blank card; any lettering is owed (PROPS_TEXT.md has none)

# A back passage's few things: a shelf with a storm lantern, a row of pegs. Nothing to pick up.
P = PS + 'Props'
box('Passage_Shelf', -850, Y0, 150, -730, Y0 + 20, 153, WAL, P)
for i, x in enumerate((-840, -740)):
    box('Passage_Shelf_Bracket_%d' % i, x, Y0, 138, x + 3, Y0 + 16, 150, 'MI_Iron_Black', P, shadow=False)
cyl('StormLantern_Base', -790, Y0 + 10, 153, 158, 11, BRASS, P)
cyl('StormLantern_Glass', -790, Y0 + 10, 158, 172, 8, 'MI_Mirror_Smoked', P, shadow=False)
cyl('StormLantern_Top', -790, Y0 + 10, 172, 176, 9, BRASS, P)
box('Passage_PegRail', -850, Y1 - 3, 165, -720, Y1, 172, WAL, P)
for i, x in enumerate(range(-840, -720, 28)):
    cyl('Passage_Peg_%d' % i, x, Y1 - 6, 166, 171, 3, WAL, P, shadow=False, mesh=SPH)

# Light: one bare bulb on a flex. The only light in here.
L = PS + 'Lights'
BX, BY = -770.0, -270.0
cyl('Bulb_Flex', BX, BY, 222, H, 0.8, 'MI_Iron_Black', P, shadow=False)
cyl('Bulb_Holder', BX, BY, 216, 222, 3.5, BRASS, P, shadow=False)
cyl('Bulb', BX, BY, 208, 216, 6.5, 'MI_Lampshade_Cream', P, shadow=False, mesh=SPH)
lamp('Bulb_Passage', BX, BY, 204, 12, 380, 2700, 3, True, L, PASSAGE_LAMP_SCALE)
exposure_volume('PPV_Passage', X0, Y0, 0, X1 + 30, Y1, H, EXPOSURE_PASSAGE, 1.0, L)
mark('Mark_FuseCupboard', X0 + 60, (CY0 + CY1) / 2.0, 0, 180, PS + 'Marks', ['Staging', 'Fuse'])

if SAVE:
    les.save_current_level()
report('passage', door_open_degrees=PASSAGE_DOOR_OPEN)
