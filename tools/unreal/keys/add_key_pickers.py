# Key remapping, editor step 2 of 3 (docs/KEYS.md section 3). Gives every row of the Settings screen's Keys list its
# Change button: an InputKeySelector named KeyPick_<action>, made from tools/unreal/ui/screens.json (layout.key_pick),
# placed after the row's value and made a variable, with OnKeySelected and OnIsSelectingKeyChanged bound. A row that
# already has its button is restyled, not doubled. Nothing is removed. Run through unreal-mcp execute_python, after
# python tools\unreal\ui\layout.py (which writes screens.json). Then apply_keys.ps1 writes the screen's graph.
import json, os, sys
REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
sys.path.insert(0, REPO + r'\tools\unreal\ui')
import importlib, umg
importlib.reload(umg)
W = umg.W
PATH = '/Game/Nocturne/UI/WBP_Settings'
ui = umg.Ui(call_tool)
screen = umg.load('screens.json')['screens']['WBP_Settings']
def walk(node):
    yield node
    for kid in node.get('children', []):
        yield from walk(kid)
picks = [w for w in walk(screen['tree']) if w['type'] == 'InputKeySelector']
wbp = unreal.load_asset(PATH)
find = lambda name: unreal.find_object(None, '%s.WBP_Settings:WidgetTree.%s' % (PATH, name))
out = {'added': [], 'restyled': [], 'no_row': [], 'events': {}}
for spec in picks:
    action = spec['name'][len('KeyPick_'):]
    row = find('Row_key_' + action)
    if row is None:
        out['no_row'].append(action)        # the Keys list on this screen is older than this script: rebuild WBP_Settings
        continue
    w = find(spec['name'])
    if w is None:
        variables = []
        w = await ui.node(wbp, spec, row, variables)
        await call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=w, bIsVariable=True)
        out['added'].append(spec['name'])
    else:
        ui.key_pick(w, spec)
        out['restyled'].append(spec['name'])
    for event in ('OnKeySelected', 'OnIsSelectingKeyChanged'):
        r = await call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName=event, propertyName=spec['name'],
                            propertyClass=unreal.InputKeySelector)
        out['events'][spec['name'] + '.' + event] = str(r)[:60]
c = await call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
if 'error' not in str(c).lower():
    unreal.EditorAssetLibrary.save_loaded_asset(wbp)
out['compile'] = str(c)[:200]
out['skipped'] = ui.skipped
json.dumps(out, indent=1)
