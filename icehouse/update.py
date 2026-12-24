"""A newer NHL 24 Icehouse.exe takes the place of this one. Only on the player's click, only for the packed launcher.

Windows lets a running exe be renamed, not deleted: the old one becomes NHL 24 Icehouse.old.exe, the new one takes its name and
starts, and deletes the old one. When the new one can't start, the old one goes back."""
import os
import shutil
import subprocess
import sys
import time

OLD, NEW = "NHL 24 Icehouse.old.exe", "NHL 24 Icehouse.new.exe"
AGAIN = "ICEHOUSE_AGAIN"             # set for a launcher that this one started: it waits until this one is closed
DETACHED = 0x00000008 | 0x00000200   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP


def number(version):
    parts = str(version or "").lstrip("v").split(".")
    return tuple(int(p) for p in parts) if all(p.isdigit() for p in parts) else ()


def packed():
    return bool(getattr(sys, "frozen", False))


def me():
    return os.path.abspath(sys.executable)


def beside(path, folder):
    """Move a checked download beside the running exe; returns its new path."""
    with open(path, "rb") as f:
        if f.read(2) != b"MZ":
            raise ValueError("The download is not a Windows program.")
    new = os.path.join(folder, NEW)
    shutil.move(path, new)
    return new


def _move(a, b, seconds=8):
    """Antivirus holds a new file for a moment: try again for a while."""
    end = time.monotonic() + seconds
    while True:
        try:
            return os.replace(a, b)
        except OSError:
            if time.monotonic() > end:
                raise
            time.sleep(0.3)


def start_again(command, folder, **more):
    env = {**os.environ, AGAIN: "1", "PYINSTALLER_RESET_ENVIRONMENT": "1", **more}
    env.pop("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", None)
    return subprocess.Popen(command, cwd=folder, env=env, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, creationflags=DETACHED if os.name == "nt" else 0)


def swap(current, new, start=start_again):
    folder = os.path.dirname(current)
    old = os.path.join(folder, OLD)
    if os.path.exists(old):
        os.remove(old)
    _move(current, old)
    try:
        _move(new, current)
        start([current], folder)
    except OSError:
        if os.path.exists(current):
            os.remove(current)
        _move(old, current)
        raise


def tidy(folder, seconds=20):
    """Delete what an update left. The old launcher may need a moment to close."""
    end = time.monotonic() + seconds
    for name in (OLD, NEW):
        path = os.path.join(folder, name)
        while os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                if time.monotonic() > end:
                    return
                time.sleep(0.5)
