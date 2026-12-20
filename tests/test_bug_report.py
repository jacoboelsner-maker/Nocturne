"""The player's problem report (tools/release/bug_report.py, docs/release/BUG_REPORTS.md): one zip on the
Desktop with the logs and crash files, and with every key, the user's name and the PC's name taken out.

    python -m unittest tests.test_bug_report -v
"""
import io
import os
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

from tools.release import bug_report as br

USER = "Giulietta"
PC = "VILLA-PC-07"
KEYS = {
    "anthropic": "sk-ant-api03-ZZtestZZ0123456789abcdefABCDEF_-xyz",
    "openai": "sk-proj-ZZtestZZ0123456789abcdefABCDEFGH",
    "xai": "xai-ZZtestZZ0123456789abcdefABCDEFGHIJ",
    "google": "AIzaSyZZtestZZ0123456789abcdefABCDEFGHI",
    "google_new": "AQ.ZZtestZZ0123456789abcdefABCDEFGHIJKL",
    "bearer": "ZZbearerZZ-odd.shape/123",
    "header": "ZZheaderZZ-odd.shape/456",
    "query": "ZZqueryZZ-odd.shape/789",
    "json": "ZZjsonZZ-odd.shape/000",
}
SECRETS = list(KEYS.values()) + [USER, PC]


def game_log() -> str:
    return "\n".join([
        "LogInit: Display: Running engine for game: Nocturne",
        rf"LogInit: Base Directory: C:\Users\{USER}\AppData\Local\Nocturne\Saved",
        rf"LogInit: Computer: {PC}",
        f"LogHttp: sent with {KEYS['anthropic']} and {KEYS['openai']}",
        f"LogHttp: {KEYS['xai']} {KEYS['google']} {KEYS['google_new']}",
        f"LogHttp: Authorization: Bearer {KEYS['bearer']}",
        f"LogHttp: x-api-key: {KEYS['header']}",
        f"LogHttp: GET https://example.invalid/v1/models?alt=sse&key={KEYS['query']}&x=1",
        f'LogHttp: {{"api_key": "{KEYS["json"]}"}}',
        "LogNocturne: KEEP-THIS-LINE the parlor loaded in 3.2 s",
    ]) + "\n"


class Report(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.local, self.roaming = self.root / "Local", self.root / "Roaming"
        self.game, self.desk = self.root / "Game", self.root / "Desktop"
        logs = self.local / "Nocturne" / "Saved" / "Logs"
        logs.mkdir(parents=True)
        (logs / "Nocturne.log").write_text(game_log(), encoding="utf-8")
        (logs / "Nocturne-backup-2026.12.19.log").write_text("older\n" + game_log(), encoding="utf-8")
        (self.local / "Nocturne" / "helper.log").write_text(
            f"21:00:01 launcher: Python 3.14 at C:\\Users\\{USER}\\Games\\Nocturne\\Helper\\python\\pythonw.exe\n"
            "21:00:02 helper listening on http://127.0.0.1:8765\n", encoding="utf-8")
        (self.local / "Nocturne" / "helper.previous.log").write_text("21:00:00 earlier run\n", encoding="utf-8")
        crash = self.local / "Nocturne" / "Saved" / "Crashes" / "UECC-Windows-ABCDEF0123"
        crash.mkdir(parents=True)
        (crash / "CrashContext.runtime-xml").write_text(
            f"<FGenericCrashContext><UserName>{USER}</UserName><MachineName>{PC}</MachineName>"
            f"<BaseDir>C:/Users/{USER}/Games/Nocturne/</BaseDir><ErrorMessage>KEEP-THIS-ERROR</ErrorMessage>"
            "</FGenericCrashContext>", encoding="utf-8")
        (crash / "Nocturne.log").write_text(game_log(), encoding="utf-8")
        dump = (b"MDMP\x93\xa7" + os.urandom(64) + KEYS["anthropic"].encode() + b"\x00\x01"
                + KEYS["google"].encode("utf-16-le") + b"\xff" + USER.encode("utf-16-le") + b"\x00\x00"
                + f"C:\\Users\\{USER}\\x.dll".encode() + b"\x00" + PC.encode() + b"\x00" + PC.encode("utf-16-le")
                + b"TAIL-MARK")
        (crash / "UEMinidump.dmp").write_bytes(dump)
        self.dump_size = len(dump)
        (self.roaming / "Nocturne").mkdir(parents=True)
        (self.roaming / "Nocturne" / "settings.json").write_text('{"subtitles": "on", "key_notebook": "Tab"}', encoding="utf-8")
        (self.roaming / "Nocturne" / "ai_settings.json").write_text('{"service": "claude", "model": "small"}', encoding="utf-8")
        (self.game / "Helper").mkdir(parents=True)
        (self.game / "build.txt").write_text("Nocturne 0.8.0 build 412\n", encoding="utf-8")
        (self.game / "Helper" / "manifest.json").write_text('{"size_mb": 80}', encoding="utf-8")

    def make(self, **kw):
        kw.setdefault("system", lambda: f"System: Windows-11\nComputer: {PC}\nGraphics: Example 4070\n")
        kw.setdefault("note", f"It froze when I asked Lucia. My key is {KEYS['openai']}")
        r = br.make_report(self.local, self.roaming, self.game, self.desk, USER, PC, **kw)
        with zipfile.ZipFile(r["zip"]) as z:
            return r, {n: z.read(n) for n in z.namelist()}

    def test_the_zip_holds_what_the_readme_says(self):
        r, members = self.make()
        self.assertEqual(r["zip"].parent, self.desk)
        self.assertRegex(r["zip"].name, r"^Nocturne-report-\d{8}-\d{6}\.zip$")
        for want in ("logs/Nocturne.log", "logs/Nocturne-backup-2026.12.19.log", "helper/helper.log",
                     "helper/helper.previous.log", "settings/settings.json", "settings/ai_settings.json",
                     "build/build.txt", "build/manifest.json", "system.txt", "what_happened.txt", "README.txt",
                     "crashes/UECC-Windows-ABCDEF0123/CrashContext.runtime-xml",
                     "crashes/UECC-Windows-ABCDEF0123/Nocturne.log", "crashes/UECC-Windows-ABCDEF0123/UEMinidump.dmp"):
            self.assertIn(want, members)
        readme = members["README.txt"].decode()
        for name in members:
            if name != "README.txt":
                self.assertIn(name, readme)
        self.assertIn("not been sent", readme)
        self.assertEqual(r["left_out"], [])

    def test_no_key_user_name_or_pc_name_in_any_byte(self):
        r, members = self.make()
        with open(r["zip"], "rb") as f:
            whole = f.read()
        for secret in SECRETS:
            for where, data in list(members.items()) + [("the zip itself", whole)]:
                low = data.lower()
                self.assertNotIn(secret.lower().encode(), low, f"{secret} in {where}")
                self.assertNotIn(secret.lower().encode("utf-16-le"), low, f"{secret} (two-byte) in {where}")
            self.assertFalse(any(secret.lower() in n.lower() for n in members))
        self.assertGreater(r["removed"], 10)
        # What matters to the team is still there.
        log = members["logs/Nocturne.log"].decode()
        self.assertIn("KEEP-THIS-LINE the parlor loaded", log)
        self.assertIn(r"C:\Users\<user>\AppData", log)
        self.assertIn("Bearer <removed>", log)
        self.assertIn("alt=sse&key=<removed>&x=1", log)
        self.assertIn("KEEP-THIS-ERROR", members["crashes/UECC-Windows-ABCDEF0123/CrashContext.runtime-xml"].decode())
        self.assertIn("It froze when I asked Lucia", members["what_happened.txt"].decode())
        self.assertIn('"key_notebook": "Tab"', members["settings/settings.json"].decode())

    def test_a_crash_dump_keeps_its_size_and_layout(self):
        _, members = self.make()
        dump = members["crashes/UECC-Windows-ABCDEF0123/UEMinidump.dmp"]
        self.assertEqual(len(dump), self.dump_size)
        self.assertTrue(dump.startswith(b"MDMP\x93\xa7"))
        self.assertTrue(dump.endswith(b"TAIL-MARK"))
        self.assertIn(b"C:\\Users\\xxxxxxxxx\\x.dll", dump)

    def test_shared_folders_and_short_names_are_left_alone(self):
        red = br.Redactor("Al", "PC")
        s = red.text(r"C:\Users\Public\Documents and C:\Users\Al\Saved; also Always and PCM audio")
        self.assertEqual(s, r"C:\Users\Public\Documents and C:\Users\<user>\Saved; also Always and PCM audio")

    def test_a_two_word_folder_name_goes_whole(self):
        red = br.Redactor("John", "")
        out = red.text(r"Loading C:\Users\John Smith\AppData\Local\Nocturne\x.log" + "\nnext line")
        self.assertNotIn("Smith", out)
        self.assertIn(r"C:\Users\<user>\AppData", out)
        self.assertIn("next line", out)
        dump = br.Redactor("John", "").raw(r"C:\Users\John Smith\x.dll".encode("utf-16-le") + b"\x00\x00KEEP")
        self.assertNotIn("Smith".encode("utf-16-le"), dump)
        self.assertIn("x.dll".encode("utf-16-le"), dump)
        self.assertTrue(dump.endswith(b"KEEP"))

    def test_a_short_name_is_a_whole_word_only(self):
        red = br.Redactor("Tim", "")
        self.assertEqual(red.text("LogRuntime: Tim opened VCRUNTIME140.dll at runtime"),
                         "LogRuntime: <user> opened VCRUNTIME140.dll at runtime")
        dump = b"\x01VCRUNTIME140.dll\x00Tim\x00" + "VCRUNTIME140.dll".encode("utf-16-le") + b"\x00\x00" + "Tim".encode("utf-16-le")
        out = red.raw(dump)
        self.assertEqual(len(out), len(dump))
        self.assertIn(b"VCRUNTIME140.dll\x00xxx\x00", out)
        self.assertIn("VCRUNTIME140.dll".encode("utf-16-le"), out)
        self.assertNotIn("Tim".encode("utf-16-le") , out[-6:])

    def test_two_byte_logs_with_no_mark_and_cut_logs(self):
        key = KEYS["anthropic"]
        text = ("first line\n" + f"x-api-key: {key}\n" + r"C:\Users\Giulietta\a" + "\nKEEP-ME\n")
        for data, cut in ((text.encode("utf-16-le"), False),            # no mark at the start
                          (text.encode("utf-16-le")[1:], True),          # cut in the middle of a letter
                          (text.encode("utf-16"), False),
                          (key[7:].encode() + b" tail of a key\n" + text.encode(), True)):   # cut in the middle of a key
            out = br.Redactor(USER, PC).text(br.decode(data, cut))
            self.assertIn("KEEP-ME", out)
            self.assertNotIn(key[10:], out)
            self.assertNotIn("Giulietta", out)
            if cut:
                self.assertNotIn("tail of a key", out)                   # the first, partial line is dropped

    def test_header_values_go_from_a_dump_too(self):
        secret = "Zq9" * 9
        for lead in ("Authorization: Bearer ", "x-api-key: ", "https://example.test/v1?alt=sse&key="):
            for enc in ("utf-8", "utf-16-le"):
                dump = b"\x07\x00" + (lead + secret).encode(enc) + b"\x00\x00after"
                out = br.Redactor("", "").raw(dump)
                self.assertEqual(len(out), len(dump))
                self.assertNotIn(secret.encode(enc), out, (lead, enc))
                self.assertTrue(out.endswith(b"after"))

    @unittest.skipUnless(hasattr(os, "symlink"), "no links here")
    def test_links_are_never_followed_and_a_crash_folder_is_bounded(self):
        outside = self.root / "elsewhere"
        outside.mkdir()
        (outside / "private.txt").write_text("NOT-FOR-THE-REPORT", encoding="utf-8")
        crash = self.local / "Nocturne" / "Saved" / "Crashes" / "UECC-Windows-ABCDEF0123"
        try:
            os.symlink(outside, crash / "way-out", target_is_directory=True)
            os.symlink(outside / "private.txt", crash / "linked.txt")
            os.symlink(outside / "private.txt", self.local / "Nocturne" / "Saved" / "Logs" / "zz-linked.log")
        except OSError:
            self.skipTest("links need rights this account lacks")
        for i in range(br.CRASH_FILES + 5):
            (crash / f"filler-{i:03}.txt").write_text("x", encoding="utf-8")
        r, members = self.make()
        self.assertFalse(any(b"NOT-FOR-THE-REPORT" in data for data in members.values()))
        self.assertFalse(any("way-out" in n or "linked" in n for n in members))
        self.assertLessEqual(sum(n.startswith("crashes/UECC-Windows-ABCDEF0123/") for n in members), br.CRASH_FILES)
        self.assertTrue(any("more than" in why for _, why in r["left_out"]))

    def test_names_beside_other_letters_and_names_with_accents(self):
        red = br.Redactor("Giulietta", "VILLA-PC-07")
        out = red.text("mail giulietta92@example.test host GiuliettaPC and VILLA-PC-07-LONGER")
        self.assertNotIn("iuliett", out.lower())
        self.assertNotIn("VILLA-PC-07", out)
        for name in ("Jos\u00e9", "Zo\u00eb", "\u0141ukasz"):
            dump = b"\x01\x02" + name.encode("utf-16-le") + b"\x00\x00" + name.encode("utf-8") + b"\x00KEEP"
            out = br.Redactor(name, "").raw(dump)
            self.assertEqual(len(out), len(dump))
            self.assertNotIn(name.encode("utf-16-le"), out, name)
            self.assertNotIn(name.encode("utf-8"), out, name)
            self.assertTrue(out.endswith(b"KEEP"))

    def test_two_byte_text_that_is_not_recognised_still_loses_its_key(self):
        key = KEYS["openai"]
        data = ("\u4e2d\u6587" * 3000 + "\n" + f"x-api-key: {key}\nKEEP-ME\n").encode("utf-16-le")
        out = br.Redactor(USER, PC).text(br.decode(data))
        self.assertNotIn(key[8:], out)
        self.assertNotIn(key[8:], out.replace("\x00", ""))

    def test_only_searchable_kinds_leave_a_crash_folder(self):
        crash = self.local / "Nocturne" / "Saved" / "Crashes" / "UECC-Windows-ABCDEF0123"
        (crash / "Capture.zip").write_bytes(b"PK\x03\x04 packed, cannot be searched")
        (crash / "Report.wer").write_bytes(("\ufeff" + f"MachineName={PC}\r\nKEEP-WER\r\n").encode("utf-16-le"))
        r, members = self.make()
        self.assertNotIn("crashes/UECC-Windows-ABCDEF0123/Capture.zip", members)
        self.assertTrue(any(n.endswith("Capture.zip") for n, _ in r["left_out"]))
        wer = members["crashes/UECC-Windows-ABCDEF0123/Report.wer"].decode()
        self.assertIn("KEEP-WER", wer)
        self.assertNotIn(PC, wer)

    def test_size_limits(self):
        logs = self.local / "Nocturne" / "Saved" / "Logs"
        (logs / "Nocturne.log").write_text("START-MARK\n" + "x" * 5000 + "\nEND-MARK\n", encoding="utf-8")
        r, members = self.make(max_text=1000)
        log = members["logs/Nocturne.log"].decode()
        self.assertIn("END-MARK", log)
        self.assertNotIn("START-MARK", log)
        self.assertIn("Only the last", log)

        r, members = self.make(max_dump=50)
        self.assertNotIn("crashes/UECC-Windows-ABCDEF0123/UEMinidump.dmp", members)
        self.assertTrue(any(n.endswith("UEMinidump.dmp") and "too large" in why for n, why in r["left_out"]))
        self.assertIn("UEMinidump.dmp: too large", members["README.txt"].decode())

        r, members = self.make(max_total=1500)
        self.assertLessEqual(sum(len(v) for n, v in members.items() if n != "README.txt"), 1500)
        self.assertTrue(r["left_out"])
        self.assertIn("README.txt", members)
        # The crash folder's small text files go in before its dump.
        r, members = self.make(max_total=sum(len(v) for n, v in self.make()[1].items()
                                             if n != "README.txt" and not n.endswith(".dmp")) + 10)
        self.assertIn("crashes/UECC-Windows-ABCDEF0123/CrashContext.runtime-xml", members)
        self.assertNotIn("crashes/UECC-Windows-ABCDEF0123/UEMinidump.dmp", members)

    def test_only_the_newest_crash_folders(self):
        crashes = self.local / "Nocturne" / "Saved" / "Crashes"
        for i in range(4):
            d = crashes / f"UECC-Windows-OLD{i}"
            d.mkdir()
            (d / "CrashContext.runtime-xml").write_text("<x/>", encoding="utf-8")
            os.utime(d, (1000 + i, 1000 + i))
        _, members = self.make()
        folders = {n.split("/")[1] for n in members if n.startswith("crashes/")}
        self.assertEqual(folders, {"UECC-Windows-ABCDEF0123", "UECC-Windows-OLD3"})

    def test_nothing_on_the_pc_still_makes_a_report(self):
        empty = self.root / "empty"
        r = br.make_report(empty / "L", empty / "R", empty / "G", self.desk, USER, PC, system=lambda: "System: x\n")
        with zipfile.ZipFile(r["zip"]) as z:
            self.assertEqual(sorted(z.namelist()), ["README.txt", "system.txt"])
            self.assertIn("No crash folder was found", z.read("README.txt").decode())

    def test_an_unreadable_file_or_a_failing_system_summary_does_not_stop_it(self):
        # A folder where a log should be cannot be read as a file, on any system and as any user.
        (self.local / "Nocturne" / "helper.7.log").mkdir()
        (self.local / "Nocturne" / "Saved" / "Logs" / "Broken.log").mkdir()

        def broken():
            raise RuntimeError("no graphics card answered")
        r, members = self.make(system=broken)
        self.assertIn("logs/Nocturne.log", members)
        self.assertIn("helper/helper.log", members)
        names = [n for n, _ in r["left_out"]]
        self.assertIn("system.txt", names)
        self.assertIn("helper/helper.7.log", names)
        self.assertIn("Left out:", members["README.txt"].decode())

    def test_the_real_system_summary_never_raises(self):
        self.assertIn("System:", br.system_summary())

    def test_it_never_touches_the_key_store(self):
        src = Path(br.__file__).read_text(encoding="utf-8")
        code = src.split('"""', 2)[2]               # past the description at the top
        for word in ("keystore", "CredRead", "advapi32", "suspect_brain", "urllib", "http.client", "socket", "smtplib"):
            self.assertNotIn(word, code, f"the report tool must not use {word}")

    def test_the_command_line(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = br.main(["--quiet", "--note", "froze", "--local", str(self.local), "--roaming", str(self.roaming),
                            "--game-dir", str(self.game), "--out", str(self.desk), "--user", USER, "--computer", PC])
        self.assertEqual(code, 0)
        self.assertIn("Nothing is sent", out.getvalue())
        self.assertEqual(len(list(self.desk.glob("Nocturne-report-*.zip"))), 1)
        self.assertNotIn(USER, out.getvalue().replace(str(self.root), ""))


if __name__ == "__main__":
    unittest.main()
