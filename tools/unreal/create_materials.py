# M3: the Nocturne material kit. One master material (tint, roughness, metallic, glow) and one
# instance per surface in STYLE.md, in Look A colours. These are stand-ins with the right colour and
# shine; each instance is re-parented to a Megascans surface when those are in the project.
# Idempotent: rerun to update values. Run through unreal-mcp execute_python.
import json

MAT_DIR = '/Game/Nocturne/Materials'
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary

def hexcol(h):
    h = h.lstrip('#')
    # sRGB hex to linear
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)

master_path = MAT_DIR + '/M_Nocturne_Base'
if eal.does_asset_exist(master_path):
    master = unreal.load_asset(master_path)
else:
    master = at.create_asset('M_Nocturne_Base', MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    tint = mel.create_material_expression(master, unreal.MaterialExpressionVectorParameter, -500, -200)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', unreal.LinearColor(0.5, 0.5, 0.5, 1))
    mel.connect_material_property(tint, '', unreal.MaterialProperty.MP_BASE_COLOR)
    def scalar(name, default, y, prop):
        e = mel.create_material_expression(master, unreal.MaterialExpressionScalarParameter, -500, y)
        e.set_editor_property('parameter_name', name)
        e.set_editor_property('default_value', default)
        if prop is not None:
            mel.connect_material_property(e, '', prop)
        return e
    scalar('Roughness', 0.7, 0, unreal.MaterialProperty.MP_ROUGHNESS)
    scalar('Metallic', 0.0, 100, unreal.MaterialProperty.MP_METALLIC)
    scalar('Specular', 0.5, 200, unreal.MaterialProperty.MP_SPECULAR)
    glow = scalar('Glow', 0.0, 400, None)
    gcol = mel.create_material_expression(master, unreal.MaterialExpressionVectorParameter, -500, 300)
    gcol.set_editor_property('parameter_name', 'GlowColor')
    gcol.set_editor_property('default_value', unreal.LinearColor(1, 0.6, 0.25, 1))
    mul = mel.create_material_expression(master, unreal.MaterialExpressionMultiply, -250, 350)
    mel.connect_material_expressions(gcol, '', mul, 'A')
    mel.connect_material_expressions(glow, '', mul, 'B')
    mel.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(master)
    eal.save_asset(master_path)

# name: (tint hex, roughness, metallic, glow, glow hex)
KIT = {
    'MI_Plaster_White':    ('#EDE6D6', 0.88, 0.0, 0.0, None),
    'MI_Limestone_Honey':  ('#E9DCC3', 0.70, 0.0, 0.0, None),
    'MI_Terracotta':       ('#96583E', 0.50, 0.0, 0.0, None),
    'MI_Majolica_Blue':    ('#1F4E8C', 0.15, 0.0, 0.0, None),
    'MI_Majolica_Yellow':  ('#E8C547', 0.18, 0.0, 0.0, None),
    'MI_Marble_White':     ('#E4D9C6', 0.15, 0.0, 0.0, None),
    'MI_Walnut_Dark':      ('#3B2618', 0.45, 0.0, 0.0, None),
    'MI_Brass':            ('#B8893B', 0.25, 1.0, 0.0, None),
    'MI_Linen_Ivory':      ('#D9CDB4', 0.95, 0.0, 0.0, None),
    'MI_Velvet_Plum':      ('#4A1F3A', 0.92, 0.0, 0.0, None),
    'MI_Velvet_Ultramarine': ('#1E2F6B', 0.92, 0.0, 0.0, None),
    'MI_Shutter_Green':    ('#6F8F86', 0.70, 0.0, 0.0, None),
    'MI_Iron_Black':       ('#15151A', 0.45, 1.0, 0.0, None),
    'MI_Soot_Black':       ('#0C0A0A', 0.95, 0.0, 0.0, None),
    'MI_Sea_Night':        ('#14325C', 0.10, 0.0, 0.0, None),
    'MI_Lampshade_Cream':  ('#E9D9B5', 0.90, 0.0, 6.0, '#F2A33A'),
    'MI_Ember':            ('#2A0D05', 0.90, 0.0, 14.0, '#FF7A22'),
    'MI_Candle_Flame':     ('#FFC872', 0.90, 0.0, 30.0, '#FFC872'),
    'MI_Baize_Green':      ('#1F4A36', 0.95, 0.0, 0.0, None),
    'MI_Mirror_Smoked':    ('#3A332C', 0.20, 1.0, 0.0, None),
    'MI_Stucco_White':     ('#E6DFCF', 0.90, 0.0, 0.0, None),
    'MI_Shell_White':      ('#EFEBE2', 0.80, 0.0, 0.0, None),
    'MI_Rug_Navy':         ('#18244A', 0.95, 0.0, 0.0, None),
    'MI_Limestone_Weathered': ('#C4B79F', 0.70, 0.0, 0.0, None),
    'MI_Brick_Soot':       ('#2A2422', 0.90, 0.0, 0.0, None),
    'MI_Iron_White':       ('#E4E0D6', 0.55, 0.0, 0.0, None),
    'MI_Paving_Stone':     ('#C9BDA6', 0.60, 0.0, 0.0, None),
}
made = []
for name, (tint, rough, metal, glow, gcol) in KIT.items():
    path = MAT_DIR + '/' + name
    if eal.does_asset_exist(path):
        mi = unreal.load_asset(path)
    else:
        mi = at.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', hexcol(tint))
    mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
    mel.set_material_instance_scalar_parameter_value(mi, 'Metallic', metal)
    mel.set_material_instance_scalar_parameter_value(mi, 'Glow', glow)
    if gcol:
        mel.set_material_instance_vector_parameter_value(mi, 'GlowColor', hexcol(gcol))
    mel.update_material_instance(mi)
    eal.save_asset(path)
    made.append(name)
json.dumps({'master': master_path, 'instances': made})
