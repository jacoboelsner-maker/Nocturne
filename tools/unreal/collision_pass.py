# The collision pass: makes every decorative piece in the open level walk-through again, and keeps it so.
# Why: a piece whose collision was only switched off (set_collision_enabled) and not given the NoCollision
# profile comes back solid when the level is reloaded. That left 1,100 trims, bars and ornaments solid, and
# the bar across each terrace arch at 177 cm stopped the player (192 cm) from leaving the parlor.
# INTENT is tests/collision_intent.json: label -> 'off', 'on' or 'query', as each room script means it
# (made by running the room scripts against a pretend editor). Set INTENT (a dict) first, then run through
# the editor's Python. Pieces not named there are left as they are and counted. Safe to run again.
import json
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {'made_walk_through': 0, 'already': 0, 'kept_solid': 0, 'not_named': {}}
for a in eas.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    want = INTENT.get(a.get_actor_label())
    c = a.static_mesh_component
    if want == 'off':
        if str(c.get_collision_profile_name()) == 'NoCollision':
            res['already'] += 1
        else:
            c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            res['made_walk_through'] += 1
    elif want:
        res['kept_solid'] += 1
    else:
        f = str(a.get_folder_path()).split('/')[0]
        res['not_named'][f] = res['not_named'].get(f, 0) + 1
unreal.EditorLevelLibrary.save_current_level()
json.dumps(res)
