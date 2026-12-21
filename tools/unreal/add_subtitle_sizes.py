import json
# Subtitle size and background (Settings, "Subtitles and text"): a graph cannot build a font, so the interview widget
# carries two unseen lines, FontSmall and FontLarge, whose fonts WBP_Interview.SetLook copies onto the suspect's words.
# FontMedium keeps the size the words were made with. Panel is made a variable so its shade can be changed.
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_Interview'
SIZES = {'FontSmall': 21, 'FontMedium': 27, 'FontLarge': 35}      # 28, 36 and 46 px on the mockup (px_to_size 0.75)
wbp = unreal.load_asset(PATH)
out = {'added': [], 'kept': []}
find = lambda name: unreal.find_object(None, PATH + '.WBP_Interview:WidgetTree.' + name)
stack, line = find('Stack'), find('SuspectLine')
for name, size in SIZES.items():
    t = find(name)
    if t is None:
        r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=unreal.TextBlock, widgetDisplayName=name, parentWidget=stack)
        t = unreal.load_object(None, r['widget']['refPath'])
        await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=t, bIsVariable=True)
        out['added'].append(name)
    else:
        out['kept'].append(name)
    f = line.get_editor_property('font')
    f.set_editor_property('size', size)
    t.set_editor_property('font', f)
    t.set_text(unreal.Text(''))
    t.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED)
f = line.get_editor_property('font'); f.set_editor_property('size', SIZES['FontMedium']); line.set_editor_property('font', f)
panel = find('Panel')
out['panel'] = str(await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=panel, bIsVariable=True))[:80] if panel else 'NO PANEL'
out['panel_color'] = str(panel.get_editor_property('brush_color')) if panel else ''
c = await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
out['compile'] = str(c)[:200]
json.dumps(out)
