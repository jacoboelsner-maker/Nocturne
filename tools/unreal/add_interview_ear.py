import json
# The detective's own voice (docs/SPEAKING.md): adds two lines to the existing interview widget and keeps
# everything already in it. NOT YET RUN IN THE EDITOR.
#   HeardLine   the player's question as the microphone heard it ("You:  Where were you at a quarter to eleven?")
#   EarLine     what the microphone is doing; its words come from the helper with every poll
# Both go above the Hint line: HeardLine before the text box, EarLine after it. Run tools/unreal/style_ui.py
# afterwards (it gives them their type, and puts the panel back: this script, like add_interview_notes.py,
# leaves the look alone). Then write tools/unreal/ui/graphs/bp_suspect_ear.dsl (apply_graphs.ps1 does).
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_Interview'
wbp = unreal.load_asset(PATH)
out = {'added': [], 'kept': []}
find = lambda name: unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.' + name)
stack = find('Stack')
for name, before in (('HeardLine', 'PlayerInput'), ('EarLine', 'Hint')):
    if find(name) is not None:
        out['kept'].append(name)
        continue
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=unreal.TextBlock, widgetDisplayName=name, parentWidget=stack)
    t = unreal.load_object(None, r['widget']['refPath'])
    t.set_text(unreal.Text(''))
    t.set_editor_property('auto_wrap_text', True)
    await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=t, bIsVariable=True)
    out['added'].append(name)
# A new widget lands at the bottom of the stack, and 5.9's Python has no insert_child_at. So everything from
# the text box down is taken out and put back in the order wanted, each with the slot settings it had.
ORDER = ['HeardLine', 'PlayerInput', 'EarLine', 'Hint']
have = [stack.get_child_at(i) for i in range(stack.get_children_count())]
names = [w.get_name() for w in have]
if all(n in names for n in ORDER) and names[names.index('HeardLine'):names.index('HeardLine') + 4] != ORDER:
    first = min(names.index(n) for n in ORDER)
    rest = [w for w in have[first:] if w.get_name() not in ORDER]
    moved = [have[names.index(n)] for n in ORDER] + rest
    SLOT = ('padding', 'horizontal_alignment', 'vertical_alignment', 'size')
    kept = {}
    for w in moved:
        try:
            kept[w.get_name()] = {k: w.slot.get_editor_property(k) for k in SLOT}
        except Exception:
            kept[w.get_name()] = {}
    for w in moved:
        stack.remove_child(w)
    for w in moved:
        slot = stack.add_child(w)
        for k, v in kept[w.get_name()].items():
            try:
                slot.set_editor_property(k, v)
            except Exception:
                pass
    out['order'] = [stack.get_child_at(i).get_name() for i in range(stack.get_children_count())]
c = await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
out['compile'] = str(c)
json.dumps(out)
