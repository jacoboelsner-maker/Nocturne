# NOT WORKING (three failures, see docs/PROGRESS.md 2026-12-19): the editor's key automation does not
# reliably reach the game viewport and the last run hung. Kept for a later attempt. Do not run in CI.
# M2 PIE keyboard test: drives the game with real key events through Slate, as a player would.
# E to interact, typing a question and pressing Enter, Escape to leave. Set SHOT_DIR before running.
import json, time, base64, os

res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False

WE = 'WidgetExecutor.WidgetExecutorSubsystem.'
WF = 'WidgetFinder.WidgetFinderSubsystem.'

async def shot(world, name):
    if not SHOT_DIR:
        return
    os.makedirs(SHOT_DIR, exist_ok=True)
    r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
    img = r['image']; data = img.get('data') if isinstance(img, dict) else img
    open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
if les.is_in_play_in_editor():
    les.editor_request_end_play()
    await asyncio.sleep(1.0)
les.editor_request_begin_play()
world = None
for _ in range(600):
    await asyncio.sleep(0.05)
    world = ues.get_game_world()
    if world and unreal.GameplayStatics.get_player_pawn(world, 0):
        break
for _ in range(30):
    await asyncio.sleep(0.05)
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
pc = unreal.GameplayStatics.get_player_controller(world, 0)
await shot(world, 'pie_start')

suspect = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class())[0]
sloc = suspect.get_actor_location(); fwd = suspect.get_actor_forward_vector()
stand = sloc + fwd * 150.0 + unreal.Vector(0, 0, 92)
pawn.set_actor_location(stand, False, True)
pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(stand + unreal.Vector(0, 0, 60), sloc + unreal.Vector(0, 0, 150)))
await asyncio.sleep(0.3)
await shot(world, 'pie_approach')

await call_tool(WF + 'StartService')
# Focus the game viewport and press E, as the player does
vp = await call_tool(WF + 'Query', request={'query': 'and(type(SViewport), visible(true))', 'limit': 5})
vref = vp['results'][-1]['ref'] if vp['results'] else None
t0 = time.time()
r = await call_tool(WE + 'PressKey', request={'key': 'E', 'ref': vref} if vref else {'key': 'E'})
entered = None
for _ in range(200):
    await asyncio.sleep(0)
    if suspect.get_editor_property('bInInterview'):
        entered = time.time() - t0
        break
check('E key starts the interview', entered is not None, '%s | %s | %s | vp=%s' % (entered, r.get('result'), r.get('errorMessage'), [ (m.get('ref'), m.get('path','')[-80:]) for m in vp['results']]))
await asyncio.sleep(0.5)
await shot(world, 'pie_interview')

# Type a question and press Enter
q = await call_tool(WF + 'WaitForQuery', request={'query': 'and(type(SEditableText), visible(true))', 'comparison': 'GreaterOrEqual', 'threshold': 1, 'timeoutSeconds': 3})
matches = q.get('results', [])
widget = suspect.get_editor_property('ActiveWidget')
line_w = widget.get_editor_property('SuspectLine') if widget else None
before = str(line_w.get_text()) if line_w else ''
if matches and widget:
    tr = await call_tool(WE + 'Type', request={'ref': matches[0]['ref'], 'text': 'Where were you at a quarter to eleven?', 'bSubmit': True})
    await asyncio.sleep(0.3)
    after = str(line_w.get_text())
    check('Typing a question and pressing Enter shows the reply', after != before and 'quarter to eleven' in after, after[:90])
    check('The text box is cleared for the next question', str(widget.get_editor_property('PlayerInput').get_text()) == '')
else:
    check('Interview text box found on screen', False, q)
await shot(world, 'pie_reply')

# Escape leaves (only sent while the interview has focus: in PIE an unhandled Escape stops play)
if not suspect.get_editor_property('bInInterview'):
    les.editor_request_end_play()
    raise SystemExit(json.dumps(res, indent=1))
er = await call_tool(WE + 'PressKey', request={'key': 'Escape'})
await asyncio.sleep(0.6)
check('Escape leaves the interview', not suspect.get_editor_property('bInInterview') and pc.get_view_target() == pawn, er.get('result'))
await call_tool(WF + 'StopService')
les.editor_request_end_play()
json.dumps(res, indent=1)
