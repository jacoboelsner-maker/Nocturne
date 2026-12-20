# Crashes and bug reports: the path from a player to a fix

Written 2026-12-20 for M8. No spoilers. What is built: the tool that gathers a report on the player's PC (`tools/release/bug_report.py`, 19 tests in `tests/test_bug_report.py`). What is not: anything in Unreal, and the choice of where reports go, which is Jacob's (section 4). Nothing here has run on a Windows PC yet.

## 1. In one paragraph

When Nocturne crashes or misbehaves, the player double-clicks **Report a problem.cmd** beside `Nocturne.exe`. It makes one zip file on their Desktop with the game's logs, the crash files and their PC's basics, with AI keys, their Windows user name and their PC's name taken out. Nothing is sent by the game or the tool. The player sends the zip themselves, to the place the store page names. The team turns each report into a line in `docs/TASKS.md`.

## 2. What happens when the game crashes

What Unreal Engine does by itself, from Epic's page on crash reporting (source 1), and what that means for Nocturne:

- **The engine always writes a crash folder**, in `%LOCALAPPDATA%\Nocturne\Saved\Crashes` for a packaged game. It holds the crash's description (error, call stack, build and system details), a copy of the log, and a memory snapshot (a "minidump"). `tools\build\packaged_check.ps1` already looks in that folder every night.
- **The Crash Reporter is a separate small program** (`CrashReportClient.exe`) that shows the "the game has crashed" window and sends the folder to a server. It ships with the game only if **Include Crash Reporter** is switched on under Project Settings > Packaging (`IncludeCrashReporter=True` in `Config/DefaultGame.ini`).
- **Where it sends is one setting, `DataRouterUrl`, and it is empty by default.** Since Unreal Engine 5.4, Epic receives nothing from packaged games: a packaged game sends only where its own project points. Nocturne points nowhere, so nothing leaves the PC.
- Our packaging script (`tools/build/package.ps1`) passes no crash-reporter switch, so today's builds follow whatever the project setting says. Nobody has checked which way it is set.

**Recommended for release: Include Crash Reporter off.** With no server, the window's "Send" would be a promise the game does not keep, and the window's text is Unreal's, not ours. The crash folder is written either way (to confirm on the PC, below), and `Report a problem.cmd` collects it. If Jacob later chooses a hosted crash service (section 4, option D), the switch goes on and `DataRouterUrl` gets that service's address; that is the whole change.

One thing the player should see after a crash: the launcher (`Helper\app\launch.py`) already waits for the game to close and knows its result. A one-line message box, "Nocturne closed unexpectedly. To help us fix it, run Report a problem.cmd in the game's folder.", when the result is not zero is a small addition to `helper_launch.py`. **Not built**: Unreal's result codes on a normal quit need checking on the PC first, or every quit would show the box.

**Unverified on the PC** (first real packaged build, task M8-P4):

1. That a Shipping build with the Crash Reporter left out still writes the crash folder and its minidump. Epic's page gives the folder but does not say this in so many words. To check: start the packaged game with `-log`, type `debug crash` in the console of a Development build (Shipping has no console; for Shipping, end the game's process from a debugger or use a test build with a crash key), then look in the folder.
2. The names of the files in a crash folder on 5.9. The tool does not depend on them: it takes every file in the folder.
3. Whether the project's Include Crash Reporter box is on or off today.

## 3. The player's path

1. Double-click **Report a problem.cmd** in the game's folder (on Steam: right-click the game > Manage > Browse local files).
2. A small window asks one question: "In a sentence, what happened?" Enter skips it.
3. `Nocturne-report-<date>-<time>.zip` appears on the Desktop, and the folder opens with the file selected.
4. The player sends it where the store page says (section 4), with anything they want to add.

What the zip holds, each part only if it exists:

| In the zip | From | Limit |
|---|---|---|
| `logs/` | the game's three newest logs, `%LOCALAPPDATA%\Nocturne\Saved\Logs` | the last 2 MB of each |
| `helper/` | the three newest of `helper*.log` (`helper.log` and earlier runs), `%LOCALAPPDATA%\Nocturne` | the last 2 MB of each |
| `crashes/` | the two newest crash folders, `%LOCALAPPDATA%\Nocturne\Saved\Crashes` | a dump over 15 MB is left out |
| `settings/` | `settings.json`, `ai_settings.json` from `%APPDATA%\Nocturne`: the player's choices and which AI service and model | |
| `build/` | `build.txt` from the game's folder (see section 6) and `Helper\manifest.json` | |
| `system.txt` | Windows version, processor, memory, graphics card, driver version and date, screen size | |
| `what_happened.txt` | the player's sentence | 4,000 characters |
| `README.txt` | a plain list of everything above with sizes, and of anything left out and why | |

Everything together stops at 20 MB before zipping, so the file can be attached to an email. Text files of a crash folder go in before its dump, so a large dump can never push the useful small files out.

**What is taken out, before anything is written:**

- **AI keys.** Anything shaped like a key of Anthropic, OpenAI, xAI or Google, and whatever follows `Bearer`, `x-api-key`, `api_key` or `key=`. The helper never logs a key in the first place (a test in `tests/test_helper_bundle.py` proves it); this is the second lock, and the only one for Unreal's own log and for crash dumps.
- **The Windows user name**, alone and in paths: `C:\Users\<user>\...`.
- **The computer's name.**
- In a crash dump, which is not text, each of these is overwritten with the same number of `x`, so the dump keeps its size and still opens in a debugger.

The tool never reads Windows Credential Manager, where the key lives, and shares no code with the helper that can. A test reads the tool's source to hold that.

**Honest limits.** A crash dump is a snapshot of the game's memory. If the player pasted a key in the game's key screen during that run, the key may be in the dump in a shape the tool recognises (then it is blanked) or split across memory in a way it does not (then it is not). The dump is the game's, not the helper's, and the key lives in the helper after it is saved, so the risk is small, and the store page already advises a key made just for the game with a spending limit. A user name of one or two letters is only removed from paths, since blanking "Al" everywhere would ruin the log; a longer name is removed as a whole word (in a dump, a name of six letters or more is removed wherever it stands). Links and junctions are never followed, and a crash folder gives at most 60 files. Unreal's own game log has not been read on the PC for what it holds of a typed question; the zip's README tells the player to look.

## 4. Where reports go (decided as D38: a pinned Steam discussion plus one mail address; the options as weighed)

The tool makes a file. Somebody has to receive it. Four ways, cheapest first:

| | Way | Cost | For | Against |
|---|---|---|---|---|
| A | **Steam community hub**, a pinned "Report a problem" thread in the game's Discussions | Free; exists as soon as the store page does | Where Steam players already look. Others see known problems and stop re-reporting them | Discussions are public and take no file attachments: the zip needs a second step (option C, or a file-sharing link) |
| B | **An issue form on this GitHub repository** | Free | Attachments up to 25 MB, labels, a searchable list, the team already works there | The repository is public and holds the solution to the case in `docs/CASE.md`: sending players here hands them the ending. Reporters need a GitHub account. Attached logs would be public |
| C | **An email address of Jacob's**, made for the game | Free with any mail service | Private, takes the zip as it is, no account needed by the player | Jacob's inbox becomes the queue; needs a new address so his own is not on a store page |
| D | **A hosted crash service** that Unreal's Crash Reporter sends to by itself: Sentry, BugSplat, Backtrace | Free plans exist (below); each is a sign-up, which the team may not make | Crashes arrive without the player doing anything, grouped by cause, with readable call stacks | Only crashes, not "Lucia said something odd". Sends data off the player's PC automatically, which needs a consent line and a privacy note on the store page. Another account to keep |

Free plans as listed on 2026-12-20 (they change; check before choosing): **BugSplat** free forever, 1 login, 10,000 crashes a month, 60 days kept (source 3). **Sentry** free plan, 1 user, 5,000 errors a month (source 4). **Backtrace** free plan, 1 developer, 25,000 errors a month, 1 month kept (source 4). Any of the three is far more than a small game needs. Each has its own guide for pointing Unreal's Crash Reporter at it (sources 5 and 6).

**Recommended: A and C together, D not for release.** The store page and the pinned Steam thread say: "Run Report a problem.cmd and email the file to <address>." Steam is where people ask; the address is where files go; nothing is public that should not be. It costs nothing and needs only that Jacob makes one mail address. Not B while `docs/CASE.md` is public. D is worth a second look only if crashes turn out to be common after release, since it is the only way to hear from players who never write.

The mail address is a placeholder until Jacob makes one for the game. Until then the tool's last line says "send it the way the game's store page says", so no address is baked into a build.

## 5. A bug in what a suspect said

The most likely bug in Nocturne is not a crash. It is a suspect who contradicts the case, breaks character or answers nonsense. To look at one, the team needs the last few exchanges: what the player typed, what the suspect answered, and what the guard did.

**Today none of that is in a report.** The helper logs addresses and port numbers, never what was typed or answered (its request log is switched off in `server.py`, and `docs/release/HELPER_BUNDLE.md` promises "nothing a player typed"). The conversation lives in memory for the night (`state.py`, with the guard's notes in `guard_log`) and is gone when the game closes.

**Proposal, not built** (for `docs/DECISIONS.md`; it changes a promise made in D20's guide, so it needs the director):

- The helper keeps the **last 20 turns** of the night in one small file, `%LOCALAPPDATA%\Nocturne\last_conversation.json`, overwritten as the night goes and deleted when a new night starts: suspect, the player's words, the reply as spoken, the service and model, the guard's verdict and how long the first word took. Never the key, never the prompt (the prompt holds the truth sheet).
- `Report a problem.cmd` asks a second question: **"Include your last 20 questions and the suspects' answers? They help most when a suspect said something wrong. (y/N)"**. Default no. Only on "y" does the file go into the zip, as `conversation.json`, through the same redaction.
- The README in the zip says in one line whether the conversation is inside.

**The trade-off.** These are the player's own typed words. People type odd things to a character at midnight: their name, a joke at someone's expense, something private. Keeping them on disk at all is a change, even on the player's own PC, and anything sent with a report is read by a person. That is why the file is short, replaced every night, never sent by itself and off by default. The alternative that keeps today's promise whole: no file, and the report form simply asks the player to paste the exchange from memory or a screenshot (F12 on Steam). Worse for the team, nothing new on disk. **Recommended: the ring file with the question, default no.**

## 6. What the team does with a report

**Three things every report needs before anyone looks for the cause.** Ask for whichever is missing:

1. **The build.** `build/build.txt` in the zip. **It does not exist yet**: the packaging step should write one line beside `Nocturne.exe`, "Nocturne <version> <date> <Git commit>". One line in `tools/build/package.ps1` or `tools/release/bundle_helper.py`; listed in section 7.
2. **The AI service and model.** `settings/ai_settings.json`. A suspect fault on one model often does not happen on another.
3. **What the player did.** For a crash: where they were and the last thing pressed. For a suspect fault: who they were talking to and the question as typed, word for word.

**The routine**, for whoever holds the qa-agent role that day:

1. **Read `README.txt`, `what_happened.txt`, then the end of `logs/Nocturne.log` and `helper/helper.log`.** A crash folder's `CrashContext.runtime-xml` names the error and the call stack.
2. **Sort it** into one of four kinds: *crash* (a crash folder, or the log ends in a fatal error), *suspect* (said something wrong, slow, or silent), *game* (stuck, a clue that will not connect, a screen fault), *PC* (will not start, slow, no sound). A spoiler in a report title is a fault of ours: retitle it.
3. **Search `docs/TASKS.md` for the same fault.** If it is there, add the build and the date to its notes and stop.
4. **Try to make it happen.** *Suspect*: replay the question against the same service and model with `python -m tools.suspect_brain.cli`, then against the stand-ins; if a rule let it through, it becomes a new case in `tests/interrogation/` first and a fix second, so it can never come back unseen. *Game*: the play-through bot (`tests/playthrough.py`) or the in-editor tests on the PC. *Crash*: the call stack needs the build's symbol files, which is why every released build's symbols are kept (section 7).
5. **Write one line in `docs/TASKS.md`**, in a "Reports from players" table: id `PR-<n>` (player report), the fault in one sentence without spoilers, owner by kind (suspect: story-audio-agent or gameplay-engineer; game: gameplay-engineer; crash and PC: qa-agent), status, and in the notes the build, the service and model, whether it could be made to happen, and how many players reported it.
6. **Fix on a branch as any task** (CLAUDE.md team rules): a test that fails first, reviewer, merge. Log it in `docs/PROGRESS.md`.
7. **Answer the player** where they wrote, in one or two plain sentences, when it is fixed and in which build. Jacob or the director posts; agents do not post outside the project.

The zip itself stays out of the repository (it is a player's file, and the repository is public). Keep reports in the project's private files under `reports/players/` and name the task after the fault, not the player.

## 7. Wiring still to do

| What | Where | State |
|---|---|---|
| Copy `tools/release/bug_report.py` to `Helper\app\report.py` and write `Report a problem.cmd` beside the game | `tools/release/bundle_helper.py` | done, with a test in `tests/test_helper_bundle.py`; never run on Windows |
| A line about it in `Helper\README.txt` | same file | done |
| `build.txt` beside `Nocturne.exe` | packaging | not built |
| Keep each released build's symbol files (`.pdb`) out of the shipped folder and in `builds\symbols\<version>` | `tools/build/package.ps1` | not built; to check what RunUAT already leaves |
| Decide Include Crash Reporter (recommended off) and set it in the project | Unreal project, PC session | Jacob or director |
| Message box after a crash | `tools/release/helper_launch.py` | not built; needs the game's result codes checked on the PC |
| The last-20-turns file and its question | helper, proposal in section 5 | waits for a decision |
| Make the one mail address and pin the Steam discussion (D38) | Jacob | section 4 |
| Run the tool on Windows after a real crash and open the zip | PC session, with M8-P4 | not done |

`Report a problem.cmd`, written with Windows line ends as `Play Nocturne.cmd` is. It uses `python.exe`, not `pythonw.exe`, because this one talks to the player in a window:

```
@echo off
title Nocturne: report a problem
"%~dp0Helper\python\python.exe" "%~dp0Helper\app\report.py" %*
echo.
pause
```

## Sources

1. Epic Games, [Crash Reporting in Unreal Engine](https://dev.epicgames.com/documentation/unreal-engine/crash-reporting-in-unreal-engine): Include Crash Reporter, the crash folder's place, `DataRouterUrl` empty by default, and that Epic receives nothing from packaged games since 5.4. Read 2026-12-20.
2. `tools/build/packaged_check.ps1` in this repository: the two places a crash folder can be.
3. [BugSplat pricing](https://www.bugsplat.com/pricing), read 2026-12-20.
4. Bugnet, [How much does crash reporting cost for indie games](https://bugnet.io/blog/how-much-does-crash-reporting-cost-for-indie-games), October 2026: Sentry and Backtrace free plans. A second-hand source, and its BugSplat figures differ from BugSplat's own page, so check each maker's page before choosing.
5. Sentry, [Crash Reporter Client for Unreal](https://docs.sentry.io/platforms/unreal/configuration/crash-reporter/crash-reporter-client/).
6. Sauce Labs, [Setting up Backtrace for Unreal Engine](https://docs.saucelabs.com/error-reporting/platform-integrations/unreal/setup/).
