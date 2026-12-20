# The credits file process

PLAN.md M8: "Every asset's license is listed (MetaHuman, Megascans/Fab, Meshy, ElevenLabs, Suno, fonts)." This is how that stays true without anyone remembering to do it.

## One list, two generated files

`docs/CREDITS.md` is the only place a human or an agent writes about assets, software and typefaces. Sounds have their own list, `tools/unreal/audio_manifest.json`, which the importer also reads, and the credits tool reads it directly. Two files are made from these and never edited by hand:

| File | What it is | Who reads it |
|---|---|---|
| `docs/release/credits_screen.txt` | The words for the in-game credits screen | players |
| `docs/release/THIRD_PARTY_NOTICES.txt` | Every asset, author, licence and source. Ships beside `Nocturne.exe` | players, stores, authors |

```
python -m tools.release.credits            make both files
python -m tools.release.credits --check    change nothing; fail if a file is stale or a row is incomplete
```

A test (`tests/test_release.py`) runs on every pull request. It fails when:

- a row in CREDITS.md has a licence the tool does not know,
- a CC BY asset has no author or no full link to its page,
- an entry is unfinished ("TBD"),
- CREDITS.md changed and the two files were not regenerated.

So a pull request that adds an asset cannot merge with the credits out of date.

The screen in the game (`WBP_Credits`, opened from the title) is built from `credits_screen.txt` line for line by `tools/unreal/ui/layout.py`; run it after the credits tool. `tests/test_ui_data.py` fails if the screen's data and the file differ.

## Sounds

Each sound slot in the manifest names the pages the importer may fetch from, with author and licence. The importer records the page it really used in `audio_src/provenance.json` on the PC. Commit a copy of that file as `docs/release/sound_provenance.json` and the credits name exactly the sounds in the game. Until then, and for any slot whose entry is missing or names a page the slot does not list (a file placed by hand in `originals/`), every candidate page is credited: one name too many costs nothing, one left out breaks a licence. Every sourced sound is marked "edited", because all are cut, levelled or filtered. The studio's own music and stingers are credited with the CC0 sample library they are played on.

## When you add an asset (any agent)

1. Add a row to `docs/CREDITS.md` in the same commit that places the asset: its exact title on Fab, the author's name as shown there, the licence as shown there, what it is used for, the full link.
2. If you changed it (recoloured, tinted, cut down), say so in "Used for". The tool then marks it "modified", which CC BY requires.
3. Run `python -m tools.release.credits` and commit the two files.
4. An asset that is installed but not placed goes under "Installed, not placed yet". It is not credited until it moves up.

## What each licence asks for

| Licence | On the credits screen | Notes |
|---|---|---|
| CC BY 4.0, CC BY 3.0 | Title, author, the licence's name and link, the asset's link, and "modified" or "edited" if changed | Twelve assets and up to eleven sound pages today. This is the one that can go wrong: leaving an author out is a licence breach |
| CC0 1.0 | Not required. Authors are thanked together in one line | Sounds from Freesound, and the sample library behind the score |
| SIL Open Font License 1.1, Apache-2.0 (fonts) | Not required. The faces are named as thanks | The licence text of each font ships with the game (`art/fonts/`) |
| Fab Standard (free) | Not required. Authors are thanked together in one line | Check each listing was still under this licence when the build is cut |
| Unreal Engine EULA | The Unreal Engine trademark and copyright notice | Already in CREDITS.md. The year in the notice must be the release year |
| MetaHuman | Credit line; ships from M4 | Flip "Ships" to yes when Lucia is in the build |

## Still to enter before release

These have no row yet because nothing uses them yet. Each needs one when it arrives, and the tool needs the licence's rules added to `LICENCES` in `tools/release/credits.py`.

| Thing | When | What to record |
|---|---|---|
| The suspects' voices | M4 | Which service or on-device model, its licence for commercial use, and whether it asks for credit |
| The on-device AI model, if one ships | M4 or later | Its licence and any notice it requires |
| Python and its packages inside the helper | when the helper is bundled | One row per package with its licence |
| The player's AI service | now | No credit owed. The store page and the key screen name the services; their names are trademarks and are used only to say what the key is for |

## The release check (M8)

Before a build is called a release candidate:

1. `python -m tools.release.credits --check` passes.
2. Open every link in `THIRD_PARTY_NOTICES.txt` and confirm the listing still shows the licence recorded. Fab listings can change licence or be removed. Record the date at the top of CREDITS.md.
3. `python -m tools.release.credits` prints a "BEFORE RELEASE" line for each asset that is installed but not placed and would owe credit if it were in the build (two today, both CC BY). Delete each from the project, or confirm it is not cooked into the build, or move it up and credit it.
4. Compare the list with what is really in the build: every folder under the project's `Content` that came from Fab has a row, and every row is still used. This comparison is the one step that needs the Unreal project, so the editor thread does it.
5. The licence texts of the four fonts (`art/fonts/*.txt`) are in the packaged folder under `Licenses\Fonts`, and `THIRD_PARTY_NOTICES.txt` is beside `Nocturne.exe`. `tools/release/bundle_helper.py` copies both on every nightly build and stops the build if a typeface has no licence text (dry run only so far: not yet seen in a real packaged folder).
6. `docs/release/sound_provenance.json` is the copy of the PC's `audio_src/provenance.json` from the import that made the build's sounds.
7. `THIRD_PARTY_NOTICES.txt` is in the packaged folder next to `Nocturne.exe`, and the credits screen shows `credits_screen.txt` word for word.
