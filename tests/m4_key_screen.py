# M4 key screen test. Needs the suspect brain running with no key saved (tools/start_brain.ps1).
# Checks that the key screen opens when play starts, refuses an empty box, reports a key that
# belongs to another service without sending it anywhere, and closes. No real key is used.
# Set SHOT_DIR and OUT_FILE (paths or None) before running.
import json, base64, os

res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
if not les.is_in_play_in_editor():
    les.editor_request_begin_play()
try:
    world = None
    for _ in range(600):
        await asyncio.sleep(0.05)
        world = ues.get_game_world()
        if world and unreal.GameplayStatics.get_player_pawn(world, 0):
            break
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    await asyncio.sleep(2.0)
    cls = unreal.load_asset('/Game/Nocturne/UI/WBP_KeySetup').generated_class()
    ws = unreal.WidgetLibrary.get_all_widgets_of_class(world, cls, True)
    check('With no key saved, the key screen opens when play starts', len(ws) == 1, len(ws))
    if ws:
        w = ws[0]
        status = w.get_editor_property('Status')
        box = w.get_editor_property('KeyBox')
        check('The key box hides what is typed', box.get_editor_property('is_password'))
        check('The mouse cursor is shown', pc.get_editor_property('show_mouse_cursor'))
        w.get_editor_property('BtnSave').on_clicked.broadcast()
        await asyncio.sleep(0.3)
        check('An empty box is refused', 'first' in str(status.get_text()), str(status.get_text()))
        box.set_text(unreal.Text('xai-not-a-real-key-for-testing'))
        w.get_editor_property('BtnSave').on_clicked.broadcast()
        for _ in range(100):
            await asyncio.sleep(0.1)
            if 'Testing' not in str(status.get_text()):
                break
        check('A key for another service is caught and explained', 'Wrong service' in str(status.get_text()), str(status.get_text())[:120])
        if SHOT_DIR:
            os.makedirs(SHOT_DIR, exist_ok=True)
            r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
            img = r['image']; data = img.get('data') if isinstance(img, dict) else img
            open(os.path.join(SHOT_DIR, 'm4-key-screen.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
        w.get_editor_property('BtnClose').on_clicked.broadcast()
        await asyncio.sleep(0.3)
        check('Close removes the screen and hides the cursor', not w.is_in_viewport() and not pc.get_editor_property('show_mouse_cursor'))
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)