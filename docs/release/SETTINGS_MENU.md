# Settings menu: requirements (M8 draft)

A draft for the director and Jacob. **Status, 2026-12-20:** a first Settings screen is written from this draft and waits for its first run in the editor; section 10 says what is and is not in it. The requirements below are unchanged. It says what the Settings screen must do so that the game holds 60 fps on more PCs than Jacob's, the player can set up the AI, and people who need subtitles or larger text can play. Each requirement has an id and a way to test it.

**Scope check.** PLAN.md names a settings menu (M8) and subtitles, text size and key remapping (M7), and nothing more. Sections 1 to 6 are this draft's reading of what such a menu needs; a line marked *(proposal)* goes beyond what PLAN.md or STYLE.md says and is not to be built until the director or Jacob accepts it. The larger ideas are in section 8 and in `docs/DECISIONS.md` as P7 (first filed as P4).

**Blueprints only (D8).** Every graphics requirement below can be met with the engine's `GameUserSettings` functions, which Blueprints can call. No C++ and no plugin is needed.

## 1. Shape

- **S-1** One Settings screen, reached from the main menu and the pause menu, with six tabs: **Picture**, **AI service**, **Sound**, **Speaking**, **Subtitles and text**, **Controls**. (Speaking was added on 2026-12-20 with spoken questions: `docs/SPEAKING.md` section 5.) No tab opens a further page (STYLE.md section 9: no menu deeper than one level).
- **S-2** Opening Settings from the pause menu stops the game: no suspect speaks, and the dawn clock does not move.
- **S-3** Every change shows at once where that is possible (volume, subtitles, text size, brightness). Changes to resolution or window mode ask "Keep this?" and go back by themselves after 15 seconds without an answer.
- **S-4** Each tab has "Reset this tab". Nothing resets the AI key by accident: removing a key is its own button (AI_KEY_SETUP.md).
- **S-5** Settings survive closing the game. Picture settings are kept by the engine's own settings file. The AI service and model stay where `docs/AI_KEY_SETUP.md` section 3 puts them (`%APPDATA%\Nocturne\ai_settings.json`), and the key only in Windows Credential Manager. Sound, subtitle, text and control settings go in a small settings save, separate from the game save, so a new game never resets them.
- **S-6** The Settings screen itself works with mouse alone, keyboard alone, and gamepad alone. (The game as a whole still needs a keyboard to type questions; a gamepad-only way to ask them would be a new feature and is not proposed.)
- **S-7** The look follows STYLE.md and matches the key panel in `docs/AI_KEY_SETUP.md` section 2: ivory card, the UI grotesque. That panel puts a red accent on its primary button, while STYLE.md reserves red for the scarf, Lucia's lipstick and the bougainvillea and names no interface accent. Which is right is a styling decision for the director; this screen uses whatever the key panel ends up using.

## 2. Picture: presets for 60 fps

The promise is 60 frames per second. The player picks one of four presets or lets the game choose.

- **P-1** Presets: **Auto**, **Performance**, **Balanced**, **Quality**, **Cinematic**. One row of five choices, with one line under the selected one saying what it trades ("Sharpest picture. Needs a strong graphics card.").
- **P-2** **Auto** is the default on first launch. It runs the engine's built-in hardware benchmark once (a few seconds, behind the title card), picks a preset, and shows which one it picked.
- **P-3** What each preset sets. These are starting values. They must be replaced by measured ones (section 7).

| Preset | Engine quality level | Lumen lighting | Picture drawn at | Meant for |
|---|---|---|---|---|
| Performance | High, with Medium bounce light and reflections | on, in the engine's cheaper form; reflections are screen-space | 67 percent, sharpened up | older or laptop graphics cards |
| Balanced | High | on (the engine's 60 fps setting) | 75 percent, sharpened up | mid-range cards |
| Quality | High, with Epic textures and shadows | on (60 fps setting) | 100 percent | strong cards |
| Cinematic | Epic | on (the setting Epic tunes for 30 fps on consoles) | 100 percent | only cards that still hold 60 fps with it; Auto never picks it unless the benchmark says so |

The exact values, and the budget behind them, are in `docs/PERF_BUDGET.md` section 3 and `tools/build/perf_rooms.json`. `tools\perf.cmd` measures every room under each of them.

- **P-4** **The look is built on Lumen** (CLAUDE.md, STYLE.md section 2), so every preset keeps Lumen on. Performance uses the engine's cheaper Medium form of it and a smaller drawing size; the art-agent should still compare it side by side with Quality once. *(proposal)* If that is not enough on weak cards, a Lumen-off Performance preset would need a baked or faked bounce light and the art-agent's side-by-side sign-off, and it departs from STYLE.md. Not to be built without a decision.
- **P-5** Under the presets, five plain controls, each changing the preset to "Custom" when touched: **Resolution**, **Window mode** (full screen, borderless, windowed), **Frame rate limit** (30, 60, 120, none; default 60), **V-Sync**, **Brightness** (a slider with a test picture: "move until the candle is clear and the far wall is nearly black").
- **P-6** **Motion blur** on or off, default off. *(proposal)* A **field of view** slider, 70 to 100 degrees, default 80: STYLE.md section 5 fixes the camera at 80 degrees, and a narrow fixed view makes some players motion-sick, so this is an accessibility request against a fixed style rule. *(proposal)* A **film grain** switch: the grain is part of the fixed look (STYLE.md section 1), and some players find it hard on the eyes.
- **P-7** No frame-rate counter and no technical read-outs on this screen (STYLE.md: minimal on-screen text).
- **P-8** The game never starts at a resolution the screen cannot show, and starts windowed if the saved resolution is no longer available.

## 3. AI service

The panel is already specified in `docs/AI_KEY_SETUP.md` (D13): four services, the key box, two models with their cost, Test connection, Remove this key, and "Use the AI on this PC". For M8 it gains only:

- **A-1** One line of plain disclosure, shown when an online service is selected: "What you type is sent to [service] to write the suspects' answers. Nocturne runs no server; your notebook and saved game stay on this PC." With "Use the AI on this PC" selected it reads: "Nothing you type leaves this PC."
- **A-2** The estimated cost per play-through shown here must come from the same table as `docs/AI_KEY_SETUP.md` section 6, replaced by measured figures once M4-P6 has run.
- **A-3** If there is no internet, the tab says so in one sentence instead of failing a test call.

## 4. Sound

- **U-1** Four sliders: **Everything**, **Voices**, **Music**, **Room and sea**. Each plays a short sample when moved.
- **U-2** **Mono** switch, for players who hear with one ear: the suspects are placed in the room by sound, and nothing may be lost when that is folded to one channel.
- **U-3** Voices are never quieter than music and ambience at the default settings (to check against the mix in M7).

## 5. Subtitles and text

Every spoken line in Nocturne exists as text before it is spoken, whether the AI wrote it a moment earlier or it is one of the written lines (the deflections, the admissions from CASE.md, the fixed scenes). So subtitles cost nothing extra: they are the same text the voice reads.

- **T-1** **Subtitles** on or off. **Default: on.** PLAN.md M7 already requires a subtitle for every spoken line.
- **T-2** Each subtitle names the speaker ("LUCIA"), appears sentence by sentence as the voice reaches it, and is never more than two lines.
- **T-3** **Subtitle size**: small, medium, large. **Subtitle background**: none, soft, solid.
- **T-4** **Text size** for the notebook, the interview box and the menus: normal, large, largest. At "largest" nothing is cut off or overlaps at 1920 x 1080 (automated screenshot check).
- **T-5** **Plain notebook type** switch: replaces the handwriting-style and typewriter faces (STYLE.md section 9) with the plain UI face.
- **T-6** Nothing is told by colour alone. The scarf is "the red scarf" in the notebook's words, the role cards are named by role, and a selected clue is marked by an outline as well as by colour.
- **T-7** The typed-question box accepts Windows dictation (Windows key + H), so a player who cannot type easily can speak their questions with what Windows already has. To test on the PC; no speech feature is built for it.

## 6. Controls

- **C-1** Every action can be given another key or button (PLAN.md M7). The actions are few (D9): walk, look, interact, notebook, leave, pause.
- **C-2** **Mouse sensitivity** and **stick sensitivity** sliders, **invert vertical look** switch.
- **C-3** No action needs a held button, a quick double press or two buttons at once.
- **C-4** A key that is given to two actions is shown as a conflict and cannot be saved that way.
- **C-5** The three one-line prompts in the game (STYLE.md) show the player's own key, not the default.

## 7. How this gets tested

| What | How | Where |
|---|---|---|
| Each preset that the game offers on a PC holds 60 fps in every room there | `tools\perf.cmd`: every room view under every preset | built (`docs/PERF_BUDGET.md`); not yet run in the real editor |
| Auto picks a preset that holds 60 fps | Run Auto, then the fly-through | nightly |
| Settings survive a restart | Set every option, restart Play, read them back | new in-editor test |
| Nothing overlaps at the largest text size | Screenshot each screen at "largest", check by eye once, then compare automatically | new in-editor test |
| Every action can be rebound and used | Rebind each action, inject it, check the game reacts | new in-editor test |
| Performance preset keeps the look | Side-by-side screenshots, art-agent sign-off (P-4) | once |
| PCs other than Jacob's | **Cannot be tested by the team.** Section 9 | needs Jacob |

## 8. Proposals, outside the plan (waiting for Jacob)

Recorded in `docs/DECISIONS.md` as P7 (first filed as P4). None is built.

1. **Captions for what a suspect's face and body do.** The suspects' tells are part of how the player catches a lie (a look away, a touch of the earring). A player who cannot see them well gets less of the game. The engine already emits each reaction as a tag from a closed list, so a caption such as "[Lucia touches her earring]" is cheap. It is new on-screen text, which STYLE.md keeps minimal, so it is a choice.
2. **A relaxed clock.** If the dawn clock runs in real time, slow readers and slow typists are under pressure that has nothing to do with deduction. Option: the clock only moves when the player acts (asks, examines, connects), or a "relaxed clock" switch. This touches the design of the clock, which is M5 work.
3. **An upscaler from the graphics-card makers** (DLSS, FSR, XeSS). It could add a great deal of frame rate on weaker cards. It needs a plugin per maker, their plugins have lagged behind new engine versions before (D16 notes this for NVIDIA), and the engine's own upscaler is already used above. Recommendation: not for release.
4. **A screen reader for the menus and the notebook.** Valuable, and not small. Recommendation: not for release; say so plainly on the store page.

5. **The three lines marked *(proposal)* above:** a Lumen-off Performance preset, a field of view slider, a film grain switch. Each departs from a fixed line in STYLE.md.

## 9. What only Jacob can settle

- **Minimum and recommended PC.** The team has one PC to measure on. The store page needs a minimum graphics card. Either Jacob borrows or names a weaker PC to run `tools\nightly.cmd -Quick` on, or the store page states only what was measured and says so.
- **The proposals above.**

## 10. What is built (2026-12-20, task M8-P5; not yet run in the editor)

The rules live in the helper, where they can be tested without the editor: `tools/suspect_brain/settings.py` (what is offered, defaults, the saved file, what the game must do about each change), reached through `/bp/settings...` on the plain-text door. The screen (`WBP_Settings`, in `tools/unreal/ui/layout.py`) and its graph (`graphs/wbp_settings.dsl`, generated from the same list) only show rows and pass presses on. Pictures: `docs/ui/shots/18` to `22`.

| Requirement | State |
|---|---|
| S-1 five tabs, from title and pause | Written. The AI tab holds a simplified disclosure line: one fixed sentence that does not name the chosen service (A-1 asks for the name). The service is still chosen on the key screen, reached from the title's "AI service" button; a button to it from this tab was cut in review, because the key screen would open under Settings and take the mouse away when closed. **Queued for the PC:** choosing the service inside the tab |
| S-2 stops the game | Settings opens over the pause menu without resuming |
| S-3 shows at once; "Keep this?" for resolution and window | Written; the seconds come from the helper's `confirm` line and are counted by the screen's Tick, which runs while paused, and again by the helper. A change is written to the file only once kept, so closing the game during the question brings back the old picture. A press on another row or a reset counts as no |
| S-4 reset per tab, never the AI key | Written and tested |
| S-5 survives closing | Tested for the file (`settings.json` beside `ai_settings.json`). **Differs from the draft:** picture settings are kept in the same file and sent again as console commands at start, instead of the engine's own settings file, so one place holds everything |
| S-6 mouse, keyboard, gamepad | Every control is a button; focus order is untested |
| S-7 look | Ivory card, amber main button, as the key screen |
| P-1, P-3, P-4 presets | Written as console commands (`sg.*`) with the same levels `tools\perf.cmd` measures (`tools/build/perf_rooms.json`; a test keeps them alike). Custom keeps the levels of the preset it was made from. Starting values still |
| P-2 Auto | The helper turns a benchmark score into a preset (`/bp/settings/bench`). **Queued for the PC:** run the engine's benchmark once and post its score |
| P-5 resolution, window, frame limit, V-Sync, brightness | Written. Brightness has no test picture yet (queued) |
| P-6 motion blur | Written. Field of view and film grain are proposals: not built |
| P-8 never an impossible resolution | Tested in the helper. **Queued for the PC:** post the desktop's size at start (`/bp/settings/screen`) |
| A-2, A-3 | Not built (cost figures wait for M4-P6; the key screen already reports a failed connection) |
| U-1 four volumes, U-2 mono | Saved and sent as `vol` and `opt` lines. **Queued for the PC:** `BP_Detective.ApplySetting` must set the sound class volumes; samples on change are not built |
| T-1 to T-5 | Saved and sent as `opt` lines. **Queued for the PC:** the interview, notebook and menus must read them |
| C-1, C-4 rebinding | Built (D60, `docs/KEYS.md`): a Change button per row catches the key, the helper refuses a shared or reserved key (tested), and Enhanced Input's user settings move and keep it. Escape, Enter, Backspace and the two main mouse buttons stay fixed. **Queued for the PC:** `tools\unreal\keys\apply_keys.ps1` and KEYS.md section 4 |
| C-2 speeds and invert | Saved and sent as `opt` lines; **queued for the PC** to apply |
| T-6, T-7, C-3, C-5 | Not touched by this work |

## 11. The tabs that would not change (found in Jacob's play test, 2026-12-20; task M8-P11)

**What he saw.** Settings opened from the title and from the pause menu and the Picture rows worked, but pressing Controls or Sound (title) or AI service (in the game) left the Picture page showing.

**Why.** In the graph language, `(if c a b)` runs `a` and then `b` when `c` holds; the other branch has to be written `(else b)`. `ShowTab` was generated without the `else`, so each tab made its own page visible and collapsed it in the same breath, and never touched any other page. Picture, visible from the start, stayed up. (Pressing Picture itself would have emptied the card.) Nothing else was wrong: the buttons were wired and the presses arrived.

**The fix** is one line in `tools/unreal/ui/layout.py` (`settings_graph`), and `graphs/wbp_settings.dsl` written again from it. The screen's widgets do not change, so nothing is rebuilt.

**Tests.** `tests/test_ui_data.py` now runs the graph's own `ShowTab` for every tab from every page and requires that page and only that page; it also reads every graph in `tools/unreal/ui/graphs/` and `tools/unreal/` and refuses an `if` that sets the same thing twice in one branch. Both fail on the old graph. `tests/m8_settings.py` is the same walk in the real screen, for the PC.

### For the PC session: apply and verify

1. Fetch `main` (or merge it into the PC branch). Close nothing; the Nocturne editor is open and not in Play.
2. Write the one graph and compile: `.\tools\unreal\ui\apply_graphs.ps1 -GraphsOnly -Only wbp_settings`. Expect `--- wbp_settings: write ok | compile` with no error. Do **not** run it without `-GraphsOnly` (removing variables that graphs use breaks them), and do not rebuild `WBP_Settings` with `build_ui.py`: the widgets are right as they are.
3. Save `WBP_Settings` (Save All).
4. Run the in-editor test with the helper running as for the other tests: `.\tools\build\editor_tests.ps1 -Only settings`. It opens Settings from the title, then begins the night and opens it from the pause menu. In each place it presses all six tabs along the row and back and checks that exactly that tab's page shows; on Picture, Sound, Speaking, Subtitles and text, and Controls it steps one row (motion blur, music, show what was heard, subtitle size, mouse speed) one way and back and checks the value on the screen followed; then Done. It leaves every value as it found it. Twelve pictures: `settings-title-<tab>.png` and `settings-pause-<tab>.png`.
5. Look at the twelve pictures: each shows its own page, the row of tabs is whole, nothing spills off the card (Controls is the longest page).
6. By hand, once in each place (title, then pause with P in the editor or Escape in the packaged game), with the mouse, because the test presses buttons without a pointer:
   - click each of Picture, AI service, Sound, Speaking, Subtitles and text, Controls: the page changes each time;
   - on every page with rows press the left and right arrow of every row: the value changes, and the arrow at an end of its range greys out;
   - Resolution or Window raises "Keep this?": try "Keep it" once and "Go back" once, and once let it run out (15 seconds) and see it go back;
   - "Reset this tab" on each page that has it puts that page's values back and leaves the other pages alone;
   - Speaking: "Check the microphone" opens the headset card over Settings and comes back to it;
   - Done closes Settings; the title (or the pause menu) underneath takes clicks again; from pause, Resume gives walking back with no pointer left on the screen.
7. Package only when the coordinator's packaging rule allows it (the level must show the player first), then repeat step 6 in the desktop game, since that is what Jacob plays.

**Not proven:** nothing here has been run in Unreal. The cause is read from the graph language's own use elsewhere in this repo (every other two-way `if` uses `(else ...)`), and the old file reproduces exactly what Jacob saw when its `ShowTab` is run by the test. `tests/m8_settings.py` has never run: the least sure parts are `is_visible()` and `get_is_enabled()` on the widgets from editor Python, and whether the helper's answers arrive while the game is paused inside the test (they do in play, since the Picture rows worked for Jacob). What a row *does* to the game beyond its value on the screen (volumes, subtitles, speeds, keys) is still the queue in section 10.
