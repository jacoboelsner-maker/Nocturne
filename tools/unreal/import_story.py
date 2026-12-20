# Story text into the Unreal project (docs/STORY_TEXT.md, data/story/). Run in the Nocturne editor's Python.
# Idempotent: run it again after any change to data/story/. It touches only /Game/Nocturne/Data/Story and
# /Game/Nocturne/Data/Evidence. It places no actors and changes no level.
#
#   1. Evidence documents -> Inspection System Pro data assets (title and pages), the way place_evidence.py
#      makes C01 and C02. Props, textures and placement stay with place_evidence.py and the level builder.
#   2. Every CSV in data/story/csv -> a DataTable in /Game/Nocturne/Data/Story.
#
# A DataTable needs a row struct. Under D8 (Blueprints only) that is a user-defined struct asset, and the
# editor's Python cannot add fields to one. So step 2 makes the nine tables only where the struct already
# exists with the right fields, and otherwise lists, under "needs", the exact struct to make first (with the
# editor's struct tool or by hand: Content Browser > Blueprints > Structure). Then run this again.
#
# String tables: the editor's Python can create a String Table asset but has no call to put entries in one,
# so interface words and sound captions are DataTables keyed by the same ids (DT_UIText, DT_SoundCaptions).
#
# NOT RUN IN THE EDITOR YET. Written and dry-run outside Unreal against a stand-in (tests/test_story_import.py).
# Optional globals before running: REPO (path to this repository), INCLUDE_PROPOSED (default False).
import csv
import json
import os
import sys

REPO = globals().get('REPO', r'C:\Users\jacob\nocturne')
INCLUDE_PROPOSED = globals().get('INCLUDE_PROPOSED', False)
if REPO not in sys.path:
    sys.path.insert(0, REPO)
from tools import story                      # plain Python, no Unreal in it
from tools.story import build

I = '/Game/InspectionSystemPro/'
EVIDENCE = '/Game/Nocturne/Data/Evidence/'
STORY = '/Game/Nocturne/Data/Story/'
STRUCTS = STORY + 'Structs/'
# The two assets place_evidence.py already made keep their names.
DA_NAMES = {'C01': 'DA_C01_Programme', 'C02': 'DA_C02_RoleCards'}

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
dtl = unreal.DataTableFunctionLibrary
out = {'documents': {}, 'tables': {}, 'needs': [], 'errors': []}

# -- 0. the files must be current ------------------------------------------------------------------
stale = [str(p) for p, text in build.outputs().items() if not p.exists() or p.read_text(encoding='utf8') != text]
if stale:
    out['errors'].append('data/story/csv is out of date; run: python -m tools.story.build')

# -- 1. evidence documents -> inspection data assets -----------------------------------------------
src = I + 'ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly'
if not eal.does_asset_exist(src):
    out['errors'].append('Inspection System Pro example document not found: run setup_inspection.py first')
else:
    for item in story.evidence(include_proposed=INCLUDE_PROPOSED):
        if item['kind'] != 'document':
            continue
        name = DA_NAMES.get(item['id'], 'DA_' + item['id'])
        path = EVIDENCE + name
        made = not eal.does_asset_exist(path)
        if made:
            eal.duplicate_asset(src, path)
        da = unreal.load_asset(path)
        da.set_editor_property('title', unreal.Text(item['title']))
        da.set_editor_property('text', [unreal.Text(p) for p in story.pages(item)])
        da.set_editor_property('use_sounds', False)
        eal.save_asset(path)
        out['documents'][item['id']] = {'asset': path, 'pages': len(item['pages']), 'new': made}

# -- 2. CSVs -> DataTables ---------------------------------------------------------------------------
csv_dir = os.path.join(REPO, 'data', 'story', 'csv')
for table, (struct_name, fields) in build.SCHEMA.items():
    csv_path = os.path.join(csv_dir, table + '.csv')
    with open(csv_path, encoding='utf8', newline='') as f:
        rows = list(csv.reader(f))
    header, want = rows[0][1:], len(rows) - 1
    if header != [name for name, _ in fields]:
        out['errors'].append(table + ': CSV header and SCHEMA disagree')
        continue
    struct_path = STRUCTS + struct_name
    spec = {'struct': struct_path, 'fields': [{'name': n, 'type': t} for n, t in fields], 'for': table}
    if not eal.does_asset_exist(struct_path):
        if not any(n['struct'] == struct_path for n in out['needs']):
            out['needs'].append(dict(spec, why='struct does not exist'))
        continue
    struct = unreal.load_asset(struct_path)
    dt_path = STORY + table
    if not eal.does_asset_exist(dt_path):
        factory = unreal.DataTableFactory()
        factory.set_editor_property('struct', struct)
        at.create_asset(table, STORY.rstrip('/'), unreal.DataTable, factory)
    dt = unreal.load_asset(dt_path)
    if dt is None:
        out['errors'].append(table + ': could not create the DataTable')
        continue
    ok = dtl.fill_data_table_from_csv_file(dt, csv_path)
    got = len(dtl.get_data_table_row_names(dt))
    # Read every column back: a field the struct lacks comes back empty, and the CSV import drops it silently.
    missing = [n for n, _ in fields if len(dtl.get_data_table_column_as_string(dt, n)) != got]
    result = {'asset': dt_path, 'rows': got, 'expected': want, 'filled': bool(ok)}
    if not ok or got != want or missing:
        result['missing_fields'] = missing
        out['needs'].append(dict(spec, why='struct exists but the import did not match: check its fields'))
    else:
        eal.save_asset(dt_path)
    out['tables'][table] = result

out['ok'] = not out['errors'] and not out['needs']
json.dumps(out)
