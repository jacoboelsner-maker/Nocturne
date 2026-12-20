"""The graphics card is shared: Windows and the desktop, the game, and (when no
key is saved) the suspects' model through Ollama. This says how it is shared out.

Measured on Jacob's PC on 2026-12-20 (RTX 5080, 16,303 MiB, 2560 x 1440):

    nothing running                     1,365 MiB
    the game, at the title              2,984 MiB
    gemma4:12b loaded, 8,192 tokens     9,074 MiB
    game and model together            13,420 MiB    about 2.9 GB spare

So the two fit on a 16 GB card. On a 12 GB card they do not: 1.4 + 3.0 + 8.9 is
over 13 GB before a room is drawn. A card that is full does not fail: Windows
moves the overflow into ordinary memory and every frame waits for it, which is
the stutter of the first hand test (then with the editor open as well).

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
POOL_FULL_MB = 3000     # the engine's own texture pool at the Epic texture level; above this nothing is capped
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

    The game's share is always taken off, whether or not the game is running yet: the helper
    starts before the game does. If the game is already up, it is counted twice and a smaller
    model is chosen, which is the safe side to be wrong on."""
    if not total_gb:
        return None
    others = DESKTOP_GB
    if used_gb is not None:
        others = max(DESKTOP_GB, used_gb - max(0.0, ours_gb))
    return round(total_gb - others - game_gb() - MARGIN_GB, 2)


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
