# Accessibility: what was checked, what was found, what is left

Written 2026-12-20 for the release work. No spoilers. This is an audit of the game's **data**: the look of every screen (`tools/unreal/ui/theme.json`, `screens.json`, `restyle.json`), what the Settings screen offers (`tools/suspect_brain/settings.py`), every written line, subtitle and sound caption (`data/story/`), the four typefaces (`art/fonts/`) and the pace the voices are asked to speak at. **Nothing here looked at the running game.** No screenshot was taken, and section 6 lists what only the editor can answer.

The audit is a program, so it can be run again after any change:

    python -m tools.release.accessibility            a summary; fails on anything new
    python -m tools.release.accessibility --md       the tables in section 4
    python -m tools.release.accessibility --swatch docs/release/accessibility/colours_as_seen.png

`tests/test_accessibility.py` runs it on every pull request. What fails today is written down in the tool (`KNOWN`, one reason each) and does not turn the tests red. A new failure does, and so does a fixed one that is still excused.

## 1. In short

- **What the player reads most is safe.** The suspect's words, the typed question, the notebook, the accusation, Settings and the credits are all far above the contrast a person with low vision needs (10:1 to 17:1; the line is 4.5:1). 396 of 415 text-and-background combinations pass, after two colour changes from findings F-4 and F-6 were made (below).
- **Red against amber, the one colour pair that matters, survives all three kinds of colour blindness**, and each of those buttons also says what it does in words.
- **One thing is told by colour alone: which notebook rows are picked.** It is a pale wash that is hard to see for anyone. This is the finding to fix first (F-1), because picking rows is the Connect step of the game.
- **Sound captions are written (31 of them) but cannot be switched on**: Settings has no row for them (F-2).
- Subtitles, their size and their background are in Settings and on by default; every one of the 119 written spoken lines has its subtitle, named, in at most two lines of 42 characters.
- At the two larger text sizes several boxes are too small (section 4, "Larger text"). The sizes themselves are not written anywhere yet (F-10).

## 2. How it was checked

| Part | Method | Standard |
|---|---|---|
| Contrast of words | Every text style on every screen, against the ground it sits on. See-through colours are mixed with what is under them. Where the ground is the 3D room, two stated cases: the night (`#0E1A3A`) and a candle-lit stone wall filling the frame (`#E9DCC3`), the worst the villa can offer. Hovered buttons too. | WCAG 2.2, 1.4.3: 4.5:1, or 3:1 for large text (24 px and up; no face in the game is bold) |
| Marks that are not words | Outlines and fills that tell a control or a state | WCAG 2.2, 1.4.11: 3:1 |
| Colour blindness | Each pair of colours that means two different things is run through a simulation of protanopia, deuteranopia and tritanopia (Machado, Oliveira and Fernandes, 2009, full severity) and the difference measured with CIEDE2000. Under 20 is flagged; that threshold is this audit's own, chosen with margin (about 10 is "seen side by side, missed at a glance"). Then, for every pair: what else tells them apart, read from the screens' data | SETTINGS_MENU.md T-6: nothing is told by colour alone |
| Larger text | The longest real words for each box, measured with the real font files (advance widths read from the `.ttf` files), at the three text sizes. Heights assume a line height of 1.3 and that words grow while padding and fixed boxes do not. **An estimate**, to tell the PC session where to look | T-4: nothing cut off at "largest" |
| Subtitles | The written lines against the subtitle rules in `data/story/ui_text.json`; the pixel width of the widest line at each subtitle size; the pace each voice is asked for | BBC Subtitle Guidelines: 160 to 180 words a minute. The Game Accessibility Guidelines point to the same source |
| Controls, timing, motion | Read from `settings.py`, `hints.py` and STYLE.md | C-1 to C-4 |

**Stated assumptions.** Settings offers text size normal / large / largest and subtitle size small / medium / large, but nothing in the repository says how big each is. The audit uses 100% / 125% / 150% for text and 30 / 36 / 46 px for subtitles (36 is the theme's subtitle size). The subtitle backgrounds are taken as: none, the interview's own shade (78% dark) for "soft", and the same colour opaque for "solid". If the game uses other values, change them at the top of the tool.

![The palette as seen with each kind of colour blindness](accessibility/colours_as_seen.png)

*Rows: normal sight, protanopia, deuteranopia, tritanopia. Columns: red, amber, candle, lemon, green, ivory, ink, paper, night; then a picked notebook row beside an unpicked one. Red and amber stay apart in every row. Red and green drift together in rows two and three; the game never asks the player to tell those two apart. The picked row is barely there in any row.*

## 3. Findings, most blocking first

Each has a number that the tool's allow-list refers to. "Change" is the exact edit recommended; two have been made (the faint hint line in F-4 and the red buttons' hover in F-6); the rest have not, because those files belong to other work.

**F-1. A picked notebook row is marked by a pale colour only.** Blocks: the Connect step, for players with low vision and in a bright room for anyone. The row gets an amber wash (`tools/unreal/wbp_notebook.dsl`, `LinearColor(0.95, 0.72, 0.2, 0.55)`), which against the paper is about 1.05:1 where 3:1 is needed, and nothing else changes. T-6 promises "a selected clue is marked by an outline as well as by colour"; that outline does not exist.
*Change:* in the notebook's graph, when a row is picked also set a 2 px ink outline on the row (ink on paper is 14:1) and put a mark in front of its label, for example "● " before the row's title; clear both when it is let go. In `tools/unreal/ui/layout.py` this is a `line: ["ink", 2]` on the row's box. No new colour is needed.

**F-2. Sound captions exist but cannot be turned on.** Blocks: deaf and hard-of-hearing players lose the clock (the game's only timekeeper is its chime), the launch at dawn, and every sound beat in the opening. `data/story/ui_text.json` says "Sound captions are a separate switch, off by default" and holds 31 captions; all 9 sound beats in the scenes have one. `settings.py` has no row.
*Change:* in `tools/suspect_brain/settings.py`, add to the "text" tab `("sound_captions", "Sound captions", ON_OFF, "off")` and add `"sound_captions"` to `OPTS`; then rerun `tools/unreal/ui/layout.py`. Also add captions for the five musical stingers (a new line, a connection made, a connection that is not one, an admission, a door unlocking), which today have none: every one of them is doubled by words on screen, so this is completeness, not a blocker. Suggested, in the captions' plain style: "[A soft chime]", "[Two notes, rising]", "[One low note]", "[A slow chord]", "[A bolt slides back]".

**F-3. Words drawn straight on the room, with only a drop shadow.** Blocks: reading subtitles with the background set to "None", and the "Notebook: ..." line that appears while walking, whenever a lit wall is behind them (1.2:1). On the night sky they are fine (15:1).
*Change:* keep "Soft" as the default subtitle background (it is; soft passes at 10.6:1 even on the bright wall) and say in the Settings note for that row that "None" can be hard to read in lit rooms. Give the walking "Notebook: ..." line (`WBP_Notebook`, `Toast`) the same soft shade behind it: in `layout.py`, a border of `#08060EC7` with padding `[14, 6, 14, 6]`. The three teaching lines use the unused `prompt` style, which has the same weakness: give them the same shade when they are built.

**F-4. The interview's quietest words are too quiet. Half fixed in `layout.py` on 2026-12-20: `faint` is now `#F6F0E49E`, the same strength as the dimmed text (5.2:1 over a bright room, 6.9:1 on the dark shade); the editor needs `style_ui.py` rerun to show it. The quiet buttons under the pointer are not fixed: a fainter hover was tried and withdrawn, because a 5% tint can hardly be seen and its pass was bare.** Blocks: finding "Enter to ask. Esc to leave." (ivory at 40%, 15 px: 3.5:1 on the dark shade, 3.1:1 over a bright room) and the Notebook and Leave buttons when the pointer is on them (4.2:1).
*Change as first recommended (see the note in the heading for what was done):* in `layout.py`, `THEME["colors"]["faint"]`: `#F6F0E466` to `#F6F0E4A6` (65%), which gives 5.5:1 over a bright room and 7.5:1 on the dark; and `THEME["buttons"]["quiet"]["hover"]`: `#F6F0E41A` to `#F6F0E40D` (4.66:1), or make the hovered label full ivory.

**F-5. Small print on the title and pause screens depends on what is behind it.** Blocks: little; the menu choices themselves pass (27 px ivory). Over a lit wall, "Capri · 18 August 1962", "Paused", the AI service status line and the foot line fall to between 2.3:1 and 3.7:1.
*Change:* in `layout.py`, the title's `Veil` from `#0E1A3AB3` (70%) to `#0E1A3AD9` (85%), and the pause menu's shade from `shade_light` to `shade` (5.7:1 and 4.6:1 for the small capitals). Or leave the veils and check the two screens by eye on the PC: the title camera may never frame a lit wall.

**F-6. Two buttons lose contrast under the pointer. Half fixed in `layout.py` on 2026-12-20: the red buttons now darken to `#A82E4E` (5.8:1), where every other button lightens, which wants an eye in the editor after `style_ui.py` and `build_ui.py` are rerun. The quiet paper buttons are not fixed; an ink label is the better change.** Blocks: little, and only for mouse users. The red "Accuse" and "Say it in front of everyone" buttons lighten to `#D64A6E` on hover, where ivory lettering is 3.65:1 (it is 4.64:1 at rest). The quiet paper buttons ("Not yet", "Close", "Reset this tab") drop to 4.12:1.
*Change:* in `layout.py`, the hover of `danger` and `paper_danger` from `#D64A6E` to a darker red such as `#A82E4E` (5.8:1); the `paper_quiet` label from `p_small` (dimmed ink) to ink, or its hover from `#141A331A` to `#141A330D` (4.56:1, a bare pass; ink is the better fix).

**F-7. One voice is asked to speak faster than subtitles can be read.** The voice bible gives Nico's evasive mood 190 words a minute; a subtitle stays up only as long as the voice speaks. 180 is the usual ceiling. Every other voice and mood is between 95 and 175.
*Change:* in `tools/suspect_brain/voice.py`, Nico's evasive delivery to a range whose middle is 180 or less (for example "170 to 185"); or accept it, since the answer stays on screen until the player asks the next question. This is a story-and-voice call.

**F-8. Live answers are not yet held to the two-line rule.** Written lines are cut into cues of two lines of 42 characters by `tools/story.cues`. An AI answer cannot be cut ahead of time. The rule in `ui_text.json` says "the same splitter is applied to each sentence as it arrives", but nothing in the helper does it: it hands over whole sentences.
*What the game needs at run time:* show one sentence at a time as it is spoken (it already arrives that way); wrap at 42 characters; never show more than two lines of the newest sentence in a cinematic, and in the interview let the panel grow upward as it does now. The cheap way is for the helper to run `story.cues()` on each sentence before sending it, so the Blueprint only shows lines. At subtitle size "large" (46 px), 42 characters need about 1050 px of the interview's 1240, so the rule holds at every size.

**F-9. The three teaching lines vanish after 8 seconds and never return.** A slow reader, or someone who looked away, is never told how to talk to a suspect or open the notebook. *Change:* in `tools/suspect_brain/hints.py`, either keep each line up until the player has pressed the key it names, or mark it as shown only when that key is first pressed. The keys are also listed in Settings, Controls, which is the fallback today.

**F-10. The larger text sizes are named but not defined, and several boxes will not hold them.** `settings.py` sends `text_size` as "large" or "largest" and leaves the meaning to the game. Until the sizes are written down, T-4 ("at largest nothing is cut off") cannot be tested.
*Change:* add to `settings.py` one table, `TEXT_SCALE = {"normal": 1.0, "large": 1.25, "largest": 1.5}` and `SUBTITLE_PX = {"small": 30, "medium": 36, "large": 46}`, and send the number with the `opt` line. Steam's own bar for calling text size adjustable is 38 px at 1080p; 46 px subtitles clear it, and body text at 150% is 31 px, so notebook and menu text would fall short of that figure unless "largest" goes to about 180%.
Then, from the estimates in section 4: make the Settings card scroll (the Controls tab is already about 20 px too tall at normal size by this estimate, and 270 px too tall at largest); stack the notebook's three buttons, or shorten "Show to suspect" to "Show" (three side by side need about 650 px of 572 at large); let the accusation's read-back page scroll; widen the Settings value box from 330 to 380 px.

**Not a finding, noted.** A disabled button ("lights up when it can be used") is told only by being dimmer. That survives colour blindness, and the instruction line under the notebook's title says what to pick, so it stands. `data/story/ui_text.json` holds a string "The launch comes at 06:10" while UI_SPEC.md says no clock is ever shown; whichever wins, a deaf player needs the chime captions of F-2 to know the time.

## 4. Results

Generated by `python -m tools.release.accessibility --md`. Widget names are the ones in the screens' data.

### Contrast of words: everything that fails, and the closest passes

| Screen | Words | Style | Size | On | Text | Ground | Ratio | Needs |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WBP_Notebook | Toast | note | 20 px | bright | #FFC872 | #E9DCC3 | 1.13 | 4.5 | **fails** (has a drop shadow) |
| Subtitles | background none | subtitle | 36 px | bright | #F6F0E4 | #E9DCC3 | 1.19 | 3.0 | **fails** (has a drop shadow) |
| WBP_Pause | Over | caps | 16 px | bright | #F2A33A | #79736C | 2.26 | 4.5 | **fails** |
| WBP_Pause | SaveLine | small | 16 px | bright | #C6C0B6 | #79736C | 2.61 | 4.5 | **fails** |
| WBP_Title | Over | caps | 16 px | bright | #F2A33A | #4F5463 | 3.63 | 4.5 | **fails** |
| WBP_Title | SaveLine | small | 16 px | bright | #B7B5B3 | #4F5463 | 3.68 | 4.5 | **fails** |
| WBP_Title | AiLine | small | 16 px | bright | #B7B5B3 | #4F5463 | 3.68 | 4.5 | **fails** |
| WBP_Title | Foot | small | 16 px | bright | #B7B5B3 | #4F5463 | 3.68 | 4.5 | **fails** |
| WBP_Settings | BtnReset_pictureLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Settings | BtnReset_soundLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Settings | BtnReset_textLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Settings | BtnReset_controlsLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Accusation | BtnBackLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Accusation | BtnChangeLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Accusation | BtnEditLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_KeySetup | BtnCloseText (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Accuse | BtnBackLabel (hover) | p_small | 15 px | paper | #5B607A | #DAD2C2 | 4.12 | 4.5 | **fails** |
| WBP_Interview | BtnNotebookLabel (hover) | btn_quiet | 15 px | bright | #B6B0A8 | #4D4848 | 4.19 | 4.5 | **fails** |
| WBP_Interview | BtnLeaveLabel (hover) | btn_quiet | 15 px | bright | #B6B0A8 | #4D4848 | 4.19 | 4.5 | **fails** |
| WBP_Accusation | BtnSayLabel | btn_light | 17 px | paper | #F6F0E4 | #C2375B | 4.64 | 4.5 | ok |
| WBP_Notebook | BtnAccuseLabel | btn_light | 17 px | paper | #F6F0E4 | #C2375B | 4.64 | 4.5 | ok |
| WBP_Accuse | BtnSubmitLabel | btn_light | 17 px | paper | #F6F0E4 | #C2375B | 4.64 | 4.5 | ok |
| WBP_NoteRow | RowTitle (picked) | p_caps | 13 px | paper | #5B607A | #F6E1A2 | 4.77 | 4.5 | ok |
| WBP_Title | BtnKeepNightLabel (hover) | btn_quiet | 15 px | bright | #ABABAD | #313A53 | 4.90 | 4.5 | ok |
| WBP_Settings | Note_picture | p_small | 15 px | paper | #5B607A | #F1E7D2 | 5.03 | 4.5 | ok |
| WBP_Settings | BtnReset_pictureLabel | p_small | 15 px | paper | #5B607A | #F1E7D2 | 5.03 | 4.5 | ok |
| WBP_Settings | Note_sound | p_small | 15 px | paper | #5B607A | #F1E7D2 | 5.03 | 4.5 | ok |

396 of 415 combinations pass.

### Subtitles on each background

| Background | Room behind | Ratio | Needs |  |
| --- | --- | --- | --- | --- |
| none | dark | 15.07 | 3.0 | ok |
| none | bright | 1.19 | 3.0 | **fails** (drop shadow only) |
| soft | dark | 17.29 | 3.0 | ok |
| soft | bright | 10.64 | 3.0 | ok |
| solid | dark | 17.74 | 3.0 | ok |
| solid | bright | 17.74 | 3.0 | ok |

### Marks that are not words

| Mark | Colours | Ratio | Needs |  |
| --- | --- | --- | --- | --- |
| Notebook: a picked row against an unpicked one | #F6E1A2 on #F1E7D2 | 1.05 | 3.0 | **fails** |
| Amber button on paper (its edge is an ink line) | #141A33 on #F1E7D2 | 13.96 | 3.0 | ok |
| Red button on paper | #C2375B on #F1E7D2 | 4.28 | 3.0 | ok |
| Plain paper button: ink outline on paper | #141A33 on #F1E7D2 | 13.96 | 3.0 | ok |
| Read-back page: hairline (ink at 35%) on paper | #A49F9B on #F1E7D2 | 2.13 | 3.0 | low, words or shape also say it |
| Ending: outline of the plain button, dark room | #8A602E on #0B0E20 | 3.45 | 3.0 | ok |
| Ending: outline of the plain button on the ending's night card | #8E612C on #13111B | 3.46 | 3.0 | ok |
| Settings: a tab (darker paper) on the card | #E6D9BE on #F1E7D2 | 1.14 | 3.0 | low, words or shape also say it |

### Colours that mean different things (difference: CIEDE2000; under 20 is flagged)

| Where | Pair | Normal | Protan | Deutan | Tritan | Hard to tell? | What else says it |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Notebook (Accuse beside Connect); accusation step 3 (Say it) against steps 1 and 2 | red button #C2375B / amber button #F2A33A | 45.0 | 40.4 | 27.3 | 24.6 | no | words | ok |
| Accusation: the name you chose, in red, against headings in ink | red on paper #C2375B / ink on paper #141A33 | 39.4 | 23.1 | 41.8 | 46.6 | no | words | ok |
| Notebook (target design): a contradiction in red handwriting against typed entries in ink | red on paper #C2375B / ink on paper #141A33 | 39.4 | 23.1 | 41.8 | 46.6 | no | words | ok |
| Notebook: a picked row (amber wash) against an unpicked row (paper) | amber wash on paper #F6E1A2 / paper #F1E7D2 | 11.1 | 11.3 | 10.9 | 6.5 | yes | nothing | **colour alone** |
| Interview: the suspect's name in amber against their words in ivory | amber on shade #F2A33A / ivory on shade #F6F0E4 | 27.4 | 28.2 | 25.5 | 25.9 | no | shape | ok |
| Interview: "Notebook: ..." in candle colour against the suspect's words in ivory | candle on shade #FFC872 / ivory on shade #F6F0E4 | 20.9 | 21.1 | 20.1 | 18.2 | yes | words | ok |
| Key screen (style p_status, defined but not used yet): green status against ink | green on paper #2D5A3A / ink on paper #141A33 | 34.6 | 32.2 | 29.6 | 19.7 | yes | words | ok |
| If green status and red text ever share a screen | green on paper #2D5A3A / red on paper #C2375B | 56.4 | 13.9 | 14.9 | 53.3 | yes | words | ok |
| Portrait tints of the three suspects (theme: photo_lucia, photo_nico, photo_enzo; not on any screen yet) | Lucia's tint #3A2530 / Nico's tint #2C2A3A | 9.1 | 4.0 | 6.3 | 15.4 | yes | words | ok |
| Notebook: Connect, Show and Accuse "light up" when they can be used | ink on amber #141A33 / ink at half strength on amber #835E37 | 39.1 | 38.9 | 42.4 | 41.2 | no | nothing | ok |

### Larger text: where words may stop fitting (estimates)

| Screen | What | Text size | Needs | Has |  |
| --- | --- | --- | --- | --- | --- |
| WBP_Settings | height of the card, Tab_picture | normal | 739 px | 820 px | fits, just |
| WBP_Settings | height of the card, Tab_controls | normal | 840 px | 820 px | **may not fit** |
| WBP_Notebook | Connect, Show to suspect and Accuse side by side | normal | 548 px | 572 px | fits, just |
| WBP_Settings | height of the card, Tab_picture | large | 821 px | 820 px | **may not fit** |
| WBP_Settings | height of the card, Tab_controls | large | 964 px | 820 px | **may not fit** |
| WBP_Notebook | Connect, Show to suspect and Accuse side by side | large | 648 px | 572 px | **may not fit** |
| WBP_Settings | height of the card, Tab_picture | largest | 905 px | 820 px | **may not fit** |
| WBP_Settings | height of the card, Tab_sound | largest | 771 px | 820 px | fits, just |
| WBP_Settings | height of the card, Tab_text | largest | 771 px | 820 px | fits, just |
| WBP_Settings | height of the card, Tab_controls | largest | 1091 px | 820 px | **may not fit** |
| WBP_Settings | value "Same as the desktop" in its 330 px box | largest | 354 px | 330 px | **may not fit** |
| WBP_Settings | value "RightMouseButton" in its 330 px box | largest | 324 px | 330 px | fits, just |
| WBP_Settings | row KeepRow | largest | 1077 px | 1060 px | **may not fit** |
| WBP_Accusation | height of the card, StepSay | largest | 867 px | 712 px | **may not fit** |
| WBP_Accusation | row Names | largest | 945 px | 920 px | **may not fit** |
| WBP_Notebook | Connect, Show to suspect and Accuse side by side | largest | 748 px | 572 px | **may not fit** |

### Subtitles, captions and pace

| Check | Result | Detail |
| --- | --- | --- |
| Every written spoken line has a subtitle | ok | 119 spoken lines (fixed scenes and the suspects' written asides), 173 cues |
| The first cue of every line names its speaker (T-2) | ok | all named |
| No cue is more than 2 lines of 42 characters | ok | longest line is 42 characters |
| Every cue line fits the interview's 1240 px at subtitle size small (30 px) | ok | widest written line is 624 px; 42 characters of average width would be 687 px |
| Every cue line fits the interview's 1240 px at subtitle size medium (36 px) | ok | widest written line is 749 px; 42 characters of average width would be 824 px |
| Every cue line fits the interview's 1240 px at subtitle size large (46 px) | ok | widest written line is 957 px; 42 characters of average width would be 1053 px |
| Every sound a scene calls for has a caption | ok | 9 sound beats, 31 captions |
| The captions table the game reads holds every caption | ok | 31 of 31 |
| Sound captions can be switched on in Settings | **fails** | ui_text.json: "Sound captions are a separate switch, off by default". settings.py rows: subtitles, subtitle_size, subtitle_back, text_size, plain_notebook |
| Subtitles are on by default (T-1) | ok | default: on |
| Subtitle size and background can be changed (T-3) | ok | sizes: small, medium, large; backgrounds: none, soft, solid |
| Nico, evasive: asked pace is at or under 180 words a minute | **fails** | 190 words a minute (the subtitle stays as long as the voice speaks, and never under 1.2 s) |
| A live (AI) answer is split into two-line cues by the same rule | **fails** | tools/story.cues is the splitter for written lines; the helper sends whole sentences, so the game must wrap at 42 characters and show at most 2 lines |
| Asked pace of every voice and mood | 11 of 12 ok | limit 180 words a minute |

### Controls, timing and motion

| Check | Result | Detail |
| --- | --- | --- |
| Every action has a key the player can change (C-1) | ok | Walk forward (W), Walk back (S), Walk left (A), Walk right (D), Look closer, talk (E), Notebook (Tab), Leave (Escape), Pause (P) |
| No action is a held key, a double press or two keys at once (C-3) | ok | each action is one named key; nothing in settings.py or the screens' graphs asks for a hold. Turning an examined object with the mouse is unchecked: see the editor list |
| A key cannot be given to two actions (C-4) | ok | held by tests/test_settings.py |
| Motion blur is off unless the player turns it on | ok | default: off |
| Sound can be folded to one channel (U-2) | ok | default: off |
| Voices, music and room sound have their own volume (U-1) | ok | four sliders |
| Mouse and stick speed, and inverted look (C-2) | ok | three rows |
| The only timed question reverts safely | ok | "Keep this?" after a new resolution or window mode goes back by itself after 15 s; no answer loses nothing |
| A teaching line stays until the player has done what it teaches | **fails** | each of the three lines is shown once for 8 s and counted as seen when handed over (hints.py) |
| No camera shake; head bob off by default | ok | STYLE.md section 5 |

## 5. Does anything depend on colour alone? Screen by screen

| Screen | Where colour carries meaning | What else says it | Verdict |
|---|---|---|---|
| Title, pause | Amber small capitals are decoration; choices are words | Words | Holds |
| AI key | Nothing: the status line is ink for every outcome and says it in words (UI_SPEC.md rule 6) | Words | Holds |
| Interview | Amber name, candle-coloured "Notebook: ..." line, ivory speech | Position, typeface, and the word "Notebook" | Holds |
| Notebook | **Picked rows (amber wash)**; red Accuse beside amber Connect; red handwriting for a contradiction (target design) | Picked rows: **nothing**. Buttons: words. Contradiction: handwriting face and the label "Does not agree" | **Fails for picked rows (F-1).** With "Plain notebook type" on, the label is the only cue left for a contradiction: keep it on every row |
| Accusation | The chosen name in red; the red last button | The name is the words; the button says "Say it in front of everyone" | Holds |
| Ending | None | | Holds |
| Settings, credits | A tab is a darker paper (1.14:1) | Its word. But **the open tab is not marked at all**, by colour or otherwise | Holds for colour; mark the open tab (underline it) when the screen is built |
| In the room | The red scarf and other coloured things in the case | The notebook names them in words ("the red scarf"), per T-6. Not checked here: needs the case text read against each object, which the story tests are better placed to do | Unchecked |

## 6. What only the editor can answer (for the PC session)

Nothing below can be checked from the data. Each is a few minutes with the game open.

1. **Screenshots at text size "largest"** of every screen, at 1920 x 1080: nothing cut off or overlapping (T-4). Start with the rows marked "may not fit" above.
2. **Keyboard alone, then gamepad alone**, from the title to an accusation: every button can be reached, the order makes sense, and the focused button is visibly marked. The data sets no focus style, so Unreal's default is what shows; say whether it can be seen on paper and on the dark.
3. **Subtitles over the brightest view in the game** (the candle-lit parlor wall), with background None, Soft and Solid, at each size.
4. **A picked notebook row**, as drawn: the audit assumed how Unreal mixes the tint with the row's own brush.
5. **Windows dictation in the question box** (Windows key + H), T-7: does speech land in the box, and does Enter still send it.
6. **Examine view:** can an object be turned without holding a mouse button down (C-3), and does Esc close it.
7. **Mono** (U-2): with one earphone, is anything lost.
8. **The hint text of the typed boxes** ("Ask in your own words...", "How did they do it, when, and why?"): Unreal draws hints fainter than typed text by its own rule; check it can be read.
9. **Disabled buttons** in the notebook: can a dimmed Connect be told from a lit one at a glance.
10. **The opening blackout and the lighter:** one cut to black is not a flash. Confirm nothing flickers more than three times a second anywhere (candles included, at the Performance preset).
11. **Motion:** walk the villa with head bob off (the default) and confirm the interview camera's push-in is the only forced camera move.

## 7. Still a choice for Jacob (P7 in DECISIONS.md)

Unchanged by this pass, and none is built: captions for what a suspect's face and body do; a relaxed clock; a field of view slider; a screen reader for menus and the notebook. This audit adds weight to two of them. **Face captions:** the suspects' tells are part of catching a lie and reach a blind or low-vision player by no other route. **The clock:** whether time passes while the player types or reads is not recorded anywhere in the data, so "playable at your own pace" cannot be claimed either way until it is decided.

## 8. What the store page can honestly say

Steam shows a game's accessibility features on its store page and lets players search by them; the developer ticks them in Steamworks ([Steamworks: Accessibility Features](https://partner.steamgames.com/doc/accessibility_features), read 2026-12-20; the list has grown since it opened in 2025, so read it again before filling the form). Mapped to what Nocturne has. "Written" means in the helper and the screens' data with tests, **not yet run in the editor**; nothing in this table has been seen working in the game.

| Steam's feature | Nocturne | State | Claim it? |
|---|---|---|---|
| Subtitle Options | On by default, speaker named, three sizes, three backgrounds | Written; the game's screens do not read the options yet (SETTINGS_MENU.md section 10) | Yes, once seen working |
| Adjustable Text Size | Notebook, interview and menus in three sizes; subtitles separately | Written; sizes undefined and boxes too small (F-10). Steam asks for 38 px at 1080p | Only after F-10 |
| Captions (sounds other than speech) | 31 captions written | No switch (F-2) | Only after F-2 |
| Color Alternatives (nothing by colour alone) | Words on every button and label | One failure (F-1) | Only after F-1 |
| Custom Volume Controls | Everything, voices, music, room and sea | Written; sound classes not wired | Yes, once wired |
| Stereo Sound | Suspects are placed in the room by sound; mono switch as well | Written | Yes |
| Camera Comfort | Motion blur off by default, no camera shake, head bob off | Written. A field of view slider is a proposal | Yes |
| Keyboard Only Option | Every action is a key; look is on the mouse | **Not built**: looking needs a mouse or a stick | No |
| Mouse Only Option | Walking needs keys, questions are typed | Not built | No |
| Playable without Quick Time Events | The game has none | True by design | Yes |
| Playable at Your Own Pace | No timed inputs in conversation; the dawn clock is undecided (P7) | Open | Not until the clock is decided |
| Save Anytime | No save exists (proposal P5) | Not built | No |
| Adjustable Difficulty | None, by design | Not built | No |
| Narrated Game Menus | No screen reader (P7, recommended no for release) | Not built | No. Say so plainly |
| Contrast Controls | None | Not built | No |
| Remappable keys | Every action can be given another key | Written; key capture not built | Steam had no tag for this when read; say it in the description |

Two things worth a sentence on the page that no tick box covers: questions are typed in the player's own words, so a player who cannot type easily can use Windows dictation (to be confirmed, section 6 item 5); and the game cannot be played without reading English.

## 9. Sources

- [WCAG 2.2](https://www.w3.org/TR/WCAG22/), success criteria 1.4.3 (contrast), 1.4.11 (non-text contrast), 1.4.1 (use of colour).
- G. M. Machado, M. M. Oliveira and L. A. F. Fernandes, "A Physiologically-based Model for Simulation of Color Vision Deficiency", IEEE Transactions on Visualization and Computer Graphics 15(6), 2009.
- G. Sharma, W. Wu and E. N. Dalal, "The CIEDE2000 Color-Difference Formula", Color Research and Application 30(1), 2005 (the tests use its published pairs).
- [BBC Subtitle Guidelines](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/) (160 to 180 words a minute; two lines), and [Game Accessibility Guidelines: subtitle pace](https://gameaccessibilityguidelines.com/ensure-that-subtitles-captions-are-cut-down-to-and-presented-at-an-appropriate-words-per-minute-for-the-target-age-group/), which defers to it.
- [Steamworks: Accessibility Features](https://partner.steamgames.com/doc/accessibility_features).
