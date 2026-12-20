# Recogniser bench

24 questions, 2 processor threads, clean sound.

| Model | Loads in | Words out: median | 95th | slowest | Time per second of sound | Words wrong | before the name rules |
|---|---|---|---|---|---|---|---|
| whisper-tiny.en | 0.5 s | 233 ms | 304 ms | 428 ms | 0.08 s | 3.8% | 10.4% |
| whisper-base.en | 0.8 s | 352 ms | 486 ms | 527 ms | 0.13 s | 2.7% | 8.2% |
| whisper-small.en | 2.8 s | 1334 ms | 1713 ms | 2252 ms | 0.47 s | 2.2% | 7.7% |

## whisper-tiny.en: 5 of 24 questions with a wrong word

- said "Tell me about Arturo Vale." heard "Tell me about Archroveil."
- said "Did you see Enzo Rinaldi on the terrace tonight?" heard "Did you see Enzo Ronaldo on the Terrorist tonight?" used "Did you see Enzo Rinaldi on the Terrorist tonight?"
- said "Lucia, where did you get those earrings?" heard "Usha, where did you get those earrings?"
- said "What did Arturo say to you at dinner?" heard "What did Arturo say to you a dinner?"
- said "Who gains if Casa Vale changes hands?" heard "who gains if Kosovo changes hands."

## whisper-base.en: 4 of 24 questions with a wrong word

- said "Did you see Enzo Rinaldi on the terrace tonight?" heard "Did you see Enzo Renaldi on the Terrorist tonight?" used "Did you see Enzo Rinaldi on the Terrorist tonight?"
- said "Lucia, where did you get those earrings?" heard "Usha, where did you get those earrings?"
- said "Whose lighter is this?" heard "Who's lighter is this?"
- said "Who gains if Casa Vale changes hands?" heard "who gains if Kosovo changes hands."

## whisper-small.en: 3 of 24 questions with a wrong word

- said "Lucia, where did you get those earrings?" heard "Usha, where did you get those earrings?"
- said "How long have you known Signor Rinaldi?" heard "How long have you known Señorinaldi?"
- said "Whose lighter is this?" heard "Who's lighter is this?"
