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

    def test_software_not_in_the_build_yet_is_left_off_the_screen(self):
        screen = credits.screen_text(self.secs)
        self.assertIn("Unreal Engine", screen)
        self.assertNotIn("MetaHuman", screen)       # joins when Lucia ships (M4); flip "Ships" to yes


if __name__ == "__main__":
    unittest.main()
