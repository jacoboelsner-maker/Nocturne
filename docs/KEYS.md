# Changing the keys (D60)

The Settings screen's Controls tab lists the game's keys. Each row has a **Change** button: press it, then press
the new key. The helper says whether the key may be used. If it can, the game's input moves to it at once and keeps
it. This answers PLAN.md M7 ("key remapping") and SETTINGS_MENU.md C-1 and C-4. The PC's branch hid these rows on
2026-12-21 because nothing moved the keys; they show again.

## 1. What the player can change

| Action | Ships on | Input action (all in `IMC_Nocturne`) | Mapping name |
|---|---|---|---|
| Walk forward, back, left, right | W, S, A, D | `IA_InspectionMove` (the examine system's own walking action, with its modifiers copied) | `Nocturne_forward` and so on |
| Look closer, talk | E | `IA_Interact` (TryInteract, and the examine system's interaction) | `Nocturne_interact` |
| Notebook | Tab | `IA_Notebook` (new; was the `Key|Tab` event) | `Nocturne_notebook` |
| Pause | P | `IA_Pause` (new; was `Key|P`) | `Nocturne_pause` |
| Hold to speak | Space Bar | `IA_Talk` (new; was `Key|SpaceBar` on BP_Suspect) | `Nocturne_talk` |

These cannot be changed, on purpose:
- **Escape** always leaves a conversation, closes a clue that is held up, and opens the pause menu. The screens and the examine view expect it. The tab's note says so.
- **Enter, Backspace and the two main mouse buttons** belong to the question box and the menus, and **F2** opens the AI key screen from anywhere. The helper refuses them.
- **The gamepad** buttons stay fixed (D9). The Change button ignores gamepad buttons. Mouse look, mouse speed, stick speed and invert look are rows of their own above the list.
- **Modifier chords** such as Shift+E are not offered (C-3: no action is two keys at once).

## 2. How it works

- **The helper decides** (`tools/suspect_brain/settings.py`, `bind`). A key another action has, a reserved key, or no key at all is refused. The answer is an error and a note that says why, and the game's input is left alone. A key that is taken comes back as `set key_<action> <name>` (the row shows it), `opt key_<action> <name>` (the walking view's labels, the "Hold ... and speak" line) and **`map <mapping> <action>`**.
- **The screen holds the key itself.** The Change button is the engine's `InputKeySelector`, which hands over the key that was pressed. `WBP_Settings.CaughtKey` keeps it in `PendingKey` and sends only its shown name to the helper (`Key Get Display Name`, long form: "Space Bar"). A Blueprint cannot make a key from a name, so the name never has to come back. Only a `map` line passes `PendingKey` to `BP_Detective.MapKey`.
- **Enhanced Input keeps the keys.** `MapKey` calls `EnhancedInputUserSettings.MapPlayerKey` on that mapping name, then `ApplySettings` and `SaveSettings`. The engine saves the keys in its own save slot and loads them when the game starts. `IMC_Nocturne` is registered with the user settings in `BP_NocturnePlayerController`'s BeginPlay.
- **The two records stay alike.** Reset this tab on Controls sends `unmap` for every mapping, and `UnmapKey` calls `ResetAllPlayerKeysInRow`. At the start, `/bp/settings/apply` sends `unmap` for every action the helper holds at its default key. So a lost `settings.json` cannot leave the game on keys the screen no longer shows. The one case not covered: if the engine's own save is lost while `settings.json` keeps a changed key, the screen shows the changed key and the game uses the default one until the player sets the key again.
- **The race.** The screen holds one caught key. A `map` line is followed only if `PendingAction` is still the action it names, so a key caught for another row since then is never given to the wrong mapping. An empty key (the button set back to "Change") is never sent.
- **Two spellings, one key.** Older saves hold Unreal's inner names ("SpaceBar", "LeftMouseButton"). The screen sends the shown names ("Space Bar"). `settings.fold` (spaces out, case folded) makes them one key, so a clash or a reserved key is caught either way. Letters of other keyboards ("Ä", "Ø") are keys too.
- **The talk key is named twice.** A change to "Hold to speak" also refreshes the Speaking tab's note ("Hold Right Shift and speak").
- **The waiting note.** While the Change button waits for a key, the tab's note reads "Press the new key for “Notebook”. Escape keeps the one it has." When the wait ends, the note goes back to the rule. If the key was refused, the reason stays up until the next Change, whichever order the engine reports "caught" and "stopped" in.

## 3. On the PC (NOT yet run)

With only the Nocturne editor open (the MCP `initialize` reply names `projectName: "Nocturne"`), from the repo root:

1. `python tools\unreal\ui\layout.py` (writes `screens.json` and `wbp_settings.dsl`; no change if they are committed as is).
2. **Restart the editor once after step 3's first line**, if `setup_keys.py` reports "turned on in ...DefaultInput.ini". User settings are read when a player is made, and the editor session is set too, but a restart is the sure way.
3. `.\tools\unreal\keys\apply_keys.ps1`. It runs, and reports each step:
   1. `setup_keys.py`: turns user settings on (`[/Script/EnhancedInput.EnhancedInputDeveloperSettings] bEnableUserSettings=True` in `Config\DefaultInput.ini`), makes `IA_Notebook`, `IA_Pause`, `IA_Talk` and `IMC_Nocturne`, and takes W, A, S, D, E, Tab, P and Space Bar off the walking and interact actions in every other context (`/Game/Input`, `/Game/InspectionSystemPro`). **Read the report.** `copied` must say `from <the examine system's context>` for all four walking keys. "NOT FOUND" means the template's modifiers were used, so walk in each direction and check it. `also_on_these_keys` lists other actions on those keys. They are left alone, so check none of them fights a moved key.
   2. `add_key_pickers.py`: adds `KeyPick_<action>` to each row of the Keys list, binds its two events and compiles. `no_row` means `WBP_Settings` is older than the Keys list. In that case rebuild it with `build_ui.py` (`ONLY = ['WBP_Settings']`, `REPLACE = True`), then run this script with `-GraphsOnly`.
   3. Three variables on `WBP_Settings`: `KeyRequest`, `PendingKey` (Key), `PendingAction`.
   4. Graphs: `bp_playercontroller.dsl`, `keys/bp_detective_keys.dsl`, `keys/bp_suspect_keys.dsl` and `wbp_settings.dsl`. The two `keys/` files hold the same entries as `bp_detective_ui.dsl` (OnSavedSettings, MapKey, UnmapKey, IA_Notebook, IA_Pause) and `bp_suspect_ear.dsl` (IA_Talk), so this step does not write those whole files again over the first night's entries. A test keeps the copies alike. Both end with tombstones (`(event `Key|Tab` :!delete)` and so on) that delete the old `Key|Tab` and `Key|P` events on BP_Detective and `Key|SpaceBar` on BP_Suspect.
   A later full rebuild (`apply_graphs.ps1`) writes the same entries and tombstones from the `ui/graphs` files. It needs `setup_keys.py` to have run first, because the graphs listen to `IA_Notebook`, `IA_Pause` and `IA_Talk`.
4. If a write is refused on a name, look it up with `FindNodeReferences`. These names had not been used in this project before: `EnhancedInputLocalPlayerSubsystem.GetUserSettings`, `EnhancedInputUserSettings.RegisterInputMappingContext`, `.MapPlayerKey`, `.ResetAllPlayerKeysInRow`, `.ApplySettings`, `.SaveSettings`, `EnhancedInputSubsystemInterface.RequestRebuildControlMappings`, `MapPlayerKeyArgs` and its pins `MappingName`, `Slot`, `NewKey`, `EPlayerMappableKeySlot`, `InputChord`, `KismetInputLibrary.Key_GetDisplayName`, `InputKeySelector.SetSelectedKey`, `.GetIsSelectingKey`, and the two events `self.KeyPick_<a>.OnKeySelected` and `.OnIsSelectingKeyChanged`.

## 4. Proof on the PC

- `tools\build\editor_tests.ps1 -Only keys` (`tests/m8_keys.py`). It checks that user settings are on and `IMC_Nocturne` is registered, that every action has its named mapping, and that every row shows its Change button. It then gives the notebook F7 and checks that Enhanced Input reports F7, and not Tab, on `IA_Notebook`. It tries W for the notebook and checks the refusal and its note. It checks that `UnmapKey` puts Tab back. At the end it gives the notebook back the key it was found on. Then run `-Only settings,play` to see that nothing else moved.
- By hand in Play mode, three minutes: Settings > Controls. Change "Walk forward" to Up and walk with Up (W does nothing now). Change "Look closer, talk" to F, then pick up the programme with F and put it down with Escape. Change "Notebook" to N and open it with N. Reset this tab and check W, E and Tab work again. Close and reopen the game: a changed key is still changed.
- In the packaged game, the same hand check. The keys are kept in the engine's save (`Saved\SaveGames` under the game's folder in `%LOCALAPPDATA%`), not in `settings.json`.

## 5. What is not proven

- Nothing here has run in Unreal. The Python side is tested (`tests/test_settings.py`, `tests/test_keys.py`). The Enhanced Input names come from Epic's 5.x API reference and may be spelt differently in 5.9.
- That the examine system works the same with E moved into `IMC_Nocturne`. Its own context loses E on `IA_InspectionInteract`. Its interaction already listens to our `IA_Interact` (`setup_inspection.py`), so it should, but only the hand check above proves it.
- `setup_keys.py` edits the examine system's own context asset. If that pack is updated from Fab, run `setup_keys.py` again. A second run copies the walking modifiers from `IMC_Nocturne` itself, so it gives the same result. `tools/unreal/setup_input.py` no longer puts E on `IA_Interact` in `IMC_Default`, so rerunning it does not undo this.
