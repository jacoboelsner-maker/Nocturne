# M3: Megascans-backed surfaces. Builds M_Nocturne_Surface (world-aligned, so textures keep their real
# size on any box whatever its scale) and one "<kit name>_MS" instance per scanned surface.
# dress_parlor.py prefers the _MS instance when it exists. Idempotent. Run through unreal-mcp execute_python.
import json

MAT_DIR = '/Game/Nocturne/Materials'
SURF = '/Game/Fab/Megascans/Surfaces/'
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
MP = unreal.MaterialProperty
notes = []

def hexcol(h):
    if not isinstance(h, str):          # a plain multiplier, may exceed 1 to lift a dark scan
        return unreal.LinearColor(h[0], h[1], h[2], 1.0)
    h = h.lstrip('#')
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)

master_path = MAT_DIR + '/M_Nocturne_Surface'
if eal.does_asset_exist(master_path) and REBUILD_MASTER:
    eal.delete_asset(master_path)
if eal.does_asset_exist(master_path):
    master = unreal.load_asset(master_path)
else:
    master = at.create_asset('M_Nocturne_Surface', MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    def E(cls, x, y):
        return mel.create_material_expression(master, cls, x, y)
    def texobj(name, default, y, sampler=None):
        e = E(unreal.MaterialExpressionTextureObjectParameter, -1400, y)
        e.set_editor_property('parameter_name', name)
        e.set_editor_property('texture', unreal.load_asset(default))
        if sampler is not None:
            e.set_editor_property('sampler_type', sampler)
        return e
    tile = E(unreal.MaterialExpressionScalarParameter, -1400, -300)
    tile.set_editor_property('parameter_name', 'TileSize'); tile.set_editor_property('default_value', 200.0)
    ones = E(unreal.MaterialExpressionConstant3Vector, -1400, -200)
    ones.set_editor_property('constant', unreal.LinearColor(1, 1, 1, 1))
    size = E(unreal.MaterialExpressionMultiply, -1200, -250)
    mel.connect_material_expressions(tile, '', size, 'A'); mel.connect_material_expressions(ones, '', size, 'B')
    WAT = unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture')
    WAN = unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal')
    def aligned(fn, tex, y):
        f = E(unreal.MaterialExpressionMaterialFunctionCall, -900, y)
        f.set_material_function(fn)
        ok1 = mel.connect_material_expressions(tex, '', f, 'TextureObject')
        ok2 = mel.connect_material_expressions(size, '', f, 'TextureSize')
        notes.append('%s inputs %s %s' % (fn.get_name(), ok1, ok2))
        return f
    tb = texobj('BaseColorTex', '/Game/Fab/Textures/Standard/T_DefaultColor', 0)
    to = texobj('ORMTex', '/Game/Fab/Textures/Standard/T_DefaultMasks', 300, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    tn = texobj('NormalTex', '/Game/Fab/Textures/Standard/T_DefaultNormal', 600, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    fb = aligned(WAT, tb, 0); fo = aligned(WAT, to, 300); fn_ = aligned(WAN, tn, 600)
    OUT = 'XYZ Texture'
    tint = E(unreal.MaterialExpressionVectorParameter, -900, -200)
    tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    bc = E(unreal.MaterialExpressionMultiply, -500, -50)
    notes.append('bc %s' % mel.connect_material_expressions(fb, OUT, bc, 'A')); mel.connect_material_expressions(tint, '', bc, 'B')
    mel.connect_material_property(bc, '', MP.MP_BASE_COLOR)
    def chan(r, g, b, y):
        m = E(unreal.MaterialExpressionComponentMask, -500, y)
        m.set_editor_property('r', r); m.set_editor_property('g', g); m.set_editor_property('b', b); m.set_editor_property('a', False)
        mel.connect_material_expressions(fo, OUT, m, '')
        return m
    ao = chan(True, False, False, 250); ro = chan(False, True, False, 350); me = chan(False, False, True, 450)
    rs = E(unreal.MaterialExpressionScalarParameter, -500, 550)
    rs.set_editor_property('parameter_name', 'RoughnessScale'); rs.set_editor_property('default_value', 1.0)
    rm = E(unreal.MaterialExpressionMultiply, -250, 350)
    mel.connect_material_expressions(ro, '', rm, 'A'); mel.connect_material_expressions(rs, '', rm, 'B')
    mel.connect_material_property(rm, '', MP.MP_ROUGHNESS)
    mel.connect_material_property(ao, '', MP.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(me, '', MP.MP_METALLIC)
    notes.append('normal %s' % mel.connect_material_property(fn_, OUT, MP.MP_NORMAL))
    mel.recompile_material(master)
    eal.save_asset(master_path)

def scan(folder, code):
    base = '%s%s/Medium/%s_tier_2/Textures/T_%s_2K_' % (SURF, folder, code, code)
    return base + 'B', base + 'ORM', base + 'N'

# kit name: (scan folder, scan code, tile size cm, tint hex, roughness scale)
SURFACES = {
    'MI_Plaster_White':       ('Painted_Plaster_pjBoU0', 'pjBoU0', 250, (1.7, 1.68, 1.72), 1.0),
    'MI_Terracotta':          ('Clay_Terracotta_Tiles_sethbln', 'sethbln', 180, (1.35, 1.25, 1.2), 0.75),
    'MI_Walnut_Dark':         ('Walnut_Veneer_tfdoebqc', 'tfdoebqc', 150, '#8A6A55', 0.9),
    'MI_Limestone_Honey':     ('Travertine_Marble_wjpkbiev', 'wjpkbiev', 150, '#FFFFFF', 1.0),
    'MI_Limestone_Weathered': ('Travertine_Marble_wjpkbiev', 'wjpkbiev', 150, '#C9C2B4', 1.2),
    'MI_Marble_White':        ('Tavera_Marble_tfyoeeec', 'tfyoeeec', 150, '#FFFFFF', 0.6),
    'MI_Paving_Stone':        ('Stone_Pavement_uizjbdpew', 'uizjbdpew', 240, (1.5, 1.38, 1.15), 1.0),
    'MI_Stucco_White':        ('Stucco_Wall_thqifbfg', 'thqifbfg', 300, (1.25, 1.22, 1.15), 1.0),
    'MI_Shutter_Green':       ('Painted_Wooden_Planks_veviddydy', 'veviddydy', 120, (0.5, 0.68, 0.62), 1.0),
    'MI_Shell_White':         ('Round_Gravel_okosxhp0', 'okosxhp0', 150, '#FFFFFF', 1.0),
}
SURFACES.update(OVERRIDES)
made = []
for name, (folder, code, tile, tint, rscale) in SURFACES.items():
    b, o, n = scan(folder, code)
    if not eal.does_asset_exist(b):
        notes.append('missing scan ' + folder)
        continue
    path = '%s/%s_MS' % (MAT_DIR, name)
    if eal.does_asset_exist(path):
        mi = unreal.load_asset(path)
    else:
        mi = at.create_asset(name + '_MS', MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColorTex', unreal.load_asset(b))
    mel.set_material_instance_texture_parameter_value(mi, 'ORMTex', unreal.load_asset(o))
    mel.set_material_instance_texture_parameter_value(mi, 'NormalTex', unreal.load_asset(n))
    mel.set_material_instance_scalar_parameter_value(mi, 'TileSize', float(tile))
    mel.set_material_instance_scalar_parameter_value(mi, 'RoughnessScale', float(rscale))
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', hexcol(tint))
    mel.update_material_instance(mi)
    eal.save_asset(path)
    made.append(name + '_MS')
json.dumps({'made': made, 'notes': notes})
