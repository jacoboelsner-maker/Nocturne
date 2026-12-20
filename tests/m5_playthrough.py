# M5: the whole case, in the game, from the title screen to the verdict. SPOILERS in the result.
# The route is the play-through bot's (tests/playthrough.py, the rules' own first open action each
# time), carried out through the game's own objects: questions through BP_Suspect.Ask, clues by
# starting their examine view the way the detective's Interact does, connections through the
# notebook's rows and Connect button, the accusation through the three-step screen.
# Needs the suspect brain running with NO starting items:  tools\start_brain.ps1 -Provider mock -Stub ''
# Set before running: ROUTE (the bot's steps, a list of dicts), CLOSING (the accusation's words),
# SHOT_DIR and OUT_FILE (paths or None).
# Honest limits: the player is not walked from place to place (m5_study and m2_walk_fps cover walking);
# a clue with no object in the level yet is noted by calling the detective's Observe and is listed.
import asyncio, json, time, base64, os

res = {'checks': [], 'pass': True, 'steps': [], 'no_object_yet': []}
def check(name, ok, detail=''):
    res['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    if not ok:
        res['pass'] = False

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
if not les.is_in_play_in_editor():
    les.editor_request_begin_play()
try:
    world = None
    for _ in range(600):
        await asyncio.sleep(0.05)
        world = ues.get_game_world()
        if world and gs.get_player_pawn(world, 0):
            break
    pawn = gs.get_player_pawn(world, 0)
    pc = gs.get_player_controller(world, 0)
    await asyncio.sleep(1.5)

    def screens(name):
        return [w for w in unreal.WidgetLibrary.get_all_widgets_of_class(world, unreal.load_asset('/Game/Nocturne/UI/' + name).generated_class(), True) if w.is_in_viewport()]
    async def shot(name):
        if not SHOT_DIR:
            return
        os.makedirs(SHOT_DIR, exist_ok=True)
        r = await call_tool('SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport', world=world, maxResolution=1600)
        img = r['image']; data = img.get('data') if isinstance(img, dict) else img
        open(os.path.join(SHOT_DIR, name + '.png'), 'wb').write(base64.b64decode(data) if isinstance(data, str) else bytes(data))

    title = screens('WBP_Title')
    check('The game opens on the title', len(title) == 1)
    for w in title:
        w.get_editor_property('BtnBegin').on_clicked.broadcast()
    await asyncio.sleep(0.6)
    for w in screens('WBP_KeySetup'):
        w.get_editor_property('BtnClose').on_clicked.broadcast()
    await asyncio.sleep(0.3)

    nb = pawn.get_editor_property('Notebook')
    suspects = {str(a.get_editor_property('SuspectId')): a for a in gs.get_all_actors_of_class(world, unreal.load_asset('/Game/Nocturne/Blueprints/BP_Suspect').generated_class())}
    check('Three suspects are in the villa', sorted(suspects) == ['enzo', 'lucia', 'nico'], sorted(suspects))
    comp = pawn.get_component_by_class(unreal.load_asset('/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent').generated_class())
    talking = [None]

    def rows():
        return {str(c.get_editor_property('ItemId')): c for c in nb.get_editor_property('List').get_all_children()}
    async def refresh():
        nb.call_method('Refresh')
        await asyncio.sleep(0.45)
        return rows()
    async def leave():
        if talking[0]:
            for w in screens('WBP_Interview'):
                w.get_editor_property('BtnLeave').on_clicked.broadcast()
            await asyncio.sleep(0.9)
            talking[0] = None
    async def face(who):
        if talking[0] != who:
            await leave()
            suspects[who].call_method('BeginInterview', (pc,))
            await asyncio.sleep(1.2)
            talking[0] = who
    async def say(who, text, present=''):
        await face(who)
        s = suspects[who]
        s.call_method('Ask', (text, present))
        await asyncio.sleep(0.3)
        for _ in range(400):
            await asyncio.sleep(0.05)
            if not s.get_editor_property('bBusy'):
                break
        await asyncio.sleep(0.25)
    def clue_actor(item):
        for a in gs.get_all_actors_with_tag(world, 'Evidence'):
            if str(a.tags[0]) == item and not a.get_editor_property('hidden'):
                return a
        return None
    async def look(item):
        await leave()
        a = clue_actor(item)
        if a is None:
            res['no_object_yet'].append(item)
            pawn.call_method('Observe', (item,))
            await asyncio.sleep(0.5)
            return 'noted without an object'
        loc = a.get_actor_location()
        pawn.set_actor_location(unreal.Vector(loc.x + 20, loc.y + 75, max(92.0, loc.z + 10)), False, True)
        await asyncio.sleep(0.2)
        comp.call_method('OnActorInteraction_Server', (a, pc))
        opened = False
        for _ in range(60):
            await asyncio.sleep(0.05)
            w = a.get_editor_property('inspection_menu_widget')
            if w and w.is_in_viewport():
                opened = True
                break
        await asyncio.sleep(1.0)
        for m in ('EndInspectionClient', 'OnEndInspection_Client'):     # the system's Back key cannot be injected from a test
            w = a.get_editor_property('inspection_menu_widget')
            if not (w and w.is_in_viewport()):
                break
            try:
                a.call_method(m)
            except Exception:
                pass
            await asyncio.sleep(1.0)
        return 'examined' if opened else 'DID NOT OPEN'
    async def link(a, b):
        await leave()
        have = await refresh()
        if a not in have or b not in have:
            return 'ROW MISSING'
        nb.call_method('Pick', (a,)); nb.call_method('Pick', (b,))
        await asyncio.sleep(0.15)
        nb.get_editor_property('BtnConnect').on_clicked.broadcast()
        await asyncio.sleep(0.6)
        return str(nb.get_editor_property('Result').get_text())[:60]

    t_start = time.time()
    shots = {9: 'm5-play-study-opens', 23: 'm5-play-lucia-ashtray', 32: 'm5-play-enzo'}
    for n, step in enumerate(ROUTE, 1):
        do = step['do']
        if do == 'look':
            how = await look(step['item'])
        elif do == 'ask':
            await say(step['suspect'], step['text']); how = 'asked'
        elif do == 'confront':
            await say(step['suspect'], 'What do you say to this?', step['item']); how = 'shown'
        else:
            how = await link(step['a'], step['b'])
        have = await refresh()
        missing = [g for g in step.get('got', []) if g not in have]
        res['steps'].append({'n': n, 'do': do, 'how': how, 'got': step.get('got', []), 'missing': missing})
        if missing or how in ('DID NOT OPEN', 'ROW MISSING'):
            check('Step %d (%s) gives what the rules say' % (n, do), False, '%s; missing %s; step %s' % (how, missing, json.dumps(step)[:160]))
        for r in step.get('reveals', []):
            await asyncio.sleep(0.4)
            gone = len(gs.get_all_actors_with_tag(world, r)) == 0
            shown = all(not a.get_editor_property('hidden') for a in gs.get_all_actors_with_tag(world, r + '_ON'))
            check('Reveal %s changes the villa' % r, gone and shown, 'old pieces gone %s, new pieces shown %s' % (gone, shown))
        if n in shots:
            await shot(shots[n])
    await leave()
    bad = [s for s in res['steps'] if s['missing'] or s['how'] in ('DID NOT OPEN', 'ROW MISSING')]
    check('All %d steps of the route work in the game' % len(ROUTE), not bad, '%d failed' % len(bad))
    have = await refresh()
    wanted = sorted({g for s in ROUTE for g in s.get('got', [])})
    check('The notebook holds everything the route found', all(g in have for g in wanted), '%d of %d' % (len([g for g in wanted if g in have]), len(wanted)))
    if not nb.get_editor_property('Panel').is_visible():
        nb.call_method('Toggle')
    await asyncio.sleep(0.6)
    await shot('m5-play-notebook-full')

    # the accusation
    nb.get_editor_property('BtnAccuse').on_clicked.broadcast()
    await asyncio.sleep(0.5)
    acc = screens('WBP_Accusation')
    check('The accusation opens', len(acc) == 1)
    acc = acc[0]
    for b in ('BtnEnzo', 'BtnNext'):
        acc.get_editor_property(b).on_clicked.broadcast(); await asyncio.sleep(0.15)
    acc.get_editor_property('Reason').set_text(unreal.Text(CLOSING))
    for b in ('BtnRead', 'BtnSay'):
        acc.get_editor_property(b).on_clicked.broadcast(); await asyncio.sleep(0.15)
    card = None
    for _ in range(200):
        await asyncio.sleep(0.05)
        e = screens('WBP_Ending')
        if e:
            card = e[0]
            break
    await asyncio.sleep(0.4)
    end_title = str(card.get_editor_property('EndTitle').get_text()) if card else ''
    res['ending'] = end_title
    res['seconds'] = round(time.time() - t_start)
    check('The case against Enzo, argued in full, is accepted', card is not None and end_title not in ('', 'Not enough', 'The wrong person'), end_title)
    await shot('m5-play-ending')
except Exception as e:                 # a crash is a failed run, and the result file must say so
    res['pass'] = False
    res['error'] = repr(e)
finally:
    les.editor_request_end_play()
    if OUT_FILE:
        open(OUT_FILE, 'w').write(json.dumps(res, indent=1))
json.dumps({'pass': res['pass'], 'ending': res.get('ending'), 'error': res.get('error')})
