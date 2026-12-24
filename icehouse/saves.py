"""Backups of the NHL 24 saves of one engine: a zip per backup, the newest KEEP stay."""
import glob
import os
import re
import shutil
import time
import zipfile

from . import TITLE_IDS

KEEP = 10


def folders(user):
    """The NHL 24 save folders in an engine's user folder (home\\<player>\\savedata\\<title ID>)."""
    return [p for t in TITLE_IDS for p in glob.glob(os.path.join(glob.escape(user), "home", "*", "savedata", t))
            if os.path.isdir(p)]


def key(engine):
    return re.sub(r"[^A-Za-z0-9]+", "-", f"{engine['kind']}-{os.path.basename(os.path.dirname(engine['exe']))}").strip("-")


def _dir(root, engine):
    return os.path.join(root, "backups", key(engine))


def listing(root, engine):
    """The names of this engine's backups, newest first."""
    return sorted((os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(_dir(root, engine)), "*.zip"))),
                  reverse=True)


def backup(root, engine, user, tag=""):
    """Zip the saves; returns the zip's name, or None when there are none yet."""
    files = [os.path.join(at, f) for d in folders(user) for at, _, names in os.walk(d) for f in names]
    if not files:
        return None
    os.makedirs(_dir(root, engine), exist_ok=True)
    name = time.strftime("%Y-%m-%d %H.%M.%S") + (f" {tag}" if tag else "") + ".zip"
    path = os.path.join(_dir(root, engine), name)
    with zipfile.ZipFile(path + ".tmp", "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for f in files:
            z.write(f, os.path.relpath(f, user))
    os.replace(path + ".tmp", path)
    for old in listing(root, engine)[KEEP:]:
        os.remove(os.path.join(_dir(root, engine), old))
    return name


def restore(root, engine, user, name):
    """Put a backup back. The saves of now are backed up first; they are moved aside until the old ones are in place."""
    if name not in listing(root, engine):
        raise ValueError("That backup is not there any more.")
    path = os.path.join(_dir(root, engine), name)
    new = os.path.join(user, ".icehouse-restore")
    shutil.rmtree(new, ignore_errors=True)
    try:
        with zipfile.ZipFile(path) as z:                       # our own zip; extractall keeps members inside new
            if z.testzip():
                raise ValueError("That backup is damaged.")
            z.extractall(new)
        backup(root, engine, user, "before restore")
        for d in folders(new):
            target = os.path.join(user, os.path.relpath(d, new))
            aside = d + ".now"                               # in our own folder, never beside the player's
            os.makedirs(os.path.dirname(target), exist_ok=True)
            had = os.path.isdir(target)
            if had:
                os.replace(target, aside)
            try:
                os.replace(d, target)
            except OSError:
                if had:
                    os.replace(aside, target)
                raise
    finally:
        shutil.rmtree(new, ignore_errors=True)
