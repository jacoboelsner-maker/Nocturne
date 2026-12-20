# Nocturne

A small, gorgeous murder mystery for Windows PC, built in Unreal Engine 5.9 by an AI studio (a director plus six subagents) for one owner, Jacob. Jacob reviews at milestone checkpoints only.

## Vision

August 1962, a private island off Capri. Arturo Vale, a perfume tycoon, stages his own murder as a party game every summer. This year someone uses the game to kill him for real. The player is the detective, walking the villa at night and questioning three suspects before the police launch arrives at dawn:

- **Lucia Vale**, his ex-wife, a fading film star.
- **Nico Serra**, his protégé, a perfumer from Naples.
- **Enzo Rinaldi**, his oldest business partner.

The murder is fixed: one killer, one true story, the same every time. The full truth is in `docs/CASE.md` (spoilers).

The bar: "I can't believe one person made this." Small and gorgeous beats big and rough. A few richly detailed rooms, three characters, a few hours of play.

## The core loop (this is the whole game)

1. **Talk.** Question suspects face to face in the player's own words. Each suspect is an AI character with a backstory, a secret and a way of lying, and answers live in their own voice.
2. **Gather.** What suspects say and what the player notices in the villa goes into a simple notebook, automatically. The player never types notes.
3. **Connect.** The player links two clues, or confronts a suspect with a contradiction.
4. **Reveal.** A good connection unlocks the next piece: a new admission, or a newly opened room.
5. **Accuse.** The player names the killer and explains why, and the game judges the reasoning.

**Conversations are the heart of the game.** Most effort goes there: truth sheets the AI improvises within, suspects who stay in character and consistent and can't be tricked into confessing or breaking the fiction, MetaHuman faces with lip sync, natural pauses and reactions when caught, clues that surface naturally, and the shortest possible wait before a suspect starts speaking.

## Scope rule (firm)

Build the loop above and nothing else, and make it super clean.

- No combat, crafting, inventory puzzles, open world, side quests, skill trees, multiplayer or extra game modes.
- Don't add features to make it feel bigger.
- Anything outside the loop goes into `docs/DECISIONS.md` as a **proposal** and waits for Jacob's sign-off at a checkpoint.
- When in doubt, cut it.
- A fresh random murder each playthrough is a possible later idea. Do not build it.

## Quality bar

- Every person is a MetaHuman. Surfaces and nature come from Megascans. AI-generated props (Meshy) are background only unless they pass close-up review.
- Windows PC, 60 fps on Jacob's machine, Lumen, cinematic camera and sound, 1962 Mediterranean glamour at night.
- The look is fixed in `docs/STYLE.md`.

## Team rules (short form; full text in each agent file)

- One milestone at a time. At the end, write `checkpoints/M<n>.md` (built, 4 to 8 screenshots, how to play, test results, known problems, needs, one question) and wait for Jacob's go-ahead.
- Tasks live in `docs/TASKS.md` with owner and status. Every work session is logged in `docs/PROGRESS.md` with the date. Big choices go in `docs/DECISIONS.md` and are not reopened unless Jacob asks.
- One branch and commit per task. The reviewer approves before merge. Commit before any large editor change.
- Only one agent drives the Unreal editor at a time.
- Nothing is done until qa-agent's automated tests pass and a screenshot shows it working. Interviews also get scripted break-the-suspect interrogations.
- Three failures on one thing: log it, try another approach or move on.
- Never buy, sign up, publish or install system software. List needs in the checkpoint.
- Before M4: suspect-AI runtime options with costs go in DECISIONS.md for Jacob to choose.

## Folder layout

```
C:\Users\jacob\nocturne\                 <- this repo: design, plans, agents, tooling
  CLAUDE.md                              <- this file
  .mcp.json                              <- unreal-mcp at http://127.0.0.1:8000/mcp
  .claude\agents\                        <- the six subagents
  docs\
    PLAN.md        milestones M1-M8 with "done means" tests
    TASKS.md       tasks per milestone, owner, status
    PROGRESS.md    dated log of every work session
    DECISIONS.md   decisions and pending proposals
    STYLE.md       visual, audio, writing and UI style sheet
    CASE.md        SPOILERS: the true story and the suspects' truth sheets
    PITCH.md       one-page pitch
    looks\         the two candidate looks (M1)
  checkpoints\     M1.md ... M8.md, screenshots in checkpoints\M<n>\
  data\story\      every written word in the game, as JSON and DataTable CSVs (docs\STORY_TEXT.md is the readable copy)
  tools\           Python and command-line scripts (builds, bulk jobs, tests)  [from M2]
  tests\           automated tests and scripted interrogations               [from M2]
  reports\, builds\   nightly reports and packaged builds, on the PC only (not in Git)

C:\Users\jacob\Documents\Unreal Projects\Nocturne\   <- the Unreal project (Nocturne.uproject, UE 5.9)
```

Build and test: `tools\nightly.cmd` on the PC runs every test, packages Windows and writes `reports\nightly\latest.md`. GitHub runs the Python tests on every pull request. Guide: `docs/BUILD.md`.

Unreal content convention (from M2): `/Game/Nocturne/{Maps,Characters,Environment,Props,Materials,Audio,UI,Blueprints,Data}`. Large binaries go to Diversion, code and text to Git/GitHub.

## Editor connection

The editor exposes `list_toolsets`, `describe_toolsets`, `describe_tools` and `call_tool`. Before any editor work, confirm the MCP `initialize` reply names `projectName: "Nocturne"`. If port 8000 is held by another editor (for example a Project Browser window with no project), the Nocturne editor's server cannot start: close the other editor, then run `ModelContextProtocol.StartServer` in the Nocturne editor console.
