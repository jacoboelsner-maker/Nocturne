# Building and testing Nocturne

Three layers, from cheapest to most complete. Nothing here publishes, installs or buys anything. The only upload is GitHub keeping its own test logs for 14 days as a download on the test run (the repository is public, so those logs are too; they hold test output from stand-in models, no keys).

| Layer | Where it runs | When | What it proves |
|---|---|---|---|
| Python tests | GitHub, on every pull request and push to `main` | automatic, about 2 minutes | (The ten tests of the Claude route need Anthropic's SDK and are skipped on GitHub, as everywhere it is not installed.) The conversation engine, the case logic, the scripted interrogations, the play-through bot, the accusation rules, the credits files. Stand-in models only |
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
3. **Packaging** (`tools\build\package.ps1`): a Windows **Shipping** build with Unreal's RunUAT, and a **Development** build of the same content for the frame-rate check. The game is Blueprints only (D8), but the first real run on the PC (2026-12-20) showed Unreal still compiles the game program, because the project switches on plugins the ready-made program lacks (GeometryScripting, and HttpBlueprint, which the game needs to reach the helper). That needs Visual Studio Build Tools 2022 with the C++ workload and Windows SDK 10.0.22621.0, which only Jacob installs. Without them the script is meant to fail with a plain sentence saying so first (see the table below for how far that is proven), and it clears the generated `Intermediate\Source\*.Target.cs` files of an earlier failed run before it starts. Builds go to `builds\Windows-Shipping\` and `builds\Windows-Development\`. After the Shipping build, `tools\release\bundle_helper.py` puts the conversation helper and its own Python beside the game (`Helper` folder, `Play Nocturne.cmd`), together with `THIRD_PARTY_NOTICES.txt` and the typefaces' licence texts (`Licenses\Fonts`); its first run downloads 23 MB from nuget.org and PyPI, checked against pinned checksums, and keeps them in `builds\.helper-cache`.
4. **The packaged game** (`tools\build\packaged_check.ps1`): starts the Shipping build as a player would, confirms it stays up and answers for 45 seconds with no crash report, saves a picture of its window, and closes it. Then runs the Development build full screen at 2560 x 1440 and records every frame.
5. **The report**: `reports\nightly\<date-time>\report.md`, copied to `reports\nightly\latest.md`. The newest 14 runs are kept.

The exit code is 0 when everything passed, 1 when something failed, 2 when nothing failed but a part could not run (for example the editor was held by an agent).

### The profiling run

```
tools\perf.cmd
```

About 4 minutes, through the open editor: every room view under every graphics preset, as one table in `reports\perf\latest.md`. Use it after a room is built or relit. It follows the same editor rules as the nightly (below), changes graphics settings while it runs and is written to put them back (unproven until its first real run). What the numbers are held against is in `docs/PERF_BUDGET.md`.

### Rules the script keeps

- **One driver for the editor.** If the "Editor lock" line in `docs\TASKS.md` names a holder, or the line cannot be found, the in-editor part is not run and the report says so. The script does not take the lock itself: an agent running the nightly writes its own name on that line first and passes `-Force`, and a person runs it when no agent is working in the editor.
- **Never a second editor.** If any Unreal editor is open but not answering as Nocturne, the script does not start another one; the in-editor part reports "not run".
- **Only the Nocturne editor.** The editor's reply must name the project "Nocturne" (as CLAUDE.md requires), or the in-editor part is not run.
- **It only closes what it opened**: an editor it started, a game it started. One exception to know: the in-editor tests start and end Play in the editor, so a Play session someone left running is ended.
- **Never last night's build.** Packaging clears its own previous output first, and a build that failed tonight is not started or measured.
- **The level that is open is the level tested.** The in-editor tests assume `Lvl_Parlor` is open, as they always have.
- **Known problems stay visible.** A check listed under `known` in `tests\editor_tests.json` still shows as failing in the report. It is only told apart from a new failure, so a new one stands out.

### Adding to it

- A new in-editor test: add a line to `tests\editor_tests.json`. The test file follows the pattern of `tests\m2_walk_fps.py`: it reads `OUT_FILE` (and `SHOT_DIR`), and writes `{"checks": [{"name", "ok", "detail"}], "pass": true}`.
- A new screenshot: add a camera position to `tools\build\shots.json`.
- A new Python test: name the file `tests\test_<something>.py`. It joins by itself, on GitHub and on the PC.
- A new room for the fly-through: add a leg to `DEFAULT_ROUTE` in `tests\perf_flythrough.py`.

### If the PC's folders are somewhere else

The scripts look for Unreal Engine 5.9 in the registry, the Epic launcher's list, `%USERPROFILE%\Epic Games\UE_5.9` and `Program Files\Epic Games\UE_5.9`, and for the project in `Documents\Unreal Projects\Nocturne`. To point them elsewhere, copy `tools\build\build.config.sample.json` to `tools\build\build.config.json` and edit it. That file is not in Git. For Python they look on the PATH, then for the `py` launcher, then inside Unreal Engine; to name one outright, set the environment variable `NOCTURNE_PYTHON` to its `python.exe`. The dry run (`tests\ci\dry_run.ps1`) takes the same with `-Python`, and uses free ports, so the editor and the conversation helper can stay open while it runs.

## What has and has not been run

Written in a cloud session with no Windows PC and no Unreal Engine, so be clear about which parts are proven:

| Part | State |
|---|---|
| Python test runner | Run for real, on Linux and on GitHub's Windows machines |
| The scripts' plumbing: finding things, running RunUAT and reading its result, talking to the editor, the frame statistics, the report, exit codes, closing the game | Run on GitHub's Windows machines against stand-ins (`tests\ci\dry_run.ps1`): a pretend engine, a pretend editor and a tiny window program in place of the game |
| `tests\perf_rooms.py` (the profiling run) inside the real editor | **Not run.** It sets Unreal's quality levels by console command and reads them back first so it can restore them; whether the editor's game view obeys the drawing-size percentage is unknown |
| The real RunUAT switches on UE 5.9 | **Run once on the PC (2026-12-20) and failed** before cooking: Unreal had to compile the game program and the PC has no Build Tools or Windows SDK 10.0.22621.0. Nothing after that point (cook, stage, pak, archive) has run for real |
| The plain "what to install" sentence | **Not run against Unreal's real log.** Checked against a stand-in line only; if Unreal words it another way the sentence will not appear and the log's own error lines are quoted instead |
| `tests\perf_flythrough.py` inside the real editor | **Not run.** It uses the editor calls the existing tests already use, plus one new one to read the game view's size, which is allowed to fail without failing the test |
| Starting the editor from the script and waiting for it | **Not run** |
| The packaged game's frame recording (`-csvCaptureFrames`) on 5.9 | **Not run.** Documented by Epic for Development builds; Shipping builds have it removed, which is why a Development build is packaged too |

The first run on the PC should be `tools\nightly.cmd -Quick` (a few minutes), then the full one.

## Known gaps

- **The packaged game cannot hold a conversation yet.** The suspects' logic runs in a Python helper (`tools\suspect_brain`). The nightly now puts that helper, with its own Python, beside the Shipping game and `Play Nocturne.cmd` starts both (decision D20, `docs\release\HELPER_BUNDLE.md`), but the game's Blueprints do not call it yet. The nightly's start-up check still starts `Nocturne.exe` alone.
- **The packaged frame rate is measured standing still** at the player's start. A moving route inside the packaged game needs a small Blueprint in the project, which is the editor thread's work.
- **The Unreal project is not under version control**, so a nightly report cannot say which version of the levels it tested, only the date.
- **The editor may run slower in the background.** During a nightly the editor is not the front window. If its "Use less CPU when in background" preference is on, frame rates will read low. To check on the first real run.
- **The picture of the packaged game is a copy of that part of the screen**, so a window on top of the game, or a locked PC, gives a wrong picture.
- **No real AI model** is in any automated run. That needs a key or a local model (TASKS M4-P6).
