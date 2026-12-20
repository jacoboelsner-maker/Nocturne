"""The accessibility audit (tools/release/accessibility.py, docs/release/ACCESSIBILITY.md).

Two kinds of test. The first holds the sums to published values, so a wrong formula cannot pass quietly.
The second holds the game's data to what passes today: a NEW failure (a faint new text style, a line
without a subtitle) fails here, and so does a known
failure that has been fixed but is still on the allow-list. What fails today is listed in the tool's
KNOWN with a reason each, and does not make this red.

The pairs of colours that mean different things, and the second cue each has, are typed by hand in the
tool: a new such pair on a screen is not found by itself. None of this looks at a screen. What needs the editor is listed in the document.

    python -m unittest tests.test_accessibility -v
"""
import json
import tempfile
import unittest
from pathlib import Path

from tools.release import accessibility as acc

ROOT = Path(__file__).parent.parent


class Sums(unittest.TestCase):
    def test_contrast_of_black_on_white_is_21_and_of_a_colour_on_itself_is_1(self):
        self.assertAlmostEqual(acc.contrast(acc.parse("#000000"), acc.parse("#FFFFFF")), 21.0, places=6)
        self.assertAlmostEqual(acc.contrast(acc.parse("#C2375B"), acc.parse("#C2375B")), 1.0, places=6)

    def test_contrast_matches_wcags_own_worked_example(self):
        # WCAG technique G18: #777777 on white is 4.48:1, the well-known near miss; #767676 just passes.
        self.assertAlmostEqual(acc.contrast(acc.parse("#777777"), acc.parse("#FFFFFF")), 4.48, places=2)
        self.assertGreaterEqual(acc.contrast(acc.parse("#767676"), acc.parse("#FFFFFF")), 4.5)

    def test_a_see_through_colour_is_mixed_with_what_is_under_it(self):
        half = acc.over(acc.parse("#FFFFFF80"), acc.parse("#000000"))
        self.assertEqual(acc.to_hex(half), "#808080")
        self.assertEqual(acc.to_hex(acc.over(acc.parse("#12345600"), acc.parse("#ABCDEF"))), "#ABCDEF")

    def test_colour_difference_matches_the_published_test_pairs(self):
        # Sharma, Wu and Dalal (2005), table 1: pairs 1, 7 and 17.
        for a, b, want in (((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425),
                           ((50, 0, 0), (50, -1, 2), 2.3669),
                           ((50, 2.5, 0), (50, 3.2592, 0.335), 1.0)):
            self.assertAlmostEqual(acc.ciede2000(a, b), want, places=3)
        self.assertEqual(acc.ciede2000((40, 10, -5), (40, 10, -5)), 0.0)

    def test_lab_of_white_and_of_pure_red(self):
        L, a, b = acc.lab(acc.parse("#FFFFFF"))
        self.assertAlmostEqual(L, 100, places=1)
        self.assertAlmostEqual(a, 0, places=1)
        self.assertAlmostEqual(b, 0, places=1)
        L, a, b = acc.lab(acc.parse("#FF0000"))
        self.assertAlmostEqual(L, 53.24, places=1)
        self.assertAlmostEqual(a, 80.09, places=0)
        self.assertAlmostEqual(b, 67.20, places=0)

    def test_colour_blindness_keeps_greys_and_loses_red_against_green(self):
        for kind in acc.MACHADO:
            for row in acc.MACHADO[kind]:
                self.assertAlmostEqual(sum(row), 1.0, places=4)          # so white stays white
            self.assertEqual(acc.to_hex(acc.simulate(acc.parse("#808080"), kind)), "#808080")
        # Pure red seen with protanopia, by Machado's matrix on linear light: (0.152, 0.115, 0) -> sRGB.
        self.assertEqual(acc.to_hex(acc.simulate(acc.parse("#FF0000"), "protanopia")), "#6D5F00")
        red, green = acc.parse("#C2375B"), acc.parse("#2D5A3A")           # the theme's red and green
        normal = acc.difference(red, green)
        for kind in ("protanopia", "deuteranopia"):
            self.assertLess(acc.difference(acc.simulate(red, kind), acc.simulate(green, kind)), normal / 3)

    def test_words_are_measured_from_the_font_files(self):
        theme = acc.load()["theme"]
        f = acc.face(theme, "Jost")
        self.assertGreater(f.units, 0)
        self.assertLess(f.em("i"), f.em("m"))
        one, two = acc.width(theme, "Connect", "p_body"), acc.width(theme, "ConnectConnect", "p_body")
        self.assertAlmostEqual(two, 2 * one, places=3)
        self.assertAlmostEqual(acc.width(theme, "Connect", "p_body", 1.5), 1.5 * one, places=3)
        # widely spaced capitals are wider than the same word plain; every face in the theme can be read
        for font in theme["fonts"]:
            self.assertGreater(acc.face(theme, font).em("a"), 0.2, font)
        self.assertGreater(acc.width(theme, "Accuse", "btn_dark"), acc.width(theme, "Accuse", "p_body") * 17 / 21)

    def test_a_png_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "s.png"
            acc.swatch(out)
            data = out.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(data[12:16], b"IHDR")


class TheGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = acc.audit()

    def test_nothing_new_fails_and_nothing_fixed_is_still_excused(self):
        self.assertEqual(self.a["new"], [], "new accessibility failures: fix them, or add them to KNOWN with a reason")
        self.assertEqual(self.a["fixed"], [], "these no longer fail: take them out of KNOWN in tools/release/accessibility.py")

    def test_only_the_known_text_styles_fail_anywhere(self):
        self.assertEqual({tuple(x) for x in self.a["failing_styles"]}, acc.KNOWN_STYLES)

    def test_every_known_failure_says_why(self):
        for key, why in acc.KNOWN.items():
            self.assertRegex(why, r"F-\d", key)
            self.assertGreater(len(why), 30, key)

    def test_every_text_style_in_use_is_checked_on_every_screen(self):
        data = acc.load()
        screens = {r["screen"] for r in self.a["contrast"]}
        self.assertLessEqual(set(data["screens"]) | set(data["restyle"]), screens)
        used = {w["style"] for s in data["screens"].values() for w in acc._walk(s["tree"]) if w.get("style")}
        used |= {w["style"] for ws in data["restyle"].values() for w in ws.values() if w.get("style")}
        self.assertLessEqual(used, {r["style"] for r in self.a["contrast"]})

    def test_what_the_player_reads_most_is_well_clear_of_the_line(self):
        by = {r["id"]: r for r in self.a["contrast"]}
        # the suspect's words and the typed question, on the interview shade, even over a bright room
        for w in ("SuspectLine", "PlayerInput", "SuspectName"):
            for case in ("dark", "bright"):
                r = by["contrast:WBP_Interview/%s/%s" % (w, case)]
                self.assertGreaterEqual(r["ratio"], 4.5, r["id"])
        # ink on paper: notebook rows, the accusation, settings, credits
        for r in self.a["contrast"]:
            if r["case"] == "paper" and r["state"] == "" and r["style"] in ("type", "type_big", "p_body", "p_h", "p_h3", "p_name"):
                self.assertGreaterEqual(r["ratio"], 7.0, r["id"])
        # subtitles pass on the two backgrounds that are a background
        for back in ("soft", "solid"):
            for case in ("dark", "bright"):
                self.assertTrue(by["contrast:Subtitles/%s/%s" % (back, case)]["ok"])

    def test_red_against_amber_survives_every_kind_of_colour_blindness_and_has_words(self):
        r = next(x for x in self.a["colour"] if x["id"] == "colour:accuse_vs_confirm")
        self.assertFalse(r["hard_to_tell"])
        self.assertEqual(r["second_cue"], "words")

    def test_only_the_picked_row_is_told_by_colour_alone(self):
        alone = [r["id"] for r in self.a["colour"] if not r["ok"]]
        self.assertEqual(alone, ["colour:picked_vs_unpicked"])
        for r in self.a["colour"]:
            if r["hard_to_tell"] and r["ok"]:
                self.assertTrue(r["second_cue"], r["id"])

    def test_every_meaning_pair_names_colours_the_theme_still_has(self):
        theme = acc.load()["theme"]
        for p in acc.meaning_pairs(theme):
            self.assertTrue(p["where"] and p["means"] and p["detail"], p["id"])
        for name in acc.SWATCH_COLOURS + ["photo_lucia", "photo_nico", "photo_enzo", "paper2", "inkrule", "rule", "shade"]:
            self.assertIn(name, theme["colors"])

    def test_written_subtitles_keep_their_rules(self):
        by = {r["id"]: r for r in self.a["subtitles"]}
        for key in ("every_line", "speaker", "two_lines", "sound_beats", "captions_table", "subtitles_default_on",
                    "subtitle_options", "width:small", "width:medium", "width:large"):
            self.assertTrue(by["subtitle:" + key]["ok"], by["subtitle:" + key])

    def test_the_largest_subtitle_meets_steams_figure(self):
        # Steam's "Adjustable Text Size" asks for text that can reach 38 px at 1080p.
        self.assertGreaterEqual(max(acc.SUBTITLE_PX.values()), 38)
        self.assertEqual(acc.SUBTITLE_PX["medium"], acc.load()["theme"]["text"]["subtitle"]["px"])

    def test_the_audits_choices_are_the_settings_choices(self):
        from tools.suspect_brain import settings as SET
        self.assertEqual(list(acc.TEXT_SCALE), [v for v, _ in SET.ROWS["text_size"][2]])
        self.assertEqual(list(acc.SUBTITLE_PX), [v for v, _ in SET.ROWS["subtitle_size"][2]])
        self.assertEqual(list(acc.SUBTITLE_BACK), [v for v, _ in SET.ROWS["subtitle_back"][2]])

    def test_at_normal_size_only_the_known_boxes_are_tight(self):
        tight = sorted(r["id"] for r in self.a["fit"] if not r["ok"] and r["size"] == "normal")
        self.assertEqual(tight, ["fit:WBP_Settings/Tab_controls/height/normal"])

    def test_controls_and_motion_hold(self):
        bad = [r["id"] for r in self.a["controls"] if not r["ok"]]
        self.assertEqual(bad, ["controls:hint_seconds"])

    def test_the_report_can_be_written_both_ways(self):
        json.dumps(self.a)
        md = acc.markdown(self.a)
        for head in ("Contrast of words", "Subtitles on each background", "Colours that mean different things",
                     "Larger text", "Subtitles, captions and pace", "Controls, timing and motion"):
            self.assertIn(head, md)

    def test_the_document_names_every_known_failure(self):
        doc = (ROOT / "docs" / "release" / "ACCESSIBILITY.md").read_text(encoding="utf-8")
        for why in acc.KNOWN.values():
            import re
            for f in re.findall(r"F-\d+", why):
                self.assertIn("**" + f, doc, f)


if __name__ == "__main__":
    unittest.main()
