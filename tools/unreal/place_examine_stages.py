# Turns each clue so its examine view looks through clear air.
# Inspection System Pro examines an object 43 cm above its actor, with the camera 70 cm back along the
# actor's own forward axis; the camera follows the ACTOR's rotation (moving the stage components on an
# instance does not move the view: tried 2026-12-20). So a clue lying on its side must not be laid down by
# rolling the actor: the actor stays upright and only its in-level mesh is turned. This script keeps every
# in-level mesh where it is, stands the actor upright, and picks the yaw whose camera place and sight line
# are free of furniture, with the most open room behind the object. Safe to rerun. DRY = True only reports.
import json, math

DRY = globals().get('DRY', False)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
SL, ML = unreal.SystemLibrary, unreal.MathLibrary
TQ, NONE = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, unreal.DrawDebugTrace.NONE
UP, CAM_BACK = 43.0, 70.0
DEFAULTS = {'ItemRoot': (0.0, 0.0, UP), 'Lighting': (0.0, 0.0, UP), 'CineCamera': (-CAM_BACK, 0.0, UP)}
# Directions chosen by eye where the traces cannot see what is in the way (the study's door leaves have no collision).
FORCE = {'Evidence_C11_Shell': 90}
report = {}

def blocked(a, b, r, ignore):
    h = SL.sphere_trace_single(world, a, b, r, TQ, True, ignore, NONE, True)
    return h is not None and h.to_tuple()[0]

def at(p, dz):
    return unreal.Vector(p.x, p.y, p.z + dz)

for a in eas.get_all_level_actors():
    if 'Evidence' not in [str(t) for t in a.tags]:
        continue
    comps = {c.get_name(): c for c in a.get_components_by_class(unreal.SceneComponent)}
    if not all(k in comps for k in ('ItemRoot', 'Lighting', 'CineCamera', 'LevelStaticMesh')):
        continue
    lab = a.get_actor_label()
    base = a.get_actor_location()
    item = at(base, UP)
    now = a.get_actor_rotation()
    upright = abs(now.roll) < 0.5 and abs(now.pitch) < 0.5
    order = ([round(now.yaw)] if upright else []) + [0, 180, 90, -90, 45, 135, -45, -135]
    best = None
    for yaw in order:
        d = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0)
        cam = unreal.Vector(item.x - d.x * CAM_BACK, item.y - d.y * CAM_BACK, item.z)
        if blocked(cam, item, 8.0, [a]) or blocked(at(cam, -1), at(cam, 1), 12.0, [a]):
            continue
        room = sum(1 for r in (20.0, 30.0, 45.0) if not blocked(at(cam, -1), at(cam, 1), r, [a]))   # open air round the camera
        far = unreal.Vector(item.x + d.x * 200.0, item.y + d.y * 200.0, item.z)
        h = SL.line_trace_single(world, item, far, TQ, True, [a], NONE, True)
        behind = h.to_tuple()[3] if (h is not None and h.to_tuple()[0]) else 200.0     # a wall right behind the object reads as a black card
        score = room * 100.0 + behind
        if best is None or score > best[0]:
            best = (score, yaw)
    if best is None:
        report[lab] = 'no clear direction found, left as it was'
        continue
    yaw = FORCE.get(lab, best[1])
    report[lab] = {'yaw': yaw, 'was': [round(now.roll), round(now.pitch), round(now.yaw)]}
    if DRY:
        continue
    mesh = comps['LevelStaticMesh']
    mesh_world = mesh.get_world_transform()
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw)), False)
    # Turning the actor reruns its construction script, which makes new components: fetch them again.
    comps = {c.get_name(): c for c in a.get_components_by_class(unreal.SceneComponent)}
    mesh = comps['LevelStaticMesh']
    rel = ML.make_relative_transform(mesh_world, a.get_actor_transform())
    mesh.set_editor_property('relative_location', rel.translation)
    mesh.set_editor_property('relative_rotation', rel.rotation.rotator())
    for name, (x, y, z) in DEFAULTS.items():
        comps[name].set_editor_property('relative_location', unreal.Vector(x, y, z))
        comps[name].set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
if not DRY:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
json.dumps(report)