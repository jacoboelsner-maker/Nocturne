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
import subprocess
import sys
from pathlib import Path

DOWNLOAD_PAGE = "https://ollama.com/download"       # Ollama's own page; the player installs it, not the game

_vram: list = []        # looked up once: [gigabytes or None]


def _on_path(names, env=os.environ) -> str | None:
    """A program by name from the folders in PATH, and only from there. Unlike `shutil.which`
    this never looks in the current folder and skips any PATH entry that is not a full path:
    a file planted beside the game must never be the one that gets started."""
    here = os.path.normcase(os.path.abspath(os.getcwd()))
    for folder in env.get("PATH", "").split(os.pathsep):
        folder = folder.strip().strip('"')
        if not folder or not os.path.isabs(folder) or os.path.normcase(os.path.abspath(folder)) == here:
            continue
        for name in names:
            p = Path(folder) / name
            if p.is_file():
                return str(p)
    return None


def find_ollama(env=os.environ) -> str | None:
    """Where Ollama is installed on this PC, or None. Its own install folders first."""
    for base, rest in ((env.get("LOCALAPPDATA"), ("Programs", "Ollama", "ollama.exe")),
                       (env.get("ProgramFiles"), ("Ollama", "ollama.exe"))):
        if base:
            p = Path(base).joinpath(*rest)
            if p.is_file():
                return str(p)
    return _on_path(("ollama.exe",) if sys.platform == "win32" else ("ollama",), env)


def start_ollama(exe: str | None = None, popen=subprocess.Popen) -> bool:
    """Start the installed Ollama in the background, with no window. True if it was started.
    It listens on this PC only, which is Ollama's own default, and is given none of the
    game's own settings or keys. It is not stopped when the game closes: other programs on
    the PC may be using it by then."""
    exe = exe or find_ollama()
    if not exe or not os.path.isabs(exe):
        return False
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    env = {k: v for k, v in os.environ.items() if not (k.upper().startswith("NOCTURNE_") or k.upper().endswith("_API_KEY"))}
    try:
        popen([exe, "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
              creationflags=flags, close_fds=True, env=env, cwd=os.path.dirname(exe))
        return True
    except (OSError, ValueError):
        return False


def _nvidia(run=subprocess.run, env=os.environ, field: str = "memory.total") -> float | None:
    """One memory figure of the largest NVIDIA card, in gigabytes: memory.total or memory.used."""
    if sys.platform == "win32":                     # the driver puts it in System32; nowhere else is trusted
        exe = os.path.join(env.get("SystemRoot", r"C:\Windows"), "System32", "nvidia-smi.exe")
        exe = exe if os.path.isfile(exe) else None
    else:
        exe = _on_path(("nvidia-smi",), env)
    if not exe or field not in ("memory.total", "memory.used"):
        return None
    try:
        out = run([exe, "--query-gpu=memory.total,memory.used", "--format=csv,noheader,nounits"], capture_output=True,
                  text=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        cards = []                                  # (total, the figure asked for) of each card, in MiB
        want = 0 if field == "memory.total" else 1
        for row in out.splitlines():
            cells = [c.strip() for c in row.replace(",", " ").split()]
            if len(cells) > want and all(cells[i].replace(".", "", 1).isdigit() for i in {0, want}):
                cards.append((float(cells[0]), float(cells[want])))
        return max(cards)[1] / 1024 if cards else None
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


def video_memory_used_gb() -> float | None:
    """Gigabytes of that card in use right now, by every program, or None if it cannot be told
    (today only NVIDIA cards say). Looked up afresh each time it is called: the caller keeps the
    answer for a while (providers/ollama.py, `_room`), so a screen that asks often costs one look."""
    return _nvidia(field="memory.used")


def screen_hz() -> int | None:
    """How many times a second this PC's main screen is redrawn (60, 144, 164...), or None if
    Windows will not say. Asked of Windows itself, so the game needs no graph for it. Two limits:
    it is the PRIMARY screen (a game on a second screen may be on another rate), and Windows gives
    a whole number (59 for a 59.94 Hz mode). So the caller never uses it while V-Sync is on."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DEVMODE(ctypes.Structure):            # the display half of Windows' DEVMODEW
            _fields_ = [("dmDeviceName", wintypes.WCHAR * 32), ("dmSpecVersion", wintypes.WORD),
                        ("dmDriverVersion", wintypes.WORD), ("dmSize", wintypes.WORD), ("dmDriverExtra", wintypes.WORD),
                        ("dmFields", wintypes.DWORD), ("dmPositionX", wintypes.LONG), ("dmPositionY", wintypes.LONG),
                        ("dmDisplayOrientation", wintypes.DWORD), ("dmDisplayFixedOutput", wintypes.DWORD),
                        ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short),
                        ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short), ("dmFormName", wintypes.WCHAR * 32),
                        ("dmLogPixels", wintypes.WORD), ("dmBitsPerPel", wintypes.DWORD), ("dmPelsWidth", wintypes.DWORD),
                        ("dmPelsHeight", wintypes.DWORD), ("dmDisplayFlags", wintypes.DWORD),
                        ("dmDisplayFrequency", wintypes.DWORD), ("dmICMMethod", wintypes.DWORD),
                        ("dmICMIntent", wintypes.DWORD), ("dmMediaType", wintypes.DWORD), ("dmDitherType", wintypes.DWORD),
                        ("dmReserved1", wintypes.DWORD), ("dmReserved2", wintypes.DWORD),
                        ("dmPanningWidth", wintypes.DWORD), ("dmPanningHeight", wintypes.DWORD)]

        mode = DEVMODE()
        mode.dmSize = ctypes.sizeof(DEVMODE)
        if not ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(mode)):      # -1: the mode in use now
            return None
        return usable_hz(mode.dmDisplayFrequency)
    except Exception:
        return None


def usable_hz(hz) -> int | None:
    """Windows answers 0 or 1 for "the screen's own default": that is not a rate."""
    try:
        hz = int(hz)
    except (TypeError, ValueError):
        return None
    return hz if 24 <= hz <= 1000 else None
