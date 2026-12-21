# Pins the small made pieces on the people in the level: Lucia's pearl earrings, Nico's gold stopper
# cufflinks, Enzo's onyx cufflinks. Prepend villa_kit.py and character_values.py.
#
# Each piece is one to three basic shapes, a centimetre or so across, attached to a bone of the person's
# Face or Body mesh so it moves with them. A person who is not in the level yet is skipped and reported.
# The offsets in character_values.py are placeholders: after the first run, move and turn the first shape
# of each piece (label ending _0) into place by hand, read its relative location and rotation from the
# Details panel and write them back into JEWELLERY. This works only for people placed in the level: if the
# game spawns them at run time, the pieces belong inside their Blueprint instead.
# Rerunning replaces only the outliner folder Characters/Jewellery.
FOLDER = 'Characters/Jewellery'

open_level()
for a in list(eas.get_all_level_actors()):
    if str(a.get_folder_path()).startswith(FOLDER):
        eas.destroy_actor(a)
for name, (tint, rough, metal) in MATERIALS.items():
    ensure_mat(name, tint, rough, metal)

pinned, skipped = [], []


def mesh_of(actor, which):
    # MetaHuman Blueprints have, as far as is known, skeletal meshes named Face and Body. To confirm in 5.9.
    try:
        for c in actor.get_components_by_class(unreal.SkeletalMeshComponent):
            if str(c.get_name()) == which:
                return c
    except Exception:
        pass
    return None


def person(name):
    # Only an actor with a Face or Body mesh can be a person: the interview marks and cameras carry the
    # same name tags. A label match is preferred to a tag match.
    people = [a for a in eas.get_all_level_actors() if mesh_of(a, 'Face') or mesh_of(a, 'Body')]
    for a in people:
        if a.get_actor_label() in ACTOR_LABELS[name]:
            return a
    for a in people:
        try:
            if any(str(t) == name for t in a.tags):
                return a
        except Exception:
            pass
    return None


def pin(person_name, name, mesh, recipe, material, bones, offset, rot):
    actor = person(person_name)
    if actor is None:
        skipped.append('%s %s: %s is not in the level as an actor with a Face or Body mesh' % (person_name, name, person_name))
        return
    comp = mesh_of(actor, mesh)
    if comp is None:
        skipped.append('%s %s: no %s mesh on %s' % (person_name, name, mesh, actor.get_actor_label()))
        return
    bone = next((b for b in bones if comp.does_socket_exist(unreal.Name(b))), None)
    if bone is None:
        skipped.append('%s %s: none of the bones %s on the %s mesh' % (person_name, name, bones, mesh))
        return
    if bone != bones[0]:
        warn.append('%s %s: pinned to %s, not %s; the offset will need more correction' % (person_name, name, bone, bones[0]))
    keep, snap = unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.SNAP_TO_TARGET
    # The pin: an empty actor at full size on the bone. A shape pinned to the bone itself comes back at a
    # hundred times its size when the level is loaded again (seen on the PC, 2026-12-20: its own scale is
    # reset to 1, a metre-wide pearl on Lucia's ear); a shape that rides on another actor keeps its scale.
    # The pin is the one to nudge and turn by hand (label ending _Pin).
    root = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    _finish(root, '%s_%s_Pin' % (person_name, name), FOLDER, material, False, False)
    root.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    root.attach_to_component(comp, unreal.Name(bone), snap, snap, keep, False)
    root.set_actor_relative_location(unreal.Vector(offset[0], offset[1], offset[2]), False, False)
    root.set_actor_relative_rotation(unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]), False, False)
    for i, (shape, (sx, sy, sz), up) in enumerate(recipe):
        a = eas.spawn_actor_from_object(SPH if shape == 'sphere' else CYL, unreal.Vector(0, 0, 0))
        a.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
        _finish(a, '%s_%s_%d' % (person_name, name, i), FOLDER, material, False, False)
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a.attach_to_actor(root, unreal.Name(''), snap, snap, keep, False)
        a.set_actor_relative_location(unreal.Vector(0.0, 0.0, up), False, False)
    pinned.append({'person': person_name, 'piece': name, 'bone': bone, 'shapes': len(recipe)})


for row in JEWELLERY:
    pin(row['person'], row['name'], row['mesh'], row['recipe'], row['material'], row['bones'], row['offset'], row['rot'])
if SAVE:
    les.save_current_level()
report('characters', pinned=pinned, skipped=skipped)
