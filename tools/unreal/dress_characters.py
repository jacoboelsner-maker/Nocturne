# Pins the small made pieces on the people in the level: Lucia's pearl earrings, Nico's gold stopper
# cufflinks, Enzo's onyx cufflinks. Prepend villa_kit.py and character_values.py.
#
# Each piece is one to three basic shapes, a centimetre or so across, attached to a bone of the person's
# Face or Body mesh so it moves with them. A person who is not in the level yet is skipped and reported.
# The offsets in character_values.py are placeholders: after the first run, nudge each piece into place by
# hand, read its relative location from the Details panel and write it back into JEWELLERY.
# Rerunning replaces only the outliner folder Characters/Jewellery.
FOLDER = 'Characters/Jewellery'

open_level()
for a in list(eas.get_all_level_actors()):
    if str(a.get_folder_path()).startswith(FOLDER):
        eas.destroy_actor(a)
for name, (tint, rough, metal) in MATERIALS.items():
    ensure_mat(name, tint, rough, metal)

pinned, skipped = [], []


def person(name):
    for a in eas.get_all_level_actors():
        if a.get_actor_label() in ACTOR_LABELS[name]:
            return a
        try:
            if any(str(t) == name for t in a.tags):
                return a
        except Exception:
            pass
    return None


def mesh_of(actor, which):
    # The MetaHuman Blueprint names its skeletal meshes Face and Body.
    for c in actor.get_components_by_class(unreal.SkeletalMeshComponent):
        if str(c.get_name()) == which:
            return c
    return None


def pin(name, piece, which, recipe, material, bones, offset):
    actor = person(name)
    if actor is None:
        skipped.append('%s %s: %s is not in the level' % (name, piece, name))
        return
    comp = mesh_of(actor, which)
    if comp is None:
        skipped.append('%s %s: no %s mesh on %s' % (name, piece, which, actor.get_actor_label()))
        return
    bone = next((b for b in bones if comp.does_socket_exist(unreal.Name(b))), None)
    if bone is None:
        skipped.append('%s %s: none of the bones %s on the %s mesh' % (name, piece, bones, which))
        return
    if bone != bones[0]:
        warn.append('%s %s: pinned to %s, not %s; the offset will need more correction' % (name, piece, bone, bones[0]))
    keep, snap = unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.SNAP_TO_TARGET
    for i, (shape, (sx, sy, sz), up) in enumerate(recipe):
        a = eas.spawn_actor_from_object(SPH if shape == 'sphere' else CYL, unreal.Vector(0, 0, 0))
        a.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
        _finish(a, '%s_%s_%d' % (name, piece, i), FOLDER, material, False, False)
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a.attach_to_component(comp, unreal.Name(bone), snap, snap, keep, False)
        a.set_actor_relative_location(unreal.Vector(offset[0], offset[1], offset[2] + up), False, False)
    pinned.append({'person': name, 'piece': piece, 'bone': bone, 'shapes': len(recipe)})


for row in JEWELLERY:
    pin(*row)
if SAVE:
    les.save_current_level()
report('characters', pinned=pinned, skipped=skipped)
