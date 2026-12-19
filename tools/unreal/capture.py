# Offscreen capture of the editor world to a PNG. Set SHOTS before running (list of dicts:
# name, loc (x,y,z), rot (pitch,yaw,roll), fov, w, h). OUT_DIR is where PNGs go.
import base64, os

async def _shot(world, s):
    cam = {'location': {'x': s['loc'][0], 'y': s['loc'][1], 'z': s['loc'][2]},
           'rotation': {'pitch': s['rot'][0], 'yaw': s['rot'][1], 'roll': s['rot'][2]},
           'projectionMode': 'Perspective', 'fOV': s.get('fov', 80.0)}
    opts = {'width': s.get('w', 1600), 'height': s.get('h', 900), 'screenPercentage': 1.0, 'visualizationSubMode': ''}
    r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.Capture', world=world, camera=cam, mode=s.get('mode', 'Lit'), options=opts)
    img = r['image']
    data = img.get('data') if isinstance(img, dict) else img
    if isinstance(data, str):
        raw = base64.b64decode(data)
    else:
        raw = bytes(data)
    path = os.path.join(OUT_DIR, s['name'] + '.png')
    with open(path, 'wb') as f:
        f.write(raw)
    return '%s %dx%d %s' % (path, r['width'], r['height'], r.get('warnings', []))

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
os.makedirs(OUT_DIR, exist_ok=True)
results = []
for s in SHOTS:
    results.append(await _shot(world, s))
'\n'.join(results)
