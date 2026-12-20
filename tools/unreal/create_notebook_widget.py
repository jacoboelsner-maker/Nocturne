# M4: the notebook (Gather). Always on screen: a small line at the top right that names a new
# entry for a few seconds, and a panel the player opens with Tab to read everything gathered.
# It only shows what the suspect brain holds; the player never types notes. Idempotent.
import json
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_Notebook'
if unreal.EditorAssetLibrary.does_asset_exist(PATH):
    unreal.EditorAssetLibrary.delete_asset(PATH)
await call_tool(W + 'CreateWidgetBlueprint', folderPath='/Game/Nocturne/UI', assetName='WBP_Notebook', parentClass=unreal.UserWidget)
wbp = unreal.load_asset(PATH)

async def add(cls, name, parent=None):
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=cls, widgetDisplayName=name, parentWidget=parent)
    return r, unreal.load_object(None, r['widget']['refPath'])

def style(t, s, size, color, wrap=True):
    t.set_text(unreal.Text(s))
    f = t.get_editor_property('font'); f.set_editor_property('size', size); t.set_editor_property('font', f)
    t.set_color_and_opacity(unreal.SlateColor(color))
    t.set_editor_property('auto_wrap_text', wrap)

root_i, root = await add(unreal.CanvasPanel, 'Root')
root.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
toast_i, toast = await add(unreal.TextBlock, 'Toast', root)
s = unreal.load_object(None, toast_i['slot']['refPath'])
s.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(1, 0), maximum=unreal.Vector2D(1, 0)))
s.set_alignment(unreal.Vector2D(1, 0)); s.set_position(unreal.Vector2D(-40, 36)); s.set_size(unreal.Vector2D(620, 60))
style(toast, '', 16, unreal.LinearColor(0.95, 0.82, 0.45, 1))
toast.set_editor_property('justification', unreal.TextJustify.RIGHT)
panel_i, panel = await add(unreal.Border, 'Panel', root)
s = unreal.load_object(None, panel_i['slot']['refPath'])
s.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(1, 0), maximum=unreal.Vector2D(1, 1)))
s.set_alignment(unreal.Vector2D(1, 0)); s.set_offsets(unreal.Margin(-40, 90, 560, 60))
panel.set_brush_color(unreal.LinearColor(0.93, 0.89, 0.8, 0.96))          # paper
panel.set_padding(unreal.Margin(34, 28, 34, 28))
panel.set_visibility(unreal.SlateVisibility.COLLAPSED)
stack_i, stack = await add(unreal.VerticalBox, 'Stack', panel)
INK = unreal.LinearColor(0.03, 0.04, 0.12, 1)
i, t = await add(unreal.TextBlock, 'Title', stack); style(t, 'Notebook', 24, INK)
i, t = await add(unreal.TextBlock, 'Sub', stack); style(t, 'Tab closes it. It writes itself.', 11, unreal.LinearColor(0.25, 0.25, 0.3, 1))
unreal.load_object(None, i['slot']['refPath']).set_padding(unreal.Margin(0, 2, 0, 16))
scroll_i, scroll = await add(unreal.ScrollBox, 'Scroll', stack)
sl = unreal.load_object(None, scroll_i['slot']['refPath'])
sz = unreal.SlateChildSize(); sz.set_editor_property('size_rule', unreal.SlateSizeRule.FILL); sz.set_editor_property('value', 1.0)
sl.set_size(sz)
body_i, body = await add(unreal.TextBlock, 'Body', scroll); style(body, '', 14, INK)

for w in (toast, panel, body):
    await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=w, bIsVariable=True)
out = {'compile': str(await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp))}
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
json.dumps(out)