import asyncio
# M5 three-suspects test. Needs the suspect brain running. Walks up to each of the three, starts
# the interview with the Interact action, asks one question and checks the right person answers
# and the notebook takes their account. Set SHOT_DIR and OUT_FILE (paths or None) before running.
# Who answered is judged three ways, none of which reads the wording (a live model's words vary):
#   - asking one suspect adds that suspect's account to the notebook and nobody else's;
#   - nobody else is in an interview or speaking while the answer comes;
#   - the same question gets three different answers (letter case and spacing aside).
# It does not judge whether each one sounds like themselves; the interrogation suite does that.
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
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    await asyncio.sleep(2.0)
    for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/WBP_KeySetup').generated_class(), True):
        w.get_editor_property('BtnClose').on_clicked.broadcast()
    await asyncio.sleep(0.3)
    suspects = {str(a.get_editor_property('SuspectId')): a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class())}
    check('Lucia, Nico and Enzo are all in the villa', sorted(suspects) == ['enzo', 'lucia', 'nico'], sorted(suspects))
    ia = unreal.load_asset('/Game/Nocturne/Input/IA_Interact')
    ACCOUNTS = {'nico': "NICO'S ACCOUNT", 'enzo': "ENZO'S ACCOUNT", 'lucia': "LUCIA'S ACCOUNT"}
    QUESTION = 'Good evening. Where were you when the lights went out?'
    def squash(text):                         # the same words in another case or spacing are the same reply
        return ' '.join(str(text).lower().split())
    nb = pawn.get_editor_property('Notebook')
    nb.call_method('Refresh')                 # what the notebook holds before anyone is asked
    await asyncio.sleep(0.8)
    held = [str(c.get_editor_property('RowTitle').get_text()) for c in nb.get_editor_property('List').get_all_children()]
    answers = {}
    for sid, name, word in (('nico', 'Nico Serra', "Nico's account"), ('enzo', 'Enzo Rinaldi', "Enzo's account"), ('lucia', 'Lucia Vale', "Lucia's account")):
        s = suspects[sid]
        loc = s.get_actor_location()
        f = s.get_actor_forward_vector()
        pawn.set_actor_location(unreal.Vector(loc.x + f.x * 150, loc.y + f.y * 150, 92), False, True)
        for _ in range(2):
            eye = pawn.get_actor_eyes_view_point()[0]
            pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(loc.x, loc.y, eye.z - 10)))
            await asyncio.sleep(0.5)
        pawn.call_method('InjectAction', (ia, unreal.Vector(1, 0, 0)))
        await asyncio.sleep(1.2)
        w = s.get_editor_property('ActiveWidget')
        ok = bool(s.get_editor_property('bInInterview')) and w is not None and w.is_in_viewport()
        check('Interact starts an interview with %s' % name, ok and str(w.get_editor_property('SuspectName').get_text()) == name, str(w.get_editor_property('SuspectName').get_text()) if w else 'no widget')
        if not ok:
            continue
        shown = str(w.get_editor_property('SuspectLine').get_text())
        w.get_editor_property('PlayerInput').on_text_committed.broadcast(unreal.Text(QUESTION), unreal.TextCommit.ON_ENTER)
        for _ in range(200):
            await asyncio.sleep(0.05)
            if not s.get_editor_property('bBusy') and len(str(w.get_editor_property('SuspectLine').get_text())) > 20:
                break
        line = str(w.get_editor_property('SuspectLine').get_text()); note = str(w.get_editor_property('Notes').get_text())
        others = sorted(o for o, a in suspects.items() if o != sid and (a.get_editor_property('bInInterview') or a.get_editor_property('bBusy')))
        await asyncio.sleep(0.3)
        nb = pawn.get_editor_property('Notebook')
        nb.call_method('Refresh')
        await asyncio.sleep(0.8)
        titles = [str(c.get_editor_property('RowTitle').get_text()) for c in nb.get_editor_property('List').get_all_children()]
        check('%s answers and the notebook takes it' % name, len(line) > 20 and note.startswith('Notebook') and word.upper() in titles, '%s / %s' % (line[:70], note))
        # Who answered: the question must add this suspect's account and no one else's, with nobody else speaking.
        gained = sorted(set(titles) - set(held))
        wrong = sorted(t for o, t in ACCOUNTS.items() if o != sid and t in gained)
        check('The answer to %s comes from %s and from nobody else' % (name, name),
              len(line) > 20 and squash(line) != squash(shown) and ACCOUNTS[sid] in gained and not wrong and not others,
              'new in the notebook: %s / also in an interview or speaking: %s / on screen before the question: %s' % (gained, others, shown[:40]))
        held = titles
        answers[sid] = line
        res[sid] = line
        if SHOT_DIR and sid != 'lucia':
            os.makedirs(SHOT_DIR, exist_ok=True)
            r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
            img = r['image']; data = img.get('data') if isinstance(img, dict) else img
            open(os.path.join(SHOT_DIR, 'm5-interview-%s.png' % sid), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))
        w.get_editor_property('BtnLeave').on_clicked.broadcast()
        await asyncio.sleep(1.0)
        check('Leaving %s gives the player back control' % name, not s.get_editor_property('bInInterview'))
    # The same question to all three: the same reply from two of them is one voice, not three.
    same = sorted('%s and %s' % (a, b) for a in answers for b in answers if a < b and squash(answers[a]) == squash(answers[b]))
    check('No two suspects give the same answer to the same question', sorted(answers) == ['enzo', 'lucia', 'nico'] and not same,
          'the same reply from %s' % ', '.join(same) if same else 'answered: %s' % sorted(answers))
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps(res, indent=1)