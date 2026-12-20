"""Getting the free AI onto a player's PC (D36): what this PC has, and the two
things the game may do about it by itself.

The game never installs anything. Ollama is a program the player installs from
its maker's own page, which the game can open for them. What the game does do,
and only for the free AI:

- start Ollama if it is installed and not running (when the helper starts);
- download the suspects' model through Ollama, when the player presses the
  button for it (providers/ollama.py, `pull`), choosing the model by how much
  graphics memory the PC has.

Standard library only. Everything here is a look at the PC; nothing is changed
except by `start_ollama`.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

DOWNLOAD_PAGE = "https://ollama.com/download"       # Ollama's own page; the player installs it, not the game

_vram: list = []        # looked up once: [gigabytes or None]


def find_ollama(env=os.environ) -> str | None:
    """Where Ollama is installed on this PC, or None."""
    found = shutil.which("ollama")
    if found:
        return found
    for base, rest in ((env.get("LOCALAPPDATA"), ("Programs", "Ollama", "ollama.exe")),
                       (env.get("ProgramFiles"), ("Ollama", "ollama.exe"))):
        if base:
            p = Path(base).joinpath(*rest)
            if p.is_file():
                return str(p)
    return None


def start_ollama(exe: str | None = None, popen=subprocess.Popen) -> bool:
    """Start the installed Ollama in the background, with no window. True if it was started.
    It listens on this PC only, which is Ollama's own default."""
    exe = exe or find_ollama()
    if not exe:
        return False
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    try:
        popen([exe, "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
              creationflags=flags, close_fds=True)
        return True
    except (OSError, ValueError):
        return False


def _nvidia(run=subprocess.run) -> float | None:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = run([exe, "--query-gpu=memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True,
                  timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        sizes = [float(x) for x in out.split() if x.replace(".", "", 1).isdigit()]
        return max(sizes) / 1024 if sizes else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _registry() -> float | None:
    """Windows keeps each graphics card's memory in the registry, for every maker."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        root = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        best = 0
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, root) as cards:
            for i in range(winreg.QueryInfoKey(cards)[0]):
                try:
                    with winreg.OpenKey(cards, winreg.EnumKey(cards, i)) as card:
                        size, _ = winreg.QueryValueEx(card, "HardwareInformation.qwMemorySize")
                        best = max(best, int(size))
                except (OSError, ValueError, TypeError):
                    continue
        return best / 2 ** 30 if best else None
    except (ImportError, OSError):
        return None


def video_memory_gb(refresh: bool = False) -> float | None:
    """Gigabytes of memory on this PC's largest graphics card, or None if it cannot be told."""
    if refresh or not _vram:
        _vram[:] = [_nvidia() or _registry()]
    return _vram[0]
