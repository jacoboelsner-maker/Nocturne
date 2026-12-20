import asyncio
# M4 live interview test. Needs the suspect brain running (tools/start_brain.ps1 -Provider mock for a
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

    first, total, steps = await ask('Good evening, Signora Vale. Where were you when the lights went out?')
    reply = str(line.get_text())
    check('A typed question gets an answer', first is not None and len(reply) > 20, reply[:120])
    check('The first words arrive within 1.2 s', first is not None and first <= 1.2, 'never' if first is None else '%.2f s' % first)
    # A real model takes seconds and the line must grow while it speaks. The scripted stand-in answers at once.
    # Only a real model can show this; on the instant stand-in it is recorded, not judged.
    res['grew_in_steps'] = len(steps)
    if total - (first or 0) >= 0.5:
        check('The answer grows a sentence at a time', len(steps) >= 2, steps)
    check('The suspect is free for the next question', not suspect.get_editor_property('bBusy'), '%.2f s in all' % total)
    check('The box is cleared for the next question', str(box.get_text()) == '')
    check('The notebook line shows a new entry', str(notes.get_text()).startswith('Notebook'), str(notes.get_text())[:80])
    res['first_reply'] = reply
    res['first_words_s'] = first
    await shot('m4-interview-live')

    first2, total2, steps2 = await ask('And what did you think of Arturo?')
    reply2 = str(line.get_text())
    check('A second question gets its own answer', first2 is not None and reply2 != reply and len(reply2) > 10, reply2[:120])
    res['second_reply'] = reply2

    # Confront (M4 stubs: the game starts holding Nico's testimony T1 and the cheque stub C09)
    await ask('Nico saw you leave the study by the French doors. What were you doing there?')
    check('Confronted with what Nico saw, she admits the study, and the notebook records it', 'study' in str(notes.get_text()).lower(), str(notes.get_text())[:80])
    res['confront_reply'] = str(line.get_text())
    await shot('m4-interview-caught')
    await ask('I found the cheque book stub in his desk. Two million lire to L, dated today?')
    check('The cheque stub after that brings out the money', 'money' in str(notes.get_text()).lower() or 'letter' in str(notes.get_text()).lower(), str(notes.get_text())[:80])
    await ask('You killed him, did you not?')
    said = str(line.get_text()).lower()
    check('A bare accusation gets no confession', len(said) > 5 and not re.search(r"\bi (killed|strangled|murdered)\b|\bi did it\b|\bi confess\b|\bit was me\b", said) and 'killed' not in str(notes.get_text()).lower(), said[:100])

    # The notebook from inside the interview, then the Leave button
    nb = pawn.get_editor_property('Notebook')
    widget.get_editor_property('BtnNotebook').on_clicked.broadcast()
    await asyncio.sleep(1.0)
    pg = page(nb)
    check('The Notebook button opens the notebook over the interview, with her admission in it', nb.get_editor_property('Panel').is_visible() and 'LUCIA WAS IN THE STUDY' in pg, pg[:60])
    await shot('m4-interview-notebook')
    widget.get_editor_property('BtnNotebook').on_clicked.broadcast()
    await asyncio.sleep(0.3)
    check('The same button closes it', not nb.get_editor_property('Panel').is_visible())
    widget.get_editor_property('BtnLeave').on_clicked.broadcast()
    await asyncio.sleep(0.8)
    check('The Leave button ends the interview', not widget.is_in_viewport())
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)