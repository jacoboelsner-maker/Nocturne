# UI step 1 of 3. Imports the seven open-licence font files in art/fonts into /Game/Nocturne/UI/Fonts
# and makes a Font asset for each (names in tools/unreal/ui/theme.json). Safe to run again: fonts
# that exist are left alone. If a font cannot be imported by script, the result says how to do
# that one by hand; the other two scripts still work and use the default font until it exists.
import json, os, sys
REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'      # set REPO, or NOCTURNE_REPO in the environment, on another PC
sys.path.insert(0, REPO + r'\tools\unreal\ui')
import importlib, umg
importlib.reload(umg)
ui = umg.Ui(call_tool)
json.dumps(ui.import_fonts(REPO), indent=1)
