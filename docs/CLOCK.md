# The clock of the night

The night runs from 23:10, when Enzo locks the study, to 06:10, when the Carabinieri launch comes in (CASE.md section 1). Until now nothing moved the time. Decision: `docs/DECISIONS.md`, D39. Task: M6-P1.

**State on 2026-12-20:** the rules are built in the helper and tested in the cloud (35 tests in `tests/test_clock.py`). The game's side is written as two graph files and two scripts and has **not been run in Unreal**. Section 6 is the queue for the PC.

## 1. What the player notices

- No clock is ever on screen (UI_SPEC.md rule 3). Time is told the way STYLE.md asks: the parlor clock chimes the quarters and strikes the hours, the detective's notebook writes five short captions through the night (midnight, two, four, a quarter past five, a quarter to six), each notebook line carries the time it was written ("23:42"), the crickets thin after two, and in the last half hour the first birds come in and the sky greys.
- Time passes only when the detective does something. Standing still, reading the notebook, waiting for a suspect's AI to answer, or pausing costs nothing.
- At 06:00 no more questions are taken. The last ten minutes of the night are the accusation, in front of everyone.

## 2. What moves the time

| The detective | Minutes |
|---|---|
| asks a question and is answered | 2 |
| confronts a suspect (something from the notebook is shown) | 3 |
| takes a first close look at a thing | 2 (looking again is free) |
| makes a connection that holds | 1 (a wrong one costs nothing, as before) |
| walks into another room | 1 |

A question the AI service never answered (no key, no credit, no connection) costs nothing.

**How long that is.** 410 minutes to the last call. About 150 questions with the looking and walking a night takes, or some three hours of play for a talkative player. The scripted full play-through, which wastes nothing, reaches every line of the notebook by 00:40 (90 minutes), so a first-time player has more than four times what the case needs. The numbers are five constants in `tools/suspect_brain/clock.py` (`COST`) and are meant to be tuned after the first real playtest.

**Why not real time.** A real-time clock charges the player for typing slowly and for a slow AI model, runs under a menu unless every screen stops it, and makes a night left on the title screen a different night when it is continued. A clock moved by actions is fair, the same on every PC, and can be tested without the editor.

## 3. What the hour changes

| Time | What happens |
|---|---|
| 23:10 | The night begins. The study is locked (it opens by what Lucia admits, never by the hour) |
| every quarter | The parlor clock chimes one, two or three phrases; on the hour four phrases and the strokes of the hour. After a long conversation only the latest is played, not a queue |
| 00:00, 02:00, 04:00, 05:15, 05:45 | The detective's caption for the hour (scenes.json, NIGHT_HOURS), once each, only while walking. One that falls due during a conversation waits until the player can read it |
| 02:00 to 03:00 | The crickets fall to about a third |
| 05:15 to 06:10 | The sky light rises to three times its night value (the dawn sequences go to six) |
| all night | The moon, the candles, the sea, the fog, the grade and the island's other sounds follow the hour: `docs/NIGHT_LIGHT.md` (D42). Their rows come on the same answer, after the lines below |
| 05:40 to 06:10 | The crickets fade out and the dawn birds fade in (AUDIO_MAP.md, "Dawn") |
| 06:00 | The last call. Nothing the detective does carries the clock further. The helper refuses a new question, a first look and a connection; the game opens the accusation |
| 06:10 | The launch (the dawn sequences, after the verdict) |

The suspects' written lines for the hour (`data/story/ambient.json`, "after 03:00" and so on) take the clock as `clock.hhmm(state.clock)`.

## 4. Where the rules live

`tools/suspect_brain/clock.py`. The time is part of the night (`GameState.clock`, minutes since 23:10) and is kept with it by the save, so Continue comes back at the same minute with nothing played twice. The engine spends the minutes itself as each thing happens, so every route is covered, the spoken one too.

One route on the plain-text door, sent by the game every two seconds while the player walks:

```
POST /bp/clock?game=<id>&x=&y=&walking=<0|1>
  clock<t>minutes<t>HH:MM<t>phase<t>room<t>crickets<t>birds<t>sky
  chime<t>1..4
  strike<t>1..12
  caption<t>beat id<t>words<t>seconds
```

- `phase` is `night`, `lastcall` or `over`. `lastcall` is a state, answered every time, so a night left at 06:00 and continued still ends the same way.
- `room` is worked out from x and y by the level's floor plan (parlor, study, terrace, lemon_walk, garden_steps), so no trigger volumes are needed in the level. A room changes only when the player is 60 cm inside the next one: dithering in a doorway costs nothing.
- With `walking=0` only the clock line and the chimes are answered. While a suspect is answering, the clock line alone is answered and nothing is counted.
- Before anything has happened in a night the answer is 23:10 and walking costs nothing: looking about never makes a night (the same rule the save uses).
- `POST /bp/turn` (and `/turn`, and the voice server's `/talk`) answer `lastcall` with status 409 after 06:00.
- `GET /bp/entries` now fills its time field.

The save's `clock=` on `POST /bp/save` is still read and no longer used: the helper's own clock is what is written and what `POST /bp/continue` answers.

## 5. The game's side (written, not run)

| File | What it adds |
|---|---|
| `tools/unreal/clock/place_clock.py` | Two sound beds in the outliner folder Audio/Night (crickets, dawn birds), tags NIGHT_CRICKETS and NIGHT_BIRDS, and a check that the longcase clock stands where the chime is played |
| `tools/unreal/clock/bp_gamemode_clock.dsl` | `ApplyNight(Crickets, Birds, Sky)`, `Ring(Chimes, Strikes)` and its timer `ClockSound` |
| `tools/unreal/clock/bp_detective_clock.dsl` | `AskClock`, `OnClock`, `LastCall` |
| `tools/unreal/clock/apply_clock.ps1` | Adds the seven variables and writes the two graphs, game mode first |
| `tools/unreal/ui/graphs/bp_detective_ui.dsl` | One line in BeginPlay: the two-second timer on `AskClock` |

## 6. Queue for the PC session

Steps 2 and 3 are now done together with the light of the hour: follow `docs/NIGHT_LIGHT.md` section 6, which runs both placement scripts and the one apply script.

Commit the Unreal project first.

1. Fetch main. Restart the editor's brain so it has the new route.
2. Run `tools/unreal/clock/place_clock.py` through execute_python (after `import_audio.py`, and again whenever that is rerun). Read `problems` in its answer: a missing sound only silences that sound.
3. Run `.\tools\unreal\ui\apply_graphs.ps1 -GraphsOnly -Only bp_detective_ui`, then `.\tools\unreal\clock\apply_clock.ps1`.
4. Least sure in 5.9, to check first if a graph will not compile: the type names `Integer`, `Float`, `String` and `Boolean` given to AddVariable; `AmbientSound.AudioComponent` and `SkyLight.LightComponent` read as properties; `AudioComponent.AdjustVolume`; `SkyLightComponent.SetIntensity` on the level's sky light; `Actor.bHidden` read on self; `KismetMathLibrary.SelectString`; `Conv_StringToInt`.
5. Check, with a screenshot or a log line for each: (a) standing still for five minutes, `NightMinutes` does not move; (b) one question moves it by 2, a first look by 2, parlor to terrace by 1, and standing in the terrace doors by 0; (c) after eight questions the clock chimes from the north wall of the parlor; (d) set the helper's clock forward (`--test` brain: play the scripted run, which ends near 00:40) and see the midnight caption once; (e) the notebook's lines show their times; (f) Continue comes back at the same minute and plays no chime.
6. To see dawn without playing a night: stop play, start the brain with `--test --save %TEMP%\nocturne-save.json`, examine one thing, quit to the title, edit `"clock"` inside `"state"` in that file to 400, Continue, and ask five questions. Check the birds, the grey sky against the locked exposure (the 3x is a first guess and nobody has looked at it), the strike of six, the refusal of a sixth question and the accusation opening.
7. Run the existing in-game tests: the scripted play-through must still reach "The truth" (it ends at 00:40 on the clock, far from 06:00).

## 7. Open, for whoever builds next

- **The scene at 06:00.** `LastCall` shows one caption and opens the accusation page. The helper has the rest since D40: `story.last_call(state, clock.hhmm(state.clock))` gives the scenes to play first (DAWN_LAST_CALL, then the gathering), and `POST /bp/silence` ends the night if nobody is named. Neither is wired into `LastCall` in the game yet.
- **An interview open at 06:00.** The helper refuses the next question with `lastcall` and status 409; the interview screen does not yet say why or close itself (`bp_suspect_live.dsl` may read the answer as a turn's id, or as the helper not running).
- **Back on the accusation page at 06:00** puts the player in the villa again with nothing left to do but open the notebook and accuse; the page is not opened a second time by itself. `BP_Suspect.OnTurnStarted` should end the interview on that answer, and the next `AskClock` then makes the last call.
- **The suspects' lines for the hour** are written and take the clock, but nothing in the game plays ambient lines yet.
- **The clock's hands.** The longcase clock is one mesh and its hands do not move. A player who walks up to it reads a wrong time. Either a clock with separate hands, or keep the face in shadow.
- **The numbers.** Two minutes a question is a first guess that fits "a few hours". The first playtest should say whether dawn is felt at all; if nobody gets past 02:00, raise the costs.
- **The caption's place on screen.** It uses the notebook's toast line, as the teaching lines do; its own typewriter line is UI_SPEC.md section 4.3.
