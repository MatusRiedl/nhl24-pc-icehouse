"""From the player's folder of PKGs to an installed NHL 24: find the base game and the newest update, unpack both.

nhl24pc does the reading and unpacking (--extract-pkg). Everything goes into .icehouse-installing\\ first and is renamed when it is
complete, so a cancelled or broken install never looks finished. The PKGs are only read."""
import os
import re
import shutil
import struct
import subprocess
import time

from . import TITLE_IDS, WANTED
from .download import Cancelled

WORK = ".icehouse-installing"
SPARE = 2 * 1024 ** 3               # free space that must stay
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PKG_LINE = re.compile(r"pkg: .*?title_id=(\S*) .*?kind=(\w+) app_ver=(\S*) version=(\S*) .*?size=(\d+)")


class Problem(Exception):
    """Something the player can fix; the text goes on the page as it is."""


def version(text):
    """"01.60" -> (1, 60)."""
    found = re.match(r"(\d+)\.(\d+)", str(text or ""))
    return (int(found[1]), int(found[2])) if found else (0, 0)


def shown(v):
    return f"{v[0]}.{v[1]:02d}"


def sfo_values(path):
    """The text values of a PS4 param.sfo; {} when it is missing or damaged."""
    try:
        with open(path, "rb") as f:
            b = f.read(1024 * 1024)
        magic, _, keys, data, count = struct.unpack_from("<4sIIII", b)
        if magic != b"\0PSF" or count > 1000:
            return {}
        out = {}
        for i in range(count):
            key, kind, size, _, at = struct.unpack_from("<HHIII", b, 20 + 16 * i)
            name = b[keys + key:b.index(b"\0", keys + key)].decode("ascii", "replace")
            if kind == 0x0204:
                out[name] = b[data + at:data + at + size].split(b"\0")[0].decode("utf-8", "replace")
        return out
    except (OSError, struct.error, ValueError):
        return {}


def installed(game):
    """What is in this game folder: {"id", "region", "base", "update", "version", "ready"}; None without a game."""
    if not game or not os.path.isfile(os.path.join(game, "eboot.bin")):
        return None
    base = sfo_values(os.path.join(game, "sce_sys", "param.sfo"))
    patch = sfo_values(os.path.join(game + "-UPDATE", "sce_sys", "param.sfo"))
    title = base.get("TITLE_ID") or patch.get("TITLE_ID")
    has = version(base.get("APP_VER"))
    up = version(patch.get("APP_VER")) if patch.get("TITLE_ID") == title else (0, 0)
    best = max(has, up)
    return {"id": title, "region": TITLE_IDS.get(title), "base": shown(has), "update": shown(up) if up > (0, 0) else None,
            "version": shown(best), "ready": best >= WANTED and title in TITLE_IDS}


def find_pkgs(folder):
    """Every .pkg in the folder and its subfolders."""
    out = []
    for at, _, files in os.walk(folder):
        out += [os.path.join(at, f) for f in files if f.lower().endswith(".pkg")]
    return sorted(out)


def _lines(process):
    for raw in process.stdout:
        yield raw.decode("utf-8", "replace").strip()


def read_pkg(exe, path, work):
    """What nhl24pc says about a PKG: {path, id, kind, version, size}, or None when it isn't a PS4 game or update."""
    try:
        r = subprocess.run([exe, "--extract-pkg", path, "--extract-to", os.path.join(work, "game"), "--pkg-info"],
                           cwd=os.path.dirname(exe), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=60, creationflags=NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Problem(f"The game engine could not read {os.path.basename(path)}: "
                      f"{'it took too long' if isinstance(e, subprocess.TimeoutExpired) else e.strerror or e}.")
    text = r.stdout.decode("utf-8", "replace")
    for line in text.splitlines():
        m = PKG_LINE.match(line.strip())
        if m:
            return {"path": path, "id": m[1], "kind": m[2], "version": max(version(m[3]), version(m[4]) if m[2] == "base"
                    else (0, 0)), "size": int(m[5])}
    if "error: " not in text:                    # not a word about the PKG: the engine itself did not run
        raise Problem(f"The game engine does not start on this PC (code {r.returncode & 0xFFFFFFFF:#x}).")
    return None


def choose(pkgs, have=None):
    """The base game and the newest update that belongs to it: {"base", "update"}, either may be None. have: the title ID
    of a base game that is installed already, so only an update is needed."""
    ours = [p for p in pkgs if p and p["id"] in TITLE_IDS]
    bases = [p for p in ours if p["kind"] == "base"]
    updates = [p for p in ours if p["kind"] == "patch"]

    def newest(title):
        return max((u for u in updates if u["id"] == title), key=lambda u: u["version"], default=None)
    if have:
        return {"base": None, "update": newest(have)}
    if not bases:
        if updates:
            raise Problem("This folder has an NHL 24 update but not the base game. Add the base game's PKG to it.")
        raise Problem("No NHL 24 PKG in this folder. It needs the base game and the 1.60 update.")
    base = max(bases, key=lambda b: (newest(b["id"]) or {"version": (0, 0)})["version"])    # US and EU: the one with an update
    if updates and not newest(base["id"]):
        raise Problem(f"The base game is {base['id']} ({TITLE_IDS[base['id']]}), but the update is for {updates[0]['id']} "
                      f"({TITLE_IDS[updates[0]['id']]}). They must be the same version of the game.")
    return {"base": base, "update": newest(base["id"])}


def need_space(folder, wanted):
    free = shutil.disk_usage(folder).free
    if free < wanted + SPARE:
        gb = 1024 ** 3
        raise Problem(f"Not enough space: this needs {(wanted + SPARE) / gb:.0f} GB, and {free / gb:.0f} GB is free.")


def _size(folder):
    return sum(os.path.getsize(os.path.join(at, f)) for at, _, files in os.walk(folder) for f in files)


def clean(beside):
    """Throw away what an install that did not finish left behind (our own folder only)."""
    shutil.rmtree(os.path.join(beside, WORK), ignore_errors=True)


def unpack(beside, exe, pkg, target, progress, cancel, on_process=lambda p: None):
    """Unpack one PKG and rename it to target. progress(bytes done, bytes in all)."""
    work = os.path.join(beside, WORK)
    clean(beside)
    os.makedirs(work, exist_ok=True)
    part = os.path.join(work, "game" + ("-UPDATE" if pkg["kind"] == "patch" else ""))
    process = subprocess.Popen([exe, "--extract-pkg", pkg["path"], "--extract-to", os.path.join(work, "game")],
                               cwd=os.path.dirname(exe), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    on_process(process)
    error, done, total = None, False, 0
    try:
        for line in _lines(process):
            if cancel.is_set():
                raise Cancelled()
            if line.startswith("files: "):
                total = int(line.split()[-1])
                need_space(beside, total)
            elif line.startswith("progress "):
                p = line.split(" ", 5)
                progress(int(p[3]), int(p[4]))
            elif line.startswith("error: "):
                error = line[7:]
            elif line == "done":
                done = True
        code = process.wait()
        if cancel.is_set():
            raise Cancelled()
        if error or code or not done:
            raise Problem(f"The PKG could not be unpacked: {error or 'the engine stopped'}. ({os.path.basename(pkg['path'])})")
        if total and _size(part) < total:
            raise Problem(f"Files are missing after unpacking {os.path.basename(pkg['path'])}. Try again.")
        if pkg["kind"] == "base" and not os.path.isfile(os.path.join(part, "eboot.bin")):
            raise Problem("The unpacked game has no eboot.bin. The PKG may be damaged.")
        _swap(part, target)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdout.close()
        clean(beside)


def _swap(part, target):
    """Rename the finished folder into place. An older one (a previous update) goes only after the new one is there. It
    waits in our own work folder, so nothing else of the player's is ever touched."""
    old = part + ".before"
    had = os.path.isdir(target)
    if had:
        os.replace(target, old)
    for n in range(40):                                        # an antivirus may still read the new files
        try:
            os.replace(part, target)
            break
        except PermissionError:
            if n == 39:
                if had:
                    os.replace(old, target)
                raise
            time.sleep(0.25)


def run(exe, folder, game, say, cancel, on_process=lambda p: None):
    """The whole install. say(text, done, total) moves the one progress bar. Returns installed(game): "ready" is False when
    the folder has no 1.60 update yet. What is installed already is not unpacked again."""
    say("Looking for NHL 24 in your folder", 0, 0)
    have = installed(game)
    if have and have["ready"]:
        return have
    beside = os.path.dirname(os.path.abspath(game))           # the same drive, so the last step is a rename
    os.makedirs(beside, exist_ok=True)
    work = os.path.join(beside, WORK)
    pkgs = []
    for path in find_pkgs(folder):
        if cancel.is_set():
            raise Cancelled()
        pkgs.append(read_pkg(exe, path, work))
    pick = choose(pkgs, have and have["id"])
    clean(beside)                                            # what a closed launcher left counts as free space
    if pick["base"] and os.path.isdir(game) and os.listdir(game):
        raise Problem(f"{game} is not empty and holds no complete game. Move your files out of it, then try again.")
    todo = [p for p in (pick["base"], pick["update"]) if p]
    if have and pick["update"] and pick["update"]["version"] <= version(have["version"]):
        todo = []
    need_space(beside, sum(p["size"] for p in todo))
    whole, before = sum(p["size"] for p in todo), 0
    for p in todo:
        text = "Installing the base game" if p["kind"] == "base" else f"Installing update {shown(p['version'])}"

        def step(done, total, text=text, before=before, size=p["size"]):
            say(text, before + (size * done // total if total else 0), whole)
        step(0, 1)
        unpack(beside, exe, p, game + ("-UPDATE" if p["kind"] == "patch" else ""), step, cancel, on_process)
        before += p["size"]
    result = installed(game)
    if not result:
        raise Problem("The game is not in place after the install. Try again.")
    return result
