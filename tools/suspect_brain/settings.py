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

Saved in the same folder as the AI choice (docs/AI_KEY_SETUP.md section 3), in settings.json, apart
from any game save, so a new game never resets it (S-5). Picture settings are saved here too and sent
again as console commands when the game starts, which keeps the screen and the saved state in one place.

Only what PLAN.md and the requirements draft allow is here. The lines marked (proposal) in that draft
(field of view, film grain, a Lumen-off preset, face captions, a relaxed clock) are not built.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from . import keystore

KEEP_SECONDS = 15                       # S-3: a new resolution or window mode goes back by itself

ON_OFF = [("off", "Off"), ("on", "On")]


def _steps(lo: int, hi: int, step: int, unit: str = "") -> list:
    return [(str(v), f"{v}{unit}") for v in range(lo, hi + 1, step)]


RESOLUTIONS = ["1280x720", "1600x900", "1920x1080", "2560x1440", "3440x1440", "3840x2160"]

# P-3: what each picture preset sets. Starting values, to be replaced by measured ones
# (docs/PERF_BUDGET.md section 3). Every preset keeps Lumen on (P-4).
#            overall  bounce light  reflections  textures  shadows  drawn at (percent)
PRESETS = {
    "performance": (3, 2, 2, 3, 3, 67),
    "balanced":    (3, 3, 3, 3, 3, 75),
    "quality":     (3, 3, 3, 4, 4, 100),
    "cinematic":   (4, 4, 4, 4, 4, 100),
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
        ("fps_limit", "Frame rate limit", [("30", "30"), ("60", "60"), ("120", "120"), ("0", "No limit")], "60"),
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
# C-1: every action can be given another key. D9's few actions and the keys the game ships with.
ACTIONS = [("forward", "Walk forward", "W"), ("back", "Walk back", "S"), ("left", "Walk left", "A"), ("right", "Walk right", "D"),
           ("interact", "Look closer, talk", "E"), ("notebook", "Notebook", "Tab"), ("leave", "Leave", "Escape"), ("pause", "Pause", "P")]
# Keys the typed-question box and the menus need for themselves.
RESERVED = {"Enter", "LeftMouseButton", "RightMouseButton", "BackSpace"}

ROWS = {key: (tab, label, choices, default) for tab, _, rows in TABS for key, label, choices, default in rows}
NEEDS_KEEPING = ("resolution", "window")
CUSTOM_MAKERS = ("resolution", "window", "fps_limit", "vsync", "brightness")     # P-5: touching one makes the preset "Custom"
OPTS = ("subtitles", "subtitle_size", "subtitle_back", "text_size", "plain_notebook", "mono", "mouse_speed", "stick_speed", "invert_look")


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
        self.desktop = None                 # (w, h) once the game has told us
        self.pending = None                 # {"key", "back", "until"} while "Keep this?" is up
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
            elif key.startswith("key_") and key in self.values and isinstance(value, str) and 0 < len(value) <= 40:
                self.values[key] = value
        if saved.get("auto_preset") in PRESETS:
            self.auto_preset = saved["auto_preset"]
        if self._clash():                   # a hand-edited file must not leave two actions on one key
            for a, _, k in ACTIONS:
                self.values["key_" + a] = k

    def _save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"values": self.values, "auto_preset": self.auto_preset}, indent=1), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            pass                            # a folder that cannot be written: the change still holds until the game closes

    # ------------------------------------------------------------------ what to show
    def _words(self, key: str) -> str:
        return dict(ROWS[key][2])[self.values[key]]

    def _choices(self, key: str) -> list:
        """The values a press of less/more can reach from here."""
        values = [v for v, _ in ROWS[key][2]]
        if key == "preset":
            values.remove("custom")         # Custom is where you land by touching a control, never a choice
        if key == "resolution" and self.desktop:
            values = [v for v in values if v == "desktop" or self._fits(v)]
        return values

    def _fits(self, res: str) -> bool:
        w, h = (int(x) for x in res.split("x"))
        return not self.desktop or (w <= self.desktop[0] and h <= self.desktop[1])

    def _set_line(self, key: str) -> str:
        from .bridge import line
        if key.startswith("key_"):
            return line("set", key, self.values[key], 0, 0)
        choices, value = self._choices(key), self.values[key]
        at = choices.index(value) if value in choices else -1
        words = self._words(key)
        if key == "preset" and value == "auto":
            words = f"Auto ({dict(ROWS['preset'][2])[self.auto_preset]})"
        return line("set", key, words, 1 if at > 0 else 0, 1 if at < len(choices) - 1 else 0)

    def _notes(self, tab: str) -> list:
        from .bridge import line
        if tab == "picture":
            return [line("note", "picture", PRESET_LINES[self.values["preset"]])]
        if tab == "controls":
            clash = self._clash()
            return [line("note", "controls", clash or "Every action has its own key.")]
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
        preset = self.auto_preset if v["preset"] == "auto" else v["preset"]
        if preset in PRESETS:
            overall, bounce, reflect, tex, shadow, pct = PRESETS[preset]
            for group in ("ViewDistance", "AntiAliasing", "PostProcess", "Effects", "Foliage", "Shading"):
                out.append(f"sg.{group}Quality {overall}")
            out += [f"sg.GlobalIlluminationQuality {bounce}", f"sg.ReflectionQuality {reflect}",
                    f"sg.TextureQuality {tex}", f"sg.ShadowQuality {shadow}", f"sg.ResolutionQuality {pct}"]
        out.append(f"t.MaxFPS {v['fps_limit']}")
        out.append(f"r.VSync {1 if v['vsync'] == 'on' else 0}")
        out.append(f"gamma {v['brightness']}")
        out.append(f"r.MotionBlurQuality {4 if v['motion_blur'] == 'on' else 0}")
        return out + [c for c in [self._res_cmd()] if c]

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
        out += [line("opt", k, v[k]) for k in OPTS if k in keys]
        out += [line("opt", k, v[k]) for k in sorted(keys) if k.startswith("key_")]
        return out

    def apply_all(self) -> str:
        """Sent when the game starts: everything, so the saved settings take hold."""
        from .bridge import ROW
        with self.lock:
            return ROW.join(self._effects(self.values))

    # ------------------------------------------------------------------ changes
    def _answer(self, changed, tabs=()) -> str:
        from .bridge import ROW
        out = [self._set_line(k) for k in changed]
        for tab in dict.fromkeys(list(tabs) + [ROWS[k][0] if k in ROWS else "controls" for k in changed]):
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
        self.values[p["key"]], self.values["preset"] = p["back"], p["preset"]
        self._save()
        return [p["key"], "preset"]

    def step(self, key: str, direction: int) -> str:
        """One press of "less" (-1) or "more" (+1) on a row."""
        from .bridge import ROW, line
        with self.lock:
            if key not in ROWS:
                return line("error", "No such setting.")
            changed = self._expire()
            if self.pending and self.pending["key"] != key:
                changed += self._settle(False)               # one question at a time: the earlier change goes back
            choices = self._choices(key)
            value = self.values[key]
            at = choices.index(value) if value in choices else (-1 if direction > 0 else len(choices))
            to = min(len(choices) - 1, max(0, at + (1 if direction > 0 else -1)))
            if choices[to] == value:
                return self._answer(changed or [key])
            if key in NEEDS_KEEPING and not self.pending:
                self.pending = {"key": key, "back": value, "preset": self.values["preset"], "until": self.clock() + KEEP_SECONDS}
            elif key in NEEDS_KEEPING:
                self.pending["until"] = self.clock() + KEEP_SECONDS
            self.values[key] = choices[to]
            changed.append(key)
            if key in CUSTOM_MAKERS and self.values["preset"] != "custom":
                self.values["preset"] = "custom"
                changed.append("preset")
            self._save()
            out = self._answer(dict.fromkeys(changed))
            if self.pending:
                out += ROW + line("confirm", KEEP_SECONDS, "Keep this?")
            return out

    def _settle(self, keep: bool) -> list:
        p, self.pending = self.pending, None
        if not p or keep:
            return []
        return self._back(p)

    def keep(self, yes: bool) -> str:
        """The answer to "Keep this?". No answer within KEEP_SECONDS counts as no."""
        with self.lock:
            changed = self._expire() or self._settle(yes)
            return self._answer(changed, tabs=["picture"])

    def reset(self, tab: str) -> str:
        """S-4: "Reset this tab". Never touches the AI key or service: that tab is not kept here."""
        from .bridge import line
        with self.lock:
            fresh = defaults()
            if tab == "controls":
                keys = [k for k in self.values if k.startswith("key_")] + [k for k, r in ROWS.items() if r[0] == tab]
            else:
                keys = [k for k, r in ROWS.items() if r[0] == tab]
            if not keys:
                return line("error", "No such tab.")
            self.pending = None
            changed = [k for k in keys if self.values[k] != fresh[k]]
            for k in keys:
                self.values[k] = fresh[k]
            self._save()
            return self._answer(changed, tabs=[tab])

    # ------------------------------------------------------------------ keys (C-1, C-4)
    def _clash(self) -> str:
        seen = {}
        for a, label, _ in ACTIONS:
            k = self.values["key_" + a]
            if k in seen:
                return f"{k} is given to both {seen[k]} and {label}."
            seen[k] = label
        return ""

    def bind(self, action: str, key_name: str) -> str:
        """Give an action another key. A key another action has, or one the menus need, is refused (C-4)."""
        from .bridge import line
        with self.lock:
            key_name = " ".join(str(key_name).split())
            labels = {a: label for a, label, _ in ACTIONS}
            if action not in labels:
                return line("error", "No such action.")
            if not key_name or len(key_name) > 40 or not key_name.replace("_", "").isalnum():
                return line("error", "That key cannot be used.")
            if key_name in RESERVED:
                return line("error", f"{key_name} is needed by the menus and the question box.")
            for other, label in labels.items():
                if other != action and self.values["key_" + other] == key_name:
                    return line("error", f"{key_name} is already {label}. Change that one first.")
            self.values["key_" + action] = key_name
            self._save()
            return self._answer(["key_" + action])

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
        with self.lock:
            self.auto_preset = ("performance" if score < 70 else "balanced" if score < 130 else
                                "quality" if score < 260 else "cinematic")
            self._save()
            return self._answer(["preset"])
