"""Release paperwork that must never drift: the credits files made from docs/CREDITS.md.

    python -m unittest tests.test_release
"""
import unittest

from tools.release import credits


class Credits(unittest.TestCase):
    def setUp(self):
        self.secs = credits.sections(credits.SOURCE.read_text(encoding="utf-8"))

    def test_every_row_has_what_its_licence_demands(self):
        self.assertEqual(credits.problems(self.secs), [])

    def test_release_files_are_up_to_date(self):
        # If this fails: python -m tools.release.credits
        self.assertEqual(credits.SCREEN.read_text(encoding="utf-8"), credits.screen_text(self.secs))
        self.assertEqual(credits.NOTICES.read_text(encoding="utf-8"), credits.notices_text(self.secs))

    def test_every_cc_by_asset_is_named_on_the_credits_screen(self):
        screen = credits.screen_text(self.secs)
        assets, _ = credits.credited(self.secs)
        cc = [r for r in assets if r["licence"] == "CC BY 4.0"]
        self.assertTrue(cc)
        for r in cc:
            self.assertIn(r["author"], screen)
            self.assertIn(r["link"], screen)

    def test_unplaced_assets_are_not_credited(self):
        screen = credits.screen_text(self.secs)
        for r in self.secs.get("Installed, not placed yet", []):
            self.assertNotIn('"%s"' % r["asset"], screen)

    def test_a_missing_link_or_unknown_licence_is_caught(self):
        secs = {"In the parlor now": [
            {"asset": "A chair", "author": "Someone", "licence": "CC BY 4.0", "used for": "", "link": "fab.com"},
            {"asset": "A lamp", "author": "Someone", "licence": "Made up", "used for": "", "link": "https://x.example/1"}]}
        found = credits.problems(secs)
        self.assertEqual(len(found), 2)

    def test_a_new_section_with_licences_cannot_be_silently_skipped(self):
        secs = {"Music": [{"asset": "A tune", "author": "Someone", "licence": "CC BY 4.0", "used for": "", "link": "https://x.example/2"}]}
        self.assertEqual(len(credits.problems(secs)), 1)

    def test_unplaced_assets_that_would_owe_credit_are_named_for_the_release_check(self):
        names = " ".join(credits.warnings(self.secs))
        for r in self.secs.get(credits.UNPLACED, []):
            if r["licence"] == "CC BY 4.0":
                self.assertIn(r["asset"], names)

    def test_every_sound_that_owes_credit_is_on_the_screen(self):
        import json
        manifest = json.loads(credits.MANIFEST.read_text(encoding="utf-8"))
        screen = credits.screen_text(self.secs)
        # with no record of the import committed, sounds() is every source the importer may take; with one, the sources used
        owing = [r for r in credits.sounds()[0] if r["licence"].startswith("CC BY")]
        self.assertGreater(len(owing), 0)      # fewer since the night's sounds are made in code (render_nature.py)
        for r in owing:
            self.assertIn('"%s" by %s' % (r["asset"], r["author"]), screen)
            self.assertIn("%s, edited. %s" % (r["licence"], r["link"]), screen)
        for lic in {r["licence"] for r in owing}:
            self.assertIn(credits.LICENCES[lic][2], screen)
        if not credits.PROVENANCE.exists():
            every = {src["page"] for slot in manifest["sounds"] for src in slot.get("sources", [])}
            self.assertEqual({r["link"] for r in credits.sounds()[0]}, every)
        for slot in manifest["sounds"]:         # every slot is either sourced with a licence the importer allows, or the studio's own
            self.assertTrue(slot.get("local") or slot.get("sources"), slot["name"])
            for src in slot.get("sources", []):
                self.assertIn(src["licence"], manifest["allowed_licences"])
                self.assertIn(src["licence"], credits.LICENCES)

    def test_a_record_of_what_was_imported_narrows_the_sound_credits(self):
        manifest = {"sounds": [
            {"name": "A", "sources": [{"title": "one", "author": "Ann", "licence": "CC BY 4.0", "page": "https://x.example/1"},
                                      {"title": "two", "author": "Bo", "licence": "CC0 1.0", "page": "https://x.example/2"}]},
            {"name": "B", "sources": [{"title": "one", "author": "Ann", "licence": "CC BY 4.0", "page": "https://x.example/1"}]},
            {"name": "C", "local": "art/audio/original/C.ogg"}]}
        rows, own = credits.sounds(manifest, {})
        self.assertEqual(([r["asset"] for r in rows], own), (["one", "two"], ["C"]))
        self.assertEqual(rows[0]["used for"], "A, B")                                   # one page, credited once
        took = {"A": {"title": "two", "author": "Bo", "licence": "CC0 1.0", "page": "https://x.example/2", "file": "u"}}
        rows, _ = credits.sounds(manifest, took)
        self.assertEqual([(r["asset"], r["used for"]) for r in rows], [("two", "A"), ("one", "B")])
        # a record that names a page the slot does not list (an old entry, a file placed by hand) narrows nothing
        rows, _ = credits.sounds(manifest, {"A": {"title": "x", "author": "Zed", "licence": "CC0 1.0", "page": "https://x.example/9"}})
        self.assertEqual([r["asset"] for r in rows], ["one", "two"])

    def test_typefaces_are_named_and_their_licence_texts_are_in_the_repo(self):
        screen, notices = credits.screen_text(self.secs), credits.notices_text(self.secs)
        faces = self.secs[credits.FONTS]
        self.assertEqual(len(faces), 4)
        for r in faces:
            self.assertIn("%s by %s" % (r["asset"], r["author"]), screen)
            self.assertIn(r["asset"], notices)
            self.assertTrue((credits.ROOT / "art" / "fonts" / r["ships as"].split(": ")[1]).is_file(), r["ships as"])
        used = {f.name.split("-")[0] for f in (credits.ROOT / "art" / "fonts").glob("*.ttf")}
        self.assertEqual(used, {r["asset"].replace(" ", "") for r in faces})            # a new font file needs a row

    def test_software_not_in_the_build_yet_is_left_off_the_screen(self):
        screen = credits.screen_text(self.secs)
        self.assertIn("Unreal Engine", screen)
        self.assertNotIn("MetaHuman", screen)       # joins when Lucia ships (M4); flip "Ships" to yes


if __name__ == "__main__":
    unittest.main()


class DecisionNumbers(unittest.TestCase):
    """docs/DECISIONS.md is quoted by number all over the code. Two decisions once shared D48, two shared
    D50 and D43 was entered twice, because threads working side by side each took the next free number."""

    def test_no_decision_or_proposal_number_is_used_twice(self):
        import re
        from collections import Counter
        from pathlib import Path
        text = (Path(__file__).resolve().parents[1] / "docs" / "DECISIONS.md").read_text(encoding="utf-8")
        heads = re.findall(r"^\*\*([DP]\d+[a-z]?) ", text, re.M)
        self.assertGreater(len(heads), 50)
        twice = sorted(n for n, c in Counter(heads).items() if c > 1)
        self.assertEqual(twice, [], "give one of them the next free number, and move its references")
