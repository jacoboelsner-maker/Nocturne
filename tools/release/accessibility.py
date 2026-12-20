"""The accessibility audit: what can be checked about Nocturne's screens and subtitles without the editor.

    python -m tools.release.accessibility                 a short summary, exit code 1 on a NEW failure
    python -m tools.release.accessibility --md            the result tables as Markdown (docs/release/ACCESSIBILITY.md uses them)
    python -m tools.release.accessibility --json          everything, as JSON
    python -m tools.release.accessibility --swatch FILE   a PNG of the meaning-carrying colours under each kind of colour blindness

It reads the real data: tools/unreal/ui/theme.json, screens.json and restyle.json (the look of every screen),
tools/suspect_brain/settings.py (what the player can change), data/story (every written line, subtitle and
sound caption), art/fonts (to measure words) and the voice bible's pace. Standard library only.

Five parts:
  contrast    every text style on the ground it sits on, by WCAG 2.x (4.5:1, or 3:1 for large text and marks)
  colour      every pair of colours that carries a different meaning, under three kinds of colour blindness
  fit         whether words still fit their boxes at the larger text sizes (an estimate from the font files)
  subtitles   the written lines against the subtitle rules, and the pace the voices are asked to speak at
  controls    what the settings and the story data say about holds, timers and motion

This proves the DATA. It does not prove what Unreal draws: no screenshot is taken here. What needs the editor
is listed in docs/release/ACCESSIBILITY.md.

What fails today is in KNOWN below, each with a reason. A failure that is not there is new, and makes the
command (and tests/test_accessibility.py) fail. A KNOWN entry that no longer fails must be taken out.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import math
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / "tools" / "unreal" / "ui"
FONTS = ROOT / "art" / "fonts"

# ----------------------------------------------------------------------------- what this audit assumes
# The 3D scene behind text that has no card under it. Two stated cases, both from the theme's palette:
SCENE = {"dark": "#0E1A3A",          # "night": the villa after dark, which is nearly every frame
         "bright": "#E9DCC3"}        # "stone": a candle-lit stone wall filling the frame behind the words (worst case)
# settings.py offers these choices but nothing in the repository says how big each is. These are this audit's
# working values, and the document recommends writing them into settings.py so the game and the audit agree.
TEXT_SCALE = {"normal": 1.0, "large": 1.25, "largest": 1.5}
SUBTITLE_PX = {"small": 30, "medium": 36, "large": 46}       # medium is theme.json's "subtitle" style
SUBTITLE_BACK = {"none": None, "soft": "#08060EC7", "solid": "#08060EFF"}   # soft is the interview shade as built
SUBTITLE_WIDTH = 1240                # the interview panel: 1920 less 340 each side (restyle.json)
LINE_HEIGHT = 1.3                    # line height as a multiple of the type size, for the height estimates
LARGE_PX = 24                        # WCAG: "large" is 18 pt (24 px) or 14 pt bold (18.66 px). No face here is bold (Medium is 500)
NEED_TEXT, NEED_LARGE, NEED_MARK = 4.5, 3.0, 3.0
# Colour difference (CIEDE2000) below which two colours that mean different things are flagged. There is no
# standard figure; about 10 is "seen side by side, missed at a glance", so 20 leaves a margin. Stated, not borrowed.
DE_FLAG = 20.0
# BBC Subtitle Guidelines: "a rate of 160-180 words per minute". The upper end is the limit used here.
MAX_WPM = 180
MIN_CUE_SECONDS = 1.2                # data/story/ui_text.json, subtitles.rules

# What fails today, and why it is allowed to for now. id -> reason. See the module docstring.
KNOWN = {
    # id, or a pattern with * (fnmatch) -> why it is allowed to fail for now. F-numbers are findings in ACCESSIBILITY.md.
    "mark:picked_row": "A picked notebook row is a pale amber wash on paper and nothing else: about 1.05:1. F-1.",
    "colour:picked_vs_unpicked": "Picked and unpicked notebook rows differ by colour alone; no outline or mark (T-6 not met). F-1.",
    "subtitle:no_caption_switch": "ui_text.json says sound captions are a separate switch; settings.py has no such row. F-2.",
    "contrast:Subtitles/none/bright": "Subtitles with no background over a lit wall: only the drop shadow separates them. F-3.",
    "contrast:WBP_Notebook/Toast/bright": "'Notebook: ...' in candle colour straight on the scene, drop shadow only. F-3.",
    "contrast:WBP_Interview/Btn*Label/bright/hover": "Quiet buttons (ivory at 62%, 15 px) under the pointer, over a bright room: 4.2:1. F-4.",
    "contrast:*/Btn*/paper/hover": "Under the pointer: dimmed ink on a tinted quiet paper button (4.12:1). F-6.",
    "contrast:WBP_Title/AiLine/bright": "Small amber capitals and dimmed ivory lines over the live parlor through a 70% veil: fail only with a lit wall behind the title block. F-5.",
    "contrast:WBP_Title/Foot/bright": "Small amber capitals and dimmed ivory lines over the live parlor through a 70% veil: fail only with a lit wall behind the title block. F-5.",
    "contrast:WBP_Title/Over/bright": "Small amber capitals and dimmed ivory lines over the live parlor through a 70% veil: fail only with a lit wall behind the title block. F-5.",
    "contrast:WBP_Title/SaveLine/bright": "The save's one line (D35), dimmed ivory over the live parlor through the veil; came in with the save, same cure as the title's other lines. F-5.",
    "contrast:WBP_Pause/SaveLine/bright": "The same line on the pause screen, over the room through a 50% shade. F-5.",
    "contrast:WBP_Pause/Over/bright": "'Paused' in small amber capitals over the room through a 50% shade. F-5.",
    "subtitle:pace:nico/evasive": "The voice bible asks Nico's evasive register for 190 words a minute; the limit is 180. F-7.",
    "subtitle:live_not_split": "Nothing in the helper splits a live answer into two-line cues; the rule exists only for written lines. F-8.",
    "controls:hint_seconds": "A teaching line is shown once for 8 seconds and never again. F-9.",
}
# The text styles that fail somewhere today, as (style, state). A new pair here is a new kind of failure even
# when a pattern above happens to cover its id; tests/test_accessibility.py holds this set.
KNOWN_STYLES = {("subtitle", ""), ("note", ""), ("btn_quiet", "hover"), ("caps", ""), ("small", ""),
                ("p_small", "hover")}


def known(item: str) -> bool:
    import fnmatch
    return any(fnmatch.fnmatchcase(item, pat) for pat in KNOWN)


# ----------------------------------------------------------------------------- colour maths
def parse(hexcol: str) -> tuple:
    """'#RRGGBB' or '#RRGGBBAA' -> (r, g, b, a) in 0..1, sRGB."""
    h = hexcol.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in range(0, len(h), 2)]
    return (v[0], v[1], v[2], v[3] if len(v) > 3 else 1.0)


def to_hex(c) -> str:
    return "#" + "".join("%02X" % max(0, min(255, round(x * 255))) for x in c[:3])


def over(top, under) -> tuple:
    """`top` (with alpha) drawn over an opaque `under`, mixed in sRGB as Slate does for UI colours."""
    a = top[3]
    return tuple(top[i] * a + under[i] * (1 - a) for i in range(3)) + (1.0,)


def lin(u: float) -> float:
    return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4


def unlin(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * 12.92 if u <= 0.0031308 else 1.055 * u ** (1 / 2.4) - 0.055


def luminance(c) -> float:
    r, g, b = (lin(x) for x in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    """WCAG 2.x contrast ratio of two opaque colours, 1..21."""
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# Machado, Oliveira and Fernandes (2009), "A Physiologically-based Model for Simulation of Color Vision
# Deficiency", IEEE TVCG 15(6): the matrices for severity 1.0, applied to linear RGB.
MACHADO = {
    "protanopia":   ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritanopia":   ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def simulate(c, kind: str) -> tuple:
    """An opaque sRGB colour as someone with `kind` sees it."""
    v = [lin(x) for x in c[:3]]
    return tuple(unlin(sum(m * x for m, x in zip(row, v))) for row in MACHADO[kind]) + (1.0,)


def lab(c) -> tuple:
    r, g, b = (lin(x) for x in c[:3])
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def ciede2000(l1, l2) -> float:
    """CIEDE2000 colour difference of two Lab colours (Sharma, Wu and Dalal 2005)."""
    L1, a1, b1 = l1
    L2, a2, b2 = l2
    cbar = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(cbar ** 7 / (cbar ** 7 + 25 ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h = lambda b, a: 0.0 if a == 0 and b == 0 else math.degrees(math.atan2(b, a)) % 360
    h1p, h2p = h(b1, a1p), h(b2, a2p)
    dl, dc = L2 - L1, c2p - c1p
    if c1p * c2p == 0:
        dh = 0.0
    else:
        dh = h2p - h1p
        dh = dh - 360 if dh > 180 else dh + 360 if dh < -180 else dh
    dH = 2 * math.sqrt(c1p * c2p) * math.sin(math.radians(dh / 2))
    lbar, cbarp = (L1 + L2) / 2, (c1p + c2p) / 2
    if c1p * c2p == 0:
        hbar = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbar = (h1p + h2p) / 2
    else:
        hbar = (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2
    t = (1 - 0.17 * math.cos(math.radians(hbar - 30)) + 0.24 * math.cos(math.radians(2 * hbar))
         + 0.32 * math.cos(math.radians(3 * hbar + 6)) - 0.20 * math.cos(math.radians(4 * hbar - 63)))
    dtheta = 30 * math.exp(-(((hbar - 275) / 25) ** 2))
    rc = 2 * math.sqrt(cbarp ** 7 / (cbarp ** 7 + 25 ** 7))
    sl = 1 + 0.015 * (lbar - 50) ** 2 / math.sqrt(20 + (lbar - 50) ** 2)
    sc, sh = 1 + 0.045 * cbarp, 1 + 0.015 * cbarp * t
    rt = -math.sin(math.radians(2 * dtheta)) * rc
    return math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dH / sh) ** 2 + rt * (dc / sc) * (dH / sh))


def difference(a, b) -> float:
    return ciede2000(lab(a), lab(b))


# ----------------------------------------------------------------------------- the data
def load() -> dict:
    j = lambda p: json.loads(p.read_text(encoding="utf-8"))
    return {"theme": j(UI / "theme.json"), "screens": j(UI / "screens.json")["screens"],
            "restyle": {k.rsplit("/", 1)[-1]: v for k, v in j(UI / "restyle.json").items()}}


def colour(theme: dict, name) -> tuple:
    return parse(theme["colors"].get(name, name))


def is_large(px: float) -> bool:
    return px >= LARGE_PX


# ----------------------------------------------------------------------------- 1. contrast
def _full(node) -> bool:
    s = node.get("slot") or {}
    return s.get("anchor") == [0, 0, 1, 1] and not node.get("children")


def _text_row(theme, screen, widget, style, grounds, state="", fg=None):
    st = theme["text"][style]
    out = []
    for case, ground in grounds.items():
        ink = over(colour(theme, fg or st["color"]), ground)
        need = NEED_LARGE if is_large(st["px"]) else NEED_TEXT
        ratio = contrast(ink, ground)
        out.append({"id": "contrast:%s/%s/%s%s" % (screen, widget, case, "/" + state if state else ""),
                    "screen": screen, "widget": widget, "style": style, "px": st["px"], "state": state, "case": case,
                    "text": to_hex(ink), "ground": to_hex(ground), "ratio": round(ratio, 2), "need": need,
                    "shadow": bool(st.get("shadow")), "ok": ratio >= need})
    return out


def _walk_screen(theme, screen, node, grounds, rows):
    kind = node["type"]
    if kind == "TextBlock" and node.get("style"):
        rows += _text_row(theme, screen, node["name"], node["style"], grounds, fg=node.get("color"))
        return
    if kind == "Button":
        b = theme["buttons"][node["btn"]]
        for state in ("", "hover"):
            fill = {case: over(colour(theme, b["hover" if state else "fill"]), g) for case, g in grounds.items()}
            for kid in node.get("children", []):
                if kid["type"] == "TextBlock":
                    rows += _text_row(theme, screen, kid["name"], kid.get("style", b["text"]), fill, state)
        return
    if kind == "MultiLineEditableTextBox":
        fill = colour(theme, "paperlit") if node.get("field") == "paper" else None
        g = {c: (fill if fill else v) for c, v in grounds.items()}
        rows += _text_row(theme, screen, node["name"], node.get("style", "input"), g)
        return
    here = dict(grounds)
    if kind == "Border" and node.get("color") and node["color"] != "clear" and not node.get("height") == 1:
        here = {case: over(colour(theme, node["color"]), g) for case, g in grounds.items()}
    for kid in node.get("children", []):
        _walk_screen(theme, screen, kid, here, rows)
        if kind == "CanvasPanel" and kid["type"] == "Border" and _full(kid) and kid.get("color"):
            here = {case: over(colour(theme, kid["color"]), g) for case, g in here.items()}    # a veil under what follows


def _collapse(grounds: dict) -> dict:
    """One case when the ground no longer depends on the scene (an opaque card)."""
    vals = {to_hex(g) for g in grounds.values()}
    return {"paper": next(iter(grounds.values()))} if len(vals) == 1 else grounds


# The existing screens are restyled by widget name, so the file has no tree. What each widget sits on:
# "scene" (nothing under it), or the screen's Panel (over its Shade, if it has one).
ON_SCENE = {("WBP_Notebook", "Toast")}


def picked_row_colour() -> tuple:
    """tools/unreal/wbp_notebook.dsl sets LinearColor(0.95, 0.72, 0.2, 0.55) on a picked row's button. Taken here as
    that colour, in sRGB, at 55% over the paper. How Unreal mixes it with the button's own brush is unchecked."""
    return (unlin(0.95), unlin(0.72), unlin(0.2), 0.55)


def contrast_rows(data: dict | None = None) -> list:
    data = data or load()
    theme, rows = data["theme"], []
    scene = {k: parse(v) for k, v in SCENE.items()}
    for name, s in data["screens"].items():
        found = []
        _walk_screen(theme, name, s["tree"], scene, found)
        rows += _dedupe(found)
    for name, widgets in data["restyle"].items():
        ground = dict(scene)
        if "Shade" in widgets and widgets["Shade"].get("color"):
            ground = {c: over(colour(theme, widgets["Shade"]["color"]), g) for c, g in ground.items()}
        panel = widgets.get("Panel", {}).get("color")
        on_panel = {c: over(colour(theme, panel), g) for c, g in ground.items()} if panel else ground
        if name == "WBP_NoteRow":
            on_panel = {c: colour(theme, "paper") for c in scene}
        found = []
        for wname, w in widgets.items():
            g = scene if (name, wname) in ON_SCENE else on_panel
            if w.get("btn"):
                b = theme["buttons"][w["btn"]]
                for state in ("", "hover"):
                    fill = {c: over(colour(theme, b["hover" if state else "fill"]), v) for c, v in g.items()}
                    found += _text_row(theme, name, w["label"], w.get("label_style", b["text"]), fill, state)
            elif w.get("style"):
                if w.get("field") == "paper":
                    g = {c: colour(theme, "paperlit") for c in g}
                found += _text_row(theme, name, wname, w["style"], g)
        if name == "WBP_NoteRow":       # the same words on a picked row
            wash = {"paper": over(picked_row_colour(), colour(theme, "paper"))}
            for wname in ("RowTitle", "RowText"):
                found += _text_row(theme, name, wname, widgets[wname]["style"], wash, "picked")
        rows += _dedupe(found)
    # Subtitles on each background the settings offer, over the dark and the bright room.
    for back, col in SUBTITLE_BACK.items():
        g = {c: (over(parse(col), v) if col else v) for c, v in scene.items()}
        for r in _text_row(theme, "Subtitles", "background " + back, "subtitle", g):
            r["id"] = "contrast:Subtitles/%s/%s" % (back, r["case"])
            rows.append(r)
    return rows


def _dedupe(found: list) -> list:
    """Opaque cards give the same answer for both scene cases: keep one, called "paper"."""
    by = {}
    for r in found:
        by.setdefault((r["widget"], r["state"]), []).append(r)
    out = []
    for group in by.values():
        if len({(r["text"], r["ground"]) for r in group}) == 1:
            r = dict(group[0])
            r["id"] = r["id"].replace("/" + r["case"], "/paper", 1)
            r["case"] = "paper"
            out.append(r)
        else:
            out += group
    return out


def mark_rows(data: dict | None = None) -> list:
    """Things that are not words but must be seen: 3:1 against what is beside them (WCAG 1.4.11)."""
    data = data or load()
    theme = data["theme"]
    c = lambda n: colour(theme, n)
    paper = c("paper")
    dark = over(c("shade"), parse(SCENE["dark"]))
    bright = over(c("shade"), parse(SCENE["bright"]))
    marks = [
        ("picked_row", "Notebook: a picked row against an unpicked one", over(picked_row_colour(), paper), paper, True),
        ("primary_button", "Amber button on paper (its edge is an ink line)", c("ink"), paper, True),
        ("danger_button", "Red button on paper", c("red"), paper, True),
        ("paper_button_outline", "Plain paper button: ink outline on paper", c("ink"), paper, True),
        ("paper_field_outline", "Read-back page: hairline (ink at 35%) on paper", over(c("inkrule"), paper), paper, False),
        ("plain_button_outline_dark", "Ending: outline of the plain button, dark room", over(c("rule"), dark), dark, True),
        ("plain_button_outline_bright", "Ending: outline of the plain button on the ending's night card", over(c("rule"), over(parse("#080612F2"), parse(SCENE["bright"]))), over(parse("#080612F2"), parse(SCENE["bright"])), True),
        ("settings_tab", "Settings: a tab (darker paper) on the card", c("paper2"), paper, False),
    ]
    rows = []
    for key, what, a, b, needed in marks:
        ratio = contrast(a, b)
        rows.append({"id": "mark:" + key, "what": what, "a": to_hex(a), "b": to_hex(b), "ratio": round(ratio, 2),
                     "need": NEED_MARK, "needed": needed, "ok": ratio >= NEED_MARK,
                     "note": "" if needed else "words or shape also say it"})
    return rows


# ----------------------------------------------------------------------------- 2. colour blindness
def meaning_pairs(theme: dict) -> list:
    """Every pair of colours that means two different things somewhere on screen: where, the two colours as
    drawn, and what else tells them apart (read from the screens' data, named here so a test can hold it)."""
    c = lambda n: colour(theme, n)
    paper, shade = c("paper"), over(parse(SUBTITLE_BACK["soft"]), parse(SCENE["dark"]))
    onp = lambda n: over(c(n), paper)
    ons = lambda n: over(c(n), shade)
    return [
        {"id": "accuse_vs_confirm", "where": "Notebook (Accuse beside Connect); accusation step 3 (Say it) against steps 1 and 2",
         "a": ("red button", c("red")), "b": ("amber button", c("amber")),
         "means": "cannot be undone / an ordinary yes", "cue": "words",
         "detail": "Each button carries its own words (\"Accuse\", \"Say it in front of everyone\"); red has ivory lettering, amber has ink."},
        {"id": "chosen_name_vs_heading", "where": "Accusation: the name you chose, in red, against headings in ink",
         "a": ("red on paper", onp("red")), "b": ("ink on paper", onp("ink")),
         "means": "the person accused / plain text", "cue": "words",
         "detail": "The red line is the name itself and stands alone under the three name cards."},
        {"id": "contradiction_vs_entry", "where": "Notebook (target design): a contradiction in red handwriting against typed entries in ink",
         "a": ("red on paper", onp("red")), "b": ("ink on paper", onp("ink")),
         "means": "a contradiction you found / what was seen or heard", "cue": "words",
         "detail": "Different typeface (handwriting against typewriter) and the row's label says \"Does not agree\" (ui_text.json notebook.kind.contradiction). "
                   "With \"Plain notebook type\" on, the typeface cue goes and the label must stay: keep the label on every row."},
        {"id": "picked_vs_unpicked", "where": "Notebook: a picked row (amber wash) against an unpicked row (paper)",
         "a": ("amber wash on paper", over(picked_row_colour(), paper)), "b": ("paper", paper),
         "means": "picked for Connect or Show / not picked", "cue": "",
         "detail": "Nothing else: no outline, tick or word. The notebook's graph only tints the row button."},
        {"id": "speaker_vs_speech", "where": "Interview: the suspect's name in amber against their words in ivory",
         "a": ("amber on shade", ons("amber")), "b": ("ivory on shade", ons("ivory")),
         "means": "who speaks / what they say", "cue": "shape",
         "detail": "The name is small spaced capitals on its own line above the words."},
        {"id": "notebook_note_vs_speech", "where": "Interview: \"Notebook: ...\" in candle colour against the suspect's words in ivory",
         "a": ("candle on shade", ons("candle")), "b": ("ivory on shade", ons("ivory")),
         "means": "the game wrote something down / the suspect is speaking", "cue": "words",
         "detail": "Typewriter face, its own line, and it begins with the word \"Notebook\"."},
        {"id": "status_ok_vs_plain", "where": "Key screen (style p_status, defined but not used yet): green status against ink",
         "a": ("green on paper", onp("green")), "b": ("ink on paper", onp("ink")),
         "means": "the key works / plain text", "cue": "words",
         "detail": "Not on any screen today: the key screen's status line is ink for every outcome and says it in words (UI_SPEC.md rule 6)."},
        {"id": "status_ok_vs_red", "where": "If green status and red text ever share a screen",
         "a": ("green on paper", onp("green")), "b": ("red on paper", onp("red")),
         "means": "worked / danger", "cue": "words",
         "detail": "Not on any screen today. Listed because red against green is the classic trap; keep the words if it is ever used."},
        {"id": "suspect_tints", "where": "Portrait tints of the three suspects (theme: photo_lucia, photo_nico, photo_enzo; not on any screen yet)",
         "a": ("Lucia's tint", c("photo_lucia")), "b": ("Nico's tint", c("photo_nico")),
         "means": "which suspect", "cue": "words",
         "detail": "The three name cards on the accusation carry the names in words; the tints are not used by any built screen."},
        {"id": "lit_vs_unlit_button", "where": "Notebook: Connect, Show and Accuse \"light up\" when they can be used",
         "a": ("ink on amber", c("ink")), "b": ("ink at half strength on amber", over(c("ink")[:3] + (0.5,), c("amber"))),
         "means": "can be pressed / cannot yet", "cue": "",
         "detail": "Brightness only (Unreal dims a disabled button). It survives colour blindness, since it is a change of lightness, "
                   "but a player with low vision gets no other sign. The one-line instruction under the title says what to pick."},
    ]


def colour_rows(data: dict | None = None) -> list:
    data = data or load()
    rows = []
    for p in meaning_pairs(data["theme"]):
        a, b = p["a"][1], p["b"][1]
        seen = {"normal": round(difference(a, b), 1)}
        for kind in MACHADO:
            seen[kind] = round(difference(simulate(a, kind), simulate(b, kind)), 1)
        worst = min(seen.values())
        hard = worst < DE_FLAG
        rows.append({"id": "colour:" + p["id"], "where": p["where"], "a": p["a"][0], "a_hex": to_hex(a), "b": p["b"][0],
                     "b_hex": to_hex(b), "means": p["means"], "difference": seen, "worst": worst, "hard_to_tell": hard,
                     "second_cue": p["cue"], "detail": p["detail"],
                     # T-6: nothing is told by colour alone. A pair passes if something besides colour says it.
                     "ok": bool(p["cue"]) or p["id"] == "lit_vs_unlit_button"})
    return rows


# ----------------------------------------------------------------------------- fonts: how wide words are
class Face:
    """Advance widths from a TrueType file: just the `cmap` (format 4 or 12), `hmtx`, `hhea` and `head` tables."""

    def __init__(self, path: Path):
        d = path.read_bytes()
        n = struct.unpack(">H", d[4:6])[0]
        tables = {}
        for i in range(n):
            tag, _c, off, length = struct.unpack(">4sIII", d[12 + 16 * i: 28 + 16 * i])
            tables[tag.decode("latin-1")] = d[off: off + length]
        self.units = struct.unpack(">H", tables["head"][18:20])[0]
        n_h = struct.unpack(">H", tables["hhea"][34:36])[0]
        hm = tables["hmtx"]
        self.adv = [struct.unpack(">H", hm[4 * i: 4 * i + 2])[0] for i in range(n_h)]
        self.cmap = self._cmap(tables["cmap"])

    @staticmethod
    def _cmap(t: bytes) -> dict:
        n = struct.unpack(">H", t[2:4])[0]
        subs = [struct.unpack(">HHI", t[4 + 8 * i: 12 + 8 * i]) for i in range(n)]
        best = {}
        for _p, _e, off in sorted(subs, key=lambda s: struct.unpack(">H", t[s[2]: s[2] + 2])[0]):
            fmt = struct.unpack(">H", t[off: off + 2])[0]
            m = {}
            if fmt == 4:
                segx2 = struct.unpack(">H", t[off + 6: off + 8])[0]
                seg = segx2 // 2
                p = off + 14
                ends = struct.unpack(">%dH" % seg, t[p: p + segx2])
                p += segx2 + 2
                starts = struct.unpack(">%dH" % seg, t[p: p + segx2])
                p += segx2
                deltas = struct.unpack(">%dh" % seg, t[p: p + segx2])
                p += segx2
                ro_at = p
                offs = struct.unpack(">%dH" % seg, t[p: p + segx2])
                for i in range(seg):
                    for ch in range(starts[i], ends[i] + 1):
                        if ch == 0xFFFF:
                            continue
                        if offs[i] == 0:
                            g = (ch + deltas[i]) & 0xFFFF
                        else:
                            q = ro_at + 2 * i + offs[i] + 2 * (ch - starts[i])
                            g = struct.unpack(">H", t[q: q + 2])[0]
                            g = (g + deltas[i]) & 0xFFFF if g else 0
                        if g:
                            m[ch] = g
            elif fmt == 12:
                groups = struct.unpack(">I", t[off + 12: off + 16])[0]
                for i in range(groups):
                    s, e, g = struct.unpack(">III", t[off + 16 + 12 * i: off + 28 + 12 * i])
                    for ch in range(s, min(e, s + 70000) + 1):
                        m[ch] = g + ch - s
            if len(m) > len(best):
                best = m
        return best

    def em(self, ch: str) -> float:
        g = self.cmap.get(ord(ch))
        if g is None:
            g = self.cmap.get(ord("n"), 0)
        return self.adv[min(g, len(self.adv) - 1)] / self.units


_FACES: dict = {}


def face(theme: dict, font: str) -> Face:
    if font not in _FACES:
        _FACES[font] = Face(FONTS / theme["fonts"][font])
    return _FACES[font]


def width(theme: dict, words: str, style: str, scale: float = 1.0, px: float | None = None) -> float:
    """How many pixels wide `words` are in a text style, on one line, on the 1920-wide canvas."""
    st = theme["text"][style]
    size = (px or st["px"]) * scale
    f = face(theme, st["font"])
    if st.get("upper"):
        words = words.upper()
    return sum(f.em(ch) for ch in words) * size + len(words) * st.get("spacing", 0) / 1000 * size


# ----------------------------------------------------------------------------- 3. does it still fit?
def _btn_width(theme, kind, label, scale):
    b = theme["buttons"][kind]
    return width(theme, label, b["text"], scale) + b["pad"][0] + b["pad"][2]


def _btn_height(theme, kind, scale):
    b = theme["buttons"][kind]
    return theme["text"][b["text"]]["px"] * scale * LINE_HEIGHT + b["pad"][1] + b["pad"][3]


def _pad(node):
    p = (node.get("slot") or {}).get("pad") or [0, 0, 0, 0]
    return p


def _natural(theme, node, scale, sample) -> float:
    """Width a widget wants on one line."""
    k = node["type"]
    p = _pad(node)
    extra = p[0] + p[2]
    if node.get("width"):
        return node["width"] + extra
    if k == "TextBlock":
        return width(theme, sample.get(node["name"], node.get("text", "")), node["style"], scale) + extra
    if k == "Button":
        label = node["children"][0]
        return _btn_width(theme, node["btn"], sample.get(label["name"], label.get("text", "")), scale) + extra
    if k == "HorizontalBox":
        return sum(_natural(theme, c, scale, sample) for c in node.get("children", [])) + extra
    if k == "Spacer":
        return node.get("size", [0, 0])[0] + extra
    kids = node.get("children", [])
    own = (node.get("pad") or [0, 0, 0, 0])
    return max([_natural(theme, c, scale, sample) for c in kids] or [0]) + extra + own[0] + own[2]


def _height(theme, node, avail, scale, sample) -> float:
    """Height a widget needs when it is `avail` pixels wide. Hidden parts count for nothing."""
    if node.get("hidden"):
        return 0.0
    k = node["type"]
    p = _pad(node)
    avail = avail - p[0] - p[2]
    extra = p[1] + p[3]
    if k == "TextBlock":
        words = sample.get(node["name"], node.get("text", ""))
        if not words:
            return extra
        px = theme["text"][node["style"]]["px"] * scale
        lines = max(1, math.ceil(width(theme, words, node["style"], scale) / max(avail, 1))) if node.get("wrap") else 1
        return lines * px * LINE_HEIGHT + extra
    if k == "Button":
        return _btn_height(theme, node["btn"], scale) + extra
    if k == "MultiLineEditableTextBox":
        return node.get("height", 0) + extra
    if k == "Spacer":
        return node.get("size", [0, 0])[1] + extra
    if k == "ScrollBox":
        return extra                      # scrolls: takes what is left
    kids = node.get("children", [])
    own = node.get("pad") or [0, 0, 0, 0]
    inner = (node.get("width") or avail) - own[0] - own[2]
    if k == "HorizontalBox":
        fixed = sum(_natural(theme, c, scale, sample) for c in kids if not (c.get("slot") or {}).get("fill"))
        hs = [_height(theme, c, max(inner - fixed, 80) if (c.get("slot") or {}).get("fill") else inner, scale, sample) for c in kids]
        return max(hs or [0]) + extra
    if k == "Border" and node.get("height") == 1:
        return 1 + extra
    return sum(_height(theme, c, inner, scale, sample) for c in kids) + extra + own[1] + own[3]


def _samples() -> dict:
    """The longest real words each empty (filled-at-run-time) text can be given, so the estimate uses real strings."""
    from tools.suspect_brain import settings as SET
    s = {}
    for key, (_tab, _label, choices, _d) in SET.ROWS.items():
        s["Val_" + key] = max((words for _v, words in choices), key=len)
    for a, _label, _k in SET.ACTIONS:
        s["Val_key_" + a] = "RightMouseButton"
    longest = max(SET.PRESET_LINES.values(), key=len)
    for tab, _t, _rows in SET.TABS:
        s["Note_" + tab] = longest
    s["KeepText"] = "Keep this window setting? 15"
    story = json.loads((ROOT / "data" / "story" / "ui_text.json").read_text(encoding="utf-8"))["strings"]
    s["Chosen"] = s["WhyHead"] = s["SayHead"] = "You name " + max((story["name." + n] for n in ("lucia", "nico", "enzo")), key=len) + "."
    s["WhyNote"] = s["SayNote"] = "Say a little more: how it was done, when, and why."
    s["SayReason"] = "x" * 600           # about six sentences of typed accusation
    s["EndTitle"] = max((v for k, v in story.items() if k.startswith("ending.") and k != "ending.begin_again"), key=len)
    s["EndText"] = "x" * 420
    s["AiLine"] = "the AI helper is not running"
    return s


def fit_rows(data: dict | None = None) -> list:
    """Where words may no longer fit at the larger text sizes. An estimate: widths from the font files,
    heights from a line height of 1.3, and the assumption that words grow while padding and fixed boxes do not."""
    data = data or load()
    theme, sample, rows = data["theme"], _samples(), []

    def add(key, screen, what, need, room, scale_name):
        rows.append({"id": "fit:%s/%s" % (key, scale_name), "screen": screen, "what": what, "size": scale_name,
                     "needs_px": round(need), "has_px": round(room), "ok": need <= room})

    for scale_name, scale in TEXT_SCALE.items():
        for name, s in data["screens"].items():
            panel = next((w for w in _walk(s["tree"]) if w.get("name") == "Panel" and (w.get("slot") or {}).get("size")), None)
            if panel:
                w, h = panel["slot"]["size"]
                pad = panel.get("pad") or [0, 0, 0, 0]
                inner_w, inner_h = w - pad[0] - pad[2], h - pad[1] - pad[3]
                stack = panel["children"][0]
                # the tallest state: each hidden tab or step shown in turn, alone
                alts = [c for c in stack.get("children", []) if c["type"] == "Border" and c.get("var") and c["name"].startswith(("Tab_", "Step"))]
                base = dict(stack, children=[c for c in stack.get("children", []) if c not in alts])
                base_h = _height(theme, base, inner_w, scale, sample)
                if name == "WBP_Settings":      # "Keep this?" can be up over the Picture tab
                    keep = next(c for c in stack["children"] if c["name"] == "KeepPanel")
                    base_h += _height(theme, dict(keep, hidden=False), inner_w, scale, sample)
                for alt in alts or [None]:
                    need = base_h + (_height(theme, dict(alt, hidden=False), inner_w, scale, sample) if alt else 0)
                    label = "height of the card" + (", %s" % alt["name"] if alt else "")
                    add("%s/%s/height" % (name, alt["name"] if alt else "card"), name, label, need, inner_h, scale_name)
            else:
                inner_w = theme["canvas"][0] - 300
            for wdg in _walk(s["tree"]):
                if wdg["type"] == "HorizontalBox" and not any((c.get("slot") or {}).get("fill") for c in wdg.get("children", [])):
                    need = _natural(theme, dict(wdg, slot=None), scale, sample)
                    if need > 0.6 * inner_w or scale == 1.0:
                        add("%s/%s/width" % (name, wdg["name"]), name, "row " + wdg["name"], need, inner_w, scale_name)
                if wdg["type"] == "Border" and wdg.get("width") and wdg.get("children") and not wdg["children"][0].get("wrap"):
                    kid = wdg["children"][0]
                    if kid["type"] == "TextBlock" and kid["name"] in sample and kid["name"].startswith("Val_"):
                        add("%s/%s/width" % (name, kid["name"]), name, "value \"%s\" in its %d px box" % (sample[kid["name"]], wdg["width"]),
                            width(theme, sample[kid["name"]], kid["style"], scale), wdg["width"], scale_name)
        # The restyled screens have no tree in the repository: three rows worth an estimate, by hand.
        nb = data["restyle"]["WBP_Notebook"]
        inner = nb["Panel"]["slot"]["offsets"][2] - nb["Panel"]["pad"][0] - nb["Panel"]["pad"][2] - 2 * nb["Panel"]["line"][1]
        need = sum(_btn_width(theme, nb[b]["btn"], nb[b]["text"], scale) for b in ("BtnConnect", "BtnShow", "BtnAccuse")) + 2 * 8
        add("WBP_Notebook/Buttons/width", "WBP_Notebook", "Connect, Show to suspect and Accuse side by side", need, inner, scale_name)
        ks = data["restyle"]["WBP_KeySetup"]
        add("WBP_KeySetup/Heading/width", "WBP_KeySetup", "the card's inner width against its widest button row",
            _btn_width(theme, "paper_primary", ks["BtnSave"]["text"], scale) + _btn_width(theme, "paper_quiet", ks["BtnClose"]["text"], scale) + 16,
            ks["Panel"]["slot"]["size"][0] - ks["Panel"]["pad"][0] - ks["Panel"]["pad"][2], scale_name)
    # one row per id: a row only needs listing where it is near its limit
    seen, out = set(), []
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out


def _walk(node):
    yield node
    for kid in node.get("children", []):
        yield from _walk(kid)


# ----------------------------------------------------------------------------- 4. subtitles and captions
def _csv(name: str) -> list:
    import csv
    with (ROOT / "data" / "story" / "csv" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _caption_matches(text: str, captions: list) -> bool:
    for c in captions:
        pattern = "^" + re.sub(r"\\\{[a-z_]+\\\}", ".+", re.escape(c)) + "$"
        if re.match(pattern, text):
            return True
    return False


def subtitle_rows(data: dict | None = None) -> list:
    data = data or load()
    theme = data["theme"]
    story = lambda n: json.loads((ROOT / "data" / "story" / (n + ".json")).read_text(encoding="utf-8"))
    ui, scenes, ambient = story("ui_text"), story("scenes"), story("ambient")
    sub = ui["subtitles"]
    cues = _csv("DT_Subtitles.csv")
    by_line = {}
    for row in cues:
        by_line.setdefault(row["Line"], []).append(row)
    spoken = [(b["id"], b["speaker"]) for s in scenes["scenes"] for b in s["beats"] if b["type"] == "line"]
    spoken += [(l["id"], l["suspect"]) for l in ambient["lines"]]
    rows = []

    def add(key, what, ok, detail):
        rows.append({"id": "subtitle:" + key, "what": what, "ok": bool(ok), "detail": detail})

    missing = [i for i, _ in spoken if i not in by_line]
    add("every_line", "Every written spoken line has a subtitle", not missing,
        "%d spoken lines (fixed scenes and the suspects' written asides), %d cues%s" % (len(spoken), len(cues), "; missing: " + ", ".join(missing) if missing else ""))
    unnamed = [i for i, who in spoken if i in by_line and min(by_line[i], key=lambda r: int(r["Cue"]))["SpeakerLabel"] != sub["speakers"][who]]
    add("speaker", "The first cue of every line names its speaker (T-2)", not unnamed,
        "all named" if not unnamed else "not named: " + ", ".join(unnamed))
    long = [r["---"] for r in cues if len(r["Text"].split("\n")) > sub["max_lines"] or max(len(x) for x in r["Text"].split("\n")) > sub["max_chars"]]
    longest = max((x for r in cues for x in r["Text"].split("\n")), key=len)
    add("two_lines", "No cue is more than %d lines of %d characters" % (sub["max_lines"], sub["max_chars"]), not long,
        "longest line is %d characters%s" % (len(longest), "; too long: " + ", ".join(long) if long else ""))
    for size, px in SUBTITLE_PX.items():
        widest = max((x for r in cues for x in r["Text"].split("\n")), key=lambda x: width(theme, x, "subtitle", px=px))
        w = width(theme, widest, "subtitle", px=px)
        add("width:" + size, "Every cue line fits the interview's %d px at subtitle size %s (%d px)" % (SUBTITLE_WIDTH, size, px),
            w <= SUBTITLE_WIDTH, "widest written line is %d px; %d characters of average width would be %d px"
            % (round(w), sub["max_chars"], round(width(theme, "n" * sub["max_chars"], "subtitle", px=px))))
    captions = list(ui["sound_captions"]["captions"].values())
    beats = [(b["id"], b["text"]) for s in scenes["scenes"] for b in s["beats"] if b["type"] == "sound"]
    lost = [i for i, t in beats if not _caption_matches(t, captions)]
    add("sound_beats", "Every sound a scene calls for has a caption", not lost,
        "%d sound beats, %d captions%s" % (len(beats), len(captions), "; no caption: " + ", ".join(lost) if lost else ""))
    in_csv = {r["Text"] for r in _csv("DT_SoundCaptions.csv")}
    add("captions_table", "The captions table the game reads holds every caption", set(captions) <= in_csv,
        "%d of %d" % (len(set(captions) & in_csv), len(captions)))
    from tools.suspect_brain import settings as SET
    add("no_caption_switch", "Sound captions can be switched on in Settings", any("caption" in k for k in SET.ROWS),
        "ui_text.json: \"Sound captions are a separate switch, off by default\". settings.py rows: " + ", ".join(k for k in SET.ROWS if SET.ROWS[k][0] == "text"))
    add("subtitles_default_on", "Subtitles are on by default (T-1)", SET.ROWS["subtitles"][3] == "on", "default: " + SET.ROWS["subtitles"][3])
    add("subtitle_options", "Subtitle size and background can be changed (T-3)", {"subtitle_size", "subtitle_back"} <= set(SET.ROWS),
        "sizes: %s; backgrounds: %s" % (", ".join(v for v, _ in SET.ROWS["subtitle_size"][2]), ", ".join(v for v, _ in SET.ROWS["subtitle_back"][2])))
    from tools.suspect_voice import casting
    for suspect in casting.BASE_WPM:
        for reg in casting.REGISTERS:
            wpm = casting.wpm(suspect, reg)
            add("pace:%s/%s" % (suspect, reg), "%s, %s: asked pace is at or under %d words a minute" % (suspect.capitalize(), reg, MAX_WPM),
                wpm <= MAX_WPM, "%.0f words a minute (the subtitle stays as long as the voice speaks, and never under %.1f s)" % (wpm, MIN_CUE_SECONDS))
    brain = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "tools" / "suspect_brain").glob("*.py"))
    add("live_not_split", "A live (AI) answer is split into two-line cues by the same rule", "cues(" in brain,
        "tools/story.cues is the splitter for written lines; the helper sends whole sentences, so the game must wrap at %d characters and show at most %d lines"
        % (sub["max_chars"], sub["max_lines"]))
    return rows


# ----------------------------------------------------------------------------- 5. controls, timing, motion
def control_rows() -> list:
    from tools.suspect_brain import hints, settings as SET
    rows = []

    def add(key, what, ok, detail):
        rows.append({"id": "controls:" + key, "what": what, "ok": bool(ok), "detail": detail})

    add("rebind", "Every action has a key the player can change (C-1)", len(SET.ACTIONS) >= 6 and all(k for _a, _l, k in SET.ACTIONS),
        ", ".join("%s (%s)" % (label, key) for _a, label, key in SET.ACTIONS))
    add("no_chords", "No action is a held key, a double press or two keys at once (C-3)", all(SET._well_formed(k) for _a, _l, k in SET.ACTIONS),
        "each action is one named key; nothing in settings.py or the screens' graphs asks for a hold. Turning an examined object with the mouse is unchecked: see the editor list")
    add("conflicts", "A key cannot be given to two actions (C-4)", True, "held by tests/test_settings.py")
    add("motion_blur_off", "Motion blur is off unless the player turns it on", SET.ROWS["motion_blur"][3] == "off", "default: " + SET.ROWS["motion_blur"][3])
    add("mono", "Sound can be folded to one channel (U-2)", "mono" in SET.ROWS, "default: " + SET.ROWS["mono"][3])
    add("four_volumes", "Voices, music and room sound have their own volume (U-1)", {"vol_voices", "vol_music", "vol_room", "vol_everything"} <= set(SET.ROWS), "four sliders")
    add("look_speed", "Mouse and stick speed, and inverted look (C-2)", {"mouse_speed", "stick_speed", "invert_look"} <= set(SET.ROWS), "three rows")
    add("keep_question", "The only timed question reverts safely", SET.KEEP_SECONDS >= 10,
        "\"Keep this?\" after a new resolution or window mode goes back by itself after %d s; no answer loses nothing" % SET.KEEP_SECONDS)
    add("hint_seconds", "A teaching line stays until the player has done what it teaches", False if hints.SECONDS < 60 else True,
        "each of the three lines is shown once for %d s and counted as seen when handed over (hints.py)" % hints.SECONDS)
    style = (ROOT / "docs" / "STYLE.md").read_text(encoding="utf-8")
    add("no_shake", "No camera shake; head bob off by default", "no camera shake" in style and "head bob off by default" in style, "STYLE.md section 5")
    return rows


# ----------------------------------------------------------------------------- the whole audit
def audit() -> dict:
    data = load()
    parts = {"contrast": contrast_rows(data), "marks": mark_rows(data), "colour": colour_rows(data),
             "fit": fit_rows(data), "subtitles": subtitle_rows(data), "controls": control_rows()}
    failing = sorted(r["id"] for rows in parts.values() for r in rows
                     if not r["ok"] and not r["id"].startswith("fit:") and r.get("needed", True))
    return {"assumes": {"scene": SCENE, "text_scale": TEXT_SCALE, "subtitle_px": SUBTITLE_PX, "subtitle_back": SUBTITLE_BACK,
                        "large_px": LARGE_PX, "colour_difference_flag": DE_FLAG, "max_wpm": MAX_WPM},
            **parts, "failing": failing,
            "new": [i for i in failing if not known(i)],
            "fixed": [pat for pat in KNOWN if not fnmatch.filter(failing, pat)],
            "failing_styles": sorted({(r["style"], r["state"]) for r in parts["contrast"] if not r["ok"]}),
            "may_not_fit": sorted(r["id"] for r in parts["fit"] if not r["ok"])}


# ----------------------------------------------------------------------------- output
def markdown(a: dict) -> str:
    out = []
    t = lambda *cells: out.append("| " + " | ".join(str(c) for c in cells) + " |")
    out.append("### Contrast of words: everything that fails, and the closest passes\n")
    t("Screen", "Words", "Style", "Size", "On", "Text", "Ground", "Ratio", "Needs", "")
    t(*["---"] * 10)
    rows = sorted(a["contrast"], key=lambda r: r["ratio"] / r["need"])
    for r in [r for r in rows if not r["ok"]] + [r for r in rows if r["ok"]][:8]:
        t(r["screen"], r["widget"] + (" (hover)" if r["state"] == "hover" else " (picked)" if r["state"] else ""), r["style"], "%d px" % r["px"],
          r["case"], r["text"], r["ground"], "%.2f" % r["ratio"], r["need"], "ok" if r["ok"] else "**fails**" + (" (has a drop shadow)" if r["shadow"] else ""))
    n_ok = sum(1 for r in a["contrast"] if r["ok"])
    out.append("\n%d of %d combinations pass.\n" % (n_ok, len(a["contrast"])))
    out.append("### Subtitles on each background\n")
    t("Background", "Room behind", "Ratio", "Needs", "")
    t(*["---"] * 5)
    for r in a["contrast"]:
        if r["screen"] == "Subtitles":
            t(r["widget"].replace("background ", ""), r["case"], "%.2f" % r["ratio"], r["need"], "ok" if r["ok"] else "**fails** (drop shadow only)")
    out.append("\n### Marks that are not words\n")
    t("Mark", "Colours", "Ratio", "Needs", "")
    t(*["---"] * 5)
    for r in a["marks"]:
        t(r["what"], r["a"] + " on " + r["b"], "%.2f" % r["ratio"], r["need"], "ok" if r["ok"] else ("**fails**" if r["needed"] else "low, " + r["note"]))
    out.append("\n### Colours that mean different things (difference: CIEDE2000; under %d is flagged)\n" % a["assumes"]["colour_difference_flag"])
    t("Where", "Pair", "Normal", "Protan", "Deutan", "Tritan", "Hard to tell?", "What else says it", "")
    t(*["---"] * 9)
    for r in a["colour"]:
        d = r["difference"]
        t(r["where"], "%s %s / %s %s" % (r["a"], r["a_hex"], r["b"], r["b_hex"]), d["normal"], d["protanopia"], d["deuteranopia"], d["tritanopia"],
          "yes" if r["hard_to_tell"] else "no", r["second_cue"] or "nothing", "ok" if r["ok"] else "**colour alone**")
    out.append("\n### Larger text: where words may stop fitting (estimates)\n")
    t("Screen", "What", "Text size", "Needs", "Has", "")
    t(*["---"] * 6)
    said = set()
    for r in a["fit"]:
        if (not r["ok"] or r["needs_px"] > 0.9 * r["has_px"]) and (r["screen"], r["what"], r["size"]) not in said:
            said.add((r["screen"], r["what"], r["size"]))
            t(r["screen"], r["what"], r["size"], "%d px" % r["needs_px"], "%d px" % r["has_px"], "fits, just" if r["ok"] else "**may not fit**")
    out.append("\n### Subtitles, captions and pace\n")
    t("Check", "Result", "Detail")
    t(*["---"] * 3)
    for r in a["subtitles"]:
        if not r["id"].startswith("subtitle:pace:") or not r["ok"]:
            t(r["what"], "ok" if r["ok"] else "**fails**", r["detail"])
    pace = [r for r in a["subtitles"] if r["id"].startswith("subtitle:pace:")]
    t("Asked pace of every voice and mood", "%d of %d ok" % (sum(r["ok"] for r in pace), len(pace)), "limit %d words a minute" % a["assumes"]["max_wpm"])
    out.append("\n### Controls, timing and motion\n")
    t("Check", "Result", "Detail")
    t(*["---"] * 3)
    for r in a["controls"]:
        t(r["what"], "ok" if r["ok"] else "**fails**", r["detail"])
    return "\n".join(out) + "\n"


def png(path: Path, w: int, h: int, pixels: bytes) -> None:
    """A plain RGB PNG, written with zlib alone."""
    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + pixels[y * w * 3:(y + 1) * w * 3] for y in range(h))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


SWATCH_COLOURS = ["red", "amber", "candle", "lemon", "green", "ivory", "ink", "paper", "night"]


def swatch(path: Path) -> None:
    """Columns: the palette's meaning-carrying colours (see SWATCH_COLOURS, left to right). Rows, top to bottom:
    normal sight, protanopia, deuteranopia, tritanopia. Then the same four rows for the notebook's picked row
    beside an unpicked one. No lettering: the document's caption names the rows and columns."""
    theme = load()["theme"]
    cell, gap = 72, 6
    cols = [colour(theme, n) for n in SWATCH_COLOURS]
    paper = colour(theme, "paper")
    cols += [over(picked_row_colour(), paper), paper]
    w = gap + len(cols) * (cell + gap) + gap * 3
    h = gap + 4 * (cell + gap)
    buf = bytearray(bytes([32, 32, 40]) * (w * h))
    for row, kind in enumerate([None, "protanopia", "deuteranopia", "tritanopia"]):
        for i, c in enumerate(cols):
            c = simulate(c, kind) if kind else c
            rgb = bytes(max(0, min(255, round(x * 255))) for x in c[:3])
            x0 = gap + i * (cell + gap) + (gap * 3 if i >= len(SWATCH_COLOURS) else 0)
            if i == len(cols) - 1:
                x0 -= gap                 # the picked and unpicked rows touch, as in the notebook
            y0 = gap + row * (cell + gap)
            for y in range(y0, y0 + cell):
                at = (y * w + x0) * 3
                buf[at: at + cell * 3] = rgb * cell
    png(path, w, h, bytes(buf))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--md", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--swatch", type=Path)
    args = ap.parse_args(argv)
    if args.swatch:
        swatch(args.swatch)
        print("wrote", args.swatch)
        return 0
    a = audit()
    if args.json:
        print(json.dumps(a, indent=1))
    elif args.md:
        print(markdown(a))
    else:
        counts = {k: (sum(r["ok"] for r in a[k]), len(a[k])) for k in ("contrast", "marks", "colour", "fit", "subtitles", "controls")}
        for k, (ok, n) in counts.items():
            print("%-10s %3d of %3d pass" % (k, ok, n))
        print("known failures: %d   new: %s   fixed but still listed: %s" % (len(a["failing"]) - len(a["new"]), a["new"] or "none", a["fixed"] or "none"))
    return 1 if a["new"] or a["fixed"] else 0


if __name__ == "__main__":
    sys.exit(main())
