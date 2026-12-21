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
    "WBP_Interview": ["create_interview_widget.py", "add_interview_buttons.py", "add_interview_notes.py", "add_interview_ear.py"],
    "WBP_KeySetup": ["create_key_widget.py"],
    "WBP_Notebook": ["create_notebook_widget.py"],
    "WBP_NoteRow": ["create_notebook_widget.py"],
    "WBP_Accuse": ["create_accuse_widget.py"],
}
# Members my graphs use that the PC session's graphs or the engine define.
KNOWN = {"bp_detective_ui.dsl": {"TourMaybe", "Notebook", "Request", "OpenKeyScreen", "GetController", "ReceiveBeginPlay", "WatchEvidence", "InspectionCharacter",
                                 "LookMouse", "LookStick", "bInvertLook", "SubSize", "SubBack"},     # made by tools/unreal/apply_extras.ps1
         "wbp_keysetup_ui.dsl": {"BtnClose"}, "wbp_title.dsl": {"Construct"}, "wbp_pause.dsl": set(),
         "wbp_ending.dsl": set(), "wbp_credits.dsl": set(), "wbp_accusation.dsl": set(), "wbp_settings.dsl": {"Construct", "Tick"}, "wbp_notebook_ui.dsl": {"BtnAccuse", "Toggle"}, "bp_gamemode_save.dsl": set(),
         # the detective's own voice: BP_Suspect's own members are the PC session's (bp_suspect.dsl, bp_suspect_live.dsl)
         "wbp_miccheck.dsl": set(), "wbp_walk.dsl": {"Construct", "Tick"}, "bp_suspect_ear.dsl": {"bInInterview", "ActiveWidget", "InterviewPC", "bBusy", "Ask", "EndInterview"}}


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


def sexprs(text):
    """The graph text as nested lists (strings keep their quotes, names their backticks), comments dropped."""
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(";"))
    out, stack = [], []
    for tok in re.findall(r'"(?:\\.|[^"\\])*"|`[^`]*`|[()]|[^\s()]+', text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            done = stack.pop()
            (stack[-1] if stack else out).append(done)
        else:
            (stack[-1] if stack else out).append(tok)
    return out

def ifs(node):
    """Every (if ...) form under a node."""
    if isinstance(node, list):
        if node and node[0] == "if":
            yield node
        for kid in node:
            yield from ifs(kid)


class Graphs(unittest.TestCase):
    def members(self, text):
        return set(re.findall(r"`self\.(\w+)", text))

    def test_parentheses_balance(self):
        for f in (UI / "graphs").glob("*.dsl"):
            code = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith(";"))
            code = re.sub(r'"(\\.|[^"\\])*"', '""', code)
            self.assertEqual(code.count("("), code.count(")"), f.name)
            self.assertEqual(code.count("`") % 2, 0, f.name)

    def test_no_if_undoes_itself_for_want_of_an_else(self):
        # (if c a b) runs a AND b when c holds: the other branch needs (else b). Written without it, every Settings tab
        # showed and at once hid its own page, so pressing a tab left Picture up (Jacob's play test, 2026-12-20).
        files = list((UI / "graphs").glob("*.dsl")) + list((ROOT / "tools/unreal").glob("*.dsl"))
        self.assertGreater(len(files), 12)
        for f in files:
            for form in ifs(sexprs(f.read_text(encoding="utf-8"))):
                seen = set()
                for step in form[2:]:
                    if isinstance(step, list) and len(step) > 2 and step[0] in ("`Widget.SetVisibility`", "`Widget.SetIsEnabled`", "set"):
                        what = json.dumps(step[:2])
                        self.assertNotIn(what, seen, "%s: %s twice in one branch: is an (else ...) missing?" % (f.name, what))
                        seen.add(what)

    def test_an_else_or_elif_is_the_last_thing_in_its_branch(self):
        # The graph language has no flat chain: (if a .. (elif b ..) (elif c ..) (else ..)) is refused in the editor
        # ([else-not-last], found by the PC on the accusation's "Lay it down"). Each else or elif closes its own branch,
        # so the next one goes inside it.
        files = list((UI / "graphs").glob("*.dsl")) + list((ROOT / "tools/unreal").rglob("*.dsl"))
        def branches(node):
            if isinstance(node, list):
                if node and node[0] in ("if", "elif"):
                    yield node
                for kid in node:
                    yield from branches(kid)
        for f in files:
            for form in branches(sexprs(f.read_text(encoding="utf-8"))):
                turns = [i for i, step in enumerate(form) if isinstance(step, list) and step and step[0] in ("else", "elif")]
                self.assertLessEqual(len(turns), 1, "%s: a flat chain of else/elif under %s" % (f.name, json.dumps(form[1])[:120]))
                if turns:
                    self.assertEqual(turns[0], len(form) - 1, "%s: an else/elif that is not last under %s" % (f.name, json.dumps(form[1])[:120]))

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
        det = "".join((ROOT / "tools/unreal" / f).read_text(encoding="utf-8") for f in
                      ("bp_detective.dsl", "ui/graphs/bp_detective_ui.dsl", "first_night/bp_detective_walk.dsl"))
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

    def press_tab(self, tab, showing):
        """What the graph does to the pages when a tab button is pressed: runs the button's event and ShowTab as written."""
        events = {e[1]: e[2:] for e in sexprs(self.graph) if e and e[0] == "event"}
        press = events["`self.BtnTab_%s.OnClicked`" % tab]
        self.assertEqual(len(press), 1)
        self.assertEqual(press[0][0], "`self.ShowTab`")
        body = events["`ShowTab`"]
        self.assertEqual(body[0], ["params", ["Name", ":type", "String"]])
        name = press[0][1]
        def run(steps):
            for step in steps:
                if step[0] == "if":
                    self.assertEqual(step[1][0], "`KismetStringLibrary.EqualEqual_StrStr`")
                    self.assertEqual(step[1][1], "Name")
                    then = [x for x in step[2:] if x[0] != "else"]
                    other = [y for x in step[2:] if x[0] == "else" for y in x[1:]]
                    run(then if step[1][2] == name else other)
                else:
                    self.assertEqual(step[0], "`Widget.SetVisibility`")
                    page = re.fullmatch(r"`self\.Tab_(\w+)`", step[1][0]).group(1)
                    self.assertIn(step[2], ('"Visible"', '"Collapsed"'))
                    (showing.add if step[2] == '"Visible"' else showing.discard)(page)
        run(body[1:])
        return showing

    def test_pressing_a_tab_shows_its_page_and_only_its_page(self):
        tabs = [t for t, _ in layout.SETTINGS_TABS]
        self.assertEqual(tabs, ["picture", "ai", "sound", "speaking", "text", "controls"])
        start = {t for t in tabs if not self.names["Tab_" + t].get("hidden")}
        self.assertEqual(start, {"picture"})                                   # the screen opens on Picture
        for t in tabs:
            self.assertIn("BtnTab_" + t, self.names)
            self.assertTrue(self.names["Tab_" + t].get("var"), t)              # the graph can reach the page
            for before in tabs:                                                # from every page to every page
                self.assertEqual(self.press_tab(t, {before}), {t}, "%s pressed while %s shows" % (t, before))
        showing = set(start)                                                   # and a walk along the row and back
        for t in tabs + tabs[::-1]:
            showing = self.press_tab(t, showing)
            self.assertEqual(showing, {t})

    def test_the_in_editor_test_presses_every_tab_and_only_harmless_rows(self):
        # tests/m8_settings.py runs in the editor on the PC; here its lists are held to the screen's, so it cannot go stale.
        src = (ROOT / "tests/m8_settings.py").read_text(encoding="utf-8")
        lists = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(src.split("\nres = ")[0]).body
                 if isinstance(n, ast.Assign) and n.targets[0].id in ("TABS", "ROWS")}
        self.assertEqual(lists["TABS"], [t for t, _ in layout.SETTINGS_TABS])
        self.assertEqual(set(lists["ROWS"]), {t for t, _title, _rows in self.set.TABS})   # every tab with rows has one tried
        for tab, key in lists["ROWS"].items():
            self.assertIn(key, [k for t, _title, rows in self.set.TABS if t == tab for k, _l, _c, _d in rows])
            self.assertNotIn(key, self.set.NEEDS_KEEPING)                                  # no "Keep this?" in the middle of a test
            self.assertNotIn(key, self.set.CUSTOM_MAKERS + ("preset",))                    # the player's preset is left alone
            self.assertGreater(len(next(c for t, _title, rows in self.set.TABS for k, _l, c, _d in rows if k == key)), 1)
        self.assertIn("tests/m8_settings.py", [t["file"] for t in json.loads((ROOT / "tests/editor_tests.json").read_text(encoding="utf-8"))["tests"]])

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
        self.assertEqual(len(layout.SETTINGS_TABS), 6)                             # S-1, and Speaking (docs/SPEAKING.md)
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


class SavedNight(unittest.TestCase):
    """The game's side of the saved night (docs/release/SAVE_GAME.md): the screens and graphs ask the helper for what
    tools/suspect_brain/saves.py really answers. Not run in Unreal; tests/test_saves.py proves the helper's side."""
    def setUp(self):
        self.g = lambda f: (UI / "graphs" / f).read_text(encoding="utf-8")
        self.screens = layout.build()["screens"]
        self.title = {n["name"]: n for n in walk(self.screens["WBP_Title"]["tree"])}

    def test_continue_is_hidden_until_the_helper_says_there_is_a_night(self):
        self.assertTrue(self.title["ContinueRow"]["hidden"] and self.title["ContinueRow"]["var"])
        self.assertTrue(self.title["NewNight"]["hidden"] and self.title["NewNight"]["var"])
        self.assertEqual(self.title["BtnContinueLabel"]["text"], "Continue the night")
        block = [k["name"] for k in self.title["Block"]["children"]]
        self.assertLess(block.index("ContinueRow"), block.index("BtnBegin"))          # the night that was left comes first
        title = self.g("wbp_title.dsl")
        shown = title.split("(event `OnSave`")[1].split("(event ")[0]
        self.assertIn('"1"', shown)
        self.assertIn('(`Widget.SetVisibility` (`self.ContinueRow`) "Visible")', shown)
        self.assertEqual(title.count("`self.ContinueRow`"), 1)                        # nothing else ever shows it

    def test_begin_asks_before_a_kept_night_is_written_over_and_only_then(self):
        title = self.g("wbp_title.dsl")
        begin = title.split("(event `self.BtnBegin.OnClicked`")[1].split("(event ")[0]
        self.assertRegex(begin, r"\(if \(`self\.bHasSave`\)\s+\(`Widget\.SetVisibility` \(`self\.NewNight`\) \"Visible\"\)\s+\(else\s+\(`self\.Begin`\)")
        self.assertIn("(event `self.BtnNewNight.OnClicked`\n  (`self.Begin`))", title)
        self.assertIn('(event `self.BtnKeepNight.OnClicked`\n  (`Widget.SetVisibility` (`self.NewNight`) "Collapsed"))', title)
        self.assertIn("written over", self.title["NewNightText"]["text"])
        # no red: a new night is not an accusation (STYLE.md keeps red for danger)
        self.assertEqual(self.title["BtnNewNight"]["btn"], "plain")

    def test_continue_asks_the_helper_and_then_puts_the_title_away_like_begin(self):
        go = self.g("wbp_title.dsl").split("(event `self.BtnContinue.OnClicked`")[1].split("(event ")[0]
        self.assertLess(go.index("BP_Detective.ContinueNight"), go.index("`self.Begin`"))

    def test_every_route_and_line_is_one_the_helper_has(self):
        import inspect
        import tempfile
        from tools.suspect_brain import Engine, graph, saves, server
        from tools.suspect_brain.providers import make
        det = self.g("bp_detective_ui.dsl")
        door = inspect.getsource(server.save_door) + inspect.getsource(server.Handler._bp)
        for route in set(re.findall(r'"(/bp/(?:save|continue))', det + self.g("wbp_title.dsl"))):
            self.assertIn('"%s"' % route, door)
        # what SaveNow sends is what place_from reads
        sent = set(re.findall(r'[?&](\w+)="', det.split("(event `SaveNow`")[1].split("(event ")[0]))
        self.assertEqual(sent, {"game", "x", "y", "z", "yaw", "clock"})
        self.assertEqual(set(saves.place_from({"x": "1", "y": "2", "z": "3", "yaw": "4", "clock": "5"})), {"x", "y", "z", "yaw", "clock"})
        # every kind of line a continued night answers with is read by OnContinued, with enough fields
        engine = Engine(make("mock"))
        graph.play(engine)
        with tempfile.TemporaryDirectory() as d:
            s = saves.Saves(Path(d) / "save.json")
            s.report("g", saves.place_from({"x": "1", "y": "2", "z": "3", "yaw": "4", "clock": "5"}))
            s.keep("g", engine.state)
            _, lines = s.resume("h")
        read = det.split("(event `OnContinued`")[1]
        kinds = {l.split("<t>")[0] for l in lines}
        self.assertEqual(kinds, {"continue", "where", "clock", "reveal"})
        for kind in kinds:
            self.assertIn('"%s' % kind, read, kind)
        where = next(l for l in lines if l.startswith("where")).split("<t>")
        self.assertGreater(len(where), max(int(i) for i in re.findall(r"Array_Get` nf (\d)", read)))
        self.assertIn("BP_NocturneGameMode.Restore`", read)
        self.assertIn("(event `Restore`", self.g("bp_gamemode_save.dsl"))
        self.assertNotIn("PlaySound", self.g("bp_gamemode_save.dsl"))                  # coming back is silent

    def test_the_pause_menu_saves_and_says_so_only_when_it_is_true(self):
        det = self.g("bp_detective_ui.dsl")
        self.assertIn("(`self.SaveNow`)", det.split("(event `OpenPause`")[1].split("(event ")[0])
        said = det.split("(event `OnSaved`")[1].split("(event ")[0]
        self.assertIn('"saved<t>1"', said)
        self.assertIn("WBP_Pause.SaveLine", said)
        pause = {n["name"]: n for n in walk(self.screens["WBP_Pause"]["tree"])}
        self.assertTrue(pause["SaveLine"]["var"])
        self.assertEqual(pause["SaveLine"]["text"], "")
        self.assertIn('"SaveNow" 60.0 true', det.split("(event `self.ReceiveBeginPlay`")[1].split("(event ")[0])

    def test_the_pc_script_makes_the_variables_and_writes_the_game_mode_first(self):
        ps = (UI / "apply_graphs.ps1").read_text(encoding="utf-8")
        for owner, var in (("WBP_Title", "SaveRequest"), ("BP_Detective", "SaveRequest"), ("BP_Detective", "ContinueRequest")):
            self.assertRegex(ps, r"%s','%s','Object Object Reference'" % (owner, var))
        order = re.findall(r"@\('(\w+)','/Game", ps.split("$order")[1])
        self.assertLess(order.index("bp_gamemode_save"), order.index("bp_detective_ui"))  # the detective's graph calls Restore
        self.assertLess(order.index("bp_detective_ui"), order.index("wbp_title"))         # the title's graph calls ContinueNight
        data = layout.build()
        self.assertEqual(data["blueprints"]["/Game/Nocturne/Blueprints/BP_NocturneGameMode"]["variables"], {"NightMinutes": "Float"})
        for bp in data["blueprints"].values():
            self.assertIn(bp["graph"].split(".")[0], order)

    def test_no_screen_shows_the_games_clock(self):
        """UI_SPEC rule 3: the player is never shown a clock. The time of night is saved, not displayed."""
        for name in ("WBP_Title", "WBP_Pause"):
            words = " ".join(n.get("text", "") for n in walk(self.screens[name]["tree"]))
            self.assertNotRegex(words, r"\d\d[:.]\d\d|o'clock")
        self.assertNotIn("NightMinutes", self.g("wbp_title.dsl") + self.g("wbp_pause.dsl"))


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
        self.assertEqual([s["asset"] for s in out["screens"]], ["WBP_Title", "WBP_Pause", "WBP_Ending", "WBP_Settings", "WBP_Credits", "WBP_MicCheck", "WBP_Walk", "WBP_Accusation"])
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
