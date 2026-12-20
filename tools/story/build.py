"""Write what the engine and the reader need from data/story/*.json.

    python -m tools.story.build           write the CSVs and docs/STORY_TEXT.md
    python -m tools.story.build --check   exit 1 if any of them is out of date

DataTable CSVs go to data/story/csv/. The first column, "---", is the row
name, the form Unreal's DataTable import takes. Line breaks inside a cell are
kept (the cell is quoted). Import each against a row struct with the same
column names; all columns are text.
"""
from __future__ import annotations

import csv
import io
import sys

from . import DATA, ROOT, SUSPECTS, cues, load

CSV_DIR = DATA / "csv"
DOC = ROOT / "docs" / "STORY_TEXT.md"


# Row struct for each table: (field, Unreal type). Field order and names are the CSV header.
# Text = shown to the player (FText, so it can be localised); String = ids and tags.
SCHEMA = {
    "DT_Evidence": ("S_StoryEvidence", [("Clue", "String"), ("Status", "String"), ("Title", "Text"), ("Kind", "String"),
                                       ("Form", "String"), ("Room", "String"), ("Place", "String"), ("Available", "String"),
                                       ("Look", "Text"), ("Notebook", "Text"), ("PageCount", "Integer")]),
    "DT_EvidencePages": ("S_StoryEvidencePage", [("Evidence", "String"), ("Page", "Integer"), ("Language", "String"),
                                                ("IsReading", "Boolean"), ("Text", "Text")]),
    "DT_AskAbout": ("S_StoryAskAbout", [("Evidence", "String"), ("Order", "Integer"), ("Suspect", "String"),
                                        ("Subject", "Text"), ("Requires", "String")]),
    "DT_SceneBeats": ("S_StorySceneBeat", [("Scene", "String"), ("Order", "Integer"), ("Type", "String"), ("Speaker", "String"),
                                          ("Emotion", "String"), ("Gesture", "String"), ("Requires", "String"),
                                          ("Unless", "String"), ("ForEnding", "String"), ("At", "String"),
                                          ("Status", "String"), ("Text", "Text")]),
    "DT_Scenes": ("S_StoryScene", [("Title", "Text"), ("Ending", "String"), ("Trigger", "String"), ("Letterbox", "Boolean"),
                                   ("Status", "String")]),
    "DT_Ambient": ("S_StoryAmbient", [("Suspect", "String"), ("Moment", "String"), ("Emotion", "String"), ("Gesture", "String"),
                                      ("Requires", "String"), ("Unless", "String"), ("After", "String"), ("Before", "String"),
                                      ("Text", "Text")]),
    "DT_Subtitles": ("S_StorySubtitle", [("Line", "String"), ("Cue", "Integer"), ("SpeakerLabel", "Text"), ("Text", "Text")]),
    "DT_UIText": ("S_StoryText", [("Text", "Text")]),
    "DT_SoundCaptions": ("S_StoryText", [("Text", "Text")]),
}


def _csv(header: list[str], rows: list[list]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    w.writerow(["---"] + header)
    for r in rows:
        w.writerow(["" if c is None else c for c in r])
    return buf.getvalue()


def _join(xs) -> str:
    return "|".join(xs or [])


def tables(include_proposed: bool = True) -> dict[str, str]:
    """The CSVs. With include_proposed False, anything marked proposed (waiting
    for sign-off; nothing is, since DECISIONS.md D40) is left out: its evidence, pages, ask lines,
    scenes, beats and subtitle cues. The committed files hold everything."""
    ev, sc, am, ui = load("evidence"), load("scenes"), load("ambient"), load("ui_text")
    if not include_proposed:
        ev = dict(ev, items=[i for i in ev["items"] if i["status"] != "proposed"])
        sc = dict(sc, scenes=[dict(s, beats=[b for b in s["beats"] if b.get("status") != "proposed"])
                              for s in sc["scenes"] if s.get("status") != "proposed"])
    sub = ui["subtitles"]
    out = {}

    out["DT_Evidence.csv"] = _csv(
        ["Clue", "Status", "Title", "Kind", "Form", "Room", "Place", "Available", "Look", "Notebook", "PageCount"],
        [[i["id"], i["clue"], i["status"], i["title"], i["kind"], i.get("form", ""), i["room"], i["place"],
          i["available"], i["look"], i["notebook"], len(i.get("pages", []))] for i in ev["items"]])

    out["DT_EvidencePages.csv"] = _csv(
        ["Evidence", "Page", "Language", "IsReading", "Text"],
        [[f"{i['id']}_P{n}", i["id"], n, p["lang"], "true" if p.get("reading") else "false", p["text"]]
         for i in ev["items"] for n, p in enumerate(i.get("pages", []), 1)])

    out["DT_AskAbout.csv"] = _csv(
        ["Evidence", "Order", "Suspect", "Subject", "Requires"],
        [[f"{i['id']}_A{n}", i["id"], n, a["to"], a["about"], _join(a.get("requires"))]
         for i in ev["items"] for n, a in enumerate(i["ask"], 1)])

    out["DT_SceneBeats.csv"] = _csv(
        ["Scene", "Order", "Type", "Speaker", "Emotion", "Gesture", "Requires", "Unless", "ForEnding", "At", "Status", "Text"],
        [[b["id"], s["id"], n, b["type"], b.get("speaker", ""), b.get("emotion", ""), b.get("gesture", ""),
          _join(b.get("requires")), _join(b.get("unless")), b.get("for", ""), b.get("at", ""),
          b.get("status", s.get("status", "canon")), b["text"]]
         for s in sc["scenes"] for n, b in enumerate(s["beats"], 1)])

    out["DT_Scenes.csv"] = _csv(
        ["Title", "Ending", "Trigger", "Letterbox", "Status"],
        [[s["id"], s["title"], s.get("ending", ""), s["trigger"], "true" if s["letterbox"] else "false",
          s.get("status", "canon")] for s in sc["scenes"]])

    out["DT_Ambient.csv"] = _csv(
        ["Suspect", "Moment", "Emotion", "Gesture", "Requires", "Unless", "After", "Before", "Text"],
        [[l["id"], l["suspect"], l["moment"], l["emotion"], l["gesture"], _join(l.get("requires")),
          _join(l.get("unless")), l.get("after", ""), l.get("before", ""), l["text"]] for l in am["lines"]])

    # Subtitle cues for every written spoken line: scenes first, then ambient.
    spoken = [(b["id"], b["speaker"], b["text"]) for s in sc["scenes"] for b in s["beats"] if b["type"] == "line"]
    spoken += [(l["id"], l["suspect"], l["text"]) for l in am["lines"]]
    rows = []
    for line_id, who, text in spoken:
        for n, cue in enumerate(cues(text, sub["max_chars"], sub["max_lines"]), 1):
            rows.append([f"{line_id}_S{n}", line_id, n, sub["speakers"][who] if n == 1 else "", cue])
    out["DT_Subtitles.csv"] = _csv(["Line", "Cue", "SpeakerLabel", "Text"], rows)

    out["DT_UIText.csv"] = _csv(["Text"], [[k, v] for k, v in ui["strings"].items()])
    out["DT_SoundCaptions.csv"] = _csv(["Text"], [[k, v] for k, v in ui["sound_captions"]["captions"].items()])
    return out


# -- the readable page -----------------------------------------------------
def _quote(text: str) -> str:
    return "\n".join("> " + l if l else ">" for l in text.split("\n"))


def _cond(e: dict) -> str:
    bits = []
    if e.get("requires"):
        bits.append("only if " + ", ".join(e["requires"]))
    if e.get("unless"):
        bits.append("not if " + ", ".join(e["unless"]))
    if e.get("after"):
        bits.append("from " + e["after"] + (" to " + e["before"] if e.get("before") else ""))
    if e.get("for"):
        bits.append("ending " + e["for"].replace(",", " or "))
    if e.get("at"):
        bits.append("at " + e["at"])
    if e.get("when"):
        from tools.suspect_brain.hints import WHEN
        bits.append("not shown here: held for " + WHEN[e["when"]] + ", shown once"
                    + (", with the key for '" + e["key"] + "' in front" if e.get("key") else ""))
    if e.get("status") == "proposed":
        bits.append("PROPOSED")
    return f" *({'; '.join(bits)})*" if bits else ""


def story_doc() -> str:
    ev, sc, am, ui = load("evidence"), load("scenes"), load("ambient"), load("ui_text")
    o = ["# STORY_TEXT.md — every written word in the game",
         "",
         "**SPOILERS.** The examinable evidence, the opening, the night's captions, the accusation and its endings, the dawn, "
         "the suspects' ambient lines, the interface words and the captions. This page adds no fact to the case: `docs/CASE.md` is still the truth.",
         "",
         "**Do not edit this page by hand.** It is rendered from `data/story/*.json`. Change those files, then run "
         "`python -m tools.story.build`. A test fails if the two differ. The same files are written out as DataTable CSVs in `data/story/csv/`.",
         "",
         "Anything marked PROPOSED is new, waits for sign-off and is left out of the game. Nothing is at present: "
         "the details that waited as proposal P6 are in (DECISIONS.md D40).",
         "",
         "## 1. Evidence",
         "",
         "What the player sees when they lift or look at each thing, what the notebook writes, and the questions it points to. "
         "A clue points at a question for a person. It never gives the answer.",
         ""]
    for i in ev["items"]:
        mark = {"proposed": " (PROPOSED)", "dressing": " (dressing, not a clue)"}.get(i["status"], "")
        o += [f"### {i['id']} — {i['title']}" + mark, "",
              f"- **Where:** {i['room']}. {i['place']}",
              f"- **Available:** {i['available']}",
              f"- **Up close:** {i['look']}"]
        for n, p in enumerate(i.get("pages", []), 1):
            label = "English reading" if p.get("reading") else ("On the object" + (" (Italian)" if p["lang"] == "it" else ""))
            o += ["", f"**{label}:**", "", _quote(p["text"])]
        o += ["", f"- **Notebook:** \"{i['notebook']}\""]
        if i["ask"]:
            o.append("- **Ask about:** " + " · ".join(f"{a['to'].capitalize()}: {a['about']}{_cond(a)}" for a in i["ask"]))
        if i.get("why"):
            o.append(f"- **Why it is there:** {i['why']}")
        o.append("")
    o += ["### Written things that are never held", ""]
    o += [f"- **{n['what']}.** {n['why']}" for n in ev["not_props"]] + [""]

    o += ["## 2. Scenes", "",
          "Scripted, not improvised. The detective never speaks: their thoughts are notebook captions. "
          "*Card* is a title card, *Caption* the notebook, *Sound* a sound caption, *Stage* a direction that is never shown.", ""]
    for s in sc["scenes"]:
        o += [f"### {s['id']} — {s['title']}" + (" (PROPOSED)" if s.get("status") == "proposed" else ""), "",
              f"*Plays when:* {s['trigger']}", ""]
        for b in s["beats"]:
            t = b["type"]
            if t == "line":
                who = ui["subtitles"]["speakers"][b["speaker"]].capitalize()
                tags = f" [{b['emotion']}, {b['gesture']}]" if b.get("emotion") else ""
                o.append(f"- **{who}**{tags}: {b['text']}{_cond(b)}")
            elif t == "stage":
                o.append(f"- *Stage: {b['text']}*{_cond(b)}")
            else:
                o.append(f"- {t.capitalize()}: {b['text'].replace(chr(10), ' / ')}{_cond(b)}")
        o.append("")

    o += ["## 3. Ambient lines", "",
          "Said outside an interview. Written, so they play with no wait. None carries a clue.", ""]
    for who in SUSPECTS:
        o += [f"### {ui['strings']['name.' + who]}", ""]
        for moment, title in (("approach", "When the detective walks up"), ("pass", "When the detective passes"),
                              ("silence", "When the detective says nothing"), ("leave", "When the detective leaves")):
            o += [f"**{title}**", ""]
            o += [f"- `{l['id']}` [{l['emotion']}, {l['gesture']}] {l['text']}{_cond(l)}"
                  for l in am["lines"] if l["suspect"] == who and l["moment"] == moment]
            o.append("")

    o += ["## 4. Interface words", "", "| Key | Text |", "|---|---|"]
    o += [f"| `{k}` | {v} |" for k, v in ui["strings"].items()]
    o += ["", "## 5. Subtitles and sound captions", "", ui["subtitles"]["rules"], "",
          ui["sound_captions"]["about"], "", "| Cue | Caption |", "|---|---|"]
    o += [f"| `{k}` | {v} |" for k, v in ui["sound_captions"]["captions"].items()]
    return "\n".join(o) + "\n"


def outputs() -> dict:
    out = {CSV_DIR / name: text for name, text in tables().items()}
    out[DOC] = story_doc()
    return out


def main(argv: list[str]) -> int:
    stale = []
    for path, text in outputs().items():
        if "--check" in argv:
            if not path.exists() or path.read_text(encoding="utf8") != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf8", newline="\n")
            print("wrote", path.relative_to(ROOT))
    if stale:
        print("out of date:", ", ".join(stale), "\nrun: python -m tools.story.build")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
