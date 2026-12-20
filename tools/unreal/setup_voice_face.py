# Makes the assets the suspects' voice needs. NOT YET RUN IN THE EDITOR: written in the cloud from the
# engine's documented Python names, so expect to fix a name or two on the first run.
# Run tools/unreal/probe_voice_face.py first; this script needs 'MediaPlayer' and 'FileMediaSource' to be true there.
#
# What it makes, under /Game/Nocturne/Audio/Voice (idempotent, existing assets are kept):
#   MP_Voice_Lucia, MP_Voice_Nico, MP_Voice_Enzo     one media player each, so two suspects can never cut each other off
#   SA_SuspectVoice                                  attenuation: a close, dry voice (STYLE.md 7), audible across the parlor
# What it does not do (Blueprint work, docs/VOICE_PIPELINE.md section 6): add a MediaSoundComponent to BP_Suspect's
# head, the poll loop, and the two Modify Curve nodes in the face animation blueprint.
import json

FOLDER = '/Game/Nocturne/Audio/Voice'
tools = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
out = []


def make(name, cls, factory):
    path = FOLDER + '/' + name
    if eal.does_asset_exist(path):
        out.append('kept ' + name)
        return unreal.load_asset(path)
    asset = tools.create_asset(name, FOLDER, cls, factory)
    out.append(('made ' if asset else 'FAILED ') + name)
    return asset


for suspect in ('Lucia', 'Nico', 'Enzo'):
    mp = make('MP_Voice_' + suspect, unreal.MediaPlayer, unreal.MediaPlayerFactoryNew())
    if mp:
        mp.set_editor_property('play_on_open', True)        # a clip starts the moment its file is open
        mp.set_editor_property('loop', False)
        eal.save_loaded_asset(mp)

att = make('SA_SuspectVoice', unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
if att:
    s = att.get_editor_property('attenuation')
    s.set_editor_property('falloff_distance', 1200.0)       # heard across the parlor, gone on the terrace
    s.set_editor_property('attenuation_shape_extents', unreal.Vector(250.0, 0.0, 0.0))   # full level within 2.5 m: interview distance
    s.set_editor_property('spatialize', True)
    att.set_editor_property('attenuation', s)
    eal.save_loaded_asset(att)

json.dumps(out)
