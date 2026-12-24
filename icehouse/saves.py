"""Backups of the NHL 24 saves of one engine: a zip per backup. The newest KEEP stay, and every one that holds a custom
roster that we took out of the saves: it is the only copy."""
import glob
import os
import re
import shutil
import time
import zipfile

from . import TITLE_IDS

KEEP = 10
ASIDE = "with custom roster"


def folders(user):
    """The NHL 24 save folders in an engine's user folder (home\\<player>\\savedata\\<title ID>)."""
    return [p for t in TITLE_IDS for p in glob.glob(os.path.join(glob.escape(user), "home", "*", "savedata", t))
            if os.path.isdir(p)]


def custom_rosters(user):
    """Rosters that the player made in the game. While one is active NHL 24 shows it, not the game's own roster that the
    launcher edits, and offline the game can't go back to its own (seen in 1.60)."""
    return [p for d in folders(user) for p in glob.glob(os.path.join(glob.escape(d), "RosterCustom*")) if os.path.isdir(p)]


def set_rosters_aside(root, engine, user):
    """Take the custom rosters out of the saves. A backup made first holds them: Restore brings them back."""
    if not custom_rosters(user) or not backup(root, engine, user, ASIDE):
        raise ValueError("There is no custom roster in your saves.")
    for path in custom_rosters(user):
        shutil.rmtree(path)


def key(engine):
    return re.sub(r"[^A-Za-z0-9]+", "-", f"{engine['kind']}-{os.path.basename(os.path.dirname(engine['exe']))}").strip("-")


def _dir(root, engine):
    return os.path.join(root, "backups", key(engine))


def listing(root, engine):
    """The names of this engine's backups, newest first."""
    return sorted((os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(_dir(root, engine)), "*.zip"))),
                  reverse=True)


def _players(user):
    return sorted({p.split(os.sep)[-3] for p in map(os.path.normpath, folders(user))})


def copy(root, source, source_user, engine, user):
    """The NHL 24 saves of one engine into another. What that one has is backed up first. Each engine names its players by
    number: one player whose number is not there goes to the first one."""
    name = backup(root, source, source_user)
    if not name:
        raise ValueError("That engine has no NHL 24 saves.")
    mine, homes = _players(source_user), os.path.join(user, "home")
    theirs = [n for n in (os.listdir(homes) if os.path.isdir(homes) else []) if n.isdigit()]
    rename = {mine[0]: min(theirs, key=int)} if len(mine) == 1 and theirs and mine[0] not in theirs else {}
    os.makedirs(user, exist_ok=True)
    _put(root, engine, user, os.path.join(_dir(root, source), name), "before copy", rename)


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
    for old in [n for n in listing(root, engine) if ASIDE not in n][KEEP:]:
        os.remove(os.path.join(_dir(root, engine), old))
    return name


def restore(root, engine, user, name):
    """Put a backup back. The saves of now are backed up first; they are moved aside until the old ones are in place."""
    if name not in listing(root, engine):
        raise ValueError("That backup is not there any more.")
    _put(root, engine, user, os.path.join(_dir(root, engine), name), "before restore", {})


def _put(root, engine, user, path, tag, rename):
    new = os.path.join(user, ".icehouse-restore")
    shutil.rmtree(new, ignore_errors=True)
    try:
        with zipfile.ZipFile(path) as z:                       # our own zip; extractall keeps members inside new
            if z.testzip():
                raise ValueError("That backup is damaged.")
            z.extractall(new)
        backup(root, engine, user, tag)
        for d in folders(new):
            parts = os.path.relpath(d, new).split(os.sep)      # home, player, savedata, title ID
            target = os.path.join(user, parts[0], rename.get(parts[1], parts[1]), *parts[2:])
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
