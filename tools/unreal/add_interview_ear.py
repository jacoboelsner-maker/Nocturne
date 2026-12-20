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
    # A new widget lands at the bottom of the stack: move it to just above `before`.
    try:
        at = stack.get_child_index(find(before))
        if at >= 0:
            stack.remove_child(t)
            stack.insert_child_at(at, t)
            out['added'].append(name + ' above ' + before)
        else:
            out['added'].append(name + ' at the bottom (' + before + ' not found: move it by hand)')
    except Exception as e:
        out['added'].append(name + ' at the bottom (could not be moved: ' + str(e)[:80] + ')')
c = await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
out['compile'] = str(c)
json.dumps(out)
