"""Text on its way to a voice: tidy it, find the Italian in it, cut it for speed.

Standard library only. The on-device voice turns words into sounds with its own
tools; `rough_phones` below is the stand-in for voices that do not report their
sounds (the online one, and the test voice), good enough to move a mouth.
"""
from __future__ import annotations

import re

# Italian and Neapolitan the suspects use (docs/VOICES.md), and the names of the case.
# These are spoken with Italian sounds, never read as English.
ITALIAN = [
    # phrases first, so they are taken whole
    "Maronna mia", "nun è possibile", "per carità", "si figuri", "caro mio", "La Sposa di Sabbia",
    "Notti di Taormina", "La Vedova", "Via Veneto", "La Scala",
    "caro", "cara", "Madonna", "figurati", "tesoro", "pazienza", "allora", "ecco", "basta", "Gesù",
    "mannaggia", "uè", "overo", "prego", "permette", "Ispettore", "Signora", "Signore", "Signor",
    "Cinecittà", "Sanità", "Nazionali", "Carabinieri", "Galleria", "Fernet", "lire", "sì", "esatto",
    "Lucia", "Nico", "Serra", "Enzo", "Rinaldi", "Arturo", "Capri", "Napoli", "Milano", "Clara",
    "Taormina", "Lido",
]
_ITALIAN = re.compile(r"(?<![\w’'])(" + "|".join(re.escape(w) for w in sorted(ITALIAN, key=len, reverse=True))
                      + r")(?![\w])", re.I)

_SPOKEN = [
    (re.compile(r"\[[^\]]*\]"), " "),                 # stage tags never reach the voice
    (re.compile(r"[“”]"), '"'), (re.compile(r"[‘’]"), "'"),
    (re.compile(r"\s*(—|–|--)\s*"), ", "),            # a dash is a breath
    (re.compile(r"\.{3,}|…"), "… "),
    (re.compile(r"\b(\d{1,2}):(\d{2})\b"), lambda m: _clock(int(m.group(1)), int(m.group(2)))),
    (re.compile(r"\s+"), " "),
]
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "twenty thirty forty fifty".split()


def _number(n: int) -> str:
    if n < 20:
        return _ONES[n]
    return _TENS[n // 10 - 2] + ("" if n % 10 == 0 else " " + _ONES[n % 10])


def _clock(h: int, m: int) -> str:
    """22:45 -> "a quarter to eleven", the way the suspects say times."""
    if h > 23 or m > 59:
        return f"{h} {m}"
    h12, nxt = (h % 12) or 12, ((h + 1) % 12) or 12
    if m == 0:
        return f"{_number(h12)} o'clock"
    if m == 15:
        return f"a quarter past {_number(h12)}"
    if m == 30:
        return f"half past {_number(h12)}"
    if m == 45:
        return f"a quarter to {_number(nxt)}"
    return f"{_number(m)} past {_number(h12)}" if m < 30 else f"{_number(60 - m)} to {_number(nxt)}"


def spoken(text: str) -> str:
    """The line as the voice should read it."""
    for pattern, repl in _SPOKEN:
        text = pattern.sub(repl, text)
    return text.strip()


def spans(text: str) -> list[tuple[str, str]]:
    """Cut a line into ("en", ...) and ("it", ...) pieces, in order."""
    out, at = [], 0
    for m in _ITALIAN.finditer(text):
        if m.start() > at:
            out.append(("en", text[at:m.start()]))
        out.append(("it", m.group(0)))
        at = m.end()
    if at < len(text):
        out.append(("en", text[at:]))
    return [(lang, s) for lang, s in out if s]


_CLAUSE = re.compile(r"[,;:…]\s+(?=\w)")
_SENTENCE_END = re.compile(r"[.!?][\"”')]*\s")
_JOINER = re.compile(r"\s+(?=(?:and|but|or|that|which|who|when|where|because|as|if|for|with|from|"
                     r"before|after|than|until|while)\s+\w)", re.I)
HEAD_WORDS = 2              # fewest words before a comma for it to count as a breath
PHRASE_WORDS = 3            # fewest words before a joining word
# Also cut an opening sentence that has no comma, before its first joining word ("My oldest friend |
# and my worst habit."). It shortens the wait on long openings, but the join has not been listened
# to: `audition --seams` renders examples. Off until someone has heard them.
PHRASE_CUT = False


def _first_cut(text: str, limit: int | None = None) -> int | None:
    """Where the first breath of `text` ends (an index just past it), or None."""
    found = [m.end() for m in _CLAUSE.finditer(text) if word_count(text[:m.end()]) >= HEAD_WORDS][:1]
    if PHRASE_CUT:
        found += [m.end() for m in _JOINER.finditer(text) if word_count(text[:m.start()]) >= PHRASE_WORDS][:1]
    found = [i for i in found if limit is None or i <= limit]
    return min(found) if found else None


def chunks(sentence: str, first: bool) -> list[str]:
    """Cut the opening sentence of a reply at its first breath, so there is less to
    make before the first sound. Later sentences are made while the earlier ones
    play, so they stay whole and keep their melody (but see `breaths`)."""
    cut = _first_cut(sentence) if first else None
    if cut and sentence[cut:].strip():
        return [sentence[:cut].strip(), sentence[cut:].strip()]
    return [sentence]


def breaths(piece: str) -> list[str]:
    """A piece cut once more at its first comma: used only when the piece would take
    longer to make than the audio already waiting to be played."""
    for m in _CLAUSE.finditer(piece):
        head, tail = piece[:m.end()].strip(), piece[m.end():].strip()
        if word_count(head) >= HEAD_WORDS and word_count(tail) >= HEAD_WORDS:
            return [head, tail]
    return [piece]


def opening(stream_so_far: str) -> str | None:
    """While the model is still writing: the first piece `chunks` will cut, as soon
    as it can be known. None until then. It is made into sound early, on the chance
    that the guard lets the sentence through unchanged."""
    end = _SENTENCE_END.search(stream_so_far)
    cut = _first_cut(stream_so_far, end.start() if end else None)
    if cut is None and end:
        cut = end.end()
    if cut is None:
        return None
    head = stream_so_far[:cut].strip()
    return None if "[" in head or not head else head


def word_count(text: str) -> int:
    return len(re.findall(r"[\w’']+", text))


# ---------------------------------------------------------------- rough sounds
# For a voice that does not say which sound it is making when. Letters to mouth
# shapes, not to real phonemes: a mouth only has a dozen shapes.
_DIGRAPHS = [
    ("tch", "C"), ("sch", "S"), ("igh", "A I"), ("eau", "O"), ("ough", "O"),
    ("th", "T"), ("sh", "C"), ("ch", "C"), ("ph", "F"), ("wh", "W"), ("ck", "K"), ("ng", "K"), ("qu", "K W"),
    ("gn", "D I"), ("gl", "D I"), ("zz", "D S"), ("cc", "K"), ("ss", "S"), ("ll", "D"), ("rr", "R"), ("tt", "D"),
    ("nn", "D"), ("mm", "P"), ("pp", "P"), ("bb", "P"), ("ff", "F"), ("dd", "D"),
    ("oo", "U"), ("ee", "I"), ("ea", "I"), ("ou", "A U"), ("ow", "A U"), ("oi", "O I"), ("oy", "O I"),
    ("ai", "E I"), ("ay", "E I"), ("au", "O"), ("aw", "O"), ("ie", "I"), ("ei", "E I"), ("ue", "U"), ("oa", "O"),
]
_LETTERS = {"a": "A", "à": "A", "e": "E", "è": "E", "é": "E", "i": "I", "ì": "I", "o": "O", "ò": "O", "u": "U", "ù": "U",
            "y": "I", "b": "P", "p": "P", "m": "P", "f": "F", "v": "F", "w": "W", "r": "R", "l": "D", "t": "D",
            "d": "D", "n": "D", "s": "S", "z": "S", "c": "K", "k": "K", "g": "K", "q": "K", "x": "K S", "h": "K",
            "j": "C"}
_VOWELS = set("AEIOU")
# Typical length of each mouth shape in seconds, at an ordinary pace.
_LENGTH = {"A": 0.11, "E": 0.09, "I": 0.08, "O": 0.11, "U": 0.09, "P": 0.07, "F": 0.08, "W": 0.06, "R": 0.06,
           "D": 0.055, "S": 0.08, "K": 0.06, "C": 0.09, "T": 0.07}
_PAUSE = {",": 0.16, ";": 0.22, ":": 0.22, ".": 0.30, "!": 0.30, "?": 0.30, "…": 0.40}


def rough_phones(text: str) -> list[tuple[str, float]]:
    """(shape, typical seconds) for a line; "_" is silence. Shapes are the capital
    letters `visemes.ROUGH` knows. A stressed vowel is marked with a leading "'"."""
    out: list[tuple[str, float]] = []
    for token in re.findall(r"[\w’'àèéìòùÀÈÉÌÒÙ]+|[,;:.!?…]", text):
        if token in _PAUSE:
            out.append(("_", _PAUSE[token]))
            continue
        word, i, shapes = token.lower().replace("’", "").replace("'", ""), 0, []
        if len(word) > 3 and word.endswith("e") and word[-2] not in "aeiou":
            word = word[:-1]                                    # silent e
        while i < len(word):
            for digraph, to in _DIGRAPHS:
                if word.startswith(digraph, i):
                    shapes += to.split()
                    i += len(digraph)
                    break
            else:
                shapes += _LETTERS.get(word[i], "").split()
                i += 1
        stressed = False
        for s in shapes:
            if s in _VOWELS and not stressed:                   # first vowel carries the word
                out.append(("'" + s, _LENGTH[s] * 1.25))
                stressed = True
            else:
                out.append((s, _LENGTH[s]))
    return out
