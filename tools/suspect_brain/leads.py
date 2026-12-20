"""The "Ask about" lines the notebook shows under an entry.

Each line names a suspect (or "anyone") and a subject. It never names a
conclusion (docs/EVIDENCE.md, rule 2). The lines for physical evidence are
copied from the table in docs/EVIDENCE.md; a contradiction points at the
person whose words it contradicts, which the entry's own text already says.
Other entries carry none. Wording is the story-audio-agent's to change.
"""
LEADS = {
    "C01": [("anyone", "Where were you at 22:45?"), ("enzo", "Who knew the schedule?")],
    "C02": [("anyone", "Which card did you draw?"), ("enzo", "Your part in the game")],
    "C03": [("lucia", "What did Enzo wear at dinner?")],
    "C05": [("nico", "What is this scent?")],
    "C06": [("nico", "Have you seen this before?"), ("lucia", "Who wore these at dinner?"), ("enzo", "Is this yours?")],
    "C07": [("lucia", "Your visit to the study")],
    "C08": [("nico", "This letter"), ("nico", "When did you last see Arturo?")],
    "C09": [("lucia", "Money from Arturo")],
    "C10": [("anyone", "What was Arturo going to say at midnight?")],
    "C11": [("nico", "Did you hear anyone at the terrace doors?"), ("lucia", "How did you leave the study?")],
    "C12": [("enzo", "Duvall, Paris"), ("lucia", "The thief at the table")],
    "C16": [("enzo", "Your cigarette on the terrace")],
    "C13": [("enzo", "The thief"), ("nico", "Was Arturo ill or afraid?")],
    "C14": [("lucia", "The lighter flare you saw")],
    "C15": [("enzo", "Where is your pair?")],
    # Readable dressing (DECISIONS.md D40): not clues, one question each.
    "D01": [("lucia", "What happened at dinner?")],
    "D02": [("lucia", "You and Arturo")],
    "D03": [("nico", "Who made Nocturne?")],
    "X_CIGARETTE": [("enzo", "Your cigarette on the terrace")],
    "X_SCENT": [("enzo", "How old the scent is")],
    "X_ILL": [("enzo", "Arturo's health")],
    "X_GOLD": [("enzo", "When you lost the cufflink")],
    "X_LUCIA": [("lucia", "Seeing Arturo after dinner")],
}

WHO = {"lucia": "Lucia", "nico": "Nico", "enzo": "Enzo", "anyone": "Anyone"}


def leads_for(item_id: str) -> list:
    """[(suspect id or "anyone", short name, subject)] for one notebook entry."""
    return [(who, WHO[who], subject) for who, subject in LEADS.get(item_id, [])]
