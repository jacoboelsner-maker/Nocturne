"""A stand-in for Unreal's `unreal` module, just enough to dry-run the room build scripts outside the editor.

It proves three things only: the scripts are valid Python that runs start to finish, every actor they
would spawn has a known position and size (so layouts can be checked and drawn), and they behave when
the free Fab meshes are missing as well as when they are present. It proves nothing about how Unreal
itself behaves: property names, material looks and lighting are untested until the scripts run in the editor.
"""
import math, os, tempfile
from unittest.mock import MagicMock


import runpy
_UNREAL = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'tools', 'unreal')
SHAPES = runpy.run_path(os.path.join(_UNREAL, 'prop_shapes.py'))
BEAUTY = runpy.run_path(os.path.join(_UNREAL, 'beauty_shapes.py'))          # the art-direction pass's shapes (beauty_pass.py)


class Vector(object):
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __repr__(self):
        return 'V(%.1f, %.1f, %.1f)' % (self.x, self.y, self.z)


class Rotator(object):
    def __init__(self, roll=0.0, pitch=0.0, yaw=0.0):
        self.roll, self.pitch, self.yaw = float(roll), float(pitch), float(yaw)


class Simple(object):
    def __init__(self, *a, **k):
        self.a, self.k = a, k


class Name(str):
    pass


class FakeMesh(object):
    sized = False                              # True when extent and origin are the mesh's real shape
    def __init__(self, path, extent=(50.0, 50.0, 50.0), origin=(0.0, 0.0, 0.0)):
        self.path, self.extent, self.origin = path, extent, origin

    def get_bounds(self):
        b = MagicMock()
        b.box_extent = Vector(*self.extent)
        b.origin = Vector(*self.origin)
        return b

    def get_path_name(self):
        return self.path + '.' + self.path.split('/')[-1]

    def get_name(self):
        return self.path.split('/')[-1]

    def generated_class(self):                 # a Blueprint asset: its class, for spawn_actor_from_class
        return type(self.get_name(), (), {'_kind': self.get_name(), 'path': self.path})

    def __getattr__(self, n):                  # any other asset call (set_editor_property, set_material, ...) is accepted
        if n.startswith('__'):
            raise AttributeError(n)
        return MagicMock()


class FakeComponent(object):
    def __init__(self):
        self.materials, self.props, self.collision = {}, {}, True
        self.intensity = self.radius = None

    def set_material(self, i, m):
        if m is None:
            raise Exception('set_material(None)')
        self.materials[i] = m

    def set_editor_property(self, k, v):
        self.props[k] = v

    def get_editor_property(self, k):
        return self.props.get(k)

    def set_collision_enabled(self, v):
        self.collision = False

    def set_mobility(self, v):
        self.props['mobility'] = v

    def set_intensity(self, v):
        self.intensity = v

    def set_attenuation_radius(self, v):
        self.radius = v

    def set_light_color(self, v):
        pass

    def __getattr__(self, n):
        if n.startswith('__'):
            raise AttributeError(n)
        return MagicMock()


class FakeActor(object):
    def __init__(self, kind, obj, loc, rot):
        self.kind, self.obj = kind, obj
        self.loc = Vector(loc.x, loc.y, loc.z)
        self.rot = rot or Rotator()
        self.scale = Vector(1, 1, 1)
        self.label, self.folder = '', ''
        self.props, self.parent, self.hidden = {}, None, False
        self.static_mesh_component = FakeComponent()
        self.light_component = self.point_light_component = self.component = self.static_mesh_component
        self.audio_component = self.static_mesh_component          # an AmbientSound's (place_night.py)
        self.settings = MagicMock()

    def get_component_by_class(self, cls):                         # a SkyAtmosphere's (place_night.py)
        return self.static_mesh_component

    def set_actor_scale3d(self, v):
        self.scale = Vector(v.x, v.y, v.z)

    def get_actor_scale3d(self):
        return Vector(self.scale.x, self.scale.y, self.scale.z)

    def set_actor_label(self, s):
        self.label = s

    def get_actor_label(self):
        return self.label

    def set_folder_path(self, s):
        self.folder = s

    def get_folder_path(self):
        return self.folder

    def set_actor_location(self, v, sweep, teleport):
        self.loc = Vector(v.x, v.y, v.z)

    def set_actor_hidden_in_game(self, b):
        self.hidden = b

    def set_is_temporarily_hidden_in_editor(self, hidden):     # build_vista.py hides the M2 sea plane
        self.editor_hidden = bool(hidden)

    def set_actor_hidden_in_game(self, hidden):
        self.hidden = bool(hidden)

    def set_editor_property(self, k, v):
        self.props[k] = v

    def attach_to_actor(self, parent, socket, a, b, c, weld):
        self.parent = parent

    def attach_to_component(self, comp, socket, a, b, c, weld):
        self.parent, self.socket = comp, str(socket)

    def set_actor_relative_location(self, v, sweep, teleport):
        self.rel = Vector(v.x, v.y, v.z)

    def set_actor_relative_rotation(self, r, sweep, teleport):
        self.rel_rot = r

    def get_components_by_class(self, cls):
        return list(getattr(self, 'components', []))

    @property
    def tags(self):
        return self.props.get('tags', [])

    @tags.setter
    def tags(self, v):
        self.props['tags'] = list(v)

    def get_actor_location(self):
        return Vector(self.loc.x, self.loc.y, self.loc.z)

    def get_actor_rotation(self):
        return Rotator(self.rot.roll, self.rot.pitch, self.rot.yaw)

    def get_cine_camera_component(self):
        return self.component

    def get_actor_bounds(self, only_colliding):
        # imported meshes: pivot at the centre of the base, as most furniture exports are
        e = self.obj.extent if isinstance(self.obj, FakeMesh) else (50.0, 50.0, 50.0)
        ex, ey, ez = e[0] * self.scale.x, e[1] * self.scale.y, e[2] * self.scale.z
        r = math.radians(self.rot.yaw)
        bx = abs(ex * math.cos(r)) + abs(ey * math.sin(r))
        by = abs(ex * math.sin(r)) + abs(ey * math.cos(r))
        return Vector(self.loc.x, self.loc.y, self.loc.z + ez), Vector(bx, by, ez)

    def footprint(self):
        """Corner points (x, y) and the z range, for cubes (pivot at the min corner) and centred shapes."""
        name = self.obj.path if isinstance(self.obj, FakeMesh) else ''
        sx, sy, sz = self.scale.x * 100, self.scale.y * 100, self.scale.z * 100
        r = math.radians(self.rot.yaw)
        c, s = math.cos(r), math.sin(r)
        if getattr(self.obj, 'sized', False):          # a mesh whose real shape is known (tools/unreal/prop_shapes.py)
            (ex, ey, ez), (ox, oy, oz) = self.obj.extent, self.obj.origin
            ex, ey, ox, oy = ex * self.scale.x, ey * self.scale.y, ox * self.scale.x, oy * self.scale.y
            pts = [(ox - ex, oy - ey), (ox + ex, oy - ey), (ox + ex, oy + ey), (ox - ex, oy + ey)]
            z0, z1 = self.loc.z + (oz - ez) * self.scale.z, self.loc.z + (oz + ez) * self.scale.z
            if abs(self.rot.pitch) == 90:              # a knob laid on its side: its height runs along x
                d = (oz + ez) * self.scale.z
                pts = [(0, -ey), (d, -ey), (d, ey), (0, ey)] if self.rot.pitch < 0 else [(-d, -ey), (0, -ey), (0, ey), (-d, ey)]
                z0, z1 = self.loc.z - ex, self.loc.z + ex
        elif name.endswith('SM_Cube'):
            pts = [(0, 0), (sx, 0), (sx, sy), (0, sy)]
            z0, z1 = self.loc.z, self.loc.z + sz
        else:
            pts = [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
            z0, z1 = self.loc.z - sz / 2, self.loc.z + sz / 2
        return [(self.loc.x + x * c - y * s, self.loc.y + x * s + y * c) for x, y in pts], z0, z1


# ---- a small Sequencer: it records what a script keys, so shot lists can be checked. It does not prove
# that Unreal's Sequencer accepts the same calls. ----
class FrameRate(object):
    def __init__(self, numerator=24, denominator=1):
        self.numerator, self.denominator = numerator, denominator


class FrameNumber(object):
    def __init__(self, value=0):
        self.value = int(value)


class Props(object):
    def __init__(self, *a, **k):
        self.props = dict(k)

    def set_editor_property(self, k, v):
        self.props[k] = v

    def get_editor_property(self, k):
        return self.props.get(k)


class FakeChannel(object):
    def __init__(self):
        self.keys = []

    def add_key(self, time, new_value, sub_frame=0.0, time_unit=None, interpolation=None):
        if not isinstance(time, FrameNumber):
            raise Exception('add_key wants a FrameNumber')
        self.keys.append((time.value, new_value))


class FakeSection(Props):
    def __init__(self, n):
        Props.__init__(self)
        self.range, self.channels, self.camera = None, [FakeChannel() for _ in range(n)], None

    def set_range(self, a, b):
        if not b > a:
            raise Exception('empty section range')
        self.range = (a, b)

    def get_all_channels(self):
        return self.channels

    def set_camera_binding_id(self, b):
        self.camera = b

    def set_completion_mode(self, m):
        self.props['completion_mode'] = m


class FakeTrack(object):
    CHANNELS = {'MovieScene3DTransformTrack': 9, 'MovieSceneCameraCutTrack': 0}

    def __init__(self, kind):
        self.kind, self.sections, self.prop = kind, [], None

    def add_section(self):
        s = FakeSection(self.CHANNELS.get(self.kind, 1))
        self.sections.append(s)
        return s

    def set_property_name_and_path(self, name, path):
        self.prop = path


class FakeBinding(object):
    def __init__(self, obj):
        self.obj, self.tracks, self.parent = obj, [], None

    def add_track(self, cls):
        t = FakeTrack(cls._kind)
        self.tracks.append(t)
        return t

    def set_parent(self, b):
        self.parent = b


class FakeSequence(object):
    def __init__(self, path):
        self.path, self.bindings, self.tracks, self.marked = path, [], [], []
        self.rate, self.start, self.end = None, None, None

    def set_display_rate(self, r):
        self.rate = r

    def get_tick_resolution(self):
        return FrameRate(24000, 1)

    def set_playback_start(self, f):
        self.start = f

    def set_playback_end(self, f):
        self.end = f

    def add_possessable(self, obj):
        if obj is None:
            raise Exception('add_possessable(None)')
        b = FakeBinding(obj)
        self.bindings.append(b)
        return b

    def add_track(self, cls):
        t = FakeTrack(cls._kind)
        self.tracks.append(t)
        return t

    def get_binding_id(self, b):
        return b

    def add_marked_frame(self, mf):
        self.marked.append((mf.props['frame_number'].value, mf.props['label']))     # in ticks, as Unreal keeps them


class World(object):
    """One fake level and one fake content folder."""

    def __init__(self, installed):
        self.actors = []
        self.installed = installed        # 'none' or 'all': are the free Fab meshes in the project?
        self.created = set()
        self.sequences = {}
        self.saved = 0

    def exists(self, path):
        if path in self.created:
            return True
        if path.startswith('/Game/Nocturne/Materials/'):
            n = path.split('/')[-1]
            return n in KIT or n == 'M_Nocturne_Base'
        if path.startswith('/Game/Nocturne/Environment/'):
            return True
        if path.startswith(('/Engine/', '/Game/LevelPrototyping/', '/Game/Nocturne/Maps/', '/Game/InspectionSystemPro/')):
            return True                    # the examine pack is in the project (Jacob's own, 2026-12-19)
        if path.startswith(('/Game/Fab/', '/Game/Vefects/', '/Game/PN_', '/Game/GV_')):
            return self.installed == 'all'
        return False


# the M3 material kit (tools/unreal/create_materials.py)
KIT = set('''MI_Plaster_White MI_Limestone_Honey MI_Terracotta MI_Majolica_Blue MI_Majolica_Yellow MI_Marble_White
MI_Walnut_Dark MI_Brass MI_Linen_Ivory MI_Velvet_Plum MI_Velvet_Ultramarine MI_Shutter_Green MI_Iron_Black MI_Soot_Black
MI_Sea_Night MI_Lampshade_Cream MI_Ember MI_Candle_Flame MI_Baize_Green MI_Mirror_Smoked MI_Stucco_White MI_Shell_White
MI_Rug_Navy MI_Limestone_Weathered MI_Brick_Soot MI_Iron_White MI_Paving_Stone'''.split())


def make(world):
    """Returns a module-like object to pass to the scripts as `unreal`."""
    u = MagicMock()
    u.SystemLibrary.line_trace_single.return_value = None      # no collision here: a trace hits nothing (dress_parlor.py's shelf search)
    u.Vector, u.Rotator, u.Name = Vector, Rotator, Name
    u.LinearColor = u.Vector4 = u.Text = Simple
    u.FrameNumber, u.FrameRate = FrameNumber, FrameRate
    u.MovieSceneMarkedFrame = u.CameraFilmbackSettings = u.CameraFocusSettings = Props

    class EAS(object):
        def get_all_level_actors(self):
            return list(world.actors)

        def destroy_actor(self, a):
            if a in world.actors:
                world.actors.remove(a)

        def spawn_actor_from_object(self, obj, loc, rot=None):
            if obj is None:
                raise Exception('spawn_actor_from_object(None)')
            a = FakeActor('mesh', obj, loc, rot)
            world.actors.append(a)
            return a

        def spawn_actor_from_class(self, cls, loc, rot=None):
            a = FakeActor(getattr(cls, '_kind', 'class'), cls, loc, rot)
            world.actors.append(a)
            return a

    class LES(object):
        def load_level(self, p):
            pass

        def new_level(self, p):
            pass

        def save_current_level(self):
            world.saved += 1

    class UES(object):
        def get_editor_world(self):
            w = MagicMock()
            w.get_name.return_value = 'Lvl_Parlor'
            return w

    subs = {}
    for name, cls in (('EditorActorSubsystem', EAS), ('LevelEditorSubsystem', LES), ('UnrealEditorSubsystem', UES)):
        marker = type(name, (), {})
        setattr(u, name, marker)
        subs[marker] = cls()
    u.get_editor_subsystem = lambda c: subs[c]
    for k in ('PointLight', 'DirectionalLight', 'SkyLight', 'SkyAtmosphere', 'ExponentialHeightFog', 'PostProcessVolume',
              'PlayerStart', 'NavMeshBoundsVolume', 'TargetPoint', 'SpotLight', 'RectLight', 'StaticMeshActor', 'CineCameraActor',
              'AmbientSound', 'DecalActor', 'DecalComponent', 'LevelSequence', 'MovieSceneCameraCutTrack', 'MovieScene3DTransformTrack', 'MovieSceneFloatTrack',
              'MovieSceneFadeTrack', 'MovieSceneVisibilityTrack'):
        setattr(u, k, type(k, (), {'_kind': k}))

    def load_asset(path):
        if not world.exists(path):
            return None
        if path.endswith('NS_Candle_Flame_01'):
            return FakeMesh(path, (2, 2, 5))
        b = SHAPES['bounds'](path.split('/')[-1]) if path.startswith('/Game/Nocturne/Props/') else None
        b = b or (BEAUTY['beauty_bounds'](path.split('/')[-1]) if path.startswith('/Game/Nocturne/Props/') else None)
        # The fanlight is a half ring of radius 40 whose centre is 180 above its pivot (create_meshes.py): without
        # its real shape it counts as a cube around the pivot, which is down in the doorway since the transoms were raised.
        b = b or ({'SM_ArchFanlight_Ring': ((-40, -2, 180), (40, 2, 220))}.get(path.split('/')[-1]) if path.startswith('/Game/Nocturne/Environment/') else None)
        if b:
            lo, hi = b
            m = FakeMesh(path, tuple((hi[i] - lo[i]) / 2.0 for i in range(3)), tuple((hi[i] + lo[i]) / 2.0 for i in range(3)))
            m.sized = True
            return m
        return FakeMesh(path)

    u.load_asset = load_asset

    class EAL(object):
        @staticmethod
        def does_asset_exist(p):
            return world.exists(p)

        @staticmethod
        def does_directory_exist(p):
            return p.startswith('/Game/Fab/') and world.installed == 'all'

        @staticmethod
        def list_assets(p, recursive=True, include_folder=False):
            return [p + '/SM_Main.SM_Main', p + '/T_Main_BaseColor.T_Main_BaseColor']

        @staticmethod
        def find_asset_data(p):
            d = MagicMock()
            d.asset_class_path.asset_name = 'StaticMesh' if '/SM_' in p else 'Texture2D'
            return d

        @staticmethod
        def save_asset(p, only_if_is_dirty=True):
            if p.startswith('/Game/Nocturne/Props/'):          # create_prop_meshes.py: the mesh it made now exists
                world.created.add(p)

        @staticmethod
        def save_loaded_asset(a):
            pass

        @staticmethod
        def duplicate_asset(src, dst):
            world.created.add(dst)
            return MagicMock()

        @staticmethod
        def delete_asset(p):
            world.sequences.pop(p, None)
            world.created.discard(p)

    u.EditorAssetLibrary = EAL

    tools = MagicMock()

    def create_asset(name, folder, cls, factory):
        path = folder.rstrip('/') + '/' + name
        world.created.add(path)
        if getattr(cls, '_kind', '') == 'LevelSequence':
            if path in world.sequences:
                raise Exception('create_asset: %s already exists' % path)
            world.sequences[path] = FakeSequence(path)
            return world.sequences[path]
        return MagicMock()

    tools.create_asset = create_asset

    def import_asset_tasks(tasks):             # the file is taken on trust: the asset then exists at its destination
        for t in tasks:
            world.created.add(t.destination_path.rstrip('/') + '/' + t.destination_name)

    tools.import_asset_tasks = import_asset_tasks
    u.AssetToolsHelpers.get_asset_tools.return_value = tools
    return u


def run(world, files, extra=None):
    """Concatenates the files the way the editor runner does and executes them. Returns the last expression."""
    import ast
    src = '\n'.join(open(f, encoding='utf-8').read() for f in files)
    tree = ast.parse(src)
    last = tree.body.pop() if isinstance(tree.body[-1], ast.Expr) else None
    # build_study.py writes the meshes it makes as OBJ files and looks for paper textures: both go to a scratch folder
    scratch = os.path.join(tempfile.gettempdir(), 'nocturne_dry_run')
    g = {'unreal': make(world), '__name__': 'room_script', 'OBJ_DIR': os.path.join(scratch, 'meshes'), 'TEX_SRC': os.path.join(scratch, 'no_textures'),
         'REPO': os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))}
    g.update(extra or {})
    exec(compile(tree, 'room_script', 'exec'), g)
    if last is not None:
        return eval(compile(ast.Expression(last.value), 'room_script', 'eval'), g)
