# M5 (D26): where each suspect is questioned. Standing for now: seated idles and MetaHumans do not exist
# yet, so Lucia stands at the south end of the sofa and Enzo beside his chair at the card table.
# Moves the three placed suspects; safe to run again. Positions are tuned by screenshot (tests/m5_screens.py).
import json
PLACES = globals().get('PLACES', {'Suspect_Lucia': ((330, 118), 0), 'Suspect_Enzo': ((-212, -188), 110), 'Suspect_Nico': ((-420, 330), -90)})
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = {}
for a in eas.get_all_level_actors():
    n = a.get_actor_label()
    if n in PLACES:
        (x, y), yaw = PLACES[n]
        z = a.get_actor_location().z
        a.set_actor_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
        out[n] = [x, y, round(z), yaw]
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
json.dumps(out)