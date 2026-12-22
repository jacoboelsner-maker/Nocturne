# The lemon walk's climbers stood out from the wall by up to a metre and a half, twigs in mid-air with their shadows
# a long way behind them. Each is turned (upright, quarter turns) to its flattest side, squeezed along that axis to
# at most THICK cm deep, and set against the wall's face. Run in the editor on Lvl_Parlor; safe to run again.
import unreal
THICK = 12.0
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
acts = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
wo, we = acts['GardenWall_N'].get_actor_bounds(False)
face = wo.y + we.y
done = []
for lab, a in sorted(acts.items()):
    if not lab.startswith('WalkClimber_'):
        continue
    rot = a.get_actor_rotation(); best = None
    for add in (0.0, 90.0):
        a.set_actor_rotation(unreal.Rotator(roll=rot.roll, pitch=rot.pitch, yaw=rot.yaw + add), False)
        o, e = a.get_actor_bounds(False)
        if best is None or e.y < best[1] - 0.5:
            best = (add, e.y)
    yaw = rot.yaw + best[0]
    a.set_actor_rotation(unreal.Rotator(roll=rot.roll, pitch=rot.pitch, yaw=yaw), False)
    o, e = a.get_actor_bounds(False)
    for _ in range(3):                                      # squeeze whichever of the mesh's own axes thins it most
        if e.y <= THICK * 1.1:
            break
        s = a.get_actor_scale3d(); k = max(0.05, THICK / e.y); tries = []
        for v in (unreal.Vector(s.x * k, s.y, s.z), unreal.Vector(s.x, s.y * k, s.z), unreal.Vector(s.x, s.y, s.z * k)):
            a.set_actor_scale3d(v); tries.append((a.get_actor_bounds(False)[1].y, v))
        a.set_actor_scale3d(min(tries, key=lambda t: t[0])[1])
        o, e = a.get_actor_bounds(False)
    l = a.get_actor_location()
    a.set_actor_location(unreal.Vector(l.x, l.y + (face - 1.0) - (o.y - e.y), l.z), False, False)
    o, e = a.get_actor_bounds(False)
    done.append((lab, round(o.y - e.y - face, 1), round(e.y * 2, 1)))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str({'wall_face_y': face, 'climbers': len(done), 'deepest_cm': max(d[2] for d in done), 'off_wall_cm': sorted(set(d[1] for d in done))})
