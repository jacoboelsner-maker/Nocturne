# M2: the interview UI. A dark panel at the bottom: suspect name, the suspect's line,
# a text box where the player types in their own words, and a one-line hint.
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
PATH = '/Game/Nocturne/UI/WBP_Interview'
if unreal.EditorAssetLibrary.does_asset_exist(PATH):
    unreal.EditorAssetLibrary.delete_asset(PATH)
wbp = await call_tool(W + 'CreateWidgetBlueprint', folderPath='/Game/Nocturne/UI', assetName='WBP_Interview', parentClass=unreal.UserWidget)
wbp = unreal.load_asset(PATH)

async def add(cls, name, parent=None):
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=cls, widgetDisplayName=name, parentWidget=parent)
    return r

root = await add(unreal.CanvasPanel, 'Root')
root_w = unreal.load_object(None, root['widget']['refPath'])
panel = await add(unreal.Border, 'Panel', root_w)
panel_w = unreal.load_object(None, panel['widget']['refPath'])
vb = await add(unreal.VerticalBox, 'Stack', panel_w)
vb_w = unreal.load_object(None, vb['widget']['refPath'])
notes = await add(unreal.TextBlock, 'Notes', vb_w)
name = await add(unreal.TextBlock, 'SuspectName', vb_w)
line = await add(unreal.TextBlock, 'SuspectLine', vb_w)
inp = await add(unreal.EditableTextBox, 'PlayerInput', vb_w)
unreal.load_object(None, inp['refPath'] if isinstance(inp, dict) else inp.get_path_name()).set_editor_property('clear_keyboard_focus_on_commit', False)   # Enter must leave the cursor in the box
hint = await add(unreal.TextBlock, 'Hint', vb_w)

# Panel: anchored bottom-centre, 1100 x 260, 40 px above the bottom edge
slot = unreal.load_object(None, panel['slot']['refPath'])
slot.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(0.5, 1.0), maximum=unreal.Vector2D(0.5, 1.0)))
slot.set_alignment(unreal.Vector2D(0.5, 1.0))
slot.set_position(unreal.Vector2D(0, -40))
slot.set_size(unreal.Vector2D(1100, 300))
pw = unreal.load_object(None, panel['widget']['refPath'])
pw.set_brush_color(unreal.LinearColor(0.02, 0.02, 0.04, 0.78))
pw.set_padding(unreal.Margin(32, 22, 32, 22))

def text(info, s, size, color, wrap=False):
    t = unreal.load_object(None, info['widget']['refPath'])
    t.set_text(unreal.Text(s))
    f = t.get_editor_property('font')
    f.set_editor_property('size', size)
    t.set_editor_property('font', f)
    t.set_color_and_opacity(unreal.SlateColor(color))
    if wrap:
        t.set_editor_property('auto_wrap_text', True)
    return t

text(notes, '', 13, unreal.LinearColor(0.95, 0.82, 0.45, 1), wrap=True)
text(name, 'Suspect', 16, unreal.LinearColor(0.95, 0.64, 0.23, 1))
text(line, '...', 22, unreal.LinearColor(0.96, 0.94, 0.9, 1), wrap=True)
text(hint, 'Type a question and press Enter.  Esc to leave.', 13, unreal.LinearColor(0.7, 0.7, 0.75, 1))
box = unreal.load_object(None, inp['widget']['refPath'])
box.set_editor_property('hint_text', unreal.Text('Ask in your own words...'))
for info, pad in ((line, (0, 10, 0, 16)), (inp, (0, 0, 0, 8))):
    s = unreal.load_object(None, info['slot']['refPath'])
    s.set_padding(unreal.Margin(*pad))

for info in (notes, name, line, inp):
    await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=unreal.load_object(None, info['widget']['refPath']), bIsVariable=True)

await call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName='OnTextCommitted', propertyName='PlayerInput', propertyClass=unreal.EditableTextBox)
r = await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
str(r)
