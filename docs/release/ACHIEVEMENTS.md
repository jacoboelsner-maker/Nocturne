# Steam achievements (proposal, not in the game)

No spoilers in this page. Fourteen achievements, each marking a step of the loop the game already has: talk, gather, connect, reveal, accuse. Nothing new is asked of the player and nothing is added to the screen; Steam shows its own small pop-up.

**This is a proposal.** Achievements are outside the core loop, so under the scope rule they wait for Jacob's yes in `docs/DECISIONS.md`. What exists today is the list, the rules that decide when each is earned (tested), and the files to upload. The game does not call any of it yet, and plays the same without it. No store has been chosen (`docs/release/RELEASE_PREP.md`); this only matters if it is Steam.

## The list

The one list is `data/steam/achievements.json`. This table is written from it; do not edit it here.

<!-- achievements table: generated, do not edit -->
| Name | What the player reads | Hidden until earned | Steam's name for it | Rule |
|---|---|---|---|---|
| Good Evening | Put your first question to a guest. | no | `ACH_FIRST_WORDS` | `first_question` |
| A Closer Look | Examine something in the villa. | no | `ACH_FIRST_LOOK` | `first_look` |
| The Whole Table | Speak to all three guests. | no | `ACH_WHOLE_TABLE` | `spoke_to_all` |
| Two and Two | Connect two lines in the notebook that belong together. | no | `ACH_FIRST_LINK` | `first_connection` |
| On the Contrary | Put a contradiction in front of a guest. | no | `ACH_ON_THE_CONTRARY` | `contradiction_shown` |
| A Small Correction | Hear a guest change their story. | no | `ACH_SMALL_CORRECTION` | `first_admission` |
| Everyone Has Something | Hear all three guests change their stories. | no | `ACH_EVERYONE` | `admission_from_all` |
| The Locked Room | Open a door that was closed to you. | no | `ACH_LOCKED_ROOM` | `study_open` |
| Loose Ends | Make every connection the notebook allows. | no | `ACH_LOOSE_ENDS` | `every_connection` |
| Nothing Left to Ask | Fill the notebook. Every line of it. | no | `ACH_FULL_NOTEBOOK` | `full_notebook` |
| Before the Launch | Name someone before the police arrive. | no | `ACH_ACCUSED` | `accused` |
| The Right Name | See the right person taken away at dawn. | yes | `ACH_RIGHT_NAME` | `right_person_held` |
| The Truth | Tell it so well there is nothing left to deny. | yes | `ACH_THE_TRUTH` | `the_truth` |
| In One Breath | Reach the truth with your first accusation. | yes | `ACH_ONE_BREATH` | `truth_first_time` |
<!-- end of achievements table -->

How they were chosen:

- **Only the loop.** Each rule reads the night's own record (the notebook, who has been spoken to, what has been admitted, the accusations). Nothing rewards wandering, speed, collecting or replaying.
- **Nothing for failing, nothing for bullying.** No achievement for a wrong accusation, for every ending, or for pressing a suspect until they break. One for making an accusation at all, so a player who gets it wrong still leaves with something.
- **No spoilers.** No name, description or Steam name mentions a guest or the solution, and a test fails if one ever does. The three that concern the ending are hidden on Steam until earned, with wording that gives nothing away even when a player chooses to reveal them.
- **The voice** is the game's (STYLE.md section 9): short, dry, 1962.

Not included, because the night's record does not hold what they would need: "no wrong connection all night" (a wrong connection costs nothing and is not written down, by design) and anything timed against the dawn clock (the clock is in the game, not in the helper).

## How one is earned

The rules are written as the settings and the teaching lines are, so they are tested without the editor, but they are kept out of the conversation helper for now: `tools/release/achievement_rules.py` is not copied into the game's `Helper` folder and the helper has no route for it. Nothing ships until Jacob says yes. Once he does, the game stays simple:

1. After anything that can change the night (an answer ends, a look, a connection, an accusation) the game asks the helper: `POST /bp/achievements?game=<id>`.
2. The answer is nothing, or one line per newly earned achievement: `achievement` and the Steam name, with the helper's usual field separator between them.
3. The game passes each name to Steam as it is.
4. Once at start the game asks with `&all=1` and passes on everything ever earned on this PC. Steam ignores what it already holds. This covers a player who was offline or started the game outside Steam.

What has been handed over is kept in `achievements_given.json` beside `settings.json`. Every rule is worked out from the night's record, so asking twice or loading a night again earns nothing twice.

**Not wired, on purpose:** this is a proposal (P10), so the route above does not exist yet. After a yes, the work is small: move the module into `tools/suspect_brain/` (the bundle step then carries it by itself), add the route to `server.py` beside `/bp/hint` (POST only, reading the night through `read()`, never making one), and build the Blueprint side.

## The Unreal side (Blueprints only, D8)

Read from Epic's documentation and forum guides on 2026-12-20. **None of it has been tried in this project or in engine 5.9.**

- Enable the engine's own **Online Subsystem Steam** plugin (it comes with the engine; no marketplace plugin and no C++ of ours).
- Add the lines in `docs/release/steam/DefaultEngine.achievements.ini` to the project's `Config/DefaultEngine.ini`, with the game's app id filled in. The plugin only knows achievements that are listed there, one `Achievement_<n>_Id=` line each; the file is generated so the list cannot drift.
- In Blueprint, two nodes: **Cache Achievements** once after start (it must succeed before anything is written), then **Write Achievement Progress** with the Steam name and progress 100 for each line from the helper. Guides disagree on whether full progress is 1.0 or 100; to settle on the PC with Steam's test app.
- Forum reports worth believing until disproved: Steam must be running; it does not work inside the editor's Play, only in a standalone or packaged game; several writes fired in the same moment can fail, so write them one after another (the helper can return several lines at once, for example at the ending); names are case sensitive.
- The released game is started by `Play Nocturne.cmd` (D20), which starts `Nocturne.exe`. Whether Steam's overlay and achievements attach to a game started that way is **unverified**; it is the first thing to test with a real app id.
- A build with no Steam (a tester's folder copy) must still run: the two nodes simply fail, and the game must ignore that.

## The Steamworks side

Read on 2026-12-20 from Steam's own guide: <https://partner.steamgames.com/doc/features/achievements/ach_guide>.

- Upload `docs/release/steam/achievements-definitions.csv` and `achievements-localization.csv` on the app's achievements page (drag both onto the upload box, then "Save imported data", then publish the change). Columns are Steam's own. "Hidden" is the `spoiler` column.
- **Icons are not made yet.** Steam wants a square PNG per achievement, 256 x 256 recommended (64 x 64 at least), named `<Steam name>_ACHIEVED.png`; it can make the grey unachieved version by itself. A one-line brief for each, in Look A's colours, is in the list (`icon`). An achievement without an icon cannot be released.
- A game not yet reviewed by Steam may hold at most 100 achievements. Steam's guide gives no length limits; ours are 32 characters for a name and 80 for a description, so each fits one line of the pop-up.
- English only, like the game.

## What only Jacob can do

- **Say yes or no to the proposal.**
- **A Steamworks account and an app id.** That is a sign-up and a fee to Valve per game, so the team may not do it. Until there is an app id, nothing above can be tried against Steam itself; Valve's public test app ("Spacewar", id 480) is the usual way to try the plugin and the nodes first, and needs only a Steam account signed in on the PC.

## Changing the list

Edit `data/steam/achievements.json`, add or change the rule of the same name in `tools/release/achievement_rules.py`, then run `python -m tools.release.steam_achievements`. `tests/test_achievements.py` fails if the files were not written again, if a rule and the list disagree, if any rule cannot be reached by playing, or if any wording names a guest. Once the game is released, never rename or remove a Steam name: players' earned achievements hang on it.

Sources: [Steamworks achievements guide](https://partner.steamgames.com/doc/features/achievements/ach_guide), [Epic: Online Subsystem achievements interface](https://dev.epicgames.com/documentation/unreal-engine/online-subsystem-achievements-interface-in-unreal-engine), [Epic forum: Steam achievements in UE5 with Blueprints](https://forums.unrealengine.com/t/full-tutorial-to-add-simple-and-progressive-steam-achievements-in-ue5-with-blueprints-without-any-paid-plugins/1191863).
