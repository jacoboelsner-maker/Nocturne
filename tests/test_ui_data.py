"""Checks on the screens' data and editor scripts that can be made without Unreal
(docs/UI_SPEC.md). They prove the data is consistent and that the scripts run from
top to bottom against a stand-in editor. They do NOT prove the result looks right
in Unreal: that needs the editor on the PC.

    python -m unittest tests.test_ui_data -v
"""
import ast
import asyncio
import importlib
import json
import re
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
UI = ROOT / "tools" / "unreal" / "ui"
sys.path.insert(0, str(UI))
import layout  # noqa: E402

# Which of the PC session's scripts made each existing screen.
MADE_BY = {
    "WBP_Interview": ["create_interview_widget.py", "add_interview_buttons.py", "add_interview_notes.py"],
    "WBP_KeySetup": ["create_key_widget.py"],
    "WBP_Notebook": ["create_notebook_widget.py"],
    "WBP_NoteRow": ["create_notebook_widget.py"],
    "WBP_Accuse": ["create_accuse_widget.py"],
}
# Members my graphs use that the PC session's graphs or the engine define.
KNOWN = {"bp_detective_ui.dsl": {"Notebook", "Request", "OpenKeyScreen", "GetController", "ReceiveBeginPlay", "WatchEvidence", "InspectionCharacter"},
         "wbp_keysetup_ui.dsl": {"BtnClose"}, "wbp_title.dsl": {"Construct"}, "wbp_pause.dsl": set(),
         "wbp_ending.dsl": set(), "wbp_credits.dsl": set(), "wbp_accusation.dsl": set(), "wbp_settings.dsl": {"Construct", "Tick"}, "wbp_notebook_ui.dsl": {"BtnAccuse", "Toggle"}}


# The notebook's first widgets were made by the M4 version of create_notebook_widget.py (commit 8986845);
# today's version of that script adds to them and no longer names them.
EARLIER = {"WBP_Notebook": {"Root", "Toast", "Panel", "Stack", "Title", "Sub", "Scroll", "Body"}}


def quoted_names(files):
    text = "".join((ROOT / "tools" / "unreal" / f).read_text(encoding="utf-8") for f in files)
    names = set(re.findall(r"'([A-Za-z]\w*)'", text))
    return names | {n + "Label" for n in names}


def walk(node):
    yield node
    for kid in node.get("children", []):
        yield from walk(kid)


class Data(unittest.TestCase):
    def test_json_files_are_what_layout_py_writes(self):
        self.assertEqual(json.loads((UI / "theme.json").read_text(encoding="utf-8")), layout.THEME)
        self.assertEqual(json.loads((UI / "screens.json").read_text(encoding="utf-8")), json.loads(json.dumps(layout.build())))
        self.assertEqual(json.loads((UI / "restyle.json").read_text(encoding="utf-8")),
                         {f"{layout.UI}/{k}": v for k, v in json.loads(json.dumps(layout.RESTYLE)).items()})

    def test_every_font_file_is_in_the_repo_with_its_licence(self):
        for file in layout.THEME["fonts"].values():
            self.assertTrue((ROOT / "art" / "fonts" / file).is_file(), file)
        self.assertGreaterEqual(len(list((ROOT / "art" / "fonts").glob("*OFL.txt")) + list((ROOT / "art" / "fonts").glob("*LICENSE.txt"))), 4)

    def colour_ok(self, c):
        self.assertTrue(c in layout.THEME["colors"] or re.fullmatch(r"#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?", c), c)

    def test_theme_refers_only_to_things_it_defines(self):
        t = layout.THEME
        for c in t["colors"].values():
            self.assertRegex(c, r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")
        for s in t["text"].values():
            self.assertIn(s["font"], t["fonts"])
            self.colour_ok(s["color"])
        for b in t["buttons"].values():
            self.assertIn(b["text"], t["text"])
            for k in ("fill", "hover", "line"):
                self.colour_ok(b[k])

    def test_red_is_kept_for_danger(self):
        """STYLE.md: red means danger or desire. In the UI: the accusation, a contradiction, nothing else."""
        allowed = {"hand", "p_capsred", "btn_tabred", "p_chosen"}
        self.assertEqual({n for n, s in layout.THEME["text"].items() if s["color"] == "red"}, allowed)
        self.assertEqual({n for n, b in layout.THEME["buttons"].items() if b["fill"] == "red"}, {"danger", "paper_danger"})
        users = [(scr, w) for scr, ws in layout.RESTYLE.items() for w, spec in ws.items() if spec.get("btn") == "paper_danger"]
        self.assertEqual(sorted(users), [("WBP_Accuse", "BtnSubmit"), ("WBP_Notebook", "BtnAccuse")])

    def test_new_screens_are_well_formed(self):
        for name, s in layout.build()["screens"].items():
            nodes = list(walk(s["tree"]))
            names = [n["name"] for n in nodes]
            self.assertEqual(len(names), len(set(names)), name)
            for n in nodes:
                if n["type"] in ("Border", "Button", "SizeBox", "BackgroundBlur"):
                    self.assertLessEqual(len(n.get("children", [])), 1, n["name"])
                if n["type"] == "TextBlock":
                    self.assertIn(n["style"], layout.THEME["text"], n["name"])
                if n["type"] == "Button":
                    self.assertIn(n["btn"], layout.THEME["buttons"], n["name"])
                if "color" in n:
                    self.colour_ok(n["color"])
            variables = {n["name"] for n in nodes if n.get("var")}
            for widget, _, _ in s["events"]:
                self.assertIn(widget, variables)

    def test_restyle_names_widgets_the_pc_scripts_really_made(self):
        for screen, widgets in layout.RESTYLE.items():
            made = quoted_names(MADE_BY[screen]) | EARLIER.get(screen, set())
            for widget, spec in widgets.items():
                self.assertIn(widget, made, f"{screen}.{widget}")
                if "label" in spec:
                    self.assertIn(spec["label"], made, f"{screen}.{spec['label']}")
                for key in ("style", "label_style"):
                    if key in spec:
                        self.assertIn(spec[key], layout.THEME["text"])
                if "btn" in spec:
                    self.assertIn(spec["btn"], layout.THEME["buttons"])
                if "color" in spec:
                    self.colour_ok(spec["color"])

    def test_the_interview_panel_is_bottom_pinned_and_sized_by_its_content(self):
        slot = layout.RESTYLE["WBP_Interview"]["Panel"]["slot"]
        self.assertTrue(slot["auto"])                       # sized by its content, not a fixed height
        self.assertEqual(slot["anchor"], [0, 1, 1, 1])      # pinned to the bottom edge, full width
        self.assertEqual(slot["align"][1], 1)               # its bottom edge is the fixed one
        self.assertEqual(slot["offsets"][1], 0)
        self.assertEqual((slot["offsets"][0], slot["offsets"][2]), (0, 0))      # no side margins
        self.assertTrue(layout.RESTYLE["WBP_Interview"]["SuspectLine"]["wrap"])

    def test_restyle_never_restyles_the_picked_row_button(self):
        """The notebook's graph colours a picked row through the button's colour. A restyled brush would hide it."""
        self.assertNotIn("RowBtn", layout.RESTYLE["WBP_NoteRow"])


class Graphs(unittest.TestCase):
    def members(self, text):
        return set(re.findall(r"`self\.(\w+)", text))

    def test_parentheses_balance(self):
        for f in (UI / "graphs").glob("*.dsl"):
            code = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith(";"))
            code = re.sub(r'"(\\.|[^"\\])*"', '""', code)
            self.assertEqual(code.count("("), code.count(")"), f.name)
            self.assertEqual(code.count("`") % 2, 0, f.name)

    def test_every_member_a_graph_uses_exists(self):
        data = layout.build()
        owners = {s["graph"]: (s, {n["name"] for n in walk(s["tree"]) if n.get("var")}) for s in data["screens"].values()}
        files = {**{g: set(s["variables"]) | names for g, (s, names) in owners.items()},
                 **{b["graph"]: set(b["variables"]) for b in data["blueprints"].values()},
                 **{g: set() for g in data["extra_graphs"].values()}}
        for file, have in files.items():
            text = (UI / "graphs" / file).read_text(encoding="utf-8")
            defined = set(re.findall(r"\(event `(?:self\.)?([\w|]+)", text))
            for m in self.members(text):
                self.assertIn(m, have | defined | KNOWN[file], f"{file}: self.{m}")

    def test_calls_into_other_blueprints_exist(self):
        data = layout.build()
        det = (ROOT / "tools/unreal/bp_detective.dsl").read_text(encoding="utf-8") + (UI / "graphs/bp_detective_ui.dsl").read_text(encoding="utf-8")
        det_has = set(re.findall(r"\(event `([\w|]+)`", det)) | set(data["blueprints"]["/Game/Nocturne/Blueprints/BP_Detective"]["variables"]) | {"Notebook"}
        for f in (UI / "graphs").glob("*.dsl"):
            for m in re.findall(r"`/Game/Nocturne/Blueprints/BP_Detective\.(\w+)`", f.read_text(encoding="utf-8")):
                self.assertIn(m, det_has, f"{f.name}: BP_Detective.{m}")


class CreditsScreen(unittest.TestCase):
    """The credits screen says what docs/release/credits_screen.txt says, word for word (CREDITS_PROCESS.md, release check 7)."""
    def test_the_screen_is_the_credits_file_word_for_word(self):
        # If this fails: python -m tools.release.credits, then python tools/unreal/ui/layout.py
        saved = json.loads((UI / "screens.json").read_text(encoding="utf-8"))["screens"]["WBP_Credits"]["tree"]
        found = []
        def walk(node):
            if node["name"] == "Lines":
                found.extend(node["children"])
            for kid in node.get("children", []):
                walk(kid)
        walk(saved)
        lines = [("    " if (k.get("slot") or {}).get("pad", [0])[0] else "") + k["text"] if k["type"] == "TextBlock" else "" for k in found]
        from tools.release import credits
        want = credits.screen_text(credits.sections(credits.SOURCE.read_text(encoding="utf-8")))
        self.assertEqual("\n".join(lines) + "\n", want)
        self.assertGreater(len([k for k in found if k["type"] == "TextBlock"]), 40)
        self.assertTrue(all(k.get("wrap") for k in found if k["type"] == "TextBlock" and len(k["text"]) > 60))     # a long link must not run off the card

    def test_the_title_opens_it_and_back_closes_it(self):
        self.assertIn("WBP_Credits.WBP_Credits_C", (UI / "graphs" / "wbp_title.dsl").read_text(encoding="utf-8"))
        self.assertIn("RemoveFromParent", (UI / "graphs" / "wbp_credits.dsl").read_text(encoding="utf-8"))


class SettingsScreen(unittest.TestCase):
    """The Settings screen and its graph are written from the same list as the saved settings (docs/release/SETTINGS_MENU.md)."""
    def setUp(self):
        from tools.suspect_brain import settings
        self.set = settings
        self.screen = layout.build()["screens"]["WBP_Settings"]
        self.names = {n["name"]: n for n in walk(self.screen["tree"])}
        self.graph = (UI / "graphs" / "wbp_settings.dsl").read_text(encoding="utf-8")

    def test_the_graph_file_is_what_layout_py_writes(self):
        self.assertEqual(self.graph, layout.settings_graph())

    def test_every_line_the_helper_can_send_has_a_widget_to_land_on(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            shown = self.set.Settings(Path(d) / "s.json").show()
        for f in (l.split("<t>") for l in shown.split("<br>")):
            if f[0] == "set":
                self.assertTrue(self.names["Val_" + f[1]].get("var"), f[1])        # found by name at run time: must be a variable
            if f[0] == "note":
                self.assertTrue(self.names["Note_" + f[1]].get("var"), f[1])
        for tab, _title in layout.SETTINGS_TABS:
            self.assertTrue(self.names["Tab_" + tab].get("var"))
            self.assertIn("`self.BtnTab_%s.OnClicked`" % tab, self.graph)
        self.assertEqual(len(layout.SETTINGS_TABS), 5)                             # S-1
        self.assertEqual([t for t, _ in layout.SETTINGS_TABS if not self.names["Tab_" + t].get("hidden")], ["picture"])

    def test_every_row_has_less_and_more_and_each_press_goes_to_the_helper(self):
        events = {e[0] for e in self.screen["events"]}
        for key in self.set.ROWS:
            for b, d in (("BtnLess_", "-1"), ("BtnMore_", "1")):
                self.assertIn(b + key, events)
                self.assertIn('`self.%s%s.OnClicked`\n  (`self.Ask` "/bp/settings/step?key=%s&dir=%s" "POST")' % (b, key, key, d), self.graph)
        for tab, _t, _rows in self.set.TABS:
            self.assertIn('"/bp/settings/reset?tab=%s"' % tab, self.graph)
        self.assertNotIn("BtnReset_ai", self.names)                                # S-4: nothing here resets the AI key
        # every route the graph calls is one the server answers
        from tools.suspect_brain import server
        import inspect
        door = inspect.getsource(server.settings_door)
        for route in set(re.findall(r'"(/bp/settings[\w/]*)', self.graph)):
            self.assertIn('"%s"' % route, door, route)

    def test_only_what_the_plan_allows_is_on_the_screen(self):
        words = " ".join(n.get("text", "") for n in self.names.values()).lower()
        for proposal in ("field of view", "grain", "lumen", "caption", "relaxed", "dlss", "frame rate counter", "fps:"):
            self.assertNotIn(proposal, words)
        self.assertIn("nothing you type leaves it", words)                         # A-1
        for screen in ("WBP_Title", "WBP_Pause"):                                  # S-1: reached from both menus
            tree = layout.build()["screens"][screen]
            self.assertIn("BtnSettings", {n["name"] for n in walk(tree["tree"])})
            self.assertIn("WBP_Settings.WBP_Settings_C", (UI / "graphs" / tree["graph"]).read_text(encoding="utf-8"))
        # opening Settings from the pause menu must not resume the game (S-2)
        pause = (UI / "graphs" / "wbp_pause.dsl").read_text(encoding="utf-8")
        self.assertNotIn("Resume", pause.split("`self.BtnSettings.OnClicked`")[1])


class Accusation(unittest.TestCase):
    """The three-step accusation is new and additive: the old page and its route stay as they are."""
    def setUp(self):
        self.g = lambda f: (UI / "graphs" / f).read_text(encoding="utf-8")
        self.names = {n["name"]: n for n in walk(layout.build()["screens"]["WBP_Accusation"]["tree"])}

    def test_only_the_first_step_shows_at_the_start(self):
        self.assertFalse(self.names["StepWho"].get("hidden"))
        self.assertTrue(self.names["StepWhy"]["hidden"] and self.names["StepSay"]["hidden"])

    def test_it_sends_what_the_old_page_sends(self):
        old = (ROOT / "tools/unreal/wbp_accuse.dsl").read_text(encoding="utf-8")
        new = self.g("wbp_accusation.dsl")
        for piece in ('"/bp/accuse?game="', '"&accused="', '"POST"', '"verdict"', 'BP_NocturneGameMode.BrainUrl'):
            self.assertIn(piece, old)
            self.assertIn(piece, new)
        for who in ('"lucia"', '"nico"', '"enzo"'):
            self.assertIn(who, new)

    def test_one_red_button_and_it_is_the_last_step(self):
        red = [n["name"] for n in self.names.values() if n.get("btn") == "paper_danger"]
        self.assertEqual(red, ["BtnSay"])
        self.assertIn("BtnSay", {n["name"] for n in walk(self.names["StepSay"])})

    def test_the_ending_card_is_told_whether_a_retry_is_left(self):
        self.assertRegex(self.g("wbp_accusation.dsl"), r"WBP_Ending\.Show` card .*vf 2\).*vf 3\).*vf 4\) \"1\"\)")
        self.assertIn("(params (Title :type String) (Body :type String) (bRetry :type Boolean))", self.g("wbp_ending.dsl"))

    def test_the_screens_never_say_what_counted_or_who_did_it(self):
        words = " ".join(str(n.get("text", "")) for s in ("WBP_Accusation", "WBP_Ending")
                         for n in walk(layout.build()["screens"][s]["tree"])) + self.g("wbp_ending.dsl") + self.g("wbp_accusation.dsl")
        for spoiler in ("scarf", "lighter", "formula", "pillar", "motive", "Assassin"):
            self.assertNotIn(spoiler, words)

    def test_the_old_page_is_not_touched(self):
        self.assertNotIn("WBP_Accuse\"", self.g("wbp_notebook_ui.dsl"))
        self.assertIn("WBP_Accuse", layout.RESTYLE)
        self.assertNotIn("delete", self.g("wbp_notebook_ui.dsl").split("\n(event")[1])


# ------------------------------------------------------------------ a stand-in editor
class Member(str):
    """An enum value or a static function of a stand-in class."""
    def __call__(self, *a, **k):
        return Thing()


class Meta(type):
    def __getattr__(cls, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Member(f"{cls.__name__}.{name}")


class Thing(metaclass=Meta):
    def __init__(self, *a, **k):
        self.props, self.calls, self.slot = {}, [], None

    def get_editor_property(self, name):
        return self.props.setdefault(name, Thing())

    def set_editor_property(self, name, value):
        self.props[name] = value

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        def call(*a, **k):
            self.calls.append((name, a))
            return Thing()
        return call


class FakeUnreal(types.ModuleType):
    def __init__(self, existing):
        super().__init__("unreal")
        self.existing, self.objects, self.classes, self.saved, self.deleted = existing, {}, {}, [], []
        mod = self

        class EditorAssetLibrary:
            does_asset_exist = staticmethod(lambda p: p in mod.existing)
            save_loaded_asset = staticmethod(lambda a: mod.saved.append(a))
            delete_asset = staticmethod(lambda p: mod.deleted.append(p))
        self.EditorAssetLibrary = EditorAssetLibrary
        self.load_asset = lambda p: mod.objects.setdefault(p, Thing())
        self.load_object = lambda _, ref: mod.objects[ref]
        self.find_object = lambda _, ref: mod.objects.get(ref)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return self.classes.setdefault(name, Meta(name, (Thing,), {}))


class Editor:
    """Runs one of the editor scripts the way unreal-mcp does: top-level await, `unreal` and `call_tool` given."""
    def __init__(self, existing=()):
        self.unreal = FakeUnreal(set(existing))
        self.tree, self.n = {}, 0
        sys.modules["unreal"] = self.unreal
        sys.modules.pop("umg", None)

    async def call_tool(self, tool, **kw):
        tool = tool.rsplit(".", 1)[1]
        if tool == "CreateAndAddWidget":
            self.n += 1
            w, slot = kw["widgetClass"](), Thing()
            w.slot, w.name = slot, kw["widgetDisplayName"]
            self.unreal.objects[f"w{self.n}"], self.unreal.objects[f"s{self.n}"] = w, slot
            self.tree.setdefault(id(kw["parentWidget"]), []).append(w)
            return {"widget": {"refPath": f"w{self.n}"}, "slot": {"refPath": f"s{self.n}"}}
        return "ok"

    def run(self, script, **replace):
        code = (ROOT / "tools" / "unreal" / script).read_text(encoding="utf-8")
        code = code.replace(r"REPO + r'\tools\unreal\ui'", repr(str(UI)))
        for old, new in replace.items():
            code = code.replace(old.replace("_EQ_", " = "), new)
        body = ast.parse(code)
        body.body[-1] = ast.Assign(targets=[ast.Name("RESULT", ast.Store())], value=body.body[-1].value)
        ast.fix_missing_locations(body)
        env = {"unreal": self.unreal, "call_tool": self.call_tool, "asyncio": asyncio, "REPO": str(ROOT)}
        co = compile(body, script, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        result = eval(co, env)
        if asyncio.iscoroutine(result):
            asyncio.run(result)
        return json.loads(env["RESULT"])


class DryRun(unittest.TestCase):
    def tearDown(self):
        sys.modules.pop("unreal", None)
        sys.modules.pop("umg", None)

    def test_build_ui_builds_the_title_and_pause_screens(self):
        ed = Editor(existing={"/Game/Nocturne/UI/Fonts/" + f for f in layout.THEME["fonts"]})
        out = ed.run("build_ui.py")
        self.assertEqual([s["asset"] for s in out["screens"]], ["WBP_Title", "WBP_Pause", "WBP_Ending", "WBP_Settings", "WBP_Credits", "WBP_Accusation"])
        made = [w.name for kids in ed.tree.values() for w in kids]
        for name, s in layout.build()["screens"].items():
            for node in walk(s["tree"]):
                self.assertIn(node["name"], made)
            self.assertTrue(next(x for x in out["screens"] if x["asset"] == name)["built"])
        self.assertEqual(out["skipped"], [])
        self.assertEqual(ed.unreal.deleted, [])
        self.assertEqual(out["blueprints"][0]["then_write_graph"], "tools/unreal/ui/graphs/bp_detective_ui.dsl")

    def test_build_ui_leaves_an_existing_screen_alone(self):
        ed = Editor(existing={"/Game/Nocturne/UI/WBP_Title"})
        out = ed.run("build_ui.py")
        self.assertFalse(out["screens"][0]["built"])
        self.assertEqual(ed.unreal.deleted, [])

    def test_style_ui_restyles_in_place_and_deletes_nothing(self):
        ed = Editor(existing={f"{layout.UI}/{s}" for s in layout.RESTYLE} | {f"{layout.UI}/Fonts/{f}" for f in layout.THEME["fonts"]})
        kinds = {"Btn": "Button", "Panel": "Border", "Shade": "Border", "ReasonSize": "SizeBox", "Reason": "MultiLineEditableTextBox",
                 "PlayerInput": "EditableTextBox", "KeyBox": "EditableTextBox", "Buttons": "HorizontalBox", "RowBox": "VerticalBox"}
        for screen, widgets in layout.RESTYLE.items():
            names = set(widgets) | {spec["label"] for spec in widgets.values() if "label" in spec}
            for name in names:
                kind = next((k for prefix, k in kinds.items() if name == prefix or (prefix == "Btn" and name.startswith("Btn") and not name.endswith(("Label", "Text")))), "TextBlock")
                w = getattr(ed.unreal, kind)()
                w.slot = Thing()
                ed.unreal.objects[f"{layout.UI}/{screen}.{screen}:WidgetTree.{name}"] = w
        out = ed.run("style_ui.py")
        self.assertEqual(out["skipped"], [])
        for s in out["screens"]:
            self.assertEqual(s["missing"], [], s["asset"])
            self.assertEqual(s["styled"], len(layout.RESTYLE[s["asset"]]))
            self.assertTrue(s["compiled"])
        self.assertEqual(len(ed.unreal.saved), len(layout.RESTYLE))
        self.assertEqual(ed.unreal.deleted, [])
        self.assertEqual(ed.tree, {})                               # nothing was created either

    def test_style_ui_reports_what_is_not_there(self):
        ed = Editor(existing={f"{layout.UI}/WBP_Accuse"})
        out = ed.run("style_ui.py", ONLY_EQ_None="ONLY = ['WBP_Accuse', 'WBP_Notebook']")
        by = {s["asset"]: s for s in out["screens"]}
        self.assertEqual(set(by), {"WBP_Accuse", "WBP_Notebook"})
        self.assertEqual(sorted(by["WBP_Accuse"]["missing"]), sorted(layout.RESTYLE["WBP_Accuse"]))
        self.assertTrue(any("WBP_Notebook does not exist" in s for s in out["skipped"]))

    def test_import_fonts_reports_each_font(self):
        ed = Editor()
        out = ed.run("import_ui_fonts.py")
        self.assertEqual(set(out), set(layout.THEME["fonts"]))


if __name__ == "__main__":
    unittest.main()
