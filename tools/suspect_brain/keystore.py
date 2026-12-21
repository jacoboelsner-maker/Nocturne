"""Where the player's AI key is kept on their PC.

On Windows the key goes into Windows Credential Manager, the same vault that
browsers and Git use. Windows encrypts it for the signed-in Windows user, so
another user of the PC, or a copy of the game's folder, cannot read it. It is
never written to a settings file, a save game or a log. The player can see and
remove it themselves under Control Panel > Credential Manager > Windows
Credentials, as "Nocturne AI key (claude)" and so on.

What this does not protect against: other programs running as the same Windows
user can ask Windows for it, as with any saved password. The Settings screen
says so in one line and suggests a key made just for the game, with a spending
limit set on the service's site.

Run on Windows 11 on 2026-12-20: the self-test saved, read back and removed a test
key. To repeat it:   python -m tools.suspect_brain.keystore --selftest

Anywhere else (development on Mac or Linux) keys go in a file only the user
can read, `~/.config/nocturne/keys.json`. The shipped game is Windows only.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
from pathlib import Path

TARGET = "Nocturne AI key ({service})"
MAX_KEY_CHARS = 500


class MemoryStore:
    """For tests, and for a key the player chose not to save."""
    def __init__(self):
        self._keys = {}

    def get(self, service: str) -> str | None:
        return self._keys.get(service)

    def set(self, service: str, key: str) -> None:
        self._keys[service] = key

    def delete(self, service: str) -> None:
        self._keys.pop(service, None)


class FileStore(MemoryStore):
    """Development only. Plain text in a file with owner-only permissions."""
    def __init__(self, path: Path | None = None):
        self.path = path or Path.home() / ".config" / "nocturne" / "keys.json"
        try:
            self._keys = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self._keys = {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self._keys, f)

    def set(self, service, key):
        super().set(service, key)
        self._save()

    def delete(self, service):
        super().delete(service)
        self._save()


# ---------------------------------------------------------------- Windows
CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2      # stays on this PC; does not roam to other PCs on a domain
ERROR_NOT_FOUND = 1168


class _FILETIME(ctypes.Structure):
    _fields_ = [("low", ctypes.c_uint32), ("high", ctypes.c_uint32)]


class _CREDENTIALW(ctypes.Structure):
    _fields_ = [("Flags", ctypes.c_uint32), ("Type", ctypes.c_uint32),
                ("TargetName", ctypes.c_wchar_p), ("Comment", ctypes.c_wchar_p),
                ("LastWritten", _FILETIME),
                ("CredentialBlobSize", ctypes.c_uint32), ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
                ("Persist", ctypes.c_uint32),
                ("AttributeCount", ctypes.c_uint32), ("Attributes", ctypes.c_void_p),
                ("TargetAlias", ctypes.c_wchar_p), ("UserName", ctypes.c_wchar_p)]


class WindowsCredentialStore:
    def __init__(self, advapi32=None, last_error=None):
        self.api = advapi32 or ctypes.WinDLL("advapi32", use_last_error=True)      # Windows only
        self.last_error = last_error or ctypes.get_last_error
        P = ctypes.POINTER(_CREDENTIALW)
        if advapi32 is None:
            self.api.CredWriteW.argtypes = [P, ctypes.c_uint32]
            self.api.CredReadW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(P)]
            self.api.CredDeleteW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32]
            self.api.CredFree.argtypes = [ctypes.c_void_p]
            for f in (self.api.CredWriteW, self.api.CredReadW, self.api.CredDeleteW):
                f.restype = ctypes.c_int

    def set(self, service: str, key: str) -> None:
        blob = key.encode("utf-8")
        buf = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
        cred = _CREDENTIALW(Type=CRED_TYPE_GENERIC, TargetName=TARGET.format(service=service),
                            Comment="Saved by Nocturne. Used only to talk to the AI service you chose.",
                            CredentialBlobSize=len(blob), CredentialBlob=buf,
                            Persist=CRED_PERSIST_LOCAL_MACHINE, UserName="Nocturne")
        if not self.api.CredWriteW(ctypes.byref(cred), 0):
            raise OSError(f"Windows could not save the key (error {self.last_error()})")

    def get(self, service: str) -> str | None:
        p = ctypes.POINTER(_CREDENTIALW)()
        if not self.api.CredReadW(TARGET.format(service=service), CRED_TYPE_GENERIC, 0, ctypes.byref(p)):
            if self.last_error() == ERROR_NOT_FOUND:
                return None
            raise OSError(f"Windows could not read the key (error {self.last_error()})")
        try:
            c = p.contents
            try:
                return bytes(c.CredentialBlob[:c.CredentialBlobSize]).decode("utf-8")
            except UnicodeDecodeError:
                return None                 # not something Nocturne wrote: as good as no key
        finally:
            self.api.CredFree(p)

    def delete(self, service: str) -> None:
        if not self.api.CredDeleteW(TARGET.format(service=service), CRED_TYPE_GENERIC, 0):
            if self.last_error() != ERROR_NOT_FOUND:
                raise OSError(f"Windows could not remove the key (error {self.last_error()})")


def default_store():
    return WindowsCredentialStore() if sys.platform == "win32" else FileStore()


SETTINGS_DIR_ENV = "NOCTURNE_SETTINGS_DIR"


def settings_dir() -> Path:
    """Non-secret settings (which service, which model) live here. NOCTURNE_SETTINGS_DIR names another
    folder: the automated tests' helper (`server --test`) points it at a temporary one, so a test run
    can never change the player's own settings, hints, achievements or save."""
    elsewhere = os.environ.get(SETTINGS_DIR_ENV, "").strip()
    if elsewhere:
        return Path(elsewhere)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "Nocturne"
    return Path.home() / ".config" / "nocturne"


def clean_key(text: str) -> str:
    """What a player pastes, tidied: no spaces, line breaks or quotes around it.
    Raises ValueError with a sentence the Settings screen can show."""
    key = (text or "").strip().strip("\"'").strip()
    if not key:
        raise ValueError("Paste your key first.")
    if len(key) > MAX_KEY_CHARS or any(c.isspace() or ord(c) < 33 or ord(c) > 126 for c in key):
        raise ValueError("That does not look like a key. Copy it again from the service's site, all in one piece.")
    return key


def hint(key: str | None) -> str:
    """Safe to show on screen: the last four characters only."""
    return f"····{key[-4:]}" if key and len(key) >= 12 else ("saved" if key else "")


def _selftest() -> int:
    store, name, secret = default_store(), "selftest", "nocturne-selftest-0123456789"
    print(f"Store: {type(store).__name__}")
    store.set(name, secret)
    ok = store.get(name) == secret
    store.delete(name)
    ok = ok and store.get(name) is None
    store.delete(name)                  # removing a missing key must not fail
    print("PASS: saved, read back and removed a test key." if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_selftest() if "--selftest" in sys.argv else print(__doc__) or 0)
