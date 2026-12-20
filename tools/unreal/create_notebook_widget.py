# M5: the notebook (Gather and Connect). A line at the top right names a new entry for a few seconds;
# the panel (Tab, or the Notebook button in an interview) lists every entry as a row the player can
# pick. Two picked rows can be connected; one picked row can be shown to the suspect being questioned.
# It only shows what the suspect brain holds; the player never types notes. Rebuilds both widgets.
import json
W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
INK = unreal.LinearColor(0.03, 0.04, 0.12, 1)
out = {}

async def make(name):
    path = '/Game/Nocturne/UI/' + name
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        await call_tool(W + 'CreateWidgetBlueprint', folderPath='/Game/Nocturne/UI', assetName=name, parentClass=unreal.UserWidget)
    return unreal.load_asset(path)

def style(t, s, size, color, wrap=True):
    t.set_text(unreal.Text(s))
    f = t.get_editor_property('font'); f.set_editor_property('size', size); t.set_editor_property('font', f)
    t.set_color_and_opacity(unreal.SlateColor(color))
    t.set_editor_property('auto_wrap_text', wrap)

def fill(slot_info):
    sl = unreal.load_object(None, slot_info['slot']['refPath'])
    sz = unreal.SlateChildSize(); sz.set_editor_property('size_rule', unreal.SlateSizeRule.FILL); sz.set_editor_property('value', 1.0)
    sl.set_size(sz)
    return sl

# ---- one row
row_bp = await make('WBP_NoteRow')
if unreal.find_object(None, '/Game/Nocturne/UI/WBP_NoteRow.WBP_NoteRow:WidgetTree.RowBtn') is None:
    async def addr(cls, name, parent=None):
        r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=row_bp, widgetClass=cls, widgetDisplayName=name, parentWidget=parent)
        return r, unreal.load_object(None, r['widget']['refPath'])
    i, btn = await addr(unreal.Button, 'RowBtn')
    btn.set_background_color(unreal.LinearColor(1, 1, 1, 0.0))
    i, box = await addr(unreal.VerticalBox, 'RowBox', btn)
    i, t1 = await addr(unreal.TextBlock, 'RowTitle', box); style(t1, 'TITLE', 12, INK)
    i, t2 = await addr(unreal.TextBlock, 'RowText', box); style(t2, 'text', 13, INK)
    for w in (btn, t1, t2):
        await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=row_bp, widget=w, bIsVariable=True)
    out['row_click'] = str(await call_tool(W + 'BindToEventProperty', widgetBlueprint=row_bp, eventName='OnClicked', propertyName='RowBtn', propertyClass=unreal.Button))
out['row_compile'] = str(await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=row_bp))
unreal.EditorAssetLibrary.save_loaded_asset(row_bp)

# ---- the notebook
PATH = '/Game/Nocturne/UI/WBP_Notebook'
wbp = await make('WBP_Notebook')
async def add(cls, name, parent=None):
    r = await call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=cls, widgetDisplayName=name, parentWidget=parent)
    return r, unreal.load_object(None, r['widget']['refPath'])
T = PATH + '.WBP_Notebook:WidgetTree.'
if unreal.find_object(None, T + 'List') is None:
    stack = unreal.find_object(None, T + 'Stack')
    scroll = unreal.find_object(None, T + 'Scroll')
    unreal.find_object(None, T + 'Sub').set_text(unreal.Text('It writes itself. Pick two lines to connect them.'))
    i, lst = await add(unreal.VerticalBox, 'List', scroll)
    i, res = await add(unreal.TextBlock, 'Result', stack); style(res, '', 13, unreal.LinearColor(0.45, 0.12, 0.05, 1))
    unreal.load_object(None, i['slot']['refPath']).set_padding(unreal.Margin(0, 10, 0, 6))
    i, bar = await add(unreal.HorizontalBox, 'Bar', stack)
    made = [lst, res]
    for name, label in (('BtnConnect', 'Connect these two'), ('BtnShow', 'Show this to the suspect'), ('BtnAccuse', 'Accuse')):
        i, b = await add(unreal.Button, name, bar)
        unreal.load_object(None, i['slot']['refPath']).set_padding(unreal.Margin(0, 0, 10, 0))
        i, t = await add(unreal.TextBlock, name + 'Label', b); style(t, label, 12, unreal.LinearColor(0.05, 0.05, 0.07, 1), wrap=False)
        made.append(b)
        out[name] = str(await call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName='OnClicked', propertyName=name, propertyClass=unreal.Button))
    for w in made:
        await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=w, bIsVariable=True)
unreal.find_object(None, T + 'Root').set_visibility(unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE)
out['compile'] = str(await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp))
unreal.EditorAssetLibrary.save_loaded_asset(wbp)
json.dumps(out)