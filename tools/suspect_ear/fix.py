"""Tidies what the recogniser heard before it becomes the detective's line.

Three jobs. Throw away the things a speech model writes when it heard nothing ("Thank you.",
"[BLANK_AUDIO]"). Put right the names of this case, which no general model spells: the rules
that decide what a question is about read these words. And say whether there is a line at all.
"""
from __future__ import annotations

import re

# Written by Whisper models over silence, breath or a hum. Dropped only when little voice was heard.
PHANTOMS = {"", "you", "thank you", "thanks", "thank you very much", "thanks for watching", "bye", "bye bye",
            "okay", "ok", "oh", "so", "hmm", "mm", "uh", "um", "i'm sorry", "the end"}
NOISE = re.compile(r"\[[^\]]*\]|\([^)]*\)|♪+|\*[^*]*\*|//+|[\"“”]")

# What the model writes -> the name as the case spells it. Whole words only, any case. Kept to
# spellings that are not English words of their own; "veil" and "Sarah" are put right only
# straight after a first name or a title, where they can be nothing else.
_SPELL = {
    "Lucia": r"lucy a|lu(?:ch|sh|tch|s|z|ts)[ei]+a|loo(?:ch|sh|c|s)[ei]+a|lu[ck]ia|lutia",
    "Nico": r"ni[ck]{1,2}o|nee[ck]o|neko|nikko",
    "Enzo": r"en[sz]o|endzo|n-?zo",
    "Arturo": r"art[ou]*ro|arthuro|arch[ei]ro|artero",
    "Rinaldi": r"r[ieo]n+[ao]ld[iyo]|reynaldi",
    "Capri": r"capr[iy]|ca ?pree|kapri",
    "Cuoio Nero": r"c(?:u|w)o[iy]o nero|quoio nero|coyo nero|kwoyo nero|qu[a-z]+[ -](?:o[ -])?n[ie]ro",
    "Casa Vale": r"casa ?vel+e?|cas+a val+[aeiy]+",
    "Notturna": r"not+urn[ao]|nocturna",
}
_RULES = [(re.compile(r"\b(?:%s)\b" % pattern, re.I), name) for name, pattern in _SPELL.items()]
_AFTER = [      # (the word before, what was written, the name)
    (r"Arturo|Lucia|Signora?|Mrs?\.?|Casa|Cassa|Costa", r"veil|vail|valley|valet|vall?[aeiy]+|vale", "Vale"),
    (r"Nico", r"sarah?|sierra|serr?ah?|sera", "Serra"),
    (r"se[nñ]or|senior|sin your|seen your|signor", r"Rinaldi", "Rinaldi"),
]
_AFTER = [(re.compile(r"\b(%s) (?:%s)\b" % (before, wrong), re.I), name) for before, wrong, name in _AFTER]


def names(text: str) -> str:
    for rule, name in _RULES:
        text = rule.sub(name, text)
    for rule, name in _AFTER:
        text = rule.sub(lambda m, name=name: _BEFORE.get(m.group(1).lower(), m.group(1)) + " " + name, text)
    return text


_BEFORE = {"cassa": "Casa", "costa": "Casa", "señor": "Signor", "senor": "Signor", "senior": "Signor",
           "sin your": "Signor", "seen your": "Signor"}
_NUMBERS = "one two three four five six seven eight nine ten eleven twelve".split()
_CLOCK = re.compile(r"\b(to|past|at|about|around|before|after|until|till|by) (1[0-2]|[1-9])\b(?![:.,]?\d)", re.I)


def times(text: str) -> str:
    """"a quarter to 11" as it was said: "a quarter to eleven". The suspects speak of the night's hours in words."""
    return _CLOCK.sub(lambda m: m.group(1) + " " + _NUMBERS[int(m.group(2)) - 1], text)


def tidy(text: str, voiced_ms: int = 10000) -> str:
    """The line to use, or "" if there is nothing worth sending."""
    text = " ".join(NOISE.sub(" ", text or "").split())
    text = re.sub(r" +([?.!,;:])", r"\1", text)
    bare = re.sub(r"[^a-z' ]+", "", text.lower()).strip()
    if not re.search(r"[A-Za-z]", text):
        return ""
    if voiced_ms < 900 and bare in PHANTOMS:        # a breath, read as a courtesy
        return ""
    return times(names(text))
