import asyncio
# M5 connect and show test (built on the M4 live interview test's setup). Needs the suspect brain running (tools/start_brain.ps1 -Provider mock for a
# scripted stand-in, or -Provider player for the saved key). Starts Play-in-Editor, opens the interview,
# asks one question through the same event the Enter key fires, and checks that words arrive a sentence
# at a time, that the notebook line appears, and that a second question works.
# Set SHOT_DIR and OUT_FILE (paths or None) before running.
import json, time, base64, os, re

res = {'checks': [], 'pass': True}
def page(nb):
    return ' | '.join(str(c.get_editor_property('RowTitle').get_text()) + ': ' + str(c.get_editor_property('RowText').get_text()) for c in nb.get_editor_property('List').get_all_children())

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
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    # These checks start from what Nico saw and two study clues. The brain's test-only /give hands them over,
    # so the brain itself can run clean (no starting items), as a player's does.
    _gid = str(unreal.GameplayStatics.get_game_mode(world).get_editor_property('GameId'))
    _body = json.dumps({'game': _gid, 'items': ['T1', 'C07', 'C09']}).encode()
    _r, _wr = await asyncio.open_connection('127.0.0.1', 8765)
    _wr.write(b'POST /give HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: ' + str(len(_body)).encode() + b'\r\n\r\n' + _body)
    await _wr.drain()
    await _r.read()
    _wr.close()
    await asyncio.sleep(1.0)

    async def shot(name):
        if not SHOT_DIR:
            return
        os.makedirs(SHOT_DIR, exist_ok=True)
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))

    suspect = [a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class()) if str(a.get_editor_property('SuspectId')) == 'lucia'][0]
    check('The suspect in the parlor is Lucia', suspect.get_editor_property('SuspectId') == 'lucia', suspect.get_editor_property('SuspectId'))
    suspect.call_method('BeginInterview', (pc,))
    await asyncio.sleep(0.6)
    widget = suspect.get_editor_property('ActiveWidget')
    check('Interview UI is on screen', widget is not None and widget.is_in_viewport())
    box = widget.get_editor_property('PlayerInput')
    line = widget.get_editor_property('SuspectLine')
    notes = widget.get_editor_property('Notes')

    async def ask(question, wait=30.0):
        """Returns (seconds to first words, seconds to the end, the growth steps seen)."""
        before = str(line.get_text())
        box.set_text(unreal.Text(question))
        t0 = time.time()
        box.on_text_committed.broadcast(unreal.Text(question), unreal.TextCommit.ON_ENTER)
        first, steps, last = None, [], None
        while time.time() - t0 < wait:
            await asyncio.sleep(0)
            now = str(line.get_text())
            if now != last:
                last = now
                if now not in ('...', before, ''):
                    steps.append(len(now))
                    if first is None:
                        first = time.time() - t0
            if first is not None and not suspect.get_editor_property('bBusy'):
                break
        return first, time.time() - t0, steps

    # ---- Confront by showing: the game starts holding what Nico saw (T1, an M4/M5 stub)
    nb = pawn.get_editor_property('Notebook')
    def rows():
        return {str(c.get_editor_property('ItemId')): c for c in nb.get_editor_property('List').get_all_children()}
    async def pick(item):
        rows()[item].get_editor_property('RowBtn').on_clicked.broadcast()
        await asyncio.sleep(0.15)
    async def wait_free():
        for _ in range(200):
            await asyncio.sleep(0.05)
            if not suspect.get_editor_property('bBusy'):
                return
    widget.get_editor_property('BtnNotebook').on_clicked.broadcast()
    await asyncio.sleep(1.0)
    check('The notebook lists its lines as rows', 'T1' in rows(), list(rows()))
    check('Nothing picked: Connect and Show are off', not nb.get_editor_property('BtnConnect').get_is_enabled() and not nb.get_editor_property('BtnShow').get_is_enabled())
    await pick('T1')
    check('One line picked in an interview: Show is on, Connect is off', nb.get_editor_property('BtnShow').get_is_enabled() and not nb.get_editor_property('BtnConnect').get_is_enabled())
    await shot('m5-notebook-pick')
    nb.get_editor_property('BtnShow').on_clicked.broadcast()
    await asyncio.sleep(0.3)
    check('Showing it closes the notebook and puts it to her', not nb.get_editor_property('Panel').is_visible())
    await wait_free()
    check('Shown what Nico saw, she admits the study', 'study' in str(notes.get_text()).lower(), str(line.get_text())[:100])
    widget.get_editor_property('BtnNotebook').on_clicked.broadcast()
    await asyncio.sleep(1.0)
    await pick('C09')
    nb.get_editor_property('BtnShow').on_clicked.broadcast()
    await wait_free()
    await asyncio.sleep(0.3)
    await ask('Did anything odd happen at dinner?')

    # ---- Connect: her letter (C13) and the note at dinner (C04)
    widget.get_editor_property('BtnNotebook').on_clicked.broadcast()
    await asyncio.sleep(1.0)
    have = rows()
    check('The notebook holds the letter and the note at dinner', 'C13' in have and 'C04' in have, list(have))
    await pick('C13'); await pick('C01' if 'C01' in have else 'T1')
    nb.get_editor_property('BtnConnect').on_clicked.broadcast()
    await asyncio.sleep(1.0)
    check('Two lines that do not belong together say so, and add nothing', 'do not connect' in str(nb.get_editor_property('Result').get_text()) and len(rows()) == len(have), str(nb.get_editor_property('Result').get_text()))
    second = [k for k in (nb.get_editor_property('SelA'), nb.get_editor_property('SelB')) if str(k) != 'C13'][0]
    await pick(str(second))
    await pick('C04')
    check('Two lines picked: Connect is on', nb.get_editor_property('BtnConnect').get_is_enabled(), '%s + %s' % (nb.get_editor_property('SelA'), nb.get_editor_property('SelB')))
    nb.get_editor_property('BtnConnect').on_clicked.broadcast()
    await asyncio.sleep(1.2)
    result = str(nb.get_editor_property('Result').get_text())
    check('A good connection writes a new line', result.startswith('New in the notebook') and 'D_NOTE' in rows(), result)
    check('The picks are cleared afterwards', str(nb.get_editor_property('SelA')) == '' and str(nb.get_editor_property('SelB')) == '')
    res['deduction'] = result
    await shot('m5-notebook-connected')
    widget.get_editor_property('BtnNotebook').on_clicked.broadcast()
    widget.get_editor_property('BtnLeave').on_clicked.broadcast()
    await asyncio.sleep(0.8)
    check('Leaving still works', not widget.is_in_viewport())
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)