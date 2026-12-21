# The light and the air of the night, editor step 1 of 2 (docs/NIGHT_LIGHT.md, D43). NOT yet run in the editor.
# Marks everything the hour changes so BP_NocturneGameMode.NightRow can find it by tag, and adds the few things
# the hour needs that the level does not have: two grade volumes and the emitters for sounds that happen now
# and then. It adds NO light and moves nothing: the level after this script looks and sounds as it did before,
# which is the night at 23:10. The values are data/night/atmosphere.json; nothing here decides an hour.
#
#   NIGHT_MOON                 the moon (made movable: its light now swings from the south-east to the south-west)
#   NIGHT_GLOW_<light label>   the candle lights
#   NIGHT_WAX_<n>, NIGHT_FLAME_<n>   each candle and its flame (bead and, if the Vefects pack is in, its _VFX twin)
#   NIGHT_GRADE_DEEP, NIGHT_GRADE_GREY   the two grade volumes, made here, weight 0
#   NIGHT_SEA                  the sea's surfaces
#   NIGHT_BED_SEA / _WIND / _MOTHS      looping sound the hour turns up or down
#   NIGHT_SPOT_<NAME>_<k>      one emitter per now-and-then sound, made here, silent until played
#   NIGHT_SHOW_LAMPARE         the fishing boats and their lamps
#
# Run through unreal-mcp execute_python AFTER dress_parlor.py, the room scripts, build_vista.py, place_audio.py and
# import_audio.py, and again after any of them is rerun (they rebuild their actors and so drop the tags).
# Idempotent: rebuilds only the outliner folders Lighting/Night and Audio/NightAir, and re-tags the rest.
import json, os
REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
SAVE = globals().get('SAVE', True)
with open(os.path.join(REPO, 'data', 'night', 'atmosphere.json'), encoding='utf-8') as _f:
    NIGHT = json.load(_f)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = {'tagged': [], 'made': [], 'problems': []}
AUDIO = '/Game/Nocturne/Audio/'
OWN = ('Lighting/Night', 'Audio/NightAir')


def named(section):
    return {k: v for k, v in section.items() if k != 'about'}


def tag(actor, name):
    tags = [t for t in actor.tags if str(t) != name] + [unreal.Name(name)]
    actor.set_editor_property('tags', tags)
    out['tagged'].append(actor.get_actor_label() + ': ' + name)


def setp(obj, what, **kw):
    for k, v in kw.items():
        try:
            obj.set_editor_property(k, v)
        except Exception as e:
            out['problems'].append('%s.%s: %s' % (what, k, str(e)[:80]))


def movable(component, what):
    try:
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
    except Exception as e:
        out['problems'].append('%s could not be made movable, so the hour cannot move it: %s' % (what, str(e)[:80]))


# Not the villa (another map is open, or the level is not dressed yet): make nothing and save nothing.
RIGHT_LEVEL = any(a.get_actor_label() == 'Moon' for a in eas.get_all_level_actors())
if not RIGHT_LEVEL:
    out['problems'].append('Moon not found: this is not the dressed villa (open Lvl_Parlor, run dress_parlor.py first). Nothing was made, tagged or saved')
for a in list(eas.get_all_level_actors()) if RIGHT_LEVEL else []:
    if str(a.get_folder_path()) in OWN:
        eas.destroy_actor(a)
by = {}
for a in eas.get_all_level_actors() if RIGHT_LEVEL else []:
    by.setdefault(a.get_actor_label(), []).append(a)
    stale = [t for t in a.tags if str(t).startswith('NIGHT_') and not str(t).startswith(('NIGHT_CRICKETS', 'NIGHT_BIRDS'))]
    if stale:           # tags from an earlier run of this script; the clock's two are place_clock.py's
        a.set_editor_property('tags', [t for t in a.tags if t not in stale])


def one(label, why):
    found = by.get(label, [])
    if not found and RIGHT_LEVEL:
        out['problems'].append('%s not found: %s' % (label, why))
    return found[0] if found else None


# ---------- the moon, the fog ----------
built = NIGHT['built']
moon = one('Moon', 'dress_parlor.py makes it; the moon will stand still all night')
if moon is not None:
    movable(moon.light_component, 'Moon')
    tag(moon, 'NIGHT_MOON')
    r = moon.get_actor_rotation()
    if abs(r.pitch - built['moon']['pitch']) > 0.5 or abs(r.yaw - built['moon']['yaw']) > 0.5:
        out['problems'].append('Moon stands at pitch %.1f yaw %.1f, the data opens the night at %s / %s: the first row will swing it. Change "built" and the first points of moon_pitch and moon_yaw in data/night/atmosphere.json'
                               % (r.pitch, r.yaw, built['moon']['pitch'], built['moon']['yaw']))
if RIGHT_LEVEL and not by.get('HeightFog'):
    out['problems'].append('HeightFog not found (dress_parlor.py makes it): the air will not thicken before dawn')
if RIGHT_LEVEL and not by.get('SkyLight'):
    out['problems'].append('SkyLight not found (dress_parlor.py makes it): the sky will keep its night colour')

if RIGHT_LEVEL:
    dome = by.get('SkyAtmosphere')
    if not dome:
        out['problems'].append('SkyAtmosphere not found (dress_parlor.py makes it): the sky itself will stay black before dawn')
    else:
        try:
            f = dome[0].get_component_by_class(unreal.SkyAtmosphereComponent).get_editor_property('sky_luminance_factor')
            if isinstance(getattr(f, 'r', None), (int, float)) and max(abs(f.r - built['dome'][0]), abs(f.g - built['dome'][1]), abs(f.b - built['dome'][2])) > 0.01:
                out['problems'].append('SkyAtmosphere sky luminance factor is %.2f %.2f %.2f in the level, the data opens the night at %s: the first row will reset it. Change "built" and scale dome_gain in data/night/atmosphere.json'
                                       % (f.r, f.g, f.b, built['dome']))
        except Exception as e:
            out['problems'].append('SkyAtmosphere: could not read its sky luminance factor (%s); the dome row sets it all the same' % str(e)[:60])

# ---------- the candles ----------
for label, light in named(NIGHT['candles']['lights']).items():
    a = one(label, 'dress_parlor.py or build_grounds.py makes it; that candle light will not dim')
    if a is None:
        continue
    tag(a, 'NIGHT_GLOW_' + label)
    have = getattr(a.light_component, 'intensity', None)
    if isinstance(have, (int, float)) and abs(have - light['cd']) > 0.05:
        out['problems'].append('%s is %.2f cd in the level, the data says %.2f: the first row will reset it. Change its "cd" in data/night/atmosphere.json'
                               % (label, have, light['cd']))
for i, c in enumerate(NIGHT['candles']['list'] if RIGHT_LEVEL else []):
    wax = one(c['wax'], 'the candle %s will not get shorter' % c['id']) if c['wax'] else None
    if wax is not None and abs(wax.get_actor_scale3d().z - c['scale_z']) > 0.01:
        # not the mesh the data was written for (the modelled tapers are missing and boxes stand in): left alone,
        # wax and flame both, because the first row would set a wrong height on it
        out['problems'].append('%s has height scale %.3f, the data expects %.3f: this candle is left as it is and will not burn down. Build the prop meshes (create_prop_meshes.py) and rerun dress_parlor.py, or change "scale_z" in data/night/atmosphere.json'
                               % (c['wax'], wax.get_actor_scale3d().z, c['scale_z']))
        continue
    if wax is not None:
        movable(wax.static_mesh_component, c['wax'])
        setp(wax.static_mesh_component, c['wax'], affect_distance_field_lighting=False)    # a thing that moves stays out of Lumen's scene (PERF_BUDGET.md section 2)
        tag(wax, 'NIGHT_WAX_%d' % i)
    for f in c['flames']:
        flames = by.get(f, []) + by.get(f + '_VFX', [])
        if not flames:
            out['problems'].append('%s not found: the flame of %s will not go down or out' % (f, c['id']))
        for fl in flames:
            comp = getattr(fl, 'static_mesh_component', None) if not fl.get_actor_label().endswith('_VFX') else None
            if comp is not None:
                movable(comp, fl.get_actor_label())
            tag(fl, 'NIGHT_FLAME_%d' % i)

# ---------- the two grades ----------
for tag_name, g in named(NIGHT['grades']).items() if RIGHT_LEVEL else []:
    v = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    v.set_actor_label(g['label']); v.set_folder_path('Lighting/Night')
    setp(v, g['label'], unbound=True, priority=g['priority'], blend_weight=0.0)
    s = v.settings
    for k, val in g.items():
        if k in ('label', 'what', 'priority'):
            continue
        setp(s, g['label'], **{'override_' + k: True, k: unreal.Vector4(*val) if isinstance(val, list) else val})
    setp(v, g['label'], settings=s)
    tag(v, tag_name)
    out['made'].append(g['label'])

# ---------- the sea, the fishing lamps ----------
for label in NIGHT['sea_labels']:
    for a in by.get(label, []):
        tag(a, 'NIGHT_SEA')
if RIGHT_LEVEL and not any(by.get(l) for l in NIGHT['sea_labels']):
    out['problems'].append('no sea found (%s): its colour will not change' % ', '.join(NIGHT['sea_labels']))
for tag_name, thing in named(NIGHT['shown']).items() if RIGHT_LEVEL else []:
    n = 0
    for label, actors in by.items():
        if label.startswith(thing['label_prefix']):
            for a in actors:
                tag(a, tag_name); n += 1
    if not n and not thing.get('optional'):
        out['problems'].append('nothing labelled %s* (%s makes them): %s has nothing to hide' % (thing['label_prefix'], thing.get('made_by', 'build_vista.py'), tag_name))
    elif not n:
        out.setdefault('notes', []).append('nothing labelled %s* yet (%s makes them)' % (thing['label_prefix'], thing.get('made_by', '?')))

# ---------- sound: the beds that are there, and an emitter for each now-and-then sound ----------
for tag_name, bed in named(NIGHT['beds']).items() if RIGHT_LEVEL else []:
    found = [a for label in bed['labels'] for a in by.get(label, []) if str(a.get_folder_path()).startswith('Audio')]
    for a in found:
        tag(a, tag_name)
    if not found:
        out['problems'].append('%s: none of %s is in the level yet (place_audio.py, import_audio.py with NOCTURNE_AUDIO_PLACE)' % (tag_name, ', '.join(bed['labels'])))
for name, s in named(NIGHT['spots']).items() if RIGHT_LEVEL else []:
    for k, sound in enumerate(s['sounds']):
        snd = unreal.load_asset(AUDIO + s['folder'] + '/' + sound)
        if not snd:
            out['problems'].append('%s is not imported or not cut yet (AUDIO_MAP.md): that sound stays silent' % sound)
            continue
        a = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(*s['at']))
        a.set_actor_label('Night_%s_%d' % (name, k + 1)); a.set_folder_path('Audio/NightAir')
        c = a.audio_component
        c.set_sound(snd)
        setp(c, sound, auto_activate=False)
        tag(a, 'NIGHT_SPOT_%s_%d' % (name.upper(), k + 1))
        out['made'].append(a.get_actor_label())

if SAVE and RIGHT_LEVEL:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
json.dumps(out, indent=1)
