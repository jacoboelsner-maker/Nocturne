# The conversation helper in the released game

Decision D20. The suspects' minds are the Python program in `tools/suspect_brain`. A player's PC has no Python, and the game is Blueprints only (D8). So the game ships with its own copy of Python in a folder, and a small launcher starts both.

## What the player gets

```
Nocturne\
  Play Nocturne.cmd        what the player starts (a store's Play button runs the same line)
  Report a problem.cmd     gathers logs and crash files into a zip on the Desktop; sends nothing (BUG_REPORTS.md)
  Nocturne.exe             the game
  Nocturne\ Engine\        the game's own folders
  Helper\
    python\                Python 3.14, the Python Software Foundation's own Windows package
    app\                   tools/suspect_brain, the launcher (launch.py) and the report tool (report.py)
    site\                  Anthropic's SDK and the 15 libraries it needs (the Claude route)
    licenses\              the licence of everything in Helper
    manifest.json          exactly what went in, with versions and checksums
    README.txt             two paragraphs for a curious player
  THIRD_PARTY_NOTICES.txt  every asset, author, licence and source
  Licenses\Fonts\          the licence text of each typeface
```

`Helper` is about 65 MB, and 80 MB once its code is compiled ahead for a quicker start. Nothing is installed: no installer runs and nothing is written to the registry. Outside the game's folder the helper leaves only its log, the small settings file, the saved night (`save.json` and `save.previous.json` beside the settings; `SAVE_GAME.md`) and the saved key (below). That copy of Python loads code from `Helper` only. A file named `python314._pth` lists the four folders it may read and switches off every Python setting of the PC it runs on, so a player's own Python (or none at all) makes no difference.

## What happens on Play

1. `Play Nocturne.cmd` starts `Helper\python\pythonw.exe Helper\app\launch.py` and closes. `pythonw` has no window.
2. The launcher opens the helper on this PC only (127.0.0.1). It asks for port 8765 and takes any free port if another program holds that one.
3. It starts `Nocturne.exe` and adds `-NocturneHelperPort=<port>` to the command line. Anything the player or the store adds (`-windowed`, a resolution) is handed on untouched.
4. When the game has closed, the launcher closes the helper and ends. It waits for the real game program, not only for the small `Nocturne.exe` starter Unreal puts at the top of a build.

If the helper cannot start, the game still starts, and the reason is in the log. If `Nocturne.exe` is not beside `Helper`, the player gets one plain message box.

The launcher's notes go to `%LOCALAPPDATA%\Nocturne\helper.log` (the run before is kept as `helper.previous.log`). The helper logs nothing a player typed and never a key (a test sends a marked key and marked words through every route and searches the log). A saved key stays where `keystore.py` already puts it, in Windows Credential Manager; `%APPDATA%\Nocturne` holds only which service and model were chosen.

## Building it

The nightly does it: after the Shipping build is packaged, `tools\nightly.cmd` runs the line below and reports it as "Conversation helper in the Shipping build".

```
python -m tools.release.bundle_helper --out builds\Windows-Shipping\Windows
```

It needs any Python 3.10 or newer on the build PC (the one inside Unreal Engine will do) and, the first time, the internet for two kinds of download:

- Python itself, from nuget.org, where the Python Software Foundation publishes it as a plain archive (16 MB).
- The SDK files, from PyPI (7 MB).

Every file is pinned by SHA-256 in the repository (`PYTHON_SHA256` in `bundle_helper.py`, and `tools/release/helper_packages.json`). A file with any other checksum is deleted and the build stops; running it again starts clean. A library whose own licence file is missing, or names another licence than the list, stops the build too. Downloads are kept in `builds\.helper-cache`, so later runs need no network (`--offline` insists on that). On Windows the script also compiles every file ahead with the bundled Python, so a game installed where players cannot write (Program Files) does not recompile on each start.

`--no-claude-sdk` leaves the SDK out (35 MB smaller, and Claude then cannot be chosen in the key screen).

### Moving to a newer Python or SDK

- Python: change `PYTHON_VERSION` and `PYTHON_SHA256` in `bundle_helper.py` to a version listed at `https://api.nuget.org/v3-flatcontainer/python/index.json`. Use a version that still gets fixes.
- SDK: `python -m pip download anthropic --platform win_amd64 --python-version 3.14 --implementation cp --abi cp314 --only-binary=:all: -d wheels`, then write each file's name, version, PyPI address and SHA-256 into `helper_packages.json`. Check the licence of anything new and add it to `docs/CREDITS.md`.
- Then run the "Helper bundle" check (below). It runs the conversation tests on the new pair.

## What the Unreal side must do (PC session)

1. **Read the port.** At start, read `-NocturneHelperPort=` from the command line (Blueprint: *Get Command Line*, then *Parse Param Value* with `NocturneHelperPort=`). No value means the game was started without the launcher.
2. **Call `http://127.0.0.1:<port>`** for everything in `tools/suspect_brain/server.py`'s header. The stock engine has no Blueprint node for a web call; which free 5.9 plugin does it under D8 is the open question from decision D16, and it is the same question in the editor and in the packaged game.
3. **Say one plain sentence when the helper does not answer** (for example the player started `Nocturne.exe` directly): "Start the game with Play Nocturne, so the suspects can speak."
4. **In the editor**, nothing changes: start the helper by hand as today (`python -m tools.suspect_brain.server`), on port 8765, which is also the launcher's first choice.

For a store build, set the store's launch target to `Helper\python\pythonw.exe` with the argument `Helper\app\launch.py`, or to `Play Nocturne.cmd`. Not done and not needed until Jacob decides on a store.

The helper's `/give` route, which hands the player any clue, is for tests. The launcher refuses it outright (it answers "not found"), whatever `server.py` itself allows, and a test calls it through the launcher to check. The launcher also never passes the helper's `--test` switch.

Two more locks, since decision D58. The bundle writes a file named `RELEASED` beside the helper's code (`Helper\app\RELEASED`); where the helper finds it, `/give` is not a route and `--test` and `--stub` do nothing, also when somebody starts the bundled helper by hand instead of through the launcher. And the bundle is refused while any file going into `Helper\app` carries the words "remove before release": the build stops and names the file and line. That is how a measuring aid (the frame record, switched on for every play while a stutter was hunted) is kept from reaching a player.

## What is proven, and what is not

Proven on GitHub's Windows machines on every pull request (job "Helper bundle", `tests/ci/helper_bundle_check.py`):

- The bundle builds from the pinned downloads and compiles ahead.
- The bundled Python starts with a bare environment: no Python on the path, and the PC-wide Python settings pointed at nonsense. It loads code only from `Helper`, finds Windows' certificates for secure connections, and loads the SDK and the game's Claude route.
- The repository's conversation, case and provider tests (143 of today's 144, none skipped; the one left out compares a studio document that is not in the bundle) pass on the bundled copy of the code, run by the bundled Python 3.14.
- `Play Nocturne.cmd` beside a stand-in game laid out as Unreal lays one out (a starter that hands over to the real program), in a folder whose name has spaces, brackets and an accent: the stand-in is handed the port, gets answers for as long as it runs, and the helper is gone once it has closed.
- Every bundled library's licence text is in `Helper\licenses`.

Proven everywhere (23 tests in `tests/test_helper_bundle.py`): the folder's layout, the launcher's behaviour with a stand-in game (answers, a busy port, a helper that cannot start, a missing game, a mistyped switch, nothing typed reaching the log, `/give` refused), refusal of tampered downloads, unsafe archives and libraries without a licence, a clean second run after a failed one, and that the notices and the four typefaces' licence texts land beside the game (`THIRD_PARTY_NOTICES.txt`, `Licenses\Fonts`).

Not proven:

- **The real game calling the helper.** The stand-in is a 30-line program. The Blueprint side above is unbuilt.
- **A real AI answer through the bundle.** No key exists in the cloud. The SDK loads and builds its client; no call was made.
- **A PC with no Python anywhere on its disk.** GitHub's machines have one. The check shows the bundle does not look for it; a clean Windows account on a second PC is the real test, with the minimum-spec test.
- **Antivirus and SmartScreen.** Whether Windows sees `pythonw.exe` from this package as signed was not confirmed (the check asks and got no answer on GitHub's machine); a `.cmd` that starts a hidden program is the kind of thing a strict antivirus may question. To watch for at the first outside play test.
- **A folder players cannot write to** (Program Files). Compiling ahead is there for it; no test installs the game in one.
- **The case's truth is readable in `Helper\app\tools\suspect_brain\case_data.py`.** Anyone who opens that file can read who did it. Left as it is: a compiled file is as easy to read for anyone who looks that far, and the game's own data files hold the same story.
- **The console window.** `Play Nocturne.cmd` shows a black window for a moment before the game appears. A store's launch target avoids it.

## Smaller things left as they are

- Two games at once each get their own helper (the second takes another port and writes `helper.<number>.log`). Not tested.
- If the launcher is ended by hand, the game keeps running without its suspects, as in point 3 above.
- The helper trusts any program on this PC that calls its port. A per-launch secret was already carried forward from the review of PR 5; the launcher is the natural place to make one and hand it to the game beside the port.
