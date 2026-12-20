"""Dry run of tools/unreal/import_story.py against a stand-in for the editor.

    python -m unittest tests.test_story_import

This proves the script's own logic (what it reads, which assets it asks for,
what it reports). It does not prove a single Unreal call: that needs the
editor, on Jacob's PC.
"""
from __future__ import annotations

import csv
import json
import unittest

from tools import story
from tools.story import build

SCRIPT = story.ROOT / "tools" / "unreal" / "import_story.py"


class FakeAsset:
    def __init__(self, path):
        self.path, self.props, self.rows = path, {}, []

    def set_editor_property(self, key, value):
        self.props[key] = value


class FakeUnreal:
    """Only what the script uses. `structs`: struct name -> field names it has."""

    def __init__(self, structs):
        self.assets = {"/Game/InspectionSystemPro/ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly": FakeAsset("src")}
        self.struct_fields = {}
        for name, fields in structs.items():
            path = "/Game/Nocturne/Data/Story/Structs/" + name
            self.assets[path] = FakeAsset(path)
            self.struct_fields[path] = fields
        self.saved = []
        u = self

        class EditorAssetLibrary:
            does_asset_exist = staticmethod(lambda p: p in u.assets)
            save_asset = staticmethod(lambda p: u.saved.append(p))

            @staticmethod
            def duplicate_asset(src, dst):
                u.assets[dst] = FakeAsset(dst)

        class AssetTools:
            def create_asset(self, name, folder, cls, factory):
                a = FakeAsset(folder + "/" + name)
                a.struct = factory.props["struct"]
                u.assets[a.path] = a
                return a

        class DataTableFunctionLibrary:
            @staticmethod
            def fill_data_table_from_csv_file(dt, path):
                with open(path, encoding="utf8", newline="") as f:
                    rows = list(csv.reader(f))
                dt.header, dt.rows = rows[0][1:], rows[1:]
                return True

            get_data_table_row_names = staticmethod(lambda dt: [r[0] for r in dt.rows])

            @staticmethod
            def get_data_table_column_as_string(dt, name):
                return [r[0] for r in dt.rows] if name in u.struct_fields[dt.struct.path] else []

        self.EditorAssetLibrary, self.DataTableFunctionLibrary = EditorAssetLibrary, DataTableFunctionLibrary
        self.AssetToolsHelpers = type("H", (), {"get_asset_tools": staticmethod(lambda: AssetTools())})
        self.DataTableFactory = lambda: FakeAsset("factory")
        self.DataTable, self.Text = object, str
        self.load_asset = lambda p: u.assets.get(p)


def run(structs, **extra):
    fake = FakeUnreal(structs)
    code = SCRIPT.read_text(encoding="utf8")
    body, last = code.rstrip().rsplit("\n", 1)
    env = {"unreal": fake, "REPO": str(story.ROOT), **extra}
    exec(compile(body, str(SCRIPT), "exec"), env)
    return json.loads(eval(last, env)), fake


ALL = {struct: [n for n, _ in fields] for struct, fields in build.SCHEMA.values()}


class ImportStory(unittest.TestCase):
    def test_schema_is_the_csv_headers(self):
        tables = build.tables()
        self.assertEqual({t + ".csv" for t in build.SCHEMA}, set(tables))
        for table, (_, fields) in build.SCHEMA.items():
            header = next(csv.reader(tables[table + ".csv"].splitlines()))
            self.assertEqual(header[1:], [n for n, _ in fields], table)
            self.assertTrue(all(t in ("String", "Text", "Integer", "Boolean") for _, t in fields))

    def test_with_no_structs_it_asks_for_them_and_still_makes_the_documents(self):
        out, fake = run({})
        self.assertFalse(out["ok"])
        self.assertEqual(out["errors"], [])
        self.assertEqual({n["struct"].rsplit("/", 1)[1] for n in out["needs"]}, set(ALL))
        self.assertEqual(out["tables"], {})
        docs = [i for i in story.evidence() if i["kind"] == "document"]
        self.assertEqual(set(out["documents"]), {i["id"] for i in docs})
        self.assertEqual(out["documents"]["C01"]["asset"], "/Game/Nocturne/Data/Evidence/DA_C01_Programme")
        c13 = fake.assets["/Game/Nocturne/Data/Evidence/DA_C13"]
        self.assertEqual(c13.props["title"], "Arturo's letter to Lucia")
        self.assertIn("Be in the front row.", c13.props["text"][0])
        self.assertNotIn("D01", out["documents"], "proposed dressing stays out by default")

    def test_with_the_structs_every_table_is_filled_and_saved(self):
        out, fake = run(ALL)
        self.assertTrue(out["ok"], out)
        for table in build.SCHEMA:
            r = out["tables"][table]
            self.assertEqual(r["rows"], r["expected"], table)
            self.assertIn("/Game/Nocturne/Data/Story/" + table, fake.saved)

    def test_a_struct_missing_a_field_is_reported_not_saved(self):
        broken = dict(ALL, S_StoryAmbient=[f for f in ALL["S_StoryAmbient"] if f != "Text"])
        out, fake = run(broken)
        self.assertFalse(out["ok"])
        self.assertEqual(out["tables"]["DT_Ambient"]["missing_fields"], ["Text"])
        self.assertNotIn("/Game/Nocturne/Data/Story/DT_Ambient", fake.saved)

    def test_proposed_dressing_only_when_asked(self):
        out, _ = run({}, INCLUDE_PROPOSED=True)
        self.assertIn("D01", out["documents"])


if __name__ == "__main__":
    unittest.main()
