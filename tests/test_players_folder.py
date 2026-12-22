"""A helper run from the source tree must not write the player's own folder (a helper started by hand for
editor play wrote test nights over the save on 2026-12-21). tools/suspect_brain/server.py,
keep_out_of_the_players_folder."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.suspect_brain import keystore, server
from tools.suspect_brain.saves import Saves


class TheSourceTreeHelperKeepsOut(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        if os.name == "nt":
            self.players = self.home / "AppData" / "Roaming" / "Nocturne"
        else:
            self.players = self.home / ".config" / "nocturne"
        self.players.mkdir(parents=True)
        (self.players / "save.json").write_text("the player's own night", encoding="utf-8")
        (self.players / "ai_settings.json").write_text("{}", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in (keystore.SETTINGS_DIR_ENV, "APPDATA")}
        env["APPDATA"] = str(self.home / "AppData" / "Roaming")
        self.patches = [mock.patch.dict(os.environ, env, clear=True),
                        mock.patch.object(Path, "home", return_value=self.home),
                        mock.patch.object(tempfile, "gettempdir", return_value=tempfile.mkdtemp())]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()

    def test_from_the_source_tree_the_night_is_kept_elsewhere(self):
        self.assertEqual(keystore.settings_dir(), self.players)
        folder = server.keep_out_of_the_players_folder(released=False)
        self.assertTrue(folder)
        self.assertNotEqual(Path(folder).resolve(), self.players.resolve())
        self.assertEqual(keystore.settings_dir(), Path(folder))
        self.assertNotEqual(Saves().path.parent.resolve(), self.players.resolve())
        self.assertEqual((self.players / "save.json").read_text(encoding="utf-8"), "the player's own night")
        self.assertTrue((Path(folder) / "ai_settings.json").exists())      # the chosen AI comes along as a copy

    def test_the_released_game_uses_the_players_folder(self):
        self.assertEqual(server.keep_out_of_the_players_folder(released=True), "")
        self.assertEqual(keystore.settings_dir(), self.players)

    def test_it_can_be_told_to_use_the_players_folder(self):
        self.assertEqual(server.keep_out_of_the_players_folder(released=False, allowed=True), "")
        self.assertEqual(keystore.settings_dir(), self.players)

    def test_a_folder_already_named_is_left_alone(self):
        named = tempfile.mkdtemp()
        os.environ[keystore.SETTINGS_DIR_ENV] = named
        self.assertEqual(server.keep_out_of_the_players_folder(released=False), "")
        self.assertEqual(keystore.settings_dir(), Path(named))

    @unittest.skipUnless(os.name == "nt", "APPDATA is how the packaged test runs redirect, on Windows")
    def test_appdata_pointed_elsewhere_is_left_alone(self):
        other = tempfile.mkdtemp()
        os.environ["APPDATA"] = other
        self.assertEqual(server.keep_out_of_the_players_folder(released=False), "")
        self.assertEqual(keystore.settings_dir(), Path(other) / "Nocturne")

    def test_the_helper_asks_at_start(self):
        src = Path(server.__file__).read_text(encoding="utf-8")
        self.assertIn("keep_out_of_the_players_folder(RELEASED, args.players_folder)", src)


if __name__ == "__main__":
    unittest.main()
