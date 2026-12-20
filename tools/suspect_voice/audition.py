"""Render the suspects' audition lines so a person can listen and choose.

    python -m tools.suspect_voice.audition --out auditions

Nobody has heard these voices. For each suspect this writes the three audition
lines of the casting brief (calm, caught or evasive, cracking) in each accent
setting, as .wav files, with an index.md saying what to listen for. Change
tools/suspect_voice/casting.py to match what sounds right, and run it again.
"""
from __future__ import annotations

import argparse
import os

from ..suspect_brain import voice as bible
from . import casting, tts

VARIANTS = {"cast": None, "plain": "none", "light": "tap_r", "strong": "tap_r+open_a+tense_i+stop_th"}


SEAM_LINES = {"lucia": ["Arturo retired to prepare to die, as he does every year, and one does not disturb an artist before his big scene.",
                        "Seven summers I have played detective at this table."],
              "nico": ["The whole time, I told you.", "She smells of tuberose and debts."],
              "enzo": ["Here, in this chair, in the dark, feeling rather a fool.", "My oldest friend and my worst habit."]}


def seams(args) -> None:
    """The same opening sentence three ways: whole, cut at its first comma (what the game
    does), and cut before a joining word (text.PHRASE_CUT, off until this has been heard)."""
    from ..suspect_brain import voice as bible  # noqa: F401
    from . import text as words
    from .tts.base import Clip
    voice = tts.make("kokoro", **({"model_dir": args.model_dir} if args.model_dir else {}))
    voice.warm()
    index = ["# Joins", "", "Each line three ways. If `comma` sounds as good as `whole`, the default is right. "
             "If `phrase` also does, set `PHRASE_CUT = True` in `tools/suspect_voice/text.py`.", ""]
    for suspect, lines in SEAM_LINES.items():
        for n, line in enumerate(lines):
            for name, phrase_cut, cut in (("whole", False, False), ("comma", False, True), ("phrase", True, True)):
                words.PHRASE_CUT = phrase_cut
                pieces = words.chunks(line, first=cut)
                words.PHRASE_CUT = False
                clips = [voice.say(piece, suspect, "calm") for piece in pieces]
                quiet = bytes(2 * int(clips[0].rate * 0.06))             # the 60 ms the game leaves at a join
                joined = Clip(quiet.join(c.pcm for c in clips), clips[0].rate)
                fname = f"seam-{suspect}-{n + 1}-{name}.wav"
                with open(os.path.join(args.out, fname), "wb") as f:
                    f.write(joined.wav())
                index.append(f"- `{fname}`: {' | '.join(pieces)}")
    with open(os.path.join(args.out, "seams.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(index) + "\n")
    print("\n".join(index))


def toast_lines() -> list[tuple[str, str]]:
    """Arturo's lines in the opening, from the story data: [(beat id, text)]."""
    from .. import story
    return [(b["id"], b["text"]) for b in story.scene("OPENING") if b.get("speaker") == "arturo"]


def toast(args, voice=None) -> list[str]:
    """Arturo's toast, one file a line, named by its beat so the opening can play them in order."""
    voice = voice or tts.make("kokoro", **({"model_dir": args.model_dir} if args.model_dir else {}))
    voice.warm()
    index, files = ["# Arturo's toast", "",
                    "The only time Arturo is heard: three lines over black at the start (DECISIONS.md D36). Listen for a "
                    "host enjoying himself, older and bigger than Enzo, and clearly not Enzo. The setting is `HEARD` in "
                    "`tools/suspect_voice/casting.py`.", ""], []
    for beat, said in toast_lines():
        clip = voice.say(said, "arturo", "calm")
        fname = f"arturo-{beat}.wav"
        with open(os.path.join(args.out, fname), "wb") as f:
            f.write(clip.wav())
        files.append(fname)
        index.append(f"- `{fname}` ({clip.seconds:.1f} s): {said}")
    with open(os.path.join(args.out, "toast.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(index) + "\n")
    print("\n".join(index))
    return files


def main():
    ap = argparse.ArgumentParser(description="Render audition lines for the suspects' voices.")
    ap.add_argument("--out", default="auditions")
    ap.add_argument("--model-dir", default=None)
    ap.add_argument("--variants", default="cast,plain", help="comma list of: " + ", ".join(VARIANTS))
    ap.add_argument("--seams", action="store_true", help="render opening sentences whole and cut, to hear the joins")
    ap.add_argument("--toast", action="store_true", help="render Arturo's three lines over black (the only time he is heard)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if args.seams:
        return seams(args)
    if args.toast:
        return toast(args)
    index = ["# Voice auditions", "",
             "Listen for: does each suspect sound like their brief, is the Italian accent present but never comic, "
             "and do the slow registers (caught, cracking) still sound natural. `cast` is the current setting in "
             "`tools/suspect_voice/casting.py`; `plain` is the same voice with no accent rules.", ""]
    for name in args.variants.split(","):
        voice = tts.make("kokoro", accent=VARIANTS[name], **({"model_dir": args.model_dir} if args.model_dir else {}))
        voice.warm()
        for suspect, v in bible.VOICES.items():
            brief = v["casting"]
            for i, line in enumerate(brief["lines"]):
                register, said = line
                clip = voice.say(said, suspect, register)
                fname = f"{suspect}-{i + 1}-{register}-{name}.wav"
                with open(os.path.join(args.out, fname), "wb") as f:
                    f.write(clip.wav())
                s = casting.settings(suspect, register)
                index.append(f"- `{fname}` ({clip.seconds:.1f} s, asked for {s['wpm']:.0f} words a minute): {said}")
        index.append("")
    with open(os.path.join(args.out, "index.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(index))
    print("\n".join(index))


if __name__ == "__main__":
    main()
