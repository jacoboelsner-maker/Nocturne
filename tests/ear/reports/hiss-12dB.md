# Recogniser bench

24 questions, 2 processor threads, hiss 12 dB under the voice.

| Model | Loads in | Words out: median | 95th | slowest | Time per second of sound | Words wrong | before the name rules |
|---|---|---|---|---|---|---|---|
| whisper-tiny.en | 0.6 s | 219 ms | 288 ms | 300 ms | 0.07 s | 13.1% | 15.8% |
| whisper-base.en | 0.7 s | 323 ms | 433 ms | 489 ms | 0.11 s | 9.3% | 11.5% |
| whisper-small.en | 2.6 s | 1036 ms | 1270 ms | 1412 ms | 0.37 s | 2.2% | 8.7% |

## whisper-tiny.en: 12 of 24 questions with a wrong word

- said "Tell me about Arturo Vale." heard "Tell me about Archiro V." used "Tell me about Arturo V."
- said "Lucia, where did you get those earrings?" heard ""U shall where did you get those earrings?"" used "U shall where did you get those earrings?"
- said "Who was in the study when the lights went out?" heard "Who was in the study when the lights were not?"
- said "You left the parlor before the lights were cut. Why?" heard "You left the parlor before the light for cut. Why?"
- said "How long have you known Signor Rinaldi?" heard "How long have you known, to nor renowned?"
- said "What did Arturo say to you at dinner?" heard "What did Archro say to you again?"
- said "Why did Arturo stage his own murder every year?" heard "Why did our choice stay to own murder every year?"
- said "Who gains if Casa Vale changes hands?" heard "who gains if possible changes hands."
- said "Tell me again, slowly, what you heard from the terrace." heard "Tell me again slowly what you heard from the test."
- said "Is that your cigarette on the garden steps?" heard "Is that your cigarette on the garden you stand?"
- said "What was in the letter on his desk?" heard "What was in the letter on his death?"
- said "And then?" heard "and by"

## whisper-base.en: 10 of 24 questions with a wrong word

- said "Tell me about Arturo Vale." heard "Tell me about Archrove."
- said "Lucia, where did you get those earrings?" heard "Usha where did you get those earrings?"
- said "Who was in the study when the lights went out?" heard "who was in the study when the lights were out."
- said "Nico, what is Cuoio Nero?" heard "Nico what is Qui O'Miro?"
- said "How long have you known Signor Rinaldi?" heard "How long have you known, in your reality?"
- said "What did Arturo say to you at dinner?" heard "What did Arturo say to you a dinner?"
- said "Whose lighter is this?" heard "Who's lighter is this?"
- said "Why did Arturo stage his own murder every year?" heard "Why did our choice stage his own murder every year?"
- said "Who gains if Casa Vale changes hands?" heard "who gains if Kosovo changes hands."
- said "Is that your cigarette on the garden steps?" heard "Is that your cigarette on the garden you spent?"

## whisper-small.en: 3 of 24 questions with a wrong word

- said "Lucia, where did you get those earrings?" heard "Usha, where did you get those earrings?"
- said "Who was in the study when the lights went out?" heard "Who was in the study when the lights were out?"
- said "Nico, what is Cuoio Nero?" heard "Nico, what is Qui O'Meara?"
