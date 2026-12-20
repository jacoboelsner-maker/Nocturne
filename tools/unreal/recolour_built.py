mel = unreal.MaterialEditingLibrary; eal = unreal.EditorAssetLibrary; out = {}
def lin(h):
    h = h.lstrip('#'); f = lambda c: (c/255.0)/12.92 if c/255.0 <= 0.04045 else ((c/255.0+0.055)/1.055)**2.4
    return unreal.LinearColor(f(int(h[0:2],16)), f(int(h[2:4],16)), f(int(h[4:6],16)), 1.0)
WANT = {'Lucia': {'Shirt': '#16224F', 'Short': '#16224F'}, 'Nico': {'Shirt': '#F1ECE0', 'Short': '#0C0C0E'}, 'Enzo': {'Shirt': '#F1ECE0', 'Short': '#0C0C0E'}}
for who, parts in WANT.items():
    for p in eal.list_assets('/Game/Nocturne/Characters/Built/%s/Clothing' % who, True, False):
        a = unreal.load_asset(str(p).split('.')[0])
        if not isinstance(a, unreal.MaterialInstanceConstant): continue
        for part, col in parts.items():
            if str(a.get_name()).endswith(part):
                for n in ('diffuse_color_1', 'diffuse_color_2', 'B_diffuse_color_1'):
                    mel.set_material_instance_vector_parameter_value(a, n, lin(col))
                mel.update_material_instance(a); eal.save_loaded_asset(a, False); out.setdefault(who, []).append(str(a.get_name()))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
str(out)

HAIRSET = {'Lucia': {'melanin': 0.88, 'redness': 0.22, 'white': 0.0, 'salt': 0.0}, 'Nico': {'melanin': 0.98, 'redness': 0.08, 'white': 0.0, 'salt': 0.0}, 'Enzo': {'melanin': 0.12, 'redness': 0.0, 'white': 1.0, 'salt': 1.0}}
hout = {}
for who, vals in HAIRSET.items():
    for p in eal.list_assets('/Game/Nocturne/Characters/Built/%s/Grooms' % who, True, False):
        a = unreal.load_asset(str(p).split('.')[0])
        if not isinstance(a, unreal.MaterialInstanceConstant): continue
        if 'Eyelash' in str(a.get_name()): continue
        done = {}
        for n in mel.get_scalar_parameter_names(a):
            for w, v in vals.items():
                if w in str(n).lower():
                    done[str(n)] = (round(mel.get_material_instance_scalar_parameter_value(a, n), 2), v); mel.set_material_instance_scalar_parameter_value(a, n, v)
        mel.update_material_instance(a); eal.save_loaded_asset(a, False); hout[who + '/' + str(a.get_name())] = done
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
str((out, hout))
