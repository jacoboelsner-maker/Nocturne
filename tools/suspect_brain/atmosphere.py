"""The light and the air of the night: what the hour does to the moon, the candles, the sea, the sky
and the sounds of the island, 23:10 to the launch at 06:10 (docs/NIGHT_LIGHT.md; decision D43).

The numbers are data (data/night/atmosphere.json). This module reads them, works out the values for
any minute of the night, and hands the game only what has changed since it last asked, as rows on the
clock's own answer (clock.py, POST /bp/clock). The game is Blueprints only (D8): it parses numbers and
sets them, and decides nothing.

    moon     <pitch> <yaw> <lux> <r> <g> <b>                    the moon light's rotation, strength, colour
    glow     <tag> <candelas>                                   a candle light
    candle   <index> <wax scale z> <wax further down cm> <flame further down cm> <lit 0|1>
    grade    <tag> <weight 0..1>                                the small-hours grade and the grey before dawn
    fog      <density>                                          its colour is left to the sky
    skytint  <r> <g> <b>                                        the sky light's colour
    dome     <r> <g> <b>                                        the sky itself: how many times its night brightness, per channel
    sea      <r> <g> <b>                                        the sea's own colour
    bed      <tag> <level>                                      a looping sound, as a multiple of its own volume
    show     <tag> <0|1>                                        the fishing lamps
    spot     <tag> <volume>                                     a sound that happens now and then: play it once

Colours are linear, 0 to 1. A row is sent when its values differ from the last ones sent to that game,
so most answers carry none: the clock moves a minute or three at a time and the light with it. The game
says `fresh=1` until an answer has carried the hour to it, and is sent everything on such an asking (a
belt beside the braces: a new level has a new game id, and so a new memory here, and a continued night
is forgotten on purpose). A candle's two distances are how much further down to move it than the last
row said, from where the level put it: the game keeps no record of where a candle began.

What is not here: the crickets, the dawn birds and the sky light's strength are the clock's
(clock.air); the dawn itself (the sun, the moon keyed out, the sky light, the launch) is the dawn
sequences' (tools/unreal/build_sequences.py), which touch no grade, fog or sea. So when the case is
closed the helper sends one last set (closing): both grades off, and the fog, sea and sounds as at
06:10, whatever the hour of the verdict. Then nothing more, so the two never pull at the same light.
"""
from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path

from . import clock

DATA = Path(__file__).resolve().parents[2] / "data" / "night" / "atmosphere.json"
# The study's French doors, for the moon's patch on the floor: x from, x to, the wall's y, the transom's height.
FRENCH_DOORS = (932.0, 1088.0, 400.0, 176.0)
_DATA: dict | None = None


def load() -> dict:
    """The night's data, read once. Times become minutes since 23:10 and colours linear triples."""
    global _DATA
    if _DATA is None:
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        raw["curves"] = {name: [(clock.minutes_at(t), _value(v)) for t, v in points]
                         for name, points in raw["curves"].items() if name != "about"}
        for c in raw["candles"]["list"]:
            c["burn"] = [(clock.minutes_at(t), float(v)) for t, v in c["burn"]]
            c["out"] = None if c["out"] is None else clock.minutes_at(c["out"])
        for s in _named(raw["spots"]).values():
            s["every"] = [(clock.minutes_at(t), lo, hi) for t, lo, hi in s["every"]]
        _DATA = raw
    return _DATA


def _named(section: dict) -> dict:
    return {k: v for k, v in section.items() if k != "about"}


def linear(hex_colour: str) -> tuple[float, float, float]:
    """"#14325C" as linear red, green, blue (the same sum as tools/unreal/villa_kit.py)."""
    h = hex_colour.lstrip("#")

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def _value(v):
    return linear(v) if isinstance(v, str) else float(v)


def at(name: str, minutes) -> float | tuple:
    """One curve at one minute of the night: a number, or a linear colour."""
    points, m = load()["curves"][name], clock.clamp(minutes)
    if m <= points[0][0]:
        return points[0][1]
    for (m0, v0), (m1, v1) in zip(points, points[1:]):
        if m <= m1:
            k = (m - m0) / (m1 - m0)
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * k for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * k
    return points[-1][1]


# ----------------------------------------------------------------------------- candles
def _burn(c: dict, m: float) -> float:
    pts = c["burn"]
    for (m0, v0), (m1, v1) in zip(pts, pts[1:]):
        if m <= m1:
            return v0 + (v1 - v0) * (max(m, m0) - m0) / (m1 - m0)
    return pts[-1][1]


def _flame(c: dict, m: float, gutter: float) -> float:
    """How much of a flame is left: 1, then down to 0 over the last minutes before it dies."""
    if c["out"] is None:
        return 1.0
    return max(0.0, min(1.0, (c["out"] - m) / gutter)) if gutter > 0 else float(m < c["out"])


def candles(minutes) -> list[dict]:
    """Every candle at this minute: how much is burned, whether it is lit, and what the game must set."""
    d, m = load()["candles"], clock.clamp(minutes)
    out = []
    for i, c in enumerate(d["list"]):
        part = _burn(c, m)
        lost = c["length_cm"] * part
        out.append({"index": i, "id": c["id"], "burned": part, "lit": c["out"] is None or m < c["out"],
                    "flame": _flame(c, m, d["gutter_minutes"]), "light": c["light"],
                    "wax_scale_z": c["scale_z"] * (1.0 - part),
                    "wax_down": lost / 2.0 if c["pivot"] == "centre" else 0.0,      # a mesh held by its middle shrinks from both ends
                    "flame_down": lost})
    return out


def glows(minutes) -> dict[str, float]:
    """Each candle light's strength in candelas: its 23:10 value times the share of its flames still burning."""
    d = load()
    share: dict[str, list[float]] = {}
    for c in candles(minutes):
        share.setdefault(c["light"], []).append(c["flame"])
    return {label: light["cd"] * sum(share[label]) / len(share[label])
            for label, light in _named(d["candles"]["lights"]).items()}


def lights_lit(minutes) -> dict[str, dict]:
    """Every local light that is on at this minute: {label: {shadows, room}}. For the budget (PERF_BUDGET.md)."""
    d = load()
    lit = dict(_named(d["steady"]))
    strength = glows(minutes)
    lit.update({k: v for k, v in _named(d["candles"]["lights"]).items() if strength[k] > 0.0})
    return lit


def worst_view(minutes) -> int:
    """Shadow-casting lights in the heaviest view there is: from the terrace through the arches, so the
    parlor's, the terrace's, and the moon. The study and the terrace never share a view with the parlor's lamps
    and the study's both (the study's walls are solid to the west)."""
    return 1 + sum(1 for v in lights_lit(minutes).values() if v["shadows"] and v["room"] in ("parlor", "terrace"))


# ----------------------------------------------------------------------------- the moon
def to_moon(minutes) -> tuple[float, float, float]:
    """The unit vector from the ground toward the moon (the reverse of the way its light travels)."""
    p, y = math.radians(-at("moon_pitch", minutes)), math.radians(at("moon_yaw", minutes))
    return (-math.cos(p) * math.cos(y), -math.cos(p) * math.sin(y), math.sin(p))


def moon_patch(minutes) -> list[tuple[float, float]]:
    """Where the moon through the study's French doors lies on the floor: four corners, level centimetres."""
    x0, x1, wall, top = FRENCH_DOORS
    tx, ty, tz = to_moon(minutes)
    reach = top / tz                                   # along the ray, from the transom down to the floor
    dx, dy = -tx * reach, -ty * reach
    return [(x0, wall), (x1, wall), (x1 + dx, wall + dy), (x0 + dx, wall + dy)]


# ----------------------------------------------------------------------------- the rows
def _n(v: float, places: int) -> str:
    s = f"{v:.{places}f}"
    return "0" if float(s) == 0 else s


def _rgb(c) -> tuple[str, str, str]:
    return tuple(_n(x, 3) for x in c)


def dome(minutes) -> tuple[float, float, float]:
    """What the sky's own brightness is multiplied by, red, green and blue (SkyAtmosphere's sky luminance
    factor). 1 1 1 all night. From five it rises, and warmer than it is bright, because a sky lit only by a
    blue moon is blue and the hour wants grey. The moon stays the sky's only light: nothing new is lit."""
    gain = at("dome_gain", minutes)
    return tuple(gain * c for c in at("dome_colour", minutes))


def rows(minutes) -> list[tuple]:
    """Everything the hour sets, as the rows the game is sent. Does not include the sounds that happen
    now and then (spots), which are a matter of chance and real seconds."""
    d, m = load(), clock.clamp(minutes)
    exact = m
    slow = m - m % d["steps"]["air_minutes"]                # the slow things move in steps (data: "steps")
    waxed = {c["index"]: c for c in candles(m - m % d["steps"]["candle_minutes"])}
    out = [("moon", _n(at("moon_pitch", m), 1), _n(at("moon_yaw", m), 1), _n(at("moon_lux", m), 2), *_rgb(at("moon_colour", m)))]
    for label, cd in glows(m).items():
        out.append(("glow", "NIGHT_GLOW_" + label, _n(cd, 2)))
    for c in candles(exact):                                # lit or not is to the minute; the wax is stepped
        w = waxed[c["index"]]
        out.append(("candle", c["index"], _n(w["wax_scale_z"], 4), _n(w["wax_down"], 1), _n(w["flame_down"], 1), int(c["lit"])))
    m = slow
    out.append(("grade", "NIGHT_GRADE_DEEP", _n(at("grade_deep", m), 2)))
    out.append(("grade", "NIGHT_GRADE_GREY", _n(at("grade_grey", m), 2)))
    out.append(("fog", _n(at("fog_density", m), 4)))
    out.append(("skytint", *_rgb(at("sky_tint", m))))
    out.append(("dome", *_rgb(dome(m))))
    out.append(("sea", *_rgb(at("sea_tint", m))))
    for tag, bed in _named(d["beds"]).items():
        out.append(("bed", tag, _n(at(bed["level"], m), 2)))
    for tag, thing in _named(d["shown"]).items():
        out.append(("show", tag, int(at(thing["curve"], m) >= 0.5)))
    return out


def closing() -> list[tuple]:
    """The one last set, sent when the case is closed (data: "dawn"): both grades off so the endings play
    in colour, and the air as it is at the launch. No moon, candle or candle light: the dawn sequences
    key the moon out themselves, and a candle is where the night left it."""
    m = clock.minutes_at(load()["dawn"]["time"])
    out = []
    for row in rows(m):
        if row[0] == "grade":
            out.append((row[0], row[1], "0"))
        elif row[0] in ("fog", "skytint", "dome", "sea", "bed", "show"):
            out.append(row)
    return out


PAUSE = 4.0     # the game asks every two seconds while walking: a longer gap was a screen, a talk or a pause


def _key(row: tuple) -> tuple:
    """What a row is about, so a newer one replaces it: its kind, and its tag or index where it has one."""
    return row[:2] if row[0] in ("glow", "candle", "grade", "bed", "show") else row[:1]


def spot_tag(name: str, k: int) -> str:
    return "NIGHT_SPOT_%s_%d" % (name.upper(), k + 1)


def spot_wait(name: str, minutes) -> tuple[float, float] | None:
    """The shortest and longest wait, in real seconds, before this sound comes again. None: not at this hour."""
    s, m = load()["spots"][name], clock.clamp(minutes)
    lo = hi = None
    for start, a, b in s["every"]:
        if m >= start:
            lo, hi = a, b
    if lo is None:
        return None
    if s["by_wind"]:
        wind = at("wind", m)
        if wind < 0.3:
            return None
        lo, hi = lo / wind, hi / wind
    return float(lo), float(hi)


class Memory:
    """What one game has been sent, and when each now-and-then sound is next due. Kept with the running
    game only, never saved: a night that is continued is sent everything again and its chances start over."""

    def __init__(self, seed=None, now=time.monotonic):
        self.sent: dict[tuple, tuple] = {}
        self.down: dict[int, tuple[int, int]] = {}      # how far each candle and its flame have been lowered, in millimetres
        self.next: dict[str, float] = {}
        self.rng = random.Random(seed)
        self.now = now
        self.walked: float | None = None                # when the player was last known to be walking
        self.closed = False                             # the closing set has gone

    def due(self, state, walking: bool = True, fresh: bool = False) -> list[tuple]:
        """The rows the game should apply now. Once the case is closed, the closing set once and then
        nothing: the dawn has the light. If the data file is missing or damaged, in any way at all, there
        is nothing to send and the night goes on as built: the clock's own answer must never fail for
        want of a colour. Nothing is marked as sent unless the whole answer was made."""
        keep = (dict(self.sent), dict(self.down), dict(self.next), self.walked, self.closed)
        try:
            return self._due(state, walking, fresh)
        except Exception:
            self.sent, self.down, self.next, self.walked, self.closed = keep
            return []

    def _due(self, state, walking: bool, fresh: bool) -> list[tuple]:
        if fresh:
            self.sent.clear()
            self.down.clear()
            self.closed = False
        if state.case_closed:
            if self.closed:
                return []
            self.closed = True
            return self._changed(closing())
        out = self._changed(rows(state.clock))
        t = self.now()
        if walking:
            # Time spent in an interview, the notebook or a pause is not time on the terrace: every wait is
            # put off by it, or each long talk would end with the shutter, the door and the ice all at once.
            if self.walked is not None and t - self.walked > PAUSE:
                self.next = {k: v + (t - self.walked) for k, v in self.next.items()}
            self.walked = t
            out += self._spots(state.clock, t)
        return out

    def _changed(self, wanted: list[tuple]) -> list[tuple]:
        out = []
        for row in wanted:
            if self.sent.get(_key(row)) != row:
                self.sent[_key(row)] = row
                if row[0] == "candle":
                    # The game has no memory of where a candle began, so it is told how much further down to
                    # move it than last time. The sums are kept in millimetres so nothing drifts.
                    kind, i, scale, wax, flame, lit = row
                    was = self.down.get(i, (0, 0))
                    now = (round(float(wax) * 10), round(float(flame) * 10))
                    self.down[i] = now
                    row = (kind, i, scale, _n((now[0] - was[0]) / 10, 1), _n((now[1] - was[1]) / 10, 1), lit)
                out.append(row)
        return out

    def _spots(self, minutes, t: float) -> list[tuple]:
        out = []
        for name, s in _named(load()["spots"]).items():
            wait = spot_wait(name, minutes)
            if wait is None:
                self.next.pop(name, None)           # stopped for this hour: if it comes back, it waits afresh
                continue
            if name not in self.next:
                self.next[name] = t + self.rng.uniform(*wait)
                continue
            if t >= self.next[name]:
                self.next[name] = t + self.rng.uniform(*wait)
                volume = max(0.4, min(1.0, at("wind", minutes))) if s.get("volume_by_wind") else 1.0
                out.append(("spot", spot_tag(name, self.rng.randrange(len(s["sounds"]))), _n(volume, 2)))
        return out


def memory(engine) -> Memory:
    """The game's own memory of what it has been sent (made on first asking)."""
    m = getattr(engine, "air", None)
    if m is None:
        m = engine.air = Memory()
    return m


def forget(engine) -> None:
    """A night has been continued: the level is as it was built, so everything is owed again."""
    engine.air = None


# ----------------------------------------------------------------------------- for people
def table(times=("23:10", "00:00", "01:00", "02:00", "03:00", "04:00", "05:00", "05:15", "05:30", "05:45", "06:00", "06:10")) -> list[dict]:
    """The night at a glance, one line per time: what docs/NIGHT_LIGHT.md prints."""
    out = []
    for t in times:
        m = clock.minutes_at(t)
        cs = candles(m)
        crickets, birds, sky = clock.air(m)
        out.append({"time": t, "minute": m,
                    "moon": (round(-at("moon_pitch", m), 1), round((at("moon_yaw", m) + 270.0) % 360.0, 1), round(at("moon_lux", m), 2)),     # height, compass bearing, lux
                    "candles_lit": sum(c["lit"] for c in cs), "candles": len(cs),
                    "shortest_cm": round(min(load()["candles"]["list"][c["index"]]["length_cm"] - c["flame_down"] for c in cs if c["lit"]), 1),
                    "deep": round(at("grade_deep", m), 2), "grey": round(at("grade_grey", m), 2), "sky": sky, "dome": round(at("dome_gain", m), 2),
                    "fog": round(at("fog_density", m), 4), "wind": round(at("wind", m), 2), "sea_sound": round(at("sea_sound", m), 2),
                    "crickets": crickets, "birds": birds, "moths": round(at("moths", m), 2),
                    "lampare": at("fishing_lamps", m) >= 0.5,
                    "shadow_lights": worst_view(m)})
    return out


def markdown() -> str:
    """The table in docs/NIGHT_LIGHT.md section 2 (a test holds the two together)."""
    head = ("| Time | Moon: height, bearing, lux | Candles lit | Shortest left | Small-hours grade | Grey | Sky light | Sky itself | Fog | "
            "Wind | Sea (sound) | Crickets | Birds | Moths | Fishing lamps | Shadow lights, worst view |")
    lines = [head, "|" + "---|" * 16]
    for r in table():
        lines.append("| %s | %g°, %g°, %.2f | %d of %d | %.1f cm | %.2f | %.2f | x%.2f | x%.2f | %.4f | %.2f | %.2f | %.2f | %.2f | %.2f | %s | %d |" % (
            r["time"], r["moon"][0], r["moon"][1], r["moon"][2], r["candles_lit"], r["candles"], r["shortest_cm"], r["deep"], r["grey"],
            r["sky"], r["dome"], r["fog"], r["wind"], r["sea_sound"], r["crickets"], r["birds"], r["moths"], "out" if r["lampare"] else "gone", r["shadow_lights"]))
    return "\n".join(lines)


if __name__ == "__main__":
    print(markdown())
