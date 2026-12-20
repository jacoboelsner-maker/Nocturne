# M4: the key screen (D13). The player picks an AI service and pastes their own key; the game
# tests it and stores it in Windows Credential Manager through the suspect brain. Idempotent:
# deletes and rebuilds WBP_KeySetup. Graph logic is in wbp_keysetup.dsl.
import json
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_KeySetup'
if unreal.EditorAssetLibrary.does_asset_exist(PATH):
    unreal.EditorAssetLibrary.delete_asset(PATH)
await call_tool(W + 'CreateWidgetBlueprint', folderPath='/Game/Nocturne/UI', assetName='WBP_KeySetup', parentClass=unreal.UserWidget)
wbp = unreal.load_asset(PATH)

async def add(cls, name, parent=None):
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=cls, widgetDisplayName=name, parentWidget=parent)
    return r, unreal.load_object(None, r['widget']['refPath'])

AMBER = unreal.LinearColor(0.95, 0.64, 0.23, 1)
CREAM = unreal.LinearColor(0.96, 0.94, 0.9, 1)
GREY = unreal.LinearColor(0.7, 0.7, 0.75, 1)

def style(t, s, size, color, wrap=True):
    t.set_text(unreal.Text(s))
    f = t.get_editor_property('font'); f.set_editor_property('size', size); t.set_editor_property('font', f)
    t.set_color_and_opacity(unreal.SlateColor(color))
    t.set_editor_property('auto_wrap_text', wrap)

def pad(info, l, t, r, b):
    unreal.load_object(None, info['slot']['refPath']).set_padding(unreal.Margin(l, t, r, b))

root_i, root = await add(unreal.CanvasPanel, 'Root')
shade_i, shade = await add(unreal.Border, 'Shade', root)
s = unreal.load_object(None, shade_i['slot']['refPath'])
s.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(0, 0), maximum=unreal.Vector2D(1, 1)))
s.set_offsets(unreal.Margin(0, 0, 0, 0))
shade.set_brush_color(unreal.LinearColor(0.0, 0.0, 0.01, 0.6))
panel_i, panel = await add(unreal.Border, 'Panel', root)
s = unreal.load_object(None, panel_i['slot']['refPath'])
s.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(0.5, 0.5), maximum=unreal.Vector2D(0.5, 0.5)))
s.set_alignment(unreal.Vector2D(0.5, 0.5))
s.set_position(unreal.Vector2D(0, 0))
s.set_size(unreal.Vector2D(820, 520))
panel.set_brush_color(unreal.LinearColor(0.02, 0.02, 0.04, 0.94))
panel.set_padding(unreal.Margin(40, 30, 40, 30))
stack_i, stack = await add(unreal.VerticalBox, 'Stack', panel)

i, t = await add(unreal.TextBlock, 'Heading', stack); style(t, 'Who gives the suspects their voices?', 24, AMBER)
i, t = await add(unreal.TextBlock, 'Intro', stack); pad(i, 0, 8, 0, 18)
style(t, 'Lucia, Nico and Enzo answer through an AI service. Use your own key for one of these. It stays on this PC.', 14, CREAM)
i, t = await add(unreal.TextBlock, 'ServiceLabel', stack); style(t, 'Service', 12, GREY)
svc_i, svc = await add(unreal.ComboBoxString, 'Service', stack); pad(svc_i, 0, 4, 0, 14)
for name in ('Claude', 'OpenAI', 'Grok', 'Gemini'):
    svc.add_option(name)
svc.set_editor_property('default_options', ['Claude', 'OpenAI', 'Grok', 'Gemini'])
svc.set_editor_property('selected_option', 'Claude')
i, t = await add(unreal.TextBlock, 'KeyLabel', stack); style(t, 'Your key (paste it here; it is hidden as you type)', 12, GREY)
key_i, key = await add(unreal.EditableTextBox, 'KeyBox', stack); pad(key_i, 0, 4, 0, 14)
key.set_editor_property('is_password', True)
key.set_editor_property('hint_text', unreal.Text('sk-ant-...   sk-...   xai-...   AIza...'))
row_i, row = await add(unreal.HorizontalBox, 'Buttons', stack)
save_i, save = await add(unreal.Button, 'BtnSave', row)
i, t = await add(unreal.TextBlock, 'BtnSaveText', save); style(t, '  Test and save  ', 15, unreal.LinearColor(0.02, 0.02, 0.04, 1), wrap=False)
close_i, close = await add(unreal.Button, 'BtnClose', row); pad(close_i, 16, 0, 0, 0)
i, t = await add(unreal.TextBlock, 'BtnCloseText', close); style(t, '  Close  ', 15, unreal.LinearColor(0.02, 0.02, 0.04, 1), wrap=False)
status_i, status = await add(unreal.TextBlock, 'Status', stack); pad(status_i, 0, 16, 0, 12)
style(status, '', 14, CREAM)
i, t = await add(unreal.TextBlock, 'SmallPrint', stack)
style(t, 'Your key is stored in Windows Credential Manager on this PC and is sent only to the service you chose. Tip: make a key just for Nocturne and set a monthly limit on their site. The cheaper, faster model is used; a play-through costs a few cents. Gemini has a free allowance. Press F2 in the game to open this again.', 11, GREY)

for w in (svc, key, status, save, close):
    await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=w, bIsVariable=True)
out = {}
for prop in ('BtnSave', 'BtnClose'):
    r = await call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName='OnClicked', propertyName=prop, propertyClass=unreal.Button)
    out[prop] = str(r)[:80]
out['compile'] = str(await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp))
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
json.dumps(out)