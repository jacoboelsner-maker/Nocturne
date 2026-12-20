# Story text into the Unreal project (docs/STORY_TEXT.md, data/story/). Run in the Nocturne editor's Python.
# Meant to be safe to run again after any change to data/story/. It writes only under
# /Game/Nocturne/Data/Story and /Game/Nocturne/Data/Evidence. It places no actors and changes no level.
#
#   1. Evidence documents -> Inspection System Pro data assets (title and pages), the way place_evidence.py
#      makes C01 and C02. Props, textures and placement stay with place_evidence.py and the level builder.
#      A new document keeps the example letter's paper material until one of those sets its own.
#   2. Every table in data/story -> a DataTable in /Game/Nocturne/Data/Story.
#
# Text marked proposed is left out of both steps unless INCLUDE_PROPOSED is True. Nothing is marked so since
# DECISIONS.md D40: the dinner menu, the advertisement and the printer's proof (D01 to D03) are imported.
#
# A DataTable needs a row struct. Under D8 (Blueprints only) that is a user-defined struct asset, and as far
# as I know the editor's stock Python cannot add fields to one (to confirm in the editor; the project's own
# struct tool may). So step 2 fills a table only where its struct already exists, and otherwise lists under
# "needs" the exact struct to make first. Then run this again.
#
# String tables: I found no Python call that puts entries into a String Table asset (also to confirm), so
# interface words and sound captions are DataTables keyed by the same ids (DT_UIText, DT_SoundCaptions).
#
# NOT RUN IN THE EDITOR YET. Dry-run only, outside Unreal, against a stand-in (tests/test_story_import.py).
# Watch on the first real run: whether get_data_table_column_as_string finds a Blueprint struct's field by
# the name shown in the editor. If every table reports all fields missing, that is the cause.
# Optional globals before running: REPO (path to this repository; else NOCTURNE_REPO in the environment),
# INCLUDE_PROPOSED (default False).
import csv as _csv
import importlib
import io as _io
import json
import os
import sys
import tempfile

REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'
INCLUDE_PROPOSED = globals().get('INCLUDE_PROPOSED', False)
if REPO not in sys.path:
    sys.path.insert(0, REPO)
import tools.story as story                   # plain Python, no Unreal in it
import tools.story.build as build
story = importlib.reload(story)               # the editor's Python stays alive between runs
build = importlib.reload(build)

I = '/Game/InspectionSystemPro/'
EVIDENCE = '/Game/Nocturne/Data/Evidence/'
STORY = '/Game/Nocturne/Data/Story/'
STRUCTS = STORY + 'Structs/'
# The two assets place_evidence.py already made keep their names.
DA_NAMES = {'C01': 'DA_C01_Programme', 'C02': 'DA_C02_RoleCards',
            'D01': 'DA_D01_Menu', 'D02': 'DA_D02_Advert', 'D03': 'DA_D03_Proof'}       # the names place_dressing.py uses

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
dtl = unreal.DataTableFunctionLibrary
out = {'documents': {}, 'tables': {}, 'needs': [], 'errors': [], 'include_proposed': bool(INCLUDE_PROPOSED)}

# -- 0. the files must be current, or nothing is imported ---------------------------------------------
stale = [p.name for p, text in build.outputs().items() if not p.exists() or p.read_text(encoding='utf8') != text]
if stale:
    out['errors'].append('data/story is out of date (' + ', '.join(stale) + '); run: python -m tools.story.build. Nothing was imported.')

# -- 1. evidence documents -> inspection data assets -----------------------------------------------
src = I + 'ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly'
if not stale and not eal.does_asset_exist(src):
    out['errors'].append('Inspection System Pro example document not found: run setup_inspection.py first')
elif not stale:
    for item in story.evidence(include_proposed=INCLUDE_PROPOSED):
        if item['kind'] != 'document':
            continue
        path = EVIDENCE + DA_NAMES.get(item['id'], 'DA_' + item['id'])
        made = not eal.does_asset_exist(path)
        if made:
            eal.duplicate_asset(src, path)
        da = unreal.load_asset(path)
        if da is None:
            out['errors'].append(item['id'] + ': could not create or load ' + path)
            continue
        want = story.pages(item)
        da.set_editor_property('title', unreal.Text(item['title']))
        da.set_editor_property('text', [unreal.Text(p) for p in want])
        da.set_editor_property('use_sounds', False)
        saved = bool(eal.save_asset(path))
        # Report what the asset holds now, not what was meant to go in.
        title = str(da.get_editor_property('title'))
        pages = len(da.get_editor_property('text'))
        out['documents'][item['id']] = {'asset': path, 'title': title, 'pages': pages, 'new': made, 'saved': saved}
        if not saved:
            out['errors'].append(item['id'] + ': changed but not saved (' + path + '); is the file locked or read-only?')
        if title != item['title'] or pages != len(want):
            out['errors'].append(item['id'] + ': read back does not match what was set')

# -- 2. tables -> DataTables ---------------------------------------------------------------------------
if not stale:
    texts = build.tables(include_proposed=INCLUDE_PROPOSED)
    tmp = tempfile.mkdtemp(prefix='nocturne_story_')
    for table, (struct_name, fields) in build.SCHEMA.items():
        text = texts[table + '.csv']
        csv_path = os.path.join(tmp, table + '.csv')
        with open(csv_path, 'w', encoding='utf8', newline='\n') as f:
            f.write(text)
        rows = list(_csv.reader(_io.StringIO(text)))
        header, want = rows[0][1:], len(rows) - 1
        if header != [name for name, _ in fields]:
            out['errors'].append(table + ': table header and SCHEMA disagree')
            continue
        struct_path = STRUCTS + struct_name
        spec = {'struct': struct_path, 'fields': [{'name': n, 'type': t} for n, t in fields]}

        def need(why):
            if not any(n['struct'] == struct_path for n in out['needs']):
                out['needs'].append(dict(spec, why=why, tables=[t for t, (s, _) in build.SCHEMA.items() if s == struct_name]))

        if not eal.does_asset_exist(struct_path):
            need('struct does not exist')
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
        ok = bool(dtl.fill_data_table_from_csv_file(dt, csv_path))
        got = len(dtl.get_data_table_row_names(dt))
        # Read every column back: a field the struct lacks comes back empty, and the import drops it silently.
        # This catches a missing field. It does not catch a field of the wrong type.
        missing = [n for n, _ in fields if len(dtl.get_data_table_column_as_string(dt, n)) != got]
        result = {'asset': dt_path, 'rows': got, 'expected': want, 'filled': ok}
        if not ok or got != want or missing:
            # The table in memory now holds a bad import. It is not saved here; say so, so nobody saves it by hand.
            result.update(missing_fields=missing, saved=False, left_changed_in_memory=True)
            out['errors'].append(table + ': import did not match and was NOT saved. Do not use Save All: close the editor '
                                 'without saving this table, or fix the struct and run again.')
            need('struct exists but the import did not match: check its fields')
        else:
            result['saved'] = bool(eal.save_asset(dt_path))
            if not result['saved']:
                out['errors'].append(table + ': filled but not saved; is the file locked or read-only?')
        out['tables'][table] = result

out['ok'] = (not out['errors'] and not out['needs'] and bool(out['documents'])
             and len(out['tables']) == len(build.SCHEMA))
json.dumps(out)
