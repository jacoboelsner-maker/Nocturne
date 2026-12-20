# M5 accusation test. Needs the suspect brain running (any provider; the rule checks decide here).
# Opens the notebook, opens the accusation screen, and walks: no name, no reasons, a thin case
# against Enzo (Not enough, one retry), then the wrong person (their ending, case closed).
# Set SHOT_DIR and OUT_FILE (paths or None) before running.
import json, time, base64, os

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
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    await asyncio.sleep(2.0)
    for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_KeySetup').generated_class(), True):
        w.get_editor_property('BtnClose').on_clicked.broadcast()
    await asyncio.sleep(0.3)

    async def shot(name):
        if not SHOT_DIR:
            return
        os.makedirs(SHOT_DIR, exist_ok=True)
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))

    nb = pawn.get_editor_property('Notebook')
    nb.call_method('Toggle')
    await asyncio.sleep(0.8)
    check('Accuse is offered in the notebook', nb.get_editor_property('BtnAccuse').get_is_enabled())
    nb.get_editor_property('BtnAccuse').on_clicked.broadcast()
    await asyncio.sleep(0.5)
    found = unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_Accuse').generated_class(), True)
    check('The accusation screen opens', len(found) == 1 and found[0].is_in_viewport(), len(found))
    acc = found[0]
    g = acc.get_editor_property
    def verdict():
        return str(g('VerdictTitle').get_text()), str(g('VerdictText').get_text())
    async def submit(reason=None):
        if reason is not None:
            g('Reason').set_text(unreal.Text(reason))
        g('BtnSubmit').on_clicked.broadcast()
        for _ in range(100):
            await asyncio.sleep(0.05)
            if verdict()[1] not in ('', '...'):
                break
        await asyncio.sleep(0.2)
        return verdict()

    t, x = await submit('He did it.')
    check('With no one named, nothing is sent', 'Name one' in x, x)
    g('BtnEnzo').on_clicked.broadcast()
    await asyncio.sleep(0.1)
    check('Naming someone is shown', 'Enzo Rinaldi' in str(g('Chosen').get_text()), str(g('Chosen').get_text()))
    t, x = await submit('')
    check('A name with no reasons is refused and not counted', x.startswith('Not yet') and t == '', x)
    t, x = await submit('Enzo strangled Arturo with the red scarf during the blackout because he wanted the company.')
    check('A thin case against Enzo is Not enough', t == 'Not enough', '%s / %s' % (t, x[:80]))
    check('One more try is offered', 'once more' in str(g('Sub').get_text()) and g('BtnSubmit').get_is_enabled(), str(g('Sub').get_text()))
    await shot('m5-accuse-not-enough')
    g('BtnLucia').on_clicked.broadcast()
    t, x = await submit('Lucia strangled him with the scarf at a quarter to eleven for the two million lire.')
    check('Accusing the wrong person gives their ending', t == 'The wrong person' and 'Lucia' in x, '%s / %s' % (t, x[:80]))
    check('The case is then closed', 'closed' in str(g('Sub').get_text()) and not g('BtnSubmit').get_is_enabled(), str(g('Sub').get_text()))
    await shot('m5-accuse-wrong-person')
    g('BtnBack').on_clicked.broadcast()
    await asyncio.sleep(0.3)
    check('The screen can be put away', not acc.is_in_viewport())
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)