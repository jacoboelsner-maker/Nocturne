# Footsteps (docs/NIGHT_SOUNDS.md step 5): marks every floor with what it sounds like underfoot, as an actor tag
# BP_Detective's StepWatch reads (bp_detective_steps.dsl). No tag means cement tile, the house's own floor.
# Run in the Nocturne editor with Lvl_Parlor open. Rerunnable: it clears its own tags first.
import unreal

TAGS = ('FS_Rug', 'FS_Stone', 'FS_Shell')
SHELL_LABELS = ('LemonWalk_Floor',)                 # ROOMS.md: the walk is shell, the steps are stone


def sound_of(label, mats):
    m = ' '.join(mats)
    if label in SHELL_LABELS or 'Shell' in m:
        return 'FS_Shell'
    if 'Rug' in m or label.startswith('Rug'):
        return 'FS_Rug'
    if 'Paving' in m or 'Limestone' in m or 'Soil' in m:
        return 'FS_Stone'
    return ''


def run():
    out = {}
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c = a.static_mesh_component
        mats = [m.get_name() for m in c.get_materials() if m]
        want = sound_of(a.get_actor_label(), mats)
        tags = [t for t in a.tags if str(t) not in TAGS]
        if want:
            tags.append(unreal.Name(want))
        if [str(t) for t in tags] != [str(t) for t in a.tags]:
            a.modify()
            a.set_editor_property('tags', tags)
        if want:
            out[want] = out.get(want, 0) + 1
    return out


_result = run()
print(_result)
_result
