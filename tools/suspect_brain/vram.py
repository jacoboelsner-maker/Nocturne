"""The graphics card is shared: Windows and the desktop, the game, and (when no
key is saved) the suspects' model through Ollama. This says how it is shared out.

Measured on Jacob's PC on 2026-12-20 (RTX 5080, 16,303 MiB, 2560 x 1440):

    nothing running                     1,365 MiB
    the game, at the title              2,984 MiB
    gemma4:12b loaded, 8,192 tokens     9,074 MiB
    game and model together            13,420 MiB    about 2.9 GB spare

So the two fit on a 16 GB card. On a 12 GB card they do not: 1.4 + 3.0 + 8.9 is
over 13 GB before a room is drawn. A card that is full does not fail: Windows
moves the overflow into ordinary memory and every frame waits for it. The first
hand test stuttered with the editor and test runs holding 14.8 GB before the
game started; that this was the cause is the reading of the memory figures, not
of a frame time, which nobody has taken yet.

The rule: the model gets what is left after the desktop, the game and a margin.
Only the three figures above are measured. The game's figure in the rooms, the
small models' figures and the margin are start values, marked so below, to be
replaced by measurements (docs/release/PERF_MEASURE_ON_PC.md).

Standard library only, and no look at the PC: the numbers come in as arguments.
"""
from __future__ import annotations

import os

DESKTOP_GB = 1.4        # measured: Windows and the desktop with nothing else open (1,365 MiB)
GAME_GB = 4.0           # start value. Measured 2.9 GB at the title at 1440p; the rooms are not measured yet
MARGIN_GB = 0.8         # start value: room for a spike, so the card never quite fills
GAME_FIXED_GB = 1.5     # start value: what the game holds that is not streamed textures (buffers, Lumen, shadows)
POOL_FULL_MB = 3000     # taken as the engine's own texture pool at the Epic texture level: not checked in 5.9.
                        # At or above this nothing is sent. Below it, a lower texture level may already have a
                        # smaller pool than ours, which this would raise: to check on the PC (TASKS B-13)
POOL_LEAST_MB = 800     # never less: below this textures visibly blur


def _number(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


def game_gb() -> float:
    """What the game is given. NOCTURNE_GAME_VRAM_GB replaces the start value once it is measured."""
    return _number("NOCTURNE_GAME_VRAM_GB", GAME_GB)


def room_for_model(total_gb: float | None, used_gb: float | None = None, ours_gb: float = 0.0) -> float | None:
    """Gigabytes the suspects' model may take on this card, or None if the card's size is unknown.

    total_gb    the card's memory
    used_gb     in use now, if it can be told (NVIDIA cards): then other programs that are open
                count for what they really hold, where otherwise only the desktop's share is assumed
    ours_gb     of that, what Ollama already holds for us: it is ours to reuse, not somebody else's

    The helper cannot tell whether the game is already drawing: it starts before the game, and
    is asked again later. So the game's share is either still to come or already inside `used_gb`,
    never both: what is taken is the larger of "desktop plus game" and what is really in use.
    Other programs only move the choice once they hold more than the game's own share would."""
    if not total_gb:
        return None
    taken = DESKTOP_GB + game_gb()
    if used_gb is not None:
        taken = max(taken, used_gb - max(0.0, ours_gb))
    return round(total_gb - taken - MARGIN_GB, 2)


def texture_pool_mb(total_gb: float | None, model_gb: float | None) -> int | None:
    """The most megabytes of streamed textures the game should hold while this model is loaded
    beside it, or None for no limit of ours (a big card, an unknown card, or no model loaded)."""
    if not total_gb or not model_gb:
        return None
    pool = int((total_gb - DESKTOP_GB - model_gb - MARGIN_GB - GAME_FIXED_GB) * 1024)
    if pool >= POOL_FULL_MB:
        return None
    return max(POOL_LEAST_MB, pool // 100 * 100)


def game_cmds(total_gb: float | None, model_gb: float | None) -> list:
    """Console commands for the game while a model shares the card. Empty when there is room.
    They go after the quality commands, which set the texture pool themselves."""
    pool = texture_pool_mb(total_gb, model_gb)
    if pool is None:
        return []
    return [f"r.Streaming.PoolSize {pool}", "r.Streaming.LimitPoolSizeToVRAM 1"]
