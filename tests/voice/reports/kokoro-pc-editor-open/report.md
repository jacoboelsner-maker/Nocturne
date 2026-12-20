# Voice latency: `kokoro`

Run 2026-12-20 16:04 UTC on AMD64 Family 25 Model 97 Stepping 2, AuthenticAMD, 16 cores, Windows. No game was running beside it.

The suspects' model is a stand-in speaking the voice bible's example lines at a set pace, so this measures the path after the model only. All times are milliseconds from the detective's line.

Target (PLAN.md, M4): the first audible word within 1200 ms at the median and 2000 ms at the 95th, over 50 turns, on the game's PC with the game running. These runs are 18 turns a pace on another machine with no game, so they show where the time goes and do not pass or fail the target. The target is read here against "Audio ready": a written pause before an answer is acting, not waiting.

| Model pace | Turns | First sentence checked (median) | Voice adds (median / 95th) | Audio ready (median / 95th) | Heard, with written pauses (median / 95th) | Ready within 1200 ms | Turns that stalled | Make time per second of speech |
|---|---|---|---|---|---|---|---|---|
| fast (first word 350 ms, 240 characters/s) | 18 | 487 | 588 / 1152 | 1153 / 1740 | 1153 / 1740 | 12 of 18 | 0 (worst 0 ms) | 0.21 s |
| ordinary (first word 800 ms, 160 characters/s) | 18 | 1002 | 577 / 951 | 1691 / 2255 | 1691 / 2255 | 0 of 18 | 0 (worst 0 ms) | 0.21 s |
| slow (first word 2300 ms, 120 characters/s) | 18 | 2569 | 581 / 984 | 3257 / 3901 | 3257 / 3901 | 0 of 18 | 0 (worst 0 ms) | 0.21 s |

## What each head start buys

Ordinary pace, same lines, one run each, so differences of a few tens of milliseconds are noise. The early start was used on 13 of 18 turns.

| | Audio ready (median / 95th) | Voice adds (median / 95th) | Ready within 1200 ms |
|---|---|---|---|
| As below, and comma-less openings also cut before a joining word (switched off: unheard) | 1646 / 2252 | 584 / 960 | 0 of 18 |
| Opening cut at its first comma, and made while the model is still writing (switched off for now: in this run the audio was ready 266 ms sooner at the median and 223 ms at the 95th, with the voice's own share 169 ms lower; three earlier runs showed nothing to 110 ms; and on a very short opening the guess disagrees with the guard and the work is thrown away) | 1547 / 2255 | 575 / 953 | 0 of 18 |
| The default: opening cut at its first comma, made once the sentence is checked | 1691 / 2255 | 577 / 951 | 0 of 18 |
| Opening sentence whole, made once checked | 1848 / 2757 | 775 / 1452 | 0 of 18 |

## Time to make one clip, by length

| Words in the clip | Clips | Make time (median ms) | Slowest (ms) |
|---|---|---|---|
| 1 to 4 | 8 | 319 | 479 |
| 5 to 9 | 10 | 660 | 951 |
| 10 to 16 | 10 | 948 | 1037 |
| 17 to more | 3 | 1545 | 1566 |

## Every turn (ordinary pace)

| Suspect | Question | Register | Written pause | Words in first clip | Sentence | Audio | Heard | Stall |
|---|---|---|---|---|---|---|---|---|
| lucia | Tell me about the game. | calm | 0 | 9 | 1103 | 2051 | 2051 | 0 |
| lucia | Where were you when the lights went out? | evasive | 350 | 7 | 1103 | 1697 | 1697 | 0 |
| lucia | Did you see Arturo after dinner? | evasive | 350 | 3 | 902 | 1435 | 1435 | 0 |
| lucia | That was a rehearsed answer, Signora. | calm | 0 | 12 | 1153 | 2298 | 2298 | 0 |
| lucia | Did you love him? | calm | 0 | 7 | 953 | 1691 | 1691 | 0 |
| lucia | Can I borrow your mobile phone? | calm | 0 | 11 | 1304 | 2255 | 2255 | 0 |
| nico | What do you make of the Signora? | calm | 0 | 6 | 1002 | 1579 | 1579 | 0 |
| nico | Tell me about Nocturne. | calm | 0 | 6 | 952 | 1432 | 1432 | 0 |
| nico | How long were you in the garden? | evasive | 0 | 3 | 952 | 1347 | 1347 | 0 |
| nico | Two cigarettes or three, Nico? | calm | 0 | 2 | 851 | 1230 | 1230 | 0 |
| nico | Why only water? | calm | 0 | 4 | 952 | 1486 | 1486 | 0 |
| nico | Did you look it up on the internet? | calm | 0 | 3 | 1254 | 1821 | 1821 | 0 |
| enzo | What was Arturo to you? | calm | 0 | 7 | 1002 | 1898 | 1898 | 0 |
| enzo | Where were you during the blackout? | evasive | 900 | 4 | 1153 | 1778 | 1778 | 0 |
| enzo | Give me the key to the study. | calm | 0 | 2 | 1254 | 1762 | 1762 | 0 |
| enzo | You're very calm for a man whose friend is dead. | calm | 0 | 4 | 1002 | 1638 | 1638 | 0 |
| enzo | You're a widower. | calm | 0 | 5 | 952 | 1848 | 1848 | 0 |
| enzo | What did you think of the Moon landing? | calm | 0 | 2 | 952 | 1387 | 1387 | 0 |
