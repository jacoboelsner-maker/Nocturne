"""What each suspect makes of a thing put in front of them that does not break them (D61).

SPOILERS. Before this, every piece of evidence that broke nobody got the same
brush-off from everyone: "It is not proof of anything about you. Hold your
account." In play that was most of the evidence most of the time, and it was the
flattest moment in the game: the detective puts the scarf in front of Lucia and
Lucia says she has had a long night. A real person would look at the thing.

So each suspect has a take on each thing: what they see in it, in their own
voice, and often who in the house could tell the detective more. The take is
given to the model as the line to stay close to on the first showing, and it is
what the stand-in says. After the first showing the old direction stands, so a
suspect does not say the same thing twice.

Rules every line here is held to (tests/test_reactions.py):
  - It adds no fact. It reads what the detective is holding, says what the
    speaker's own sheet lets them say openly, or gives an opinion. Nobody adds
    a time, a place, a person or a thing to the night.
  - It holds no locked secret, places nobody the notebook has not placed, and
    names no murderer. Every line is run through the guard in the earliest
    state of the case in which it can be spoken, and in the latest.
  - A pointer sends the detective to the person whose sheet holds the answer
    (Nico for a scent, Lucia for what was worn at dinner), never to a
    conclusion. A pointer never sends anyone to the killer as the killer.
  - The killer is treated like the others: a take for every thing the other
    two have one for, as warm and as dry as the rest of him. Nothing here is a
    lie detector.
  - One to three sentences, times and numbers as words, spoken English of 1962.

Shape: REACTIONS[suspect][item] is a list of variants, (when, line). The first
variant whose `when` holds is the one used; `when` is the same condition as
everywhere else (GameState.when: own layers, "has:", "shown:", "flag:").
A thing that always breaks this suspect, or always draws a volunteered line,
has no take: the beat there is already written.
"""
from __future__ import annotations

NOW = None              # always

REACTIONS = {
    # ------------------------------------------------------------------ LUCIA
    "lucia": {
        "C01": [(NOW, "Arturo's little bill of fare. Murder at eleven, the solution at midnight, coffee after. Printed like a premiere, Detective, and he always gave himself top billing.")],
        "C02": [(NOW, "La Vedova. The only part Arturo ever wrote for me. And Enzo has the Assassin; Arturo did love to cast against type.")],
        "C03": [({"not": ["L2"]}, "Onyx. Very correct, very Milanese. Men notice cufflinks, Detective. Women notice the hands in them.")],
        "C04": [(NOW, "I told you. A folded note, and Enzo smiled like a man reading his own obituary. One did not ask what was in Arturo's notes, Detective. One waited to be told.")],
        "C05": [(NOW, "His red scarf. Leather and smoke: a man's cologne, not one I could name. Ask Nico, Detective. He can name a man by his collar across a room.")],
        "C07": [({"all": ["L1"]}, "Mine. Rosso Capri; I have worn it since Taormina. He poured, I drank, I told you so. Is it a crime now, a brandy with one's husband?")],
        "C08": [(NOW, "Poor Nico. No credit and no contract, on the same day. Arturo was cruel when he was bored, Detective, and he was often bored. Ask the boy; he will tell you, loudly.")],
        "C10": [({"not": ["L2"]}, "Mezzanotte, la verità. Every summer at midnight he sat up and told us who had done it. It was the one truth he ever told on schedule."),
                (NOW, "The same as my letter. Midnight, and the truth, and a name. He did not write me whose, Detective, and I did not want to know.")],
        "C11": [({"all": ["L1"]}, "I told you. Those doors are never locked; he liked to hear the sea. Shell on the rug? I went out by them, Detective. I did not come back in.")],
        "C12": [({"all": ["L3"]}, "So that is what he was burning. Il ladro che siede alla mia tavola: the words of my letter, Detective. Arturo wrote them twice, and somebody wanted one copy gone.")],
        "C13": [({"all": ["L2"]}, "Keep it, Detective. Be in the front row. He always did know where to seat me.")],
        "C14": [({"not": ["L3"]}, "Enzo's Dunhill. Gold, naturally; Enzo does nothing in brass. You are looking at everyone's hands tonight, Detective. Look at mine. They are empty."),
                (NOW, "That lighter. A little gold flame, and his face in it for one moment. I have watched it light his cigarettes at every dinner I can remember. I would know it anywhere.")],
        "C15": [({"any": ["L2", "shown:C06"]}, "Nico's, both of them. Arturo gave the other pair to Enzo. I sat across from them at dinner tonight. Gold."),
                (NOW, "Arturo's little stoppers. He made a ceremony of giving them, Detective. He liked men who wore his presents.")],
        "C16": [(NOW, "No end at all? He stood there long enough to burn a page, Detective. Not long enough to smoke.")],
        "N1": [({"all": ["L1"]}, "Nico too? Then Arturo had a busy evening, and I was only the first act. He was alive when I left him, Detective. Laughing, a little drunk, alive.")],
        "N2": [({"not": ["L2"]}, "A chair, in the dark. Madonna. And I was out there with the lemons, thinking of nothing at all. Give me a moment, Detective. Ask me again in a moment."),
               ({"all": ["L3"]}, "The boy heard it, and I saw the end of it. Between us we have all of it, Detective, and neither of us can bear it.")],
        "N3": [({"not": ["L3"]}, "Enzo's cologne? Then Nico would know; he made it. Enzo has been a friend to me, Detective. He has been generous."),
               (NOW, "His scent on the scarf. And I watched him at the ashtray. Do not ask me to say the rest, Detective. That part is yours.")],
        "N4": [({"not": ["L2"]}, "Arturo and his little ceremony with the stoppers. I remember the dinner, Detective. I do not remember the men's wrists."),
               ({"all": ["L3"]}, "Two pairs, and one of them under that desk. I have told you what I saw, Detective. The cufflink only says it again.")],
        "X_LUCIA": [({"all": ["L1"]}, "Yes. I said I did not see him, and I did. I have told you why, Detective. Do not make me play the scene twice.")],
        "E1": [(NOW, "A cigarette. I was there, Detective. I saw a flame and a page. I did not see a cigarette.")],
        "E2": [({"any": ["L2", "shown:C06"]}, "Days ago? He wore them to dinner, Detective. Gold. Ask him again."),
               (NOW, "Lost, days ago. Enzo is a careful man, Detective. I have never known him lose anything.")],
        "E2b": [(NOW, "Tonight, now? He moves the loss about like a chair over a stain. A cufflink is not a rope, Detective. No. It is a cufflink, under that desk.")],
        "E3": [(NOW, "An embrace at dinner, a scent for days. Ask Nico how long a scent lasts, Detective. I only know how long a man's apology does.")],
        "E4": [({"not": ["L3"]}, "Then Enzo is being kind to a dead man, Detective. Arturo would have hated it."),
               (NOW, "Ill? Arturo swam to the rocks this morning and called me a coward. If Enzo says he was ill, Enzo has a reason to say it.")],
        "D_LIGHTER": [(NOW, "Yes. That lighter. I would know its flame anywhere now, Detective. I shall be seeing it for a long time.")],
        "D_CHANGED": [({"not": ["L3"]}, "Gold at dinner, onyx now. Men change, Detective. I was married to one who changed his mind every summer."),
                      (NOW, "Gold at dinner, onyx at eleven. A man does not change his cufflinks between the fruit and the murder because of the weather, Detective.")],
        "D_BLACKOUT": [({"not": ["L2"]}, "In the dark, then. While I was out there with the moon. Madonna. Let me sit a moment, Detective."),
                       ({"all": ["L3"]}, "In the dark. I was out there with the moon, Detective, and he was in here, at the end of his life.")],
        "B_NICO": [(NOW, "The garden, the whole time? Nico has never stood still for five minutes in his life, Detective.")],
        "B_ENZO": [({"not": ["L3"]}, "In the parlor, in the dark, five minutes, alone. That is very like Enzo. He is the only man I know who can sit still in the dark."),
                   (NOW, "In the parlor, in the dark. I was on the lemon walk, Detective, and the parlor is not where I saw him.")],
        "F_NICO_SCENT": [(NOW, "Bergamot is gone in hours. Even I know that, Detective, and I only wear the stuff.")],
        "F_NICO_NOT_ILL": [(NOW, "Nico saw it too, then. Arturo was the healthiest man on this island, Detective, and the vainest about it.")],
        "X_CIGARETTE": [(NOW, "No cigarette. I told you, Detective. A flame and a page.")],
        "X_GOLD": [(NOW, "So he did not lose it days ago. Gold at dinner; I told you. Men forget what women watch, Detective.")],
        "X_SCENT": [({"not": ["L3"]}, "Then Enzo is mistaken about his own cologne. Men are, Detective. They wear a thing for years and never smell it."),
                    (NOW, "Hours. So it was put there tonight. I am not going to say what that means, Detective, and you are not going to make me.")],
        "X_ILL": [(NOW, "I told you. He swam to the rocks and called me a coward. Whoever says he was ill did not see him this morning.")],
        "E1c": [(NOW, "Into the sea. Of course. The sea takes everything on this island, Detective, except what I saw.")],
        "E3c": [(NOW, "No answer? In all the years I have known him, Detective, I have never once heard Enzo say he had no answer.")],
        "E4c": [({"not": ["L3"]}, "Wished him tired. That is the saddest thing anyone has said tonight, Detective."),
                (NOW, "Wished him tired. Madonna. That is the saddest thing anyone has said tonight, and the first true thing he has said.")],
        "D_TERRACE": [(NOW, "Someone came in by the terrace. I went out by those doors at twenty to eleven, Detective, and I left them as I found them.")],
        "D_CUFFLINK": [({"not": ["L2"]}, "Enzo's, then. Enzo has been a friend to me, Detective. I would rather not be the one who looks at his wrists."),
                       (NOW, "Enzo's. Gold at dinner, Detective, and gold under that desk.")],
        "D_SPEECH": [(NOW, "His speech for midnight. He meant to stand up at that table with the words of my letter in his mouth. Somebody saw to it that he never stood up.")],
        "D_NOTE": [({"all": ["L2"]}, "A thief at his table, and a note across it to Enzo. I watched the note pass, Detective. I did not read it. I wish to God I had.")],
        "D_MIDNIGHT": [(NOW, "Midnight, the truth, and a note for Enzo. Arturo always wrote his endings first, Detective.")],
        "D_LIGHTS": [(NOW, "Of course he cut the lights; it was his card. That was the game, Detective. Everything tonight was the game, until it was not.")],
    },

    # ------------------------------------------------------------------- NICO
    "nico": {
        "C01": [(NOW, "Arturo's little play. He wrote it, he printed it, he starred in it. A quarter to eleven, the lights. And who cuts the lights, Ispettore? Look at the cards.")],
        "C02": [(NOW, "Il Testimone. The witness. Arturo's joke: I am the one who sees things. And Enzo the Assassin, with his beautiful manners. Arturo always did like his little jokes.")],
        "C03": [(NOW, "Onyx. A stone with no smell at all, Ispettore. I don't trust anything with no smell.")],
        "C04": [(NOW, "Arturo and his little papers. A note, a card, a programme. He never said a thing to your face that he could write down instead.")],
        "C07": [(NOW, "Brandy and tuberose. The Signora. I could tell you that with my eyes shut, Ispettore; she leaves it on the air like a signature.")],
        "C09": [(NOW, "L., two million. Arturo paying somebody to love him again. Don't look at me, Ispettore. He never paid me one lira more than the contract.")],
        "C10": [(NOW, "Mezzanotte, la verità. Every year his truth is a bow and a speech about himself. This year? He didn't confide in noses, Ispettore.")],
        "C11": [({"not": ["N1"]}, "Shell on the rug. From the terrace path; it crunches like sugar under a shoe. Somebody walked it into his study tonight, Ispettore. Not me. I was in the garden.")],
        "C12": [(NOW, "Casa Vale paper. Arturo's. Somebody burnt his words tonight, Ispettore, and the rest of it is ash. Ash I can smell. Reading, that's your job.")],
        "C13": [(NOW, "A thief at his own table? Maronna. I sat at that table every summer for twelve years. Don't look at me like that, Ispettore. I make perfume.")],
        "C14": [(NOW, "Enzo's Dunhill. Petrol and hot gold, then Turkish tobacco. I can smell it across a room when he lights up, Ispettore. Everybody can. I just know what it is.")],
        "C16": [(NOW, "No end? Then whoever stood at that ashtray wasn't smoking. Nazionali, Turkish, anything, Ispettore. I would smell it on the ash.")],
        "L1": [({"not": ["N1"]}, "So the Signora admits it. Good. I told you, Ispettore. I don't lie about what I see.")],
        "L2": [(NOW, "Two million for the Signora. Arturo was generous with money and stingy with names, Ispettore. Ask me which one I wanted.")],
        "L3": [(NOW, "Enzo? At the ashtray? No. Enzo is a gentleman, Ispettore. There must be a reason. There must be.")],
        "E1": [(NOW, "A cigarette on the terrace? Then the ashtray will remember it, Ispettore. Ash keeps a smell longer than a man keeps a story.")],
        "E2": [(NOW, "Lost? Arturo's gold? Enzo loses nothing, Ispettore. Not a lira, not a button.")],
        "E4": [(NOW, "Ill? Who says ill? He ate like a wolf tonight and swam to the rocks this morning.")],
        "D_CUFFLINK": [(NOW, "Mine are here, both. So the other is Enzo's. Enzo is a gentleman, Ispettore. There must be a reason.")],
        "D_LIGHTS": [(NOW, "Of course Enzo cut the lights, he's the Assassin, it's printed. That's Arturo's game, Ispettore. Everything that happened tonight was printed first.")],
        "B_LUCIA": [(NOW, "By the lemons, all night? Then the Signora has a twin, Ispettore, because I saw her come out of his study.")],
        "B_ENZO": [(NOW, "In the dark, in the parlor, five minutes. Enzo sits like a statue, Ispettore. If he says he sat, he sat.")],
        "X_LUCIA": [(NOW, "I told you what I saw. The Signora, out of his doors, twenty to eleven. I don't take it back.")],
        "E3": [(NOW, "Days? Not bergamot. Bergamot is a flirt, Ispettore; it leaves before the party is over. Enzo knows leather, not citrus.")],
        "X_SCENT": [(NOW, "That's what I told you. Hours. I don't say who put it there, Ispettore. I say when.")],
        "E3c": [(NOW, "No answer? Maronna. Enzo always has an answer. Always.")],
        "E1c": [(NOW, "Into the sea, he says. The sea is very convenient tonight, Ispettore.")],
        "X_CIGARETTE": [(NOW, "No end in the ashtray? Then somebody's cigarette is a story, Ispettore. Ask him, not me.")],
        "F_LUCIA_GOLD": [({"not": ["N4"]}, "Gold at dinner? I look at noses, Ispettore, not wrists."),
                         (NOW, "Gold at dinner, onyx now. I told you. There were two pairs in the world.")],
        "X_GOLD": [(NOW, "Days ago, he says, and the Signora saw them at dinner. Ispettore, I am starting to count Enzo's reasons.")],
        "D_CHANGED": [({"not": ["N4"]}, "Gold, then onyx. I don't look at wrists, Ispettore. I smell what's on them."),
                      (NOW, "Gold at dinner, onyx now, and gold under the desk. I can count to two, Ispettore.")],
        "D_MIDNIGHT": [({"not": ["N1"]}, "A note for Enzo, and midnight, and the truth. Arturo loved a secret more than a person, Ispettore."),
                       (NOW, "A note for Enzo at dinner. Arturo kept a little secret with each of us, Ispettore. Mine was typed.")],
        "E2b": [(NOW, "Lost it tonight, now. Enzo is a gentleman, Ispettore. A gentleman who loses things very quickly.")],
        "F_LUCIA_NOT_ILL": [(NOW, "The Signora is right. Ill? He ate like a wolf tonight.")],
        "X_ILL": [(NOW, "Arturo, ill. Nun è possibile. That man meant to live to a hundred to spite me.")],
        "E4c": [(NOW, "Wished him tired. Ispettore, that is the first thing Enzo has said tonight that I believe.")],
        "D_TERRACE": [(NOW, "Yes. The glass of the terrace door. I heard it, and you found the shell. Somebody came in from the dark, Ispettore.")],
        "D_BLACKOUT": [(NOW, "Alive when I left him. Dead in the dark. Three minutes, Ispettore, and I stood out there and did nothing.")],
        "D_LIGHTER": [(NOW, "The lighter at the ashtray. Petrol and gold. I don't need my nose for that one, Ispettore. I can see your face.")],
        "D_SPEECH": [(NOW, "His midnight speech, burnt. He loved his speeches more than his friends, Ispettore. Somebody finally gave him a bad review.")],
        "D_NOTE": [(NOW, "A note across the table to Enzo. I was sitting right there, Ispettore, looking at my plate and hating Arturo.")],
        "C15": [(NOW, "Mine. Both of them. Look as long as you like, Ispettore.")],
    },

    # ------------------------------------------------------------------- ENZO
    "enzo": {
        "C01": [(NOW, "Arturo's programme. Eight editions now. I followed my part to the minute, my dear Detective; it is the one evening a year a banker is allowed to be a villain.")],
        "C02": [(NOW, "L'Assassino. Arturo dealt it to me himself, at dinner. He thought it the best joke of the summer.")],
        "C03": [({"not": ["E2"]}, "These? They are cooler in August, my dear Detective. You are very observant. Arturo would have liked you.")],
        "C04": [(NOW, "A joke about my card. Arturo's little notes; he sends one every year to the Assassin. I threw it away.")],
        "C05": [({"not": ["E3"]}, "The red scarf. It was on the programme, my dear Detective, like everything else tonight. Arturo did love a prop.")],
        "C06": [({"not": ["E2"]}, "A cufflink, under the desk. Arturo's study swallows small things, my dear Detective. Pens, matches, now this.")],
        "C07": [(NOW, "Rosso Capri. Lucia's colour. She went to say goodnight, I gather. She has had a hard year, my dear Detective; I have tried to help.")],
        "C08": [(NOW, "Ah. Poor Nico. No credit and no contract, on the same day. He has a temper, my dear Detective, and tonight Arturo gave him a reason, I'm afraid.")],
        "C09": [(NOW, "Two million lire. Arturo signed cheques the way other men hum, my dear Detective. I kept his books for twenty-four years; I gave up asking.")],
        "C10": [(NOW, "Mezzanotte, la verità. That is how his game ends every year: he sits up and tells us who did it. Tonight he could not keep the appointment.")],
        "C11": [(NOW, "So the doors were open. Arturo liked to hear the sea, I believe. On an island of five people that is a short list, my dear Detective, and I am on it.")],
        "C14": [(NOW, "My Dunhill. A vanity, my dear Detective. A man of sixty-four is allowed one.")],
        "C15": [({"not": ["E2"]}, "Nico's stoppers. They suit him; he has the wrists for gold. Arturo always did choose well for other people."),
                (NOW, "Nico's, both of them, and mine lost in that study. You have it all written down, my dear Detective.")],
        "C16": [({"not": ["E1"]}, "An ashtray with no cigarette in it. On this terrace that is very nearly a miracle, my dear Detective."),
                ({"not": ["E1c"]}, "No end? Then I was tidier than I knew. On this terrace I have been tidy before, my dear Detective.")],
        "T1": [({"not": ["has:L1"]}, "Nico says so? Nico was in the garden, in the dark, with a grievance. I would not hang a cat on it, my dear Detective."),
               (NOW, "So she went to say goodnight. Of course she did. Be gentle with her, my dear Detective. She has had a hard year.")],
        "L1": [(NOW, "So she went to say goodnight. Of course she did. Be gentle with her, my dear Detective. She has had a hard year.")],
        "L2": [(NOW, "Two million. Arturo could always find money for Lucia. I have tried to help her too, in my way.")],
        "N1": [(NOW, "So Nico was with him. And they quarrelled, I expect; they usually did. He has a temper, my dear Detective.")],
        "N2": [(NOW, "A voice, a chair, in the dark. And the boy listening at the door. I am sorry he had to hear it, whatever it was.")],
        "F_NICO_SCENT": [({"not": ["E3"]}, "Nico would know. I only wear the stuff, my dear Detective.")],
        "F_LUCIA_NOT_ILL": [({"not": ["E4"]}, "The rocks, yes. He always swam out; he liked to shame the rest of us."),
                            ({"not": ["E4c"]}, "Mornings, Arturo was a boy. By night he was an old man, my dear Detective. You did not know him.")],
        "F_NICO_NOT_ILL": [({"not": ["E4"]}, "He ate like a wolf, yes. Arturo always ate as if somebody might take the plate away."),
                           ({"not": ["E4c"]}, "Mornings, Arturo was a boy. By night he was an old man, my dear Detective. You did not know him.")],
        "F_LUCIA_GOLD": [({"not": ["E2"]}, "Lucia notices wrists, my dear Detective. It was a long dinner.")],
        "D_LIGHTS": [(NOW, "Of course I cut the lights. I told you so myself. It was on the programme, and I was the Assassin.")],
        "D_CHANGED": [({"not": ["E2"]}, "I changed after dinner, yes. These are cooler in August. You will find, my dear Detective, that men of my age change a great many things after dinner."),
                      ({"all": ["E2"]}, "I lost one, my dear Detective, and a man does not go about in half a pair.")],
        "L3": [({"all": ["E1"]}, "Lucia saw a man by the doors with a cigarette, and I have told you whose. She was a long way off, my dear Detective, in the dark.")],
        "D_TERRACE": [(NOW, "Someone used the terrace doors. On a night like this, my dear Detective, the terrace is where everybody goes to be alone.")],
        "D_BLACKOUT": [(NOW, "So he died in the dark. In the five minutes I made for his game. I shall be a long time forgiving myself for that fuse, my dear Detective.")],
        "D_MIDNIGHT": [(NOW, "The calendar and the note. Arturo dressed every joke twice, my dear Detective. The note was about my card. I threw it away.")],
        "C12": [({"all": ["E4"], "not": ["E4c"]}, "A burnt page. I have told you what I can, my dear Detective. Arturo saw thieves everywhere this year."),
                ({"all": ["E4c"]}, "Forgive me, my dear Detective. Paper burns. I would rather not look at it again.")],
        "C13": [(NOW, "His letter to Lucia. He wrote it to the one person on this island who would believe him, my dear Detective.")],
        "D_CUFFLINK": [({"all": ["E2"]}, "Mine, yes. I have told you where I lost it, my dear Detective.")],
        "D_SPEECH": [(NOW, "His speech. Arturo wrote one every summer, my dear Detective, and every summer we applauded. This one I shall never hear.")],
        "N4": [({"not": ["E2"]}, "Two pairs. Yes, Arturo gave me the other. He was a sentimental man, my dear Detective, under all the jokes."),
               (NOW, "Two pairs, yes, and I have told you where mine went, my dear Detective.")],
        "X_GOLD": [({"all": ["E2b"]}, "I have said it, my dear Detective. Tonight, in that study. A cufflink is not a rope.")],
        "D_NOTE": [({"all": ["E4"], "not": ["E4c"]}, "A note at the table and a thief at the table. Arturo saw thieves everywhere this year, my dear Detective. He saw them in the soup."),
                   (NOW, "The note was about my card, my dear Detective. I have told you so, and I threw it away.")],
        "D_LIGHTER": [(NOW, "My lighter, my cigarette, my terrace. I have given you all of it, my dear Detective.")],
        "B_NICO": [(NOW, "The garden, with his cheap cigarettes and his grievance. I am sure he was there, my dear Detective. I am sure of very little else.")],
        "X_LUCIA": [(NOW, "So Lucia did see him after dinner. Everyone tells small lies at a party, my dear Detective. It is a kind of good manners.")],
        "B_LUCIA": [(NOW, "The lemon walk. Lucia always liked a terrace and an audience, my dear Detective. Tonight she had only the moon.")],
    },
}


def take(state, suspect: str, item: str) -> str | None:
    """This suspect's take on one thing, as the case stands now, or None."""
    for when, line in REACTIONS.get(suspect, {}).get(item, []):
        if state.when(when, suspect, [item]):
            return line
    return None
