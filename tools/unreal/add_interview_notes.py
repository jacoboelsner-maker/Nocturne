import json
# M4: add a "Notes" line to the existing interview widget (keeps the widget's hand-made variables).
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_Interview'
wbp = unreal.load_asset(PATH)
out = {}
stack = unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.Stack')
existing = unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.Notes')
if existing is None:
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=unreal.TextBlock, widgetDisplayName='Notes', parentWidget=stack)
    t = unreal.load_object(None, r['widget']['refPath'])
    t.set_text(unreal.Text(''))
    f = t.get_editor_property('font'); f.set_editor_property('size', 13); t.set_editor_property('font', f)
    t.set_color_and_opacity(unreal.SlateColor(unreal.LinearColor(0.95, 0.82, 0.45, 1)))
    t.set_editor_property('auto_wrap_text', True)
    await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=t, bIsVariable=True)
    out['added'] = r['widget']['refPath']
panel_slot = unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.Panel').slot
panel_slot.set_size(unreal.Vector2D(1100, 300))
c = await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
out['compile'] = str(c)
json.dumps(out)