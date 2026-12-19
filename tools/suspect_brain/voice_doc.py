"""Renders docs/VOICES.md from voice.py and case_data.py, so the page people
read and the prompts the suspects run on cannot drift apart.

    python -m tools.suspect_brain.voice_doc          # rewrite docs/VOICES.md
"""
from __future__ import annotations

import re
from pathlib import Path

from . import case_data as case, voice

OUT = Path(__file__).resolve().parents[2] / "docs" / "VOICES.md"
TAGS = re.compile(r"\s*\[(emotion|gesture|clue):[^\]]*\]")


def suspect_section(suspect: str) -> str:
    s, v = case.SUSPECTS[suspect], voice.VOICES[suspect]
    c = v["casting"]
    out = [f"## {s['name']}, {s['age']}", "", v["summary"], "",
           "### How they speak", "",
           f"- **Rhythm.** {v['rhythm']}", f"- **Words.** {v['words']}", f"- **1962.** {v['idiom']}",
           f"- **Calls the detective.** {v['address']}", f"- **Never sounds.** {v['never']}",
           f"- **Faced with something from after 1962.** They are {v['puzzled']}.", "",
           "### How they lie", "",
           f"- **Style.** {s['lying_style']}",
           f"- **Tells when lying.** {s['tells_lying'].capitalize()}.",
           f"- **When telling the truth.** {s['tells_truth'].capitalize()}.", "",
           "The tell is played when the detective touches something the suspect is still lying about. "
           "The game picks these moments by rule, before the model answers, so the face can move first:", ""]
    for spot in v["sore_spots"]:
        until = f" (until {spot['until']} has come out)" if spot.get("until") else " (all night)"
        beat = "answers too quickly" if spot["pause_ms"] == 0 else f"{spot['pause_ms']} ms before answering"
        out.append(f"- Asked about {spot['about']}{until}: `{spot['gesture']}`, {beat}.")
    out += ["", "### The four registers", "",
            "| Register | The words | Face and body | The voice | Tags | Pause before speaking |", "|---|---|---|---|---|---|"]
    for name in voice.STATES:
        st = v["states"][name]
        out.append(f"| **{name.capitalize()}** | {st['voice']} | {st['body']} | {st['delivery']} | "
                   f"`{st['emotion']}`; {', '.join('`' + g + '`' for g in st['gestures'])} | {st['pause_ms']} ms |")
    out += ["", "### How each admission is played", "",
            "Shown to the model only in the turn that admission is forced.", ""]
    for layer in s["layers"]:
        reg = voice.LAYER_STATE.get(layer["id"], "cracking")
        out.append(f"- **{layer['id']}, {layer['title']}** ({reg}; `{layer['emotion']}`, `{layer['gesture']}`, "
                   f"{layer['pause_ms']} ms). {v['layer_play'][layer['id']]}")
    out += ["", "### Example exchanges", "",
            "All spoken before anything has come out. They show manner; the model is told not to repeat them.", ""]
    for e in v["examples"]:
        out += [f"> **Detective:** {e['q']}  ", f"> **{s['name'].split()[0]}** ({e['state']}): {TAGS.sub('', e['a'])}", ""]
    out += ["### When the detective puts words in their mouth", "",
            "Spoken by the game when a question takes a hidden secret for granted and the model fails to refuse it:", ""]
    out += [f"- \"{d}\"" for d in v["denials"]]
    out += ["", "### Voice-casting brief", "",
            f"- **Voice.** {c['voice']}", f"- **Accent.** {c['accent']}", f"- **Pace.** {c['pace']}",
            f"- **Type.** {c['type']}", f"- **Avoid.** {c['avoid']}", "- **Audition lines.**"]
    out += [f"  - ({state}) \"{line}\"" for state, line in c["lines"]]
    return "\n".join(out)


def render() -> str:
    head = f"""# VOICES.md — the suspects' voice bibles

**SPOILERS.** How Lucia, Nico and Enzo sound, lie and move. This page adds no fact to the case: `docs/CASE.md` section 7 is still the truth, and every line here stays inside it.

**Do not edit this page by hand.** It is rendered from `tools/suspect_brain/voice.py`, the same data the suspects' prompts are built from. Change that file, then run `python -m tools.suspect_brain.voice_doc`. A test fails if the two differ. It is written to the suspect ("you") because the suspects read the same words.

## How the game uses this

- **The prompt.** Each suspect's unchanging prompt carries their rhythm, words, 1962 idiom, the four registers and the example exchanges. Nothing in it belongs to a locked secret.
- **The register.** Each turn the game, not the model, picks one of four registers and names it in the stage direction: **calm** (nothing is pressing), **evasive** (a bluff, an accusation, evidence that does not break them, or they are already guarded), **caught** (cornered or shaken, and the admissions that are a lie exposed), **cracking** (the truth coming out).
- **Face and body.** The game sends the register's emotion, gesture and pause to the face and body before the model has answered. The pause is the least time before the first word; it runs alongside the model's own wait and is never added to it. The model may choose its own emotion and gesture from the lists below; anything else is replaced.
- **Voice.** The delivery column and the casting brief are for whoever casts or designs the voices (ElevenLabs is not connected yet). Voices are close, dry and intimate (STYLE.md 7).

## Rules all three share

Added to every prompt, on top of the shared rules in CASE.md section 7:

{voice.TRAP_RULES}

Emotion tags: {', '.join('`' + e + '`' for e in voice.EMOTIONS)}.

Period: Italian words only where a real person would use them, never translated (STYLE.md 9). QA also lists modern words a suspect lets slip ("lifestyle", "no worries", "feedback"; the list is `MODERN_IDIOM` in `voice.py`). They are reported, not stopped.
"""
    return head + "\n" + "\n\n".join(suspect_section(s) for s in case.SUSPECTS) + "\n"


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8")
    print(f"wrote {OUT}")
