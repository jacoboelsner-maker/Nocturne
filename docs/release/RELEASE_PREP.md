# M8 release prep: where it stands

A working draft, written ahead of M8 so that release is not a surprise. PLAN.md's M8 "done means" lines are the checklist. Nothing has been published and nothing here publishes anything: Jacob publishes.

| M8 line | State | Where |
|---|---|---|
| A clean Windows machine installs and runs the packaged build start to finish | Packaging and a start-up check are scripted, not yet run on the PC. "Start to finish" is blocked: see the first gap below | `docs/BUILD.md` |
| AI cost per play-through measured and within Jacob's cap | Estimated only. Needs a real key (TASKS M4-P6) | `docs/AI_KEY_SETUP.md` section 6 |
| Every asset's licence is listed | Process built and enforced by a test; seven CC BY credits generated | `docs/release/CREDITS_PROCESS.md` |
| Store materials are drafts; nothing is published | Draft written, kept out of this repository on purpose (below) | Jacob's private project files |
| Settings menu | Requirements drafted, nothing built | `docs/release/SETTINGS_MENU.md` |
| Steam achievements (D37) | List, rules, the helper's route and upload files written and tested; nothing in Unreal; needs Jacob's Steamworks account | `docs/release/ACHIEVEMENTS.md` |
| A way for players to report a problem | `Report a problem.cmd` built and tested off Windows; reports go to a pinned Steam discussion and one mail address (D38) | `docs/release/BUG_REPORTS.md` |
| Accessibility | Audit of contrast, colour blindness, larger text and subtitles, held by tests; fixes owed are task R-4 | `docs/release/ACCESSIBILITY.md` |
| Store art, trailer, a stranger's play-test | Briefs and scripts written | Jacob's private project files (`release/`) |

## The store-page draft is not in this repository

This repository is public on GitHub. A store page is marketing that should not be readable before Jacob chooses to publish it, so the draft lives in the project's private files as `release/STORE_PAGE_DRAFT.md`, not here. PLAN.md says "drafts in the repo"; that line assumed a private repository. Keeping the draft out is a departure from PLAN.md, recorded in `docs/DECISIONS.md` (D31) for the director to confirm or reverse once the repository is private.

For the same reason, note for Jacob: **`docs/CASE.md` is public too, and it names the killer.** Anyone who finds the repository can read the solution. Making the repository private in GitHub's settings fixes both. That is Jacob's switch to flip, not the team's.

## Gaps between today and a build a stranger can play

In rough order of how much they block.

1. **The game's Blueprints do not call the conversation helper yet.** How the helper ships is decided and built (D20, `HELPER_BUNDLE.md`): the nightly puts a `Helper` folder with its own Python beside the Shipping game, and `Play Nocturne.cmd` starts both. That is proven with a stand-in game on GitHub's Windows machines. What is left is the Unreal side: read the port from the command line, call the helper, and say one plain sentence when it does not answer. The web-call plugin question from D16 is part of it.
2. **The Claude route's SDK is bundled** (Anthropic's SDK and 15 libraries, pinned, about 35 MB, licences included). It loads inside the bundle; no real call has been made, for want of a key.
3. **Save and continue: the helper's side is built and tested, the game's side is written and not yet run in Unreal** (D35, `SAVE_GAME.md`). One night is kept by itself; the title gains "Continue the night". The PC's queue is section 6 of that file.
4. **Windows will warn about an unknown publisher** when a stranger runs an unsigned `Nocturne.exe` downloaded outside a store. A store's own launcher avoids this. Signing needs a certificate, which costs money and is Jacob's to buy or skip.
5. **The engine's prerequisites installer** is included by the packaging script (`-prereqs`), so a clean PC gets the Visual C++ runtime it needs. It asks for administrator rights once. To verify on a clean Windows account.
6. **Minimum PC is unknown.** One PC has been measured. See `SETTINGS_MENU.md` section 9.
7. **The Unreal project is not under version control.** A release must be rebuildable. Diversion has been on Jacob's list since M1.

## The clean-machine test (M8), as a script for a person

To be run on a second Windows account on Jacob's PC, or any other PC, with the folder from `builds\Windows-Shipping\`:

1. Copy the folder to the desktop. Nothing else is installed.
2. Double-click `Play Nocturne.cmd` (not `Nocturne.exe`: that starts the game without its suspects, D20). Note every Windows prompt that appears.
3. The title card appears within 10 seconds (PLAN.md M7 load time).
4. The key panel appears. Press "Play without a key": the game starts anyway (D13).
5. Paste a key, press Test connection, then Save and begin.
6. Play to an accusation. Note the time and anything that looks wrong.
7. Close the game. Start it again: Continue returns to where you were. Settings are as you left them.
8. Look in `%LOCALAPPDATA%\Nocturne\Saved\Crashes`: it should be empty or absent.
9. Delete the folder. Check Windows Credential Manager for "Nocturne AI key" and say whether it is still there (it will be; the store page or a readme should say how to remove it).

Steps 2, 3 and 8 are what `tools\build\packaged_check.ps1` already does every night.

## Store requirements that shape the game

Checked on 2026-12-20 against Steam's content survey, the only store whose rules were read. No store has been chosen; that is Jacob's decision.

- **AI disclosure.** Steam asks every game to describe its AI use in two kinds. *Pre-generated* (made with AI during development and shipped): for Nocturne that may come to cover voices and music, depending on M4 and M7. *Live-generated* (made by AI while the game runs): the suspects' answers and the accusation verdict. For live-generated content Steam also asks what guardrails stop the AI producing illegal content. Nocturne has a real answer, already built and tested: the suspects speak only inside a written truth sheet, every reply is checked whole by rules before it is spoken, their reactions come from closed lists, and the scripted interrogation suite attacks all of this on every change. The draft store page has the wording.
- **A third-party account.** The player needs a key from an AI service, which means an account elsewhere and, except on Google's free allowance, a payment to that service. Stores expect this to be stated plainly on the page. The draft does.
- **Internet is required to play with an online AI service** (D13), which is the only way to play until an on-device AI ships with the game (`docs/AI_KEY_SETUP.md` section 2). To be stated on the page as things stand at release.
- **Mature content.** A murder by strangling, a body in the study, alcohol and smoking in 1962. No sexual content, no gore. The survey answers follow from CASE.md; the draft lists them.

Source: [Steamworks content survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey).
