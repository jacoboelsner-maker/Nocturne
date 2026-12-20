"""Dry run of tools/unreal/import_story.py against a stand-in for the editor.

    python -m unittest tests.test_story_import

This proves the script's own logic (what it reads, which assets it asks for,
what it reports, what it refuses to save). It does not prove a single Unreal
call: that needs the editor, on Jacob's PC.
"""
from __future__ import annotations

import csv
import importlib
import io
import json
import unittest
from unittest import mock

from tools import story
from tools.story import build

SCRIPT = story.ROOT / "tools" / "unreal" / "import_story.py"
EXAMPLE = "/Game/InspectionSystemPro/ExampleContent/Data/Documents/DA_ExampleDocument_DanielsLetter_ReaderOnly"
EV, ST = "/Game/Nocturne/Data/Evidence/", "/Game/Nocturne/Data/Story/"


class FakeAsset:
    def __init__(self, path, **props):
        self.path, self.props, self.rows = path, dict(props), []

    def set_editor_property(self, key, value):
        self.props[key] = value

    def get_editor_property(self, key):
        return self.props[key]


class FakeUnreal:
    """Only what the script uses. structs: struct name -> the fields it has.
    locked: asset paths whose save fails. bad_fill: tables whose import fails."""

    def __init__(self, structs, locked=(), bad_fill=(), example=True):
        self.assets, self.struct_fields, self.saved, self.duplicated = {}, {}, [], []
        if example:
            self.assets[EXAMPLE] = FakeAsset(EXAMPLE, document_material="example paper")
        for name, fields in structs.items():
            self.assets[ST + "Structs/" + name] = FakeAsset(ST + "Structs/" + name)
            self.struct_fields[ST + "Structs/" + name] = fields
        u = self

        class EditorAssetLibrary:
            does_asset_exist = staticmethod(lambda p: p in u.assets)

            @staticmethod
            def save_asset(p):
                if p in locked:
                    return False
                u.saved.append(p)
                return True

            @staticmethod
            def duplicate_asset(src, dst):
                u.duplicated.append(dst)
                u.assets[dst] = FakeAsset(dst, **u.assets[src].props)

        class AssetTools:
            def create_asset(self, name, folder, cls, factory):
                a = FakeAsset(folder + "/" + name)
                a.struct = factory.props["struct"]
                u.assets[a.path] = a
                return a

        class DataTableFunctionLibrary:
            @staticmethod
            def fill_data_table_from_csv_file(dt, path):
                if dt.path.rsplit("/", 1)[1] in bad_fill:
                    dt.rows = []
                    return False
                with open(path, encoding="utf8", newline="") as f:
                    dt.rows = list(csv.reader(f))[1:]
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


def run(structs, fake=None, **extra):
    fake = fake or FakeUnreal(structs)
    body, last = SCRIPT.read_text(encoding="utf8").rstrip().rsplit("\n", 1)
    env = {"unreal": fake, "REPO": str(story.ROOT), **extra}
    exec(compile(body, str(SCRIPT), "exec"), env)
    return json.loads(eval(last, env)), fake


ALL = {struct: [n for n, _ in fields] for struct, fields in build.SCHEMA.values()}
DOCS = [i for i in story.evidence() if i["kind"] == "document"]
# Row counts worked out from the JSON, not from the CSV the script reads.
CANON_ROWS = {
    "DT_Evidence": len(story.evidence()),
    "DT_EvidencePages": sum(len(i.get("pages", [])) for i in story.evidence()),
    "DT_AskAbout": sum(len(i["ask"]) for i in story.evidence()),
    "DT_Ambient": len(story.load("ambient")["lines"]),
    "DT_UIText": len(story.load("ui_text")["strings"]),
    "DT_SoundCaptions": len(story.load("ui_text")["sound_captions"]["captions"]),
    "DT_Scenes": sum(1 for s in story.load("scenes")["scenes"] if s.get("status") != "proposed"),
}


class ImportStory(unittest.TestCase):
    def test_schema_is_the_csv_headers(self):
        tables = build.tables()
        self.assertEqual({t + ".csv" for t in build.SCHEMA}, set(tables))
        for table, (_, fields) in build.SCHEMA.items():
            header = next(csv.reader(io.StringIO(tables[table + ".csv"])))
            self.assertEqual(header[1:], [n for n, _ in fields], table)
            self.assertTrue(all(t in ("String", "Text", "Integer", "Boolean") for _, t in fields))

    def test_with_no_structs_it_asks_for_them_and_still_makes_the_documents(self):
        out, fake = run({})
        self.assertFalse(out["ok"])
        self.assertEqual(out["errors"], [])
        self.assertEqual(sorted(n["struct"].rsplit("/", 1)[1] for n in out["needs"]), sorted(ALL), "each struct once")
        self.assertEqual(out["tables"], {})
        self.assertEqual(set(out["documents"]), {i["id"] for i in DOCS})
        self.assertEqual(len(DOCS), 12)             # nine clues and the three pieces of readable dressing (D36)
        for i in DOCS:
            d = out["documents"][i["id"]]
            self.assertTrue(d["saved"] and d["new"])
            self.assertIn(d["asset"], fake.saved)
            self.assertEqual((d["title"], d["pages"]), (i["title"], len(i["pages"])))
        self.assertEqual(out["documents"]["C01"]["asset"], EV + "DA_C01_Programme")
        self.assertIn("Be in the front row.", fake.assets[EV + "DA_C13"].props["text"][0])
        self.assertIn("NOCTURNE", fake.assets[EV + "DA_D03_Proof"].props["text"][0])

    def test_with_the_structs_every_table_is_filled_and_saved(self):
        out, fake = run(ALL)
        self.assertTrue(out["ok"], out)
        self.assertEqual(set(out["tables"]), set(build.SCHEMA))
        for table, rows in CANON_ROWS.items():
            self.assertEqual(out["tables"][table]["rows"], rows, table)
        for table in build.SCHEMA:
            self.assertTrue(out["tables"][table]["saved"])
            self.assertIn(ST + table, fake.saved)

    def test_proposed_text_reaches_no_table_unless_asked(self):
        """Nothing is marked proposed since D36, so the switch is tried on a copy of the data
        with one item, one scene and one beat marked."""
        ev, sc = json.loads(json.dumps(story.load("evidence"))), json.loads(json.dumps(story.load("scenes")))
        next(i for i in ev["items"] if i["id"] == "D01")["status"] = "proposed"
        next(s for s in sc["scenes"] if s["id"] == "ENDING_SILENCE")["status"] = "proposed"
        next(b for s in sc["scenes"] for b in s["beats"] if b["id"] == "OPEN_030")["status"] = "proposed"
        real = story.load
        fake_load = lambda name: {"evidence": ev, "scenes": sc}.get(name) or real(name)
        # The script reloads both modules, so the stand-in data is put in through the reload.
        real_reload = importlib.reload

        def reload(module):
            module = real_reload(module)
            module.load = fake_load
            if module.__name__ == "tools.story.build":
                module.outputs = lambda: {}             # the committed files are the real data's, not this copy's
            return module
        try:
            with mock.patch("importlib.reload", reload):
                out, fake = run(ALL)
                everything = json.dumps([a.rows for a in fake.assets.values()])
                for gone in ("D01", "OPEN_030", "SILENT_020"):
                    self.assertNotIn(gone, everything)
                self.assertNotIn("D01", out["documents"])
                self.assertIn("D02", out["documents"])
                out, fake = run(ALL, INCLUDE_PROPOSED=True)
                everything = json.dumps([a.rows for a in fake.assets.values()])
                self.assertIn("D01", out["documents"])
                self.assertIn("OPEN_030", everything)
                self.assertEqual(out["tables"]["DT_Evidence"]["rows"], len(ev["items"]))
        finally:
            real_reload(story), real_reload(build)

    def test_a_struct_missing_a_field_is_reported_not_saved(self):
        broken = dict(ALL, S_StoryAmbient=[f for f in ALL["S_StoryAmbient"] if f != "Text"])
        out, fake = run(broken)
        self.assertFalse(out["ok"])
        r = out["tables"]["DT_Ambient"]
        self.assertEqual((r["missing_fields"], r["saved"], r["left_changed_in_memory"]), (["Text"], False, True))
        self.assertNotIn(ST + "DT_Ambient", fake.saved)
        self.assertTrue(any("DT_Ambient" in e and "NOT saved" in e for e in out["errors"]))

    def test_a_failed_import_is_reported_not_saved(self):
        out, fake = run(ALL, fake=FakeUnreal(ALL, bad_fill=("DT_UIText",)))
        self.assertFalse(out["ok"])
        self.assertFalse(out["tables"]["DT_UIText"]["filled"])
        self.assertNotIn(ST + "DT_UIText", fake.saved)
        self.assertIn(ST + "DT_Ambient", fake.saved)

    def test_a_save_that_fails_is_an_error(self):
        out, _ = run(ALL, fake=FakeUnreal(ALL, locked=(EV + "DA_C13", ST + "DT_Scenes")))
        self.assertFalse(out["ok"])
        self.assertFalse(out["documents"]["C13"]["saved"])
        self.assertFalse(out["tables"]["DT_Scenes"]["saved"])
        self.assertEqual(sum("locked" in e for e in out["errors"]), 2)

    def test_stale_files_stop_everything(self):
        real = build.outputs()
        first = next(iter(real))
        with mock.patch.object(build, "outputs", lambda: {**real, first: "changed"}), \
                mock.patch("importlib.reload", lambda m: m):
            out, fake = run(ALL)
        self.assertFalse(out["ok"])
        self.assertIn("Nothing was imported", out["errors"][0])
        self.assertEqual((out["documents"], out["tables"], fake.saved, fake.duplicated), ({}, {}, [], []))

    def test_running_again_keeps_what_is_there(self):
        fake = FakeUnreal(ALL)
        fake.assets[EV + "DA_C01_Programme"] = FakeAsset(EV + "DA_C01_Programme", document_material="the printed programme")
        run(ALL, fake=fake)
        out, fake = run(ALL, fake=fake)
        self.assertTrue(out["ok"])
        self.assertNotIn(EV + "DA_C01_Programme", fake.duplicated, "an existing asset is updated, never replaced")
        self.assertEqual(fake.assets[EV + "DA_C01_Programme"].props["document_material"], "the printed programme")
        self.assertEqual(len(fake.duplicated), len(DOCS) - 1, "the second run duplicates nothing")
        self.assertFalse(any(d["new"] for d in out["documents"].values()))

    def test_without_the_inspection_plugin_it_says_so(self):
        out, fake = run(ALL, fake=FakeUnreal(ALL, example=False))
        self.assertFalse(out["ok"])
        self.assertIn("setup_inspection.py", out["errors"][0])
        self.assertEqual(out["documents"], {})


if __name__ == "__main__":
    unittest.main()
