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
        owing = [src for slot in manifest["sounds"] for src in slot.get("sources", []) if src["licence"].startswith("CC BY")]
        self.assertGreater(len(owing), 5)
        for src in owing:                       # no provenance committed: every source the importer may take is named
            self.assertIn('"%s" by %s' % (src["title"], src["author"]), screen)
            self.assertIn("%s, edited. %s" % (src["licence"], src["page"]), screen)
        for lic in {src["licence"] for src in owing}:
            self.assertIn(credits.LICENCES[lic][2], screen)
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
