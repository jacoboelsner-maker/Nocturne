# M5: every screen, once, for the eye. Opens each screen in play and saves a picture of it.
# Checks only that each screen opens; the look is judged from the pictures against docs/ui frames.
import unreal, json, asyncio, os, base64
SHOT_DIR = globals().get('SHOT_DIR', '')
OUT_FILE = globals().get('OUT_FILE', '')
res = {'checks': [], 'pass': True}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
try:
    les.editor_request_begin_play()
    world = None
    for _ in range(100):
        await asyncio.sleep(0.1)
        world = ues.get_game_world()
        if world and unreal.GameplayStatics.get_player_pawn(world, 0):
            break
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    async def shot(name):
        os.makedirs(SHOT_DIR, exist_ok=True)
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
    def screens(name):
        return [w for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/' + name).generated_class(), True) if w.is_in_viewport()]
    await asyncio.sleep(1.5)
    t = screens('WBP_Title')
    check('The title screen is first', len(t) == 1)
    await shot('ui-title')
    t[0].get_editor_property('BtnAI').on_clicked.broadcast()
    await asyncio.sleep(0.8)
    k = screens('WBP_KeySetup')
    check('The title opens the AI key screen', len(k) == 1)
    await shot('ui-key')
    k[0].get_editor_property('BtnClose').on_clicked.broadcast()
    await asyncio.sleep(0.4)
    t[0].get_editor_property('BtnBegin').on_clicked.broadcast()
    await asyncio.sleep(0.6)
    for w in screens('WBP_KeySetup'):
        w.get_editor_property('BtnClose').on_clicked.broadcast()
    check('Begin puts the title away', len(screens('WBP_Title')) == 0)
    lucia = [a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class()) if str(a.get_editor_property('SuspectId')) == 'lucia'][0]
    lucia.call_method('BeginInterview', (unreal.GameplayStatics.get_player_controller(world, 0),))
    await asyncio.sleep(1.5)
    iv = screens('WBP_Interview')
    check('The interview opens', len(iv) == 1)
    if iv:
        lucia.call_method('Ask', ('Where were you when the lights went out?', ''))
        await asyncio.sleep(3.0)
        await shot('ui-interview')
    for who in ('nico', 'enzo'):                       # each suspect's place, for the eye (D26)
        lucia.call_method('EndInterview'); await asyncio.sleep(0.8)
        other = [a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class()) if str(a.get_editor_property('SuspectId')) == who][0]
        other.call_method('BeginInterview', (unreal.GameplayStatics.get_player_controller(world, 0),)); await asyncio.sleep(1.5)
        other.call_method('Ask', ('Where were you when the lights went out?', '')); await asyncio.sleep(3.0)
        await shot('ui-interview-' + who)
        other.call_method('EndInterview'); await asyncio.sleep(0.8)
    lucia.call_method('BeginInterview', (unreal.GameplayStatics.get_player_controller(world, 0),)); await asyncio.sleep(1.2)
    nb = pawn.get_editor_property('Notebook')
    pawn.call_method('OpenNotebook')
    await asyncio.sleep(0.8)
    await shot('ui-notebook-interview')
    pawn.call_method('OpenNotebook')
    lucia.call_method('EndInterview')
    await asyncio.sleep(0.8)
    pawn.call_method('OpenNotebook')
    await asyncio.sleep(0.8)
    await shot('ui-notebook')
    pawn.call_method('OpenNotebook')
    await asyncio.sleep(0.3)
    pawn.call_method('OpenPause')
    await asyncio.sleep(0.2)
    p = screens('WBP_Pause')
    check('The pause menu opens', len(p) == 1)
    await shot('ui-pause')
    if p:
        p[0].get_editor_property('BtnResume').on_clicked.broadcast()
        await asyncio.sleep(0.2)
        check('Resume puts it away and play goes on', len(screens('WBP_Pause')) == 0 and not unreal.GameplayStatics.is_game_paused(world))
except Exception as e:
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)