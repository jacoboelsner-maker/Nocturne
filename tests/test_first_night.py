"""The first five minutes (tools/suspect_brain/first_night.py, docs/FIRST_NIGHT.md): the label under the aim dot,
the teaching lines with a gamepad's buttons, the suspect who speaks up when nobody has been questioned, and the
files the PC runs to put them in the game. Nothing here is run in Unreal.

    python -m unittest tests.test_first_night -v
"""
import inspect
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from tools import story
from tools.suspect_brain import Engine, bridge, first_night, server
from tools.suspect_brain.hints import Hints
from tools.suspect_brain.providers import make
from tools.suspect_brain.settings import ACTIONS, Settings
from tools.suspect_brain.state import GameState

ROOT = Path(story.ROOT)
UNREAL = ROOT / "tools" / "unreal"
WALK = UNREAL / "first_night" / "bp_detective_walk.dsl"


def code(path):
    return "\n".join(l for l in Path(path).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith(";"))


def entry(text, name):
    return text.split("(event `%s`" % name)[1].split("\n(event ")[0]


class Labels(unittest.TestCase):
    def test_the_key_shown_is_the_players_own_or_the_gamepads_button(self):
        self.assertEqual(first_night.key_words("interact"), "E")
        self.assertEqual(first_night.key_words("interact", {"key_interact": "F"}), "F")
        self.assertEqual(first_night.key_words("leave"), "Esc")                     # Unreal calls it Escape
        self.assertEqual(first_night.key_words("talk"), "Space")
        self.assertEqual(first_night.key_words("interact", {"key_interact": "F"}, pad=True), "A")   # D9
        self.assertEqual(first_night.key_words("notebook", pad=True), "Y")
        self.assertEqual(first_night.key_words("forward", pad=True), "")            # the stick: nothing to name
        self.assertEqual(dict((r[1], r[3]) for r in first_night.prompts())["C12"], "Read")   # the burnt page, not the ash's "Examine"
        for action in first_night.PAD:
            self.assertIn(action, {a for a, _, _ in ACTIONS})

    def test_there_is_a_label_for_everyone_and_everything_that_can_be_examined(self):
        rows = first_night.prompts({"key_interact": "F"})
        by = {r[1]: r for r in rows}
        self.assertEqual(len(by), len(rows))                                        # one row a target
        words = story.load("ui_text")["strings"]
        for who in story.SUSPECTS:
            self.assertEqual(by[who], ("prompt", who, "F", "Speak with " + words["name." + who]))
        for item in story.evidence():
            for target in (item["id"], item["id"][:3]):                             # the tag place_evidence.py gives
                self.assertEqual(by[target][2], "F")
        self.assertEqual({r[2] for r in first_night.prompts(pad=True)}, {"A"})

    def test_a_label_names_the_act_and_never_the_thing(self):
        verbs = {story.load("ui_text")["strings"][k] for k in first_night.VERB.values()}
        for _, target, _, words in first_night.prompts():
            if target not in story.SUSPECTS:
                self.assertIn(words, verbs, target)
        self.assertEqual({i["kind"] for i in story.evidence(include_proposed=True)}, set(first_night.VERB))


class TeachingLines(unittest.TestCase):
    def test_there_are_still_three_and_no_more(self):
        self.assertEqual(len(story.hints()), 3)                                     # STYLE.md section 9

    def test_with_a_gamepad_each_shows_the_gamepads_button(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        h = Hints(Path(d.name) / "hints_shown.json")
        keys = {"key_interact": "F", "key_notebook": "Tab"}
        self.assertEqual(h.on("person", 0, keys, pad=True).split("<t>")[2], "A")
        self.assertEqual(h.on("thing", 0, keys, pad=True).split("<t>")[2], "A")
        self.assertEqual(h.on("entry", 2, keys, pad=True).split("<t>")[2], "Y")
        self.assertEqual(Hints(Path(d.name) / "other.json").on("person", 0, keys).split("<t>")[2], "F")
        spaced = Hints(Path(d.name) / "third.json").on("person", 0, {"key_interact": "SpaceBar"})
        self.assertEqual(spaced.split("<t>")[2], "Space")                           # named as the label names it

    def test_the_toast_gives_the_rules_in_arturos_own_voice_and_is_still_three_lines(self):
        toast = [b["text"] for b in story.scene("OPENING") if b.get("speaker") == "arturo"]
        self.assertEqual(len(toast), 3)                                             # CASE.md section 1, D40
        self.assertRegex(toast[2], r"ask anyone anything")
        self.assertRegex(toast[2], r"look wherever you please")
        self.assertRegex(toast[2], r"allowed to lie")
        self.assertRegex(toast[2], r"jetty")                                        # where the detective was at 22:45


class SomeoneSpeaksUp(unittest.TestCase):
    def test_each_of_the_three_once_in_order_and_then_nobody(self):
        n, s = first_night.Nudges(), GameState()
        said = [n.due("g", s) for _ in range(5)]
        self.assertEqual([r[1] for r in said[:3]], list(first_night.NUDGE_ORDER))
        self.assertEqual(said[3:], [None, None])
        for row in said[:3]:
            self.assertEqual((row[0], len(row), row[3]), ("say", 8, row[1].upper()))
        self.assertIsNotNone(n.due("another night", s))                             # counted night by night
        n.forget("g")
        self.assertEqual(n.due("g", s)[1], "lucia")

    def test_nobody_calls_across_the_house(self):
        n, s = first_night.Nudges(), GameState()
        for room in ("terrace", "lemon_walk", "study", ""):
            self.assertIsNone(n.due("g", s, room=room), room)
        self.assertEqual(n.due("g", s, room="parlor")[1], "lucia")                  # and nobody was used up meanwhile

    def test_nobody_speaks_up_once_anyone_has_been_questioned_or_the_case_is_closed(self):
        engine = Engine(make("mock"))
        n = first_night.Nudges()
        self.assertIsNotNone(n.due("g", engine.state))
        engine.say("nico", "Where were you at a quarter to eleven?")
        self.assertIsNone(n.due("g", engine.state))
        closed = Engine(make("mock"))
        closed.silence()
        self.assertIsNone(n.due("h", closed.state))

    def test_the_lines_are_written_for_this_moment_only_and_carry_nothing(self):
        lines = [l for l in story.load("ambient")["lines"] if l["moment"] == "wait"]
        self.assertEqual(sorted(l["suspect"] for l in lines), sorted(story.SUSPECTS))
        for l in lines:
            self.assertEqual(sorted(l["unless"]), sorted("interview:" + s for s in story.SUSPECTS), l["id"])
            self.assertNotIn("requires", l)
            self.assertIsNone(story.ambient(l["suspect"], "wait", {"interview:" + l["suspect"]}, "23:10"))
            self.assertNotRegex(l["text"], r"\d|study|scarf|card|lights|Duvall|Nocturne", l["id"])   # an invitation, not a clue


class Door(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        server.HINTS = Hints(Path(d.name) / "hints_shown.json")
        server.SETTINGS = Settings(Path(d.name) / "settings.json")
        server.NUDGES = first_night.Nudges()
        self.addCleanup(setattr, server, "HINTS", None)
        self.addCleanup(setattr, server, "SETTINGS", None)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        self.port = httpd.server_port

    def call(self, path, body=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=body)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_the_labels_come_with_the_saved_key_or_the_gamepads_button(self):
        server.SETTINGS.bind("interact", "F")
        status, text = self.call("/bp/prompts")
        rows = [r.split(bridge.FIELD) for r in text.split(bridge.ROW)]
        self.assertEqual((status, rows[0]), (200, ["prompt", "lucia", "F", "Speak with Lucia Vale"]))
        self.assertEqual(len(rows), len(first_night.prompts()))
        pad = self.call("/bp/prompts?pad=1")[1].split(bridge.ROW)[0].split(bridge.FIELD)
        self.assertEqual(pad[2], "A")

    def test_asking_whether_someone_speaks_up_makes_no_night_and_needs_post(self):
        self.assertEqual(self.call("/bp/nudge?game=first-night-test")[0], 405)
        status, text = self.call("/bp/nudge?game=first-night-test", b"")
        self.assertEqual((status, text.split(bridge.FIELD)[:3]), (200, ["say", "lucia", "LUCIA_W01"]))
        self.assertNotIn("first-night-test", server.GAMES)                          # looking never makes a night
        for _ in range(2):
            self.call("/bp/nudge?game=first-night-test", b"")
        self.assertEqual(self.call("/bp/nudge?game=first-night-test", b""), (200, ""))
        on_the_terrace = "/bp/nudge?game=another-night&x=0&y=600"
        self.assertEqual(self.call(on_the_terrace, b""), (200, ""))
        self.assertEqual(self.call("/bp/nudge?game=another-night&x=0&y=0", b"")[1].split(bridge.FIELD)[1], "lucia")

    def test_the_teaching_line_route_takes_the_gamepad(self):
        text = self.call("/bp/hint?game=first-night-test&on=thing&pad=1", b"")[1]
        self.assertEqual(text.split(bridge.FIELD)[2], "A")
        # a typed question is the wording when the game says so; left unsaid, the helper decides by itself and never fails
        typed = self.call("/bp/hint?game=first-night-test&on=person&spoken=0", b"")[1].split(bridge.FIELD)
        self.assertEqual(typed[3], next(p["text"] for p in story.hints() if p["when"] == "near_person"))
        self.assertIsInstance(server.speaks(), bool)


class ForTheEditor(unittest.TestCase):
    """The game's side, as files for the PC to run. These tests hold the files to what the helper really sends."""

    def test_parentheses_balance(self):
        for path in (WALK, UNREAL / "ui" / "graphs" / "wbp_walk.dsl"):
            text = re.sub(r'"(\\.|[^"\\])*"', '""', code(path))
            self.assertEqual(text.count("("), text.count(")"), path.name)
            self.assertEqual(text.count("`") % 2, 0, path.name)

    def test_every_route_is_one_the_helper_has_and_is_asked_the_right_way(self):
        det, door = code(WALK), inspect.getsource(server.Handler._bp)
        for name, route, verb, sent in (("AskPrompts", "/bp/prompts", "GET", {"pad"}), ("Hint", "/bp/hint", "POST", {"game", "pad", "on"}),
                                        ("Nudge", "/bp/nudge", "POST", {"game", "x", "y"})):
            block = entry(det, name)
            self.assertIn('"%s?' % route, block)
            self.assertIn('"%s"' % route, door)
            self.assertIn('"%s" (make `HttpHeader`)' % verb, block)
            self.assertEqual(set(re.findall(r'[?&](\w+)="', block)), sent, name)
        self.assertIn('"/bp/prompts"', inspect.getsource(server.Handler.do_GET))

    def test_every_line_the_helper_sends_is_read_with_enough_fields(self):
        det = code(WALK)
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        hint = Hints(Path(d.name) / "h.json").on("person").split(bridge.FIELD)
        for name, var, row in (("ShowTarget", "pf", first_night.prompts()[0]), ("OnHint", "hf", hint),
                               ("OnNudge", "nf", first_night.Nudges().due("g", GameState()))):
            block = entry(det, name)
            used = [int(i) for i in re.findall(r"Array_Get` %s (\d)" % var, block)]
            longer = int(re.search(r"Array_Length` %s\) (\d)" % var, block).group(1))
            self.assertTrue(used, name)
            self.assertLess(max(used), len(row), name)
            self.assertGreaterEqual(longer, max(used), name)                        # checked before it is read
        self.assertIn('"%s<t>"' % hint[0], entry(det, "OnHint"))
        self.assertIn('"say<t>"', entry(det, "OnNudge"))
        self.assertIn('"prompt<t>"', entry(det, "OnPrompts"))

    def test_the_counts_are_the_helpers_numbers_and_an_interview_ends_the_inviting(self):
        det = code(WALK)
        look = entry(det, "LookAhead")
        self.assertIn('"LookAhead" %s true' % first_night.LOOK_EVERY, entry(det, "BeginWalking"))
        looks = round(first_night.NUDGE_EVERY / first_night.LOOK_EVERY)
        self.assertIn("(> (`self.NudgeTicks`) %d)" % (looks - 1), look)             # 45 seconds of walking, not of menus
        self.assertNotIn('"Nudge"', entry(det, "BeginWalking"))                     # no timer that runs under the headset card
        self.assertRegex(look, r"\(if \(`Actor.bHidden` self\)\s+\(set `self.bNudgeDone` true\)\)")
        # the labels are asked for again until they come, and after any screen (a key may have been changed)
        self.assertIn("(`KismetStringLibrary.Len` (`self.PromptRows`)) 0)", look)
        self.assertIn("(and (not laway) (`self.bWasAway`))", look)

    def test_a_label_is_never_offered_past_someone_who_is_in_the_way(self):
        look = entry(code(WALK), "LookAhead")
        hit = look.split("(if did_hit")[1].split(":`Tag` \"Evidence\"")[0]
        self.assertIn("(if is_suspect", hit)
        self.assertIn('(`self.Look` "")', hit)

    def test_the_view_hides_itself_under_any_screen_even_while_the_game_is_paused(self):
        tick = entry(code(UNREAL / "ui" / "graphs" / "wbp_walk.dsl"), "self.Tick")
        self.assertIn("`PlayerController.bShowMouseCursor`", tick)                  # Tick runs while paused; the detective's timer does not
        self.assertIn("(`self.bAway`)", tick)
        self.assertLess(tick.index('"Collapsed"'), tick.index("CardLeft"))          # nothing counts down while hidden
        script = (UNREAL / "ui" / "apply_graphs.ps1").read_text(encoding="utf-8")
        self.assertIn("apply_first_night.ps1", script.split("bp_detective_ui")[-1]) # writing the older Hint is always followed by the newer

    def test_the_gamepads_buttons_are_the_ones_the_labels_name(self):
        det = code(WALK)
        self.assertIn("(event `Key|%s`" % first_night.PAD["notebook"][1], det)
        self.assertIn("`self.OpenNotebook`", entry(det, "Key|" + first_night.PAD["notebook"][1]))
        self.assertIn("`self.OpenPause`", entry(det, "Key|" + first_night.PAD["pause"][1]))
        self.assertIn("'%s'" % first_night.PAD["interact"][1], (UNREAL / "setup_input.py").read_text(encoding="utf-8"))

    def test_the_two_look_entries_are_the_input_files_with_one_line_added(self):
        det, original = WALK.read_text(encoding="utf-8"), (UNREAL / "bp_detective_input.dsl").read_text(encoding="utf-8")
        for name, flag in (("IA_InspectionLook", "false"), ("IA_InspectionLook_Gamepad", "true")):
            head = "EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/" + name
            mine = entry(det, head).rstrip().split("\n")
            added = "    (`self.UsePad` %s)" % flag
            self.assertIn(added, mine, name)
            mine.remove(added)
            self.assertEqual(mine, entry(original, head).rstrip().split("\n"), name)

    def test_the_label_looks_where_interact_looks(self):
        look, act = entry(code(WALK), "LookAhead"), entry(code(UNREAL / "bp_detective.dsl"), "TryInteract")
        for same in ("(* fwd 250.0)) 20.0", '"ObjectTypeQuery3"', ":`Tag` \"Evidence\"", "(`KismetMathLibrary.VSize` to_ev) 230.0",
                     "(`KismetMathLibrary.VSize` to_ev) 35.0", "0.955"):
            self.assertIn(same, look, same)
            self.assertIn(same, act, same)

    def test_the_title_starts_it_and_the_script_makes_what_the_graph_uses(self):
        self.assertIn("BP_Detective.BeginWalking`", entry(code(UNREAL / "ui" / "graphs" / "wbp_title.dsl"), "Begin"))
        det, script = code(WALK), (UNREAL / "first_night" / "apply_first_night.ps1").read_text(encoding="utf-8")
        made = set(re.findall(r"@\(\$DET,'(\w+)'", script))
        earlier = code(UNREAL / "bp_detective.dsl") + code(UNREAL / "ui" / "graphs" / "bp_detective_ui.dsl")
        known = set(re.findall(r"\(event `([\w|]+)`", det + earlier)) | {"GetController", "GetActorEyesViewPoint", "InspectionCharacter", "HintRequest", "Aim",
                                                                              # made by apply_graphs.ps1 and apply_extras.ps1
                                                                              "Notebook", "ContinueRequest", "LookMouse", "LookStick", "bInvertLook"}
        used = set(re.findall(r"`self\.(\w+)`", det))
        self.assertEqual(used - known, made)
        self.assertLess(script.index("wbp_walk"), script.index("@('bp_detective_walk'"))   # the view first: the detective calls it

    def test_the_walking_view_cannot_be_clicked_and_has_what_the_detective_calls(self):
        import json
        screen = json.loads((UNREAL / "ui" / "screens.json").read_text(encoding="utf-8"))["screens"]["WBP_Walk"]

        def walk(node):
            yield node
            for kid in node.get("children", []):
                yield from walk(kid)
        kinds = {n["type"] for n in walk(screen["tree"])}
        self.assertFalse(kinds & {"Button", "EditableTextBox", "BackgroundBlur"})
        self.assertEqual(screen["zorder"], 0)                                        # under every other screen
        view = code(UNREAL / "ui" / "graphs" / "wbp_walk.dsl")
        for called in set(re.findall(r"WBP_Walk\.(\w+)`", code(WALK))):
            self.assertIn("(event `%s`" % called, view)
        self.assertIn('`Widget.SetVisibility` self "HitTestInvisible"', entry(view, "self.Construct"))
        hidden = {n["name"] for n in walk(screen["tree"]) if n.get("hidden")}
        self.assertEqual(hidden, {"PromptRow", "SayRow", "Card"})
        shaded = {n["name"]: n.get("color") for n in walk(screen["tree"]) if n["name"] in ("PromptRow", "SayRow")}
        self.assertEqual(set(shaded.values()), {"shade"})                            # words never straight on a lit wall                    # only the aim dot until something is due


if __name__ == "__main__":
    unittest.main()
