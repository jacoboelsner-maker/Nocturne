import asyncio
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
    for _n in range(15):                      # the title screen comes first: wait for the AI line, then press Begin
        await asyncio.sleep(0.1)
    for _w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_Title').generated_class(), True):
        _w.get_editor_property('BtnBegin').on_clicked.broadcast()
    await asyncio.sleep(0.3)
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
    def screens(name):
        return [w for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/' + name).generated_class(), True) if w.is_in_viewport()]
    def txt(w, name):
        return str(w.get_editor_property(name).get_text())
    def seen(w, name):
        return w.get_editor_property(name).get_visibility() in (unreal.SlateVisibility.VISIBLE, unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE, unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    async def press(w, name, wait=0.15):
        w.get_editor_property(name).on_clicked.broadcast()
        await asyncio.sleep(wait)
    async def ending():
        for _ in range(100):
            await asyncio.sleep(0.05)
            e = screens('WBP_Ending')
            if e:
                await asyncio.sleep(0.2)
                return e[0]
        return None

    found = screens('WBP_Accusation')
    check('The accusation opens on its first step: who', len(found) == 1 and seen(found[0], 'StepWho') and not seen(found[0], 'StepWhy'), len(found))
    acc = found[0]
    await press(acc, 'BtnNext')
    check('With no one named, it does not go on', seen(acc, 'StepWho') and 'Name one' in txt(acc, 'Chosen'), txt(acc, 'Chosen'))
    await press(acc, 'BtnEnzo')
    check('Naming someone is shown', 'Enzo Rinaldi' in txt(acc, 'Chosen'), txt(acc, 'Chosen'))
    await press(acc, 'BtnNext')
    check('Second step: why', seen(acc, 'StepWhy') and 'Enzo Rinaldi' in txt(acc, 'WhyHead'), txt(acc, 'WhyHead'))
    await press(acc, 'BtnRead')
    check('A name with no reasons does not go on', seen(acc, 'StepWhy') and len(txt(acc, 'WhyNote')) > 0, txt(acc, 'WhyNote'))
    acc.get_editor_property('Reason').set_text(unreal.Text('Enzo strangled Arturo with the red scarf during the blackout because he wanted the company.'))
    await press(acc, 'BtnRead')
    check('Third step reads the case back before it is said', seen(acc, 'StepSay') and 'red scarf' in txt(acc, 'SayReason'), txt(acc, 'SayReason')[:60])
    await shot('m5-accusation-say')
    await press(acc, 'BtnSay')
    card = await ending()
    check('A thin case against Enzo ends as Not enough', card is not None and txt(card, 'EndTitle') == 'Not enough', card and txt(card, 'EndTitle'))
    check('One more try is offered', card is not None and seen(card, 'BtnRetry'))
    await shot('m5-ending-not-enough')
    await press(card, 'BtnRetry', 0.4)
    check('Trying again goes back to the villa', len(screens('WBP_Ending')) == 0 and len(screens('WBP_Accusation')) == 0)
    if not unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_Notebook').generated_class(), True)[0].get_editor_property('Panel').is_visible():
        nb.call_method('Toggle'); await asyncio.sleep(0.5)
    await press(nb, 'BtnAccuse', 0.5)
    acc = screens('WBP_Accusation')[0]
    await press(acc, 'BtnLucia'); await press(acc, 'BtnNext')
    acc.get_editor_property('Reason').set_text(unreal.Text('Lucia strangled him with the scarf at a quarter to eleven for the two million lire.'))
    await press(acc, 'BtnRead'); await press(acc, 'BtnSay')
    card = await ending()
    check('Accusing the wrong person gives their ending', card is not None and txt(card, 'EndTitle') == 'The wrong person' and 'Lucia' in txt(card, 'EndText'), card and (txt(card, 'EndTitle') + ' / ' + txt(card, 'EndText')[:80]))
    check('The case is then closed: no second retry', card is not None and not seen(card, 'BtnRetry'))
    await shot('m5-ending-wrong-person')
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)