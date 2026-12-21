"""The look of Nocturne's screens, as data (docs/UI_SPEC.md).

This file is the source. It has no Unreal in it:

    python tools/unreal/ui/layout.py        writes theme.json, restyle.json and screens.json beside it

Inside the editor, `tools/unreal/style_ui.py` reads theme.json and restyle.json and
restyles the screens that already exist (interview, key, notebook, accusation) in place,
by widget name, without touching their variables or graphs. `tools/unreal/build_ui.py`
reads screens.json and builds the screens that do not exist yet (title, pause, the three-step accusation, the ending card). Sizes are pixels on a 1920 x 1080 canvas, as in docs/ui/mockups.html.
Every word a player reads is here, so it can be proofread in one place.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.suspect_brain import settings as SET  # noqa: E402  (what the Settings screen offers: one source for screen, graph and saved file)

UI = "/Game/Nocturne/UI"

# ----------------------------------------------------------------------------- theme
THEME = {
    "canvas": [1920, 1080],
    "colors": {                       # docs/STYLE.md section 1, Look A. sRGB hex, alpha last.
        "night": "#0E1A3A", "sea": "#14325C", "amber": "#F2A33A", "candle": "#FFC872", "lemon": "#E8C547",
        "red": "#C2375B", "stone": "#E9DCC3", "shadow": "#1A1420", "ink": "#141A33",
        "paper": "#F1E7D2", "paper2": "#E6D9BE", "paperlit": "#FFF8E6", "leather": "#3A2417",
        "ivory": "#F6F0E4", "dim": "#F6F0E49E", "faint": "#F6F0E49E", "rule": "#F2A33A8C",
        "inkdim": "#5B607A", "inkrule": "#141A3359", "green": "#2D5A3A",
        "shade": "#0A0A16B8", "shade_light": "#0A0A1680", "floor": "#0A0A16F5", "clear": "#00000000",
        "photo_lucia": "#3A2530", "photo_nico": "#2C2A3A", "photo_enzo": "#3A2A22",
    },
    "fonts": {                        # asset name under /Game/Nocturne/UI/Fonts -> file in art/fonts
        "Jost": "Jost-Regular.ttf", "JostMedium": "Jost-Medium.ttf", "JostLight": "Jost-Light.ttf",
        "Bodoni": "BodoniModa-Medium.ttf", "BodoniItalic": "BodoniModa-Italic.ttf",
        "Elite": "SpecialElite-Regular.ttf", "Hand": "HomemadeApple-Regular.ttf",
    },
    "font_dir": UI + "/Fonts",
    "px_to_size": 0.75,               # UMG font sizes are points at 96 dpi: 36 px on the mockup is size 27
    "text": {                         # name -> font, px, colour, letter spacing (1/1000 em), upper-case
        "title":     {"font": "Bodoni", "px": 168, "color": "ivory", "spacing": 200},
        "h1":        {"font": "Bodoni", "px": 64, "color": "ivory"},
        "h2":        {"font": "Bodoni", "px": 48, "color": "ivory"},
        "end":       {"font": "Bodoni", "px": 112, "color": "ivory", "spacing": 60},
        "italic":    {"font": "BodoniItalic", "px": 29, "color": "ivory"},
        "reveal":    {"font": "BodoniItalic", "px": 30, "color": "candle"},
        "caps":      {"font": "JostMedium", "px": 16, "color": "amber", "spacing": 280, "upper": True},
        "capsdim":   {"font": "JostMedium", "px": 15, "color": "dim", "spacing": 200, "upper": True},
        "menu":      {"font": "Jost", "px": 27, "color": "ivory", "spacing": 160, "upper": True},
        "body":      {"font": "Jost", "px": 21, "color": "dim"},
        "small":     {"font": "Jost", "px": 16, "color": "dim"},
        "subtitle":  {"font": "JostMedium", "px": 36, "color": "ivory", "shadow": True},
        "name":      {"font": "JostMedium", "px": 18, "color": "amber", "spacing": 280, "upper": True},
        "input":     {"font": "Jost", "px": 26, "color": "ivory"},
        "you":       {"font": "Jost", "px": 22, "color": "dim"},
        "prompt":    {"font": "Jost", "px": 21, "color": "ivory", "spacing": 100, "shadow": True},
        "btn":       {"font": "JostMedium", "px": 17, "color": "ivory", "spacing": 200, "upper": True},
        "btn_dark":  {"font": "JostMedium", "px": 17, "color": "ink", "spacing": 200, "upper": True},
        "btn_quiet": {"font": "JostMedium", "px": 15, "color": "dim", "spacing": 200, "upper": True},
        "btn_tab":   {"font": "JostMedium", "px": 13, "color": "ink", "spacing": 180, "upper": True},
        "btn_tabred": {"font": "JostMedium", "px": 13, "color": "red", "spacing": 180, "upper": True},
        "p_h":       {"font": "Bodoni", "px": 46, "color": "ink"},
        "p_h3":      {"font": "Bodoni", "px": 34, "color": "ink"},
        "p_body":    {"font": "Jost", "px": 21, "color": "ink"},
        "p_small":   {"font": "Jost", "px": 15, "color": "inkdim"},
        "p_caps":    {"font": "JostMedium", "px": 13, "color": "inkdim", "spacing": 220, "upper": True},
        "p_capsred": {"font": "JostMedium", "px": 12, "color": "red", "spacing": 220, "upper": True},
        "p_name":    {"font": "JostMedium", "px": 26, "color": "ink"},
        "p_status":  {"font": "Elite", "px": 18, "color": "green"},
        "type":      {"font": "Elite", "px": 19, "color": "ink"},
        "type_big":  {"font": "Elite", "px": 23, "color": "ink"},
        "type_dim":  {"font": "Elite", "px": 19, "color": "inkdim"},
        "hand":      {"font": "Hand", "px": 21, "color": "red"},
        "note":      {"font": "Elite", "px": 20, "color": "candle", "shadow": True},
        "hint":      {"font": "Jost", "px": 15, "color": "faint", "spacing": 60},
        "p_italic":  {"font": "BodoniItalic", "px": 26, "color": "ink"},
        "p_chosen":  {"font": "Bodoni", "px": 34, "color": "red"},
        "btn_light": {"font": "JostMedium", "px": 17, "color": "ivory", "spacing": 200, "upper": True},
        "p_accuse":  {"font": "Bodoni", "px": 38, "color": "ink"},
    },
    "buttons": {                      # kind -> fill, hover fill, outline colour, outline px, label style, padding
        "plain":   {"fill": "#0E1A3A8C", "hover": "#14325CCC", "line": "rule", "w": 1, "text": "btn", "pad": [30, 16, 30, 16]},
        "primary": {"fill": "amber", "hover": "candle", "line": "amber", "w": 1, "text": "btn_dark", "pad": [30, 16, 30, 16]},
        "danger":  {"fill": "red", "hover": "#A82E4E", "line": "red", "w": 1, "text": "btn", "pad": [30, 16, 30, 16]},
        "quiet":   {"fill": "clear", "hover": "#F6F0E41A", "line": "clear", "w": 0, "text": "btn_quiet", "pad": [12, 10, 12, 10]},
        "menu":    {"fill": "clear", "hover": "#F2A33A26", "line": "clear", "w": 0, "text": "menu", "pad": [0, 12, 40, 12]},
        "paper":   {"fill": "paper", "hover": "paperlit", "line": "ink", "w": 1, "text": "btn_dark", "pad": [22, 12, 22, 12]},
        "paper_primary": {"fill": "amber", "hover": "candle", "line": "ink", "w": 1, "text": "btn_dark", "pad": [22, 12, 22, 12]},
        "paper_quiet": {"fill": "clear", "hover": "#141A331A", "line": "clear", "w": 0, "text": "p_small", "pad": [10, 8, 10, 8]},
        "paper_danger": {"fill": "red", "hover": "#A82E4E", "line": "red", "w": 1, "text": "btn_light", "pad": [22, 12, 22, 12]},
        "tab":     {"fill": "paper2", "hover": "paper", "line": "clear", "w": 0, "text": "btn_tab", "pad": [16, 9, 16, 9]},
        "tabred":  {"fill": "paper2", "hover": "paper", "line": "clear", "w": 0, "text": "btn_tabred", "pad": [16, 9, 16, 9]},
        "service": {"fill": "clear", "hover": "paperlit", "line": "inkrule", "w": 1, "text": "p_name", "pad": [20, 18, 20, 16]},
        "row":     {"fill": "clear", "hover": "#F2A33A38", "line": "clear", "w": 0, "text": "type", "pad": [10, 8, 10, 6]},
        "photo":   {"fill": "paper", "hover": "paperlit", "line": "clear", "w": 0, "text": "p_h3", "pad": [16, 16, 16, 22]},
    },
}

# ----------------------------------------------------------------------------- builders
def n(kind, name, *kids, var=False, slot=None, **props):
    d = {"type": kind, "name": name}
    if var:
        d["var"] = True
    if slot:
        d["slot"] = slot
    d.update({k: v for k, v in props.items() if v is not None})
    if kids:
        d["children"] = list(kids)
    return d

FULL = {"anchor": [0, 0, 1, 1], "offsets": [0, 0, 0, 0]}
def text(name, words, style, var=False, wrap=False, just=None, color=None, hidden=False, **slot):
    return n("TextBlock", name, var=var, slot=slot or None, text=words, style=style, wrap=wrap or None, just=just,
             color=color, hidden=hidden or None)
def border(name, kid=None, color="clear", pad=None, var=False, hidden=False, line=None, width=None, height=None, slot=None, **more):
    """`line` is [colour, px]: a thin outline. `width`/`height` fix the size (the builder wraps it in a SizeBox)."""
    return n("Border", name, *([kid] if kid else []), var=var, slot=slot or more or None, color=color, pad=pad,
             hidden=hidden or None, line=line, width=width, height=height)
def vbox(name, *kids, var=False, width=None, slot=None, **more):
    return n("VerticalBox", name, *kids, var=var, slot=slot or more or None, width=width)
def hbox(name, *kids, var=False, **slot):
    return n("HorizontalBox", name, *kids, var=var, slot=slot or None)
def button(name, label, kind="plain", **slot):
    return n("Button", name, text(name + "Label", label, THEME["buttons"][kind]["text"], var=True), var=True, slot=slot or None, btn=kind)
def rule(name, color="rule", size=None, **slot):
    return n("Border", name, slot=slot or None, color=color, height=1, width=(size or [None])[0])
def spacer(name, w=0, h=0, **slot):
    return n("Spacer", name, slot=slot or None, size=[w, h])
def scroll(name, *kids, horizontal=False, var=True, **slot):
    return n("ScrollBox", name, *kids, var=var, slot=slot or None, horizontal=horizontal or None)
def modal(*kids, shade="shade", blur=14):
    """The world blurred and dimmed behind a screen."""
    return n("CanvasPanel", "Root",
             n("BackgroundBlur", "Blur", slot=FULL, blur=blur),
             border("Shade", color=shade, **FULL), *kids)

BRAIN = "http://127.0.0.1:8765"
BP = "/Game/Nocturne/Blueprints"

# ----------------------------------------------------------------------------- new screens (build_ui.py)
def title():
    return n("CanvasPanel", "Root",
        border("Veil", color="#0E1A3AB3", **FULL),
        vbox("Block",
            text("Over", "Capri  ·  18 August 1962", "caps"),
            text("Name", "NOCTURNE", "title", pad=[0, 14, 0, 0]),
            rule("Rule", size=[560, 1], pad=[0, 30, 0, 26], h="left"),
            # Shown only when a night was left unfinished (tools/suspect_brain/saves.py). The line beside it is the helper's.
            border("ContinueRow",
                hbox("ContinueBox", button("BtnContinue", "Continue the night", "menu"),
                     text("SaveLine", "", "small", var=True, v="center")),
                var=True, hidden=True, h="left"),
            button("BtnBegin", "Begin the night", "menu", h="left"),
            # Begin, with a night already kept: asked once, in place, before anything is written over.
            border("NewNight",
                vbox("NewNightBox",
                    text("NewNightText", "Begin a new night? The night you left will be written over.", "body", wrap=True, pad=[0, 0, 0, 14]),
                    hbox("NewNightButtons", button("BtnNewNight", "Begin a new night", "plain"),
                         button("BtnKeepNight", "Keep the night I left", "quiet", pad=[10, 0, 0, 0], v="center")),
                    width=640),
                color="#0E1A3ACC", pad=[24, 18, 24, 18], line=["rule", 1], var=True, hidden=True, h="left"),
            hbox("AiRow", button("BtnAI", "AI service", "menu"),
                 text("AiLine", "", "small", var=True, v="center"), h="left"),
            button("BtnSettings", "Settings", "menu", h="left"),
            button("BtnCredits", "Credits", "menu", h="left"),
            button("BtnQuit", "Leave", "menu", h="left"),
            anchor=[0, 0, 0, 0], pos=[150, 290], auto=True),
        text("Foot", "A murder mystery for one detective", "small", anchor=[1, 1, 1, 1], align=[1, 1], pos=[-150, -64], auto=True))

def pause():
    return modal(
        vbox("Block",
            text("Over", "Paused", "caps", pad=[0, 0, 0, 26]),
            button("BtnResume", "Back to the villa", "menu", h="left"),
            button("BtnNotebook", "Notebook", "menu", h="left"),
            button("BtnAI", "AI service", "menu", h="left"),
            button("BtnSettings", "Settings", "menu", h="left"),
            button("BtnTitle", "Return to the title", "menu", h="left"),
            # "The night is kept as you go": set by BP_Detective.OnSaved once the helper has written it.
            text("SaveLine", "", "small", var=True, pad=[0, 22, 0, 0]),
            anchor=[0, 0.5, 0, 0.5], align=[0, 0.5], pos=[150, 0], auto=True),
        shade="shade_light")

def accusation():
    """Three steps on one ivory page; only one step shows at a time. The old WBP_Accuse stays as it is."""
    def step(name, *kids, hidden=False):
        return border(name, vbox(name + "Box", *kids), var=True, hidden=hidden)
    names = [button(k, label, "photo", pad=[0, 0, 16, 0]) for k, label in
             (("BtnLucia", "Lucia Vale"), ("BtnNico", "Nico Serra"), ("BtnEnzo", "Enzo Rinaldi"))]
    return n("CanvasPanel", "Root",
        border("Shade", color="#0A0A16E0", **FULL),
        border("Panel",
            vbox("Steps",
                step("StepWho",
                    text("WhoOver", "The accusation  ·  one of three", "p_caps"),
                    text("WhoHead", "Who killed Arturo Vale?", "p_h", pad=[0, 10, 0, 8]),
                    text("WhoBody", "Name one of the three. What is in your notebook is what counts.", "p_body", wrap=True, pad=[0, 0, 0, 26]),
                    hbox("Names", *names),
                    text("Chosen", "No one named yet.", "p_chosen", var=True, pad=[0, 26, 0, 20]),
                    hbox("WhoButtons", button("BtnNext", "Say why", "paper_primary"),
                         button("BtnBack", "Not yet", "paper_quiet", pad=[8, 0, 0, 0], v="center"))),
                step("StepWhy",
                    text("WhyOver", "The accusation  ·  two of three", "p_caps"),
                    text("WhyHead", "", "p_chosen", var=True, pad=[0, 10, 0, 8]),
                    text("WhyBody", "Say how it was done, when, and why, in your own words. A few sentences will do.", "p_body", wrap=True, pad=[0, 0, 0, 16]),
                    n("MultiLineEditableTextBox", "Reason", var=True, style="type_big", field="paper", height=210,
                      hint="How did they do it, when, and why?"),
                    # The picker (ui_text "accuse.attach"): up to three notebook lines laid beside the words.
                    # Only these are sent as attached; never the whole notebook, which would make the judge too kind.
                    text("AttachHead", "Lay notebook entries beside your words", "p_caps", pad=[0, 18, 0, 8]),
                    hbox("PickRow", button("BtnPickPrev", "Earlier", "paper_quiet", v="center"),
                         button("BtnPickNext", "Later", "paper_quiet", pad=[8, 0, 16, 0], v="center"),
                         text("PickTitle", "", "p_body", var=True, v="center", pad=[0, 0, 16, 0]),
                         button("BtnLay", "Lay it down, or take it back", "paper", v="center")),
                    text("LaidList", "", "p_italic", var=True, wrap=True, pad=[0, 10, 0, 0]),
                    text("WhyNote", "", "p_body", var=True, wrap=True, pad=[0, 14, 0, 10]),
                    hbox("WhyButtons", button("BtnRead", "Read it back", "paper_primary"),
                         button("BtnChange", "Change the name", "paper_quiet", pad=[8, 0, 0, 0], v="center")),
                    hidden=True),
                step("StepSay",
                    text("SayOver", "The accusation  ·  three of three", "p_caps"),
                    text("SayHead", "", "p_chosen", var=True, pad=[0, 10, 0, 12]),
                    border("SayPage", text("SayReason", "", "type", var=True, wrap=True), color="paperlit", pad=[20, 16, 20, 16], line=["inkrule", 1]),
                    text("SayLaid", "", "p_italic", var=True, wrap=True, pad=[0, 12, 0, 0]),
                    text("SayWarn", "Say it in front of everyone. Once said, it cannot be unsaid.", "p_italic", wrap=True, pad=[0, 22, 0, 6]),
                    text("SayNote", "", "p_body", var=True, wrap=True, pad=[0, 0, 0, 12]),
                    hbox("SayButtons", button("BtnSay", "Say it in front of everyone", "paper_danger"),
                         button("BtnEdit", "Change the words", "paper_quiet", pad=[8, 0, 0, 0], v="center")),
                    hidden=True)),
            color="paper", pad=[60, 48, 60, 40], anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[1040, 800]))

def ending():
    """One ending card, full screen, in end-title type. The words come from the brain."""
    return n("CanvasPanel", "Root",
        border("Night", color="#080612F2", **FULL),
        vbox("Card",
            text("EndTitle", "", "end", var=True, just="center", h="center"),
            rule("EndRule", size=[420, 1], pad=[0, 30, 0, 30], h="center"),
            border("EndWidth", text("EndText", "", "italic", var=True, wrap=True, just="center"), width=980, h="center"),
            text("Fine", "Fine", "caps", var=True, just="center", pad=[0, 44, 0, 34], h="center"),
            hbox("EndButtons", button("BtnRetry", "Make your case once more", "plain", pad=[0, 0, 16, 0]),
                 button("BtnTitle", "Return to the title", "quiet", v="center"), h="center"),
            anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], auto=True))

SETTINGS_TABS = [(t, title) for t, title, _ in SET.TABS]
SETTINGS_TABS.insert(1, ("ai", "AI service"))                      # S-1: the tabs; the AI tab says where the player's words go
# Where the player's voice goes (docs/SPEAKING.md): said on the check screen and in Settings, in the same words.
VOICE_LINE = ("Your voice is turned into words on this PC. It is not recorded and it never leaves this PC: "
              "only the words go on, as if you had typed them.")
AI_LINE = ("What you say or type to a suspect is sent, as words, to the AI service you chose, to write their answers. Nocturne runs no "
           "server; your notebook and saved game stay on this PC. If you chose the AI on this PC, nothing you type leaves it.")

# The "Change" button of a key row (D59): the engine's own key catcher, so a Blueprint gets the pressed key itself
# (a Blueprint cannot make a key from a saved name). It catches one plain key: no gamepad, no Shift+ chords, and
# Escape gives up. Its own words are only "Change" and "Press a key"; the row's value is the helper's words.
KEY_PICK = {"idle": "Change", "listening": "Press a key", "escape": ["Escape"], "gamepad": False, "modifiers": False}
def key_pick(action):
    return n("InputKeySelector", "KeyPick_" + action, var=True, slot={"pad": [12, 0, 0, 0], "v": "center"},
             pick="paper", width=170, **KEY_PICK)


def settings_screen():
    """One ivory card, six tabs, one row per setting: its name, "less", the value, "more" (docs/release/SETTINGS_MENU.md).
    Rows are buttons and text only, so mouse, keyboard and gamepad all work the same way (S-6)."""
    def row(key, label):
        return hbox("Row_" + key,
                    text("Lbl_" + key, label, "p_body", v="center", fill=1),
                    button("BtnLess_" + key, "‹", "paper", v="center"),
                    border("ValBox_" + key, text("Val_" + key, "", "p_name", var=True, just="center"), width=330, v="center"),
                    button("BtnMore_" + key, "›", "paper", v="center"),
                    pad=[0, 0, 0, 10])
    def tab(name, *kids, hidden=True):
        return border("Tab_" + name, vbox("TabBox_" + name, *kids), var=True, hidden=hidden)
    tabs = []
    for name, _title, rows in SET.TABS:
        kids = [row(key, label) for key, label, _c, _d in rows]
        if name == "controls":
            kids.append(text("KeysHead", "Keys", "p_caps", pad=[0, 14, 0, 8]))
            kids += [hbox("Row_key_" + a, text("Lbl_key_" + a, label, "p_body", fill=1),
                          border("ValBox_key_" + a, text("Val_key_" + a, "", "type_big", var=True, just="center"), width=330),
                          key_pick(a),
                          pad=[0, 0, 0, 6]) for a, label, _k in SET.ACTIONS]
        kids.append(text("Note_" + name, "", "p_small", var=True, wrap=True, pad=[0, 10, 0, 12]))
        if name == "speaking":
            kids.append(text("VoiceWords", VOICE_LINE, "p_small", wrap=True, pad=[0, 0, 0, 14]))
            kids.append(button("BtnMicCheck", "Check the microphone", "paper", h="left", pad=[0, 0, 0, 8]))
        kids.append(button("BtnReset_" + name, "Reset this tab", "paper_quiet", h="left"))
        tabs.append(tab(name, *kids, hidden=name != "picture"))
    tabs.insert(1, tab("ai",
        text("AiWords", AI_LINE, "p_body", wrap=True, pad=[0, 0, 0, 22])))
    return modal(
        border("Panel",
            vbox("Stack",
                text("Head", "Settings", "p_h"),
                hbox("Tabs", *[button("BtnTab_" + t, title, "tab", pad=[0, 0, 8, 0]) for t, title in SETTINGS_TABS], pad=[0, 14, 0, 22]),
                *tabs,
                border("KeepPanel",
                    hbox("KeepRow", text("KeepText", "Keep this?", "p_h3", var=True, v="center", pad=[0, 0, 24, 0]),
                         button("BtnKeep", "Keep it", "paper_primary"),
                         button("BtnGoBack", "Go back", "paper", pad=[10, 0, 0, 0])),
                    color="paperlit", pad=[20, 14, 20, 14], line=["inkrule", 1], var=True, hidden=True),
                spacer("Gap", h=18),
                button("BtnDone", "Done", "paper_primary", h="left")),
            color="paper", pad=[60, 44, 60, 36], anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[1180, 900]))

def mic_check():
    """Before the first question: put on a headset, say one line, see that it was heard (docs/SPEAKING.md).
    An ivory card like the key screen. Two steps on one card; only one shows at a time. Every word that changes
    comes from the helper (tools/suspect_ear), so this screen and the tests read the same lines."""
    def step(name, *kids, hidden=False):
        return border(name, vbox(name + "Box", *kids), var=True, hidden=hidden)
    return modal(
        border("Panel",
            vbox("Stack",
                text("Over", "Before you question anyone", "p_caps"),
                text("Head", "Put on a headset", "p_h", pad=[0, 10, 0, 10]),
                text("Body", "Tonight you question them aloud, in your own voice, and they answer in theirs. "
                             "They hear how you say a thing as well as what you say.", "p_body", wrap=True, pad=[0, 0, 0, 26]),
                step("StepHow",
                    text("HowOver", "How are you listening?", "p_caps", pad=[0, 0, 0, 12]),
                    hbox("HowButtons", button("BtnHeadset", "On a headset", "paper_primary"),
                         button("BtnSpeakers", "On speakers", "paper", pad=[10, 0, 0, 0]),
                         button("BtnType", "I would rather type", "paper_quiet", pad=[10, 0, 0, 0], v="center")),
                    text("HowNote", "On speakers you hold a key while you speak, so the microphone does not hear the game. "
                                    "You can change any of this in Settings.", "p_small", wrap=True, pad=[0, 16, 0, 0])),
                step("StepSay",
                    text("SayOver", "Say this aloud", "p_caps"),
                    text("SayLine", "“Good evening. I have a few questions.”", "p_accuse", pad=[0, 8, 0, 18]),
                    # The level: one bar that grows from its middle (the graph sets its scale, 0 to 1).
                    border("MeterBack", border("MeterFill", color="green", var=True, height=10), color="paper2", line=["inkrule", 1],
                           width=560, h="left"),
                    text("CheckLine", "", "p_body", var=True, wrap=True, pad=[0, 16, 0, 6]),
                    text("HeardLine", "", "type", var=True, wrap=True, pad=[0, 0, 0, 18]),
                    hbox("SayButtons", button("BtnBegin", "Begin", "paper_primary"),
                         button("BtnAgain", "Try again", "paper", pad=[10, 0, 0, 0]),
                         button("BtnTypeInstead", "Type instead", "paper_quiet", pad=[10, 0, 0, 0], v="center")),
                    hidden=True),
                spacer("Gap", h=22),
                text("VoiceWords", VOICE_LINE, "p_small", wrap=True)),
            color="paper", pad=[64, 50, 64, 40], anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[980, 660]))

def walk_view():
    """What is on screen while the detective walks (docs/FIRST_NIGHT.md; UI_SPEC.md section 4.3). Nothing here can
    be clicked. The aim dot; under it, one label for what the key would do now; a written line a suspect says
    across the room; and the Inspector's card, which is how the three teaching lines are shown: the role card
    Arturo dealt the player, turned up for a few seconds with one line on it. All words come from the helper."""
    def cap(name, style, line):
        return border(name + "Cap", text(name, "", style, var=True), pad=[12, 4, 12, 4], line=[line, 1], var=True, v="center")
    return n("CanvasPanel", "Root", n("CanvasPanel", "All",
        border("AimDot", color="dim", anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[6, 6]),
        border("PromptRow",
            hbox("PromptBox", cap("PromptKey", "btn", "ivory"), text("PromptWords", "", "prompt", var=True, pad=[14, 0, 0, 0], v="center")),
            color="shade", pad=[14, 8, 18, 8],        # words straight on a lit wall fail contrast (ACCESSIBILITY.md F-3)
            var=True, hidden=True, anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0], pos=[0, 150], auto=True),
        border("SayRow",
            vbox("SayBox", text("SayName", "", "name", var=True, just="center", h="center"),
                 text("SayWords", "", "subtitle", var=True, wrap=True, just="center", pad=[0, 8, 0, 0], h="center"), width=1200),
            color="shade", pad=[28, 14, 28, 16],
            var=True, hidden=True, anchor=[0.5, 1, 0.5, 1], align=[0.5, 1], pos=[0, -110], auto=True),
        border("Card",
            vbox("CardBox",
                text("CardOver", "L'Ispettore", "p_caps"),
                rule("CardRule", color="inkrule", pad=[0, 8, 0, 12]),
                hbox("CardLine", cap("CardKey", "btn_dark", "ink"),
                     text("CardWords", "", "p_body", var=True, wrap=True, pad=[14, 0, 0, 0], v="center", fill=1)),
                width=470),
            color="paper", pad=[26, 18, 26, 20], line=["inkrule", 1], var=True, hidden=True,
            anchor=[0, 1, 0, 1], align=[0, 1], pos=[72, -96], auto=True),
        var=True, slot=FULL))

GRAPH_HEAD = """; WBP_Settings: the Settings screen. GENERATED by tools/unreal/ui/layout.py from tools/suspect_brain/settings.py:
; change those and run layout.py, do not edit this file. Write onto /Game/Nocturne/UI/WBP_Settings after build_ui.py.
; Variables (added by build_ui.py): Request (HttpRequestProxyObject), KeepLeft (Float); for the Keys list (D59,
; tools/unreal/keys/apply_keys.ps1): KeyRequest (HttpRequestProxyObject), PendingKey (Key), PendingAction (String).
; Every press is sent to the helper; its answer is lines (settings.py says what each means):
;   set<t>key<t>words<t>can_less<t>can_more   note<t>tab<t>words   cmd<t>console command
;   confirm<t>seconds<t>question (0 seconds: take the question down)   vol<t>group<t>0..1   opt<t>key<t>value
;   map<t>mapping<t>action (give PendingKey to that mapping, only if PendingAction is still that action: a key caught
;   for another row since then is not this answer's)   unmap<t>mapping (put it back on its own key)
; vol and opt lines are passed to BP_Detective.ApplySetting, which is where the game acts on them; map and unmap to
; BP_Detective.MapKey and UnmapKey (tools/unreal/keys/bp_detective_keys.dsl), which change the game's input.
; Tick is the 15-second clock
; (Tick still runs while the game is paused; a Delay would not).

(event `self.Construct`
{HIDE}
  (`self.Ask` "/bp/settings" "GET"))

(event `Ask`
  (params (Path :type String) (Verb :type String))
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` {URL} Verb (make `HttpHeader`) ""))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnAnswer`)))

(event `OnAnswer`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (for row (`KismetStringLibrary.ParseIntoArray` Response "<br>" true)
      (bind f (`KismetStringLibrary.ParseIntoArray` row "<t>" false))
      (if (and {IS_SET} (> (`KismetArrayLibrary.Array_Length` f) 4))
        (`self.ShowRow` {F1} {F2} {CAN_LESS} {CAN_MORE}))
      (if (and {IS_NOTE} (> (`KismetArrayLibrary.Array_Length` f) 2))
        (`self.ShowNote` {F1} {F2}))
      (if (and {IS_CMD} (> (`KismetArrayLibrary.Array_Length` f) 1))
        (`KismetSystemLibrary.ExecuteConsoleCommand` {F1}))
      (if (and {IS_CONFIRM} (> (`KismetArrayLibrary.Array_Length` f) 2))
        (`TextBlock.SetText` (`self.KeepText`) (`KismetTextLibrary.Conv_StringToText` {F2}))
        (set `self.KeepLeft` (`KismetStringLibrary.Conv_StringToDouble` {F1}))
        (if (> (`self.KeepLeft`) 0.0)
          (`Widget.SetVisibility` (`self.KeepPanel`) "Visible")
          (else (`Widget.SetVisibility` (`self.KeepPanel`) "Collapsed"))))
      (if (and (or {IS_VOL} {IS_OPT}) (> (`KismetArrayLibrary.Array_Length` f) 2))
        (bind det (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
        (`/Game/Nocturne/Blueprints/BP_Detective.ApplySetting` det {F0} {F1} {F2}))
      (if (and (and {IS_MAP} (> (`KismetArrayLibrary.Array_Length` f) 2)) (`KismetStringLibrary.EqualEqual_StrStr` {F2} (`self.PendingAction`)))
        (bind kdet (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
        (`/Game/Nocturne/Blueprints/BP_Detective.MapKey` kdet {F1} (`self.PendingKey`)))
      (if (and {IS_UNMAP} (> (`KismetArrayLibrary.Array_Length` f) 1))
        (bind udet (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
        (`/Game/Nocturne/Blueprints/BP_Detective.UnmapKey` udet {F1})))))

; The Keys list (D59). A key row's Change button is the engine's key catcher: it hands over the key itself, which is
; kept in PendingKey while the helper is asked whether it may be used (by its shown name, the only name a Blueprint
; can read). Only a "map" line in the answer gives it to the game's input. The button goes back to saying "Change".
(event `CaughtKey`
  (params (Action :type String) (Chord :type "InputChord Structure"))
  (bind (ck _ks _kc _ka _kcmd) (break `InputChord` Chord))
  (if (`KismetInputLibrary.Key_IsValid` ck)        ; an empty chord (the button set back to "Change") is no key
    (set `self.PendingKey` ck)
    (set `self.PendingAction` Action)
    (bind kreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject` {KEY_URL} "POST" (make `HttpHeader`) (`KismetTextLibrary.Conv_TextToString` (`KismetInputLibrary.Key_GetDisplayName` ck true))))
    (set `self.KeyRequest` kreq)
    (add `HttpRequestProxyObject.OnRequestComplete` kreq (delegate `OnAnswer`))))

; Waiting for a key, the tab's note says for what; when the wait ends the helper chooses the note (settings.listen).
(event `Listening`
  (params (Action :type String) (bOn :type Boolean))
  (if bOn
    (`self.Ask` (`KismetStringLibrary.Concat_StrStr` "/bp/settings/listen?action=" Action) "POST")
    (else (`self.Ask` "/bp/settings/listen?action=" "POST"))))

; "Keep this?" goes back by itself after 15 seconds (S-3).
(event `self.Tick`
  (params (MyGeometry) (InDeltaTime))
  (if (`Widget.IsVisible` (`self.KeepPanel`))
    (set `self.KeepLeft` (- (`self.KeepLeft`) InDeltaTime))
    (if (< (`self.KeepLeft`) 0.0)
      (`self.AnswerKeep` "0"))))

(event `AnswerKeep`
  (params (Yes :type String))
  (`Widget.SetVisibility` (`self.KeepPanel`) "Collapsed")
  (`self.Ask` {KEEP_PATH} "POST"))

(event `self.BtnKeep.OnClicked`
  (`self.AnswerKeep` "1"))

(event `self.BtnGoBack.OnClicked`
  (`self.AnswerKeep` "0"))

(event `ShowTab`
  (params (Name :type String))
{TABS})

(event `ShowRow`
  (params (Key :type String) (Words :type String) (CanLess :type Boolean) (CanMore :type Boolean))
{ROWS})

(event `ShowNote`
  (params (Key :type String) (Words :type String))
{NOTES})

; Done: a question still open counts as "go back". The screen underneath (title or pause menu) has the mouse again.
(event `self.BtnDone.OnClicked`
  (if (`Widget.IsVisible` (`self.KeepPanel`))
    (`self.AnswerKeep` "0"))
  (`Widget.RemoveFromParent` self))
"""

MIC_CHECK_BUTTON = """; The Speaking tab's way back to the microphone check. It opens over this screen and is removed by its own buttons.
(event `self.BtnMicCheck.OnClicked`
  (bind mpc (`UserWidget.GetOwningPlayer` self))
  (bind mw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_MicCheck.WBP_MicCheck_C" :`OwningPlayer` mpc))
  (`UserWidget.AddToViewport` mw 14)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` mpc mw "DoNotLock" false))
"""

def settings_graph():
    """The Settings screen's graph, written out from the same list of rows. The graph is small on purpose: every press
    goes to the helper (tools/suspect_brain/settings.py), and the answer says what to show and what to do."""
    cat = lambda a, b: "(`KismetStringLibrary.Concat_StrStr` %s %s)" % (a, b)
    eq = lambda a, b: "(`KismetStringLibrary.EqualEqual_StrStr` %s %s)" % (a, b)
    get = lambda i: "(`KismetArrayLibrary.Array_Get` f %d)" % i
    fill = {
        "URL": cat("(`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))", "Path"),
        "F0": get(0), "F1": get(1), "F2": get(2),
        "IS_SET": eq(get(0), '"set"'), "IS_NOTE": eq(get(0), '"note"'), "IS_CMD": eq(get(0), '"cmd"'),
        "IS_CONFIRM": eq(get(0), '"confirm"'), "IS_VOL": eq(get(0), '"vol"'), "IS_OPT": eq(get(0), '"opt"'),
        "CAN_LESS": eq(get(3), '"1"'), "CAN_MORE": eq(get(4), '"1"'),
        "KEEP_PATH": cat('"/bp/settings/keep?yes="', "Yes"),
        "IS_MAP": eq(get(0), '"map"'), "IS_UNMAP": eq(get(0), '"unmap"'),
        "KEY_URL": cat("(`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))",
                       cat('"/bp/settings/bind?action="', "Action")),
    }
    # Blueprints cannot look a widget up by name, so each row, note and tab gets its own line here.
    T = lambda w: "(`KismetTextLibrary.Conv_StringToText` %s)" % w
    rows, notes, tabs = [], [], []
    for t, _title, trows in SET.TABS:
        notes.append('  (if %s\n    (`TextBlock.SetText` (`self.Note_%s`) %s))' % (eq("Key", '"%s"' % t), t, T("Words")))
        for key, _l, _c, _d in trows:
            rows.append('  (if %s\n    (`TextBlock.SetText` (`self.Val_%s`) %s)\n    (`Widget.SetIsEnabled` (`self.BtnLess_%s`) CanLess)\n    (`Widget.SetIsEnabled` (`self.BtnMore_%s`) CanMore))'
                        % (eq("Key", '"%s"' % key), key, T("Words"), key, key))
    for a, _label, _k in SET.ACTIONS:
        rows.append('  (if %s\n    (`TextBlock.SetText` (`self.Val_key_%s`) %s))' % (eq("Key", '"key_%s"' % a), a, T("Words")))
    for t, _ in SETTINGS_TABS:
        tabs.append('  (if %s\n    (`Widget.SetVisibility` (`self.Tab_%s`) "Visible")\n    (else (`Widget.SetVisibility` (`self.Tab_%s`) "Collapsed")))' % (eq("Name", '"%s"' % t), t, t))
    # Rows the game cannot act on are taken off the screen (settings.HIDDEN). The rows are not variables, so each is
    # reached from a widget inside it that is.
    up = lambda w: "(`Widget.GetParent` %s)" % w
    gone = lambda w: '  (`Widget.SetVisibility` %s "Collapsed")' % w
    hide = [gone(up("(`self.BtnLess_%s`)" % k)) for k in SET.HIDDEN if k in SET.ROWS]
    fill["HIDE"] = "\n".join(hide) or "  ; nothing is hidden"
    fill["ROWS"], fill["NOTES"], fill["TABS"] = "\n".join(rows), "\n".join(notes), "\n".join(tabs)
    out = GRAPH_HEAD
    for k, v in fill.items():
        out = out.replace("{" + k + "}", v)
    parts = [out]
    for t, _ in SETTINGS_TABS:
        parts.append('(event `self.BtnTab_%s.OnClicked`\n  (`self.ShowTab` "%s"))\n' % (t, t))
    parts.append(MIC_CHECK_BUTTON)
    for a, _label, _k in SET.ACTIONS:
        parts.append('(event `self.KeyPick_%s.OnKeySelected`\n  (params (SelectedKey))\n  (`self.CaughtKey` "%s" SelectedKey)\n'
                     '  (`InputKeySelector.SetSelectedKey` (`self.KeyPick_%s`) (make `InputChord`)))\n' % (a, a, a))
        parts.append('(event `self.KeyPick_%s.OnIsSelectingKeyChanged`\n  (`self.Listening` "%s" (`InputKeySelector.GetIsSelectingKey` (`self.KeyPick_%s`))))\n' % (a, a, a))
    for t, _title, rows in SET.TABS:
        parts.append('(event `self.BtnReset_%s.OnClicked`\n  (`self.Ask` "/bp/settings/reset?tab=%s" "POST"))\n' % (t, t))
        for key, _l, _c, _d in rows:
            for btn, d in (("Less", "-1"), ("More", "1")):
                parts.append('(event `self.Btn%s_%s.OnClicked`\n  (`self.Ask` "/bp/settings/step?key=%s&dir=%s" "POST"))\n' % (btn, key, key, d))
    return "\n".join(parts)

EXTRA_GRAPHS = {     # one-entry changes to graphs the PC session wrote; write them after the original file
    UI + "/WBP_KeySetup": "wbp_keysetup_ui.dsl",
    UI + "/WBP_Notebook": "wbp_notebook_ui.dsl",      # Accuse opens the three-step screen
}
CREDITS_TEXT = Path(__file__).resolve().parents[3] / "docs" / "release" / "credits_screen.txt"

def credits_screen():
    """The credits, word for word from docs/release/credits_screen.txt (made by tools/release/credits.py from the
    licence lists; docs/release/CREDITS_PROCESS.md). One line of the file is one line of text here, so nothing an
    author is owed can be dropped or reworded on the way to the screen. Reached from the title."""
    kids = []
    for i, line in enumerate(CREDITS_TEXT.read_text(encoding="utf-8").splitlines()):
        words = line.strip()
        if not words:
            kids.append(spacer("Gap%03d" % i, h=14))
        elif line.startswith("    "):
            kids.append(text("Line%03d" % i, words, "p_small", wrap=True, pad=[28, 0, 0, 4]))
        elif i == 0:
            kids.append(text("Line%03d" % i, words, "p_h"))
        elif words.upper() == words and len(words) < 40:
            kids.append(text("Line%03d" % i, words, "p_caps", pad=[0, 8, 0, 0]))
        else:
            kids.append(text("Line%03d" % i, words, "p_body", wrap=True))
    return modal(
        border("Panel",
            vbox("Stack",
                scroll("Lines", *kids, var=False, fill=1),
                spacer("Gap", h=18),
                button("BtnBack", "Back", "paper_primary", h="left")),
            color="paper", pad=[60, 44, 60, 36], anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[1180, 900]))

SCREENS = {
    "WBP_Title": {"tree": title(), "zorder": 5, "graph": "wbp_title.dsl",
                  "variables": {"Request": "object:Object", "bReady": "Boolean", "SaveRequest": "object:Object", "bHasSave": "Boolean"}},
    "WBP_Pause": {"tree": pause(), "zorder": 8, "graph": "wbp_pause.dsl", "variables": {}},
    "WBP_Ending": {"tree": ending(), "zorder": 30, "graph": "wbp_ending.dsl", "variables": {}},
    "WBP_Settings": {"tree": settings_screen(), "zorder": 12, "graph": "wbp_settings.dsl",
                     "variables": {"Request": "object:Object", "KeepLeft": "Float", "KeyRequest": "object:Object",
                                   "PendingKey": "struct:Key", "PendingAction": "String"}},
    "WBP_Credits": {"tree": credits_screen(), "zorder": 12, "graph": "wbp_credits.dsl", "variables": {}},
    # Above Settings (12), which can open it; below the accusation (20).
    "WBP_MicCheck": {"tree": mic_check(), "zorder": 14, "graph": "wbp_miccheck.dsl",
                     "variables": {"Request": "object:Object", "PollRequest": "object:Object", "bChecking": "Boolean", "bFromGame": "Boolean"}},
    # Under every other screen: what the detective sees while walking (docs/FIRST_NIGHT.md).
    "WBP_Walk": {"tree": walk_view(), "zorder": 0, "graph": "wbp_walk.dsl",
                 "variables": {"CardLeft": "Float", "SayLeft": "Float", "bAway": "Boolean"}},
    "WBP_Accusation": {"tree": accusation(), "zorder": 20, "graph": "wbp_accusation.dsl",
                       "variables": {"Accused": "String", "AccusedName": "String", "Request": "object:Object",
                                     # the picker: the helper's list as it came, where the player is in it, and three places
                                     "Picks": "String", "PickAt": "Integer", "PickRequest": "object:Object",
                                     "Laid1": "String", "Laid2": "String", "Laid3": "String",
                                     "LaidName1": "String", "LaidName2": "String", "LaidName3": "String"}},
}
# "Request" holds an HttpRequestProxyObject, which is not a Blueprint type in 5.9: a plain Object variable holds it.
# 5.9's Python still gives object variables the wrong type, so tools/unreal/ui/apply_graphs.ps1 remakes them.
BLUEPRINTS = {       # graph files for Blueprints that are not widgets, and the variables they need first
    BP + "/BP_Detective": {"graph": "bp_detective_ui.dsl",
                           "variables": {"TitleScreen": "object:UserWidget", "PauseScreen": "object:UserWidget",
                                         "SettingsRequest": "object:Object", "LastSetting": "String",
                                         "HintRequest": "object:Object",
                                         "SaveRequest": "object:Object", "ContinueRequest": "object:Object",
                                         "EarRequest": "object:Object"}},
    # The saved night (docs/release/SAVE_GAME.md): the time of night lives here, so whatever moves the clock and
    # whatever saves it agree on one number. Minutes since 23:10.
    BP + "/BP_NocturneGameMode": {"graph": "bp_gamemode_save.dsl", "variables": {"NightMinutes": "Float"}},
    # The detective's own voice (docs/SPEAKING.md): the suspect listens while its interview is open.
    BP + "/BP_Suspect": {"graph": "bp_suspect_ear.dsl",
                         "variables": {"EarRequest": "object:Object", "EarPollRequest": "object:Object", "EarKeyRequest": "object:Object",
                                       "bEarOn": "Boolean", "bEarPolling": "Boolean", "EarFrom": "Integer",
                                       "PendingQuestion": "String", "PendingHeard": "String", "bShowHeard": "Boolean"}},
}

# ----------------------------------------------------------------------------- existing screens (style_ui.py)
# Widget names are the ones the PC session's scripts gave them (tools/unreal/create_*_widget.py,
# add_interview_*.py). Each entry may set: style (a text style), text, color (brush colour),
# pad (the widget's own padding), btn (a button kind), field ("line" or "paper"), just, wrap,
# height (SizeBox), line ([colour, px] outline) and slot (anchor, offsets, align, pos, size, auto,
# pad, h, v, fill). Anything not named is left exactly as it is.
def b(kind, label_widget, **more):          # a button and its label
    return {"btn": kind, "label": label_widget, **more}

RESTYLE = {
    "WBP_Interview": {      # no panel: the face fills the screen, the words sit on a low shade
        # Pinned to the bottom edge and sized by what is in it, so a long answer pushes the shade
        # upward instead of running off the screen. (A fixed 360 high cut answers of seven lines.)
        "Panel":       {"color": "#08060EC7", "pad": [340, 26, 340, 30],
                        "slot": {"anchor": [0, 1, 1, 1], "align": [0, 1], "offsets": [0, 0, 0, 360], "auto": True}},
        "Notes":       {"style": "note", "just": "center", "wrap": True, "slot": {"pad": [0, 0, 0, 14], "h": "center"}},
        "SuspectName": {"style": "name", "just": "center", "slot": {"pad": [0, 0, 0, 10], "h": "center"}},
        "SuspectLine": {"style": "subtitle", "just": "center", "wrap": True, "slot": {"pad": [0, 0, 0, 22]}},
        # Added by tools/unreal/add_interview_ear.py: the detective's own words as they were heard, and one line
        # that says what the microphone is doing (its words come from the helper with every poll).
        "HeardLine":   {"style": "you", "just": "center", "wrap": True, "slot": {"pad": [0, 0, 0, 10], "h": "center"}},
        "PlayerInput": {"style": "input", "field": "line", "hint": "Ask aloud, or type here…", "slot": {"pad": [0, 0, 0, 8]}},
        "EarLine":     {"style": "hint", "just": "center", "slot": {"h": "center", "pad": [0, 0, 0, 4]}},
        "Hint":        {"style": "hint", "just": "center", "text": "Esc to leave.", "slot": {"h": "center"}},
        "Buttons":     {"slot": {"h": "center", "pad": [0, 6, 0, 0]}},
        "BtnNotebook": b("quiet", "BtnNotebookLabel", text="Notebook"),
        "BtnLeave":    b("quiet", "BtnLeaveLabel", text="Leave"),
    },
    "WBP_KeySetup": {       # an ivory card on the dimmed villa (docs/AI_KEY_SETUP.md section 2)
        "Shade":        {"color": "shade"},
        "Panel":        {"color": "paper", "pad": [64, 50, 64, 40], "slot": {"size": [980, 640]}},
        "Heading":      {"style": "p_h"},
        "Intro":        {"style": "p_body", "wrap": True, "slot": {"pad": [0, 10, 120, 26]}},
        "ServiceLabel": {"style": "p_caps", "text": "Service"},
        "KeyLabel":     {"style": "p_caps", "text": "Your key. It is hidden as you type."},
        "KeyBox":       {"style": "type_big", "field": "paper", "slot": {"pad": [0, 6, 0, 20]}},
        "BtnSave":      b("paper_primary", "BtnSaveText", text="Test and save"),
        "BtnClose":     b("paper_quiet", "BtnCloseText", text="Close", slot={"pad": [16, 0, 0, 0], "v": "center"}),
        "Status":       {"style": "p_body", "wrap": True, "slot": {"pad": [0, 18, 0, 14]}},
        "SmallPrint":   {"style": "p_small", "wrap": True},
    },
    "WBP_Notebook": {       # an ivory page down the right side, so the suspect stays in view
        "Toast":      {"style": "note", "just": "right"},
        "Panel":      {"color": "paper", "pad": [48, 40, 40, 30], "line": ["leather", 10],
                       "slot": {"anchor": [1, 0, 1, 1], "align": [1, 0], "offsets": [-48, 56, 680, 56]}},
        "Title":      {"style": "p_h3", "text": "Notebook"},
        "Sub":        {"style": "p_caps", "text": "It writes itself. Pick two lines to connect them.", "slot": {"pad": [0, 4, 0, 18]}},
        "Body":       {"style": "type_dim", "wrap": True},
        "Result":     {"style": "type", "wrap": True, "slot": {"pad": [0, 14, 0, 10]}},
        "BtnConnect": b("paper_primary", "BtnConnectLabel", text="Connect"),
        "BtnShow":    b("paper", "BtnShowLabel", text="Show to suspect"),
        "BtnAccuse":  b("paper_danger", "BtnAccuseLabel", text="Accuse"),
    },
    "WBP_NoteRow": {        # the row's own colour is set by the notebook's graph when it is picked: leave the button alone
        "RowBox":   {"slot": {"pad": [8, 8, 8, 8]}},
        "RowTitle": {"style": "p_caps"},
        "RowText":  {"style": "type", "wrap": True, "slot": {"pad": [0, 3, 0, 0]}},
    },
    "WBP_Accuse": {         # one ivory page: who, why, and the verdict in end-title type
        "Shade":        {"color": "#0A0A16E0"},
        "Panel":        {"color": "paper", "pad": [60, 48, 60, 40], "slot": {"size": [1040, 800]}},
        "Title":        {"style": "p_h", "text": "Who killed Arturo Vale?"},
        "Sub":          {"style": "p_body", "wrap": True, "slot": {"pad": [0, 8, 0, 22]}},
        "BtnLucia":     b("paper", "BtnLuciaLabel", label_style="p_name"),
        "BtnNico":      b("paper", "BtnNicoLabel", label_style="p_name"),
        "BtnEnzo":      b("paper", "BtnEnzoLabel", label_style="p_name"),
        "Chosen":       {"style": "p_chosen", "slot": {"pad": [0, 20, 0, 12]}},
        "ReasonSize":   {"height": 250},
        "Reason":       {"style": "type_big", "field": "paper", "hint": "How did they do it, when, and why?"},
        "Buttons":      {"slot": {"pad": [0, 18, 0, 0]}},
        "BtnSubmit":    b("paper_danger", "BtnSubmitLabel", text="Say it in front of everyone"),
        "BtnBack":      b("paper_quiet", "BtnBackLabel", text="Not yet", slot={"pad": [8, 0, 0, 0], "v": "center"}),
        "VerdictTitle": {"style": "p_h", "slot": {"pad": [0, 22, 0, 4]}},
        "VerdictText":  {"style": "p_italic", "wrap": True},
    },
}


def walk(node):
    yield node
    for kid in node.get("children", []):
        yield from walk(kid)


def build():
    screens = {}
    for name, s in SCREENS.items():
        events = [[w["name"], "OnClicked", "Button"] for w in walk(s["tree"]) if w.get("var") and w["type"] == "Button"]
        events += [[w["name"], e, "InputKeySelector"] for w in walk(s["tree"]) if w.get("var") and w["type"] == "InputKeySelector"
                   for e in ("OnKeySelected", "OnIsSelectingKeyChanged")]
        screens[name] = {"path": f"{UI}/{name}", "zorder": s.get("zorder", 0), "graph": s["graph"],
                         "variables": s["variables"], "events": events, "tree": s["tree"]}
    return {"brain": BRAIN, "screens": screens, "blueprints": BLUEPRINTS, "extra_graphs": EXTRA_GRAPHS}


def main():
    here = Path(__file__).parent
    dump = lambda name, data: (here / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    dump("theme.json", THEME)
    dump("screens.json", build())
    dump("restyle.json", {f"{UI}/{name}": widgets for name, widgets in RESTYLE.items()})
    (here / "graphs" / "wbp_settings.dsl").write_text(settings_graph(), encoding="utf-8", newline="\n")
    print("wrote theme.json, screens.json (" + ", ".join(SCREENS) + ") and restyle.json (" + ", ".join(RESTYLE) + ")")


if __name__ == "__main__":
    main()
