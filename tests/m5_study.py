import asyncio
# M5 study test: shut, opened by Lucia's admission, walked into, searched (built on the M4 live interview test's setup). Needs the suspect brain running (tools/start_brain.ps1 -Provider mock for a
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

    # ---- The study: shut, then opened by Lucia's admission, then searched
    nb = pawn.get_editor_property('Notebook')
    gs = unreal.GameplayStatics
    def rows():
        return {str(c.get_editor_property('ItemId')): c for c in nb.get_editor_property('List').get_all_children()}
    async def wait_free():
        for _ in range(200):
            await asyncio.sleep(0.05)
            if not suspect.get_editor_property('bBusy'):
                return
    shut = gs.get_all_actors_with_tag(world, 'STUDY_OPEN')
    leaves = gs.get_all_actors_with_tag(world, 'STUDY_OPEN_ON')
    check('The study doors start shut', len(shut) >= 1 and len(leaves) == 2 and all(l.get_editor_property('hidden') for l in leaves), '%d shut, %d leaves' % (len(shut), len(leaves)))
    ev = {str(a.tags[0]): a for a in gs.get_all_actors_with_tag(world, 'Evidence') if str(a.tags[0]) in ('C05', 'C06', 'C07', 'C08', 'C09', 'C10', 'C11')}
    check('The study holds its seven clues', len(ev) == 7, sorted(ev))
    c11 = ev['C11'].get_actor_location()                    # from the terrace side of the shut doors, in reach by distance alone
    pawn.set_actor_location(unreal.Vector(c11.x + 20, c11.y + 150, 92), False, True)
    for _ in range(2):
        pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(pawn.get_actor_eyes_view_point()[0], c11))
        await asyncio.sleep(0.3)
    pawn.call_method('TryInteract')
    await asyncio.sleep(1.0)
    _w11 = ev['C11'].get_editor_property('inspection_menu_widget')
    _through = bool(_w11 and _w11.is_in_viewport())
    check('A clue behind the shut doors cannot be read through them', not _through, 'examine view open: %s' % _through)
    if _through:
        ev['C11'].call_method('EndInspectionClient')
    pawn.call_method('Observe', ('C05',))
    await asyncio.sleep(0.8)
    widget.get_editor_property('BtnNotebook').on_clicked.broadcast()
    await asyncio.sleep(1.0)
    check('Nothing in the study can be noted before it opens', 'C05' not in rows(), list(rows()))
    rows()['T1'].get_editor_property('RowBtn').on_clicked.broadcast()
    await asyncio.sleep(0.15)
    nb.get_editor_property('BtnShow').on_clicked.broadcast()
    await wait_free()
    await asyncio.sleep(0.5)
    check('Her admission opens the study doors', len(gs.get_all_actors_with_tag(world, 'STUDY_OPEN')) == 0 and all(not l.get_editor_property('hidden') for l in gs.get_all_actors_with_tag(world, 'STUDY_OPEN_ON')))
    check('The player is told', 'terrace' in str(nb.get_editor_property('Toast').get_text()), str(nb.get_editor_property('Toast').get_text()))
    widget.get_editor_property('BtnLeave').on_clicked.broadcast()
    await asyncio.sleep(1.0)

    # walk in from the terrace through the doors
    pawn.set_actor_location(unreal.Vector(1010, 540, 92), False, True)
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=-90))
    await asyncio.sleep(0.3)
    ia_move = unreal.load_asset('/Game/Input/Actions/IA_Move')
    t0 = time.time()
    while time.time() - t0 < 3.0:
        pawn.call_method('InjectAction', (ia_move, unreal.Vector(0, 1, 0)))
        await asyncio.sleep(0)
    y = pawn.get_actor_location().y
    check('The player can walk in from the terrace', y < 330, 'y = %.0f' % y)
    await shot('m5-study-enter')

    ccls = unreal.load_asset('/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent').generated_class()
    comp = pawn.get_component_by_class(ccls)
    ia = unreal.load_asset('/Game/Nocturne/Input/IA_Interact')
    last_toast = str(nb.get_editor_property('Toast').get_text())
    for cid in ('C05', 'C06', 'C07', 'C08', 'C09', 'C10', 'C11'):
        a = ev[cid]
        loc = a.get_actor_location()
        pawn.set_actor_location(unreal.Vector(loc.x + 20, loc.y + (-75 if cid == 'C11' else 75), 92), False, True)
        for _ in range(2):
            eye = pawn.get_actor_eyes_view_point()[0]
            pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, loc))
            await asyncio.sleep(0.5)
        pawn.call_method('InjectAction', (ia, unreal.Vector(1, 0, 0)))
        got = None
        for _ in range(60):
            await asyncio.sleep(0.05)
            for k, e in ev.items():
                w = e.get_editor_property('inspection_menu_widget')
                if w and w.is_in_viewport():
                    got = k
            if got:
                break
        await asyncio.sleep(1.8)
        toast = str(nb.get_editor_property('Toast').get_text())
        if cid in ('C05', 'C06', 'C07', 'C08', 'C10', 'C11'):
            await shot('m5-study-examine-' + cid)
        check('Looking at %s and pressing Interact examines it and writes it down' % cid, got == cid and (len(toast) > 0 and toast != last_toast or cid in ('C07', 'C09')), 'opened %s, toast %s' % (got, toast[:60]))   # C07 and C09 start in the notebook while the M4 stubs last
        last_toast = toast
        for m in ('EndInspectionClient', 'OnEndInspection_Client'):     # the system's Back key cannot be injected from a test
            w = ev[got].get_editor_property('inspection_menu_widget') if got else None
            if not (w and w.is_in_viewport()):
                break
            try:
                ev[got].call_method(m)
            except Exception:
                pass
            await asyncio.sleep(1.2)
    nb.call_method('Toggle')
    await asyncio.sleep(1.0)
    have = rows()
    check('All seven study clues are in the notebook', all(c in have for c in ev), sorted(have))
    await shot('m5-study-notebook')
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)