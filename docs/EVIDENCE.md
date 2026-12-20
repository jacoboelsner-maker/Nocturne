# EVIDENCE.md: physical evidence and the questions it points to (SPOILERS)

Jacob's direction, 19 December 2026: clues are physical things lying around the villa. A clue's job is to
point the player at what to ask which suspect. The player picks a thing up, turns it over, reads it, and
the notebook records it without any typing. This is the Gather step of the loop, nothing more.

Source of truth for the facts is `docs/CASE.md`. The texts on paper props are in `docs/PROPS_TEXT.md`.
Nothing here adds a clue to the case; it says how each existing clue is found and what it steers.

## Rules

1. **Examine, not inventory.** The player lifts an object into view, rotates it, reads it, and puts it
   back. Nothing is carried, combined or used on the world. (Scope rule: no inventory puzzles.)
2. **Every examined object writes one notebook entry**, automatically, with a short neutral description
   and one to three "Ask about" lines. An "Ask about" line names a suspect and a subject. It never names
   a conclusion.
3. **The notebook entry is what the player later presents** in an interview (Connect). Evidence is never
   shown to a suspect by carrying the object; the player picks the entry.
4. **A clue never solves anything alone.** It opens a line of questioning. The admission comes from the
   suspect.
5. **No red interact markers in the world.** A hero object is found because the room's light and the
   composition lead to it (STYLE.md). A small prompt appears only when the player looks at it from
   within arm's reach.
6. **No leaks.** The notebook describes what is seen, in the detective's plain words. It does not say
   whose a thing is until a suspect or a second clue establishes it.
7. The weapon is the game's red silk scarf. There is no knife in this case, so no knife prop.

## The evidence

"Ask about" lines are the exact prompts the notebook shows under the entry.

| Clue | Object and place | What the player sees up close | Notebook entry | Ask about |
|---|---|---|---|---|
| C01 | Printed programme, on the card table in the parlor | The evening's schedule: 22:45 the Assassin cuts the lights, 23:00 the victim is strangled with the red scarf across the desk | "The game's programme. The murder was scheduled, to the minute." | Anyone: where were you at 22:45? · Enzo: who knew the schedule? |
| C02 | Role cards, card table | Three cards on the table: La Vedova, Il Testimone, L'Ispettore. No names or marks on them. The fourth, L'Assassino, is missing (Enzo keeps his and shows it when asked) | "The role cards. Three lie here. Someone still holds the Assassin." | Anyone: which card did you draw? · Enzo: your part in the game |
| C03 | Enzo's cufflinks (on him, seen in interview) | Plain black onyx | "Enzo wears plain onyx cufflinks." | Lucia: what did Enzo wear at dinner? |
| C05 | Red silk scarf, on the body in the study | Twisted, marks on the silk; a scent of leather, smoke and bergamot | "The scarf from the game. It was really used. It smells of a man's cologne." | Nico: what is this scent? |
| C06 | Gold cufflink shaped like a perfume stopper, at the foot of the study desk | Small, heavy, the post bent | "A gold cufflink, torn off. Shaped like a perfume stopper." | Nico: have you seen this before? · Lucia: who wore these at dinner? · Enzo: is this yours? |
| C07 | Brandy glass on the study desk (visible only after L1) | Lipstick on the rim, *Rosso Capri*; tuberose in the air | "A glass with red lipstick. Someone wearing tuberose sat here." | Lucia: your visit to the study |
| C08 | Carbon copy, a loose sheet on the desk | Typed letter to Nico, today's date: no credit, contract ends 31 December | "A carbon of a letter to Nico Serra, dated today. The original is gone." | Nico: this letter · Nico: when did you last see Arturo? |
| C09 | Cheque book stub, on the side table by the armchair | "L. 2.000.000, 18/8" | "A cheque stub. Two million lire to 'L.', today." | Lucia: money from Arturo |
| C10 | Desk calendar, open at today | "Mezzanotte: la verità." | "Arturo's calendar for tonight: 'Midnight: the truth.'" | Anyone: what was Arturo going to say at midnight? |
| C11 | French doors of the study, and crushed white shell on the rug | Latch open; shell grit from the terrace path | "The study's terrace doors are unlatched. Shell from the path is on the rug." | Nico: did you hear anyone at the terrace doors? · Lucia: how did you leave the study? |
| C12 | Burnt page in the lemon walk ashtray | Before L3 the entry is only "cigarette ash". After L3: Casa Vale letterhead, the readable fragment | "A burnt page. 'at midnight… the thief who sits at my table… Duvall, Paris… forty…'" | Enzo: Duvall, Paris · Lucia: the thief at the table |
| C16 | The same ashtray | Ash and paper only, no cigarette end | "No cigarette end in the ashtray." | Enzo: your cigarette on the terrace |
| C13 | Arturo's letter to Lucia (she hands it over at L2) | Handwritten, "I will name the thief who sits at my own table" | "Arturo's letter to Lucia. He meant to name a thief tonight." | Enzo: the thief · Nico: was Arturo ill or afraid? |
| C14 | Enzo's gold Dunhill lighter (in his hand in interviews) | Gold, engraved | "Enzo lights his cigarettes with a gold lighter." | Lucia: the lighter flare you saw |
| C15 | Nico's own stopper cufflinks (he shows them at N4) | Both present | "Nico has both of his. Only two pairs exist." | Enzo: where is your pair? |

C04 (the note at dinner) stays testimony only. It is never found, by design.

### Readable dressing (not clues)

Three things can be picked up and read, and are not evidence (CASE.md section 5, D40). Texts are in `data/story/evidence.json`; the editor script is `tools/unreal/place_dressing.py`.

| Id | Object and place | What the player sees up close | Notebook entry | Ask about |
|---|---|---|---|---|
| D01 | The dinner menu, on the terrace dinner table, between two of the places | A cream card, the programme's stock: four dishes, and in Arturo's hand "Five covers. Staff to Capri after service." | "The dinner menu. Five places laid. The staff left for Capri once dinner was served." | Lucia: what happened at dinner? |
| D02 | A framed advertisement, on the parlor wall above the radio | A page from an illustrated weekly, 1949: a younger Lucia above a black bottle with a gold stopper | "An advertisement for Notturno, 1949. The face is Lucia's." | Lucia: you and Arturo |
| D03 | A printer's proof, on the parlor writing desk under a paperweight | An invitation card with crop marks: Nocturne, Paris, October 1962, "a creation of Arturo Vale", passed for press in his hand | "A proof of the invitation to present Nocturne in Paris, in October. One name on it: Arturo Vale." | Nico: who made Nocturne? |

## Where this gets built

- **M3 (the parlor):** C01 and C02 as real, examinable props on the card table, with readable text, and
  the notebook hook stubbed as a log line. The terrace ashtray (C12/C16) was planned here but is not placed yet;
  it moves to M5 with the lemon walk rebuild (ash and paper only, never a cigarette end).
- **M4 (one living suspect):** examined entries appear in the notebook and can be presented to Lucia.
- **M5 (vertical slice):** the study clues (C05 to C11), state changes (C07 after L1, C12 after L3).

## Tool

Jacob added "Inspection System Pro" (Moonville Entertainment) to his Fab library for this. It covers
lifting, rotating and reading objects and documents. It is used for the examine view only. Its
collectible and audio-log features are outside the loop and stay off.
