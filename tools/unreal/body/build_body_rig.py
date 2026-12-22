# The suspects' bodies, made to move without hand wiring (D62, docs/ANIMATION.md sections 5 and 6).
# Run through unreal-mcp execute_python with the parlor open, after place_characters.py, tailor_characters.py and
# dress_characters.py (it looks for MH_<Name>), as ONE script made of:
#     villa_kit.py + camera_values.py + body_values.py + body/rig_plan.py + body/build_body_rig.py
# tools/unreal/body/run_body.ps1 sends exactly that. NOT YET RUN IN THE EDITOR.
#
# Why not the animation blueprint of PR 48: Python cannot wire an animation graph, so that one waited for hand work
# for two days. A Control Rig graph CAN be written from Python (RigVMController), and a Control Rig component on the
# figure runs it on the Body mesh with no animation blueprint at all. So, for each of Lucia, Nico and Enzo:
#   1. SEAT: Lucia and Enzo are moved to their seats (camera_values.PLACES: the sofa, the card chair). Their
#      interview camera comes down to a seated eye. Nico stays where he stands.
#   2. RIG: /Game/Nocturne/Characters/Animation/Rig/CR_Suspect_Body_<Name>, on the Body's skeleton: one float control
#      per channel of the body track (body.py), plus Time and Life, and a Forwards Solve graph made from rig_plan.py:
#      hips to the seat, feet held, the back's lean and breath, the shrug, each hand to the weighted mix of its places
#      (the ear, the lap, the lighter), the elbow aimed, the wrist straight, the palm's turn, the fingers' curl.
#      The rig starts from the bind pose each frame and makes the whole pose: the standing idle is no longer used.
#   3. HOOK: on the figure MH_<Name>, a Control Rig component 'BodyRig' (attached to the Body, so the rig's space is
#      the Body's) set to that rig, and a 'BodyDriver' component (BPC_SuspectBody, graph in bpc_suspect_body.dsl) that
#      maps the rig onto the Body at BeginPlay, asks the helper for the body track (GET /bp/body) and sets the controls.
# Rerun safely: the rig keeps its asset and has its controls and graph rebuilt; the components are found by name and
# set again. UNDO = True removes the two components (the Body plays its idle again) and puts Lucia and Enzo back where
# place_interviews.py had them standing; the rigs stay, unused.
#
# Least sure in 5.9 (each is tried, and the report says which way worked or what failed):
#   - RigVM unit struct paths and pin names (UNITS below). Pins are matched by name ignoring case and a 'b' prefix,
#     and a missing pin is reported with the pins the node does have.
#   - how a new Control Rig asset is made and its bones imported; how the component is given its rig class.
#   - that the rig's global space is the Body's component space when the component is attached to the Body.
import json
import math

UNDO = globals().get('UNDO', False)
ONLY = globals().get('ONLY', None)
SEAT_THEM = globals().get('SEAT_THEM', True)
STAND_SPOTS = {'Lucia': ((330.0, 118.0), 0.0), 'Enzo': ((-212.0, -188.0), 110.0)}   # place_interviews.py before D62, for UNDO
rep = {'rigs': {}, 'seated': {}, 'hooked': {}, 'warnings': warn, 'unit_misses': {}, 'how': {}}

# ---------------------------------------------------------------------------------------------------- RigVM units
# kind -> (struct path, {input name: pin}, output pin or None). One place to correct a name if 5.9 differs.
CR, VM = '/Script/ControlRig.', '/Script/RigVM.'
UNITS = {
    'ctl': (CR + 'RigUnit_GetControlFloat', {'name': 'Control'}, 'FloatValue'),
    'add': (VM + 'RigVMFunction_MathFloatAdd', {'a': 'A', 'b': 'B'}, 'Result'),
    'mul': (VM + 'RigVMFunction_MathFloatMul', {'a': 'A', 'b': 'B'}, 'Result'),
    'sin': (VM + 'RigVMFunction_MathFloatSin', {'a': 'Value'}, 'Result'),
    'max': (VM + 'RigVMFunction_MathFloatMax', {'a': 'A', 'b': 'B'}, 'Result'),
    'vadd': (VM + 'RigVMFunction_MathVectorAdd', {'a': 'A', 'b': 'B'}, 'Result'),
    'vsub': (VM + 'RigVMFunction_MathVectorSub', {'a': 'A', 'b': 'B'}, 'Result'),
    'vscale': (VM + 'RigVMFunction_MathVectorScale', {'a': 'Value', 'b': 'Factor'}, 'Result'),
    'vunit': (VM + 'RigVMFunction_MathVectorUnit', {'a': 'Value'}, 'Result'),
    'qaxis': (VM + 'RigVMFunction_MathQuaternionFromAxisAndAngle', {'axis': 'Axis', 'angle': 'Angle'}, 'Result'),
    'qmul': (VM + 'RigVMFunction_MathQuaternionMul', {'a': 'A', 'b': 'B'}, 'Result'),
    'bone_t': (CR + 'RigUnit_GetTransform', {}, 'Transform.Translation'),
    'bone_q': (CR + 'RigUnit_GetTransform', {}, 'Transform.Rotation'),
    'set_t': (CR + 'RigUnit_SetTranslation', {}, None),
    'set_q': (CR + 'RigUnit_SetRotation', {}, None),
    'ik': (CR + 'RigUnit_TwoBoneIKSimplePerItem', {}, None),
    'begin': (CR + 'RigUnit_BeginExecution', {}, None),
}
SPACE = {'global': 'GlobalSpace', 'local': 'LocalSpace'}


def item(bone):
    return '(Type=Bone,Name="%s")' % bone


NO_ITEM = '(Type=None,Name="None")'


def fvec(v):
    return '(X=%.6f,Y=%.6f,Z=%.6f)' % tuple(v)


def norm(s):
    s = str(s)
    if len(s) > 1 and s[0] == 'b' and s[1].isupper():
        s = s[1:]
    return s.replace('_', '').lower()


class Graph(object):
    """Nodes and links through a RigVMController, with pins found by name."""

    def __init__(self, ctrl, name):
        self.c, self.name = ctrl, name
        self.made = 0
        self.misses = []

    def node(self, kind, title, x, y):
        path = UNITS[kind][0]
        n = self.c.add_unit_node_from_struct_path(path, 'Execute', unreal.Vector2D(x, y), title)
        if n is None:
            raise RuntimeError('could not add %s (%s)' % (kind, path))
        self.made += 1
        return str(n.get_name())

    def pin(self, node, want):
        """The full path of a node's pin, by name, for 'Transform.Translation' too."""
        g = self.c.get_graph()
        n = g.find_node_by_name(node) or g.find_node(node)
        parts = want.split('.')
        pins = list(n.get_pins())
        path = None
        for part in parts:
            got = next((p for p in pins if norm(p.get_name()) == norm(part)), None)
            if got is None:
                self.misses.append('%s has no pin %s (it has: %s)' % (node, want, ', '.join(str(p.get_name()) for p in pins)))
                return None
            path = str(got.get_pin_path())
            pins = list(got.get_sub_pins())
        return path

    def default(self, node, want, value):
        p = self.pin(node, want)
        if p is not None and not self.c.set_pin_default_value(p, value, True):
            self.misses.append('%s.%s refused the value %s' % (node, want, value))

    def link(self, a_node, a_pin, b_node, b_pin):
        a, b = self.pin(a_node, a_pin), self.pin(b_node, b_pin)
        if a is not None and b is not None and not self.c.add_link(a, b):
            self.misses.append('could not link %s -> %s' % (a, b))


def build_graph(g, plan):
    """One node per expression (numbers and vectors become pin values), one per step, the steps chained in order."""
    ex = plan['exprs']
    nodes = {}
    col = [0]

    def out(key):
        """(node, pin) of an expression, making its node on first use; ('num' or 'vec', value) for a constant."""
        e = ex[key]
        if e['k'] in ('num', 'vec'):
            return (e['k'], e['v'])
        if key in nodes:
            return nodes[key]
        col[0] += 1
        n = g.node(e['k'], '%s_%s' % (e['k'], key), 200 * (col[0] % 12), 140 * (col[0] // 12))
        if e['k'] == 'ctl':
            g.default(n, 'Control', e['name'])
        elif e['k'] in ('bone_t', 'bone_q'):
            g.default(n, 'Item', item(e['bone']))
            g.default(n, 'Space', SPACE[e.get('space', 'global')])
            g.default(n, 'Initial', 'True' if e.get('initial') else 'False')
        else:
            for arg, pin_name in UNITS[e['k']][1].items():
                feed(n, pin_name, e[arg])
        nodes[key] = (n, UNITS[e['k']][2])
        return nodes[key]

    def feed(node, pin_name, key):
        src = out(key)
        if src[0] == 'num':
            g.default(node, pin_name, '%.6f' % src[1])
        elif src[0] == 'vec':
            g.default(node, pin_name, fvec(src[1]))
        else:
            g.link(src[0], src[1], node, pin_name)

    begin = find_begin(g)
    prev = (begin, 'ExecutePin')
    for i, st in enumerate(plan['steps']):
        n = g.node(st['op'], 'step%03d_%s' % (i, st['op']), 300 * i, -600)
        if st['op'] in ('set_t', 'set_q'):
            g.default(n, 'Item', item(st['bone']))
            g.default(n, 'Space', SPACE[st.get('space', 'global')])
            g.default(n, 'Initial', 'False')
            g.default(n, 'Weight', '1.000000')
            g.default(n, 'PropagateToChildren', 'True')
            feed(n, 'Value', st['value'])
        else:
            g.default(n, 'ItemA', item(st['a']))
            g.default(n, 'ItemB', item(st['b']))
            g.default(n, 'EffectorItem', NO_ITEM)        # the hand and foot follow their parent; the wrist is set after
            g.default(n, 'PrimaryAxis', fvec(st['primary']))
            g.default(n, 'SecondaryAxis', fvec(st['secondary']))
            g.default(n, 'SecondaryAxisWeight', '1.000000')
            g.default(n, 'PoleVectorKind', 'Location')
            g.default(n, 'PoleVectorSpace', NO_ITEM)
            g.default(n, 'EnableStretch', 'False')
            g.default(n, 'Weight', '1.000000')
            g.default(n, 'ItemALength', '%.4f' % st['len_a'])
            g.default(n, 'ItemBLength', '%.4f' % st['len_b'])
            feed(n, 'Effector.Translation', st['target'])
            feed(n, 'PoleVector', st['pole'])
        g.link(prev[0], prev[1], n, 'ExecutePin')
        prev = (n, 'ExecutePin')


def find_begin(g):
    for n in g.c.get_graph().get_nodes():
        try:
            if 'BeginExecution' in str(n.get_script_struct().get_name()):
                return str(n.get_name())
        except Exception:
            pass
    return g.node('begin', 'BeginExecution', -400, -600)


# ---------------------------------------------------------------------------------------------------- the editor side
def figure(name):
    return next((a for a in eas.get_all_level_actors() if a.get_actor_label() == 'MH_' + name), None)


def suspect(name):
    return next((a for a in eas.get_all_level_actors() if a.get_actor_label() == 'Suspect_' + name), None)


def comp_named(actor, cls, name):
    for c in actor.get_components_by_class(cls):
        if str(c.get_name()) == name:
            return c
    return None


def seat(name):
    """Lucia and Enzo to their seats, facing as the cameras expect; their own interview camera at a seated eye."""
    p = PLACES[name]
    s = suspect(name)
    if s is None:
        warn.append('Suspect_%s is not in the level: not seated' % name)
        return
    if UNDO:
        (x, y), yaw = STAND_SPOTS[name]
        eye = None
    else:
        x, y, yaw, eye = p['x'], p['y'], p['yaw'], p['eye']
    z = s.get_actor_location().z
    s.set_actor_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    cam = comp_named(s, unreal.CameraComponent, 'InterviewCam')
    if cam is not None:
        # BP_Suspect's own close-up looks at a standing face (152 cm). Seated, it comes down to the eye and looks level.
        loc = cam.get_editor_property('relative_location')
        cam.set_relative_location(unreal.Vector(loc.x, loc.y, (eye + 4.0) if eye else 152.0), False, True)
        rot = cam.get_editor_property('relative_rotation')
        cam.set_relative_rotation(unreal.Rotator(roll=0, pitch=(-2.0 if eye else 3.0), yaw=rot.yaw), False, True)
    rep['seated'][name] = {'at': [x, y, round(z)], 'yaw': yaw, 'camera_eye': eye}


def skeleton_of(body):
    mesh = body.get_editor_property('skeletal_mesh_asset') if hasattr(body, 'get_editor_property') else None
    if mesh is None:
        mesh = body.get_skeletal_mesh_asset()
    return mesh, mesh.get_editor_property('skeleton')


def new_rig(path, mesh, skeleton):
    """The Control Rig asset, made once and kept (the figure's component points at it)."""
    if eal.does_asset_exist(path):
        rep['how']['rig_asset'] = 'kept'
        return unreal.load_asset(path)
    folder, asset = path.rsplit('/', 1)
    tries = []
    try:
        bp = unreal.ControlRigBlueprintFactory.create_new_control_rig_asset(path)
        if bp:
            rep['how']['rig_asset'] = 'ControlRigBlueprintFactory.create_new_control_rig_asset'
            return bp
    except Exception as e:
        tries.append('create_new_control_rig_asset: %s' % str(e)[:100])
    try:
        f = unreal.ControlRigBlueprintFactory()
        bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(asset, folder, unreal.ControlRigBlueprint, f)
        if bp:
            rep['how']['rig_asset'] = 'AssetTools.create_asset(ControlRigBlueprintFactory)'
            return bp
    except Exception as e:
        tries.append('create_asset: %s' % str(e)[:100])
    raise RuntimeError('no Control Rig asset could be made: ' + '; '.join(tries))


def hierarchy(bp):
    for get in (lambda: bp.get_hierarchy(), lambda: bp.hierarchy, lambda: bp.get_editor_property('hierarchy')):
        try:
            h = get()
            if h is not None:
                return h
        except Exception:
            pass
    raise RuntimeError('could not read the rig\'s hierarchy')


def import_bones(bp, mesh, skeleton):
    hc = bp.get_hierarchy_controller()
    for how, call in (('import_bones_from_asset(mesh)', lambda: hc.import_bones_from_asset(mesh.get_path_name(), 'None', True, True, False, False)),
                      ('import_bones_from_asset(skeleton)', lambda: hc.import_bones_from_asset(skeleton.get_path_name(), 'None', True, True, False, False)),
                      ('import_bones(skeleton)', lambda: hc.import_bones(skeleton, 'None', True, True, False, False))):
        try:
            keys = call()
            if keys:
                rep['how']['bones'] = how
                break
        except Exception as e:
            warn.append('%s: %s' % (how, str(e)[:100]))
    try:
        bp.set_preview_mesh(mesh, True)
    except Exception:
        pass
    return hc


def bind_pose(h):
    """bone -> parent, translation and rotation at the bind pose, global, read from the rig's own hierarchy."""
    out = {}
    for key in h.get_bones():
        t = h.get_global_transform(key, True)
        parent = None
        try:
            p = h.get_first_parent(key)
            if p is not None and str(p.name) not in ('', 'None'):
                parent = str(p.name)
        except Exception:
            pass
        q = t.rotation
        out[str(key.name)] = {'parent': parent, 't': (t.translation.x, t.translation.y, t.translation.z), 'q': (q.x, q.y, q.z, q.w)}
    return out


def add_controls(bp, h, hc, plan):
    for key in list(h.get_controls()):
        hc.remove_element(key)
    for cname, default in plan['controls']:
        s = unreal.RigControlSettings()
        s.control_type = unreal.RigControlType.FLOAT
        try:
            s.animation_type = unreal.RigControlAnimationType.ANIMATION_CONTROL
        except Exception:
            pass
        try:
            s.limit_enabled = [unreal.RigControlLimitEnabled(False, False)]
        except Exception:
            pass
        try:
            s.shape_visible = False
        except Exception:
            pass
        value = h.make_control_value_from_float(default)
        hc.add_control(cname, unreal.RigElementKey(), s, value, True, False)


def to_comp(body, world_point=None, world_dir=None):
    """A point or direction in the level, in the Body's component space (its rig's global space)."""
    tr = body.get_world_transform()
    q = (tr.rotation.x, tr.rotation.y, tr.rotation.z, tr.rotation.w)
    s = tr.scale3d
    if world_point is not None:
        d = v_sub(world_point, (tr.translation.x, tr.translation.y, tr.translation.z))
        v = q_rotate(q_inv(q), d)
        return (v[0] / s.x, v[1] / s.y, v[2] / s.z)
    return v_unit(q_rotate(q_inv(q), world_dir))


def frame_of(name, body):
    s = suspect(name)
    loc, yaw = s.get_actor_location(), math.radians(s.get_actor_rotation().yaw)
    return {'O': to_comp(body, world_point=(loc.x, loc.y, loc.z)),          # BP_Suspect's root is on the floor
            'F': to_comp(body, world_dir=(math.cos(yaw), math.sin(yaw), 0.0)),
            'R': to_comp(body, world_dir=(-math.sin(yaw), math.cos(yaw), 0.0)),
            'U': to_comp(body, world_dir=(0.0, 0.0, 1.0))}


def build_rig(name, fig):
    body = comp_named(fig, unreal.SkeletalMeshComponent, 'Body')
    if body is None:
        raise RuntimeError('MH_%s has no Body mesh' % name)
    mesh, skeleton = skeleton_of(body)
    path = '%s/%s' % (RIG_DIR, RIG_NAME % name)
    bp = new_rig(path, mesh, skeleton)
    hc = import_bones(bp, mesh, skeleton)
    h = hierarchy(bp)
    skel = bind_pose(h)
    missing = [b for b in BODY_BONES if b not in skel]
    fr = frame_of(name, body)
    plan = make_plan(name, skel, fr, PLACES[name]['seated'])
    add_controls(bp, h, hc, plan)
    ctrl = None
    for get in (lambda: bp.get_controller_by_name('RigVMModel'), lambda: bp.get_default_controller(), lambda: bp.get_controller()):
        try:
            ctrl = get()
            if ctrl is not None:
                break
        except Exception:
            pass
    if ctrl is None:
        raise RuntimeError('no graph controller on the rig')
    g = Graph(ctrl, name)
    for n in list(ctrl.get_graph().get_nodes()):        # rebuilt every run: everything but the Forwards Solve event
        try:
            if 'BeginExecution' not in str(n.get_script_struct().get_name()):
                ctrl.remove_node(n, False, False)
        except Exception:
            ctrl.remove_node(n, False, False)
    build_graph(g, plan)
    try:
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    except Exception:
        try:
            bp.recompile_vm()
        except Exception as e:
            warn.append('%s: compile: %s' % (name, str(e)[:100]))
    eal.save_asset(path)
    rep['unit_misses'][name] = g.misses[:40]
    rep['rigs'][name] = {'asset': path, 'bones': len(skel), 'missing_bones': missing, 'controls': len(plan['controls']),
                         'steps': len(plan['steps']), 'nodes': g.made, 'pin_problems': len(g.misses), 'notes': plan['notes'],
                         'frame': {k: [round(c, 3) for c in v] for k, v in fr.items()}}
    return bp, body


def instance_component(actor, cls, name, attach_to=None):
    """A component on this one actor in the level, found by name or added."""
    got = comp_named(actor, cls, name)
    if got is not None:
        return got
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_instance(actor)
    parent = handles[0]
    if attach_to is not None:
        for hd in handles:
            d = sds.k2_find_subobject_data_from_handle(hd)
            obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(d)
            if obj == attach_to:
                parent = hd
                break
    params = unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=None)
    hd, fail = sds.add_new_subobject(params)
    if str(fail):
        warn.append('%s: adding %s: %s' % (actor.get_actor_label(), name, fail))
    sds.rename_subobject(hd, unreal.Text(name))
    return comp_named(actor, cls, name) or unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sds.k2_find_subobject_data_from_handle(hd))


def remove_component(actor, cls, name):
    c = comp_named(actor, cls, name)
    if c is None:
        return False
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_instance(actor)
    for hd in handles:
        d = sds.k2_find_subobject_data_from_handle(hd)
        if unreal.SubobjectDataBlueprintFunctionLibrary.get_object(d) == c:
            sds.delete_subobject(handles[0], hd, None)
            return True
    return False


def driver_class():
    if not eal.does_asset_exist(DRIVER_BP):
        f = unreal.BlueprintFactory()
        f.set_editor_property('parent_class', unreal.ActorComponent)
        folder, asset = DRIVER_BP.rsplit('/', 1)
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(asset, folder, unreal.Blueprint, f)
        eal.save_asset(DRIVER_BP)
        rep['how']['driver'] = 'made (empty: run run_body.ps1 to write its graph)'
    return unreal.load_asset(DRIVER_BP).generated_class()


def give_rig(comp, rig_bp):
    cls = rig_bp.generated_class()
    for how, call in (('set_control_rig_class', lambda: comp.set_control_rig_class(cls)),
                      ('control_rig_class', lambda: comp.set_editor_property('control_rig_class', cls)),
                      ('set_control_rig_asset_reference', lambda: comp.set_control_rig_asset_reference(cls)),
                      ('control_rig_asset_reference', lambda: comp.set_editor_property('control_rig_asset_reference', cls))):
        try:
            call()
            return how
        except Exception:
            pass
    warn.append('the BodyRig component would not take its rig class: set it by hand in the Details panel')
    return None


def hook(name, fig, rig_bp, body):
    # The attach below does not survive into play (the component comes up unattached at the world's origin): the
    # real attach is made at play, in the driver's BeginPlay (bpc_suspect_body.dsl). This one only keeps the editor tidy.
    rig = instance_component(fig, unreal.ControlRigComponent, 'BodyRig', attach_to=body)
    try:
        rig.attach_to_component(body, unreal.Name(''), unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET,
                                unreal.AttachmentRule.KEEP_RELATIVE, False)
    except Exception as e:
        warn.append('%s: BodyRig not attached to the Body (%s): the rig\'s space must be the Body\'s' % (name, str(e)[:80]))
    how = give_rig(rig, rig_bp)
    for prop, value in (('update_rig_on_tick', True), ('reset_transform_before_tick', True), ('update_in_editor', False)):
        try:
            rig.set_editor_property(prop, value)
        except Exception as e:
            warn.append('%s: BodyRig.%s: %s' % (name, prop, str(e)[:60]))
    drv = instance_component(fig, driver_class(), 'BodyDriver')
    rep['hooked'][name] = {'rig_component': rig is not None, 'rig_class_by': how, 'driver_component': drv is not None}


def unhook(name, fig):
    gone = [remove_component(fig, unreal.ControlRigComponent, 'BodyRig'), remove_component(fig, driver_class(), 'BodyDriver')]
    rep['hooked'][name] = {'removed': gone}


try:
    open_level()
    for name in ('Lucia', 'Nico', 'Enzo'):
        if ONLY and name != ONLY:
            continue
        fig = figure(name)
        if fig is None:
            warn.append('MH_%s is not in the level: run place_characters.py first. Nothing done for %s' % (name, name))
            continue
        try:
            if PLACES[name]['seated'] and SEAT_THEM:
                seat(name)
            if UNDO:
                unhook(name, fig)
                continue
            rig_bp, body = build_rig(name, fig)
            hook(name, fig, rig_bp, body)
        except Exception as e:
            warn.append('%s: stopped: %s' % (name, str(e)[:200]))
    les.save_current_level()
finally:
    for k in ('UNDO', 'ONLY', 'SEAT_THEM'):
        globals().pop(k, None)

json.dumps(rep)
