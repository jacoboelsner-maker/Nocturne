"""Spoken play: the detective talks to the suspects through a headset (DECISIONS.md D48).

The recogniser lives in tools/suspect_ear (another package). It hands the engine the
words it heard and a small note about how they were said:

    engine.turn("lucia", "where were you at a quarter to eleven", heard={
        "source": "voice",        # "typed", or no note at all: nothing here applies
        "confidence": 0.8,        # 0..1, a rough guess at how well the words were caught
        "partial": False,         # the line was cut off (the key let go mid-word)
        "tone": "pressing",       # calm | pressing | shouting | quiet | hesitant
        "interrupted": True,      # the detective began while the suspect was still talking
        "heard_chars": 41,        # ... and this much of the suspect's reply had been voiced
        "silence_ms": 9000})      # with no words at all: the detective has said nothing this long

What this module decides, with no model in it:

  repair      names and times a recogniser gets wrong ("Enso", "10:45"), and the question
              mark it leaves out. The guard tells a question from a claim by that mark.
  unheard     a line that was not caught is never answered. The suspect asks for it
              again, from the page. Nothing is learned, no time passes.
  direction   how each suspect takes a raised voice, a quiet one, being cut off.

Three rules hold all of it:

  1. Tone changes manner and nothing else. It never moves pressure, composure, a tell
     or what unlocks. A secret still comes out only for evidence the notebook holds.
  2. Nothing is a lie detector. How a suspect takes shouting, silence or a mumbled line
     depends on who they are, never on what they hide or what was asked: every line and
     note below is the same before and after any admission, for the guilty and the rest.
  3. Nothing that cannot be taken back happens on words that may have been mis-heard.
     A line the recogniser was unsure of that would break a suspect is asked for again,
     and an accusation is always read back and confirmed aloud.

Every written line here is spoken before anything has come out, so it holds no secret;
tests/test_spoken.py runs each one through the guard.
"""
from __future__ import annotations

import re

from . import case_data as case

TONES = ("calm", "pressing", "shouting", "quiet", "hesitant")
# The recogniser's confidence is a rough estimate (it has no real score), so only two
# wide bands are read: below LOW nothing is answered; below UNSURE the suspect is told
# they did not catch every word, and nothing irreversible happens.
LOW, UNSURE = 0.35, 0.6
SILENCE_MS = 6000       # a shorter silence is only a breath
SILENCE_LINES = 3       # after this many unanswered silences in a row, the suspect waits too


UNKNOWN = {"source": "unknown"}     # a note id nobody knows: the line counts as typed, but it was meant as speech


def take(heard):
    """For the doors: turn the id the game sent into the recogniser's note, before the night's lock
    is taken (the recogniser has a lock of its own). A note that is already a dict passes through."""
    if not isinstance(heard, str):
        return heard
    if not heard:
        return None
    try:
        from tools import suspect_ear
        note = suspect_ear.take(heard)
    except Exception:                   # no recogniser in this build
        note = None
    return note if isinstance(note, dict) else dict(UNKNOWN)


def read(heard) -> dict | None:
    """The note as the engine uses it, or None when the line was typed. Anything from
    outside is cleaned: unknown fields dropped, numbers clamped, a bad tone is calm."""
    if isinstance(heard, str):              # the game can only send an id (Blueprints build no JSON)
        heard = take(heard)
    if not isinstance(heard, dict) or heard.get("source") != "voice":
        return None

    def num(key, lo, hi):
        v = heard.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
            return None
        return max(lo, min(hi, v))

    chars, silence = num("heard_chars", 0, 100000), num("silence_ms", 0, 3600000)
    return {"source": "voice",
            "confidence": num("confidence", 0.0, 1.0),
            "partial": heard.get("partial") is True,
            "tone": heard.get("tone") if heard.get("tone") in TONES else "calm",
            "interrupted": heard.get("interrupted") is True,
            "heard_chars": None if chars is None else int(chars),
            "silence_ms": None if silence is None else int(silence)}


# ------------------------------------------------------------------ what was said
# How a recogniser spells the names of the case. Only spellings that are no English word
# a detective would say here on purpose.
_NAMES = [
    (r"\b(lou ?chia|loo ?chee ?ah?|luchia|lutia|lucy ?a|lucca)\b", "Lucia"),
    (r"\b(enso|en zo|endzo|enzoh|henzo)\b", "Enzo"),
    (r"\b(niko|nikko|nicco|neeko|nee ?co|nicko)\b", "Nico"),
    (r"\b(arthuro|arturro|are ?turo|artoro|artouro)\b", "Arturo"),
    (r"\b(rinaldy|renaldi|reynaldi|ranaldi|rinaldie)\b", "Rinaldi"),
    (r"\b(Nico|Signor|Mister|Mr\.?) (sera|sarah|cerra|sara)\b", r"\1 Serra"),
    (r"\b(Arturo|Lucia|Signora|Signor|Mister|Mr\.?|Mrs\.?) (vail|veil|vayle|vael)\b", r"\1 Vale"),
    (r"\b(du ?val|duvalle|do ?vall?|de ?vall?)\b", "Duvall"),
    (r"\b(quoio|kwoyo|coio|coyo|quoyo|cuoyo|kwoio|cuoio) ?(nero|narrow|neru)\b", "Cuoio Nero"),
    (r"\b(nocturn|knock ?turn|nocturne)\b", "Nocturne"),
    (r"\b(the )?(la )?(vedova|vedeva|ved ?over)\b", "La Vedova"),
]
# The night's times, as a recogniser writes them, put back the way the suspects say them.
_TIMES = [
    (r"\b(10|22)[:. ]?45\b( ?p\.?m\.?)?|\bten forty[- ]five\b|\b(a )?quarter (of|till?|before) eleven\b", "a quarter to eleven"),
    (r"\b(10|22)[:. ]?40\b( ?p\.?m\.?)?|\bten forty\b(?![- ]?(one|two|three|four|six|seven|eight|nine))", "twenty to eleven"),
    (r"\b(10|22)[:. ]?50\b( ?p\.?m\.?)?|\bten fifty\b(?![- ]?(one|two|three|four|five|six|seven|eight|nine))", "ten to eleven"),
    (r"\b(10|22)[:. ]?49\b( ?p\.?m\.?)?|\bten forty[- ]nine\b", "22:49"),
    (r"\b(11|23)[:. ]00\b( ?p\.?m\.?)?", "eleven o'clock"),
]
_AUX = (r"(?:did|do|does|didn't|don't|doesn't|were|was|weren't|wasn't|are|is|isn't|aren't|have|has|had|haven't|hasn't"
        r"|hadn't|can|can't|could|couldn't|would|wouldn't|will|won't|shall|should|may|might)")
_LEAD = r"^(?:(?:and|but|so|now|then|well|tell me|signora|signor|detective|lucia|nico|enzo)[, ]+)*"
# A question opens with an auxiliary ("were you..."), or with a question word that an auxiliary follows
# at once ("where were you", "how long did", "which card did"). A question word alone is not enough:
# "when the lights went out you crossed the terrace" is a claim, and the guard must read it as one.
_ASKS = re.compile(
    _LEAD + r"(?:" + _AUX + r"\b"
    r"|(?:who|whom|what|where|when|why|how|which|whose) " + _AUX + r"\b"
    r"|(?:how (?:long|many|much|often|far|soon|late)|(?:what|which|whose) \w+) " + _AUX + r"\b"
    r"|(?:who|whom|what|where|when|why|how|which|whose)\W*$"
    r"|who (?!is it that)\w+ )", re.I)
# "You were in the study weren't you": the guard knows a tag question by its comma and its mark.
_TAIL = re.compile(r",?\s+((?:weren't|wasn't|didn't|haven't|hadn't|isn't|aren't|don't|won't|did|were|was|had) (?:you|it|he|she))\?*$", re.I)


def repair(text: str, marks: bool = True) -> str:
    """The heard line, with the case's names and times put right and, with `marks`, its end
    mark put back. Only for speech. It adds no word the detective did not say, and it never
    makes a claim read as a question: when in doubt the line ends in a full stop."""
    text = " ".join(text.replace("’", "'").split())
    for pattern, to in _NAMES + _TIMES:
        text = re.sub(pattern, to, text, flags=re.I)
    if not marks or not text:
        return text
    if _TAIL.search(text) and not _ASKS.search(text):       # also where the recogniser gave the mark and no comma
        return _TAIL.sub(r", \1?", text)
    if text[-1] in ".!?…\"”":
        return text
    return text + ("?" if _ASKS.search(text) else ".")


_HESITATION = set("um umm uh uhh er erm ah hm hmm mm".split())


def unheard(text: str, heard: dict) -> str | None:
    """Why this line cannot be answered, or None if it can.
    "nothing": no words. "unclear": the recogniser could not make it out.
    "fragment": a start with no end ("So, um, you"). A short real prompt ("And then?",
    "So?") is none of these."""
    words = re.findall(r"[a-zàèéìòù']+", text.lower())
    if not words:
        return "nothing"
    if heard.get("confidence") is not None and heard["confidence"] < LOW:
        return "unclear"
    if len(words) <= 4 and any(w in _HESITATION for w in words):
        return "fragment"
    if heard.get("partial") and len(words) < 3:
        return "fragment"
    return None


def unsure(heard: dict) -> bool:
    """Caught, but not well enough to hang anything that cannot be taken back on it."""
    return bool(heard.get("partial")) or (heard.get("confidence") is not None and heard["confidence"] < UNSURE)


# ------------------------------------------------------------------ the written lines
# Said from the page, with no model: when a line was not caught, when it trailed off, and
# when the detective says nothing at all. Chosen in turn, never by what was asked.
SAY_AGAIN = {
    "lucia": ["Again, Detective, and to the back row this time. I did not catch it.",
              "That clock is loud tonight. Say it once more?",
              "You swallowed the line, Detective. Once more."],
    "nico": ["What? Say it again, Ispettore, I didn't hear.",
             "Uè, you are talking into your collar. Again?",
             "I didn't catch that. Say it plainly."],
    "enzo": ["Forgive me, my dear Detective, I did not catch that. Once more?",
             "My hearing is sixty-four years old. Would you say that again?",
             "Pazienza. The shutters are loud tonight. Again, if you would."],
}
GO_ON = {
    "lucia": ["You began a sentence, Detective. I am waiting for the end of it.",
              "Well? Go on."],
    "nico": ["And? Finish it, Ispettore. You start and you stop.",
             "Go on, go on. Say the rest."],
    "enzo": ["Take your time, my dear Detective. You were saying?",
             "Please, finish the thought. I am in no hurry."],
}
SILENCE = {
    "lucia": ["You are very quiet, Detective. In my trade that is called a close-up.",
              "Shall I ask the questions, then? You look as if you have one.",
              "Take your time. I am here until dawn, it seems."],
    "nico": ["Well? Ask me. Don't just stand there looking at me.",
             "Ispettore, the silence, I don't like it. Say something.",
             "So. Look at me, then. I am still here."],
    "enzo": ["Take your time, my dear Detective. The night is long enough.",
             "A silence is a fair question too. But it is one I cannot answer.",
             "When you are ready."],
}
LINES = {"nothing": SAY_AGAIN, "unclear": SAY_AGAIN, "fragment": GO_ON, "silence": SILENCE}


def line(suspect: str, reason: str, n: int) -> str:
    lines = LINES[reason][suspect]
    return lines[n % len(lines)]


# ------------------------------------------------------------------ tone
# How each suspect takes the detective's voice. Manner only, and the same whatever was asked.
TONE_PLAY = {
    "shouting": {
        "lucia": "The detective is shouting. You do not shout back. You go cool and a little grand, as with a director who has lost his temper, and you answer shorter.",
        "nico": "The detective is shouting. You shout back, fast, a word of Neapolitan in it. Noise does not frighten you.",
        "enzo": "The detective has raised their voice. You lower yours. Courteous, unhurried, a little sorry for them."},
    "pressing": {
        "lucia": "The detective is pressing, hard and fast. You slow down on purpose and make them wait for it.",
        "nico": "The detective is pressing, hard and fast. You bristle and answer faster still.",
        "enzo": "The detective is pressing, hard and fast. You do not hurry. A breath of smoke first."},
    "quiet": {
        "lucia": "The detective is speaking quietly. You match it: lower, closer, a scene for two.",
        "nico": "The detective is speaking quietly. It takes some of the noise out of you; you answer lower.",
        "enzo": "The detective is speaking quietly. You answer as quietly, as one does in a house with a dead man in it."},
    "hesitant": {
        "lucia": "The detective sounds unsure of the question. You notice, kindly amused, and may say so.",
        "nico": "The detective sounds unsure. You have no patience for it: tell them to ask it straight.",
        "enzo": "The detective sounds unsure. You are patient and put them at their ease."},
}
TONE_ONLY = "Their tone changes your manner and nothing else. It is not evidence: your account, and what has come out, stand exactly as they are."
CUT_IN = {
    "lucia": "The detective cut in while you were still speaking. You dislike a stepped-on line and let it show for a moment, then answer what was asked.",
    "nico": "The detective cut in while you were still speaking. You say so, sharply, then answer what was asked.",
    "enzo": "The detective cut in while you were still speaking. You yield at once, with a small courtesy, and answer what was asked.",
}
# A raised voice is met by a face, too. Only where no written beat (an admission, a tell) has the face already.
# Lucia has none: her cold face is the one she wears when caught, and shouting must not put it on.
TONE_FACE = {"shouting": {"nico": "angry", "enzo": "calm"}}


def direction(suspect: str, heard: dict) -> list[str]:
    """This turn's lines for the stage direction."""
    out = []
    if heard.get("interrupted"):
        out.append(CUT_IN[suspect] + " Do not go back to finish the old sentence.")
    if heard["tone"] != "calm":
        out.append(TONE_PLAY[heard["tone"]][suspect] + " " + TONE_ONLY)
    if unsure(heard):
        out.append("You did not catch every word. If the meaning is plain, answer it. If it is not, say you did not "
                   "follow and ask what they meant; do not guess at a question about tonight.")
    return out


def face(suspect: str, heard: dict) -> dict:
    emotion = TONE_FACE.get(heard["tone"], {}).get(suspect)
    return {"emotion": emotion} if emotion else {}


def trim(reply: str, chars: int | None) -> str:
    """What the detective actually heard of a reply they cut into: whole sentences up to
    `chars`, or the first words and a dash if not even one sentence was out."""
    from .guard import sentences
    if chars is None or chars >= len(reply):
        return reply
    kept, used = [], 0
    for s in sentences(reply):
        if used + len(s) > chars:
            break
        kept.append(s)
        used += len(s) + 1
    if kept:
        return " ".join(kept)
    head = reply[:chars]
    if reply[chars:chars + 1].isalnum():        # stopped inside a word: that word was not heard
        head = head.rsplit(" ", 1)[0] if " " in head else ""
    head = head.rstrip(",;: ")
    return (head + "…") if head else "…"


# ------------------------------------------------------------------ the accusation, aloud
# Who is accused was a button, so that the wrong name could never be argued into a win. Said
# aloud it is still one name, read back and confirmed before it counts.
_WHO = {
    "lucia": r"lucia(?: vale)?|(?:signora|mrs\.?|miss|madame) vale|(?:the|his) (?:ex[- ]?wife|widow|actress|film star|signora)",
    "nico": r"nico(?: serra)?|(?:signor |mister |mr\.? )?serra|(?:the|his) (?:prot[eé]g[eé]|perfumer|apprentice|boy)",
    "enzo": r"enzo(?: rinaldi)?|(?:signor |mister |mr\.? )?rinaldi|(?:the|his) (?:business )?partner",
}
_YOU = r"(?:you,? )?"
# Plain acts of naming. Once a name has been given, only these may change it.
_STRONG = [r"\b(?:accus\w+|nam(?:e|ing)|arrest\w*|charg\w+)\s+" + _YOU + r"(?P<who>{w})\b",
           r"\b(?:killer|murderer|strangler|guilty (?:one|party)) (?:is|was)\s+" + _YOU + r"(?P<who>{w})\b"]
# Ways of saying it that reasoning can look like ("it was Lucia who saw him"): a first name only.
_WEAK = [r"\b(?:it was|it is|it's)\s+" + _YOU + r"(?P<who>{w})\b(?! (?:who|that|whose|and|saw|heard|told|said))",
         r"(?<!not )\b(?P<who>{w})\b,? (?:killed|murdered|strangled|did it|is the (?:killer|murderer)|is guilty|is your (?:killer|murderer))"]
_NAMING = _STRONG + _WEAK
_YES = re.compile(r"\W*(yes|yeah|i do|yes,? i do|i am sure|i'm sure|yes,? i am sure|yes,? i'm sure|that's right|that is right"
                  r"|correct|say it|yes,? say it|sì|si)\W*", re.I)
_NO = re.compile(r"\W*(no|not yet|no,? not yet|wait|no,? wait|stop|hold on|never mind|cancel|not now|i do not|i don't)\W*", re.I)
WHY_WORDS = 12          # fewer words of reasoning than this, and the game asks for the how, when and why first


def names_in(text: str) -> list[str]:
    return [s for s, w in _WHO.items() if re.search(r"\b(?:" + w + r")\b", text, re.I)]


def accused_in(text: str, lone: bool = True, strong: bool = False) -> list[str]:
    """Who the spoken accusation names as the killer. A name inside the reasoning ("Lucia saw
    him") is not an accusation, so a naming phrase wins; with none, a single name will do
    (`lone`; not once a name has been given). `strong`: only a plain act of naming ("I accuse",
    "the killer is"). An empty list, or two names: the game must ask."""
    patterns = _STRONG if strong else _NAMING
    named = [s for s, w in _WHO.items() if any(re.search(p.format(w=w), text, re.I) for p in patterns)]
    return named or (names_in(text) if lone and not strong and len(names_in(text)) == 1 else [])


def yes_no(text: str) -> str | None:
    """A yes or a no only when it is the whole of what was said. "I am not sure", "Say it
    again" and "Yes, and another thing" are none of them."""
    if _NO.fullmatch(text):
        return "no"
    return "yes" if _YES.fullmatch(text) else None


def reasoning_words(text: str) -> int:
    """How much was said beyond the name itself."""
    for p in _NAMING:
        for w in _WHO.values():
            text = re.sub(p.format(w=w), " ", text, flags=re.I)
    return len(re.findall(r"[A-Za-zàèéìòù']+", text))


def ui(key: str, **fields) -> str:
    """A fixed line of the game's own text (data/story/ui_text.json), filled in."""
    try:
        from tools import story
        return story.load("ui_text")["strings"][key].format(**fields)
    except (ImportError, OSError, ValueError, KeyError, IndexError):
        return ""


def name_of(suspect: str) -> str:
    return case.SUSPECTS[suspect]["name"]
