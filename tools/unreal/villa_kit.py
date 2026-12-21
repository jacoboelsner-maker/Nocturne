# Shared helpers for the room build scripts (build_grounds.py, build_service_passage.py, build_vista.py and the
# camera scripts). build_study.py does not use it: it is the PC session's script and carries its own helpers.
# Not run alone: prepend it, then the room's values file, then the room script, and send the lot through
# unreal-mcp execute_python (see docs/ROOMS.md, "How to run"). Blueprint-only project: this is editor
# Python, nothing here needs C++.
# Units: cm. Axes: +X east, +Y south (toward the sea), +Z up. Origin: parlor floor centre.
import json, math, random

LEVEL = '/Game/Nocturne/Maps/Lvl_Parlor'
M = '/Game/Nocturne/Materials/'
ENVP = '/Game/Nocturne/Environment/'
FAB = '/Game/Fab/'
CUBE = unreal.load_asset('/Game/LevelPrototyping/Meshes/SM_Cube')   # pivot at the min corner, 100 cm
CYL = unreal.load_asset('/Engine/BasicShapes/Cylinder')             # pivot at the centre, 100 x 100
SPH = unreal.load_asset('/Engine/BasicShapes/Sphere')
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eal = unreal.EditorAssetLibrary
# Yaw that turns each known mesh's front to +X (measured in M3, from dress_parlor_values.py). Values files add more.
FAB_YAW = {'Mid-Century_Modern_Armchair/Couch': -90.0, 'Vintage_Retro_Sofa/Armchair_Long': -90.0}
warn = []          # things the runner should read
used = {}          # label -> asset path, for every Fab or Megascans mesh that was found and placed
fallback = []      # labels built from simple shapes because the asset was not installed
made = [0]


def open_level():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if w is None or w.get_name() != LEVEL.split('/')[-1]:
        les.load_level(LEVEL)


def setp(obj, **kw):
    for k, v in kw.items():
        try:
            obj.set_editor_property(k, v)
        except Exception as e:
            warn.append('%s.%s: %s' % (type(obj).__name__, k, str(e)[:60]))


# ---------- materials ----------
_mat = {}


def _hexcol(h):
    h = h.lstrip('#')

    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)


def ensure_mat(name, tint, rough, metal=0.0, glow=0.0, glow_hex=None):
    # Adds an instance to the M3 kit (same master and parameters as create_materials.py) if it is missing.
    path = M + name
    if eal.does_asset_exist(path):
        return
    master = unreal.load_asset(M + 'M_Nocturne_Base')
    if master is None:
        raise Exception('villa_kit: run create_materials.py first (M_Nocturne_Base is missing)')
    mel = unreal.MaterialEditingLibrary
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, M.rstrip('/'), unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', _hexcol(tint))
    mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
    mel.set_material_instance_scalar_parameter_value(mi, 'Metallic', metal)
    mel.set_material_instance_scalar_parameter_value(mi, 'Glow', glow)
    if glow_hex:
        mel.set_material_instance_vector_parameter_value(mi, 'GlowColor', _hexcol(glow_hex))
    mel.update_material_instance(mi)
    eal.save_asset(path)


def mat(name):
    # 'A|B' means: A if it exists, else B. The Megascans-backed '<name>_MS' instance wins when present.
    # A name starting with '/' is a full asset path (for materials from installed packs).
    if name not in _mat:
        for n in name.split('|'):
            for p in ((n,) if n.startswith('/') else (M + n + '_MS', M + n)):
                if eal.does_asset_exist(p):
                    _mat[name] = unreal.load_asset(p)
                    break
            if name in _mat:
                break
        if _mat.get(name) is None:
            raise Exception('missing material ' + name)
    return _mat[name]


# ---------- actors ----------
def clear(*roots):
    for a in eas.get_all_level_actors():
        if str(a.get_folder_path()).split('/')[0] in roots:
            eas.destroy_actor(a)


def by_label():
    return {a.get_actor_label(): a for a in eas.get_all_level_actors()}


def retire(labels, delete=False, prefixes=()):
    # Earlier scripts own these actors and will make them again when rerun, so this is applied on every run.
    # delete=False keeps the actor but makes it invisible and walk-through.
    n = 0
    for a in eas.get_all_level_actors():
        l = a.get_actor_label()
        if l in labels or any(l.startswith(p) for p in prefixes):
            if delete:
                eas.destroy_actor(a)
            else:
                c = getattr(a, 'static_mesh_component', None)
                if c:
                    setp(c, visible=False, cast_shadow=False)
                    c.set_collision_profile_name('NoCollision')   # the profile is what a saved level reloads: without it the piece comes back solid
                    c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            n += 1
    return n


def _finish(a, label, folder, m, collide, shadow, visible=True):
    a.set_actor_label(label)
    a.set_folder_path(folder)
    c = a.static_mesh_component
    if m:
        c.set_material(0, mat(m))
    c.set_editor_property('cast_shadow', shadow)
    if not collide:
        c.set_collision_profile_name('NoCollision')   # the profile is what a saved level reloads: without it the piece comes back solid
        c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if not visible:
        a.set_actor_hidden_in_game(True)
        setp(c, visible=False, cast_shadow=False)
    made[0] += 1
    return a


def box(label, x0, y0, z0, x1, y1, z1, m, folder, collide=False, shadow=True, visible=True):
    a = eas.spawn_actor_from_object(CUBE, unreal.Vector(min(x0, x1), min(y0, y1), min(z0, z1)))
    a.set_actor_scale3d(unreal.Vector(abs(x1 - x0) / 100.0, abs(y1 - y0) / 100.0, abs(z1 - z0) / 100.0))
    return _finish(a, label, folder, m, collide, shadow, visible)


def rbox(label, cx, cy, z0, sx, sy, sz, yaw, m, folder, collide=False, shadow=True):
    # a box of size (sx, sy, sz) centred on (cx, cy), standing on z0, turned by yaw about its centre
    r = math.radians(yaw)
    hx, hy = sx / 2.0, sy / 2.0
    lx = cx - (hx * math.cos(r) - hy * math.sin(r))
    ly = cy - (hx * math.sin(r) + hy * math.cos(r))
    a = eas.spawn_actor_from_object(CUBE, unreal.Vector(lx, ly, z0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
    return _finish(a, label, folder, m, collide, shadow)


def cyl(label, x, y, z0, z1, dia, m, folder, shadow=True, mesh=None, collide=False):
    a = eas.spawn_actor_from_object(mesh or CYL, unreal.Vector(x, y, (z0 + z1) / 2.0))
    a.set_actor_scale3d(unreal.Vector(dia / 100.0, dia / 100.0, (z1 - z0) / 100.0))
    return _finish(a, label, folder, m, collide, shadow)


class Frame(object):
    # A local frame for furniture built from parts: origin (ox, oy), turned by yaw. Local +X is the
    # piece's front. Parts are given in local coordinates, so a whole piece turns by changing one number.
    def __init__(self, name, ox, oy, yaw, folder, z=0.0):
        self.name, self.ox, self.oy, self.yaw, self.folder, self.z = name, ox, oy, yaw, folder, z
        self.parts = []

    def pt(self, x, y):
        r = math.radians(self.yaw)
        return self.ox + x * math.cos(r) - y * math.sin(r), self.oy + x * math.sin(r) + y * math.cos(r)

    def box(self, part, x0, y0, z0, x1, y1, z1, m, collide=False, shadow=True):
        cx, cy = self.pt((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        a = rbox('%s_%s' % (self.name, part), cx, cy, self.z + min(z0, z1), abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), self.yaw, m, self.folder, collide, shadow)
        self.parts.append(a)
        return a

    def cyl(self, part, x, y, z0, z1, dia, m, shadow=True, mesh=None):
        wx, wy = self.pt(x, y)
        a = cyl('%s_%s' % (self.name, part), wx, wy, self.z + z0, self.z + z1, dia, m, self.folder, shadow, mesh)
        self.parts.append(a)
        return a

    def weld(self, movable=False):
        # hang every part on the first one, so the game can move the whole piece by moving that one actor
        root = self.parts[0]
        rule = unreal.AttachmentRule.KEEP_WORLD
        for a in self.parts:
            if movable:
                a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            if a is not root:
                a.attach_to_actor(root, '', rule, rule, rule, False)
        return root


# ---------- free Fab and Megascans meshes ----------
def find_mesh(spec):
    # spec is an asset path, or a folder ending in '/' (the biggest static mesh inside is taken),
    # or 'folder/|word' to take the biggest mesh whose name contains word.
    word = None
    if '|' in spec:
        spec, word = spec.split('|')
    path = spec if spec.startswith('/') else FAB + spec
    if not path.endswith('/'):
        return unreal.load_asset(path) if eal.does_asset_exist(path) else None
    path = path.rstrip('/')
    if not eal.does_directory_exist(path):
        return None
    best, size = None, -1.0
    for p in eal.list_assets(path, True, False):
        if word and word.lower() not in p.split('/')[-1].lower():
            continue
        d = eal.find_asset_data(p)
        try:
            cls = str(d.asset_class_path.asset_name)
        except Exception:
            cls = str(getattr(d, 'asset_class', ''))
        if cls != 'StaticMesh':
            continue
        sm = unreal.load_asset(p.split('.')[0])
        if sm is None:
            continue
        e = sm.get_bounds().box_extent
        v = e.x * e.y * e.z
        if v > size:
            best, size = sm, v
    return best


def fab(label, specs, x, y, height, yaw, z0=0.0, folder='', collide=False, shadow=True, fit='height'):
    # Places the first installed mesh from specs, scaled so its height (or its longest side on the
    # floor, fit='width') matches, standing on z0 and centred on (x, y). Returns None when none of the
    # specs is installed; the caller then builds the piece from simple shapes.
    if isinstance(specs, str):
        specs = [specs]
    sm = None
    for s in specs:
        sm = find_mesh(s)
        if sm is not None:
            yaw += FAB_YAW.get(s, 0.0)
            break
    if sm is None:
        fallback.append(label)
        return None
    e = sm.get_bounds().box_extent
    s = height / max((e.z if fit == 'height' else max(e.x, e.y)) * 2, 0.0001)
    a = eas.spawn_actor_from_object(sm, unreal.Vector(x, y, z0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    o, ext = a.get_actor_bounds(False)
    a.set_actor_location(unreal.Vector(2 * x - o.x, 2 * y - o.y, 2 * z0 - (o.z - ext.z)), False, False)
    a.set_actor_label(label)
    a.set_folder_path(folder)
    c = a.static_mesh_component
    if not collide:
        c.set_collision_profile_name('NoCollision')   # the profile is what a saved level reloads: without it the piece comes back solid
        c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property('cast_shadow', shadow)
    used[label] = sm.get_path_name().split('.')[0]
    made[0] += 1
    return a


def top_of(a):
    o, e = a.get_actor_bounds(False)
    return o.z + e.z


# ---------- lights, exposure, marks ----------
def lamp(label, x, y, z, cd, radius, kelvin, src, shadows, folder, scale=1.0):
    l = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    l.set_actor_label(label)
    l.set_folder_path(folder)
    c = l.point_light_component
    setp(c, intensity_units=unreal.LightUnits.CANDELAS)
    c.set_intensity(cd * scale)
    c.set_attenuation_radius(radius)
    setp(c, use_temperature=True, temperature=kelvin, source_radius=src, cast_shadows=shadows)
    return l


def exposure_volume(label, x0, y0, z0, x1, y1, z1, bias, priority, folder, blend=120.0, grade=None):
    # A bounded volume that locks exposure inside one room (STYLE.md: no exposure pumping). grade is an
    # optional dict of post-process settings (e.g. vignette_intensity); each gets its override flag set.
    v = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
    v.set_actor_label(label)
    v.set_folder_path(folder)
    v.set_actor_scale3d(unreal.Vector((x1 - x0) / 200.0, (y1 - y0) / 200.0, (z1 - z0) / 200.0))
    setp(v, unbound=False, blend_radius=blend, priority=priority)
    s = v.settings
    setp(s, override_auto_exposure_method=True, auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,
         override_auto_exposure_bias=True, auto_exposure_bias=bias,
         override_auto_exposure_apply_physical_camera_exposure=True, auto_exposure_apply_physical_camera_exposure=False)
    for k, val in (grade or {}).items():
        setp(s, **{'override_' + k: True, k: val})
    setp(v, settings=s)
    return v


def mark(label, x, y, z, yaw, folder, tags=()):
    # An empty marker the gameplay and character work snaps to. Tags are how Blueprints find it.
    a = eas.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    setp(a, tags=[unreal.Name(t) for t in tags])
    return a


def report(room, **extra):
    d = {'room': room, 'pieces': made[0], 'fab_used': used, 'built_from_shapes': fallback, 'warnings': warn}
    d.update(extra)
    return json.dumps(d)
