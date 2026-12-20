# Voice latency: `kokoro`

Run 2026-12-20 02:56 UTC on x86_64, 4 cores, Linux. No game was running beside it.

The suspects' model is a stand-in speaking the voice bible's example lines at a set pace, so this measures the path after the model only. All times are milliseconds from the detective's line.

Target (PLAN.md, M4): first audible word within 1200 ms.

| Model pace | Turns | First sentence checked (median) | Voice adds (median / 95th) | Audio ready (median / 95th) | Heard, with written pauses (median / 95th) | Ready within target | Turns that stalled | Make time per second of speech |
|---|---|---|---|---|---|---|---|---|
| fast (first word 350 ms, 240 characters/s) | 18 | 486 | 579 / 1252 | 1100 / 1941 | 1100 / 1941 | 10 of 18 | 0 (worst 0 ms) | 0.25 s |
| ordinary (first word 800 ms, 160 characters/s) | 18 | 1002 | 558 / 1201 | 1619 / 2235 | 1619 / 2235 | 0 of 18 | 0 (worst 0 ms) | 0.24 s |
| slow (first word 2300 ms, 120 characters/s) | 18 | 2569 | 494 / 1059 | 3121 / 3949 | 3121 / 3949 | 0 of 18 | 1 (worst 178 ms) | 0.24 s |

## What the two head starts buy

Ordinary pace, same lines. The early start was used on 13 of 18 turns.

| | Audio ready (median / 95th) | Voice adds (median / 95th) | Ready within target |
|---|---|---|---|
| As below, and comma-less openings also cut before a joining word (switched off: unheard) | 1542 / 2311 | 507 / 1023 | 0 of 18 |
| The default: opening cut at its first comma, and made while the model is still writing | 1619 / 2235 | 558 / 1201 | 0 of 18 |
| Opening cut at its first breath, made only once the sentence is checked | 1677 / 2257 | 537 / 1022 | 1 of 18 |
| Opening sentence whole, made once checked | 1929 / 2747 | 973 / 1444 | 0 of 18 |

## Time to make one clip, by length

| Words in the clip | Clips | Make time (median ms) | Slowest (ms) |
|---|---|---|---|
| 1 to 4 | 8 | 349 | 514 |
| 5 to 9 | 10 | 655 | 952 |
| 10 to 16 | 10 | 1096 | 1243 |
| 17 to more | 3 | 1760 | 1771 |

## Every turn (ordinary pace)

| Suspect | Question | Register | Written pause | Words in first clip | Sentence | Audio | Heard | Stall |
|---|---|---|---|---|---|---|---|---|
| lucia | Tell me about the game. | calm | 0 | 9 | 1102 | 2059 | 2059 | 0 |
| lucia | Where were you when the lights went out? | evasive | 350 | 7 | 1105 | 1551 | 1551 | 0 |
| lucia | Did you see Arturo after dinner? | evasive | 350 | 3 | 904 | 1692 | 1692 | 0 |
| lucia | That was a rehearsed answer, Signora. | calm | 0 | 12 | 1156 | 2510 | 2510 | 0 |
| lucia | Did you love him? | calm | 0 | 7 | 953 | 1967 | 1967 | 0 |
| lucia | Can I borrow your mobile phone? | calm | 0 | 11 | 1306 | 2235 | 2235 | 0 |
| nico | What do you make of the Signora? | calm | 0 | 6 | 1002 | 1619 | 1619 | 0 |
| nico | Tell me about Nocturne. | calm | 0 | 6 | 952 | 1510 | 1510 | 0 |
| nico | How long were you in the garden? | evasive | 0 | 3 | 952 | 1222 | 1222 | 0 |
| nico | Two cigarettes or three, Nico? | calm | 0 | 2 | 852 | 1299 | 1299 | 0 |
| nico | Why only water? | calm | 0 | 4 | 952 | 1383 | 1383 | 0 |
| nico | Did you look it up on the internet? | calm | 0 | 3 | 1256 | 1776 | 1776 | 0 |
| enzo | What was Arturo to you? | calm | 0 | 7 | 1003 | 2204 | 2204 | 0 |
| enzo | Where were you during the blackout? | evasive | 900 | 4 | 1155 | 1485 | 1485 | 0 |
| enzo | Give me the key to the study. | calm | 0 | 2 | 1257 | 1329 | 1329 | 0 |
| enzo | You're very calm for a man whose friend is dead. | calm | 0 | 4 | 1002 | 1665 | 1665 | 0 |
| enzo | You're a widower. | calm | 0 | 5 | 952 | 1708 | 1708 | 0 |
| enzo | What did you think of the Moon landing? | calm | 0 | 2 | 955 | 1315 | 1315 | 0 |
