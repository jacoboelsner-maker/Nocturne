# Building and testing Nocturne

Three layers, from cheapest to most complete. Nothing here uploads, publishes, installs or buys anything.

| Layer | Where it runs | When | What it proves |
|---|---|---|---|
| Python tests | GitHub, on every pull request and push to `main` | automatic, about 2 minutes | The conversation engine, the case logic, the scripted interrogations, the play-through bot, the accusation rules, the credits files. Stand-in models only |
| Nightly check | Jacob's PC | one command, 30 to 90 minutes | All of the above, plus the in-editor tests, the 60 fps checks, screenshots, a packaged Windows build, and that the packaged game starts |
| A person | Jacob's PC | at checkpoints | Real key presses, sound, how it feels |

## The one command

On the PC, in `C:\Users\jacob\nocturne`:

```
tools\nightly.cmd
```

or double-click `tools\nightly.cmd`. When it ends, open `reports\nightly\latest.md`.

| Switch | Effect |
|---|---|
| (none) | Everything |
| `-Quick` | No packaging and no packaged-game check: tests, frame rate and screenshots only, a few minutes |
| `-SkipEditor` | Leaves the Unreal editor alone |
| `-SkipPython`, `-SkipPackage`, `-SkipPackagedCheck` | Switch one part off |
| `-NoLaunchEditor` | Do not start the editor if it is closed (the in-editor part then reports "not run") |
| `-Force` | Run the in-editor part even if `docs\TASKS.md` says an agent holds the editor |

What it does, in order:

1. **Python tests** with `python -m tools.ci.run_python_tests`, the same run GitHub does. Uses the PC's Python, or the Python inside Unreal Engine if there is no other.
2. **In-editor tests** through the open Nocturne editor (`tools\build\editor_tests.ps1`): every test listed in `tests\editor_tests.json`, then the fly-through frame-rate test (`tests\perf_flythrough.py`), then room screenshots from the positions in `tools\build\shots.json`. If the editor is closed it is started and closed again afterwards; an editor that was already open is left open.
3. **Packaging** (`tools\build\package.ps1`): a Windows **Shipping** build with Unreal's RunUAT, and a **Development** build of the same content for the frame-rate check. Blueprints only (D8), so nothing is compiled and no Visual Studio is needed. Builds go to `builds\Windows-Shipping\` and `builds\Windows-Development\`.
4. **The packaged game** (`tools\build\packaged_check.ps1`): starts the Shipping build as a player would, confirms it stays up and answers for 45 seconds with no crash report, saves a picture of its window, and closes it. Then runs the Development build full screen at 2560 x 1440 and records every frame.
5. **The report**: `reports\nightly\<date-time>\report.md`, copied to `reports\nightly\latest.md`. The newest 14 runs are kept.

The exit code is 0 when everything passed, 1 when something failed, 2 when nothing failed but a part could not run (for example the editor was held by an agent).

### Rules the script keeps

- **One driver for the editor.** If the "Editor lock" line in `docs\TASKS.md` names a holder, the in-editor part is not run and the report says so.
- **Only the Nocturne editor.** The editor's reply must name the project "Nocturne" (as CLAUDE.md requires), or the in-editor part is not run.
- **It only closes what it opened**: an editor it started, a game it started.
- **Known problems stay visible.** A check listed under `known` in `tests\editor_tests.json` still shows as failing in the report. It is only told apart from a new failure, so a new one stands out.

### Adding to it

- A new in-editor test: add a line to `tests\editor_tests.json`. The test file follows the pattern of `tests\m2_walk_fps.py`: it reads `OUT_FILE` (and `SHOT_DIR`), and writes `{"checks": [{"name", "ok", "detail"}], "pass": true}`.
- A new screenshot: add a camera position to `tools\build\shots.json`.
- A new Python test: name the file `tests\test_<something>.py`. It joins by itself, on GitHub and on the PC.
- A new room for the fly-through: add a leg to `DEFAULT_ROUTE` in `tests\perf_flythrough.py`.

### If the PC's folders are somewhere else

The scripts look for Unreal Engine 5.9 in the registry, the Epic launcher's list, `%USERPROFILE%\Epic Games\UE_5.9` and `Program Files\Epic Games\UE_5.9`, and for the project in `Documents\Unreal Projects\Nocturne`. To point them elsewhere, copy `tools\build\build.config.sample.json` to `tools\build\build.config.json` and edit it. That file is not in Git.

## What has and has not been run

Written in a cloud session with no Windows PC and no Unreal Engine, so be clear about which parts are proven:

| Part | State |
|---|---|
| Python test runner | Run for real, on Linux and on GitHub's Windows machines |
| The scripts' plumbing: finding things, running RunUAT and reading its result, talking to the editor, the frame statistics, the report, exit codes, closing the game | Run on GitHub's Windows machines against stand-ins (`tests\ci\dry_run.ps1`): a pretend engine, a pretend editor and a tiny window program in place of the game |
| The real RunUAT switches on UE 5.9 | **Not run.** They are the switches the editor's own Package Project uses for a Blueprint-only project, written from knowledge of earlier engine versions. The first real run on the PC is the test. If it fails, the report quotes the log's error lines |
| `tests\perf_flythrough.py` inside the real editor | **Not run.** It uses only editor calls that the existing tests already use successfully |
| Starting the editor from the script and waiting for it | **Not run** |
| The packaged game's frame recording (`-csvCaptureFrames`) on 5.9 | **Not run.** Documented by Epic for Development builds; Shipping builds have it removed, which is why a Development build is packaged too |

The first run on the PC should be `tools\nightly.cmd -Quick` (a few minutes), then the full one.

## Known gaps

- **The packaged game cannot hold a conversation yet.** The suspects' logic runs in a Python helper (`tools\suspect_brain`), and nothing puts that helper into the packaged build. Until that is done, the packaged build is the villa without live suspects. See `docs\release\RELEASE_PREP.md`.
- **The packaged frame rate is measured standing still** at the player's start. A moving route inside the packaged game needs a small Blueprint in the project, which is the editor thread's work.
- **The Unreal project is not under version control**, so a nightly report cannot say which version of the levels it tested, only the date.
- **No real AI model** is in any automated run. That needs a key or a local model (TASKS M4-P6).
