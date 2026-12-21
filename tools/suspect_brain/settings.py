"""The player's settings: what the Settings screen offers, what is saved, and what the game must do
about each change (docs/release/SETTINGS_MENU.md).

The game is Blueprints only (D8), so the thinking is here and the screen stays simple: it shows one
row per setting with a "less" and a "more" button, sends each press to this module through the
plain-text door (bridge.py, /bp/settings...), and does what the answer says. The answer is lines:

    set     <key> <words to show> <can go down 0|1> <can go up 0|1>
    note    <tab> <one line under the tab's rows>
    cmd     <an engine console command to run now>
    vol     <everything|voices|music|room> <0..1>        a volume for that group of sounds
    opt     <key> <value>                                 a setting the game's own screens read
    confirm <seconds> <question>                          show "Keep this?"; no answer in time means no
    map     <mapping> <action>                            give the key the screen has just caught to this input mapping
    unmap   <mapping>                                     put this input mapping back on the key the game ships with

Saved in the same folder as the AI choice (docs/AI_KEY_SETUP.md section 3), in settings.json, apart
from any game save, so a new game never resets it (S-5). Picture settings are saved here too and sent
again as console commands when the game starts, which keeps the screen and the saved state in one place.

Only what PLAN.md and the requirements draft allow is here. The lines marked (proposal) in that draft
(field of view, film grain, a Lumen-off preset, face captions, a relaxed clock) are not built.
"""
from __future__ import annotations

import json
import math
import threading
import time
from pathlib import Path

from . import keystore

KEEP_SECONDS = 15                       # S-3: a new resolution or window mode goes back by itself

ON_OFF = [("off", "Off"), ("on", "On")]


def _steps(lo: int, hi: int, step: int, unit: str = "") -> list:
    return [(str(v), f"{v}{unit}") for v in range(lo, hi + 1, step)]


MAX_MICS = 8                            # how many microphones the Speaking tab can step through, after Windows' own choice
# How long a silence ends a spoken question, in ms ("Wait before answering"). Long is for anyone who pauses mid-thought.
PATIENCE_MS = {"quick": 500, "normal": 700, "patient": 1200}
SPEAKING_LINES = {
    ("open", "headset"): "Speak when you are ready. You can cut in while a suspect is talking.",
    ("open", "speakers"): "On speakers the microphone waits until the suspect has finished, so it does not hear the game.",
    "hold": "Hold {key} and speak. Let go when you have finished.",
    "type": "Click the line under the suspect's words and type. Enter asks.",
}

# What the player reads when a part of the game's sound is not on this PC. The game plays without either:
# the suspects' words are always written under them, and a question can always be typed. Nothing here
# may name a program, a file or a command: these lines are shown on the Settings screen.
NO_SPEAKING_LINE = "Speaking is not set up on this PC. You can type your questions."
NO_VOICES_LINE = "The suspects have no spoken voices on this PC. Their words are shown as subtitles."
SUBTITLES_STAY_LINE = "Subtitles stay on: the suspects have no spoken voices on this PC."

RESOLUTIONS = ["1280x720", "1600x900", "1920x1080", "2560x1440", "3440x1440", "3840x2160"]

# P-3: what each picture preset sets: the same levels tools\\perf.cmd measures (tools/build/perf_rooms.json,
# docs/PERF_BUDGET.md section 3; a test keeps the two alike). Unreal's levels: 1 Medium, 2 High, 3 Epic.
# Level 4 is never used, and no preset turns Lumen off (P-4).
#            overall  bounce light  reflections  textures  shadows  drawn at (percent)
PRESETS = {
    "performance": (2, 1, 1, 2, 2, 67),
    "balanced":    (2, 2, 2, 2, 2, 75),
    "quality":     (2, 2, 2, 3, 3, 100),
    "cinematic":   (3, 3, 3, 3, 3, 100),
}
PRESET_LINES = {
    "auto": "The game measures this PC once and chooses for you.",
    "performance": "Smoothest. A softer picture, for older or laptop graphics cards.",
    "balanced": "A little softer than Quality, for mid-range graphics cards.",
    "quality": "A sharp picture at 60 frames a second. Needs a strong graphics card.",
    "cinematic": "Sharpest picture. Only for cards that still hold 60 frames a second with it.",
    "custom": "Your own mix of the settings below.",
}

# key, label, choices [(value, words)], default.  A tab's rows are shown in this order.
TABS = [
    ("picture", "Picture", [
        ("preset", "Quality", [("auto", "Auto"), ("performance", "Performance"), ("balanced", "Balanced"),
                               ("quality", "Quality"), ("cinematic", "Cinematic"), ("custom", "Custom")], "auto"),
        ("resolution", "Resolution", [("desktop", "Same as the desktop")] + [(r, r.replace("x", " x ")) for r in RESOLUTIONS], "desktop"),
        ("window", "Window", [("fullscreen", "Full screen"), ("borderless", "Borderless"), ("windowed", "Windowed")], "borderless"),
        ("fps_limit", "Frame rate limit", [("30", "30"), ("60", "60"), ("120", "120"), ("0", "No limit")], "0"),   # no limit with V-Sync on: frames follow the screen. A 60 limit on a 164 Hz screen judders (Jacob's first hand test)
        ("vsync", "V-Sync", ON_OFF, "on"),
        ("brightness", "Brightness", [(f"{v / 10:.1f}", str(i + 1)) for i, v in enumerate(range(16, 29))], "2.2"),
        ("motion_blur", "Motion blur", ON_OFF, "off"),
    ]),
    ("sound", "Sound", [
        ("vol_everything", "Everything", _steps(0, 100, 10, "%"), "100"),
        ("vol_voices", "Voices", _steps(0, 100, 10, "%"), "100"),
        ("vol_music", "Music", _steps(0, 100, 10, "%"), "80"),
        ("vol_room", "Room and sea", _steps(0, 100, 10, "%"), "80"),
        ("mono", "Mono", ON_OFF, "off"),
    ]),
    # How the detective puts questions (docs/SPEAKING.md). Speaking is what the game is made for; typing always works.
    ("speaking", "Speaking", [
        ("talk_mode", "Talking to suspects", [("open", "Speak freely"), ("hold", "Hold a key to speak"), ("type", "Type")], "open"),
        ("listening_on", "You are listening on", [("headset", "A headset"), ("speakers", "Speakers")], "headset"),
        ("mic", "Microphone", [("default", "Windows default")] + [(str(i), f"Microphone {i}") for i in range(1, MAX_MICS + 1)], "default"),
        ("mic_patience", "Wait before answering", [("quick", "Short"), ("normal", "Normal"), ("patient", "Long")], "normal"),
        ("show_heard", "Show what was heard", ON_OFF, "on"),
        ("tone", "Suspects hear your tone", ON_OFF, "on"),
    ]),
    ("text", "Subtitles and text", [
        ("subtitles", "Subtitles", ON_OFF, "on"),
        ("subtitle_size", "Subtitle size", [("small", "Small"), ("medium", "Medium"), ("large", "Large")], "medium"),
        ("subtitle_back", "Subtitle background", [("none", "None"), ("soft", "Soft"), ("solid", "Solid")], "soft"),
        ("text_size", "Text size", [("normal", "Normal"), ("large", "Large"), ("largest", "Largest")], "normal"),
        ("plain_notebook", "Plain notebook type", ON_OFF, "off"),
    ]),
    ("controls", "Controls", [
        ("mouse_speed", "Mouse speed", [(f"{v / 10:.1f}", str(i + 1)) for i, v in enumerate(range(2, 21, 2))], "1.0"),
        ("stick_speed", "Stick speed", [(f"{v / 10:.1f}", str(i + 1)) for i, v in enumerate(range(2, 21, 2))], "1.0"),
        ("invert_look", "Invert vertical look", ON_OFF, "off"),
    ]),
]
# C-1: every action can be given another key. D9's few actions and the keys the game ships with, named as the
# engine's Key Get Display Name (long) names them, because that is the name the Settings screen can send when a key
# is pressed (a Blueprint cannot read a key's inner name). Older saves wrote the inner names ("SpaceBar"): `fold`
# makes the two spellings one key.
ACTIONS = [("forward", "Walk forward", "W"), ("back", "Walk back", "S"), ("left", "Walk left", "A"), ("right", "Walk right", "D"),
           ("interact", "Look closer, talk", "E"), ("notebook", "Notebook", "Tab"), ("pause", "Pause", "P"),
           ("talk", "Hold to speak", "Space Bar")]
# The name each action's key goes by in the game's input (Enhanced Input's player-mappable key settings, D60):
# tools/unreal/keys/setup_keys.py gives every mapping in IMC_Nocturne one of these names, and the Settings screen
# hands a pressed key to the mapping of that name. A test keeps the two files alike.
MAPPINGS = {a: "Nocturne_" + a for a, _l, _k in ACTIONS}
# Keys that do one thing everywhere and cannot be moved: Escape leaves a conversation, closes a clue held up and
# opens the pause menu, as the screens and the examine view expect.
FIXED = {"leave": "Escape"}
# Keys the typed-question box and the menus need for themselves.
# F2 opens the AI key screen from anywhere (bp_detective.dsl), so it is kept off the list too.
RESERVED = {"Enter", "Left Mouse Button", "Right Mouse Button", "Backspace", "Escape", "F2"}
KEYS_LINE = "Every action has its own key. Escape always leaves and closes menus."
LISTEN_LINE = "Press the new key for \u201c{label}\u201d. Escape keeps the one it has."

# Rows the game cannot act on yet, so the Settings screen does not show them (PC, 2026-12-21): a row that changes
# nothing is worse than no row. The values are still kept, saved and sent.
#   mono            the engine has no switch for it that a packaged game can throw
#   text_size       one size for every screen needs the engine's own scale, which only the editor can set
#   plain_notebook  the notebook's rows are made with their type in them
# The Keys list was here until D60 gave it player-mappable keys.
HIDDEN = ("mono", "text_size", "plain_notebook")

ROWS = {key: (tab, label, choices, default) for tab, _, rows in TABS for key, label, choices, default in rows}
NEEDS_KEEPING = ("resolution", "window")
CUSTOM_MAKERS = ("resolution", "window", "fps_limit", "vsync", "brightness")     # P-5: touching one makes the preset "Custom"
OPTS = ("subtitles", "subtitle_size", "subtitle_back", "text_size", "plain_notebook", "mono", "mouse_speed", "stick_speed", "invert_look",
        "talk_mode", "listening_on", "show_heard")


KEPT = {"mic_checked": bool, "mic_name": str, "voice_db": float, "floor_db": float}


def fold(name: str) -> str:
    """One spelling for one key: "Space Bar", "SpaceBar" and "spacebar" are the same key."""
    return "".join(str(name).split()).casefold()


def _well_formed(name) -> bool:
    """A key's name as the engine shows it: letters (any keyboard's: "Ä", "Ø"), digits, spaces and the marks on a
    keyboard (";", "[", "/"). Never the screen's own separators, and never the engine's word for no key."""
    return (isinstance(name, str) and 0 < len(name) <= 40 and name.isprintable()
            and name == " ".join(name.split()) and not ({"<", ">"} & set(name)) and fold(name) not in ("none", "invalid"))


def _usable_key(name) -> bool:
    """A key name an action may have: well formed, and not one the menus and the question box need."""
    return _well_formed(name) and fold(name) not in {fold(r) for r in RESERVED}


def _as_default(action: str, name: str) -> str:
    """A saved key written the old way ("SpaceBar") is kept as the default's spelling when it is the same key."""
    default = dict((a, k) for a, _l, k in ACTIONS)[action]
    return default if fold(name) == fold(default) else name


def defaults() -> dict:
    d = {key: row[3] for key, row in ROWS.items()}
    d.update({"key_" + a: k for a, _, k in ACTIONS})
    return d


class Settings:
    """One player's settings on this PC. Safe to call from several requests at once."""

    def __init__(self, path: Path | None = None, clock=time.monotonic):
        self.path = Path(path) if path else keystore.settings_dir() / "settings.json"
        self.clock = clock
        self.lock = threading.RLock()
        self.values = defaults()
        self.auto_preset = "balanced"       # what Auto stands for until the benchmark has spoken (P-2)
        self.base = "balanced"              # the preset "Custom" was made from: its quality levels still hold
        self.desktop = None                 # (w, h) once the game has told us
        self.pending = None                 # {"key", "back", "until"} while "Keep this?" is up
        # A function giving more console commands to follow the picture's own: the helper sets it, to keep
        # the game's textures inside its share of the graphics card while an AI model is loaded beside it (vram.py).
        self.beside = None
        # A function giving the primary screen's refresh rate (60, 144, 164...) or None: the helper sets it.
        # With V-Sync on, "No limit" is sent as no limit: frames already follow the screen they are shown on,
        # and a limit a shade off that screen's true rate would judder (60 on a 164 Hz screen did, in the
        # first hand test). With V-Sync off, "No limit" becomes that rate: frames the screen cannot show
        # only take the graphics card from the suspects' model.
        self.screen_hz = None
        self.mics = []                      # names of the microphones after Windows' own, told by the ear (tools/suspect_ear)
        # What this PC can do, told by whoever knows. The suspects' voices: only a helper that has loaded a
        # voice says yes (tools/suspect_voice); without one the game is read, so subtitles cannot be switched
        # off. The player's own voice: the ear says no when its recogniser is not here (tools/suspect_ear),
        # and then questions are typed, whatever was chosen. The chosen values are kept as they are, so
        # they hold again the day the voice or the recogniser is there.
        self.voices = False
        self.speaking = True
        # Small facts kept with the settings that are not rows of the screen: whether the microphone check
        # was done, the chosen microphone's name, the player's usual voice level (for tone, never the sound).
        self.kept = {}
        self.refused = ""                   # why the last key pressed on the Keys list was not taken, until the next one
        self._load()

    # ------------------------------------------------------------------ the file
    def _load(self) -> None:
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return                          # no file, or a damaged one: start from the defaults
        if not isinstance(saved, dict):
            return
        for key, value in (saved.get("values") or {}).items() if isinstance(saved.get("values"), dict) else ():
            if key in ROWS and value in [v for v, _ in ROWS[key][2]]:
                self.values[key] = value
            elif key.startswith("key_") and key in self.values and _usable_key(value):
                self.values[key] = _as_default(key[4:], value)
        for name in ("auto_preset", "base"):
            if isinstance(saved.get(name), str) and saved[name] in PRESETS:
                setattr(self, name, saved[name])
        if isinstance(saved.get("kept"), dict):
            self.kept = {k: v for k, v in saved["kept"].items()
                         if k in KEPT and isinstance(v, KEPT[k]) and not (isinstance(v, str) and len(v) > 80)
                         and not (isinstance(v, float) and not math.isfinite(v))}
        if self._clash():                   # a hand-edited file must not leave two actions on one key
            for a, _, k in ACTIONS:
                self.values["key_" + a] = k

    def _save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            values, base = dict(self.values), self.base
            if self.pending:                # not kept yet: a crash during "Keep this?" must come back to the old picture
                values[self.pending["key"]], values["preset"], base = self.pending["back"], self.pending["preset"], self.pending["base"]
            tmp.write_text(json.dumps({"values": values, "auto_preset": self.auto_preset, "base": base, "kept": self.kept}, indent=1), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            pass                            # a folder that cannot be written: the change still holds until the game closes

    # ------------------------------------------------------------------ what to show
    def _words(self, key: str) -> str:
        if key == "mic" and self.values[key] != "default":
            at = int(self.values[key]) - 1
            return self.mics[at] if at < len(self.mics) else "Windows default"
        return dict(ROWS[key][2])[self.values[key]]

    def _choices(self, key: str) -> list:
        """The values a press of less/more can reach from here."""
        values = [v for v, _ in ROWS[key][2]]
        if key == "preset":
            values.remove("custom")         # Custom is where you land by touching a control, never a choice
        if key == "resolution" and self.desktop:
            values = [v for v in values if v == "desktop" or self._fits(v)]
        if key == "mic":                    # only the microphones this PC has
            values = values[:1 + len(self.mics)]
            if self.values[key] not in values:
                self.values[key] = "default"
        return values

    def _fits(self, res: str) -> bool:
        w, h = (int(x) for x in res.split("x"))
        return not self.desktop or (w <= self.desktop[0] and h <= self.desktop[1])

    def set_voices(self, there: bool) -> None:
        """The suspects can be heard on this PC (or cannot)."""
        with self.lock:
            self.voices = bool(there)

    def set_speaking(self, there: bool) -> None:
        """The detective's spoken questions can be made out on this PC (or cannot)."""
        with self.lock:
            self.speaking = bool(there)

    def _held(self, key: str) -> str:
        """The value a row is held at while this PC cannot do otherwise, or "" when the player's choice stands."""
        if key == "subtitles" and not self.voices:
            return "on"
        if key == "talk_mode" and not self.speaking:
            return "type"
        return ""

    def in_effect(self, key: str) -> str:
        """What the game is told for this setting: the player's choice, unless this PC cannot do it."""
        return self._held(key) or self.values[key]

    def _set_line(self, key: str) -> str:
        from .bridge import line
        if key.startswith("key_"):
            return line("set", key, self.values[key], 0, 0)
        if self._held(key):                 # shown as it is, with neither button: there is nothing to choose
            return line("set", key, dict(ROWS[key][2])[self._held(key)], 0, 0)
        choices, value = self._choices(key), self.values[key]
        at = choices.index(value) if value in choices else -1
        words = self._words(key)
        if key == "preset" and value == "auto":
            words = f"Auto ({dict(ROWS['preset'][2])[self.auto_preset]})"
        if at < 0:                          # Custom: either button leaves it for a preset
            return line("set", key, words, 1, 1)
        return line("set", key, words, 1 if at > 0 else 0, 1 if at < len(choices) - 1 else 0)

    def _notes(self, tab: str) -> list:
        from .bridge import line
        if tab == "picture":
            return [line("note", "picture", PRESET_LINES[self.values["preset"]])]
        if tab == "controls":
            clash = self._clash()
            return [line("note", "controls", clash or KEYS_LINE)]
        if tab == "speaking" and not self.speaking:
            return [line("note", "speaking", NO_SPEAKING_LINE)]
        if tab == "sound" and not self.voices:
            return [line("note", "sound", NO_VOICES_LINE)]
        if tab == "text" and not self.voices:
            return [line("note", "text", SUBTITLES_STAY_LINE)]
        if tab == "speaking":
            mode = self.values["talk_mode"]
            words = SPEAKING_LINES.get(mode) or SPEAKING_LINES[(mode, self.values["listening_on"])]
            return [line("note", "speaking", words.format(key=self.values["key_talk"]))]
        return [line("note", tab, "")]

    def show(self) -> str:
        """Everything the screen needs when it opens."""
        from .bridge import ROW
        with self.lock:
            out = [self._set_line(k) for k in self.values]
            for tab, _, _ in TABS:
                out += self._notes(tab)
            return ROW.join(out)

    # ------------------------------------------------------------------ what the game must do
    def _picture_cmds(self) -> list:
        v = self.values
        out = []
        preset = {"auto": self.auto_preset, "custom": self.base}.get(v["preset"], v["preset"])
        if preset in PRESETS:
            overall, bounce, reflect, tex, shadow, pct = PRESETS[preset]
            for group in ("ViewDistance", "AntiAliasing", "PostProcess", "Effects", "Foliage", "Shading"):
                out.append(f"sg.{group}Quality {overall}")
            out += [f"sg.GlobalIlluminationQuality {bounce}", f"sg.ReflectionQuality {reflect}",
                    f"sg.TextureQuality {tex}", f"sg.ShadowQuality {shadow}", f"sg.ResolutionQuality {pct}"]
        out.append(f"t.MaxFPS {self._fps_cap()}")
        out.append(f"r.VSync {1 if v['vsync'] == 'on' else 0}")
        out.append(f"gamma {v['brightness']}")
        out.append(f"r.MotionBlurQuality {4 if v['motion_blur'] == 'on' else 0}")
        try:
            out += [c for c in (self.beside() if self.beside else []) if isinstance(c, str) and "\n" not in c]
        except Exception:
            pass                            # a look at the PC that failed must not cost the player their settings
        return out + [c for c in [self._res_cmd()] if c]

    def _fps_cap(self) -> int:
        """The limit sent to the engine. The player's own choice as it stands. "No limit" with V-Sync
        on is no limit (the screen sets the pace); with V-Sync off it is the screen's refresh rate
        when that is known, and 0 (none) when it is not."""
        limit = int(self.values["fps_limit"])
        if limit:
            return limit
        if self.values["vsync"] == "on":
            return 0
        try:
            hz = self.screen_hz() if self.screen_hz else None
        except Exception:
            hz = None
        return int(hz) if isinstance(hz, (int, float)) and 24 <= hz <= 1000 else 0

    def _res_cmd(self) -> str:
        """P-8: never a size the screen cannot show; a saved size that no longer fits starts windowed."""
        res, mode = self.values["resolution"], {"fullscreen": "f", "borderless": "wf", "windowed": "w"}[self.values["window"]]
        if res == "desktop":
            if not self.desktop:
                return ""                    # the game has not said how big the screen is yet: leave the window alone
            res = f"{self.desktop[0]}x{self.desktop[1]}"
            if mode == "w":
                res = max((r for r in RESOLUTIONS if self._fits(r) and r != res), default="1280x720")
        elif not self._fits(res):
            res, mode = max((r for r in RESOLUTIONS if self._fits(r)), default="1280x720"), "w"
        return f"r.SetRes {res}{mode}"

    def _effects(self, keys) -> list:
        """The lines that make these settings take hold in the game."""
        from .bridge import line
        out, v = [], self.values
        keys = set(keys)
        if keys & (set(CUSTOM_MAKERS) | {"preset", "motion_blur"}):
            out += [line("cmd", c) for c in self._picture_cmds()]
        if keys & {"vol_everything", "vol_voices", "vol_music", "vol_room"}:
            out += [line("vol", g, f"{int(v['vol_' + g]) / 100:.2f}") for g in ("everything", "voices", "music", "room")]
        out += [line("opt", k, self.in_effect(k)) for k in OPTS if k in keys]
        out += [line("opt", k, v[k]) for k in sorted(keys) if k.startswith("key_")]
        return out

    def apply_all(self) -> str:
        """Sent when the game starts: everything, so the saved settings take hold."""
        from .bridge import ROW
        with self.lock:
            return ROW.join(self._effects(self.values) + self._unmaps(True))

    # ------------------------------------------------------------------ changes
    def _answer(self, changed, tabs=()) -> str:
        from .bridge import ROW
        out = [self._set_line(k) for k in changed]
        # A key's tab is Controls; the talk key is also named in the Speaking tab's note ("Hold ... and speak").
        for tab in dict.fromkeys(list(tabs) + [ROWS[k][0] if k in ROWS else "controls" for k in changed]
                                 + ["speaking" for k in changed if k == "key_talk"]):
            out += self._notes(tab)
        return ROW.join(out + self._effects(changed))

    def _expire(self) -> list:
        """A "Keep this?" nobody answered: go back (S-3). Returns the keys that changed."""
        p = self.pending
        if p and self.clock() >= p["until"]:
            return self._back(p)
        return []

    def _back(self, p) -> list:
        self.pending = None
        self.values[p["key"]], self.values["preset"], self.base = p["back"], p["preset"], p["base"]
        self._save()
        return [p["key"], "preset"]

    def _closed(self, out: str) -> str:
        """Tell the screen to take "Keep this?" down: the question was answered for it."""
        from .bridge import ROW, line
        return out + ROW + line("confirm", 0, "")

    def step(self, key: str, direction: int) -> str:
        """One press of "less" (-1) or "more" (+1) on a row."""
        from .bridge import ROW, line
        with self.lock:
            if key not in ROWS:
                return line("error", "No such setting.")
            was_asking = bool(self.pending)
            changed = self._expire()
            if self.pending and self.pending["key"] != key:
                changed += self._settle(False)               # one question at a time: the earlier change goes back
            if self._held(key):                              # nothing to choose on this PC: the choice kept is left alone
                out = self._answer(changed or [key])
                return self._closed(out) if was_asking and not self.pending else out
            choices = self._choices(key)
            value = self.values[key]
            at = choices.index(value) if value in choices else (-1 if direction > 0 else len(choices))
            to = min(len(choices) - 1, max(0, at + (1 if direction > 0 else -1)))
            if choices[to] == value:
                out = self._answer(changed or [key])
                return self._closed(out) if was_asking and not self.pending else out
            if key in NEEDS_KEEPING and not self.pending:
                self.pending = {"key": key, "back": value, "preset": self.values["preset"], "base": self.base,
                                "until": self.clock() + KEEP_SECONDS}
            elif key in NEEDS_KEEPING:
                self.pending["until"] = self.clock() + KEEP_SECONDS
            self.values[key] = choices[to]
            if key == "mic":
                self.kept["mic_name"] = "" if choices[to] == "default" else self.mics[int(choices[to]) - 1]
            changed.append(key)
            if key in CUSTOM_MAKERS and self.values["preset"] != "custom":
                self.base = {"auto": self.auto_preset}.get(self.values["preset"], self.values["preset"])
                self.values["preset"] = "custom"
                changed.append("preset")
            self._save()
            out = self._answer(dict.fromkeys(changed))
            if self.pending:
                out += ROW + line("confirm", KEEP_SECONDS, "Keep this?")
            elif was_asking:
                out = self._closed(out)
            return out

    def choose(self, key: str, value: str) -> str:
        """Set a row straight to one of its choices (the microphone check's three buttons). Not for the rows
        that ask "Keep this?": those are only ever stepped."""
        from .bridge import line
        with self.lock:
            if key not in ROWS or key in NEEDS_KEEPING or key in CUSTOM_MAKERS or key == "preset":
                return line("error", "No such setting.")
            if value not in self._choices(key):
                return line("error", "No such choice.")
            if self._held(key):             # as in step(): nothing to choose on this PC, and the kept choice stays
                return self._answer([key])
            self.values[key] = value
            if key == "mic":
                self.kept["mic_name"] = "" if value == "default" else self.mics[int(value) - 1]
            self._save()
            return self._answer([key])

    def set_mics(self, names: list) -> None:
        """The ear tells which microphones this PC has (Windows' own choice is not in the list). The chosen
        one is followed by name, so plugging something in does not quietly move the choice to another device."""
        with self.lock:
            self.mics = [str(n)[:60] for n in names][:MAX_MICS]
            name = self.kept.get("mic_name") or ""
            want = str(self.mics.index(name) + 1) if name in self.mics else "default"
            if self.values["mic"] != want:
                self.values["mic"] = want
                self._save()

    def keep_fact(self, **facts) -> None:
        with self.lock:
            self.kept.update({k: v for k, v in facts.items() if k in KEPT and isinstance(v, KEPT[k])})
            self._save()

    def _settle(self, keep: bool) -> list:
        p, self.pending = self.pending, None
        if not p or keep:
            return []
        return self._back(p)

    def keep(self, yes: bool) -> str:
        """The answer to "Keep this?". No answer within KEEP_SECONDS counts as no."""
        with self.lock:
            changed = self._expire() or self._settle(yes)
            self._save()                    # a kept change reaches the file only now
            return self._closed(self._answer(changed, tabs=["picture"]))

    def reset(self, tab: str) -> str:
        """S-4: "Reset this tab". Never touches the AI key or service: that tab is not kept here."""
        from .bridge import ROW, line
        with self.lock:
            fresh = defaults()
            if tab == "controls":
                keys = [k for k in self.values if k.startswith("key_")] + [k for k, r in ROWS.items() if r[0] == tab]
            else:
                keys = [k for k, r in ROWS.items() if r[0] == tab]
            if not keys:
                return line("error", "No such tab.")
            was_asking = bool(self.pending)
            back = self._expire() or self._settle(False)     # an unanswered "Keep this?" is a no, whatever tab is reset
            changed = back + [k for k in keys if self.values[k] != fresh[k] and k not in back]
            for k in keys:
                self.values[k] = fresh[k]
            if tab == "speaking":
                self.kept["mic_name"] = ""
            self._save()
            out = self._answer(changed, tabs=[tab])
            if tab == "controls":
                out = ROW.join([out] + self._unmaps(False))
            return self._closed(out) if was_asking else out

    # ------------------------------------------------------------------ keys (C-1, C-4)
    def _clash(self) -> str:
        seen = {}
        for a, label, _ in ACTIONS:
            k = self.values["key_" + a]
            if fold(k) in seen:
                return f"{k} is given to both {seen[fold(k)]} and {label}."
            seen[fold(k)] = label
        return ""

    def bind(self, action: str, key_name: str) -> str:
        """Give an action the key the player has just pressed. A key another action has, or one the menus need,
        is refused (C-4): the answer is an error and a note saying why, and the game's input is left alone.
        Taken, the answer ends with `map <mapping> <action>`: the screen gives the key it is holding to that
        mapping of the game's input (D60). The key itself never comes back here, so it cannot be misspelt."""
        from .bridge import ROW, line
        with self.lock:
            key_name = " ".join(str(key_name).split())
            labels = {a: label for a, label, _ in ACTIONS}
            if action not in labels:
                return line("error", "No such action.")
            why = ""
            if not _well_formed(key_name):
                why = "That key cannot be used."
            elif not _usable_key(key_name):
                why = f"{key_name} is needed by the menus and the question box."
            else:
                for other, label in labels.items():
                    if other != action and fold(self.values["key_" + other]) == fold(key_name):
                        why = f"{key_name} is already {label}. Change that one first."
            self.refused = why
            if why:
                return ROW.join([line("error", why), line("note", "controls", why)])
            self.values["key_" + action] = _as_default(action, key_name)
            self._save()
            return self._answer(["key_" + action]) + ROW + line("map", MAPPINGS[action], action)

    def listen(self, action: str) -> str:
        """The screen is waiting for a key for this action (or, with no action, has stopped waiting). When it stops,
        the screen cannot tell whether a key was caught (the engine says "stopped" and "caught" in either order),
        so a refusal stays up until the next key is asked for: the player must see why their key was not taken."""
        from .bridge import line
        with self.lock:
            labels = {a: label for a, label, _ in ACTIONS}
            if action in labels:
                self.refused = ""
                return line("note", "controls", LISTEN_LINE.format(label=labels[action]))
            return line("note", "controls", self.refused) if self.refused else self._notes("controls")[0]

    def _unmaps(self, only_default: bool) -> list:
        """`unmap <mapping>`: the game puts that mapping back on the key it ships with. Sent for the whole list when
        the Controls tab is reset, and at the start for every action still on its own key, so a game whose
        settings.json was lost does not keep keys the screen no longer shows."""
        from .bridge import line
        return [line("unmap", MAPPINGS[a]) for a, _l, k in ACTIONS
                if not only_default or fold(self.values["key_" + a]) == fold(k)]

    # ------------------------------------------------------------------ what the game tells us
    def screen(self, width: int, height: int) -> str:
        """The desktop's size, told by the game at start. Sizes that do not fit are no longer offered."""
        from .bridge import ROW, line
        with self.lock:
            if not (640 <= width <= 16384 and 480 <= height <= 16384):
                return line("error", "Not a screen size.")
            self.desktop = (int(width), int(height))
            if self.values["resolution"] != "desktop" and not self._fits(self.values["resolution"]):
                self.pending = None
                self.values["resolution"], self.values["window"] = "desktop", "windowed"     # P-8
                self._save()
            return ROW.join([self._set_line("resolution"), self._set_line("window"), line("cmd", self._res_cmd())])

    def benchmark(self, score: float) -> str:
        """P-2: the engine's own hardware benchmark, run once by the game when the preset is Auto.
        The score is the lower of its CPU and GPU figures (about 100 is a mid-range PC). The cut-offs
        are starting values until tools\\perf.cmd has measured real PCs."""
        from .bridge import line
        with self.lock:
            if not math.isfinite(score) or score < 0:
                return line("error", "Not a benchmark score.")
            self.auto_preset = ("performance" if score < 70 else "balanced" if score < 130 else
                                "quality" if score < 260 else "cinematic")
            self._save()
            return self._answer(["preset"])
