# Read-only. What does this editor offer for the suspects' voice and face?
# Run it through the editor's Python (unreal-mcp), then paste the JSON into docs/PROGRESS.md.
# It changes nothing. docs/VOICE_PIPELINE.md section 7 says what each answer decides.
import json

out = {'engine': unreal.SystemLibrary.get_engine_version(), 'project': unreal.SystemLibrary.get_project_directory()}

# 1. Engine plugins the Blueprint side needs: HTTP and JSON nodes, a media player for .wav files.
wanted = ['HttpBlueprint', 'JsonBlueprintUtilities', 'WmfMedia', 'MediaFrameworkUtilities',
          'MetaHumanLiveLink', 'MetaHumanAnimator', 'LiveLink', 'RuntimeAudioImporter', 'RuntimeMetaHumanLipSync']
plugins = {}
try:
    pm = unreal.PluginBlueprintLibrary
    known = {str(n): True for n in pm.get_enabled_plugin_names()}
    for name in wanted:
        plugins[name] = {'enabled': name in known, 'installed': bool(pm.get_plugin_descriptor_file_path(name))}
except Exception as e:
    plugins['error'] = repr(e)
out['plugins'] = plugins

# 2. Classes Python can see. A missing class means its plugin is off or the name changed in 5.9.
names = dir(unreal)
out['classes'] = {n: (n in names) for n in ['MediaPlayer', 'MediaSoundComponent', 'FileMediaSource',
                                            'HttpBlueprintFunctionLibrary', 'JsonBlueprintFunctionLibrary',
                                            'LiveLinkBlueprintLibrary']}
# Epic's own audio-to-face, realtime: anything new here since 5.7 is worth a look (section 7).
out['metahuman_realtime'] = sorted(n for n in names if 'MetaHuman' in n and any(k in n for k in ('LiveLink', 'Audio', 'Realtime', 'Speech')))[:80]

# 3. The MetaHumans in the project: face animation blueprints, and the pose asset that maps ARKit curve names.
reg = unreal.AssetRegistryHelpers.get_asset_registry()
found = {'face_anim_blueprints': [], 'arkit_pose_assets': [], 'face_skeletons': []}
for a in reg.get_assets_by_path('/Game/MetaHumans', recursive=True):
    name, cls = str(a.asset_name), str(a.asset_class_path.asset_name)
    path = str(a.package_name)
    low = name.lower()
    if cls == 'AnimBlueprint' and 'face' in low:
        found['face_anim_blueprints'].append(path)
    if cls == 'PoseAsset' and ('arkit' in low or 'mapping' in low):
        found['arkit_pose_assets'].append(path)
    if cls == 'Skeleton' and 'face' in low:
        found['face_skeletons'].append(path)
out['metahumans'] = found

# 4. Do the face skeleton's curves carry the names this pipeline sends?
sent = ['jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker', 'mouthStretchLeft', 'mouthRollLower', 'mouthUpperUpLeft',
        'mouthLowerDownLeft', 'mouthPressLeft', 'tongueOut', 'browInnerUp', 'browDownLeft', 'browOuterUpLeft',
        'eyeBlinkLeft', 'eyeWideLeft', 'eyeSquintLeft', 'cheekSquintLeft', 'noseSneerLeft', 'mouthSmileLeft',
        'mouthFrownLeft', 'mouthDimpleLeft', 'CTRL_expressions_jawOpen', 'CTRL_expressions_eyeBlinkL']
curves = {}
for path in found['face_skeletons'][:2]:
    try:
        sk = unreal.load_asset(path)
        if not hasattr(unreal.AnimationLibrary, 'get_skeleton_curve_names'):
            # No way to list curves from Python here: this is "not known", not "missing". Check by eye
            # in the face skeleton's Curves panel (docs/VOICE_PIPELINE.md section 6).
            curves[path] = {'count': None, 'has': 'unknown: this editor has no curve list for Python'}
            continue
        have = set(str(n) for n in unreal.AnimationLibrary.get_skeleton_curve_names(sk))
        curves[path] = {'count': len(have), 'has': {n: (n in have) for n in sent}}
    except Exception as e:
        curves[path] = repr(e)
out['curves'] = curves

json.dumps(out, indent=1)
