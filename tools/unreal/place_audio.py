# Ambient sound beds for the terrace (free Fab MetaSounds by Timofei Shukshin): procedural sea and wind.
# Idempotent: rebuilds its own two emitters only (import_audio.py keeps its emitters in Audio/Sourced).
# Levels are a first guess; nobody has listened yet.
import json
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if str(a.get_folder_path()) == 'Audio' and a.get_actor_label() in ('Amb_Sea', 'Amb_Wind'):
        eas.destroy_actor(a)
out = []
for label, path, loc, vol in (('Amb_Sea', '/Game/Procedural_Sea_Waves/Metasounds/MS_Seaside', (0, 1100, -300), 0.35),
                              ('Amb_Wind', '/Game/Procedurally_Generated_Wind/MS_Procedurally_Generated_Wind', (900, 700, 250), 0.15)):
    snd = unreal.load_asset(path)
    if not snd:
        out.append('missing ' + label); continue
    a = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(*loc))
    a.set_actor_label(label); a.set_folder_path('Audio')
    c = a.audio_component
    c.set_sound(snd); c.set_editor_property('volume_multiplier', vol); c.set_editor_property('auto_activate', True)
    out.append('ok ' + label)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
json.dumps(out)