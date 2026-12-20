# M5: the accusation screen (Accuse). Opened from the notebook. The player picks one of the three,
# says how, when and why in their own words, and the suspect brain judges it. Idempotent: rebuilds.
import json
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_Accuse'
if unreal.EditorAssetLibrary.does_asset_exist(PATH):
    unreal.EditorAssetLibrary.delete_asset(PATH)
await call_tool(W + 'CreateWidgetBlueprint', folderPath='/Game/Nocturne/UI', assetName='WBP_Accuse', parentClass=unreal.UserWidget)
wbp = unreal.load_asset(PATH)
out = {}

async def add(cls, name, parent=None):
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=cls, widgetDisplayName=name, parentWidget=parent)
    return r, unreal.load_object(None, r['widget']['refPath'])

def style(t, s, size, color, wrap=True):
    t.set_text(unreal.Text(s))
    f = t.get_editor_property('font'); f.set_editor_property('size', size); t.set_editor_property('font', f)
    t.set_color_and_opacity(unreal.SlateColor(color))
    t.set_editor_property('auto_wrap_text', wrap)

def pad(info, l, t, r, b):
    unreal.load_object(None, info['slot']['refPath']).set_padding(unreal.Margin(l, t, r, b))

GOLD = unreal.LinearColor(0.95, 0.82, 0.45, 1); WHITE = unreal.LinearColor(0.92, 0.92, 0.9, 1); DARK = unreal.LinearColor(0.05, 0.05, 0.07, 1)
root_i, root = await add(unreal.CanvasPanel, 'Root')
shade_i, shade = await add(unreal.Border, 'Shade', root)
s = unreal.load_object(None, shade_i['slot']['refPath'])
s.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(0, 0), maximum=unreal.Vector2D(1, 1))); s.set_offsets(unreal.Margin(0, 0, 0, 0))
shade.set_brush_color(unreal.LinearColor(0.01, 0.01, 0.03, 0.82))
panel_i, panel = await add(unreal.Border, 'Panel', root)
s = unreal.load_object(None, panel_i['slot']['refPath'])
s.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(0.5, 0.5), maximum=unreal.Vector2D(0.5, 0.5)))
s.set_alignment(unreal.Vector2D(0.5, 0.5)); s.set_position(unreal.Vector2D(0, 0)); s.set_size(unreal.Vector2D(900, 600))
panel.set_brush_color(unreal.LinearColor(0.07, 0.08, 0.14, 0.97)); panel.set_padding(unreal.Margin(44, 36, 44, 36))
stack_i, stack = await add(unreal.VerticalBox, 'Stack', panel)
i, t = await add(unreal.TextBlock, 'Title', stack); style(t, 'Who killed Arturo Vale?', 26, GOLD)
i, sub = await add(unreal.TextBlock, 'Sub', stack); style(sub, 'Name one of the three. Then say how, when and why, in your own words. What is in your notebook is what counts.', 13, WHITE); pad(i, 0, 6, 0, 16)
i, row = await add(unreal.HorizontalBox, 'Names', stack)
made = []
for name, label in (('BtnLucia', 'Lucia Vale'), ('BtnNico', 'Nico Serra'), ('BtnEnzo', 'Enzo Rinaldi')):
    bi, b = await add(unreal.Button, name, row); pad(bi, 0, 0, 12, 0)
    ti, t = await add(unreal.TextBlock, name + 'Label', b); style(t, label, 15, DARK, wrap=False)
    made.append(b)
    out[name] = str(await call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName='OnClicked', propertyName=name, propertyClass=unreal.Button))
i, chosen = await add(unreal.TextBlock, 'Chosen', stack); style(chosen, 'No one named yet.', 14, GOLD); pad(i, 0, 12, 0, 8)
i, sz = await add(unreal.SizeBox, 'ReasonSize', stack); sz.set_height_override(170)
i, reason = await add(unreal.MultiLineEditableTextBox, 'Reason', sz)
reason.set_hint_text(unreal.Text('How did they do it, when, and why?'))
i, brow = await add(unreal.HorizontalBox, 'Buttons', stack); pad(i, 0, 14, 0, 0)
for name, label in (('BtnSubmit', 'Make the accusation'), ('BtnBack', 'Not yet')):
    bi, b = await add(unreal.Button, name, brow); pad(bi, 0, 0, 12, 0)
    ti, t = await add(unreal.TextBlock, name + 'Label', b); style(t, label, 14, DARK, wrap=False)
    made.append(b)
    out[name] = str(await call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName='OnClicked', propertyName=name, propertyClass=unreal.Button))
i, vt = await add(unreal.TextBlock, 'VerdictTitle', stack); style(vt, '', 24, GOLD); pad(i, 0, 18, 0, 4)
i, vx = await add(unreal.TextBlock, 'VerdictText', stack); style(vx, '', 15, WHITE)
for w in made + [chosen, reason, vt, vx, sub]:
    await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=w, bIsVariable=True)
out['compile'] = str(await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp))
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
# left-align the notebook rows while here
rb = unreal.find_object(None, '/Game/Nocturne/UI/WBP_NoteRow.WBP_NoteRow:WidgetTree.RowBox')
if rb and rb.slot:
    rb.slot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
    rb.slot.set_padding(unreal.Margin(2, 4, 2, 6))
    rbp = unreal.load_asset('/Game/Nocturne/UI/WBP_NoteRow')
    await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=rbp); unreal.EditorAssetLibrary.save_loaded_asset(rbp)
json.dumps(out)