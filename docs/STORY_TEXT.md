# STORY_TEXT.md — every written word in the game

**SPOILERS.** The examinable evidence, the opening, the night's captions, the accusation and its endings, the dawn, the suspects' ambient lines, the interface words and the captions. This page adds no fact to the case: `docs/CASE.md` is still the truth.

**Do not edit this page by hand.** It is rendered from `data/story/*.json`. Change those files, then run `python -m tools.story.build`. A test fails if the two differ. The same files are written out as DataTable CSVs in `data/story/csv/`.

Anything marked PROPOSED is new, waits for sign-off and is left out of the game. Nothing is at present: the details that waited as proposal P6 are in (DECISIONS.md D40).

## 1. Evidence

What the player sees when they lift or look at each thing, what the notebook writes, and the questions it points to. A clue points at a question for a person. It never gives the answer.

### C01 — The programme

- **Where:** parlor. On the card table. Other copies on the drinks table and an armchair.
- **Available:** start
- **Up close:** A cream card, folded once. Letterpress, black, one line in deep blue. Printed in Florence for the house.

**On the object (Italian):**

> CASA VALE
>
> DELITTO A VILLA NOTTURNA
> Ottava edizione
>
> Isola di Vale
> Sabato 18 agosto 1962
>
> PROGRAMMA DELLA SERATA
>
> 20:00   Cena in terrazza. Si pescano le carte.
>
> 21:30   La vittima si ritira nello studio.
>
> 22:45   L'Assassino spegne le luci: cinque minuti di buio.
>
> 23:00   La scoperta: la vittima, strangolata con la sciarpa rossa, riversa sulla scrivania.
>
> 24:00   La soluzione.

**English reading:**

> The evening's programme.
>
> 20:00. Dinner on the terrace. The cards are drawn.
>
> 21:30. The victim retires to the study.
>
> 22:45. The Assassin cuts the lights. Five minutes of darkness.
>
> 23:00. The discovery: the victim, strangled with the red scarf, slumped across the desk.
>
> Midnight. The solution.

- **Notebook:** "The game's programme. The murder was scheduled, to the minute."
- **Ask about:** Anyone: where were you at 22:45? · Enzo: who knew the schedule?

### C02 — The role cards

- **Where:** parlor. On the card table: three cards. The fourth is not there.
- **Available:** start
- **Up close:** Stiff cards, ivory face, midnight-blue back with a small gold perfume stopper. One title on each. The corners are soft: the same deck every year.

**On the object (Italian):**

> LA VEDOVA
>
> IL TESTIMONE
>
> L'ISPETTORE

**English reading:**

> Three role cards.
>
> The Widow. The Witness. The Inspector.
>
> There were four at dinner. The Assassin's card is not on the table. Nothing on these says who drew which.

- **Notebook:** "The role cards. Three lie here. Someone still holds the Assassin."
- **Ask about:** Anyone: which card did you draw? · Enzo: your part in the game

### C02_ASSASSINO — The Assassin's card

- **Where:** parlor. In Enzo's breast pocket. He takes it out and shows it when asked about his card or his part in the game.
- **Available:** enzo:asked_card
- **Up close:** The fourth card of the deck, held between two fingers. Same ivory face, same blue back. No mark, no bent corner, nothing to tell it from the others but the word.

**On the object (Italian):**

> L'ASSASSINO

**English reading:**

> The Assassin.
>
> He shows it without being pressed. By the programme, the Assassin is the one who cuts the lights.

- **Notebook:** "Enzo holds the Assassin's card. He shows it, amused."
- **Ask about:** Enzo: what the Assassin does at 22:45

### C03 — Enzo's cufflinks

- **Where:** parlor. On Enzo, in any close interview shot.
- **Available:** interview:enzo
- **Up close:** Plain black onyx in a thin silver rim. Sober for a white dinner jacket, and very clean.

- **Notebook:** "Enzo wears plain onyx cufflinks."
- **Ask about:** Lucia: what did Enzo wear at dinner? *(only if has:C06, lucia:L2)*

### C05 — The red silk scarf

- **Where:** study. On the body, at the neck. Its tail trails out from under the sheet, across the desk.
- **Available:** flag:STUDY_OPEN
- **Up close:** The game's red scarf, where the programme said it would be. But the silk is twisted to a cord and has bitten in, and the marks under it are real. Close to, it carries a man's scent: leather, smoke, and something bright and bitter, like peel.

- **Notebook:** "The scarf from the game. It was really used. It smells of a man's cologne."
- **Ask about:** Nico: what is this scent?

### C06 — A gold cufflink

- **Where:** study. On the floor at the foot of the desk, on the side toward the terrace doors.
- **Available:** flag:STUDY_OPEN
- **Up close:** Small and heavy. Gold, shaped like the stopper of a perfume bottle. The post is bent and a thread of white cotton is still caught in it. It did not fall off. It was pulled.

- **Notebook:** "A gold cufflink, torn off. Shaped like a perfume stopper."
- **Ask about:** Nico: have you seen this before? · Lucia: who wore these at dinner? · Enzo: is this yours?

### C07 — The brandy glass

- **Where:** study. On the desk, on the visitor's side, beside the decanter. Present only after Lucia has admitted her visit (L1).
- **Available:** lucia:L1
- **Up close:** A balloon glass with a finger of brandy left in it. Red lipstick on the rim. On this side of the desk the air is sweet and heavy: tuberose.

- **Notebook:** "A glass with red lipstick. Someone wearing tuberose sat here."
- **Ask about:** Lucia: your visit to the study

### C08 — A carbon copy

- **Where:** study. On the desk, a loose sheet at the east end.
- **Available:** flag:STUDY_OPEN
- **Up close:** Thin copy paper, two punch holes, a blue-black carbon impression gone soft at the edges. Typed on the Olivetti: the small e sits a little high. Unsigned, as carbons are. The signed original is not in the room.

**On the object:**

> Isola di Vale, 18 August 1962
>
> Signor Nico Serra
>
> Caro Nico,
>
> Nocturne will be presented in October as the work of Arturo Vale. No other name will appear on it, in print or in conversation. That includes yours.
>
> Your contract with Casa Vale ends on 31 December 1962. It will not be renewed. You will be paid to the last day.
>
> You have a fine nose. Find a house that needs one.
>
> A. V.

- **Notebook:** "A carbon of a letter to Nico Serra, dated today. The original is gone."
- **Ask about:** Nico: this letter · Nico: when did you last see Arturo?

### C08_ORIGINAL — The letter to Nico, signed

- **Where:** parlor. Nico pulls it from his jacket and throws it on the table when he admits he was in the study (N1). Not a separate clue: it confirms the carbon.
- **Available:** nico:N1
- **Up close:** The same letter, on heavy Casa Vale paper this time. Crushed in a fist and smoothed out again, more than once. Signed over the typed initials in blue-black ink, with a long bar on the t.

**On the object:**

> CASA VALE
>
> Isola di Vale, 18 August 1962
>
> Signor Nico Serra
>
> Caro Nico,
>
> Nocturne will be presented in October as the work of Arturo Vale. No other name will appear on it, in print or in conversation. That includes yours.
>
> Your contract with Casa Vale ends on 31 December 1962. It will not be renewed. You will be paid to the last day.
>
> You have a fine nose. Find a house that needs one.
>
> Arturo
> A. V.

- **Notebook:** "The signed letter, from Nico's jacket. Word for word the carbon."
- **Ask about:** Nico: what Arturo said when you read it · Nico: where you went when you left him

### C09 — A cheque stub

- **Where:** study. On the side table by the visitor's armchair: the cheque book, dark green cloth.
- **Available:** flag:STUDY_OPEN
- **Up close:** The last cheque has been torn out along the perforation. The stub is filled in quickly, in blue-black ink, in the same upright hand as the calendar.

**On the object (Italian):**

> BANCO MERCANTILE TOSCANO · FIRENZE
>
> Data: 18/8
> A favore di: L.
> Lit.: 2.000.000

**English reading:**

> A cheque stub.
>
> Date: 18 August.
> Pay to: L.
> Two million lire.
>
> He wrote the name as a single letter. The cheque itself is gone.

- **Notebook:** "A cheque stub. Two million lire to 'L.', today."
- **Ask about:** Lucia: money from Arturo

### C10 — The desk calendar

- **Where:** study. On the desk, in a brass frame, open at today.
- **Available:** flag:STUDY_OPEN
- **Up close:** A page to a day. One line under the printed date, in blue-black ink, underlined once.

**On the object (Italian):**

> AGOSTO 1962
> 18
> SABATO
> S. Elena
>
> Mezzanotte — la verità.

**English reading:**

> Saturday 18 August.
>
> In his hand: "Midnight. The truth."

- **Notebook:** "Arturo's calendar for tonight: 'Midnight: the truth.'"
- **Ask about:** Anyone: what was Arturo going to say at midnight?

### C11 — The terrace doors

- **Where:** study. The study's French doors, and the rug inside them.
- **Available:** flag:STUDY_OPEN
- **Up close:** The latch is up. The doors give at a touch and the glass shivers in the frame. On the rug, just inside, a scatter of crushed white shell from the terrace path. Dry, and not trodden in.

- **Notebook:** "The study's terrace doors are unlatched. Shell from the path is on the rug."
- **Ask about:** Nico: did you hear anyone at the terrace doors? · Lucia: how did you leave the study?

### C12_ASH — The lemon walk ashtray

- **Where:** terrace. The stone ashtray on the lemon walk. This is all it shows until Lucia has said what she saw (L3).
- **Available:** start
- **Up close:** A stone ashtray on the wall, under the lemons. Grey ash, still soft. The breeze has not got at it yet.

- **Notebook:** "The lemon walk ashtray: cigarette ash."

### C12 — A burnt page

- **Where:** terrace. The same ashtray, looked at again after L3.
- **Available:** flag:ASHTRAY
- **Up close:** Not cigarette ash. A sheet of heavy letter paper, folded in four and burnt from one corner: black, curled, brittle. One tongue of cream paper did not catch. Part of an engraved letterhead, and under it a few words in blue-black ink gone brown with the heat. The same upright hand as the calendar.

**On the object (Italian):**

> CASA VA
>         ·  Fire
>
> …a mezzanotte… il ladro che siede alla mia tavola… Duvall, Parigi… quarant…

**English reading:**

> Casa Vale paper. What is left reads:
>
> "…at midnight… the thief who sits at my own table… Duvall, Paris… fort…"
>
> The rest is ash. No name survives.

- **Notebook:** "A burnt page. 'at midnight… the thief who sits at my table… Duvall, Paris… forty…'"
- **Ask about:** Enzo: Duvall, Paris · Lucia: the thief at the table

### C16 — No cigarette end

- **Where:** terrace. The same ashtray. Noted when the burnt page is found.
- **Available:** flag:ASHTRAY
- **Up close:** Under the page, paper ash and nothing else. No cigarette end, no match, no tobacco.

- **Notebook:** "No cigarette end in the ashtray."
- **Ask about:** Enzo: your cigarette on the terrace *(only if enzo:E1)*

### C13 — Arturo's letter to Lucia

- **Where:** parlor. Lucia takes it from her evening bag and hands it over when she admits the money (L2).
- **Available:** lucia:L2
- **Up close:** One sheet of heavy cream paper, folded in three, in an envelope opened with a thumb. The envelope says only her name. Blue-black ink, a fast upright hand. It smells faintly of tuberose, from the bag.

**On the object:**

> Lucia, cara,
>
> All these summers, and you still look at me as if I had forgotten your line. I never forgot one.
>
> Tonight at midnight I end our little game for good. I will name the thief who sits at my own table, the one who has been selling Nocturne to Paris. Do not be frightened, cara. Be in the front row.
>
> Sempre tuo,
> Arturo

- **Notebook:** "Arturo's letter to Lucia. He meant to name a thief tonight."
- **Ask about:** Enzo: the thief · Nico: was Arturo ill or afraid?

### C14 — Enzo's lighter

- **Where:** parlor. In Enzo's right hand in every interview. He lights a cigarette with it.
- **Available:** interview:enzo
- **Up close:** A gold Dunhill, engraved, worn bright at the corners from years in one hand. It throws a tall, clean flame. For a moment it lights the whole of his face.

- **Notebook:** "Enzo lights his cigarettes with a gold lighter."
- **Ask about:** Lucia: the lighter flare you saw *(only if lucia:L3)*

### C15 — Nico's cufflinks

- **Where:** parlor. On Nico. He holds up both wrists when shown the gold cufflink (N4).
- **Available:** nico:N4
- **Up close:** Two gold perfume stoppers, one at each cuff of a jacket a size too large. Scratched from the bench. Both there.

- **Notebook:** "Nico has both of his. Only two pairs exist."
- **Ask about:** Enzo: where is your pair?

### D01 — The dinner menu (dressing, not a clue)

- **Where:** terrace. On the dinner table on the terrace, lying between two of the places. One line added by hand at the foot.
- **Available:** start
- **Up close:** A small cream card, the same stock as the programme. Printed, with one line in blue-black ink at the foot, in a fast upright hand.

**On the object (Italian):**

> CASA VALE
>
> CENA DEL DELITTO
> Sabato 18 agosto 1962
>
> Insalata di polpo
>
> Linguine al limone
>
> Pezzogna all'acqua pazza
>
> Fichi e pesche bianche
>
> Cinque coperti. Il personale a Capri dopo il servizio.

**English reading:**

> The murder dinner.
>
> Octopus salad. Linguine with lemon. Sea bream in tomato broth. Figs and white peaches.
>
> In his hand, at the foot: "Five covers. Staff to Capri after service."

- **Notebook:** "The dinner menu. Five places laid. The staff left for Capri once dinner was served."
- **Ask about:** Lucia: what happened at dinner?
- **Why it is there:** Says in the world what CASE.md section 1 says: five at table, nobody else on the island. Sends the player to Lucia about dinner, which is where she gives the note (C04). Adds the four dishes; the fruit is where CASE.md has the note pass.

### D02 — An old advertisement (dressing, not a clue)

- **Where:** parlor. Framed in brass on the parlor wall, above the radio.
- **Available:** start
- **Up close:** A page from an illustrated weekly, framed in brass, the colours gone soft. A woman's face in three-quarter profile above a black bottle with a gold stopper. Younger, but the same face that is sitting on the sofa.

**On the object (Italian):**

> NOTTURNO
> di Casa Vale
>
> La notte ha un profumo.
>
> Lucia Ferrante porta Notturno.
>
> Firenze
> 1949

**English reading:**

> Notturno, by Casa Vale. 1949.
>
> "The night has a perfume."
>
> "Lucia Ferrante wears Notturno."

- **Notebook:** "An advertisement for Notturno, 1949. The face is Lucia's."
- **Ask about:** Lucia: you and Arturo
- **Why it is there:** CASE.md section 2: Lucia was the face of Notturno (1949) in its first advertising. Gives the player a warm first question for her. The slogan is new.

### D03 — A printer's proof (dressing, not a clue)

- **Where:** parlor. On the writing desk in the parlor, under a paperweight.
- **Available:** start
- **Up close:** A printer's proof of an invitation card, crop marks at the corners. Across one corner, in blue-black ink, a fast upright hand has passed it for press.

**On the object (Italian):**

> CASA VALE
> ha l'onore di presentare
>
> NOCTURNE
>
> creazione di Arturo Vale
>
> Parigi, ottobre 1962
>
> Va bene. Si stampi. A. V.

**English reading:**

> Casa Vale has the honour to present Nocturne, a creation of Arturo Vale. Paris, October 1962.
>
> In his hand, across the corner: "Good. Print it. A. V."
>
> One name on the card.

- **Notebook:** "A proof of the invitation to present Nocturne in Paris, in October. One name on it: Arturo Vale."
- **Ask about:** Nico: who made Nocturne?
- **Why it is there:** CASE.md section 2: Nocturne launches in Paris in October and Arturo has told the press it is his own. Nico says this openly from the start, so nothing hidden is given away. Paris appears here only as the city of the launch.

### Written things that are never held

- **The note at dinner (C04).** Burnt at 22:49 and never found. Testimony only, from Lucia.
- **The full midnight page.** Only the fragment C12 survives. The whole speech is heard once, in the ending THE_TRUTH (data/story/scenes.json).
- **The cheque itself.** Lucia has it. Only the stub (C09) is a clue.
- **A knife.** There is none in this case. The weapon is the scarf (EVIDENCE.md rule 7).

## 2. Scenes

Scripted, not improvised. The detective never speaks: their thoughts are notebook captions. *Card* is a title card, *Caption* the notebook, *Sound* a sound caption, *Stage* a direction that is never shown.

### OPENING — The discovery

*Plays when:* New game.

- *Stage: Black. The sea below a cliff, crickets, cutlery, a glass touched with a knife. The dinner is heard and never seen.*
- Card: Isola di Vale, off Capri / Saturday, 18 August 1962
- **Arturo**: My friends. For the eighth summer running, I regret to announce that one of you will murder me tonight.
- Sound: [Laughter at the table]
- **Arturo**: Do it beautifully. At midnight I shall sit up, take my bow, and tell you who it was.
- **Arturo**: And you, Inspector. Tonight you may ask anyone anything, and look wherever you please. They are allowed to lie to you. That is what guests are for. But first, before the lights go, walk down to the jetty and look at Capri. A detective should see the whole board before the game begins.
- *Stage: Stay on black. The jetty is never shown: the time the detective spends there is told by the time card and the notebook captions alone. The sea is close now, and the dinner is gone.*
- Card: 22:45
- *Stage: Still black. The crickets and the sea, and nothing else: the villa's lights going out is told by the caption, not seen.*
- Caption: A quarter to eleven. The villa goes dark, on the minute. The programme promised five minutes of it.
- Caption: You start back up the steps by moonlight. Before you reach the top the lights come on again.
- Card: 22:58
- *Stage: The parlor. Enzo at the drinks table, pouring. Lucia comes in through the terrace doors. Nico comes in from the garden side, by the hall. Nobody looks at anybody for long.*
- **Enzo** [warm, small_smile]: There you are. Then we are all here, and it is nearly eleven. Arturo does hate to be discovered late.
- **Lucia** [amused, quick_smile]: Then let us go and weep over him. I am the widow tonight. I have been practising.
- **Nico** [defensive, rub_fingertips]: Let's go, let's go. Every year the same: he dies, we clap, he bows. Let's have it over with.
- Card: 23:00
- *Stage: The study, seen from just inside its hall door. The door was shut until now; the guests have just opened it, and at 23:00 it stands open with the three of them behind the camera. The hall behind them is not built: beyond the doorway is darkness, a black backing, in every shot that looks that way. The tableau the programme promised, the victim slumped across the desk, but covered: a figure under a white linen sheet, the red silk scarf trailing out from under it. Arturo Vale is never seen. Slow dolly in. The three guests stop on the threshold as an audience does.*
- Sound: [Applause]
- **Lucia** [amused, tilt_head]: Arturo! Who has done this to poor Arturo? There. Was that too much? He likes it too much.
- **Enzo** [warm, open_hand]: Beautifully staged, as ever. Inspector, the body is yours. You have until midnight.
- *Stage: First person again. The player walks to the desk. The applause thins out behind them.*
- Caption: He holds a pose well. He has had seven summers of practice.
- Caption: Under the sheet the scarf is not draped. It is pulled tight.
- Caption: You reach under the linen. No breath on the back of your hand. Nothing at the wrist.
- Sound: [The applause stops]
- *Stage: The player turns from the desk. The three of them read the detective's face. Hold on each in turn.*
- **Lucia** [afraid, still]: Why do you look at us like that? Arturo. Arturo, basta.
- **Nico** [shaken, freeze]: No. No, no. Nun è possibile.
- **Enzo** [calm, still]: Please. Nobody touches him, and nobody touches anything. Come away, all of you.
- Card: 23:10
- *Stage: Black. The key turning in the study's hall door is heard, not seen. Enzo's next line is played as he comes back into the parlor with the key, and puts it in his pocket. Nobody says anything about any other way in.*
- Sound: [A key turns in a lock]
- **Enzo** [calm, small_smile]: There. The police will want it as it was. The key stays with me until they ask for it.
- **Nico** [defensive, step_forward]: What police? There is no telephone. The launch is in Capri with the staff.
- Caption: The radio-telephone in the boathouse raises Capri at the third attempt. The Carabinieri will put out at first light. Ten past six.
- **Lucia** [guarded, glance_terrace]: Madonna. Until dawn, then. I shall wait in the parlor, where there is light.
- **Enzo** [warm, turn_lighter]: My dear Detective. Arturo dealt you the Inspector tonight, and the poor man has died inside his own game. Play it properly until dawn. He'd have liked that.
- Caption: Four guests and a dead host. The staff in Capri. Nobody else on the island.
- Caption: 23:10. Seven hours to first light.
- Card: NOCTURNE
- Prompt: Walk up to someone and ask, in your own words. *(not shown here: held for the first time someone is close enough to speak to, shown once, with the key for 'interact' in front)*
- Prompt: Look closely at anything that interests you. The notebook keeps what matters. *(not shown here: held for the first time something that can be examined is within reach, shown once, with the key for 'interact' in front)*
- Prompt: In the notebook: join two entries, put one to a suspect, or make your accusation. *(not shown here: held for the first time the notebook holds two lines, shown once, with the key for 'notebook' in front)*

### NIGHT_HOURS — The hours of the night

*Plays when:* The clock. Each beat is shown once, when the game clock first passes its time and the player is not in an interview.

- Caption: Midnight. The hour of the solution. Nobody sits up. *(at 00:00)*
- Caption: Two o'clock. The crickets have thinned. The sea is louder for it. *(at 02:00)*
- Caption: Four o'clock. The lamps look tired. So does everyone under them. *(at 04:00)*
- Caption: A grey line where the sea ends. Less than an hour. *(at 05:15)*
- Caption: The sky is going pale over Capri. Whatever you mean to say, say it soon. *(at 05:45)*

### STUDY_OPENS — Another way in

*Plays when:* Reveal R1: Lucia has admitted leaving the study by the French doors (L1).

- Caption: The study has a second door, onto the terrace. She says it is never locked.

### DAWN_LAST_CALL — Six o'clock

*Plays when:* 06:00, if the case is still open (tools.story.last_call). It leads straight into ACCUSATION_GATHER. If the player will not name anyone, the game calls the brain's silence route and plays ENDING_SILENCE.

- Sound: [The parlor clock strikes six]
- *Stage: The parlor in grey light, the lamps still on and no longer needed. Through the terrace doors, far out, a launch.*
- Caption: Six o'clock. There is a launch on the water, and ten minutes of the night left.
- **Enzo** [calm, turn_lighter]: The Carabinieri are on the water, my dear Detective. If you have something to say, say it properly. In front of everyone. That's how Arturo's game ends.

### ACCUSATION_GATHER — In front of everyone

*Plays when:* The player opens the accusation from the notebook, or DAWN_LAST_CALL has played.

- *Stage: The parlor. Lucia on the sofa, Nico on the edge of a card chair, Enzo in the armchair by the lamp. A locked-off wide shot, then each face.*
- Caption: You ask the three of them to sit.
- **Lucia** [guarded, smooth_gown]: All of us in one room, and nobody acting. Arturo would have hated it.
- **Nico** [defensive, rub_fingertips]: Say it. Whatever it is, say it.
- **Enzo** [warm, open_hand]: The floor is yours, my dear Detective. Name your Assassin, and tell us how, when and why. That is how he always ended it.

### ENDING_THE_TRUTH — The truth

*Plays when:* Verdict: Enzo, with all three pillars.

- *Stage: Enzo has heard it out without moving. The lighter has stopped turning in his hand. Three seconds of nothing. Slow push in.*
- **Enzo** [cracked, still]: How, when and why. You have left me nothing to correct.
- *Stage: He takes out a cigarette and lights it with the gold lighter. The flare fills his face, exactly as it did on the lemon walk. Hold on Lucia, who has seen this before.*
- Sound: [A lighter]
- **Enzo** [calm, exhale_smoke]: He had a speech for midnight. He read me a line of it by candlelight, in the dark I had made for him. He was so pleased with the phrasing.
- **Enzo** [calm, still]: "My friends. Every summer I have died for you, and at midnight I have told you who did it. Tonight, at midnight, I tell you something true."
- **Enzo** [calm, still]: "There is a thief who sits at my own table. He has sat at it for twenty-four years. He sold Nocturne to Maison Duvall, Paris, for forty million lire."
- **Enzo** [cracked, still]: "Enzo, old friend. Take your bow."
- **Enzo** [calm, tap_ash]: I can tell you to the lira what twenty-four years are worth, my dear Detective, because I sold them. I asked him to stop. He would not. He turned his back on me to blow out the candle.
- **Enzo** [calm, still]: The scarf was on the desk. It was on the programme. I killed him with his own stage property, and then I arranged him as printed.
- **Lucia** [cold, level_stare]: And then you poured us all a drink.
- **Lucia** [afraid, still]: I have always been afraid of patient men. *(only if lucia:L3)*
- **Nico** [shaken, meet_eyes]: You always paid me on time. You were the only one who did.
- **Enzo** [warm, small_smile]: I did, Nico. Put it in the account. There is very little else on that side.
- *Stage: He takes the fourth role card from his breast pocket and lays it on the card table with the other three, face up: L'ASSASSINO. He sets the lighter down beside it.*
- **Enzo** [calm, set_down_lighter]: I shall finish this on the terrace, and when the launch comes I shall be on the jetty. You played it properly, my dear Detective. He'd have liked that.

### ENDING_ENOUGH — Enough

*Plays when:* Verdict: Enzo, with two pillars.

- *Stage: Enzo listens to the end. A long exhale of smoke. The smile comes back, a little rueful.*
- **Enzo** [caught, exhale_smoke]: You argue it well, my dear Detective. A stool with two legs, and you ask a court to sit on it.
- **Enzo** [calm, open_hand]: I shall go with the Carabinieri, naturally. One does not make a scene on a jetty. But I shall tell them what I tell you: Arturo was my friend, and you cannot show the rest.
- **Lucia** [guarded, touch_earring]: Madonna. Enzo? He has been generous to me. I do not know what to think, and I am not used to that. *(not if lucia:L3)*
- **Lucia** [afraid, glance_door]: I told you what I saw, Detective. I shall tell it again to anyone in a uniform. Only do not leave me in a room with him. *(only if lucia:L3)*
- **Nico** [shaken, look_floor]: Enzo is a gentleman. There must be a reason. There must be.
- **Enzo** [warm, small_smile]: Thank you, Nico. Keep saying so. I shall need the reference.

### ENDING_NOT_ENOUGH_RETRY — Not enough

*Plays when:* Verdict: Enzo, with one pillar or none, and one accusation still allowed.

- *Stage: Enzo waits until the detective has quite finished. He does not look troubled. He looks sorry for his guest.*
- **Enzo** [warm, small_smile]: My dear Detective. I am the Assassin. Arturo dealt me the card himself. Of course his game points at me; it was built to.
- **Enzo** [calm, turn_lighter]: You have given us a feeling, and I do not blame you for it. It has been a cruel night. But a feeling is not an account. It does not balance.
- **Lucia** [guarded, quick_smile]: That was a first reading, Detective. Not a performance.
- **Nico** [defensive, step_forward]: You can't hang a man on that. You can't hang anybody on that.
- **Enzo** [warm, open_hand]: Pazienza. The night is not over. Bring me the how, the when and the why, and I shall listen as carefully as I did just now.
- Caption: Not enough. You may say it once more before dawn.

### ENDING_NOT_ENOUGH — Not enough

*Plays when:* Verdict: Enzo, with one pillar or none, and no accusation left.

- *Stage: Enzo hears it out a second time with the same courtesy. Lucia looks at the terrace doors. Nico looks at the floor.*
- **Enzo** [warm, small_smile]: You did what you could with a cruel evening, my dear Detective. I shall tell the Carabinieri so myself.
- **Enzo** [calm, light_cigarette]: They will take our statements. They will find a house full of Arturo's jokes and no one to explain them. It is a pity. He did love an ending.
- **Lucia** [grieving, look_away]: Seven summers he got up and bowed. I keep waiting for it.
- **Nico** [bitter, look_floor]: So nobody did it. Fine. Nobody ever does anything in this house.

### ENDING_SILENCE — Nothing to say

*Plays when:* Dawn, and the player names no one (engine.silence). The verdict is NOT_ENOUGH; DAWN_ARRIVAL follows with that block.

- Caption: You have nothing to tell them that they could write down.
- **Enzo** [warm, small_smile]: No? Then we shall each tell the Carabinieri our own evening, and let them make what they can of it. You look tired, my dear Detective. Sit. It is over.

### ENDING_WRONG_LUCIA — The widow

*Plays when:* Verdict: the player accused Lucia.

- *Stage: Lucia does not move. The smile goes. Her hand comes down from her earring to her lap.*
- **Lucia** [cold, lower_hand]: So. The widow did it. Arturo wrote me that part for a joke, Detective, and you are the first person to believe it.
- **Lucia** [cold, level_stare]: I did not hurt him. I shall say so to you, to the Carabinieri, and to every photographer in Naples, and it will change nothing. Yours is the better story.
- **Nico** [angry, step_forward]: Her? No. No, no. She smells of tuberose and debts. Not of this.
- **Enzo** [warm, open_hand]: Lucia, my dear, say nothing more until you have an advocate. I shall find you one. She has had a hard year, Detective. I did try to help.
- **Lucia** [guarded, look_away]: Thank you, Enzo. You have always been generous to me. *(not if lucia:L3)*
- **Lucia** [afraid, still]: Yes, Enzo. You have always been very patient with me. *(only if lucia:L3)*

### ENDING_WRONG_NICO — The witness

*Plays when:* Verdict: the player accused Nico.

- *Stage: Nico is on his feet before the detective has finished. Then the colour goes out of him and he sits.*
- **Nico** [furious, step_forward]: Me? Me? Maronna mia. Because I shouted? Because he took my name off my own work? I shout, Detective. All my life, that is all I have ever done.
- **Nico** [afraid, meet_eyes]: I did not touch him. Look at my hands. They smell of iris and cheap tobacco. That is all that is on them.
- **Lucia** [cold, level_stare]: A sweet, angry boy with the best nose in Italy. You have cast the easy part, Detective.
- **Enzo** [warm, open_hand]: He has a temper, and tonight Arturo gave him a reason. I am sorry to have been right. Nico, you shall have an advocate. I shall see to the account myself.
- **Nico** [shaken, look_floor]: You see? A gentleman. He is the only one who ever paid.

### DAWN_ARRIVAL — Ten past six

*Plays when:* After any final ending scene. The game clock jumps to 06:10 if the accusation came earlier. One block of beats is chosen by ending; the shared beats always play.

- Card: 06:10
- *Stage: The terrace at first light. The lamps inside are still on and look small. The sea is flat and the colour of slate. From the balustrade, far off, a grey launch comes round the point. The launch, its engine and boots on stone are all that is seen and heard of the police: no faces, no voices. The jetty is never shown, and whoever leaves the villa leaves by the garden steps.*
- Sound: [A launch engine, far off, coming nearer]
- Caption: First light. The crickets have stopped. A grey launch rounds the point from Capri.
- Sound: [The engine cuts. Boots on the jetty steps]
- Caption: Ten past six. The night is over, and the game with it.
- *Stage: The card table in the parlor, and nothing else: four role cards face up, L'ASSASSINO among them, and a gold lighter. A slow move in. Enzo is not seen.* *(ending THE_TRUTH)*
- Card: Enzo Rinaldi gave his statement on the jetty, in full, and asked only that the figures be typed correctly. *(ending THE_TRUTH)*
- Card: Nocturne was presented in Paris in October. Two names appeared on it. *(ending THE_TRUTH)*
- Card: Arturo Vale was murdered at his own party eight times. Once, it was solved. *(ending THE_TRUTH)*
- *Stage: From the terrace, Enzo goes down the garden steps alone, unhurried, as if seeing guests to their boat. He does not look back at the villa.* *(ending ENOUGH)*
- Card: Enzo Rinaldi left the island at ten past six, under arrest, with perfect manners. *(ending ENOUGH)*
- Card: The trial will be hard. Nobody has yet told the court why he should have wanted his oldest friend dead. *(only if missing:why; ending ENOUGH)*
- Card: The trial will be hard. Nobody has yet put him in that room in the dark. *(only if missing:when; ending ENOUGH)*
- Card: The trial will be hard. Nobody has yet put the scarf in his hands. *(only if missing:how; ending ENOUGH)*
- Card: The trial will be hard. *(not if missing:why, missing:when, missing:how; ending ENOUGH)*
- Card: He has engaged the best advocate in Milan. *(ending ENOUGH)*
- *Stage: Enzo stands at the head of the garden steps and watches the sea, where the launch is leaving with its statements. Then he turns back to the house as its host.* *(ending NOT_ENOUGH)*
- Card: The Carabinieri took four statements and nobody else. *(ending NOT_ENOUGH)*
- Card: No charge was brought for the death of Arturo Vale. *(ending NOT_ENOUGH)*
- Card: Enzo Rinaldi runs Casa Vale. *(ending NOT_ENOUGH)*
- *Stage: From the terrace, Lucia goes down the garden steps in the midnight-blue gown, chin up, playing it for a camera that is not there.* *(ending WRONG_LUCIA)*
- Card: Lucia Vale left the island at ten past six, between two Carabinieri. *(ending WRONG_LUCIA)*
- Card: The illustrated weeklies had their cover for a month. It was the best notice of her career. *(ending WRONG_LUCIA)*
- Card: Enzo Rinaldi runs Casa Vale. *(ending WRONG_LUCIA)*
- *Stage: From the terrace, Nico goes down the garden steps in a white dinner jacket a size too large, talking, and nobody is listening.* *(ending WRONG_NICO)*
- Card: Nico Serra left the island at ten past six, between two Carabinieri. *(ending WRONG_NICO)*
- Card: Nocturne was presented in October as the work of Arturo Vale. No other name appeared on it. *(ending WRONG_NICO)*
- Card: Enzo Rinaldi runs Casa Vale. *(ending WRONG_NICO)*
- *Stage: Last shot. The lemon walk in daylight, the stone ashtray on the wall. Enzo, alone, takes out a cigarette and lights it with the gold lighter. The flare on his face. He smokes it to the end. Cut to black on the sound of the sea.* *(ending WRONG_LUCIA or WRONG_NICO)*
- Sound: [A lighter] *(ending WRONG_LUCIA or WRONG_NICO)*

## 3. Ambient lines

Said outside an interview. Written, so they play with no wait. None carries a clue.

### Lucia Vale

**When the detective walks up**

- `LUCIA_A01` [amused, half_smile] Detective. Come and sit. I promise to be only a little difficult.
- `LUCIA_A02` [amused, tilt_head] You again. Good. I was beginning to hear the clock.
- `LUCIA_A03` [amused, smooth_gown] Ask, Detective. I have been questioned by worse men in better light.
- `LUCIA_A04` [warm, half_smile] Sit where the lamp is kind to both of us.
- `LUCIA_A05` [cold, level_stare] No more scenes, Detective. Ask me plainly and I shall answer plainly. *(only if lucia:L1; not if lucia:L3)*
- `LUCIA_A06` [ashamed, look_away] You have my letter and you have my debts. What is left for you to ask, Detective? The costume? *(only if lucia:L2; not if lucia:L3)*
- `LUCIA_A07` [afraid, glance_door] Close the door behind you. Sit here. Nearer. *(only if lucia:L3)*
- `LUCIA_A08` [grieving, look_away] Midnight. This is when he sits up and bows. Do not look at the door, Detective. I already have. *(from 00:00 to 01:00)*
- `LUCIA_A09` [amused, half_smile] Three in the morning is a bad hour for a face. Be kind and look at the lamp. *(from 03:00)*
- `LUCIA_A10` [grieving, glance_terrace] It will be light soon. I always look my age at dawn. Tonight I feel it as well. *(from 05:00)*

**When the detective passes**

- `LUCIA_P01` [grieving, look_away] Seven summers. He always got up.
- `LUCIA_P02` [calm, smooth_gown] Madonna, this heat. Even the sea is holding its breath.
- `LUCIA_P03` [grieving, still] The widow. Arturo, caro, you might have asked me first.
- `LUCIA_P04` [afraid, glance_door] Do not be long, Detective. This room has got smaller. *(only if lucia:L3)*

**When the detective says nothing**

- `LUCIA_S01` [amused, tilt_head] You are staring, Detective. In my day one bought a ticket.
- `LUCIA_S02` [calm, smooth_gown] Take your time. I have been lit worse and kept waiting longer.
- `LUCIA_S03` [afraid, still] Say something. I do not like it quiet tonight. *(only if lucia:L3)*

**When the detective leaves**

- `LUCIA_L01` [calm, half_smile] Go on, then. I shall be here. Where else is there?
- `LUCIA_L02` [amused, tilt_head] Come back with a better question, Detective. I shall find you a better answer.
- `LUCIA_L03` [calm, still] Allora. You know where to find me. I have run out of exits. *(only if lucia:L1)*

### Nico Serra

**When the detective walks up**

- `NICO_A01` [bitter, lean_in] Ispettore. Me again? Good. Ask me what he did to me. *(not if nico:N1)*
- `NICO_A02` [calm, sniff_air] You smell of salt and the jetty steps, Ispettore. Sit. Ask. *(not if nico:N1)*
- `NICO_A03` [bitter, bite_nail] Uè, Ispettore. I'm here. Where would I go? I can't swim to Naples. *(not if nico:N1)*
- `NICO_A04` [calm, lean_in] Quick, then. I think better when I talk.
- `NICO_A05` [defensive, rub_fingertips] You have the letter, Detective. You have read it. So don't look at me as if you were still guessing. *(only if nico:N1; not if nico:N2)*
- `NICO_A06` [afraid, hands_still] Detective. Sit. I keep hearing that chair. *(only if nico:N2)*
- `NICO_A07` [shaken, meet_eyes] A gentleman. There must be a reason, Detective. There must be. *(only if nico:N3)*
- `NICO_A08` [shaken, look_floor] Midnight. He should be up and bowing by now. Gesù. *(from 00:00 to 01:00)*
- `NICO_A09` [calm, sniff_air] The crickets have gone thin. You notice? The whole island smells of wet stone now. *(from 03:00)*
- `NICO_A10` [afraid, sniff_air] Nearly light. I can smell the sea turning. They come with the light, no? *(from 05:00)*

**When the detective passes**

- `NICO_P01` [calm, sniff_air] Candle wax, cold ash, whisky. This room is all base notes tonight.
- `NICO_P02` [bitter, bite_nail] Twelve years. Twelve years at his bench.
- `NICO_P03` [bitter, rub_fingertips] The heart of it is mine. Let them print that.
- `NICO_P04` [bitter, bite_nail] Mannaggia. Is there no water in this house without a lemon in it?

**When the detective says nothing**

- `NICO_S01` [defensive, step_forward] What? Say it. Don't stand there measuring me.
- `NICO_S02` [calm, sniff_air] You're thinking. I can almost smell it. Go on.
- `NICO_S03` [afraid, hands_still] Don't go quiet on me, Detective. Not tonight. *(only if nico:N2)*

**When the detective leaves**

- `NICO_L01` [bitter, bite_nail] Go, go. Ask the others. Then come back and ask me properly. *(not if nico:N1)*
- `NICO_L02` [defensive, look_floor] That's all? Fine. I'm not going anywhere, Ispettore. *(not if nico:N1)*
- `NICO_L03` [calm, meet_eyes] Go on, Detective. I have told you. It is easier to breathe, you know that? *(only if nico:N1)*

### Enzo Rinaldi

**When the detective walks up**

- `ENZO_A01` [warm, small_smile] My dear Detective. Sit, please. May I give you something? No. You are working. *(not if enzo:E4)*
- `ENZO_A02` [warm, open_hand] Ah. My turn again. Ask whatever you like. I shall answer what I can. *(not if enzo:E4)*
- `ENZO_A03` [calm, light_cigarette] Permette? I shall smoke. It has been that kind of evening. *(not if enzo:E4)*
- `ENZO_A04` [warm, small_smile] You look tired, my dear Detective. Take the good chair. *(not if enzo:E4)*
- `ENZO_A05` [warm, turn_lighter] You have been a long time with Lucia. She has had a hard year. I have tried to help. *(only if lucia:L2; not if enzo:E4)*
- `ENZO_A06` [warm, turn_lighter] Be fair with the boy, my dear Detective. He has a temper, and tonight Arturo gave him a reason, I'm afraid. *(only if nico:N1; not if enzo:E4)*
- `ENZO_A07` [amused, small_smile] Ah. The man with something to hide. Sit, my dear Detective. I shall try to deserve the reputation. *(only if enzo:E1; not if enzo:E4)*
- `ENZO_A08` [guarded, still] Forgive me, Detective. Ask your question. *(only if enzo:E4)*
- `ENZO_A09` [warm, open_hand] No hard feelings, my dear Detective. You said it in front of everyone. That took some courage. *(only if flag:ACCUSED_ONCE; not if enzo:E4)*
- `ENZO_A10` [calm, hold_smile] Midnight. The solution, by the programme. Forgive me. One keeps expecting him. *(from 00:00 to 01:00)*
- `ENZO_A11` [warm, small_smile] At my age, my dear Detective, three in the morning is simply tomorrow, come early. *(not if enzo:E4; from 03:00)*
- `ENZO_A12` [calm, turn_lighter] It will be light within the hour. The Carabinieri are punctual, in my experience. It is their only vice. *(from 05:00)*

**When the detective passes**

- `ENZO_P01` [grieving, still] Twenty-four years.
- `ENZO_P02` [calm, turn_lighter] He would have had his ending ready by now. He always did.
- `ENZO_P03` [calm, small_smile] One whisky. I am not young.

**When the detective says nothing**

- `ENZO_S01` [warm, small_smile] Take your time. Silence does not frighten a man who has kept books.
- `ENZO_S02` [warm, open_hand] Is there something I can make clearer?
- `ENZO_S03` [guarded, still] It is late, Detective. *(only if enzo:E4)*

**When the detective leaves**

- `ENZO_L01` [warm, small_smile] Of course. I shall be here until the launch comes.
- `ENZO_L02` [warm, open_hand] Go gently with the others, my dear Detective. It is a hard night to be asked questions. *(not if enzo:E4)*
- `ENZO_L03` [calm, exhale_smoke] If you believe it, my dear Detective, say it properly. In front of everyone. *(only if enzo:E1; not if enzo:E4)*

## 4. Interface words

| Key | Text |
|---|---|
| `prompt.speak` | Speak with {name} |
| `prompt.examine` | Examine |
| `prompt.read` | Read |
| `prompt.look` | Look closely |
| `examine.turn` | Turn |
| `examine.next_page` | Turn the page |
| `examine.as_written` | As written |
| `examine.in_english` | In English |
| `examine.put_back` | Put back |
| `examine.noted` | Noted. |
| `interview.input_hint` | Ask in your own words |
| `interview.speak_hint` | Ask aloud, in your own words |
| `interview.heard` | You said: {text} |
| `interview.not_heard` | Not heard |
| `interview.show` | Put a notebook entry to {name} |
| `interview.leave` | Leave |
| `interview.no_key` | The suspects cannot answer yet. Add an AI key in Settings. |
| `notebook.title` | Notebook |
| `notebook.owner` | Isola di Vale, 18 August 1962 |
| `notebook.entry` | {time} — {text} |
| `notebook.ask_about` | Ask about |
| `notebook.ask_line` | {name}: {subject} |
| `notebook.ask_anyone` | Anyone |
| `notebook.kind.clue` | Seen |
| `notebook.kind.testimony` | Heard |
| `notebook.kind.story` | Their account |
| `notebook.kind.admission` | Admitted |
| `notebook.kind.claim` | Now says |
| `notebook.kind.fact` | Said in passing |
| `notebook.kind.note` | Noticed |
| `notebook.kind.contradiction` | Does not agree |
| `notebook.kind.deduction` | Follows |
| `notebook.join` | Join these two |
| `notebook.join_nothing` | These two do not speak to each other. |
| `notebook.join_done` | Joined. |
| `notebook.confront` | Put this to {name} |
| `notebook.empty` | Nothing yet. Talk to them. Look at things. |
| `accuse.open` | Make your accusation |
| `accuse.warning` | You will say this in front of all three. If it is not enough, you may say it once more before dawn. |
| `accuse.warning_last` | You have said it once. This is the last time. |
| `accuse.who` | Who killed Arturo Vale? |
| `accuse.explain` | Tell them how, when and why. |
| `accuse.input_hint` | In your own words |
| `accuse.attach` | Lay notebook entries beside your words |
| `accuse.confirm` | Say it |
| `accuse.back` | Not yet |
| `accuse.spoken.open` | Say who killed Arturo Vale, and how, when and why. |
| `accuse.spoken.again` | That was not heard. Say it again. |
| `accuse.spoken.who` | Say one name. |
| `accuse.spoken.why` | You name {name}. Now tell them how, when and why. |
| `accuse.spoken.confirm` | You name {name}. Say "I do" and it is said in front of all three. Or say "Not yet". |
| `accuse.spoken.confirm_last` | You name {name}. This is the last time. Say "I do", or "Not yet". |
| `accuse.spoken.dropped` | Nothing has been said. |
| `clock.dawn` | The launch comes at 06:10 |
| `clock.format` | {hh}:{mm} |
| `room.parlor` | The parlor |
| `room.terrace` | The terrace |
| `room.lemon_walk` | The lemon walk |
| `room.study` | The study |
| `room.garden_steps` | The garden steps |
| `door.study_locked` | Locked. Signor Rinaldi has the key. |
| `name.lucia` | Lucia Vale |
| `name.nico` | Nico Serra |
| `name.enzo` | Enzo Rinaldi |
| `name.arturo` | Arturo Vale |
| `role.lucia` | His former wife |
| `role.nico` | His protégé |
| `role.enzo` | His oldest partner |
| `ending.THE_TRUTH` | The truth |
| `ending.ENOUGH` | Enough |
| `ending.NOT_ENOUGH` | Not enough |
| `ending.WRONG_LUCIA` | The widow |
| `ending.WRONG_NICO` | The witness |
| `ending.begin_again` | Begin the night again |

## 5. Subtitles and sound captions

Subtitles are on by default. One cue is at most two lines of 42 characters. The speaker's name is shown in small capitals on the first cue of each speech, and again whenever the speaker changes. Italian inside a line is set in italics and never translated. Sound captions are a separate switch, off by default, shown in square brackets. A cue stays for its spoken length and never less than 1.2 seconds. For a live interview answer the same splitter is applied to each sentence as it arrives.

Shown in square brackets when sound captions are on. Keys are cue names; the sound list for the parlor is docs/AUDIO_M3.md. A caption says what is heard, never what it means.

| Cue | Caption |
|---|---|
| `clock_quarter` | [The parlor clock strikes the quarter] |
| `clock_hour` | [The parlor clock strikes {hour}] |
| `clock_midnight` | [The parlor clock strikes midnight] |
| `clock_tick` | [A clock ticking] |
| `sea_below` | [The sea, below the cliff] |
| `crickets` | [Crickets] |
| `crickets_stop` | [The crickets stop] |
| `wind_lemons` | [Wind in the lemon trees] |
| `shutter` | [A shutter knocks] |
| `house_settles` | [The house creaks] |
| `radio_hum` | [The radio hums] |
| `ice_glass` | [Ice in a glass] |
| `glass_set_down` | [A glass set down] |
| `lighter` | [A lighter] |
| `silence` | [Silence] |
| `paper` | [Paper] |
| `door_latch` | [A latch lifts] |
| `door_glass` | [Glass shivers in its frame] |
| `key_lock` | [A key turns in a lock] |
| `steps_tile` | [Footsteps on tile] |
| `steps_shell` | [Footsteps on crushed shell] |
| `steps_rug` | [Footsteps, muffled] |
| `chair` | [A chair scrapes] |
| `applause` | [Applause] |
| `applause_stops` | [The applause stops] |
| `laughter_table` | [Laughter at the table] |
| `launch_far` | [A launch engine, far off, coming nearer] |
| `launch_arrives` | [The engine cuts. Boots on the jetty steps] |
| `music_score` | [Music: piano and a far-off trumpet] |
| `music_radio` | [Music from the radio, a slow dance band] |
| `pause_long` | [A long pause] |
