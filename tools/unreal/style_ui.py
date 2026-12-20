# UI step 2 of 3. Restyles the screens that already exist (interview, key, notebook, notebook
# row, accusation) to Look A, in place. It finds widgets by name and changes fonts, colours,
# padding and position only: no widget, variable or graph is deleted, so the game works the same
# and only looks different. The look is data: tools/unreal/ui/restyle.json and theme.json
# (edit tools/unreal/ui/layout.py and run it to change them). Safe to run again.
# ONLY = ['WBP_Notebook'] restyles one screen. Commit the project before running (large editor change).
import json, os, sys
REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'      # set REPO, or NOCTURNE_REPO in the environment, on another PC
ONLY = None
sys.path.insert(0, REPO + r'\tools\unreal\ui')
import importlib, umg
importlib.reload(umg)
ui = umg.Ui(call_tool)
out = {'screens': []}
for path, widgets in umg.load('restyle.json').items():
    if ONLY is None or path.rsplit('/', 1)[1] in ONLY:
        out['screens'].append(await ui.restyle(path, widgets))
out['skipped'] = ui.skipped
json.dumps(out, indent=1)
