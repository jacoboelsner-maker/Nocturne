"""Key remapping (D59, docs/KEYS.md): the helper's Keys list, the editor script that makes the game's input, the
Settings screen's graph and the Blueprint entries must all name the same actions, mappings and keys. The rules
themselves are in tests/test_settings.py; the engine side needs the editor (tests/m8_keys.py).

    python -m unittest tests.test_keys -v
"""
import ast
import json
import re
import unittest
from pathlib import Path

from tools.suspect_brain import first_night, settings as SET

ROOT = Path(__file__).resolve().parent.parent
KEYS_DIR = ROOT / "tools" / "unreal" / "keys"


def assigned(path: Path, name: str):
    """A plain constant from an editor script, read without running it (it needs the editor's `unreal`)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    consts = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                consts[node.targets[0].id] = eval(compile(ast.Expression(node.value), str(path), "eval"), {}, dict(consts))
            except Exception:
                pass
    return consts[name]


def entry(text: str, name: str) -> str:
    i = text.index("(event `%s`" % name)
    depth = 0
    for j in range(i, len(text)):
        depth += {"(": 1, ")": -1}.get(text[j], 0)
        if depth == 0:
            return text[i:j + 1]
    raise AssertionError("unbalanced entry " + name)


def dsl_files():
    return [p for p in (ROOT / "tools").rglob("*.dsl")]


def read(p):
    return Path(p).read_text(encoding="utf-8")


class SameKeysEverywhere(unittest.TestCase):
    def test_the_editor_script_makes_the_helpers_list(self):
        keys = assigned(KEYS_DIR / "setup_keys.py", "KEYS")
        mapping = assigned(KEYS_DIR / "setup_keys.py", "MAPPING")
        self.assertEqual(list(keys), [a for a, _l, _k in SET.ACTIONS])
        for a, label, shown in SET.ACTIONS:
            inner, _ia, script_label = keys[a]
            self.assertEqual(SET.fold(inner), SET.fold(shown), a)          # Unreal's inner name and the shown name: one key
            self.assertEqual(script_label, label, a)
            self.assertEqual(mapping % a, SET.MAPPINGS[a])

    def test_the_editor_test_knows_every_action(self):
        self.assertEqual(assigned(ROOT / "tests" / "m8_keys.py", "ACTIONS"), [a for a, _l, _k in SET.ACTIONS])
        manifest = json.loads(read(ROOT / "tests" / "editor_tests.json"))["tests"]
        self.assertIn("tests/m8_keys.py", [t["file"] for t in manifest])

    def test_defaults_are_their_own_keys_and_none_is_reserved(self):
        shown = [k for _a, _l, k in SET.ACTIONS]
        self.assertEqual(len({SET.fold(k) for k in shown}), len(shown))
        for k in shown:
            self.assertTrue(SET._usable_key(k), k)
        for fixed in SET.FIXED.values():
            self.assertFalse(SET._usable_key(fixed), fixed)                  # Escape cannot be given to an action
        self.assertEqual(first_night.key_words("talk"), "Space")
        self.assertEqual(first_night.key_words("leave"), "Esc")


class NoKeyIsWrittenIntoAGraph(unittest.TestCase):
    """A Blueprint key event names its key, so a key the player moved would still act. Only the gamepad (fixed, D9),
    Escape (fixed) and the editor-only F2 may stay key events."""
    ALLOWED = {"Escape", "F2"}

    def test_no_movable_key_is_a_key_event(self):
        movable = {SET.fold(k) for _a, _l, k in SET.ACTIONS} | {"spacebar"}
        for p in dsl_files():
            for key in re.findall(r"\(event `Key\|([^`]+)`(?! :!delete)", read(p)):
                if key.startswith("Gamepad_") or key in self.ALLOWED:
                    continue
                self.assertNotIn(SET.fold(key), movable, "%s still listens to %s" % (p.relative_to(ROOT), key))

    def test_every_moved_action_has_its_input_action_event(self):
        events = "\n".join(read(p) for p in dsl_files())
        for ia in ("IA_Notebook", "IA_Pause", "IA_Talk", "IA_Interact"):
            self.assertIn("(event `EnhancedInput|/Game/Nocturne/Input/%s`" % ia, events, ia)

    def test_the_copies_are_the_same_entries(self):
        ui = read(ROOT / "tools/unreal/ui/graphs/bp_detective_ui.dsl")
        det = read(KEYS_DIR / "bp_detective_keys.dsl")
        for name in ("OnSavedSettings", "MapKey", "UnmapKey", "EnhancedInput|/Game/Nocturne/Input/IA_Notebook",
                     "EnhancedInput|/Game/Nocturne/Input/IA_Pause"):
            self.assertEqual(entry(det, name), entry(ui, name), name)
        talk = "EnhancedInput|/Game/Nocturne/Input/IA_Talk"
        self.assertEqual(entry(read(KEYS_DIR / "bp_suspect_keys.dsl"), talk), entry(read(ROOT / "tools/unreal/ui/graphs/bp_suspect_ear.dsl"), talk))
        self.assertIn("`self.UnmapKey`", entry(ui, "OnSavedSettings"))

    def test_the_old_key_events_are_deleted_on_the_pc(self):
        """A write keeps entries it leaves out (bp-dsl-docs.txt), so each old key event needs its tombstone, both in
        the step's own files and in the files a full rebuild writes."""
        for f, keys in (("tools/unreal/keys/bp_detective_keys.dsl", ("Tab", "P")), ("tools/unreal/ui/graphs/bp_detective_ui.dsl", ("Tab", "P")),
                        ("tools/unreal/keys/bp_suspect_keys.dsl", ("SpaceBar",)), ("tools/unreal/ui/graphs/bp_suspect_ear.dsl", ("SpaceBar",))):
            for k in keys:
                self.assertIn("(event `Key|%s` :!delete)" % k, read(ROOT / f), f)
        ps = read(KEYS_DIR / "apply_keys.ps1")
        for f in ("setup_keys.py", "add_key_pickers.py", "bp_detective_keys.dsl", "bp_suspect_keys.dsl", "bp_playercontroller.dsl", "wbp_settings.dsl"):
            self.assertIn(f, ps)

    def test_graphs_are_balanced(self):
        for p in list(KEYS_DIR.glob("*.dsl")) + [ROOT / "tools/unreal/bp_playercontroller.dsl", ROOT / "tools/unreal/ui/graphs/wbp_settings.dsl"]:
            text = re.sub(r'"(?:[^"\\]|\\.)*"', '""', "\n".join(l.split(";")[0] if not l.lstrip().startswith(";") else "" for l in read(p).splitlines()))
            self.assertEqual(text.count("("), text.count(")"), p.name)


class TheSettingsScreen(unittest.TestCase):
    def setUp(self):
        self.graph = read(ROOT / "tools/unreal/ui/graphs/wbp_settings.dsl")
        self.screen = json.loads(read(ROOT / "tools/unreal/ui/screens.json"))["screens"]["WBP_Settings"]

    def test_every_row_has_its_change_button_and_is_shown(self):
        names = []
        def walk(n):
            names.append((n["name"], n["type"], n))
            for k in n.get("children", []):
                walk(k)
        walk(self.screen["tree"])
        picks = {name: n for name, kind, n in names if kind == "InputKeySelector"}
        self.assertEqual(set(picks), {"KeyPick_" + a for a, _l, _k in SET.ACTIONS})
        for n in picks.values():
            self.assertEqual((n["gamepad"], n["modifiers"], n["escape"]), (False, False, ["Escape"]))
        for a, _l, _k in SET.ACTIONS:
            self.assertIn(["KeyPick_" + a, "OnKeySelected", "InputKeySelector"], self.screen["events"])
            self.assertIn("(event `self.KeyPick_%s.OnKeySelected`" % a, self.graph)
            self.assertIn('(`self.CaughtKey` "%s" SelectedKey)' % a, self.graph)
            self.assertIn("(event `self.KeyPick_%s.OnIsSelectingKeyChanged`" % a, self.graph)
        self.assertNotIn("Val_key_", entry(self.graph, "self.Construct"))          # the Keys list is no longer hidden
        self.assertEqual(self.screen["variables"]["PendingKey"], "struct:Key")

    def test_only_a_map_line_changes_the_input(self):
        answer = entry(self.graph, "OnAnswer")
        self.assertIn('"map"', answer)
        self.assertIn("BP_Detective.MapKey` kdet", answer)
        self.assertIn("(`self.PendingAction`)", answer)                       # only the answer for the key still held
        self.assertIn("(`self.PendingKey`)", answer)
        self.assertIn('"unmap"', answer)
        caught = entry(self.graph, "CaughtKey")
        self.assertNotIn("MapKey", caught)                                    # the helper decides first
        self.assertIn("Key_GetDisplayName", caught)
        self.assertIn("Key_IsValid", caught)
        for name in ("MapKey", "UnmapKey"):
            self.assertIn("IsMappingContextRegistered", entry(read(ROOT / "tools/unreal/ui/graphs/bp_detective_ui.dsl"), name))


if __name__ == "__main__":
    unittest.main()
