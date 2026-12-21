"""The clock of the night: 23:10, when Enzo locks the study, to 06:10, when the launch comes in.

The game is Blueprints only (D8), so the rules are here, where they are tested without the editor
(docs/DECISIONS.md, D39; guide: docs/CLOCK.md).

**What moves the time.** Only what the detective does. Standing still, reading the notebook, waiting
for a suspect's AI to answer, a paused game: none of them cost a minute. A slow typist and a slow
model lose nothing, and a night left on the title screen is the night that was left.

    a question that was answered            2 minutes
    a confrontation (something was shown)   3 minutes
    a first close look at a thing           2 minutes      looking again is free
    a connection that holds                 1 minute       a wrong one costs nothing, as before
    walking into another room               1 minute

That is about 150 questions, with the looking and walking a night takes, or some three hours of
play for someone who talks a great deal. The scripted full play-through, which wastes nothing, uses an hour and a half of it.

**06:00, the last call.** Nothing the detective does can carry the clock past 06:00 (minute 410).
From then on no new question is taken: the night's last ten minutes are the accusation, in front of
everyone (the story's DAWN_LAST_CALL scene, built by the story-extras work). A first look and a
connection are refused from then on as well, so the last call cannot be walked away from. The launch is at
06:10 whatever happened (CASE.md section 1).

**What the hour changes.** The parlor clock chimes the quarters and strikes the hours (STYLE.md
section 7: it is the player's timekeeper; no clock is ever shown on screen). The detective's hour
captions (scenes.json, NIGHT_HOURS) are written once each. The crickets thin after two, and over
the last half hour they give way to the first birds while the sky greys (AUDIO_MAP.md, "Dawn").
The study is locked from the first minute and opens by what Lucia admits, never by the hour.

**The game's side** is one request, sent every two seconds while the player walks, and once on
leaving an interview or the examine view (server.py, POST /bp/clock):

    POST /bp/clock?game=<id>&x=&y=&walking=<0|1>
      -> clock   <minutes since 23:10> <HH:MM> <phase> <room> <crickets 0..1> <birds 0..1> <sky scale>
         then, each at most once:
         chime   <1..4>                 the quarter chime, so many phrases (4 = on the hour)
         strike  <1..12>                the hour, after the four phrases
         caption <beat id> <words> <seconds>
      phase   night | lastcall | over
      room    parlor | study | terrace | lemon_walk | garden_steps   (worked out from x and y)

`lastcall` is a state, not a message: it is answered for as long as it is past 06:00 and nobody has
been finally accused, so a night left at that moment and continued still ends the same way.
With walking=0 only the clock line and the chimes are answered; a caption waits until the player
can read it. If a suspect is answering, the clock line alone is answered and nothing is counted.
"""
from __future__ import annotations

START = 23 * 60 + 10                    # 23:10, as minutes of the day
NIGHT = 420                             # minutes from 23:10 to the launch at 06:10
LAST_CALL = 410                         # 06:00: the last thing the detective's own doings can reach
COST = {"question": 2, "confront": 3, "look": 2, "connect": 1, "room": 1}
CAPTION_SECONDS = 8

# The rooms a player can stand in, as floor plans in the level's own centimetres (+x east, +y south):
# tools/unreal/build_parlor_blockout.py, build_study.py, build_grounds.py. Checked in order.
ROOMS = (
    ("parlor", -630, -430, 630, 415),
    ("study", 630, -430, 1430, 415),
    ("terrace", -660, 415, 1430, 930),
    ("lemon_walk", 1430, 380, 3320, 930),
    ("garden_steps", -1100, 500, -660, 860),
)
ROOM_NAMES = tuple(r[0] for r in ROOMS)
# A step into a doorway is not yet a change of room: the player must be this far inside the next one.
THRESHOLD = 60.0

# What the hour does to the air. (minute, value) points, straight lines between them.
CRICKETS = ((0, 1.0), (170, 1.0), (230, 0.3), (390, 0.3), (NIGHT, 0.0))     # thin from 02:00 to 03:00; gone by the launch
BIRDS = ((0, 0.0), (390, 0.0), (NIGHT, 1.0))                                # the last half hour (AUDIO_MAP.md)
SKY = ((0, 1.0), (365, 1.0), (NIGHT, 3.0))                                  # from 05:15, "a grey line where the sea ends"


def clamp(minutes) -> float:
    try:
        m = float(minutes)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return max(0.0, min(float(NIGHT), m)) if m == m else 0.0


def hhmm(minutes) -> str:
    """The time of night as the notebook stamps it: 0 -> "23:10", 50 -> "00:00"."""
    t = (START + int(clamp(minutes))) % (24 * 60)
    return f"{t // 60:02d}:{t % 60:02d}"


def minutes_at(clock_time: str) -> int:
    """"02:00" -> 170. Times before 23:10 are the next morning's."""
    h, m = (int(x) for x in clock_time.split(":"))
    return (h * 60 + m - START) % (24 * 60)


def _curve(points, minutes: float) -> float:
    for (m0, v0), (m1, v1) in zip(points, points[1:]):
        if minutes <= m1:
            return v0 if m1 == m0 else v0 + (v1 - v0) * (max(minutes, m0) - m0) / (m1 - m0)
    return points[-1][1]


def air(minutes) -> tuple[float, float, float]:
    """(crickets, birds, sky): two volumes, 0 to 1, and how many times its night value the sky light is."""
    m = clamp(minutes)
    return round(_curve(CRICKETS, m), 2), round(_curve(BIRDS, m), 2), round(_curve(SKY, m), 2)


# ----------------------------------------------------------------------------- spending time
def spend(state, what: str) -> float:
    """The detective did something: the night is that much shorter. Returns the minutes it cost.
    Nothing is spent once the case is closed, and nothing carries the clock past the last call."""
    if state.case_closed:
        return 0.0
    before = clamp(state.clock)
    state.clock = max(before, min(float(LAST_CALL), before + COST[what]))
    return state.clock - before


def last_call(state) -> bool:
    """It is six o'clock and nobody has been finally accused: no more questions, only the accusation."""
    return not state.case_closed and clamp(state.clock) >= LAST_CALL


def phase(state) -> str:
    return "over" if state.case_closed else "lastcall" if last_call(state) else "night"


# ----------------------------------------------------------------------------- rooms
def _inside(room, x: float, y: float, margin: float) -> bool:
    _, x0, y0, x1, y1 = room
    return x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin


def room_at(x: float, y: float, current: str = "") -> str:
    """The room the player is in. They stay in `current` until they are well inside another one, so
    standing in a doorway, or leaning on a wall between two rooms, is never a string of comings and goings."""
    for room in ROOMS:
        if room[0] != current and _inside(room, x, y, THRESHOLD):
            return room[0]
    if current in ROOM_NAMES:
        return current
    return next((room[0] for room in ROOMS if _inside(room, x, y, 0.0)), "")


def walk(state, x, y) -> bool:
    """The game says where the player stands. True if that was a step into another room (a minute)."""
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError, OverflowError):
        return False
    if not (abs(x) < 1e6 and abs(y) < 1e6):          # also turns away NaN
        return False
    room = room_at(x, y, state.room)
    if not room or room == state.room:
        return False
    moved = bool(state.room)                # the first place of a night is where it begins, not a walk
    state.room = room
    return moved and spend(state, "room") > 0


# ----------------------------------------------------------------------------- what is due
def _chimes(heard: float, now: float) -> list[tuple]:
    """The clock's last quarter between `heard` and `now`. One only: a long conversation that crossed
    three quarters is followed by the latest, not by a queue of them."""
    last = (START + int(now)) // 15 * 15
    if last <= START + heard:
        return []
    quarter = last % 60 // 15
    if quarter:
        return [("chime", quarter)]
    return [("chime", 4), ("strike", (last // 60 - 1) % 12 + 1)]


_CAPTIONS: list | None = None


def hour_captions() -> list[dict] | None:
    """The detective's captions for the hours, from the story file: [{id, at (minutes), text}]. Read once.
    None if the file could not be read this time (it is tried again at the next asking)."""
    global _CAPTIONS
    if _CAPTIONS is not None:
        return _CAPTIONS
    try:
        from tools import story
        scenes = story.load("scenes")["scenes"]
        beats = next(s for s in scenes if s["id"] == "NIGHT_HOURS")["beats"]
        _CAPTIONS = sorted(({"id": b["id"], "at": minutes_at(b["at"]), "text": b["text"]} for b in beats),
                           key=lambda b: b["at"])
        return _CAPTIONS
    except (ImportError, OSError, ValueError, KeyError, StopIteration, TypeError):
        return None                         # the story file is missing or damaged: no caption now, the night goes on


def reading(state) -> tuple:
    """The clock line's fields. Once the case is closed it is the hour of the launch, 06:10, whenever the
    accusation was made: the endings are played at dawn, with the crickets gone and the birds up (D56)."""
    now = NIGHT if state.case_closed else state.clock
    crickets, birds, sky = air(now)
    return ("clock", f"{clamp(now):.0f}", hhmm(now), phase(state), state.room, crickets, birds, sky)


def due(state, walking: bool = True) -> list[tuple]:
    """What the game should play now, each thing once: it is marked as handed over here, so ask only
    when it can be played. Chimes are due at any time; a caption only while the player walks, and never
    two at once (the later one stands for both)."""
    now, out = clamp(state.clock), []
    out += _chimes(clamp(state.heard), now)
    state.heard = now
    if walking and not state.case_closed:
        captions = hour_captions()
        if captions is not None:            # a caption that could not be read is still owed, not lost
            passed = [c for c in captions if clamp(state.told) < c["at"] <= now]
            if passed:
                out.append(("caption", passed[-1]["id"], passed[-1]["text"], CAPTION_SECONDS))
            state.told = now
    return out


def caught_up(state) -> None:
    """A night read back from disk: the hours already passed were heard and read on the night itself."""
    state.heard = state.told = clamp(state.clock)
