# The clock of the night, editor step 1 of 2 (docs/CLOCK.md). NOT yet run in the editor.
# Marks what the hour changes, so BP_NocturneGameMode.ApplyNight and ClockSound can find it by tag:
#   NIGHT_CRICKETS   every cricket emitter: the bed made here, and import_audio.py's AMB_Cricket_Solo emitters
#   NIGHT_BIRDS      the dawn birds' bed, made here, silent until the last half hour
# Run through unreal-mcp execute_python AFTER import_audio.py (which rebuilds Audio/Sourced and so drops the tags
# on its own emitters: run this again after it). Idempotent: rebuilds only the outliner folder Audio/Night.
# The values are tools/suspect_brain/clock.py's; nothing here decides a time.
import json
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = {'made': [], 'tagged': [], 'problems': []}
ROOT = '/Game/Nocturne/Audio'

def tag(actor, name):
    tags = [t for t in actor.tags if str(t) != name] + [unreal.Name(name)]
    actor.set_editor_property('tags', tags)
    out['tagged'].append(actor.get_actor_label() + ': ' + name)

for a in list(eas.get_all_level_actors()):
    if str(a.get_folder_path()) == 'Audio/Night':
        eas.destroy_actor(a)

# The chime and the strike are played where dress_parlor.py stands the longcase clock (ClockSound has the place).
CLOCK_AT = (330.0, -383.0)
clock_actor = None
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if label == 'Longcase_Clock':
        clock_actor = a
    if label == 'AMB_Cricket_Solo' and str(a.get_folder_path()).startswith('Audio/Sourced'):
        tag(a, 'NIGHT_CRICKETS')
if clock_actor is None:
    out['problems'].append('Longcase_Clock not found (dress_parlor.py makes it): the chimes will come from an empty wall')
else:
    at = clock_actor.get_actor_location()
    if abs(at.x - CLOCK_AT[0]) > 50 or abs(at.y - CLOCK_AT[1]) > 50:
        out['problems'].append('Longcase_Clock stands at (%d, %d), not %s: move ring_at in bp_gamemode_clock.dsl' % (at.x, at.y, CLOCK_AT))

# The two beds are 2D loops heard everywhere outside (AUDIO_MAP.md section 3). They stand over the terrace table.
for label, name, volume, tag_name in (('Night_Crickets', 'AMB_Crickets_Bed', 1.0, 'NIGHT_CRICKETS'),
                                      ('Night_Birds', 'AMB_Dawn_Birds', None, 'NIGHT_BIRDS')):
    snd = unreal.load_asset(ROOT + '/Ambience/' + name)
    if not snd:
        out['problems'].append(name + ' is not imported yet (import_audio.py; AUDIO_MAP.md section 10 lists what is owed)')
        continue
    a = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(250, 670, 150))
    a.set_actor_label(label); a.set_folder_path('Audio/Night')
    c = a.audio_component
    # None: silent until the graph fades it in (ApplyNight). At its own full volume and simply not playing: the
    # graph's level may multiply the emitter's volume, and an emitter placed at next to nothing would stay there.
    c.set_sound(snd); c.set_editor_property('volume_multiplier', volume or 1.0); c.set_editor_property('auto_activate', volume is not None)
    tag(a, tag_name)
    out['made'].append(label)

for name in ('SFX_Clock_Chime_Quarter', 'SFX_Clock_Strike'):
    if not unreal.load_asset(ROOT + '/Spot/' + name):
        out['problems'].append(name + ' is not imported yet: the clock will be silent until it is (the captions still show)')
if not [a for a in eas.get_all_level_actors() if a.get_actor_label() == 'SkyLight']:
    out['problems'].append('SkyLight not found (dress_parlor.py makes it): the sky will not grey before dawn')

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
json.dumps(out, indent=1)
