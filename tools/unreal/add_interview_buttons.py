import json
# M4: add "Notebook" and "Leave" buttons to the interview widget (keeps the widget's hand-made variables).
# The notebook's Tab key cannot reach the game while the interview holds the keyboard, so it gets a button.
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_Interview'
wbp = unreal.load_asset(PATH)
out = {}
stack = unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.Stack')
if unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.BtnLeave') is None:
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=unreal.HorizontalBox, widgetDisplayName='Buttons', parentWidget=stack)
    row = unreal.load_object(None, r['widget']['refPath'])
    for name, label in (('BtnNotebook', 'Notebook'), ('BtnLeave', 'Leave')):
        r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=unreal.Button, widgetDisplayName=name, parentWidget=row)
        b = unreal.load_object(None, r['widget']['refPath'])
        b.slot.set_padding(unreal.Margin(0, 10, 14, 0))
        r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=unreal.TextBlock, widgetDisplayName=name + 'Label', parentWidget=b)
        t = unreal.load_object(None, r['widget']['refPath'])
        t.set_text(unreal.Text(label))
        f = t.get_editor_property('font'); f.set_editor_property('size', 13); t.set_editor_property('font', f)
        t.set_color_and_opacity(unreal.SlateColor(unreal.LinearColor(0.05, 0.05, 0.07, 1)))
        await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=b, bIsVariable=True)
        e = await call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName='OnClicked', propertyName=name, propertyClass=unreal.Button)
        out[name] = str(e)[:80]
unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.Panel').slot.set_size(unreal.Vector2D(1100, 350))
c = await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
out['compile'] = str(c)
json.dumps(out)