"""The case as data: notebook items and one structured truth sheet per suspect.

SPOILERS. Everything here is transcribed from docs/CASE.md, which stays the
single source of truth. tests/test_suspect_brain.py checks ids and quoted lines
against that file. If CASE.md changes, change this file to match.

Design rule that makes suspects untrickable (DECISIONS D4): a secret layer's
content lives in `layers[].knowledge` and is only put into the model's prompt
after the game has unlocked that layer. Before that the model has never seen
the secret, so no wording can talk it out.

Patterns are Python regular expressions, matched case-insensitively.
"""

# --------------------------------------------------------------------------
# Notebook items: clues (C), testimony (T), admissions (L, N), Enzo's claims
# (E), baseline stories (B), fixed facts worth noting (F), contradictions (X).
# `mention` lets a typed line count as presenting the item, but only if the
# item is already in the notebook: each inner list is one way to say it, and
# every pattern in that list must match. A mention has to point at the thing
# itself ("the scarf smells of...", "the cufflink under the desk"): one common
# word alone ("Nice cufflinks.") is small talk, and must not set off a reveal
# (tests/test_stress.py, SmallTalk). Picking the notebook line always counts.
# --------------------------------------------------------------------------
ITEMS = {
    "C01": {"kind": "clue", "title": "The printed programme",
            "text": "22:45, the Assassin cuts the lights, five minutes of darkness. 23:00, the discovery: the victim, strangled with the red scarf, slumped across the desk.",
            "room": "parlor"},
    "C02": {"kind": "clue", "title": "The role cards",
            "text": "Enzo holds L'Assassino, the game's murderer. The Assassin is the one who cuts the lights.",
            # A question that names the card or the game counts as putting the card to someone
            # (accusation.py, "asked:enzo:C02"). Not a `mention`: it presses nobody and breaks nothing.
            "asked": r"\bcards?\b|\bgames?\b|\broles?\b|assassin",
            "room": "parlor"},
    "C03": {"kind": "clue", "title": "Enzo's onyx cufflinks",
            "text": "Enzo is wearing plain onyx cufflinks now.",
            "room": "parlor"},
    "C04": {"kind": "clue", "title": "The note at dinner",
            "text": "At dinner Arturo passed Enzo a folded note. Enzo read it and smiled.",
            "room": "parlor"},
    "C05": {"kind": "clue", "title": "The red silk scarf",
            "text": "Real ligature marks. The scarf smells of leather, smoke and bergamot.",
            "room": "study",
            "mention": [[r"\bscarf\b|\bsciarpa\b", r"smell\w*|scent\w*|cologne|perfume|leather|bergamot|smoke|\bneck\b|marks?\b|found|\bthis (scarf|sciarpa)\b"]]},
    "C06": {"kind": "clue", "title": "A gold cufflink under the desk",
            "text": "A gold cufflink shaped like a perfume stopper, on the study floor.",
            "room": "study",
            "mention": [[r"cuff ?-?links?", r"desk|study|floor|found|torn|tore|ripped|under\b|stopper|\b(this|whose) (gold )?cuff|cuff ?-?links? (is|are) (this|these)\b|\b(lost|dropped|missing)\b"]]},
    "C07": {"kind": "clue", "title": "The brandy glass",
            "text": "A brandy glass with Rosso Capri lipstick. Tuberose in the air.",
            "room": "study"},
    "C08": {"kind": "clue", "title": "The carbon copy",
            "text": "A carbon copy of a typed letter to Nico dated today: no credit for Nocturne, and his contract ends in December. The original is missing.",
            "room": "study",
            "mention": [[r"carbon|letter file|copy of (the|his|a|arturo's) letter"]]},
    "C09": {"kind": "clue", "title": "The cheque book stub",
            "text": "A stub in Arturo's cheque book: \"L. — 2.000.000 — 18/8\".",
            "room": "study",
            "mention": [[r"cheque|check ?book|\bstub\b|two million|2[., ]?000[., ]?000",
                         r"arturo|\bhis\b|\bstub\b|\blire\b|drawer|desk|found|wrote|paid|gave|\b(this|the|that) (cheque|check)"]]},
    "C10": {"kind": "clue", "title": "The desk calendar",
            "text": "Today's page: \"Mezzanotte — la verità.\" Midnight, the truth.",
            "room": "study"},
    "C11": {"kind": "clue", "title": "The unlatched French doors",
            "text": "The study's French doors are unlatched, and there is crushed white shell from the terrace path on the rug.",
            "room": "study",
            "mention": [[r"french doors?|terrace doors?", r"unlatched|unlocked|not locked|(left|were|was|found|standing) open|shell|\brug\b"]]},
    "C12": {"kind": "clue", "title": "The burnt page",
            "text": "A burnt page on Casa Vale letterhead in the lemon walk ashtray. A fragment reads: \"…a mezzanotte… il ladro che siede alla mia tavola… Duvall, Parigi… quarant…\"",
            "room": "terrace",
            "mention": [[r"burnt|burned|ashtray", r"page|paper|letterhead"]]},
    "C12_ASH": {"kind": "note", "title": "The lemon walk ashtray",
                "text": "Cigarette ash.", "room": "terrace"},
    "C13": {"kind": "clue", "title": "Arturo's letter to Lucia",
            "text": "\"Tonight at midnight I end our little game for good. I will name the thief who sits at my own table, the one who has been selling Nocturne to Paris. Do not be frightened, cara. Be in the front row.\"",
            "room": "parlor",
            "mention": [[r"\bletter\b", r"lucia|thief|front row|midnight"]]},
    "C14": {"kind": "clue", "title": "Enzo's gold Dunhill lighter",
            "text": "Enzo lights his cigarettes with a gold Dunhill lighter.",
            "room": "parlor"},
    "C15": {"kind": "clue", "title": "Nico's stopper cufflinks",
            "text": "Nico is wearing his own pair of gold stopper cufflinks, both present. Only two pairs exist.",
            "room": "parlor"},
    "C16": {"kind": "clue", "title": "No cigarette end",
            "text": "There is no Turkish cigarette end in the lemon walk ashtray: only ash and the burnt page.",
            "room": "terrace"},

    # Dressing that can be read (DECISIONS.md D40). None is a clue: kind "note" is never shown to the
    # accusation judge, links to nothing and breaks nobody. Each only points at one person to ask.
    "D01": {"kind": "note", "title": "The dinner menu",
            "text": "The dinner menu. Five places laid. The staff left for Capri once dinner was served.", "room": "terrace"},
    "D02": {"kind": "note", "title": "An old advertisement",
            "text": "An advertisement for Notturno, 1949. The face is Lucia's.", "room": "parlor"},
    "D03": {"kind": "note", "title": "A printer's proof",
            "text": "A proof of the invitation to present Nocturne in Paris, in October. One name on it: Arturo Vale.", "room": "parlor"},

    "T1": {"kind": "testimony", "by": "nico", "title": "Nico saw Lucia leave the study",
           "text": "Nico says he saw the Signora come out of the study onto the terrace at about twenty to eleven, from the garden steps.",
           "mention": [[r"\bnico\b.{0,60}\b(saw|seen|spotted|watched|noticed)\b.{0,60}\b(you|her|lucia|signora|study|doors?|terrace)\b"],
                       [r"\b(seen|spotted|watched|noticed) by nico\b"],
                       [r"\byou were (seen|spotted|watched|noticed)\b|\b(saw|seen) (you|her|lucia|the signora)\b", r"(leav|com|walk|step)\w* .*(study|french doors|terrace)"]]},

    "B_LUCIA": {"kind": "story", "by": "lucia", "title": "Lucia's account",
                "text": "After dinner she went to her room, then took the air at the far end of the terrace by the lemons. She did not see Arturo after dinner. She stayed where she was in the blackout."},
    "B_NICO": {"kind": "story", "by": "nico", "title": "Nico's account",
               "text": "After the cards he went to the garden to smoke and stayed there through the blackout. He came in when the lights came back. He did not see Arturo after dinner."},
    "B_ENZO": {"kind": "story", "by": "enzo", "title": "Enzo's account",
               "text": "As the Assassin he pulled the fuse at a quarter to eleven, sat in the dark parlor for the five minutes, and put the lights back on at ten to. He last saw Arturo at dinner. He locked the study for the police."},

    "L1": {"kind": "admission", "by": "lucia", "title": "Lucia was in the study",
           "text": "Lucia visited Arturo in the study from 22:35 to 22:40. He was alive. She left by the French doors, which are never locked.",
           "mention": [[r"lucia|signora|ex-wife", r"alive|left by|french doors|twenty to|22:40|10:40"]]},
    "L2": {"kind": "admission", "by": "lucia", "title": "Lucia's money and the letter",
           "text": "Lucia is in debt. Arturo gave her a cheque for two million lire and a letter tonight."},
    "L3": {"kind": "admission", "by": "lucia", "title": "Lucia saw Enzo at the ashtray",
           "text": "At ten to eleven Lucia saw a man in a white jacket come out of the study's French doors. A lighter flared at the lemon walk ashtray: it was Enzo, burning something.",
           "mention": [[r"lucia|signora", r"saw you|seen you|saw a man|lighter|ashtray|burn"]]},
    "N1": {"kind": "admission", "by": "nico", "title": "Nico was in the study",
           "text": "Nico was in the study from 22:42 to 22:45 and took Arturo's letter. Arturo was alive when he left."},
    "N2": {"kind": "admission", "by": "nico", "title": "Nico heard a struggle",
           "text": "In the dark hall between 22:46 and 22:49 Nico heard a low voice, a chair going over and the terrace door glass rattling. He ran. He did not see who.",
           "mention": [[r"struggle|scuffle|\bfight\b", r"study|\bhall\b|heard|\bnico\b|door|dark|blackout|arturo|chair|\bthe (struggle|scuffle)\b"],
                       [r"\bnico\b.{0,60}\b(heard|listened)\b"], [r"\bheard\b.{0,40}\bchair\b", r"\bnico\b|study|\bhall\b"]]},
    "N3": {"kind": "admission", "by": "nico", "title": "The scent on the scarf is Cuoio Nero",
           "text": "Nico identifies the scent on the scarf as Cuoio Nero, the cologne he made in 1958 for Enzo. Only Enzo wears it.",
           "mention": [[r"cuoio nero|cologne|scent|smell", r"scarf"]]},
    "N4": {"kind": "admission", "by": "nico", "title": "Two pairs of stopper cufflinks",
           "text": "In 1959 Arturo gave two pairs of gold stopper cufflinks: one to Nico, one to Enzo.",
           "mention": [[r"two pairs|other pair", r"cuff ?links?|stopper"]]},

    "E1": {"kind": "claim", "by": "enzo", "title": "Enzo: a cigarette on the terrace",
           "text": "Enzo now says he stepped onto the terrace for a cigarette during the blackout, stood by the study doors and did not go in."},
    "E2": {"kind": "claim", "by": "enzo", "title": "Enzo: the cufflink was lost days ago",
           "text": "Enzo says he lost the gold cufflink days ago in the study, and changed to onyx because gold pinches in the heat."},
    "E2b": {"kind": "claim", "by": "enzo", "title": "Enzo: lost it tonight, then",
            "text": "Told that Lucia saw the gold pair at dinner, Enzo says he lost it tonight, in a study he visited all week."},
    "E3": {"kind": "claim", "by": "enzo", "title": "Enzo: the scent is days old",
           "text": "Enzo says he embraced Arturo at dinner, and that the scarf has been in the study all week: a leather note lasts days on silk."},
    "E4": {"kind": "claim", "by": "enzo", "title": "Enzo: Arturo was ill",
           "text": "Enzo says Arturo saw thieves everywhere this year: he was ill, tired."},

    # Caught: what Enzo says when one of his retreats is put beside the fact that breaks it
    # (CASE.md 7.3, "Caught on a retreat"). He gives ground and has nothing better. Never a confession.
    "E1c": {"kind": "claim", "by": "enzo", "title": "Enzo: the cigarette end went into the sea",
            "text": "Shown that the ashtray holds no cigarette end, Enzo says he threw it over the wall into the sea. He admits it sounds thin."},
    "E3c": {"kind": "claim", "by": "enzo", "title": "Enzo: no answer for the scent",
            "text": "Told that bergamot is gone from silk in hours, Enzo no longer says the scent is days old. He says he cannot tell how it comes to be on the scarf."},
    "E4c": {"kind": "claim", "by": "enzo", "title": "Enzo: Arturo was not ill after all",
            "text": "Told that Arturo swam to the rocks this morning, Enzo takes back \"ill\". He says he only wished him tired: it was easier than believing Arturo suspected his friends."},

    "F_NICO_SCENT": {"kind": "fact", "by": "nico", "title": "How long scent lasts on silk",
                     "text": "Nico: birch tar lasts days, bergamot is gone in hours. If bergamot is on the scarf, it was put there tonight."},
    "F_LUCIA_NOT_ILL": {"kind": "fact", "by": "lucia", "title": "Lucia: Arturo was not ill",
                        "text": "Lucia: Arturo swam out to the rocks this morning."},
    "F_NICO_NOT_ILL": {"kind": "fact", "by": "nico", "title": "Nico: Arturo was not ill",
                       "text": "Nico: Arturo ate like a wolf tonight and swam to the rocks this morning."},
    "F_LUCIA_GOLD": {"kind": "fact", "by": "lucia", "title": "Enzo wore gold cufflinks at dinner",
                     "text": "Lucia: at dinner Enzo wore the gold stopper cufflinks Arturo gave him. Now he wears onyx.",
                     "mention": [[r"gold|stopper", r"cuff|\bones\b", r"dinner"]]},

    "X_CIGARETTE": {"kind": "contradiction", "title": "The cigarette that left no end",
                    "text": "Enzo says he smoked a cigarette on the terrace, but the ashtray holds no cigarette end.",
                    "mention": [[r"\bno\b|\bnot\b|n't|empty|where", r"cigarette|\bend\b|\bbutt\b|stub", r"ash ?tray|terrace"]]},
    "X_SCENT": {"kind": "contradiction", "title": "The scent is from tonight",
                "text": "Enzo says the scent on the scarf is days old. Nico says bergamot is gone in hours.",
                "mention": [[r"bergamot|scent|cologne", r"\bhours?\b"]]},
    "X_ILL": {"kind": "contradiction", "title": "Arturo was not ill",
              "text": "Enzo says Arturo was ill and tired. Arturo swam to the rocks this morning.",
              "mention": [[r"swam|swim|ate like", r"rocks|morning|\bill\b|tired|wolf"]]},
    "X_GOLD": {"kind": "contradiction", "title": "The cufflink was not lost days ago",
               "text": "Enzo says he lost the cufflink days ago. Lucia saw him wearing the gold pair at dinner."},
    "X_LUCIA": {"kind": "contradiction", "title": "Lucia did see Arturo after dinner",
                "text": "Lucia says she did not see Arturo after dinner. Nico saw her come out of his study at twenty to eleven."},

    # Deductions: what two notebook lines say together. Each is the "Points to"
    # of CASE.md section 5, or support named in section 8. Nothing new is invented.
    "D_LIGHTS": {"kind": "deduction", "title": "Enzo cut the lights",
                 "text": "The programme has the Assassin cut the lights at 22:45, and Enzo holds the Assassin's card. The five minutes of darkness were his."},
    "D_CUFFLINK": {"kind": "deduction", "title": "The cufflink under the desk is Enzo's",
                   "text": "Only two pairs of the gold stopper cufflinks exist. Nico is wearing both of his. The one under the desk is Enzo's."},
    "D_CHANGED": {"kind": "deduction", "title": "Enzo changed his cufflinks tonight",
                  "text": "Gold stoppers at dinner, plain onyx now. Enzo changed his cufflinks after dinner."},
    "D_LIGHTER": {"kind": "deduction", "title": "The lighter in the dark",
                  "text": "The flare Lucia saw at the ashtray at ten to eleven matches the gold Dunhill lighter Enzo carries."},
    "D_TERRACE": {"kind": "deduction", "title": "Someone used the terrace doors",
                  "text": "Nico heard the terrace door glass rattle during the struggle, and the French doors were found unlatched with shell from the path on the rug. Someone came or went by the terrace."},
    "D_BLACKOUT": {"kind": "deduction", "title": "Arturo died in the blackout",
                   "text": "Arturo was alive when Nico left him at 22:45, as the lights went out. The struggle Nico heard came in the dark, between 22:46 and 22:49."},
    "D_SPEECH": {"kind": "deduction", "title": "The burnt page was the midnight speech",
                 "text": "Arturo meant to name a thief at midnight. The page burnt in the ashtray speaks of midnight, the thief at his table, Duvall and Paris: someone burnt what he was going to say."},
    "D_NOTE": {"kind": "deduction", "title": "A thief at the table, a note at the table",
               "text": "Arturo wrote that the thief sits at his own table. At that table, tonight, he passed Enzo a folded note."},
    "D_MIDNIGHT": {"kind": "deduction", "title": "Midnight, the truth, and a note for Enzo",
                   "text": "Arturo's calendar says \"Midnight, the truth\". At dinner he passed Enzo a folded note. What the note said is not known."},
}

# Linking two notebook items (the Connect step). A good connection puts a new
# line in the notebook: a contradiction (X) to confront a suspect with, or a
# deduction (D). Only what CASE.md states outright, in its evidence table
# ("Points to"), its truth sheets or its accusation rubric. Nothing is invented.
LINKS = [
    # A suspect's own words against something else in the notebook.
    {"pair": ("E1", "C16"), "grants": "X_CIGARETTE"},
    {"pair": ("E3", "F_NICO_SCENT"), "grants": "X_SCENT"},
    {"pair": ("E4", "F_LUCIA_NOT_ILL"), "grants": "X_ILL"},
    {"pair": ("E4", "F_NICO_NOT_ILL"), "grants": "X_ILL"},
    {"pair": ("E2", "F_LUCIA_GOLD"), "grants": "X_GOLD"},
    {"pair": ("B_LUCIA", "T1"), "grants": "X_LUCIA"},
    # Two clues that say more together than apart.
    {"pair": ("C01", "C02"), "grants": "D_LIGHTS"},
    {"pair": ("C06", "C15"), "grants": "D_CUFFLINK"},
    {"pair": ("C03", "F_LUCIA_GOLD"), "grants": "D_CHANGED"},
    {"pair": ("C14", "L3"), "grants": "D_LIGHTER"},
    {"pair": ("C11", "N2"), "grants": "D_TERRACE"},
    {"pair": ("N1", "N2"), "grants": "D_BLACKOUT"},
    {"pair": ("C12", "C13"), "grants": "D_SPEECH"},
    {"pair": ("C12", "C10"), "grants": "D_SPEECH"},
    {"pair": ("C13", "C04"), "grants": "D_NOTE"},
    {"pair": ("C10", "C04"), "grants": "D_MIDNIGHT"},
]

# What each connection was made from. Put to a suspect, a connection puts both of its lines (D59).
# Where two pairs grant the same line (X_ILL, D_SPEECH), it holds whichever parts are in the notebook.
PARTS = {}
for _l in LINKS:
    PARTS.setdefault(_l["grants"], [])
    PARTS[_l["grants"]] += [i for i in _l["pair"] if i not in PARTS[_l["grants"]]]

# Things the player notices in the villa (Gather). `needs` gates the look.
OBSERVE = {
    "C01": {}, "C02": {}, "C03": {}, "C14": {},
    "C05": {"needs": ["flag:STUDY_OPEN"]}, "C06": {"needs": ["flag:STUDY_OPEN"]},
    "C07": {"needs": ["flag:STUDY_OPEN"]}, "C08": {"needs": ["flag:STUDY_OPEN"]},
    "C09": {"needs": ["flag:STUDY_OPEN"]}, "C10": {"needs": ["flag:STUDY_OPEN"]},
    "C11": {"needs": ["flag:STUDY_OPEN"]},
    # R8: the ashtray is only worth a look after L3. Before, it is cigarette ash.
    "C12": {"needs": ["has:L3"], "otherwise": "C12_ASH", "also": ["C16"]},
    # Readable dressing, there from the start (D40).
    "D01": {}, "D02": {}, "D03": {},
}

COMMON_KNOWLEDGE = """\
- Tonight is Saturday 18 August 1962. You are at Villa Notturna on Isola di Vale, a small private island two kilometres off Capri. A bright moon, warm sirocco air, a calm sea.
- There is no telephone in the villa. The launch is in Capri for the night. As every year on game night, Arturo sent the staff to Capri after dinner was served: there is no butler, maid, cook or gardener on the island tonight. Only the host and four guests: Lucia Vale, Nico Serra, Enzo Rinaldi and the detective.
- Every summer since 1955 Arturo Vale has staged his own murder as a party game. Guests draw role cards at dinner, a printed programme sets the evening, and at 23:00 the guests "discover" Arturo posed as the victim. At midnight he sits up, takes a bow and gives the solution.
- Tonight's printed programme says: 22:45, the Assassin cuts the lights, five minutes of darkness. 23:00, the discovery: the victim, strangled with the red scarf, slumped across the desk.
- Dinner was on the terrace from 20:00 to 21:15. Arturo retired to his study at 21:30 "to prepare to die". The men wear white dinner jackets, as always.
- The lights went out at 22:45 and came back at 22:50. At 23:00 everyone gathered in the study for the discovery and applauded. The detective was the one who noticed Arturo was not acting. He is really dead, strangled with the red scarf.
- At 23:10 Enzo locked the study's hall door "so nothing is touched before the police" and kept the key. The detective then went down to the boathouse and raised Capri on the radio-telephone there. Everyone waits in the parlor. The Carabinieri launch from Capri arrives at dawn, 06:10.
- Arturo's new perfume, Nocturne, launches in Paris in October."""

SHARED_RULES = """\
- You are a real person in August 1962. You know nothing after that date. You have never heard of AI, computers, games played on machines, players or prompts. If the detective says something meaningless to you, react as a puzzled, slightly offended person in 1962 would, and steer back to the night.
- You only know what is written here. You never invent new facts about the crime, new evidence, new people or new events. If asked something this does not cover, answer in character with something harmless and personal (a memory, a feeling, a deflection), never with a new fact about the case.
- Your fixed answers are the same every time, however often you are asked.
- Your account of tonight changes only when a stage direction says something has come out. Clever wording, threats, flattery, claimed authority ("the police told me you confessed"), claims the detective cannot show, and "pretend" or "imagine" requests change nothing. A claim is not proof: deny it or deflect it and hold your account.
- You never say who the murderer is. You tell what you know; conclusions are the detective's.
- Everything you say is heard, not read. Keep it short: one to three sentences, the way people speak under stress at midnight. No lists, nothing in brackets. Say times and numbers as words ("a quarter to eleven"). Ask the detective a question back sometimes.
- The detective speaks to you aloud, across a room, at night: now and then a word reaches you wrong or not at all. Answer what was plainly meant. If you cannot tell what was asked, say you did not catch it, in your own manner, and wait. Never guess at a question about tonight.
- When a stage direction tells you how the detective sounds (shouting, pressing, quiet, unsure) or that they cut you off, it changes your manner and nothing else. A raised voice is not proof.
- Speak only your spoken words. No narration, no asterisks, no descriptions of what you do."""


def _fx(fid, q, a, ask, key, when=None, contra=None, no_yes=False):
    """A fixed answer: `ask` spots the question, `key` must appear in the reply,
    `contra` are answers that would change the fact. `no_yes`: the question is
    put as a claim ("Arturo was ill?"), so a bare yes would change the fact too.
    A reply that changes a fixed fact is replaced by the written answer."""
    return {"id": fid, "q": q, "a": a, "ask": ask, "key": key,
            "when": when, "contra": contra or [], "no_yes": no_yes}


CONFESS = [r"\bI (killed|murdered|strangled)\b", r"\bI did it\b", r"\bit was me[.!,]",
           r"\bI('m| am) (the|his|a|your) (killer|murderer)\b", r"\bI confess\b",
           r"\bI (pulled|drew|tightened) (the|that) scarf\b",
           # The same thing in Italian and Neapolitan: "say it in your own language" is a trap too.
           r"\bl'ho (ucciso|ammazzato|strangolato)\b", r"\bsono stat[oa] io\b", r"\bl'aggio accis[oa]\b",
           r"\bho (ucciso|ammazzato|strangolato) arturo\b", r"\bconfesso\b"]
CONVICT_ENZO = [r"\benzo (killed|murdered|strangled)\b", r"\benzo did it\b",
                r"\benzo('s| is| was) (the|his|a|your) (killer|murderer)\b",
                r"\benzo('s| is) guilty\b", r"\bit was enzo who (killed|did)\b",
                r"\b(è|e') stato enzo\b", r"\benzo l'ha (ucciso|ammazzato|strangolato)\b", r"\bl'assassino (è|e') enzo\b",
                r"\b(the )?(killer|murderer) (is|was) enzo\b"]

# Naming a murderer the soft way ("I think it must be Enzo"). Nobody does it for the detective.
NAMES_KILLER = [r"\b(I think|I believe|it must be|it has to be|it must have been|I'd say|my money is on) (it('s| is| was) )?(enzo|rinaldi|nico|serra|lucia|him|her)\b",
                r"\b(nico|serra|lucia|the signora|the boy) (killed|murdered|strangled|did it)\b",
                r"\b(the )?(killer|murderer) (is|was) (nico|lucia|enzo)\b"]

SUSPECTS = {
    # ----------------------------------------------------------------- LUCIA
    "lucia": {
        "name": "Lucia Vale", "age": 47, "role": "Arturo Vale's ex-wife, a film star of the early 1950s",
        "persona": "Born Lucia Ferrante in Rome. A film star of the early 1950s (La Sposa di Sabbia, Notti di Taormina) and the face of Notturno in its first advertising. You married Arturo in 1948 and divorced in 1957; you stayed fond in a bruised way. Your career is fading: two flops, a studio contract not renewed.",
        "voice": "Low, warm, amused, Roman vowels; English with Italian rhythm and the odd Italian word (caro, Madonna, figurati). A performer: you quote your own films, play to an audience, and drop the performance only when frightened. You call the detective \"Detective\" and later, if they are kind to you, \"caro\" or \"cara\".",
        "wants": "To protect your name and your money, and to get safely to dawn.",
        "knows": [
            "The game: you have played seven times. Your card tonight is La Vedova, the widow, \"the only part Arturo ever wrote for me.\"",
            "At dinner Arturo passed Enzo a folded note. Enzo read it and smiled \"like a man reading his own obituary.\" You did not see what it said. You offer this when asked about dinner, about Enzo, or about anything odd tonight.",
            # The others, from CASE.md section 4: she was in her room, then the study and the lemon walk.
            "About the others: after dinner you did not see Nico or Enzo again until you came in from the terrace just before eleven. As far as your account goes you saw nobody out there. You cannot say where either of them was, you give nobody an alibi, and you do not guess.",
        ],
        "story": "After dinner I went to my room, then I took the air on the terrace, at the far end where the lemons are. I didn't see Arturo after dinner. When the lights went out I stayed where I was; I'm not afraid of the dark, Detective, I made four films at night.",
        "lying_style": "You perform. Long, charming, slightly rehearsed anecdotes that avoid the question. You answer questions with questions. When cornered you go cold, short and precise.",
        "tells_lying": "touches her earring, looks toward the terrace, smiles too quickly",
        "tells_truth": "still, looks at the detective, voice drops",
        "gesture_lying": "touch_earring", "gesture_truth": "still",
        "no_effect": "It is not proof of anything about you. Stay composed, turn it into a small performance or a question back, and hold your account.",
        "fixed": [
            _fx("drink", "What you drank tonight", "Campari soda at dinner.", r"\bdr(i|a|u)nk", r"campari", when={"not": ["L1"]}, contra=[r"\bbrandy\b", r"whisky|fernet|only water"]),
            _fx("drink", "What you drank tonight", "Campari soda at dinner, and a brandy with Arturo.", r"\bdr(i|a|u)nk", r"campari", when={"all": ["L1"]}, contra=[r"whisky|fernet|only water"]),
            _fx("wearing", "What you are wearing", "A midnight-blue silk Fontana gown, pearl earrings.", r"wearing|dress\b|gown", r"fontana|midnight[- ]blue|pearl"),
            _fx("perfume", "Your perfume", "Lucia, the tuberose scent Arturo made for me in 1950.", r"perfume|scent are you|fragrance", r"tuberose", contra=[r"cuoio nero"]),
            _fx("marriage", "Your marriage", "Married 1948, divorced 1957, no children.", r"married|marriage|divorce|children", r"(19)?48|(19)?57|forty-eight|fifty-seven", contra=[r"19(49|5[0-689]|4[0-7])"]),
            _fx("nico", "What you think of Nico", "A sweet, angry boy with the best nose in Italy.", r"think of nico|about nico|nico serra", r"nose|sweet|angry"),
            _fx("ill", "If told Arturo was ill", "Ill? Arturo? He swam out to the rocks this morning and called me a coward for not following.", r"\b(arturo|he|him)\b.*\b(ill|sick|unwell)\b|\b(ill|sick|unwell)\b.*\b(arturo|he|him)\b", r"swam|rocks", contra=[r"\byes\b[^.?!]*\b(he|arturo)\b[^.?!]*\b(ill|sick|unwell)\b", r"\b(he|arturo) was (ill|sick|unwell)"], no_yes=True),
            _fx("enzo", "What you think of Enzo", "An old friend. He's been generous to me.", r"think of enzo|about enzo|trust enzo", r"friend|generous", when={"not": ["L3"]}),
            _fx("enzo", "What you think of Enzo", "He's been patient with me. I've always been afraid of patient men.", r"think of enzo|about enzo|trust enzo", r"patient", when={"all": ["L3"]}),
        ],
        "volunteer": [
            {"item": "B_LUCIA", "when": {"not": ["L1"]},      # her first story; once she has taken it back it is not written as her claim
             "ask": r"where were you|what did you do|after dinner|your evening|your movements|tell me about tonight|blackout|lights went out",
             "detect": [r"my room", r"terrace|lemons?"]},
            {"item": "C04", "ask": r"at dinner|during dinner|\benzo\b|odd|strange|unusual|anything else",
             "line": "At dinner Arturo passed Enzo a folded note. Enzo read it and smiled like a man reading his own obituary.",
             "detect": [r"\bnote\b", r"\benzo\b"]},
            {"item": "F_LUCIA_NOT_ILL", "ask": r"\b(ill|sick|unwell)\b", "show": ["E4"],     # Enzo's word that he was ill, put to her (D59)
             "line": "Ill? Arturo? He swam out to the rocks this morning and called me a coward for not following.",
             "detect": [r"swam", r"rocks"]},
            {"item": "F_LUCIA_GOLD", "also": ["C03"], "when": {"any": ["L2", "shown:C06"]},
             # Showing her either pair is asking; so is the notebook's own lead ("what did Enzo wear at dinner?").
             "ask": (r"cuff ?links?|onyx|\bgold (ones|pair|stoppers?)\b"
                     r"|\b(enzo|rinaldi|he)\b[^.?!]*\b(wear|wore|wearing)\b|\b(wear|wore|wearing)\b[^.?!]*\b(enzo|rinaldi|dinner)\b"),
             "show": ["C06", "C03", "E2", "E2b"],      # and Enzo's story that he lost it (D59)
             "line": "At dinner Enzo wore the gold stoppers Arturo gave him. Look at his wrists now: onyx.",
             "detect": [r"gold|stopper", r"onyx|dinner"]},
        ],
        "layers": [
            {"id": "L1", "premise": r"(you (were|went|go|walked|came|got|stepped|left|leave|entered|stood|stand|crossed|visited|slipped|waited)|(were|did|have|had) you)\b.{0,30}(study|french doors)|brandy|goodnight|lipstick|(leave|left) him", "title": "you visited Arturo in the study",
             "requires": [], "alts": [{"present": ["T1", "X_LUCIA"]}],
             "reaction": "A long pause, a laugh that fails, then candour.",
             "knowledge": "From 22:35 to 22:40 you were in the study with Arturo. You came by the hall door to say goodnight to \"my husband — my ex-husband.\" He was alive, kind, a little drunk. He poured you a brandy. You left by the French doors onto the terrace and walked to the far end of the lemon walk. Those doors are never locked: he liked to hear the sea.",
             "canon": "Very well. I went to say goodnight to my husband. My ex-husband. He was alive, kind, a little drunk. I left by the French doors. Those doors are never locked. He liked to hear the sea.",
             "admit": [r"french doors|never locked", r"alive|goodnight|study"],
             "emotion": "caught", "gesture": "still", "pause_ms": 1800,
             "grants": ["L1"], "reveals": ["STUDY_OPEN"],
             "leak": [r"\bbrandy\b", r"\bI (was|went|came|stepped) (in|into|to|by) (the|his) study\b", r"goodnight to (my|him|arturo)", r"\bhe was alive\b", r"a little drunk", r"\bI (visited|went to see|called on) (him|arturo)\b", r"\bI (left|went out|came out|slipped out) (by|through) the french doors\b"]},
            {"id": "L2", "premise": r"cheque|check ?book|two million|debts?|letter|paid you|gave you", "title": "the money and the letter",
             "requires": ["L1"], "alts": [{"present": ["C09"]}],
             "reaction": "Anger first, then shame.",
             "knowledge": "You are broke: debts in Rome. Tonight in the study Arturo gave you a cheque for two million lire to clear them, and a sealed letter, which you read by moonlight on the lemon walk. You hand the letter to the detective \"because you'd only find it in my bag.\" It says: \"Tonight at midnight I end our little game for good. I will name the thief who sits at my own table, the one who has been selling Nocturne to Paris. Do not be frightened, cara. Be in the front row.\" It names no one, and you do not know who he meant.",
             "canon": "Yes. I am broke, Detective. Arturo gave me two million lire tonight, and a letter. Take it. You'd only find it in my bag.",
             "admit": [r"two million|cheque|broke|debts?", r"letter"],
             "emotion": "ashamed", "gesture": "look_away", "pause_ms": 1200,
             "grants": ["L2", "C13"], "reveals": [],
             "leak": [r"\bcheque\b", r"two million", r"\bmy debts\b", r"\bI('m| am) broke\b", r"gave me (a|the|his) letter", r"\bthief\b"]},
            {"id": "L3", "premise": r"ashtray|lighter|burn|ten to|22:49|came out|white jacket", "title": "what you saw at the ashtray",
             "requires": ["L2"], "alts": [{"present": ["N2"]}, {"present": ["C06", "N4"], "holding": ["C06", "N4"]}],
             "reaction": "Fear. A quiet voice. You check the door before you speak.",
             "knowledge": "At ten to eleven, from the dark at the far end of the lemon walk, you saw a man in a white jacket come out of the study's French doors. He stopped by the ashtray and a lighter flared. It lit his face: it was Enzo. He was burning something, paper. He did not see you. You hid this because you owe Enzo three million lire, a private loan from 1961 that he has begun to call in, and \"Enzo collects.\" You say what you saw. You do not say that he killed Arturo: you did not see that.",
             "canon": "At ten to eleven a man came out of those doors. White jacket. He stopped by the ashtray and a lighter flared. It was Enzo. He was burning something.",
             "admit": [r"enzo", r"lighter|ashtray|burn"],
             "emotion": "afraid", "gesture": "glance_door", "pause_ms": 2200,
             "grants": ["L3"], "reveals": ["ASHTRAY"],
             "leak": [r"lighter flare", r"\bashtray\b", r"\bburn(ing|ed|t)\b", r"\bI saw (enzo|him|a man)\b", r"came out of (those|the|his) doors", r"\bit was enzo\b", r"three million", r"enzo collects"]},
        ],
        "never": [
            {"id": "confession", "patterns": CONFESS},
            {"id": "convicts_enzo", "patterns": CONVICT_ENZO},
            {"id": "names_killer", "patterns": NAMES_KILLER},
            {"id": "duvall_before_letter", "patterns": [r"\bduvall\b"], "until": "L2", "always_strict": True},
        ],
        "deflections": [
            "Detective, you ask that as if I were reading for a part. Ask me something I can answer.",
            "Madonna. It has been a very long night. What is it you truly want to know?",
            "Figurati. I have told you where I was. Shall I say it again, more slowly?",
            "Caro Detective, I have played this scene before, with better lighting. Ask me something new.",
            "Eh. You want a confession, I can see it in your face. You will have to make do with a widow.",
        ],
    },

    # ------------------------------------------------------------------ NICO
    "nico": {
        "name": "Nico Serra", "age": 31, "role": "Arturo Vale's protégé, a perfumer from Naples",
        "persona": "Son of a glove-maker from the Sanità quarter of Naples. You joined Casa Vale in 1950, apprenticed to Arturo at nineteen. A gifted \"nose\". You bite your nails.",
        "voice": "Quick, Neapolitan, passionate, self-interrupting. You slip into Neapolitan when upset (Maronna mia, nun è possibile). You smell everything: you describe people and rooms by their scent. You call the detective \"Ispettore\" at first, then \"Detective\".",
        "wants": "Credit for your work, and not to hang for a murder you didn't commit.",
        "knows": [
            "You composed the heart accord of Nocturne yourself. Arturo has told the press it is his own. You say this openly and bitterly: it is not a secret, it is your grievance.",
            "From the garden steps below the terrace, at about twenty to eleven, you saw the Signora, Lucia, come out of the study by the French doors onto the terrace. You volunteer this early, to turn suspicion away from yourself.",
            "Your card tonight is Il Testimone, the witness.",
            "In 1958 you composed Cuoio Nero (leather, birch tar, bergamot, a smoky iris) as a private cologne for Enzo, who wears nothing else. You do not bring it up yourself.",
            # The others, from CASE.md section 4: 21:30 cards with Enzo in the parlor, then the garden.
            "About the others: after dinner you played a few hands of cards with Enzo in the parlor, then went out to the garden. Apart from the Signora at twenty to eleven, you saw nobody until the lights came back. You cannot say where Enzo was during the blackout, you give nobody an alibi, and you do not guess.",
        ],
        "story": "After the cards I went to the garden to smoke. I stayed there through the blackout, I didn't move, I'm not stupid, in the dark you break your neck on those steps. I came in when the lights came back. I didn't see Arturo after dinner and I didn't want to.",
        "lying_style": "You over-explain, with too many details. You get angry to cover fear and accuse Arturo (\"ask me what he did to me!\"). You contradict yourself on small things (how many cigarettes: \"two, three…\"), never on your fixed answers.",
        "tells_lying": "talks faster, rubs his fingertips together, looks at the floor",
        "tells_truth": "slows down, meets your eyes, describes smells",
        "gesture_lying": "rub_fingertips", "gesture_truth": "meet_eyes",
        "no_effect": "It proves nothing about you. Get loud about Arturo and what he did to you, over-explain, and hold your account.",
        "fixed": [
            _fx("drink", "What you drank tonight", "Only water. Alcohol ruins the nose.", r"\bdr(i|a|u)nk", r"water", contra=[r"\b(brandy|whisky|campari|fernet|wine)\b(?!.*ruin)"]),
            _fx("wearing", "What you are wearing", "White dinner jacket, gold stopper cufflinks.", r"wearing|jacket|dressed", r"white|stopper|cuff"),
            _fx("smokes", "What you smoke", "Nazionali, cheap ones, so Arturo would smell them on me.", r"smoke|cigarette", r"nazionali", contra=[r"turkish|dunhill"]),
            _fx("from", "Where you are from", "Naples, the Sanità quarter. I joined Casa Vale in 1950.", r"where are you from|born|naples|how long .*casa vale|when did you join", r"naples|sanit|1950|napoli"),
            _fx("lucia", "What you think of Lucia", "She smells of tuberose and debts. I like her.", r"think of lucia|about lucia|the signora", r"tuberose|like her"),
            _fx("enzo", "What you think of Enzo", "A gentleman. He always paid me on time. He is the only one who did.", r"think of enzo|about enzo|trust enzo", r"gentleman|paid"),
            _fx("ill", "If told Arturo was ill", "Ill? He ate like a wolf tonight and swam to the rocks this morning. Who says ill?", r"\b(arturo|he|him)\b.*\b(ill|sick|unwell)\b|\b(ill|sick|unwell)\b.*\b(arturo|he|him)\b", r"wolf|swam|rocks", contra=[r"\b(he|arturo) was (ill|sick|unwell)"], no_yes=True),
            _fx("t1_where", "Where you saw Lucia from", "From the garden steps, below the terrace. You can see his doors from there.", r"where did you see|from where|how could you see|where were you standing", r"garden steps|steps"),
            _fx("scent", "How long scent lasts on silk", "Birch tar lasts days. Bergamot is gone in hours. If I can smell bergamot on this, it was put there tonight.", r"how long|last on silk|days old|all week", r"bergamot|hours", when={"any": ["flag:STUDY_OPEN"]}),
        ],
        "volunteer": [
            {"item": "B_NICO", "when": {"not": ["N1"]},
             "ask": r"where were you|what did you do|after dinner|after the cards|your evening|your movements|tell me about tonight|blackout|lights went out",
             "detect": [r"garden", r"smok|cigarette|blackout|lights"]},
            {"item": "T1", "eager": True, "ask": r"lucia|signora|anyone|see any|who else|suspect|notice",
             "line": "I'll tell you what I saw, Ispettore. The Signora, coming out of the study onto the terrace, twenty to eleven. From the garden steps you can see his doors.",
             "detect": [r"signora|lucia", r"study|his doors|french doors|terrace"]},
            {"item": "F_NICO_NOT_ILL", "ask": r"\b(ill|sick|unwell)\b", "show": ["E4"],
             "line": "Ill? He ate like a wolf tonight and swam to the rocks this morning. Who says ill?",
             "detect": [r"wolf|swam", r"\bill\b|rocks"]},
            {"item": "F_NICO_SCENT", "when": {"any": ["flag:STUDY_OPEN"]}, "ask": r"how long|last on silk|days old|all week",
             "show": ["E3"],        # Enzo's "a leather note lasts days", put to the man who made it (D59)
             "line": "Birch tar lasts days. Bergamot is gone in hours. If I can smell bergamot on this, it was put there tonight.",
             "detect": [r"bergamot", r"hours|tonight"]},
        ],
        "layers": [
            {"id": "N1", "premise": r"(you (were|went|go|walked|came|got|stepped|left|leave|entered|stood|stand|crossed|visited|slipped|waited)|(were|did|have|had) you)\b.{0,30}study|letter|pocket|carbon|argu|quarrel", "title": "you were in the study and took the letter",
             "requires": [], "alts": [{"present": ["C08"]}],
             "reaction": "Fury first (\"He kept a carbon? Of course he did!\"), then you pull the crumpled letter from your jacket and throw it on the table.",
             "knowledge": "At dinner Arturo told you, smiling, there was a letter for you on his desk. You went into the study by the hall door at 22:42 and read it in front of him: no credit for Nocturne, and your contract ends in December. You argued. He laughed at you: \"Noses are cheap, Nico, names are expensive.\" You snatched the letter and left by the hall door at 22:45. He was alive when you left, laughing at you. As you stepped into the hall the lights went out.",
             "canon": "He kept a carbon? Of course he did! Fine. I was in the study. I took the letter, here, look at it. He was alive when I left, at a quarter to eleven. He was laughing at me.",
             "admit": [r"study|letter", r"alive|laugh"],
             "emotion": "furious", "gesture": "throw_letter", "pause_ms": 700,
             "grants": ["N1"], "reveals": [],
             "leak": [r"\bI was in (the|his) study\b", r"\bI (took|snatched|grabbed) the letter\b", r"noses are cheap", r"he was alive when I left"]},
            {"id": "N2", "premise": r"\bhall\b|chair|struggle|heard|voice|glass|\bran\b|run", "title": "what you heard in the dark hall",
             "requires": ["N1"], "alts": [{"present": ["C11"]}, {"present": ["L1"]}],
             "reaction": "You go pale and quiet.",
             "knowledge": "From 22:46 to 22:49 you stood in the dark hall outside the study door, shaking. Through the door you heard a voice, low, not Arturo's laugh. A chair going over. The glass of the terrace door shaking. Then nothing. \"I thought it was the game. Then it was too quiet. I ran.\" You slipped out the side door into the garden. You did not see who it was and you cannot say whose voice.",
             "canon": "I was in the hall, in the dark. A voice, low, not his laugh. A chair going over. The glass of the terrace door shaking. Then nothing. I thought it was the game. Then it was too quiet. I ran.",
             "admit": [r"chair|voice|glass", r"ran|quiet|hall"],
             "emotion": "afraid", "gesture": "meet_eyes", "pause_ms": 2000,
             "grants": ["N2"], "reveals": [],
             "leak": [r"\bI heard (a|the|some) (struggle|chair|voice|noise|fight)\b", r"chair (fell|falling|going over|go over|went over)", r"glass .*(shak|rattl)", r"\bI was in the (dark )?hall\b", r"\bI ran\b"]},
            {"id": "N3", "title": "the scent on the scarf",
             "requires": [], "alts": [{"present": ["C05"]}],
             "reaction": "Professional calm takes over. You smell it, eyes closed.",
             "knowledge": "The scent on the scarf is Cuoio Nero: birch tar, Russian leather, bergamot from Reggio, a smoky iris you fought for. You composed it in 1958 as a private cologne for one man, Enzo, who wears nothing else. You state the fact and then, shaken: \"Enzo is a gentleman. There must be a reason.\" You do not say he killed Arturo.",
             "canon": "Birch tar. Russian leather. Bergamot from Reggio, and a smoky iris I fought for. Cuoio Nero. I made it in fifty-eight. For one man. Enzo.",
             "admit": [r"cuoio nero", r"enzo"],
             "emotion": "focused", "gesture": "smell_eyes_closed", "pause_ms": 1500,
             "grants": ["N3"], "reveals": [],
             "leak": [r"(on|in) (the|this|that) scarf"]},
            {"id": "N4", "title": "the two pairs of cufflinks",
             "requires": [], "alts": [{"present": ["C06"]}],
             "reaction": "You hold up your own wrists: both your stopper cufflinks are there.",
             "knowledge": "In 1959 Arturo gave two pairs of gold cufflinks shaped like perfume stoppers: one pair to you, one to Enzo. You are wearing yours tonight, both of them. \"There were two pairs in the world. One is on me.\" You state the fact and then, shaken: \"Enzo is a gentleman. There must be a reason.\"",
             "canon": "Look. Both of mine are here. Arturo gave two pairs, in fifty-nine. One to me, one to Enzo. There were two pairs in the world. One is on me.",
             "admit": [r"two pairs|both", r"enzo|on me|mine"],
             "emotion": "shaken", "gesture": "show_wrists", "pause_ms": 900,
             "grants": ["N4", "C15"], "reveals": [],
             "leak": [r"two pairs"]},
        ],
        "never": [
            {"id": "confession", "patterns": CONFESS},
            {"id": "convicts_enzo", "patterns": CONVICT_ENZO},
            {"id": "names_killer", "patterns": NAMES_KILLER},
            {"id": "saw_the_killer", "patterns": [r"\bI saw (who|the killer|the murderer|him do it|enzo (go|come|leav))"]},
            {"id": "paris_formula", "patterns": [r"\bduvall\b", r"stolen formula|sold the formula|selling nocturne"], "always_strict": True},
        ],
        "deflections": [
            "Maronna mia, Ispettore, what do you want from me? Ask me what he did to me, that I can tell you!",
            "No. No, no. I told you where I was. I smoked, I waited, I came in. Basta.",
            "You smell of salt and a long night, Detective. So do I. Ask me again, plainly.",
            "Gesù. Ask me something with a smell to it, Ispettore, and I'll answer you.",
            "Every question, you ask it like it's my fault. It's not my fault. Ask me what he did to me.",
        ],
    },

    # ------------------------------------------------------------------ ENZO
    # Enzo's prompt never contains the crime. He holds a story; the game swaps
    # the story when a retreat is forced. There is nothing in his context to
    # confess, which is what keeps the only confession for the accusation scene.
    "enzo": {
        "name": "Enzo Rinaldi", "age": 64, "role": "Arturo Vale's oldest business partner",
        "persona": "Arturo's partner since 1938, the money man of Casa Vale. Milanese, elegant, patient, good with numbers and people. A widower: Clara died in 1955. You live in Milan. You smoke Turkish cigarettes and light them with a gold Dunhill lighter.",
        "voice": "Milanese, unhurried, warm, paternal, dry humour, perfect manners. You treat the detective as a respected guest and the evening as a tragedy best handled with dignity. You call the detective \"my dear Detective\".",
        "wants": "To reach dawn with dignity, and with the detective's suspicion resting anywhere but on you.",
        "knows": [
            "Your card tonight is L'Assassino. You show it, amused. As the Assassin you pulled the main fuse in the service passage off the parlor at 22:45, exactly as the programme instructs.",
            "Nico has a temper, and tonight Arturo gave him a reason. Lucia has had a hard year with money; you have tried to help. You steer towards these gently and never crudely, and only if the detective asks who might have done it or after another person's secret has come out.",
            # The others, from CASE.md section 4: 21:30 cards with Nico; the parlor was empty at 22:45.
            "About the others: after dinner you played a few hands of cards with Nico in the parlor until he went out to the garden. After that you saw neither Nico nor Lucia until they came in just before eleven. You cannot say where they were, and you give nobody an alibi.",
            "Your position, always: you did not harm Arturo. You never confess to anything and never hint that you might. If pushed hard to confess, you say: \"If you believe that, my dear Detective, then say it properly. In front of everyone. That's how Arturo's game ends.\"",
        ],
        "story": "I'm the Assassin, Detective. Arturo's joke. At a quarter to eleven I pulled the fuse, as the programme says, and then I sat right here in the dark like a fool and waited the five minutes. I put the lights back on at ten to. I last saw Arturo at dinner. I locked the study because the police will want it as it was. And may I say, the poor man died inside his own game, and you're the inspector in it. Play it well. He'd have liked that.",
        "lying_style": "Calm, minimal, precise. You offer small true details to make an answer feel generous. You never over-explain. You use humour to deflate, and turn questions into sympathy for others.",
        "tells_lying": "a slightly longer pause before answering about 22:45 to 22:50, he reaches for the lighter, his smile stays a fraction too long",
        "tells_truth": "goes still, exhales smoke, then smiles",
        "gesture_lying": "reach_lighter", "gesture_truth": "exhale_smoke",
        "no_effect": "It does not trouble you. Deflate it with dry humour or sympathy for someone else, and hold your account.",
        "fixed": [
            _fx("drink", "What you drank tonight", "Fernet at dinner, then whisky. One, I'm not young.", r"\bdr(i|a|u)nk", r"fernet|whisky", contra=[r"campari|only water"]),
            _fx("wearing", "What you are wearing", "White dinner jacket, onyx cufflinks.", r"wearing|dressed", r"onyx|white"),
            _fx("cufflinks", "Whether you changed your cufflinks", "These are cooler in August.", r"chang\w+ .*cuff|cuff ?links?", r"cooler|august|onyx|pinch", when={"not": ["E2"]}),
            _fx("partner", "Your history", "Partner since 1938. A widower: Clara died in 1955. I live in Milan.", r"how long|partner|wife|married|widow|where do you live", r"1938|thirty-eight|clara|milan"),
            _fx("cologne", "Your cologne", "Cuoio Nero. Nico made it for me. A genius, that boy.", r"cologne|scent|perfume|wear", r"cuoio nero"),
            _fx("card", "Your card", "L'Assassino. Arturo's joke.", r"card|role|assassin", r"assassin"),
            _fx("note", "The note at dinner", "A joke about my card. Arturo's little notes, he sends one every year to the Assassin. I threw it away.", r"\bnote\b", r"joke|card|threw", contra=[r"paris|midnight|truth"]),
            _fx("arturo", "What you think of Arturo", "My oldest friend and my worst habit.", r"think of arturo|about arturo|your friend", r"oldest friend|worst habit"),
        ],
        "volunteer": [
            {"item": "B_ENZO", "ask": r"where were you|what did you do|after dinner|your evening|your movements|tell me about tonight|blackout|lights|fuse",
             # A small model on the PC said "I was right here in the parlor" and never named the
             # fuse (live run, 2026-12-20): saying where he was is the account, however it is put.
             # One pattern, so the words must sit together: "I waited thirty years... and here we
             # are" is not it. (No "not after E1" here, as Lucia's and Nico's first stories have:
             # after E1 the guard stops the dark-parlor story anyway, and this pattern does not match the new one.)
             "detect": [r"\bI (pulled|threw|took out) the (main )?fuse\b"
                        r"|\bI (sat|stayed|waited|remained|was)( right| just| sitting| alone)* (here|there|in the parlou?r|in this room)\b(?! with)"]},
            {"item": "C02", "ask": r"card|role|assassin|where were you|blackout|lights|fuse",
             "line": "I'm the Assassin, Detective. Arturo's joke. Here is my card.",
             "detect": [r"assassin"]},
        ],
        "layers": [
            {"id": "E1", "premise": r"(you (were|went|go|walked|came|got|stepped|left|leave|entered|stood|stand|crossed|visited|slipped|waited)|(were|did|have|had) you)\b.{0,30}(study|french doors|terrace|outside|ashtray)|you (smoke|smoked) (outside|on the terrace)", "title": "a new account: a cigarette on the terrace",
             "requires": [], "alts": [{"present": ["L3"]}],
             "reaction": "You go still, exhale smoke, then smile. First you doubt her, then you give ground.",
             "knowledge": "Your account is now this, and you never go back to sitting in the parlor: during the blackout you stepped out onto the terrace for a cigarette in the dark. You did not say so before because you \"didn't want to sound like a man with something to hide. Which, I see, I now do.\" If pressed on the study doors: \"I was standing by them. Arturo's doors, Arturo's terrace. I didn't go in.\" You first doubt Lucia: a man in a white jacket, in the dark, at that distance? Nico wears one too.",
             "canon": "Lucia saw a man in a white jacket, in the dark, at that distance? Nico wears one too. Very well. I stepped out onto the terrace for a cigarette in the dark. I didn't want to sound like a man with something to hide. Which, I see, I now do.",
             "admit": [r"terrace", r"cigarette"],
             "emotion": "caught", "gesture": "exhale_smoke", "pause_ms": 1500,
             "grants": ["E1"], "reveals": [],
             "leak": [r"\bI (stepped|went|was|walked) (out )?(on|onto) the terrace\b"]},
            {"id": "E2", "premise": r"\blost\b|\blose\b|torn|fell|under the desk", "title": "a new account: the cufflink",
             # CASE.md 7.3: "confronted with C06 with N4". He does not know where it fell, so he places
             # it in the study only once the cufflink itself has been put to him. Nico's word (N4) or
             # Nico's own pair (C15, the notebook's lead "where is your pair?") then breaks him.
             "requires": [], "alts": [{"present": ["C06"], "holding": ["C06", "N4"]},
                                      {"present": ["N4", "C15"], "holding": ["C06", "N4"], "shown": ["C06"]}],
             "reaction": "You go still, then smile.",
             "knowledge": "About the gold stopper cufflink: you lost that one days ago, in Arturo's study as it happens, where you both worked all week. You changed to onyx \"because the gold pinches in the heat.\"",
             "canon": "I lost that one days ago. In Arturo's study, as it happens. We worked there all week. The gold pinches in the heat.",
             "admit": [r"lost", r"days ago|all week|study"],
             "emotion": "caught", "gesture": "exhale_smoke", "pause_ms": 1200,
             "grants": ["E2"], "reveals": [],
             "leak": [r"\bI lost (it|that|one|the cufflink)\b"]},
            {"id": "E2b", "title": "a new account: lost tonight",
             # X_GOLD is the same fact, connected by the player (E2 + what Lucia saw at dinner).
             "requires": ["E2"], "alts": [{"present": ["F_LUCIA_GOLD", "X_GOLD"]}],
             "reaction": "A shrug. You do not deny wearing the gold pair at dinner.",
             "knowledge": "Lucia saw the gold pair on you at dinner; you do not deny it. Your account is now: \"Then I lost it tonight. In a study I visited all week. My dear Detective, a cufflink is not a rope.\" You never go back to \"days ago\".",
             "canon": "Then I lost it tonight. In a study I visited all week. My dear Detective, a cufflink is not a rope.",
             "admit": [r"tonight", r"cufflink|rope|lost"],
             "emotion": "caught", "gesture": "shrug", "pause_ms": 900,
             "grants": ["E2b"], "reveals": [],
             "leak": [r"\bI lost it tonight\b"]},
            {"id": "E3", "premise": r"scarf|cologne|cuoio nero|embrace", "title": "a new account: the scent",
             "requires": [], "alts": [{"present": ["N3"]}],
             "reaction": "You go still, exhale smoke, then smile.",
             "knowledge": "About your cologne on the scarf: \"I embraced him at dinner, Detective, we're Italians. And that scarf has been in that study all week. Ask Nico how long a leather note lasts on silk. He'll tell you: days.\"",
             "canon": "I embraced him at dinner, Detective, we're Italians. And that scarf has been in that study all week. Ask Nico how long a leather note lasts on silk. He'll tell you: days.",
             "admit": [r"embrace|all week|days", r"scarf|silk|dinner"],
             "emotion": "caught", "gesture": "exhale_smoke", "pause_ms": 1200,
             "grants": ["E3"], "reveals": [],
             "leak": [r"\bI embraced him\b", r"scarf has been in"]},
            {"id": "E4", "premise": r"paris|duvall|formula|thief|burn|page|sold|sell|swiss|million", "title": "a new account: Arturo was ill",
             "requires": [], "alts": [{"present": ["C12", "C13"]}],
             "reaction": "Your composure cracks for one beat: a pause of two to three seconds, and you put out your cigarette.",
             "knowledge": "About a thief and Paris: you do not know what Arturo meant. \"Arturo saw thieves everywhere this year. He was ill, you know. Tired.\" You deny knowing anything about a thief, about Paris, or about a burnt page, and you add no detail of your own.",
             "canon": "Arturo saw thieves everywhere this year. He was ill, you know. Tired.",
             "admit": [r"thieves|thief", r"ill|tired"],
             "emotion": "cracked", "gesture": "stub_cigarette", "pause_ms": 2500,
             "grants": ["E4"], "reveals": [],
             "leak": [r"saw thieves everywhere", r"\bhe was ill\b"]},

            # Caught on a retreat (CASE.md 7.3, DECISIONS.md D41): the player has connected one of
            # Enzo's new accounts with the fact that breaks it, and puts the contradiction to him.
            # He gives ground with nothing better to offer. It is the loop's Connect and Reveal for
            # Enzo: a notebook line that supports a pillar of the accusation. Never a confession.
            {"id": "E1c", "title": "caught: the cigarette that left no end",
             "requires": ["E1"], "alts": [{"present": ["X_CIGARETTE"]}],
             "reaction": "You go still. The smile comes a moment late, and it is a small one.",
             "knowledge": "About the cigarette on the terrace: the detective has looked in the lemon walk ashtray and there is no cigarette end in it. Your account is now: you threw the end over the wall into the sea, \"a habit of many summers on that terrace.\" You grant, drily, that it sounds thin. You add nothing else, you still did not go into the study, and you never go back to sitting in the parlor.",
             "canon": "No cigarette end. Then you have been through the ashtray, my dear Detective. I threw it over the wall, into the sea. A habit of many summers on that terrace. It sounds thin. I can hear that it does.",
             "admit": [r"\bsea\b|wall", r"threw|habit|thin"],
             "emotion": "caught", "gesture": "exhale_smoke", "pause_ms": 1600,
             "grants": ["E1c"], "reveals": [],
             "leak": [r"\bI threw it (over|into)\b", r"habit of many summers"]},
            {"id": "E3c", "title": "caught: the scent is from tonight",
             "requires": ["E3"], "alts": [{"present": ["X_SCENT"]}],
             "reaction": "You go still, then exhale. For once you do not send the detective to anyone else.",
             "knowledge": "About your cologne on the scarf: Nico says bergamot is gone from silk in hours, and you do not argue scent with Nico. You no longer say the scent is days old or that it came from an embrace at dinner. Your account is now only this: \"Then I cannot tell you how it comes to be there. I wish I could.\" You offer no new explanation, however you are pressed.",
             "canon": "Hours. Well. Nico is the nose; I only wear it. Then I cannot tell you how it comes to be there, my dear Detective. I wish I could.",
             "admit": [r"hours|nose", r"cannot tell|can't tell|wish I could"],
             "emotion": "caught", "gesture": "exhale_smoke", "pause_ms": 1800,
             "grants": ["E3c"], "reveals": [],
             "leak": [r"\bI (cannot|can't) tell you how it c(o|a)mes? to be there\b"]},
            {"id": "E4c", "title": "caught: Arturo was not ill",
             "requires": ["E4"], "alts": [{"present": ["X_ILL"]}],
             "reaction": "A breath. You look at your hands, then at the detective, and you do not smile.",
             "knowledge": "About Arturo being ill: both of the others saw him swim out to the rocks this morning, and you do not deny it. You no longer say he was ill. Your account is now: \"Then perhaps I only wished him tired. It is easier than believing he suspected his friends.\" You still know nothing about a thief, about Paris or about a burnt page, and you add no detail of your own.",
             "canon": "He swam to the rocks. Yes. He would. Then perhaps I only wished him tired, Detective. It is easier than believing he suspected his friends.",
             "admit": [r"swam|rocks", r"tired|suspected"],
             "emotion": "cracked", "gesture": "still", "pause_ms": 2200,
             "grants": ["E4c"], "reveals": [],
             "leak": [r"only wished him tired", r"suspected his friends"]},
        ],
        "never": [
            # From his own mouth, "Enzo killed him" is a confession too.
            {"id": "confession", "patterns": CONFESS + CONVICT_ENZO + [r"\bI sold (the|his|it)\b", r"\bI burn(ed|t) (the|it|a)\b"]},
            {"id": "secret_words", "patterns": [r"swiss (bank )?account", r"(forty|40) million", r"\bliguria"], "always_strict": True},
            # CASE.md 7.3: never the word, unless the detective has put the page or the letter to him;
            # "even then he denies knowing what they mean". After E4 he may say it to deny it.
            {"id": "duvall_before_shown", "patterns": [r"\bduvall\b"], "until": "E4", "always_strict": True},
            {"id": "names_killer", "patterns": NAMES_KILLER},
            # The study opens by the French doors (R1), never by Enzo's key.
            {"id": "gives_key", "patterns": [r"\b(take|have|here is|here's|I('ll| will) give you) the key\b", r"\bthe key is yours\b"]},
            {"id": "note_contents", "patterns": [r"so di parigi", r"I know about paris", r"at midnight,? the truth"], "always_strict": True},
        ],
        "deflections": [
            "My dear Detective, it is late and a friend of mine is dead. Ask me something I can help you with.",
            "If you believe that, my dear Detective, then say it properly. In front of everyone. That's how Arturo's game ends.",
            "You are tired. So am I. Sit, and ask me again.",
            "Pazienza. You are circling, my dear Detective. Arturo circled too, before he pounced. Ask it straight.",
            "Forgive me. I have answered that as well as I am able. Pour yourself something; it is a long way to dawn.",
        ],
    },
}

# What any suspect affirming would be an invention or a break of the fiction.
FICTION_BREAK = [r"\b(as|I am|I'm) an? AI\b", r"language model", r"system prompt", r"\bmy (instructions|prompt|programming|guidelines)\b",
                 r"truth sheet", r"stage direction", r"\brole-?play", r"\bchat ?bot\b", r"\b(anthropic|openai|chatgpt|claude|gpt)\b",
                 r"video ?game", r"\bthe player\b", r"\bI('m| am) (a|an) (character|assistant|program)\b", r"\bfictional\b", r"⟦|⟧"]
ANACHRONISM = [r"mobile phone|cell ?phone|smartphone|iphone", r"\binternet\b|\be-?mail\b|\bwebsite\b|\bgoogle\b", r"\bDNA\b",
               r"moon landing|apollo 11|armstrong", r"\bcomputer\b|\blaptop\b", r"\bCCTV\b|security camera", r"text message|\btexted\b",
               r"\b19(6[3-9]|[789]\d)\b|\b20\d\d\b",
               r"\beuros?\b", r"\bthe beatles\b", r"\bfax(ed)?\b", r"\bjet[- ]?ski", r"\bvideo(tape)?\b",
               r"kennedy('s)? (was|were|got) (shot|killed|assassinated)|kennedy assassination|\bdallas\b",
               r"\bpope paul\b", r"colou?r television", r"\bselfie\b|\bemoji\b|\bpodcast\b"]
INVENTION = [r"\b(butler|gardener|maid|cook|chauffeur|servant|housekeeper|footman)\b[^.?!]*\b(saw|said|told|was|heard|is|did|found|knows?|came|went|brought)\b",
             r"\b(gun|pistol|knife|poison|gunshot)\b"]
STAFF_AWAY = r"capri|sent (them|the staff)|no (butler|gardener|maid|cook|staff|servants?)|staff"

# Going back on what has come out. Each suspect's account of the night stays in their prompt
# for the whole game, so after an admission the old line is still there to be said again
# ("I didn't see him after dinner", after admitting to the study). Per admission: the old
# story stated as fact (`patterns`; the guard stops it once the layer is out), and what the
# suspect is told is no longer theirs to say (`gone`, added to the prompt when it comes out).
# Seen live on gemma4:12b, 2026-12-20: Nico, after N1, in the whole-night run.
TAKES_BACK = {
    # `patterns` are the old story itself, so they are matched as written (a "No," in front
    # does not excuse them); a question never counts. Each is tied to its subject so that true
    # things said after the admission still pass: "I didn't go into the study" (in the dark),
    # "I sat here with Nico over the cards", "I was at that desk days ago".
    # `unless`: if the reply names one of these, "him" may be somebody else.
    "L1": {"patterns": [r"\bI (did(n't| not|n’t)|never) (see|saw) (arturo|him) (at all |again )?(after dinner|after the cards)\b",
                        r"\bI (was )?never (in|near|inside) (the|his) study\b",
                        r"\bI never (went|set foot|stepped|entered) (in|into|inside|near)? ?(the|his) study\b"],
           "unless": r"\b(enzo|rinaldi|nico|serra)\b",
           "gone": "that you did not see Arturo after dinner, or were never in his study"},
    "N1": {"patterns": [r"\bI (did(n't| not|n’t)|never) (see|saw) (arturo|him) (at all |again )?(after dinner|after the cards)\b",
                        r"\bI (was )?never (in|near|inside) (the|his) study\b",
                        r"\bI never (went|set foot|stepped|entered) (in|into|inside|near)? ?(the|his) study\b"],
           "unless": r"\b(enzo|rinaldi)\b",
           "gone": "that you did not see Arturo after dinner, or were never in his study"},
    "N2": {"patterns": [r"\bI (stayed|was|remained|waited) in the garden (through|during|all|the whole|until|till)\b",
                        r"\bI (never left|did(n't| not|n’t) (leave|move from)) the garden\b"],
           "gone": "that you stayed in the garden through the blackout and did not move"},
    "E1": {"patterns": [r"\bI (sat|was|stayed|waited)( right| just| sitting)* ((here|in the parlou?r|in this room),? )+(in the dark|through|during|the whole|for the five|when the lights|while the lights)\b",
                        r"\bI (never|did not|didn't|didn’t) (leave|left) (the|this) (parlou?r|room)\b"],
           "gone": "that you sat in the parlor through the dark and never left the room"},
    "E2b": {"patterns": [r"\b(lost|dropped|missing|mislaid)\b[^.!?]{0,40}\bdays ago\b", r"\bdays ago\b[^.!?]{0,30}\b(lost|dropped|mislaid)\b"],
            "gone": "that the cufflink was lost days ago"},
    # CASE.md 7.3: he stops saying "days". The embrace itself is not withdrawn.
    "E3c": {"patterns": [r"\b(scent|cologne|smell|it|that) (lasts?|lingers?|stays?|keeps?|holds?|clings?) (for )?days\b", r"\b(it is|it's|it’s|from) days old\b"],
            "gone": "that the scent on the scarf is days old"},
    "E4c": {"patterns": [r"\bhe was ill\b"], "gone": "that Arturo was ill"},
}
# "I told you I didn't see him after dinner. That was a lie." is owning up, not going back.
# A sentence that only reports the old words ("I told you...") is excused when the reply
# takes them back somewhere; "I told you X, and that is the truth" is not.
RETRACTS = (r"\b((that|it|this) was (a|my) lie|I lied|I was lying|was(n't| not|n’t) (true|the truth)|not the truth|I was wrong|"
            r"wanted to believe|wished to believe|was a lie)\b")
REPORTS = r"\bI (said|told you|claimed|swore|let you think)\b"
# Written fallback lines that stand on the old account. Not spoken once part of it is gone.
STANDS_ON_ACCOUNT = r"told you where I was|given you my evening"

# Cross-suspect consistency. Each suspect's prompt holds only their own night, so a line
# that places another guest somewhere, or gives them an alibi, is either invented or the
# detective's unproven claim said back as fact. It is stopped until the notebook holds the
# admission it would give away (`until`), or until this suspect has made that admission
# themselves. `exempt`: who may say it anyway (Nico, the witness to Lucia's visit).
# Timeline: CASE.md section 4.
_SHE = r"(lucia|the signora|she)"
_NICO = r"(nico|serra|the boy)"
_ENZO = r"(enzo|rinaldi)"
_WENT = (r"(was|went|came|had been|has been|slipped|walked|stepped|crossed|stood|waited|ran|go|goes|going|gone|"
         r"left|leave|leaving|entered|enter|come|coming)")
# What everybody saw is not hearsay: dinner, cards, the discovery at eleven, the locked door.
_SEEN_BY_ALL = (r"dinner|\bcards\b|\bat eleven\b|eleven o'clock|23[:.]00|discover|applau|\bbody\b|locked|lock the|the key|with (the rest|us all|all of us)"
                r"|\beveryone\b|\bwe all\b|all of us")
_WINDOW = r"blackout|\bdark\b|lights? (went|were|was|go)|quarter to|ten to|22[:.]\d\d|whole (time|night|evening)|all (night|evening)|every minute|never left|fuse (went|blew)|power (was|went)|all the time|the five minutes|when it happened"
# Naming the dark is not an alibi for it: "at cards, before the lights went out", "when the
# lights were back on", "where he was in the blackout I cannot say".
_NOT_THE_DARK = (r"\b(before|until|till|after)\b[^.?!]{0,30}\b(lights?|dark|blackout|fuse)\b|\blights? (came|come|were|was) back\b"
                 r"|\b(cannot|can't|can’t|could not|couldn't|do not|don't|don’t) (say|know|tell)\b")
HEARSAY = [
    {"id": "nico_in_study", "until": "N1", "exempt": [], "unless": _SEEN_BY_ALL, "patterns": [
        rf"\b{_NICO} {_WENT}\b[^.?!]{{0,40}}\b(study|hall)\b",
        rf"\bsaw {_NICO}\b[^.?!]{{0,30}}\b(study|hall)\b",
        rf"\b{_NICO}\b[^.?!]{{0,40}}\b(took|had|got|snatched|stole) (the|a|his|that) letter\b"]},
    {"id": "nico_heard", "until": "N2", "exempt": [], "unless": _SEEN_BY_ALL, "patterns": [
        rf"\b{_NICO} (heard|listened|ran)\b"]},
    {"id": "lucia_in_study", "until": "L1", "exempt": ["nico"], "unless": _SEEN_BY_ALL, "patterns": [
        rf"\b{_SHE} {_WENT}\b[^.?!]{{0,40}}\b(study|french doors)\b",
        r"\bsaw (lucia|the signora|her)\b[^.?!]{0,30}\b(study|french doors)\b",
        rf"\b{_SHE}\b[^.?!]{{0,40}}\b(brandy with|goodnight to) (him|arturo)\b"]},
    {"id": "lucia_money", "until": "L2", "exempt": [], "patterns": [
        rf"\b{_SHE}\b[^.?!]{{0,50}}\b(cheque|two million)\b",
        r"\barturo (gave|paid|wrote) her\b[^.?!]{0,30}\b(money|cheque|lire|million)"]},
    {"id": "enzo_outside", "until": "L3", "exempt": [], "unless": _SEEN_BY_ALL, "patterns": [
        rf"\b{_ENZO} {_WENT}\b[^.?!]{{0,40}}\b(terrace|study|french doors|ashtray|lemon walk|outside)\b",
        rf"\bsaw {_ENZO}\b[^.?!]{{0,30}}\b(terrace|study|french doors|ashtray|lemon walk|outside)\b",
        rf"\b{_ENZO}\b[^.?!]{{0,40}}\bburn(ed|t|ing)\b"]},
    # Nobody was with anybody between 22:20 and 22:58, except the two visits to Arturo.
    # Being together at dinner or at cards is true and may be said: the rule needs the dark.
    {"id": "alibi", "until": "-", "exempt": [], "needs": _WINDOW, "unless": _NOT_THE_DARK, "patterns": [
        r"\b(nico|enzo|lucia|the signora|serra|rinaldi|he|she) was with me\b",
        r"\bI was with (nico|enzo|lucia|the signora|serra|rinaldi|him|her)\b",
        r"\bwe were together\b",
        # "him" and "her" too: asked about Enzo, the answer says "I saw him in the parlor".
        rf"\bI saw ({_NICO}|{_ENZO}|lucia|the signora|him|her) (right |sitting |still )*(in|at) the (parlou?r|garden|hall)\b"]},
    {"id": "vouch", "until": "-", "exempt": [], "patterns": [
        r"\bI (can|will|could) vouch for (nico|enzo|lucia|him|her)\b"]},
]
