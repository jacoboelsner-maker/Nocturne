"""The player-facing screens of Nocturne, as data (docs/UI_SPEC.md).

This file is the source. It has no Unreal in it:

    python tools/unreal/ui/layout.py        writes theme.json and screens.json beside it

`tools/unreal/build_ui.py` reads those two files inside the editor and builds the
UMG widgets. Sizes are pixels on a 1920 x 1080 canvas, as in docs/ui/mockups.html.
Every word a player reads is here, so it can be proofread in one place.
"""
import json
from pathlib import Path

UI = "/Game/Nocturne/UI"

# ----------------------------------------------------------------------------- theme
THEME = {
    "canvas": [1920, 1080],
    "colors": {                       # docs/STYLE.md section 1, Look A. sRGB hex, alpha last.
        "night": "#0E1A3A", "sea": "#14325C", "amber": "#F2A33A", "candle": "#FFC872", "lemon": "#E8C547",
        "red": "#C2375B", "stone": "#E9DCC3", "shadow": "#1A1420", "ink": "#141A33",
        "paper": "#F1E7D2", "paper2": "#E6D9BE", "paperlit": "#FFF8E6", "leather": "#3A2417",
        "ivory": "#F6F0E4", "dim": "#F6F0E49E", "faint": "#F6F0E466", "rule": "#F2A33A8C",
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
        "hand":      {"font": "Hand", "px": 25, "color": "red"},
        "p_accuse":  {"font": "Bodoni", "px": 38, "color": "ink"},
    },
    "buttons": {                      # kind -> fill, hover fill, outline colour, outline px, label style, padding
        "plain":   {"fill": "#0E1A3A8C", "hover": "#14325CCC", "line": "rule", "w": 1, "text": "btn", "pad": [30, 16, 30, 16]},
        "primary": {"fill": "amber", "hover": "candle", "line": "amber", "w": 1, "text": "btn_dark", "pad": [30, 16, 30, 16]},
        "danger":  {"fill": "red", "hover": "#D64A6E", "line": "red", "w": 1, "text": "btn", "pad": [30, 16, 30, 16]},
        "quiet":   {"fill": "clear", "hover": "#F6F0E41A", "line": "clear", "w": 0, "text": "btn_quiet", "pad": [12, 10, 12, 10]},
        "menu":    {"fill": "clear", "hover": "#F2A33A26", "line": "clear", "w": 0, "text": "menu", "pad": [0, 12, 40, 12]},
        "paper":   {"fill": "paper", "hover": "paperlit", "line": "ink", "w": 1, "text": "btn_dark", "pad": [22, 12, 22, 12]},
        "paper_primary": {"fill": "amber", "hover": "candle", "line": "ink", "w": 1, "text": "btn_dark", "pad": [22, 12, 22, 12]},
        "paper_quiet": {"fill": "clear", "hover": "#141A331A", "line": "clear", "w": 0, "text": "p_small", "pad": [10, 8, 10, 8]},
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

HTTP = "object:HttpRequestProxyObject"
BRAIN = "http://127.0.0.1:8765"

# ----------------------------------------------------------------------------- the words of the endings
ENDINGS = {      # drafted from docs/CASE.md section 8; the story-audio-agent owns the final wording
    "THE_TRUTH":   {"kicker": "Dawn · 19 August 1962", "title": "The truth",
                    "body": "Enzo hears you out. He lights a last cigarette with the gold lighter, and finishes Arturo's midnight speech himself. The police launch comes in with the light."},
    "ENOUGH":      {"kicker": "Dawn · 19 August 1962", "title": "Enough",
                    "body": "Enzo is taken down to the launch, protesting with dignity. The trial will be hard."},
    "NOT_ENOUGH":  {"kicker": "Before dawn", "title": "Not enough",
                    "body": "Enzo talks his way out in front of everyone, gently. No charge. In the morning he will run Casa Vale.",
                    "retry": "There is still a little night left."},
    "WRONG_LUCIA": {"kicker": "Dawn · 19 August 1962", "title": "The wrong person",
                    "body": "Lucia Vale goes down to the launch in a midnight-blue gown. On the lemon walk, a lighter flares."},
    "WRONG_NICO":  {"kicker": "Dawn · 19 August 1962", "title": "The wrong person",
                    "body": "Nico Serra goes down to the launch still shouting about a letter. On the lemon walk, a lighter flares."},
}
SUSPECTS = [("lucia", "Lucia Vale", "His ex-wife. A film star."),
            ("nico", "Nico Serra", "His protégé. A perfumer from Naples."),
            ("enzo", "Enzo Rinaldi", "His oldest business partner.")]

# ----------------------------------------------------------------------------- screens
def title():
    return n("CanvasPanel", "Root",
        border("Veil", color="#0E1A3A99", **FULL),
        vbox("Block",
            text("Over", "Capri  ·  18 August 1962", "caps"),
            text("Name", "NOCTURNE", "title", pad=[0, 14, 0, 0]),
            rule("Rule", size=[560, 1], pad=[0, 30, 0, 26], h="left"),
            button("BtnBegin", "Begin the night", "menu", h="left"),
            hbox("AiRow", button("BtnAI", "AI service", "menu"),
                 text("AiLine", "", "small", var=True, v="center"), h="left"),
            button("BtnQuit", "Leave", "menu", h="left"),
            anchor=[0, 0, 0, 0], pos=[150, 290], auto=True),
        text("Foot", "A murder mystery for one detective", "small", anchor=[1, 1, 1, 1], align=[1, 1], pos=[-150, -64], auto=True))

def keysetup():
    def svc(sid, name):
        return n("Button", "Btn" + name,
                 vbox(name + "Box",
                      hbox(name + "Top", text(name + "Name", name, "p_name", fill=1.0),
                           text(name + "Tag", "", "p_caps", var=True)),
                      text(name + "Maker", "", "p_caps", var=True, pad=[0, 2, 0, 16]),
                      text(name + "Cost", "", "p_small", var=True)),
                 var=True, btn="service", slot={"fill": 1.0, "pad": [0, 0, 16, 0]})
    return modal(
        border("Panel", vbox("Stack",
            text("Heading", "Who gives the suspects their voices?", "p_h"),
            text("Intro", "Lucia, Nico and Enzo answer through an AI service. Use your own key for one of these. It stays on this PC.", "p_body", wrap=True, pad=[0, 10, 260, 28]),
            hbox("Services", svc("claude", "Claude"), svc("openai", "OpenAI"), svc("grok", "Grok"), svc("gemini", "Gemini")),
            n("ComboBoxString", "Service", var=True, hidden=True, options=["Claude", "OpenAI", "Grok", "Gemini"]),
            text("KeyLabel", "Choose a service above", "p_caps", var=True, pad=[0, 28, 0, 8]),
            hbox("KeyRow", n("EditableTextBox", "KeyBox", var=True, style="type_big", hint="", password=True, field="paper", slot={"fill": 1.0}),
                 button("BtnShow", "Show", "paper_quiet", v="center", pad=[10, 0, 0, 0])),
            button("BtnWhere", "Where do I get a key?", "paper_quiet", h="left", pad=[0, 6, 0, 0]),
            hbox("Models",
                 n("CheckBox", "ModelFast", var=True, checked=True),
                 vbox("FastBox", text("FastLabel", "Faster and cheaper", "p_body"), text("FastSub", "", "p_small", var=True), pad=[12, 0, 44, 0]),
                 n("CheckBox", "ModelBest", var=True),
                 vbox("BestBox", text("BestLabel", "Best acting", "p_body"), text("BestSub", "", "p_small", var=True), pad=[12, 0, 0, 0]),
                 pad=[0, 22, 0, 26]),
            hbox("Buttons",
                 button("BtnTest", "Test connection", "paper"),
                 button("BtnSave", "Save and begin", "paper_primary", pad=[20, 0, 0, 0]),
                 text("Status", "", "p_status", var=True, wrap=True, fill=1.0, v="center", pad=[20, 0, 20, 0]),
                 button("BtnForget", "Remove this key", "paper_quiet", v="center"),
                 button("BtnClose", "Play without a key", "paper_quiet", v="center")),
            rule("FineRule", color="inkrule", pad=[0, 26, 0, 14]),
            text("SmallPrint", "Your key is stored in Windows Credential Manager on this PC and is sent only to the service you choose. Tip: make a key just for Nocturne and set a monthly limit on their site.", "p_small", var=True, wrap=True)),
          color="paper", pad=[64, 54, 64, 44], anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[1180, 0], auto=True))

def pause():
    return modal(
        vbox("Block",
            text("Over", "Paused", "caps", pad=[0, 0, 0, 26]),
            button("BtnResume", "Back to the villa", "menu", h="left"),
            button("BtnNotebook", "Notebook", "menu", h="left"),
            button("BtnAI", "AI service", "menu", h="left"),
            button("BtnTitle", "Return to the title", "menu", h="left"),
            anchor=[0, 0.5, 0, 0.5], align=[0, 0.5], pos=[150, 0], auto=True),
        shade="shade_light")

def interview():
    return n("CanvasPanel", "Root",
        border("LowGrad", color="#08060ECC", anchor=[0, 1, 1, 1], offsets=[0, -330, 0, 330]),
        # top: the reveal line and the notebook slip
        text("Reveal", "", "reveal", var=True, just="center", anchor=[0, 0, 1, 0], offsets=[0, 120, 0, 50]),
        border("Slip", vbox("SlipBox", text("SlipHead", "Written in the notebook", "p_caps"),
                            text("Notes", "", "type_big", var=True, wrap=True, pad=[0, 4, 0, 0])),
               color="paper", pad=[22, 14, 22, 11], var=True, hidden=True, anchor=[1, 0, 1, 0], align=[1, 0], pos=[-56, 52], size=[520, 0], auto=True),
        # the suspect's name and words
        text("SuspectName", "Suspect", "name", var=True, just="center", anchor=[0, 1, 1, 1], offsets=[0, -272, 0, 30]),
        text("SuspectLine", "", "subtitle", var=True, wrap=True, just="center", anchor=[0.5, 1, 0.5, 1], align=[0.5, 1], pos=[0, -118], size=[1240, 150]),
        # what the player last said, and the clipped note
        hbox("ChipRow",
             border("Chip", hbox("ChipBox", text("ChipHead", "On the table", "p_caps", v="center"),
                                 text("ChipText", "", "type", var=True, v="center", pad=[12, 0, 8, 0]),
                                 button("BtnChipClear", "Take it back", "paper_quiet", v="center")),
                    color="paper", pad=[16, 6, 8, 4], var=True, hidden=True),
             text("YouLine", "", "you", var=True, v="center", pad=[16, 0, 0, 0]),
             anchor=[0, 1, 0, 1], align=[0, 1], pos=[430, -104], auto=True),
        # the line to type on
        n("EditableTextBox", "PlayerInput", var=True, style="input", hint="Ask in your own words…", field="line",
          slot={"anchor": [0, 1, 1, 1], "offsets": [430, -96, 330, 52]}),
        rule("InputRule", anchor=[0, 1, 1, 1], offsets=[430, -44, 330, 1]),
        button("BtnConfront", "Confront with a note", "quiet", anchor=[0, 1, 0, 1], align=[0, 1], pos=[56, -44], auto=True),
        vbox("Side", button("BtnNotebook", "Notebook", "quiet", h="right"), button("BtnLeave", "Esc   Leave", "quiet", h="right"),
             anchor=[1, 1, 1, 1], align=[1, 1], pos=[-56, -40], auto=True),
        # the tray of notes to put in front of the suspect
        border("Tray", vbox("TrayBox",
                    hbox("TrayTop", text("TrayHead", "Put a note in front of them", "caps", var=True, fill=1.0),
                         button("BtnTrayClose", "Never mind", "quiet")),
                    scroll("TrayRow", horizontal=True, pad=[0, 14, 0, 0], fill=1.0)),
               color="floor", pad=[56, 26, 56, 40], var=True, hidden=True, anchor=[0, 1, 1, 1], offsets=[0, -330, 0, 330]),
        # the card for a failing AI service
        border("Problem", vbox("ProblemBox",
                    text("ProblemTitle", "", "p_h3", var=True),
                    text("ProblemText", "", "p_body", var=True, wrap=True, pad=[0, 10, 0, 24]),
                    hbox("ProblemButtons", button("BtnProblemRetry", "Try again", "paper_primary"),
                         button("BtnProblemSettings", "AI service", "paper", pad=[16, 0, 0, 0]))),
               color="paper", pad=[40, 34, 40, 30], var=True, hidden=True, line=["red", 2],
               anchor=[0.5, 0, 0.5, 0], align=[0.5, 0], pos=[0, 300], size=[640, 0], auto=True))

def noterow():
    return n("Button", "Btn",
        hbox("RowBox",
             border("Mark", color="red", var=True, hidden=True, slot={"pad": [0, 0, 10, 0]}, width=5),
             vbox("Words",
                  text("Label", "", "p_caps", var=True),
                  text("Title", "", "type", var=True, wrap=True, pad=[0, 2, 0, 0]),
                  text("Body", "", "p_small", var=True, wrap=True, pad=[0, 2, 0, 0]),
                  fill=1.0)),
        var=True, btn="row")

def notebook():
    tabs = [("TabAll", "Everything"), ("TabLucia", "Lucia"), ("TabNico", "Nico"), ("TabEnzo", "Enzo"),
            ("TabVilla", "The villa"), ("TabMine", "My reasoning")]
    detail = vbox("Detail",
        text("DLabel", "", "p_caps", var=True),
        text("DTitle", "", "p_h3", var=True, wrap=True, pad=[0, 4, 0, 0]),
        text("DText", "", "type_big", var=True, wrap=True, pad=[0, 16, 0, 0]),
        text("DQuote", "", "type_dim", var=True, wrap=True, pad=[0, 14, 0, 0]),
        rule("DRule", color="inkrule", pad=[0, 24, 0, 14]),
        text("DLeadsHead", "Ask about", "p_caps", var=True),
        text("DLeads", "", "type_big", var=True, wrap=True, pad=[0, 8, 0, 0]),
        spacer("DFill", fill=1.0),
        hbox("DButtons", button("BtnConnect", "Connect with another line", "paper_primary"),
             button("BtnShowIt", "Put this in front of them", "paper", pad=[14, 0, 0, 0])))
    connect = vbox("Connect",
        text("CCaps", "Connect two lines", "p_caps"),
        text("CHead", "What goes with this?", "p_h3", var=True, pad=[0, 4, 0, 16]),
        border("CA", vbox("CABox", text("CALabel", "", "p_caps", var=True), text("CAText", "", "type", var=True, wrap=True, pad=[0, 4, 0, 0])),
               color="paperlit", pad=[16, 14, 16, 12], line=["inkrule", 1]),
        text("CHint", "Choose the second line on the left page.", "p_small", var=True, pad=[0, 16, 0, 0]),
        spacer("CFill", fill=1.0),
        button("BtnPutBack", "Put it back", "paper", h="left"))
    result = vbox("Result",
        text("RCaps", "Connect two lines", "p_caps"),
        text("RHead", "", "p_h3", var=True, pad=[0, 4, 0, 16]),
        border("RNew", vbox("RNewBox",
                    text("RKind", "", "p_capsred", var=True),
                    text("RTitle", "", "hand", var=True, wrap=True, pad=[0, 8, 0, 6]),
                    text("RText", "", "type", var=True, wrap=True)),
               color="paperlit", pad=[20, 18, 20, 14], line=["red", 2]),
        text("RLeadsHead", "Ask about", "p_caps", pad=[0, 22, 0, 8]),
        text("RLeads", "", "type_big", var=True, wrap=True),
        spacer("RFill", fill=1.0),
        button("BtnBack", "Back to the page", "paper", h="left"))
    empty = vbox("Empty",
        text("EHead", "Nothing chosen", "p_caps"),
        text("EText", "What the suspects tell you, and what you examine, is written here. Choose a line to read it in full.", "type_dim", wrap=True, pad=[0, 10, 0, 0]))
    return n("CanvasPanel", "Root",
        # always on screen: the slip that names a new line for six seconds
        border("ToastSlip", vbox("ToastBox", text("ToastHead", "Written in the notebook", "p_caps"),
                                 text("Toast", "", "type_big", var=True, wrap=True, pad=[0, 4, 0, 0])),
               color="paper", pad=[22, 14, 22, 11], var=True, hidden=True, anchor=[1, 0, 1, 0], align=[1, 0], pos=[-56, 52], size=[520, 0], auto=True),
        text("Body", "", "small", var=True, hidden=True),       # kept for tests/m4_notebook.py: the titles, upper case
        # the book
        n("CanvasPanel", "Panel",
            n("BackgroundBlur", "Blur", slot=FULL, blur=14),
            border("Shade", color="shade_light", **FULL),
            hbox("Tabs", *[button(b, label, "tab", pad=[0, 0, 4, 0]) for b, label in tabs],
                 button("TabAccuse", "Accuse", "tabred"),
                 anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[-394, -484], size=[760, 36]),
            border("Cover",
                hbox("Pages",
                    border("Left", vbox("LeftBox",
                                text("PageTitle", "Everything", "p_h3", var=True),
                                text("PageSub", "It writes itself.", "p_caps", var=True, pad=[0, 2, 0, 16]),
                                scroll("List", fill=1.0)),
                           color="paper", pad=[52, 44, 40, 40], fill=1.0),
                    border("Spine", color="inkrule", width=1),
                    border("Right", n("WidgetSwitcher", "RightPages", empty, detail, connect, result, var=True),
                           color="paper", pad=[52, 44, 52, 36], fill=1.0)),
                color="leather", pad=[16, 16, 16, 16], anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[1580, 940]),
            button("BtnCloseBook", "Close the notebook", "quiet", anchor=[0.5, 1, 0.5, 1], align=[0.5, 1], pos=[0, -16], auto=True),
            var=True, hidden=True, slot=FULL))

def accuse():
    def photo(sid, name, role):
        short = name.split()[0]
        return n("Button", "Btn" + short,
                 vbox(short + "Box",
                      border(short + "Pic", text(short + "PicNote", "portrait", "small", h="center", v="center"),
                             color="photo_" + sid, height=380, width=328),
                      text(short + "Name", name, "p_h3", pad=[0, 14, 0, 0]),
                      text(short + "Role", role, "p_small")),
                 var=True, btn="photo", slot={"pad": [28, 0, 28, 0]})
    who = vbox("Who",
        text("WhoStep", "The accusation · one of three", "caps", just="center", h="center"),
        text("WhoHead", "Who killed Arturo Vale?", "h1", just="center", h="center", pad=[0, 14, 0, 8]),
        text("WhoSub", "Name one. You will say why in your own words.", "body", just="center", h="center"),
        hbox("Photos", *[photo(*s) for s in SUSPECTS], h="center", pad=[0, 60, 0, 60]),
        hbox("WhoButtons", button("BtnNotYet", "Not yet", "quiet", v="center"),
             button("BtnNext", "Choose one of the three", "primary", pad=[20, 0, 0, 0]), h="center"))
    why = vbox("Why",
        text("WhyStep", "The accusation · two of three", "caps", just="center", h="center"),
        text("WhyHead", "Say how, when and why.", "h2", just="center", h="center", pad=[0, 12, 0, 30]),
        hbox("WhyRow",
            border("Sheet", vbox("SheetBox",
                        text("SheetTo", "To be said in front of everyone", "p_caps"),
                        text("AccuseHead", "I accuse …", "p_accuse", var=True, pad=[0, 6, 0, 18]),
                        n("MultiLineEditableTextBox", "Explain", var=True, style="type_big", hint="He… At… Because…", field="paper", slot={"fill": 1.0}),
                        hbox("SheetFoot", text("SheetPrompt", "How · When · Why", "p_caps", fill=1.0),
                             text("Count", "0 of 2,000", "p_small", var=True), pad=[0, 12, 0, 0])),
                   color="paper", pad=[56, 44, 56, 30], slot={"fill": 1.0}),
            vbox("Side",
                 text("SideHead", "Clip notes to the page", "caps"),
                 text("SideSub", "Optional. Only what is in your notebook can be clipped.", "small", wrap=True, pad=[0, 6, 0, 14]),
                 border("AttachPaper", scroll("AttachList"), color="paper", pad=[8, 8, 8, 8], slot={"fill": 1.0}),
                 slot={"pad": [40, 0, 0, 0]}, width=520),
            fill=1.0),
        text("Warn", "", "reveal", var=True, just="center", h="center", pad=[0, 14, 0, 0]),
        hbox("WhyButtons", button("BtnBack", "Back", "quiet", v="center"),
             button("BtnContinue", "Continue", "primary", pad=[20, 0, 0, 0]), h="center", pad=[0, 14, 0, 0]))
    confirm = vbox("Confirm",
        spacer("ConfirmTop", fill=1.0),
        text("ConfirmStep", "The accusation · three of three", "caps", just="center", h="center"),
        text("ConfirmHead", "Say it in front of everyone:", "h1", just="center", h="center", pad=[0, 20, 0, 0]),
        text("ConfirmName", "", "h1", var=True, just="center", h="center", color="red"),
        text("ConfirmSub", "Once said, it cannot be unsaid. Dawn is close.", "body", just="center", h="center", pad=[0, 16, 0, 40]),
        hbox("ConfirmButtons", button("BtnNotYet2", "Not yet", "quiet", v="center"),
             button("BtnSay", "Say it", "danger", pad=[20, 0, 0, 0]), h="center"),
        spacer("ConfirmBottom", fill=1.0))
    waiting = vbox("Waiting",
        spacer("WaitTop", fill=1.0),
        text("WaitLine", "The room is very quiet.", "italic", just="center", h="center"),
        spacer("WaitBottom", fill=1.0))
    return modal(n("WidgetSwitcher", "Steps", who, why, confirm, waiting, var=True,
                   slot={"anchor": [0, 0, 1, 1], "offsets": [190, 70, 190, 60]}))

def ending():
    return n("CanvasPanel", "Root",
        border("Shade", color="#0A0A16D9", **FULL),
        vbox("Card",
            text("Kicker", "", "caps", var=True, just="center", h="center"),
            text("Title", "", "end", var=True, just="center", h="center", pad=[0, 18, 0, 22]),
            text("Body", "", "italic", var=True, wrap=True, just="center", h="center"),
            text("Retry", "", "italic", var=True, wrap=True, just="center", h="center", pad=[0, 10, 0, 0]),
            text("Fine", "Fine", "capsdim", var=True, just="center", h="center", pad=[0, 30, 0, 0]),
            hbox("Buttons", button("BtnRetry", "Try once more", "primary"),
                 button("BtnTitle", "Return to the title", "plain", pad=[20, 0, 0, 0]), h="center", pad=[0, 44, 0, 0]),
            anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[1100, 0], auto=True))

def prompt():
    return n("CanvasPanel", "Root",
        border("Dot", color="#F6F0E4BF", anchor=[0.5, 0.5, 0.5, 0.5], align=[0.5, 0.5], pos=[0, 0], size=[6, 6]),
        text("Prompt", "", "prompt", var=True, just="center", anchor=[0, 1, 1, 1], offsets=[0, -180, 0, 40]),
        text("Teach", "", "small", var=True, anchor=[0, 0, 0, 0], pos=[56, 52], auto=True))

S = "String"
SCREENS = {
    "WBP_Title":    {"tree": title(), "zorder": 30, "graph": "wbp_title.dsl",
                     "variables": {"Request": HTTP, "bReady": "Boolean"}},
    "WBP_KeySetup": {"tree": keysetup(), "zorder": 40, "graph": "wbp_keysetup.dsl",
                     "variables": {"Request": HTTP, "Rows": "Array of String", "ServiceId": S, "Model": S, "KeyPage": S, "bFirstLaunch": "Boolean"}},
    "WBP_Pause":    {"tree": pause(), "zorder": 35, "graph": "wbp_pause.dsl", "variables": {}},
    "WBP_NoteRow":  {"tree": noterow(), "graph": "wbp_noterow.dsl",
                     "variables": {"EntryId": S, "Kind": S, "EntryLabel": S, "EntryTitle": S, "EntryText": S, "EntryQuote": S, "EntryLeads": S,
                                   "Owner": "object:UserWidget"}},
    "WBP_Notebook": {"tree": notebook(), "zorder": 20, "graph": "wbp_notebook.dsl",
                     "variables": {"Request": HTTP, "LinkRequest": HTTP, "Rows": "Array of String", "Filter": S, "SelId": S, "SelTitle": S,
                                   "HeldId": S, "bInConversation": "Boolean", "TalkingTo": "object:Actor"}},
    "WBP_Interview": {"tree": interview(), "zorder": 0, "graph": "wbp_interview_ui.dsl",
                      "variables": {"Suspect": "object:/Game/Nocturne/Blueprints/BP_Suspect", "TrayRequest": HTTP, "ShownIds": S}},
    "WBP_Accuse":   {"tree": accuse(), "zorder": 45, "graph": "wbp_accuse.dsl",
                     "variables": {"Request": HTTP, "ListRequest": HTTP, "Accused": S, "AccusedName": S, "Attached": S}},
    "WBP_Ending":   {"tree": ending(), "zorder": 50, "graph": "wbp_ending.dsl", "variables": {}},
    "WBP_Prompt":   {"tree": prompt(), "zorder": 1, "graph": "wbp_prompt.dsl", "variables": {"Seen": S}},
}
BLUEPRINTS = {       # graph files for Blueprints that are not widgets, and the variables they add
    "/Game/Nocturne/Blueprints/BP_Detective": {"graph": "bp_detective_ui.dsl",
        "variables": {"TitleScreen": "object:UserWidget", "PauseScreen": "object:UserWidget", "PromptWidget": "object:UserWidget"}},
    "/Game/Nocturne/Blueprints/BP_Suspect": {"graph": "bp_suspect_ui.dsl", "variables": {"Present": S}},
}
EVENTS = {"Button": "OnClicked"}
EXTRA_EVENTS = {"WBP_Interview": [["PlayerInput", "OnTextCommitted", "EditableTextBox"]],
                "WBP_Accuse": [["Explain", "OnTextChanged", "MultiLineEditableTextBox"]],
                "WBP_KeySetup": [["ModelFast", "OnCheckStateChanged", "CheckBox"], ["ModelBest", "OnCheckStateChanged", "CheckBox"]]}


def walk(node):
    yield node
    for kid in node.get("children", []):
        yield from walk(kid)


def build():
    screens = {}
    for name, s in SCREENS.items():
        events = [[w["name"], EVENTS[w["type"]], w["type"]] for w in walk(s["tree"]) if w.get("var") and w["type"] in EVENTS]
        screens[name] = {"path": f"{UI}/{name}", "zorder": s.get("zorder", 0), "graph": s["graph"],
                         "variables": s["variables"], "events": events + EXTRA_EVENTS.get(name, []), "tree": s["tree"]}
    return {"brain": BRAIN, "screens": screens, "blueprints": BLUEPRINTS, "endings": ENDINGS,
            "suspects": [{"id": i, "name": nm, "role": r} for i, nm, r in SUSPECTS]}


def main():
    here = Path(__file__).parent
    (here / "theme.json").write_text(json.dumps(THEME, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (here / "screens.json").write_text(json.dumps(build(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote theme.json and screens.json:", ", ".join(SCREENS))


if __name__ == "__main__":
    main()
