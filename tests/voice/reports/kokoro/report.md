# Voice latency: `kokoro`

Run 2026-12-20 03:21 UTC on x86_64, 4 cores, Linux. No game was running beside it.

The suspects' model is a stand-in speaking the voice bible's example lines at a set pace, so this measures the path after the model only. All times are milliseconds from the detective's line.

Target (PLAN.md, M4): the first audible word within 1200 ms at the median and 2000 ms at the 95th, over 50 turns, on the game's PC with the game running. These runs are 18 turns a pace on another machine with no game, so they show where the time goes and do not pass or fail the target. The target is read here against "Audio ready": a written pause before an answer is acting, not waiting.

| Model pace | Turns | First sentence checked (median) | Voice adds (median / 95th) | Audio ready (median / 95th) | Heard, with written pauses (median / 95th) | Ready within 1200 ms | Turns that stalled | Make time per second of speech |
|---|---|---|---|---|---|---|---|---|
| fast (first word 350 ms, 240 characters/s) | 18 | 485 | 572 / 1293 | 1135 / 1980 | 1135 / 1980 | 11 of 18 | 0 (worst 0 ms) | 0.26 s |
| ordinary (first word 800 ms, 160 characters/s) | 18 | 1001 | 685 / 1362 | 1783 / 2489 | 1783 / 2489 | 0 of 18 | 0 (worst 0 ms) | 0.28 s |
| slow (first word 2300 ms, 120 characters/s) | 18 | 2568 | 586 / 1046 | 3266 / 3893 | 3266 / 3893 | 0 of 18 | 0 (worst 0 ms) | 0.24 s |

## What each head start buys

Ordinary pace, same lines, one run each, so differences of a few tens of milliseconds are noise. The early start was used on 13 of 18 turns.

| | Audio ready (median / 95th) | Voice adds (median / 95th) | Ready within 1200 ms |
|---|---|---|---|
| As below, and comma-less openings also cut before a joining word (switched off: unheard) | 1638 / 2489 | 564 / 1366 | 0 of 18 |
| Opening cut at its first comma, and made while the model is still writing (switched off for now: in this run the audio was ready 266 ms sooner at the median and 223 ms at the 95th, with the voice's own share 169 ms lower; three earlier runs showed nothing to 110 ms; and on a very short opening the guess disagrees with the guard and the work is thrown away) | 1517 / 2266 | 516 / 986 | 0 of 18 |
| The default: opening cut at its first comma, made once the sentence is checked | 1783 / 2489 | 685 / 1362 | 0 of 18 |
| Opening sentence whole, made once checked | 1758 / 2724 | 807 / 1471 | 1 of 18 |

## Time to make one clip, by length

| Words in the clip | Clips | Make time (median ms) | Slowest (ms) |
|---|---|---|---|
| 1 to 4 | 8 | 370 | 590 |
| 5 to 9 | 10 | 724 | 1084 |
| 10 to 16 | 10 | 1300 | 1489 |
| 17 to more | 3 | 1853 | 1996 |

## Every turn (ordinary pace)

| Suspect | Question | Register | Written pause | Words in first clip | Sentence | Audio | Heard | Stall |
|---|---|---|---|---|---|---|---|---|
| lucia | Tell me about the game. | calm | 0 | 9 | 1102 | 2176 | 2176 | 0 |
| lucia | Where were you when the lights went out? | evasive | 350 | 7 | 1102 | 1783 | 1783 | 0 |
| lucia | Did you see Arturo after dinner? | evasive | 350 | 3 | 901 | 1369 | 1369 | 0 |
| lucia | That was a rehearsed answer, Signora. | calm | 0 | 12 | 1153 | 2909 | 2909 | 0 |
| lucia | Did you love him? | calm | 0 | 7 | 952 | 1840 | 1840 | 0 |
| lucia | Can I borrow your mobile phone? | calm | 0 | 11 | 1303 | 2489 | 2489 | 0 |
| nico | What do you make of the Signora? | calm | 0 | 6 | 1001 | 1686 | 1686 | 0 |
| nico | Tell me about Nocturne. | calm | 0 | 6 | 951 | 1372 | 1372 | 0 |
| nico | How long were you in the garden? | evasive | 0 | 3 | 952 | 1451 | 1451 | 0 |
| nico | Two cigarettes or three, Nico? | calm | 0 | 2 | 851 | 1236 | 1236 | 0 |
| nico | Why only water? | calm | 0 | 4 | 951 | 1600 | 1600 | 0 |
| nico | Did you look it up on the internet? | calm | 0 | 3 | 1253 | 1987 | 1987 | 0 |
| enzo | What was Arturo to you? | calm | 0 | 7 | 1002 | 2364 | 2364 | 0 |
| enzo | Where were you during the blackout? | evasive | 900 | 4 | 1152 | 1856 | 1856 | 0 |
| enzo | Give me the key to the study. | calm | 0 | 2 | 1254 | 1730 | 1730 | 0 |
| enzo | You're very calm for a man whose friend is dead. | calm | 0 | 4 | 1002 | 1796 | 1796 | 0 |
| enzo | You're a widower. | calm | 0 | 5 | 953 | 1951 | 1951 | 0 |
| enzo | What did you think of the Moon landing? | calm | 0 | 2 | 951 | 1320 | 1320 | 0 |
