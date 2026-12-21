# Readable dressing (DECISIONS.md D40, CASE.md section 5 "Readable dressing", docs/EVIDENCE.md):
#   D01  the dinner menu          on the terrace dinner table, between two of the places
#   D02  the 1949 advertisement   framed in brass on the parlor's west wall, above the radio
#   D03  the printer's proof      on the parlor writing desk, under a paperweight
# None is a clue. Each is an examinable document like C01: the player reads it, the notebook writes one
# plain line (the brain answers /bp/observe?item=D01 and so on), and one "Ask about" line shows under it.
#
# Texts come from data/story/evidence.json (tools/story), never typed here. Paper faces are
# art/textures/T_D01_Menu.png, T_D02_Advert.png, T_D03_Proof.png (python -m tools.art.make_dressing_textures);
# a missing texture leaves plain paper and says so.
#
# Run in the Nocturne editor's Python after dress_parlor.py and build_grounds.py (it stands things on their
# furniture) and after setup_inspection.py. Folder Dressing/Readable. Idempotent: it removes its own actors first.
#
# NOT RUN IN THE EDITOR YET. Dry-run only, outside Unreal (tests/rooms/test_rooms.py). To check by eye on the
# first real run, each with a value below to change:
#   - heights: a line trace drops each paper onto the surface under it; if the trace finds nothing the
#     written height is used and the report says so ("z": "written").
#   - D02 hangs on a wall. The examine pack's paper lies flat with its face up, so it is pitched to face the
#     room; if it shows its back, or stands on its head, change ADVERT_ROT. If the pack cannot pick up a
#     document from a wall at all, set ADVERT_ON_WALL = False: it then stands on the radio's cabinet, leaning.
#   - the menu must not sit in a plate or the fruit dish: MENU_AT.
# Optional globals before running: REPO, TEX_SRC, and any of the values below.
import json
import os
import sys

REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
TEX_SRC = globals().get('TEX_SRC') or os.path.join(REPO, 'art', 'textures')
if REPO not in sys.path:
    sys.path.insert(0, REPO)
import importlib
import tools.story as story                   # plain Python, no Unreal in it
story = importlib.reload(story)               # the editor's Python stays alive between runs

I = '/Game/InspectionSystemPro/'
E = '/Game/Nocturne/Data/Evidence/'
M = '/Game/Nocturne/Materials/'
PAPER = '/Game/Nocturne/Props/Paper'
FOLDER = 'Readable'                # not under Dressing/ or Evidence/: dress_parlor.py and place_evidence.py clear those

# Where each thing goes: x, y, the written height of the surface, yaw. Parlor and terrace coordinates
# are those of dress_parlor.py and build_grounds.py (dinner table top 75 at (150, 745); writing desk at
# (170, -366), top DESK_H; the west wall's inner face at x = -600, the radio's cabinet at y 0 to 120).
MENU_AT = globals().get('MENU_AT', (150.0, 708.0, 75.0, 14.0))            # the near long side, between two places, clear of the dish
MENU_SCALE = globals().get('MENU_SCALE', (0.42, 0.42))
PROOF_AT = globals().get('PROOF_AT', (150.0, -358.0, 78.0, -12.0))        # left half of the desk top
PROOF_SCALE = globals().get('PROOF_SCALE', (0.5, 0.5))
WEIGHT_OFFSET = globals().get('WEIGHT_OFFSET', (6.0, 5.0))                # the paperweight, on the proof's upper corner
ADVERT_ON_WALL = globals().get('ADVERT_ON_WALL', True)
ADVERT_AT = globals().get('ADVERT_AT', (-600.0, 60.0, 168.0))             # wall face, centre of the cabinet, eye height
ADVERT_ROT = globals().get('ADVERT_ROT', (90.0, 0.0, -90.0))              # roll, pitch, yaw: face up becomes face to the room, title at the top (seen in the editor)
ADVERT_SCALE = globals().get('ADVERT_SCALE', (0.9, 0.9))
ADVERT_FRAME = globals().get('ADVERT_FRAME', (44.0, 58.0, 2.5))           # brass frame: width along the wall, height, depth
ADVERT_LEANING_AT = globals().get('ADVERT_LEANING_AT', (-592.0, 100.0, 88.0, 90.0))

eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
out = {'placed': {}, 'warn': [], 'errors': []}

ITEMS = {i['id']: i for i in story.evidence() if i['status'] == 'dressing'}
doc_src = I + 'ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly'
doc_bp = unreal.load_asset(I + 'Blueprints/Core/BP_DocumentInspectionActor')
CUBE = unreal.load_asset('/Engine/BasicShapes/Cube')
SPHERE = unreal.load_asset('/Engine/BasicShapes/Sphere')
if sorted(ITEMS) != ['D01', 'D02', 'D03']:
    out['errors'].append('data/story/evidence.json does not hold D01, D02 and D03 as dressing: nothing placed')
if doc_bp is None or not eal.does_asset_exist(doc_src):
    out['errors'].append('Inspection System Pro is not in the project (run setup_inspection.py first): nothing placed')


def paper_material(tex_name):
    """The printed face, as place_evidence.py makes it. None if the picture has not been made."""
    src = os.path.join(TEX_SRC, tex_name + '.png')
    if not os.path.exists(src):
        return None
    t = unreal.AssetImportTask()
    t.filename = src; t.destination_path = PAPER; t.destination_name = tex_name
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    mi_path = PAPER + '/MI_' + tex_name[2:]
    if not eal.does_asset_exist(mi_path):
        at.create_asset('MI_' + tex_name[2:], PAPER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi = unreal.load_asset(mi_path)
    mi.set_editor_property('parent', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/M_Paper'))
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColor', unreal.load_asset(PAPER + '/' + tex_name))
    mel.set_material_instance_texture_parameter_value(mi, 'PackedMap', unreal.load_asset(I + 'ExampleContent/Art/Models/Letters/Letter1/SM_Paper_Letter1_OcclusionRoughnessMetallic'))
    eal.save_asset(mi_path)
    return mi


def surface(x, y, written):
    """The height of whatever is under (x, y), by a trace straight down from 60 cm above the written
    height. Returns (z, 'traced' or 'written')."""
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        hit = unreal.SystemLibrary.line_trace_single(
            world, unreal.Vector(x, y, written + 60.0), unreal.Vector(x, y, written - 30.0),
            unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        if hit is not None:
            z = float(hit.to_tuple()[4].z)                       # impact point
            if abs(z - written) <= 8.0:               # further off is a lamp or a glass, not the table top
                return z, 'traced'
    except Exception as e:                                       # the trace is a nicety: never stop for it
        out['warn'].append('surface trace failed (%s): written heights used' % type(e).__name__)
    return written, 'written'


def reach(a, r):
    # the example's 64 cm "look at me" sphere swallows its neighbours: shrink it to the object
    for comp in a.get_components_by_class(unreal.SphereComponent):
        if comp.get_name() == 'InteractionCollision':
            comp.set_sphere_radius(r)
        elif comp.get_name() == 'InteractionArea':
            comp.set_sphere_radius(64.0)


def solid(label, mesh, loc, scale, material, rot=None):
    a = eas.spawn_actor_from_object(mesh, unreal.Vector(*loc), rot or unreal.Rotator(roll=0, pitch=0, yaw=0))
    a.set_actor_label(label); a.set_folder_path(FOLDER)
    a.set_actor_scale3d(unreal.Vector(*scale))
    m = unreal.load_asset(M + material)
    if m is not None:
        a.static_mesh_component.set_material(0, m)
    else:
        out['warn'].append('%s not found: %s keeps the engine default material' % (material, label))
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a


def document(cid, name, loc, rot, scale, tex, how):
    item = ITEMS[cid]
    path = E + name
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(doc_src, path)
    da = unreal.load_asset(path)
    da.set_editor_property('title', unreal.Text(item['title']))
    da.set_editor_property('text', [unreal.Text(t) for t in story.pages(item)])
    da.set_editor_property('use_sounds', False)
    pm = paper_material(tex)
    if pm:
        da.set_editor_property('document_material', pm)
    else:
        out['warn'].append('%s.png not found in %s: %s is plain paper' % (tex, TEX_SRC, cid))
    eal.save_asset(path)
    a = eas.spawn_actor_from_class(doc_bp.generated_class(), unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label('Dressing_' + name[3:]); a.set_folder_path(FOLDER)
    a.set_editor_property('inspection_content', da)
    a.set_actor_scale3d(unreal.Vector(scale[0], scale[1], 1.0))
    a.tags = [cid, 'Evidence']                # the id first: BP_Detective tells the notebook what was examined
    reach(a, 13.0)
    out['placed'][cid] = {'at': [round(v, 1) for v in loc], 'z': how, 'pages': len(item['pages']),
                          'paper': 'printed' if pm else 'plain', 'asset': path}
    return a


if not out['errors']:
    for a in eas.get_all_level_actors():
        if str(a.get_folder_path()) == FOLDER:
            eas.destroy_actor(a)

    # D01, the dinner menu: flat on the marble between two places.
    x, y, z0, yaw = MENU_AT
    z, how = surface(x, y, z0)
    document('D01', 'DA_D01_Menu', (x, y, z + 0.3), (0.0, 0.0, yaw), MENU_SCALE, 'T_D01_Menu', how)

    # D03, the printer's proof: on the writing desk, a glass paperweight on its corner.
    x, y, z0, yaw = PROOF_AT
    z, how = surface(x, y, z0)
    document('D03', 'DA_D03_Proof', (x, y, z + 0.3), (0.0, 0.0, yaw), PROOF_SCALE, 'T_D03_Proof', how)
    wx, wy = x + WEIGHT_OFFSET[0], y + WEIGHT_OFFSET[1]
    solid('Dressing_Proof_Paperweight', SPHERE, (wx, wy, z + 1.6), (0.07, 0.07, 0.045), 'MI_Mirror_Smoked')
    solid('Dressing_Proof_Paperweight_Foot', SPHERE, (wx, wy, z + 0.5), (0.075, 0.075, 0.012), 'MI_Brass')

    # D02, the framed advertisement: a brass frame on the west wall above the radio, the page inside it.
    if ADVERT_ON_WALL:
        x, y, z = ADVERT_AT
        w, h, d = ADVERT_FRAME
        # the engine cube is 100 cm with its pivot at the centre; the frame stands proud of the wall by its depth
        solid('Dressing_Advert_Frame', CUBE, (x + d / 2.0, y, z), (d / 100.0, w / 100.0, h / 100.0), 'MI_Brass')
        solid('Dressing_Advert_Mount', CUBE, (x + d + 0.1, y, z), (0.002, (w - 5.0) / 100.0, (h - 5.0) / 100.0), 'MI_Linen_Ivory')
        document('D02', 'DA_D02_Advert', (x + d + 0.4, y, z), ADVERT_ROT, ADVERT_SCALE, 'T_D02_Advert', 'wall')
    else:
        x, y, z0, yaw = ADVERT_LEANING_AT
        z, how = surface(x, y, z0)
        solid('Dressing_Advert_Frame', CUBE, (x - 1.5, y, z + 14.0), (0.012, 0.22, 0.28), 'MI_Brass',
              unreal.Rotator(roll=0, pitch=-12.0, yaw=0))
        document('D02', 'DA_D02_Advert', (x, y, z + 14.0), (0.0, -78.0, 0.0), (0.45, 0.45), 'T_D02_Advert', how)
    les.save_current_level()

out['ok'] = not out['errors'] and sorted(out['placed']) == ['D01', 'D02', 'D03']
json.dumps(out)
