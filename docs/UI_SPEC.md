# UI_SPEC.md: the screens of the core loop

What the player sees and presses at each step of Talk, Gather, Connect, Reveal and Accuse, plus the title, pause and AI key screens. Nothing here adds a feature: every screen is one step of the loop or a door to it.

- **Pictures:** `docs/ui/mockups.html` (open it in a browser) and the same 18 frames as images in `docs/ui/shots/`. Backgrounds and faces in them are drawn stand-ins.
- **The look as data:** `tools/unreal/ui/layout.py` writes `theme.json` (colours, fonts, type sizes, button kinds), `restyle.json` (how each existing screen changes) and `screens.json` (the new title and pause screens).
- **Spoilers:** the notebook, connection and ending sections quote the case.

**Status, plainly.** The session on Jacob's PC has built working interview, key, notebook (with connect and show-to-suspect) and accusation screens, in plain placeholder styling. This work restyles those screens in place and adds a title and a pause menu. The scripts have been run only against a stand-in editor in tests. **Nothing here has been run in Unreal yet**, and the graphs for the two new screens have not been compiled. Section 8 says what is in the game after the scripts run and what is still only a design.

## 1. Rules for every screen

1. One level deep. No screen opens a second menu on top of itself, except the AI service card when the service fails.
2. The suspect's face is never covered while they speak. Interview text sits along the bottom edge, normally within the lowest third; a long answer may rise above it (4.4).
3. The player never types a note and is never shown an objective, a marker, a score or a clock. Time is the parlor clock's chime (STYLE.md section 7).
4. A wrong guess costs nothing and explains nothing: a pair that does not connect, or a note that does not break a story, gets one plain line.
5. Nothing on screen says which clue matters. "Ask about" lines name a person and a subject, never a conclusion (EVIDENCE.md rule 2).
6. Red (`#C2375B`) appears in the UI only for the accusation and for a contradiction the player has found. STYLE.md keeps red for danger and desire. Buttons that confirm ordinary things are lamp amber. This differs from AI_KEY_SETUP.md, which asked for a red primary button and red error text on the key screen: the key screen's button is amber and its status line, errors included, is ink on ivory.
7. Every word a player reads is in `layout.py` or comes from the suspect brain, so it can be proofread in two places.

## 2. Type and colour

| Use | Font | Notes |
|---|---|---|
| Titles, ending cards, headings on paper | Bodoni Moda Medium | An Italian didone, as on a 1962 film's titles |
| Reveal line, ending text | Bodoni Moda Italic | |
| Everything else in the UI, subtitles | Jost (Light, Regular, Medium) | The 1960s grotesque STYLE.md asks for. Labels are small capitals, widely spaced |
| Notebook lines, slips, typed boxes | Special Elite | A worn typewriter face |
| The detective's own conclusions | Homemade Apple | Handwriting: only for lines made by connecting two others |

All four are free to ship in a game: Jost and Bodoni Moda under the SIL Open Font License, Special Elite and Homemade Apple under Apache 2.0. The font files and their licence texts are in `art/fonts/`. Jost and Bodoni Moda were cut to fixed weights from their variable files, because Unreal does not pick weights from a variable font. This settles the "license to be confirmed" note in STYLE.md section 9; the choice of faces is decision D32 in DECISIONS.md.

Colours are STYLE.md's Look A palette, with three paper tones (`#F1E7D2`, `#E6D9BE`, `#FFF8E6`), ink (`#141A33`) and ivory text (`#F6F0E4`). Sizes are set for 1920 by 1080 and scale with the window.

## 3. Keys

| Where | Key | Does |
|---|---|---|
| Walking | E | Speak to a suspect, or examine an object (the game's Interact action) |
| Walking | Tab | Open or close the notebook |
| Walking | Esc, or P | Pause. In the editor's Play mode Esc also stops play, so P is the one to test with |
| Walking | F2 | The AI key screen (kept from M4; the title and pause menus also open it) |
| Interview | Enter | Ask what is typed |
| Interview | Esc | Leave the conversation |
| Any menu | Mouse, or Tab and Enter | Choose |

In an interview the keyboard belongs to the question line, so Notebook and Leave are also buttons.

## 4. The screens and their states

### 4.1 Title (frame 01) — new, `WBP_Title`
Shown over the live parlor when the game starts. "Capri · 18 August 1962", NOCTURNE, three choices.

| State | What shows |
|---|---|
| Key saved | "AI service" is followed by the service in use |
| No key | "AI service  no key yet". Begin still works |
| The AI helper is not running | "AI service  the AI helper is not running" |

- **Begin the night:** the title goes away and the player is standing in the parlor. If no key is saved, the key screen opens first (AI_KEY_SETUP.md section 1). It can be closed without a key.
- **AI service:** opens the key screen over the title. Closing it returns to the title.
- **Leave:** quits.
- **Continue the night:** shown above Begin only when a night was left unfinished, with one small line beside it ("Nine lines in the notebook. Left on Sunday 20 December."). It puts the player back where they stood. With a night kept, Begin asks once, in place: "Begin a new night? The night you left will be written over." (`docs/release/SAVE_GAME.md`; not yet run in the editor.)

### 4.2 AI key (frame 02) — exists, restyled
An ivory card on the dimmed villa. Today's working screen has a drop-down for the service, one hidden key box, "Test and save" and "Close"; it tests a key before saving and shows the result on one status line.

| State | Status line |
|---|---|
| Empty box, Save pressed | "Paste your key into the box first." |
| Testing | "Testing the key. This takes a few seconds..." |
| Works | "The key works. Saved. First word in N ms." and the box clears |
| Refused | The title and sentence from AI_KEY_SETUP.md section 4, for example "Wrong service for this key" |
| Helper not running | "The suspects' AI helper is not running on this PC, so the key could not be tested." |

**Target (frame 02), not built:** four service cards with maker, cost per play-through and a "Free" tag on Gemini; the two-model choice; a separate "Test connection"; "Remove this key"; "Where do I get a key?". The data for all of it is served by the new routes in section 6, so the PC session only has to lay the widgets out.

### 4.3 Walking (frame 18) — scripted as `WBP_Walk`, not yet run in the editor
**`docs/FIRST_NIGHT.md` is the guide to this screen and to everything a new player meets before the first question.** The aim dot, the label and the teaching lines' own place (the Inspector's card) are built as data and graphs there; the paragraph below is the original target.

A 6-pixel dot for aim. One line near the bottom when something within reach can be spoken to or examined ("E  Speak to Enzo Rinaldi"). Three teaching lines, each shown once: they are the story's three prompts (`data/story/scenes.json`, OPEN_420 to 440), each held for its own moment with the player's key in front, as section 9c says. The interview's "Enter to ask. Esc to leave." is that screen's own hint line and exists today. A new notebook line is named at the top right for six seconds; that exists today.

### 4.4 Interview (frames 03 to 08) — exists, restyled
After the restyle: no box. A low shade along the bottom edge, as tall as its words: a short answer leaves a shallow shade and a long one pushes it upward, so nothing runs off the screen (a first run on the PC showed seven-line answers cut off by a fixed height). An answer of about twelve lines would reach the face; none that long has been seen, and the cure then is shorter answers, not a smaller face. Inside the shade: the suspect's name in spaced amber capitals; their words as a centred subtitle; under it one line to type on; a hint; Notebook and Leave.

| State | What the player sees | In the game after the scripts |
|---|---|---|
| Your turn | The last answer stays up. The cursor is on the question line | Yes |
| Sent, before the first word | The face reacts at once. The subtitle shows "..." | Yes |
| Answer arriving | Sentences are added as they are checked and spoken | Yes |
| Something worth keeping | "Notebook: <title>" above the name, in typewriter face | Yes |
| A question typed while they speak | It is kept on the line and nothing is sent until they finish | Yes (M4) |
| Showing a note | Notebook, pick one line, "Show this to the suspect". The notebook closes and the suspect answers "What do you say to this?" with that line in front of them | Yes (M5-05) |
| The service fails | The title and sentence replace the subtitle | Yes, as plain text |
| Leave | Esc or the Leave button. The camera returns to the player | Yes |

**Target, not built:** the newest sentence in candle colour for a moment and at most three lines on screen (frame 05); the player's own sent line greyed on the left while they wait (frame 04); a tray that lays the notebook lines along the bottom so the face stays in view while choosing, with lines already shown to this suspect dimmed, and the chosen line clipped beside the question line so the player can say their own words with it (frames 06 and 07; `/bp/shown` serves the dimming); a one-line italic reveal at the top when a room opens (frame 07); the failure as a small ivory card with "Try again" and "AI service" buttons (frame 08).

### 4.5 Notebook (frames 09 to 11) — exists, restyled
After the restyle: an ivory page with a leather edge down the right side of the screen, so the room or the suspect stays in view. Title, one instruction line, the lines as typewritten rows, a result line in handwriting, and three buttons.

| State | What the player sees |
|---|---|
| Empty | "Nothing yet. What the suspects tell you, and what you examine, is written here." |
| One line picked | The row is amber. "Show this to the suspect" lights up during an interview |
| Two lines picked | Both amber. "Connect these two" lights up |
| A third pick | Replaces nothing: picking a picked row lets it go |
| Connected | In typewriter ink: "New in the notebook: <title>". Both picks clear and the new line appears in the list |
| Not connected | "Those two lines do not connect." Nothing else |
| Accuse | Lit only outside an interview. Opens the accusation |

**Target (frames 09 to 11), not built:** an open two-page book. Index tabs file the lines under Everything, Lucia, Nico, Enzo, The villa and My reasoning. The left page lists title and source; the right page shows the chosen line in full, the suspect's own words, and "Ask about" lines. Lifting a line and dropping it on another (or Enter on each) tries the pair; a contradiction is written in red handwriting and a deduction in blue ink. `/bp/entries` serves the tab, the source line, the quote and the "Ask about" lines for every row.

### 4.6 Accusation (frames 12 to 14) — exists, restyled
After the restyle: one ivory page on a nearly black screen. "Who killed Arturo Vale?", three name buttons, "You name Enzo Rinaldi." in red, a typewriter box for how, when and why, a red "Say it in front of everyone" and a quiet "Not yet".

| State | What the player sees |
|---|---|
| No one named, Submit pressed | "Name one of the three first." |
| Too little said | "Not yet: say how, when and why". Not counted as an attempt |
| Judging | "..." |
| Verdict | The ending's title and text on the same page (4.7) |
| Not enough, first time | "You may make your case once more before dawn." The page stays usable |
| Any other verdict | "The case is closed." The names and the submit button go dead |
| The judge cannot be reached | "Not yet: <the service's sentence>". Not counted as an attempt |

The page never shows which parts of the reasoning counted.

**The three-step accusation (frames 12 to 14), scripted as a new screen, `WBP_Accusation`.** It is added beside the old page, which is not touched; the notebook's Accuse button is pointed at it by one graph entry (`graphs/wbp_notebook_ui.dsl`), and writing the old entry back undoes it. Same route, same answer.

| Step | What the player sees | Leaves by |
|---|---|---|
| 1, who | "Who killed Arturo Vale?", three name cards, "No one named yet." then "You name Enzo Rinaldi." in red | "Say why" (needs a name, else "Name one of the three first."), or "Not yet" back to the villa |
| 2, why | The name in red, a typewriter page for how, when and why | "Read it back" (needs words, else "Say how, when and why first."), or "Change the name" |
| 3, say it | The name, the player's own words read back on a page, "Say it in front of everyone. Once said, it cannot be unsaid." | The one red button, "Say it in front of everyone", or "Change the words" back to step 2 |
| Judging | Both buttons go dead; "The room is very quiet." | The ending card |
| Refused or no answer | Back on step 2 with "Not yet: <why>" or "No answer. The suspects' AI helper is not running on this PC." Not counted as an attempt | |

Left out of the frames on purpose: the photographs (they need a captured still of each face; the cards are names until then), the character count, and clipping notebook lines to the page (the brain accepts them, the game does not send them).

### 4.7 Endings (frames 15 and 16) — text on the old page; a full-screen card with the new one
Five cards: The truth, Enough, Not enough, and The wrong person twice. The words come from the brain (`bridge.ENDINGS`, first wording by the director). The restyle sets the title in Bodoni and the text in Bodoni Italic.

**The ending card (frames 15 and 16), scripted as a new screen, `WBP_Ending`.** Opened by `WBP_Accusation` when the verdict arrives. Full screen on near-black: the ending's title in end-title type, a rule, its text in italic, "Fine" (not shown while a retry is left), then "Make your case once more" (shown only when the brain says a retry is left, which is after a first Not enough) and "Return to the title" (reloads the level). The gathering scene behind the card is not built: the card is on a plain dark field.

### 4.8 Pause (frame 17) — new, `WBP_Pause`
Esc or P while walking. The villa blurs and dims. Back to the villa, Notebook, AI service, Return to the title. "Return to the title" reloads the level. The night is written as the pause menu opens, and a small line under the menu says so once it is true ("The night is kept as you go. You can leave and come back to it."), so nothing is lost and no confirmation is needed; the title then offers Continue.

## 5. What the restyle changes, screen by screen

All of it is in `restyle.json`, keyed by the widget names the PC session's scripts gave. Nothing is created or deleted.

| Screen | Change |
|---|---|
| `WBP_Interview` | The box becomes a full-width low shade, pinned to the bottom and sized by its content. Name, subtitle and hint centred. Question line with no box. Buttons become quiet text |
| `WBP_KeySetup` | Dark panel becomes an ivory card, 980 by 640. Bodoni heading, ink text, amber "Test and save" |
| `WBP_Notebook` | Ivory page with a leather edge, 640 wide, down the right side. Typewriter rows. Result line in typewriter ink (the graph writes every outcome to that one line, so it cannot be red until the graph can tell a contradiction apart). Amber "Connect these two", red "Accuse" |
| `WBP_NoteRow` | Label in small capitals, text in typewriter. The row button itself is left alone, because the notebook's graph colours a picked row through it |
| `WBP_Accuse` | Ivory page, 1040 by 800. Typewriter reason box, 250 high. Red "Say it in front of everyone". Verdict in end-title type |

## 6. Routes added to the suspect brain's plain-text door

In `tools/suspect_brain/bridge_ui.py`, served by `server.py`. Same format as `bridge.py`. They add to the PC session's routes and replace none.

| Route | Answers |
|---|---|
| `GET /bp/entries?game=` | Every notebook line with its index tab, source line, the suspect's words and "Ask about" lines |
| `GET /bp/shown?game=&suspect=` | The lines this suspect has already been shown |
| `GET /bp/case?game=` | Attempts made, whether the case is closed, the last ending |
| `GET /bp/services` | Each service with maker, saved-key hint, chosen model, both models' names and cost per play-through, and whether it has a free allowance |
| `POST /bp/test?service=&model=` | Tests a typed key, or the saved one, without saving |
| `POST /bp/select?service=&model=`, `POST /bp/forget?service=` | Change service or model; remove a key |

"Ask about" lines live in `tools/suspect_brain/leads.py`: the fifteen from EVIDENCE.md's table, word for word, and one for each contradiction that points at the person contradicted. A test fails if a line contains a conclusion word.

## 7. Open points for the director and Jacob

- The four font families (section 2) are decided: D32 in DECISIONS.md.
- **Saving** is decided (D35) and built on the helper's side: one night, kept by itself, "Continue the night" on the title. `docs/release/SAVE_GAME.md`; its section 6 is the PC's queue.
- **Subtitle size.** One size is specified. A size setting would be the first setting that is not the AI service; not proposed until someone asks.
- **Notebook wording.** EVIDENCE.md's table gives each clue a notebook sentence that differs from the one in `case_data.py`. The screens show what the brain sends. The story-audio-agent should pick one.
- **Timestamps.** STYLE.md wants each line stamped with the time. Since D39 the helper has the night's clock and `/bp/entries` sends the time each line was written ("23:42"); the notebook's rows do not show it yet.
- **Portraits** for the accusation's photographs need a captured still of each MetaHuman.

## 8. What is in the game after the scripts run

| | After the scripts | Still a design |
|---|---|---|
| Look A type, colour and paper on all five existing screens | Yes | |
| Title screen and pause menu | Yes, once their graphs compile | |
| Four-card key screen with costs | | Yes |
| Walking prompt and aim dot | | Yes |
| Interview tray, clipped note, reveal line, failure card | | Yes |
| Two-page notebook with tabs and "Ask about" | | Yes (data is served) |
| Three-step accusation and full-screen ending card | Yes, once their graphs compile | Photographs, character count, clipped notebook lines, the gathering scene behind the card |

## 9. How to apply it (for the session on the PC)

Commit the Unreal project first. Run each script through unreal-mcp's `execute_python`, as the other `tools/unreal/*.py` scripts are run. Each returns a JSON result; `skipped` lists any cosmetic property this engine version refused, and nothing else stops for it.

1. `tools/unreal/import_ui_fonts.py`. If a font reports FAILED, its line says how to import that one by hand. Without fonts the next steps still work, in the default font.
2. `tools/unreal/style_ui.py`. Check each screen reports `compiled: true` and an empty `missing` list. The script calls a compile failed if the tool's reply contains the word "error" and then does not save; if a good compile is reported as failed for that reason, read the `compile` text and adjust the check in `umg.py`. Take screenshots of the five screens and compare with frames 03, 02, 09, 12.
3. `tools/unreal/build_ui.py`. Builds `WBP_Title`, `WBP_Pause`, `WBP_Ending` and `WBP_Accusation` and adds the variables. Screens that exist already are left alone, so it is safe to run again after the first two were built. Any it could not add are listed under `variables_to_add_by_hand`.
4. Run `tools\unreal\ui\apply_graphs.ps1` (written by the PC session on the first run). It remakes the object variables with the right type and writes the seven graphs in order; `-GraphsOnly` skips the variables once graphs use them. By hand, the order is the same: write the graphs with the Blueprint graph tool, in this order, because each uses members the one before adds: `graphs/wbp_title.dsl` onto `WBP_Title`; `graphs/bp_detective_ui.dsl` onto `BP_Detective`; `graphs/wbp_pause.dsl` onto `WBP_Pause`; `graphs/wbp_keysetup_ui.dsl` onto `WBP_KeySetup`. Then the accusation, which can be done on its own later: `graphs/wbp_ending.dsl` onto `WBP_Ending`; `graphs/wbp_accusation.dsl` onto `WBP_Accusation`; `graphs/wbp_notebook_ui.dsl` onto `WBP_Notebook`. Not used in the PC session's graphs before: `KismetStringLibrary.Trim`, `KismetStringLibrary.TrimTrailing`, events with an Integer parameter. Node names follow the ones already used in `tools/unreal/*.dsl`. The ones not used there before, to check with FindNodeReferences if a write is refused: `self.Construct`, `UserWidget.IsInViewport`, `KismetSystemLibrary.QuitGame`, `GameplayStatics.SetGamePaused`, `GameplayStatics.OpenLevel`, `GameplayStatics.GetCurrentLevelName`, `Key|P`, `Key|Escape`.
What the first run on 5.9 changed, now in the files: engine calls take no world-context `self` argument; the HTTP request is held in a plain Object variable; BeginPlay keeps `self.WatchEvidence`; leaving the accusation and the ending card's retry set game-only input and hide the cursor, because the notebook is put away when the accusation opens.

Order matters with the older scripts: `add_interview_notes.py` and `add_interview_buttons.py` set the interview panel to a fixed 1100 wide. If either is run again after the restyle, run `style_ui.py` again afterwards, or the panel narrows.

Known small gap: if Begin is pressed before the brain has answered whether a key is saved, the key screen opens even though one is.

5. `tests/m5_*` accusation test: it drives `WBP_Accuse` (BtnEnzo, Reason, BtnSubmit, VerdictTitle). After the notebook entry is replaced it must drive `WBP_Accusation` instead: a name button, BtnNext, Reason, BtnRead, BtnSay, then read EndTitle and EndText on `WBP_Ending`.

6. Tests that will need a line changed, because the title now comes first: `tests/m4_key_screen.py` expects the key screen at the moment play starts (it now opens when Begin is pressed with no key), and every in-game test should click `BtnBegin` on `WBP_Title` after play starts, the way they close the key screen today.

To change the look later: edit `tools/unreal/ui/layout.py`, run it, run `style_ui.py` again.

## 9b. The Settings screen (M8-P5, not yet run in the editor)

Requirements and what is built: `docs/release/SETTINGS_MENU.md` section 10. Pictures: `docs/ui/shots/18-settings-picture.jpg` to `22-settings-controls.jpg` (drawn from the screen data outside Unreal).

- `WBP_Settings` is one more new screen in `screens.json`; `build_ui.py` builds it like the others. Title and pause each gain a **Settings** entry, so on the PC those two are rebuilt: `ONLY = ['WBP_Title', 'WBP_Pause', 'WBP_Settings']`, `REPLACE = True`, then write `wbp_title.dsl`, `wbp_pause.dsl`, `wbp_settings.dsl` and `bp_detective_ui.dsl` again (BP_Detective gains the variables `SettingsRequest` and `LastSetting`).
- `graphs/wbp_settings.dsl` is generated by `layout.py` from `tools/suspect_brain/settings.py`. Do not edit it by hand; if the editor needs a different call, change `GRAPH_HEAD` in `layout.py`.
- Routes on the plain-text door: `GET /bp/settings` (everything to show), `GET /bp/settings/apply` (everything to do, asked at start), `POST /bp/settings/step?key=&dir=`, `/keep?yes=`, `/reset?tab=`, `/bind?action=` (body: the key's name), `/screen?w=&h=`, `/bench?score=`. Answers are `set`, `note`, `cmd`, `vol`, `opt` and `confirm` lines.
- **2026-12-20, after Jacob's play test:** the tabs did not change page (`ShowTab` lacked its `else`). Fixed in `layout.py`; on the PC only `apply_graphs.ps1 -GraphsOnly -Only wbp_settings` is needed, then `editor_tests.ps1 -Only settings`. Steps and the hand check: `docs/release/SETTINGS_MENU.md` section 11.
- Least sure in the editor: finding a widget by a built name (`GetWidgetFromName`), the `Tick` event as the 15-second clock, the `Float` variable `KeepLeft`, and whether each console command takes hold in a packaged game.
- Left for the PC session: fill `BP_Detective.ApplySetting` (volumes, subtitle and text options, speeds, keys), post the desktop size and the benchmark score at start, the press-a-key capture, a brightness test picture.

## 9d. The saved night (M8-P8, not yet run in the editor)

`docs/release/SAVE_GAME.md`: what is kept, the three routes, the files changed (section 5) and the PC's queue with what to check (section 6). Title and pause are rebuilt once more (`ONLY = ['WBP_Title', 'WBP_Pause']`, `REPLACE = True`); `apply_graphs.ps1` now writes `bp_gamemode_save.dsl` first. The editor's brain runs with `--test` and so keeps nothing: the existing in-game tests see the title exactly as before.

## 9c. Credits screen and the three teaching lines (M8-P6, M8-P7, not yet run in the editor)

**Credits.** `WBP_Credits` is one more new screen in `screens.json`: an ivory card with the credits in a scroll box and a Back button, opened by a new **Credits** entry on the title. Its lines are `docs/release/credits_screen.txt`, one text block a line, so the screen cannot say anything the generated file does not; `layout.py` reads that file, and a test fails if the two differ. Order after any change to `docs/CREDITS.md` or the sound manifest: `python -m tools.release.credits`, then `python tools/unreal/ui/layout.py`. On the PC: `build_ui.py` builds it with the others (the title is rebuilt for its new button), then write `graphs/wbp_credits.dsl` and `graphs/wbp_title.dsl`. After a later change to the credits the screen must be rebuilt (`ONLY = ['WBP_Credits']`, `REPLACE = True`). Untested: how a long link wraps, and scrolling with a gamepad.

**Teaching lines.** STYLE.md allows three one-line prompts and no more. They are the three written at the end of the opening, and they are no longer shown there together: each is held for the first time it is useful and shown once (`tools/suspect_brain/hints.py`).

| Line | Held for | Key shown in front |
|---|---|---|
| Walk up to someone and ask, in your own words. | the first time someone is within reach | the player's key for "Look closer, talk" |
| Look closely at anything that interests you. The notebook keeps what matters. | the first time something that can be examined is within reach | the same key |
| In the notebook: join two entries, put one to a suspect, or make your accusation. | the first time the notebook holds two lines | the player's key for the notebook |

The game reports what happened with `POST /bp/hint?game=<id>&on=person|thing|entry`; the helper answers with the line only when one is due, with the key from the player's settings, and remembers it in `hints_shown.json` beside the settings, so a player is taught once on this PC. `BP_Detective` has `Hint` and `OnHint` (`graphs/bp_detective_ui.dsl`), which show the line where a new notebook line is announced. **Since `docs/FIRST_NIGHT.md`:** "person" and "thing" are called by the walking view's look (`tools/unreal/first_night/bp_detective_walk.dsl`), the lines land on the Inspector's card, and `&pad=1` shows a gamepad's button. **Queued for the PC (older list, kept for the record):** the three calls to `Hint` (nothing in the game reports "within reach" yet; "entry" belongs after the notebook toast in `OnObserved` and after an interview adds a line), leaving the three prompt beats out of the opening when it is played, and a quieter presentation than the notebook toast, which plays the new-note sound.

## 10. Tests

- `python -m unittest tests.test_ui_data` (22): the JSON files match `layout.py`; every colour, font, text style and button kind referred to exists; red is used only for the accusation and contradictions; every widget the restyle names is one the PC session's scripts really made; every member the new graphs use exists; and the three editor scripts run end to end against a stand-in editor, creating the right widgets and deleting nothing.
- `python -m unittest tests.test_bridge_ui` (11): the new routes, over HTTP, with a stand-in model and an in-memory key store.
- Not tested: anything in Unreal.
