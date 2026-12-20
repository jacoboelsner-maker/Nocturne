# Wires up the free Fab furniture (FBX imports arrive with textures but unconnected materials).
# Creates the master /Game/Nocturne/Materials/M_Prop_PBR and one instance per prop material slot in
# /Game/Nocturne/Props/Fab, then assigns them on the mesh assets. Idempotent. Props that are not
# installed are skipped. Sources and licences are listed in docs/CREDITS.md.
# Run through unreal-mcp execute_python.
import json

mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
MASTER = '/Game/Nocturne/Materials/M_Prop_PBR'
OUT = '/Game/Nocturne/Props/Fab'
log = []


def tex_param(m, name, default, sampler, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('texture', unreal.load_asset(default))
    e.set_editor_property('sampler_type', sampler)
    return e


def vec_param(m, name, rgba, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', unreal.LinearColor(*rgba))
    return e


def scalar_param(m, name, v, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', v)
    return e


def node(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def build_master():
    if eal.does_asset_exist(MASTER):
        return unreal.load_asset(MASTER)
    m = at.create_asset('M_Prop_PBR', '/Game/Nocturne/Materials', unreal.Material, unreal.MaterialFactoryNew())
    S = unreal.MaterialSamplerType
    P = unreal.MaterialProperty
    masks_default = '/Game/Fab/Textures/Standard/T_DefaultMasks'
    # base colour x tint
    bc = tex_param(m, 'BaseColor', '/Engine/EngineResources/WhiteSquareTexture', S.SAMPLERTYPE_COLOR, -400)
    tint = vec_param(m, 'Tint', (1, 1, 1, 1), -200)
    mul = node(m, unreal.MaterialExpressionMultiply, -350, -300)
    mel.connect_material_expressions(bc, 'RGB', mul, 'A'); mel.connect_material_expressions(tint, '', mul, 'B')
    mel.connect_material_property(mul, '', P.MP_BASE_COLOR)
    # normal x (1, +-1, 1) so OpenGL-style maps can be flipped
    nm = tex_param(m, 'Normal', '/Engine/EngineMaterials/DefaultNormal', S.SAMPLERTYPE_NORMAL, 0)
    ns = vec_param(m, 'NormalScale', (1, 1, 1, 1), 200)
    nmul = node(m, unreal.MaterialExpressionMultiply, -350, 100)
    mel.connect_material_expressions(nm, 'RGB', nmul, 'A'); mel.connect_material_expressions(ns, '', nmul, 'B')
    mel.connect_material_property(nmul, '', P.MP_NORMAL)
    # roughness and metallic: dot(texture, channel mask) + add
    for name, prop, y in (('Rough', P.MP_ROUGHNESS, 400), ('Metal', P.MP_METALLIC, 900)):
        t = tex_param(m, name + 'Tex', masks_default, S.SAMPLERTYPE_MASKS, y)
        mask = vec_param(m, name + 'Mask', (0, 0, 0, 0), y + 200)
        add = scalar_param(m, name + 'Add', 0.6 if name == 'Rough' else 0.0, y + 350)
        dot = node(m, unreal.MaterialExpressionDotProduct, -350, y)
        mel.connect_material_expressions(t, 'RGB', dot, 'A'); mel.connect_material_expressions(mask, '', dot, 'B')
        s = node(m, unreal.MaterialExpressionAdd, -200, y)
        mel.connect_material_expressions(dot, '', s, 'A'); mel.connect_material_expressions(add, '', s, 'B')
        sat = node(m, unreal.MaterialExpressionSaturate, -80, y)
        mel.connect_material_expressions(s, '', sat, '')
        mel.connect_material_property(sat, '', prop)
    mel.recompile_material(m)
    eal.save_asset(MASTER)
    log.append('created master')
    return m


def fix_tex(path, kind):
    t = unreal.load_asset(path)
    if not t:
        return None
    want_srgb = kind == 'color'
    comp = {'color': unreal.TextureCompressionSettings.TC_DEFAULT, 'normal': unreal.TextureCompressionSettings.TC_NORMALMAP,
            'mask': unreal.TextureCompressionSettings.TC_MASKS}[kind]
    if t.get_editor_property('srgb') != want_srgb or t.get_editor_property('compression_settings') != comp:
        t.set_editor_property('srgb', want_srgb)
        t.set_editor_property('compression_settings', comp)
        eal.save_asset(path)
    return t


def instance(name, folder, base=None, normal=None, rough=None, metal=None, rough_mask=(1, 0, 0), metal_mask=(1, 0, 0),
             rough_add=None, metal_add=None, flip_green=False, tint=None):
    path = OUT + '/' + name
    mi = unreal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(name, OUT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    def tp(param, tex, kind):
        t = fix_tex(folder + '/' + tex, kind) if tex else None
        if t:
            mel.set_material_instance_texture_parameter_value(mi, param, t)
        return t
    tp('BaseColor', base, 'color')
    tp('Normal', normal, 'normal')
    if tp('RoughTex', rough, 'mask'):
        mel.set_material_instance_vector_parameter_value(mi, 'RoughMask', unreal.LinearColor(rough_mask[0], rough_mask[1], rough_mask[2], 0))
        mel.set_material_instance_scalar_parameter_value(mi, 'RoughAdd', rough_add or 0.0)
    elif rough_add is not None:
        mel.set_material_instance_scalar_parameter_value(mi, 'RoughAdd', rough_add)
    if tp('MetalTex', metal, 'mask'):
        mel.set_material_instance_vector_parameter_value(mi, 'MetalMask', unreal.LinearColor(metal_mask[0], metal_mask[1], metal_mask[2], 0))
    elif metal_add is not None:
        mel.set_material_instance_scalar_parameter_value(mi, 'MetalAdd', metal_add)
    if flip_green:
        mel.set_material_instance_vector_parameter_value(mi, 'NormalScale', unreal.LinearColor(1, -1, 1, 1))
    if tint:
        mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(tint[0], tint[1], tint[2], 1))
    mel.update_material_instance(mi)
    eal.save_asset(path)
    return mi


def assign(mesh_path, slots):
    sm = unreal.load_asset(mesh_path)
    if not sm:
        log.append('missing ' + mesh_path.split('/')[-1])
        return
    for i, mi in enumerate(slots):
        if mi:
            sm.set_material(i, mi)
    eal.save_asset(mesh_path)
    log.append('ok ' + mesh_path.split('/')[-1])


master = build_master()
F = '/Game/Fab/'

d = F + 'Mid-Century_Modern_Armchair'
if eal.does_asset_exist(d + '/Couch'):
    assign(d + '/Couch', [instance('MI_Fab_Armchair', d, 'Couch_Base', 'Couch_Normal', 'Couch_ORM', 'Couch_ORM', rough_mask=(0, 1, 0), metal_mask=(0, 0, 1))])

d = F + 'Bovenkamp_vintage_chair_1950s'
if eal.does_asset_exist(d + '/Bovenkamp'):
    assign(d + '/Bovenkamp', [instance('MI_Fab_Bovenkamp_Frame', d, 'chair_BaseColor', 'chair_Normal', 'chair_Roughness'),
                              instance('MI_Fab_Bovenkamp_Cushions', d, 'cushions_BaseColor', 'cushions_Normal', 'cushions_Roughness')])

d = F + 'Vintage_Retro_Sofa'
if eal.does_asset_exist(d + '/Armchair_Long'):
    p = 'armchairlong_SUBSA_armchair_'
    instance('MI_Fab_Sofa', d, p + 'BaseColor', p + 'Normal', p + 'Roughness', p + 'Metallic')  # the original patterned cloth, kept as an option
    # Look A wants the sofa in ultramarine velvet: same folds and weave, plain colour
    assign(d + '/Armchair_Long', [instance('MI_Fab_Sofa_Ultramarine', d, None, p + 'Normal', p + 'Roughness', tint=(0.03, 0.07, 0.42))])

d = F + 'Fancy_Marble_Coffee_Table'
if eal.does_asset_exist(d + '/Coffee_Table'):
    assign(d + '/Coffee_Table', [instance('MI_Fab_CoffeeTable_Body', d, 'Body_Base_color', 'Body_Normal', 'Body_Roughness', 'Body_Metallic'),
                                 instance('MI_Fab_CoffeeTable_Trim', d, 'Trim_Base_color', 'Trim_Normal', 'Trim_Roughness', 'Trim_Metallic'),
                                 unreal.load_asset('/Game/Nocturne/Materials/MI_Mirror_Smoked')])

d = F + 'Modern_Serving_Cart'
if eal.does_asset_exist(d + '/Cart'):
    assign(d + '/Cart', [instance('MI_Fab_Cart', d, 'cart_basecolor', 'cart_normal', 'cart_roughness', 'cart_metalness', tint=(0.34, 0.2, 0.12))])

d = F + 'Candlestick___Chandelier___Candle_Holder'
if eal.does_asset_exist(d + '/Object002'):
    p = 'Object002_mat_'
    assign(d + '/Object002', [instance('MI_Fab_Candelabra', d, p + 'Base_color', p + 'Normal_OpenGL', p + 'Roughness', p + 'Metallic', flip_green=True)])

d = F + 'Vintage_desk_lamp'
if eal.does_asset_exist(d + '/desk_lamp1'):
    assign(d + '/desk_lamp1', [unreal.load_asset('/Game/Nocturne/Materials/MI_Brass')])

d = F + 'Antique_Desk'
if eal.does_asset_exist(d + '/model'):
    assign(d + '/model', [instance('MI_Fab_Desk', d, 'Desk_BaseColor', 'Desk_Normal', 'Desk_Roughness', 'Desk_Metallic')])

d = F + 'Antique_Mantel_Clock'
if eal.does_asset_exist(d + '/ClockOpen_low'):
    assign(d + '/ClockOpen_low', [instance('MI_Fab_MantelClock', d, 'Clock_Base_color', 'Clock_Normal_OpenGL', 'Clock_Roughness', 'Clock_Metallic', flip_green=True)])

json.dumps(log)