# Measuring the stutter on Jacob's PC

Written 2026-12-20 for the PC thread. The first question, **is the walking smooth when the game runs on its own**, has a first answer from the memory figures (section 0); no frame time has been taken yet. Sections 1 to 4 are how it was asked and stay for the next card or the next build. Section 5 is what is still to measure: frame times while a suspect answers, and the smaller models.

Where a path or a behaviour is an expectation and not something seen on the PC, it says "expected".

## 0. What the first run showed (2026-12-20)

Jacob's PC: RTX 5080, 16,303 MiB of video memory, 2560 x 1440 at 164 Hz.

| | Video memory in use |
|---|---|
| Nothing running | 1,365 MiB |
| The game alone, at the title | 2,984 MiB for the game, 4,203 MiB in all as reported; the card 30 percent busy |
| Plus gemma4:12b loaded (9,074 MiB) | 13,420 MiB in all, about 2.9 GB spare |
| While a suspect answers | the card 89 to 94 percent busy for the whole answer, then back to 30 |
| The first hand test: editor (4,795 MiB) and test runs open | 14,837 MiB in use before the game started |

So the heavy stutter of the first hand test is put down to the editor and the tests sharing the card: the game and the model alone fit. That is read from the memory figures, not from a frame time or a shared-memory figure, and how the walking felt with the game alone is not written down here. Two things are left. Frames may dip while a suspect answers, because the model takes nearly the whole card for those seconds; no frame times were taken, since the Shipping game has no readout. And 9 GB for the model leaves too little on a 12 GB card. What was built for both is in `docs/PERF_BUDGET.md` section 7; section 5 below is how to measure it.

## What to send back

One filled table per run (section 3), the two text files from section 2, and one sentence on how the walking felt. Four runs, about 20 minutes in all.

## 1. Before the first run

1. Close the Unreal editor, every other Unreal window, and any test run. Close browsers and video players too: they hold video memory.
2. Unload the AI model so it holds no video memory:

   ```
   ollama ps
   ollama stop gemma4:12b
   ollama ps
   ```

   The last `ollama ps` should list nothing.
3. Write down the PC once (it is not recorded anywhere in the repository):

   ```
   powershell -Command "Get-CimInstance Win32_VideoController | Select Name, DriverVersion; Get-CimInstance Win32_Processor | Select Name; (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB"
   ```

   Also the screen's resolution and refresh rate (Settings, System, Display, Advanced display).
4. Note the video memory in use with nothing running (the idle floor), using the logger in section 2 for ten seconds.

## 2. The video memory logger

This works on any make of card. Save it as `vram_log.ps1` anywhere outside the repository and leave it running in a PowerShell window during each run. It writes one line a second: total dedicated memory in use, total shared memory in use, and the three programs using the most.

```powershell
param([string]$Out = "$env:TEMP\nocturne_vram.csv", [int]$Seconds = 600)
"time,dedicated_gb,shared_gb,top1,top2,top3" | Set-Content -Encoding ASCII $Out
$end = (Get-Date).AddSeconds($Seconds)
while ((Get-Date) -lt $end) {
    $a = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage','\GPU Adapter Memory(*)\Shared Usage' -ErrorAction SilentlyContinue).CounterSamples
    $ded = ($a | Where-Object { $_.Path -like '*dedicated usage' } | Measure-Object CookedValue -Sum).Sum / 1GB
    $shr = ($a | Where-Object { $_.Path -like '*shared usage' } | Measure-Object CookedValue -Sum).Sum / 1GB
    $p = (Get-Counter '\GPU Process Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
        Sort-Object CookedValue -Descending | Select-Object -First 3
    $top = foreach ($s in $p) {
        $procId = 0
        if ($s.InstanceName -match 'pid_(\d+)') { $procId = [int]$Matches[1] }
        $name = (Get-Process -Id $procId -ErrorAction SilentlyContinue).ProcessName
        '{0} {1:N1}' -f $name, ($s.CookedValue / 1GB)
    }
    '{0},{1:N2},{2:N2},{3}' -f (Get-Date -Format 'HH:mm:ss'), $ded, $shr, ($top -join ',') | Add-Content -Encoding ASCII $Out
    Start-Sleep -Seconds 1
}
```

Run it with `powershell -ExecutionPolicy Bypass -File vram_log.ps1 -Out run_A_vram.csv`.

**The line to watch is `shared_gb`.** When dedicated memory is full, Windows moves the overflow into ordinary memory and the "shared" figure climbs. That overflow is the usual cause of heavy stutter on a card that is otherwise fast enough. A shared figure that stays near its idle value means the card had room.

On an NVIDIA card this gives the same total with less typing, if you prefer it:

```
nvidia-smi --query-gpu=timestamp,memory.used,memory.total,utilization.gpu --format=csv -l 1 > run_A_nvidia.csv
```

## 3. The four runs

Use the **Development** build for the numbers (`builds\Windows-Development\`), because the Shipping build has no console. If there is no Development build, make one with `powershell -ExecutionPolicy Bypass -File tools\build\package.ps1 -Configuration Development`. Start it at the resolution Jacob plays at, full screen.

In each run, walk the same route for two minutes: the parlor end to end, out onto the terrace, along the lemon walk, back in, into the study. Then **walk the same route a second time** without restarting.

| Run | What is running | How to start |
|---|---|---|
| A | The game alone. No helper, no AI model, no editor | `Nocturne.exe` directly from the Development build |
| B | The game, the helper and the AI model loaded and idle | `Play Nocturne.cmd` (or the helper started by hand as the PC thread does today), then wait until `ollama ps` shows gemma4:12b loaded |
| C | As B, while a suspect is answering | Same as B: ask Lucia three questions in a row and watch the frame rate while she answers. Then walk the route |
| D | As Jacob's hand test: as B, with the editor open as well | Only if A is smooth, to confirm the cause |

In the game, press the console key (the key left of 1) and type, one at a time:

```
stat fps
stat unit
```

`stat unit` shows four times in milliseconds: **Frame** (the whole frame; 16.7 is 60 fps), **Game** (game logic), **Draw** (preparing the frame on the processor) and **GPU** (the graphics card). Whichever of Game, Draw and GPU is closest to Frame is the limit.

For a recording of the whole walk instead of numbers read off the screen, type `csvprofile start` before the first lap and `csvprofile stop` after the second. The file lands in the build's `Nocturne\Saved\Profiling\CSV\` folder (expected). Send that file back.

If run A is over 16.7 ms on the GPU line while standing still, also type `stat gpu` at the slowest spot and take a screenshot: it splits the graphics card's time into Lumen, shadows and the rest, to compare with `docs/PERF_BUDGET.md` section 1.

For run B and C, also send the output of `ollama ps`. Its PROCESSOR column should say `100% GPU`. If it shows a split between CPU and GPU, the model did not fit beside the game.

Fill this in for each run:

| | Run A | Run B | Run C | Run D |
|---|---|---|---|---|
| Frame rate standing still in the parlor | | | | |
| Frame rate walking, first lap (typical and lowest seen) | | | | |
| Frame rate walking, second lap (typical and lowest seen) | | | | |
| Frame / Game / Draw / GPU ms while walking | | | | |
| Dedicated video memory, highest (GB) | | | | |
| Shared video memory, idle and highest (GB) | | | | |
| The game's own video memory (GB) | | | | |
| Ollama's video memory (GB) | | | | |
| `ollama ps` PROCESSOR column | n/a | | | |
| How it felt | | | | |

## 4. How to read the result

| What is seen | What it means | What gets built next |
|---|---|---|
| A smooth, B or C stutters, shared memory climbs | The card is full once the AI model is loaded | A memory budget: a smaller or more tightly packed model chosen by the free memory found at start, and a lower texture memory limit for the game while a local model is loaded |
| A smooth, B and C smooth, D stutters | Only the editor and test runs beside the game were the problem | Nothing in the game. A note for the team not to test the game with the editor open |
| A stutters on the first lap and is smooth on the second | The game is compiling shaders the first time each thing comes into view | A shader cache built ahead and shipped with the game |
| A stutters on both laps, GPU line high | The picture costs too much for this card at this resolution | The quality presets and the room budget in `docs/PERF_BUDGET.md` |
| A stutters on both laps, Game or Draw line high, GPU low | Something on the processor: most likely a call to the helper that makes the game wait, or too many separate objects | Find the waiting call; instance repeated objects |
| C dips only while a suspect answers | The model and the game are competing for the card during an answer | A smaller model, or a frame-rate cap in interviews so the model gets its share |

## 5. Still to measure: frames while a suspect answers, and the smaller models

### 5.1 Put the frame count in the game (once, in the editor)

The Shipping game cannot show `stat unit`, so the game counts its own frames and tells the helper once a second (`tools/suspect_brain/frames.py`). With the Nocturne editor open and nobody else driving it:

```
.\tools\unreal\ui\apply_graphs.ps1
.\tools\unreal\perf\apply_frames.ps1
```

Neither graph has run in the editor yet. The lines least sure of are named at the top of `tools/unreal/perf/bp_detective_frames.dsl`. Then package the game again.

### 5.2 Record a run

Close the editor. In a command window:

```
set NOCTURNE_FRAME_LOG=1
set NOCTURNE_FRAME_LABEL=12b
"Play Nocturne.cmd"
```

Walk the route of section 3 once, then ask each suspect four questions, moving the mouse a little while each one answers. Close the game. Then, from the repository:

```
python -m tools.suspect_brain.frames
```

It prints frames per second, the longest frame and the count of frames over 33 ms, separately for the seconds when a suspect was answering and the rest, and says STEADY or NOT STEADY. The record is `%APPDATA%\Nocturne\frames.csv`; send it back with the printed table. Without `NOCTURNE_FRAME_LOG` nothing is written and the game stops sending after the first second.

Check first what the game is drawing at. The default is "No limit" with V-Sync on, so frames follow the screen and the table should show about 164 frames per second away from an answer on Jacob's screen. Much more than that means the saved settings are not reaching the game (`ApplySetting` in the editor queue).

### 5.3 If it is NOT STEADY, try these in order

Each is one more run of 5.2 with a different label. Change one thing at a time.

| Try | How | What it does |
|---|---|---|
| A 60 limit, if the screen has G-Sync or FreeSync on | Settings, Picture, Frame rate limit: 60 | The game asks for well under half the frames, which leaves the card to the model. Without G-Sync or FreeSync this judders on a 164 Hz screen: skip it |
| The prompt read in smaller pieces | `set NOCTURNE_OLLAMA_BATCH=128` | The model hands the card back to the game more often while it reads a long prompt. Answers start a little later |
| The middle model | `ollama pull gemma4:e4b`, then `set NOCTURNE_OLLAMA_MODEL=gemma4:e4b` | Less work on the card per answer. Whether it plays a suspect well is what 5.4 measures |
| The small model | `ollama pull gemma4:e2b`, then `set NOCTURNE_OLLAMA_MODEL=gemma4:e2b` | Least work per answer |
| Part of the model on the processor | `set NOCTURNE_OLLAMA_GPU_LAYERS=24` (then 16) | The card does less and the processor more. Answers come slower; watch the wait before the first word |

`set NAME=` with nothing after it switches a setting off again.

### 5.4 Which models can play a suspect

With the game and the editor closed:

```
python -m tests.model_ladder
```

For each model that is downloaded it runs the benchmark (interrogations, awkward players, the judge, first-word timings), notes the video memory the model holds, and unloads it. About 400 questions a model. The table lands in `tests\reports\live\ladder-<time>\ladder.md`. The "Graphics memory held" column replaces the two start values in `tools/suspect_brain/providers/ollama.py` (`MODELS`): only gemma4:12b's figure is measured today.

### 5.5 The game's memory in the rooms

The 2,984 MiB above was taken at the title. Run the logger of section 2 through one walk of the whole villa and one interview, with the model unloaded (`ollama stop gemma4:12b`), and send the highest figure for the game alone. It replaces the start value of 4.0 GB in `tools/suspect_brain/vram.py` (`GAME_GB`), which decides which cards get which model.

Send everything to the thread "Make the game run smoothly".
