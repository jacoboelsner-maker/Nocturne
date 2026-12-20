# The saved night

A night of Nocturne takes a few hours. A player can now leave and come back to it. Decision: `docs/DECISIONS.md`, D35. Task: M8-P8.

**State on 2026-12-20:** the helper's side is built and tested in the cloud (23 tests in `tests/test_saves.py`, 7 in `tests/test_ui_data.py`). The game's side is written as screen data and graph files and has **not been run in Unreal**. Section 6 is the queue for the PC.

## 1. What the player sees

- There is no Save button and there are no slots. The night is kept by itself, after every question, every look, every connection and every accusation.
- The title screen shows **Continue the night** above "Begin the night", only when a night was left unfinished. Beside it, one small line: "Nine lines in the notebook. Left on Sunday 20 December." It never shows the game's clock (UI_SPEC.md, rule 3).
- **Continue** puts the player back where they stood, facing the way they faced, with the notebook, every conversation and everything that had opened as it was. The suspects remember what was said.
- **Begin the night**, with a night already kept, asks once, in place: "Begin a new night? The night you left will be written over." with "Begin a new night" and "Keep the night I left". With no night kept, Begin works as before, in one press.
- The pause menu writes the night as it opens and then says so in a small line: "The night is kept as you go. You can leave and come back to it." The line appears only once the helper has really written the file.
- A night that has ended (any final verdict) is not kept. The title then offers only a new night. After a first "Not enough" the night is still open and still kept, and the one retry is not handed out twice.

## 2. What is kept

| Kept | How |
|---|---|
| The notebook: which lines, in order, who said each and their words | Written by the helper after each change |
| Connections | They are notebook lines |
| Each suspect: what they admitted, what they were shown, how pressed they are, every question and answer | The same |
| What has opened (the study's terrace doors, the ashtray) | The same; told to the game again on Continue |
| Accusations made | The same |
| Where the player stands and which way they face | The game reports it: when the pause menu opens, and every minute |
| The time of night | The game reports `BP_NocturneGameMode.NightMinutes`, minutes since 23:10 |

Not kept: the QA log of what the guard stopped, the mark that tells the game's own stage directions from typed ones (a new one is made each time a night is read back), and the wording of notebook lines. Only a line's id, source and quote are written; the title and text come from the case data when the night is read back. So a corrected wording reaches an old save, and nothing typed into the file by hand can reach a suspect's prompt as if it were a clue. The questions and answers are read back as written, cleaned of control characters and of the brackets stage directions use. A player who edits their own file can change what a suspect is reminded they said; the rules for what a suspect may admit, and the guard on every new answer, do not read the file and still hold.

No key is in the file. What the player typed to the suspects is, because it is part of the night; it stays on the PC, as SETTINGS_MENU.md A-1 already promises ("your notebook and saved game stay on this PC").

## 3. Where it is

Beside the player's settings: `%APPDATA%\Nocturne\save.json` on Windows.

- `save.json` is the night in progress. It is written to a temporary file first and then moved into place, so a crash while writing cannot leave half a file.
- `save.previous.json` is the night that was there before, set aside the moment a different night first writes over it. Nothing in the game reads it. It is there so a night lost to a wrong click can be put back by hand (rename it to `save.json`).
- A file that is missing, damaged, edited by hand or written by a newer version never stops the game. Anything unknown or out of range inside it is dropped or brought into range; a file that is not a night at all reads as "no night", and the title offers only Begin.
- If the folder cannot be written, the night goes on unsaved.

## 4. The rules, and where they live

The game is Blueprints only (D8), so the rules are in the helper, where they are tested without the editor: `tools/suspect_brain/saves.py`.

- `Engine.on_change` is called after anything that changes a night. The server points it at the save. One hook covers the plain-text door, the JSON routes and the voice server's spoken route.
- Only a night in which something has happened is kept. Walking about a new night writes nothing, so pressing Begin by mistake and quitting loses nothing.
- A place reported while a suspect is answering is remembered and written with that turn's own save. Half a turn is never written.
- Saving is switched on by each program that serves a real game (`server.start_saving()`): the brain's `main`, the voice server's `main`, and the released game's launcher. Both servers take `--save <file>` and `--no-save`; **a scripted run of the voice server must pass `--no-save`** (or `--save` with a scratch file), or it writes over the night of whoever plays on that PC. **A brain started with `--test` keeps nothing** unless it is also given `--save <file>`. The editor's own brain runs with `--test` (`tools/unreal/init_unreal.py`), so the scripted play-throughs always find a title with no night to continue, and Jacob's own save is never touched by a test.

Routes on the plain-text door:

| Route | Answer |
|---|---|
| `GET /bp/save` | `save<t>0|1<t>one line for the title` |
| `POST /bp/save?game=&x=&y=&z=&yaw=&clock=` | `saved<t>0|1` |
| `POST /bp/continue?game=` | `continue<t>1`, then `where<t>x<t>y<t>z<t>yaw` (if a place was ever reported), `clock<t>minutes`, one `reveal<t>id` for each thing that has opened. Or `continue<t>0<t>why` |

## 5. The game's side (written, not run)

| File | What it adds |
|---|---|
| `tools/unreal/ui/layout.py` | Title: `ContinueRow` (hidden) with `BtnContinue` and `SaveLine`; `NewNight` (hidden) with the question and its two buttons. Pause: `SaveLine`. Variables: `SaveRequest`, `bHasSave` on the title; `SaveRequest`, `ContinueRequest` on BP_Detective; `NightMinutes` (Float) on BP_NocturneGameMode |
| `graphs/wbp_title.dsl` | Asks `/bp/save` as it opens; shows Continue; Begin asks first when a night is kept; `Begin` is now its own event, used by Begin, the question's button and Continue |
| `graphs/bp_detective_ui.dsl` | `SaveNow`, `OnSaved`, `ContinueNight`, `OnContinued`; `OpenPause` calls `SaveNow`; BeginPlay starts a one-minute timer on `SaveNow` |
| `graphs/bp_gamemode_save.dsl` | `Restore(Name)`: what `Reveal` does to the level, with no sound and no notebook line |
| `tools/unreal/ui/apply_graphs.ps1` | Remakes the three new request variables and writes the game mode's graph first |

## 6. Queue for the PC session

Commit the Unreal project first.

1. Fetch main. Run `tools/unreal/build_ui.py` with `ONLY = ['WBP_Title', 'WBP_Pause']` and `REPLACE = True`. It also adds the new variables to BP_Detective and BP_NocturneGameMode; anything it could not add is listed under `variables_to_add_by_hand`.
2. Run `tools/unreal/style_ui.py` (as after any rebuild), then `.\tools\unreal\ui\apply_graphs.ps1`. If the graphs already exist and use their variables, add the three new request variables by hand first and run it with `-GraphsOnly`.
3. Least sure in 5.9, to check first if a graph will not compile: `K2_SetTimer` by function name on the custom event `SaveNow`; the outputs of `BreakVector` and `BreakRotator` taken by position; `Conv_DoubleToString`; `K2_TeleportTo` (the pawn must end standing, not falling); setting `NightMinutes` on the game mode from the detective.
4. To try it by hand in the editor, the brain must be allowed to save. Stop the editor's brain and start one that keeps the night in a scratch file: `python -m tools.suspect_brain.server --test --save %TEMP%\nocturne-save.json` (the Python inside Unreal Engine, from the repo's folder).
5. Check, with a screenshot of each: (a) a fresh start shows no Continue; (b) examine one thing, open the pause menu, see the kept line, Return to the title, see Continue and its line; (c) Continue stands the player where they were, facing the same way, notebook intact; (d) with the study open, stop play, start again, Continue: the study's terrace doors are open and no reveal sound plays; (e) Begin with a night kept shows the question, "Keep the night I left" takes it away, "Begin a new night" starts; (f) after a final verdict, Return to the title shows no Continue.
6. Restart the editor's brain the usual way (`--test`, no `--save`) and run the existing in-game tests: nothing in them should change, because that brain keeps nothing.

## 7. Open, for whoever builds next

- **Nothing moves the clock yet.** No clock exists in the game today. `NightMinutes` is where it must count; once it does, the time of night is saved and restored with no further work, and the hour captions (scenes.json, NIGHT_HOURS) whose time is already past on Continue should be treated as shown.
- **No room name is kept.** Nothing in the level says which room the player is in, and the position alone restores the place.
- **The opening.** Continue never plays the opening scene. When the opening is wired to Begin, it must hang on the `Begin` event's new-night path only (the title's `BtnContinue` calls `ContinueNight` first).
- **A night left in the middle of an interview** comes back with the player standing where they last were reported, not in the interview. The conversation itself is kept up to the last finished answer.
- **Return to the title while a suspect is still answering, then Continue at once:** the old answer can finish a moment later and be written, and the continued night does not hold it until its own next change writes again. One answer can be lost that way; nothing is corrupted.
- **Leaving by Alt+F4 or a crash** loses at most the last minute of walking. Nothing said or found is lost: those are written as they happen.
