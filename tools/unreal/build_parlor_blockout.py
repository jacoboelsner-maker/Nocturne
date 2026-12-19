# Builds the M2 greybox of the parlor and the terrace edge in /Game/Nocturne/Maps/Lvl_Parlor.
# Idempotent: rerunning deletes everything in the Blockout/, Lighting/ and Gameplay/ outliner folders and rebuilds.
# Units: cm. Axes: +X east, +Y south (toward the sea), +Z up. Origin: parlor floor centre.
# Run through unreal-mcp execute_python (tools/mcp.ps1: Invoke-UnrealPython).

LEVEL = '/Game/Nocturne/Maps/Lvl_Parlor'
CUBE = '/Game/LevelPrototyping/Meshes/SM_Cube'
MAT_WALL = '/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray'
MAT_FLOOR = '/Game/LevelPrototyping/Materials/MI_PrototypeGrid_TopDark'
MAT_PROP = '/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray_02'

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
else:
    les.new_level(LEVEL)

for a in eas.get_all_level_actors():
    if str(a.get_folder_path()).split('/')[0] in ('Blockout', 'Lighting', 'Gameplay'):
        eas.destroy_actor(a)

cube = unreal.load_asset(CUBE)
mats = {k: unreal.load_asset(v) for k, v in (('wall', MAT_WALL), ('floor', MAT_FLOOR), ('prop', MAT_PROP))}
made = []

def box(label, x0, y0, z0, x1, y1, z1, mat='wall', folder='Blockout/Shell', hidden=False):
    a = eas.spawn_actor_from_object(cube, unreal.Vector(min(x0, x1), min(y0, y1), min(z0, z1)))
    a.set_actor_scale3d(unreal.Vector(abs(x1 - x0) / 100.0, abs(y1 - y0) / 100.0, abs(z1 - z0) / 100.0))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    smc = a.static_mesh_component
    smc.set_material(0, mats[mat])
    if hidden:
        a.set_actor_hidden_in_game(True)
        smc.set_editor_property('cast_shadow', False)
        smc.set_editor_property('visible', False)
    made.append(label)
    return a

H = 400.0   # ceiling height
T = 30.0    # wall thickness
DOOR_H = 260.0

# --- Parlor shell: 12 m x 8 m x 4 m ---
box('Parlor_Floor', -630, -430, -20, 630, 430, 0, 'floor')
box('Parlor_Ceiling', -630, -430, H, 630, 430, H + 20)
# North wall with the hall door (closed for now)
box('Wall_N_West', -630, -430, 0, -60, -400, H)
box('Wall_N_East', 60, -430, 0, 630, -400, H)
box('Wall_N_OverDoor', -60, -430, 220, 60, -400, H)
box('Door_Hall_Closed', -60, -425, 0, 60, -415, 220, 'prop', 'Blockout/Doors')
# West wall with the service passage door (fuse cupboard beyond, closed for now)
box('Wall_W_North', -630, -400, 0, -600, -320, H)
box('Wall_W_South', -630, -220, 0, -600, 400, H)
box('Wall_W_OverDoor', -630, -320, 220, -600, -220, H)
box('Door_Service_Closed', -625, -320, 0, -615, -220, 220, 'prop', 'Blockout/Doors')
# East wall, solid, with the fireplace
box('Wall_E', 600, -400, 0, 630, 400, H)
box('Fireplace_Surround', 560, -110, 0, 600, 110, 140, 'prop', 'Blockout/Props')
box('Fireplace_Mantel', 545, -130, 140, 600, 130, 155, 'prop', 'Blockout/Props')
# South wall: three pairs of glass doors to the terrace (open), each 160 wide
openings = [(-480, -320), (-80, 80), (320, 480)]
xs = [-630] + [v for o in openings for v in o] + [630]
for i in range(0, len(xs), 2):
    box('Wall_S_Pier_%d' % (i // 2), xs[i], 400, 0, xs[i + 1], 430, H)
for j, (a0, a1) in enumerate(openings):
    box('Wall_S_OverDoor_%d' % j, a0, 400, DOOR_H, a1, 430, H)

# --- Terrace edge: runs past the parlor east toward the study (future room) ---
TY0, TY1 = 430, 930
box('Terrace_Floor', -630, TY0, -20, 1430, TY1, 0, 'floor', 'Blockout/Terrace')
# Study exterior wall east of the parlor, with its French doors (closed in M2)
box('Study_Wall_W', 630, 400, 0, 930, 430, H, 'wall', 'Blockout/Terrace')
box('Study_Wall_E', 1090, 400, 0, 1430, 430, H, 'wall', 'Blockout/Terrace')
box('Study_Wall_OverDoor', 930, 400, DOOR_H, 1090, 430, H, 'wall', 'Blockout/Terrace')
box('Door_Study_French_Closed', 930, 410, 0, 1090, 420, DOOR_H, 'prop', 'Blockout/Doors')
# Balustrade (1 m) along the cliff edge and the two ends; invisible blockers keep the player on the terrace
box('Balustrade_S', -630, TY1 - 30, 0, 1430, TY1, 100, 'prop', 'Blockout/Terrace')
box('Balustrade_W', -660, TY0, 0, -630, TY1, 100, 'prop', 'Blockout/Terrace')
box('LemonWalk_Planter_E', 1400, TY0, 0, 1430, TY1, 120, 'prop', 'Blockout/Terrace')
box('Blocker_S', -660, TY1 - 30, 100, 1430, TY1, 300, 'wall', 'Blockout/Blockers', hidden=True)
box('Blocker_W', -660, TY0, 100, -630, TY1, 300, 'wall', 'Blockout/Blockers', hidden=True)
box('Blocker_E', 1400, TY0, 120, 1430, TY1, 300, 'wall', 'Blockout/Blockers', hidden=True)
box('Terrace_Table', 200, 620, 0, 300, 720, 75, 'prop', 'Blockout/Terrace')
# The sea, far below, for the view
box('Sea', -20000, 1000, -3020, 20000, 40000, -3000, 'floor', 'Blockout/Terrace')

# --- Parlor furniture (placeholders at true size) ---
P = 'Blockout/Props'
box('Sofa', 280, -110, 0, 370, 110, 80, 'prop', P)                 # faces the fireplace
box('Armchair_N', 420, -260, 0, 510, -170, 85, 'prop', P)
box('Armchair_S', 420, 170, 0, 510, 260, 85, 'prop', P)
box('CoffeeTable', 410, -60, 0, 490, 60, 42, 'prop', P)
box('CardTable', -330, -130, 0, -230, -30, 74, 'prop', P)        # where Enzo shows his card
for k, (cx, cy) in enumerate([(-280, -170), (-280, 10), (-370, -80), (-190, -80)]):
    box('CardChair_%d' % k, cx - 22, cy - 22, 0, cx + 22, cy + 22, 90, 'prop', P)
box('Radiogram', -600, 0, 0, -555, 120, 90, 'prop', P)
box('DrinksTrolley', -120, -380, 0, -40, -330, 85, 'prop', P)
box('WritingDesk', 100, -400, 0, 240, -340, 76, 'prop', P)
box('Lamp_Standard_NE', 540, -360, 0, 570, -330, 160, 'prop', P)
box('Lamp_Standard_SW', -560, 330, 0, -530, 360, 160, 'prop', P)
box('Rug', -100, -200, 0, 560, 200, 1, 'floor', P)

# --- Lighting: moon, sky, interior practicals, locked exposure ---
L = 'Lighting'
moon = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(roll=0, pitch=-28, yaw=-115))
moon.set_actor_label('Moon'); moon.set_folder_path(L)
mc = moon.light_component
mc.set_intensity(0.6); mc.set_light_color(unreal.LinearColor(0.62, 0.72, 1.0, 1.0))
mc.set_editor_property('atmosphere_sun_light', True)
sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 800))
sky.set_actor_label('SkyLight'); sky.set_folder_path(L)
sky.light_component.set_editor_property('real_time_capture', True)
sky.light_component.set_intensity(0.6)
atmo = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
atmo.set_actor_label('SkyAtmosphere'); atmo.set_folder_path(L)
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -200))
fog.set_actor_label('HeightFog'); fog.set_folder_path(L)
fog.component.set_editor_property('fog_density', 0.01)

def lamp(label, x, y, z, intensity, radius, kelvin):
    l = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    l.set_actor_label(label); l.set_folder_path(L)
    c = l.point_light_component
    c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    c.set_intensity(intensity); c.set_attenuation_radius(radius)
    c.set_editor_property('use_temperature', True); c.set_editor_property('temperature', kelvin)
    c.set_editor_property('source_radius', 8.0)
    return l

lamp('Lamp_NE', 555, -345, 165, 60, 900, 2700)
lamp('Lamp_SW', -545, 345, 165, 60, 900, 2700)
lamp('Fire_Glow', 540, 0, 40, 25, 500, 1900)
lamp('Candle_CardTable', -280, -80, 90, 8, 350, 1900)
lamp('Trolley_Lamp', -80, -355, 110, 20, 500, 2700)

ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
ppv.set_actor_label('PPV_Global'); ppv.set_folder_path(L)
ppv.set_editor_property('unbound', True)
s = ppv.settings
s.set_editor_property('override_auto_exposure_method', True)
s.set_editor_property('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL)
s.set_editor_property('override_auto_exposure_bias', True)
s.set_editor_property('auto_exposure_bias', 0.0)
s.set_editor_property('override_auto_exposure_apply_physical_camera_exposure', True)
s.set_editor_property('auto_exposure_apply_physical_camera_exposure', False)
ppv.set_editor_property('settings', s)

# --- Gameplay: player start in the parlor, facing the terrace doors ---
ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-200, 150, 100), unreal.Rotator(roll=0, pitch=0, yaw=30))
ps.set_actor_label('PlayerStart'); ps.set_folder_path('Gameplay')
nav = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(400, 250, 100))
nav.set_actor_label('NavBounds'); nav.set_folder_path('Gameplay')
nav.set_actor_scale3d(unreal.Vector(23, 15, 4))

les.save_current_level()
'built %d boxes; level %s' % (len(made), LEVEL)
