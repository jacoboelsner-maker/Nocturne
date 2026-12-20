# UI step 3 of 3. Builds the screens that do not exist yet (title, pause) from
# tools/unreal/ui/screens.json, adds the variables their graphs need, binds their buttons and
# compiles. A screen that already exists is left alone unless REPLACE is True. After it runs,
# write each screen's graph from tools/unreal/ui/graphs/ (the result lists them), then
# bp_detective_ui.dsl onto BP_Detective. docs/UI_SPEC.md section 9 has the order.
import json, os, sys
REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'      # set REPO, or NOCTURNE_REPO in the environment, on another PC
ONLY = None
REPLACE = False
sys.path.insert(0, REPO + r'\tools\unreal\ui')
import importlib, umg
importlib.reload(umg)
ui = umg.Ui(call_tool)
data = umg.load('screens.json')
out = {'screens': [], 'blueprints': []}
for name, screen in data['screens'].items():
    if ONLY is None or name in ONLY:
        out['screens'].append(await ui.build(name, screen, REPLACE))
for path, bp in data['blueprints'].items():
    left = ui.add_variables(unreal.load_asset(path), bp['variables'])
    out['blueprints'].append({'asset': path, 'variables_to_add_by_hand': left, 'then_write_graph': 'tools/unreal/ui/graphs/' + bp['graph']})
out['skipped'] = ui.skipped
json.dumps(out, indent=1)
