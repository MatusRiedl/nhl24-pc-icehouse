"""NHL 24 from the player's own zip, 7z or rar: the PKGs, or the unpacked game and update folders (after Faceoff's unpack.py).

7-Zip does the work when the player has it: ICEHOUSE does not contain it. Without it a plain zip is unpacked here. Everything
goes into .icehouse-unpacking\\ beside the game folder first; the archives are only read."""
import os
import re
import shutil
import subprocess
import threading
import time
import zipfile
import zlib

from . import TITLE_IDS
from .download import Cancelled
from .install import NO_WINDOW, Problem, _swap, find_pkgs, installed, need_space, sfo_values
from . import install

WORK = ".icehouse-unpacking"
BELOW_NORMAL = 0x00004000
WHOLE_GAME = 15 * 1024 ** 3          # an "update" folder this large has the base game merged into it
MAGIC = ((b"PK\x03\x04", "zip"), (b"PK\x07\x08", "zip"), (b"7z\xbc\xaf\x27\x1c", "7z"), (b"Rar!\x1a\x07", "rar"))
NAMES = re.compile(r"(?i)\.(zip|7z|rar)(\.\d{3})?$")
LATER = re.compile(r"(?i)(\.part0*(?!1\.)\d+\.rar|\.(?!001$)\d{3}|\.[rz]\d\d)$")          # a split archive's parts after the first
PART = re.compile(r"(?i)^(.+)(\.part)(\d+)(\.rar)$|^(.+)(\.)(\d{3})()$")
NEEDS_7ZIP = "This archive needs 7-Zip, which is not on this PC. Install it from 7-zip.org, then try again. A plain zip works without it."
PASSWORD = "{} has a password. Make one without a password, or unpack it yourself and choose that folder."
DAMAGED = "{} is damaged or incomplete. Get it again, then try again."


def find(folder):
    """The archives in the folder and its subfolders; of a split one only the first part."""
    return sorted(os.path.join(at, f) for at, _, files in os.walk(folder) for f in files if NAMES.search(f) and not LATER.search(f))


def engine():
    """The player's 7z.exe, or None."""
    places = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\7-Zip") as k:
            places.append(str(winreg.QueryValueEx(k, "Path")[0]))
    except (ImportError, OSError):
        pass
    places += [os.path.join(os.environ[v], "7-Zip") for v in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)") if os.environ.get(v)]
    return next((p for p in (os.path.join(at, "7z.exe") for at in places) if os.path.isfile(p)), None)


def _kind(path):
    with open(path, "rb") as f:
        head = f.read(8)
    return next((k for sig, k in MAGIC if head.startswith(sig)), None)


def _missing_part(path):
    name, folder = os.path.basename(path), os.path.dirname(path)
    m = PART.match(name)
    if not m:
        return
    base, sep, digits, end = (m[1], m[2], m[3], m[4]) if m[1] else (m[5], m[6], m[7], m[8])
    like = re.compile(re.escape(base + sep) + r"(\d+)" + re.escape(end) + "$", re.I)
    have = {int(x[1]) for x in map(like.match, os.listdir(folder)) if x}
    for n in range(1, max(have) + 1):
        if n not in have:
            raise Problem(f"Part {n} of {name} is missing. Put all its parts in one folder, then try again.")


def _password():
    return "-p" + os.urandom(12).hex()             # no archive has it, and 7-Zip never stops to ask for one


def _refusal(name, code, text):
    low = text.lower()
    if code == 255 or "password" in low or "encrypted" in low:
        return PASSWORD.format(name)
    if "not enough space" in low or "no space left" in low or "disk full" in low:
        return "The drive ran out of space while unpacking. Free some space and try again."
    if any(x in low for x in ("crc failed", "data error", "unexpected end", "headers error", "can not open", "cannot open")):
        return DAMAGED.format(name)
    last = ([line.strip() for line in text.splitlines() if line.strip()] or ["no message"])[-1]
    return f"7-Zip could not unpack {name}: {last[:200]}"


def _entries(path, exe):
    """[{name, size, folder, locked, link}] of everything in the archive."""
    name = os.path.basename(path)
    if exe:
        r = subprocess.run([exe, "l", "-slt", "-sccUTF-8", _password(), "--", path], stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=900, creationflags=NO_WINDOW)
        text = r.stdout.decode("utf-8", "replace")
        if r.returncode:
            raise Problem(_refusal(name, r.returncode, text + r.stderr.decode("utf-8", "replace")))
        out = []
        for block in text.replace("\r\n", "\n").partition("\n----------\n")[2].split("\n\n"):
            e = dict(line.split(" = ", 1) for line in block.split("\n") if " = " in line)
            if e.get("Path"):
                attrs = e.get("Attributes", "")
                out.append({"name": e["Path"], "size": int(e.get("Size") or 0), "locked": e.get("Encrypted") == "+",
                            "folder": e.get("Folder") == "+" or attrs.startswith("D"),
                            "link": bool(e.get("Symbolic Link") or e.get("Hard Link") or re.search(r"(^|\s)l[rwx-]{9}", attrs))})
        return out
    try:
        with zipfile.ZipFile(path) as z:
            return [{"name": i.filename.rstrip("/"), "size": i.file_size, "folder": i.is_dir(), "locked": bool(i.flag_bits & 1),
                     "link": (i.external_attr >> 16) & 0o170000 == 0o120000} for i in z.infolist()]
    except (zipfile.BadZipFile, ValueError, NotImplementedError):
        raise Problem(DAMAGED.format(name))


def inspect(path, exe):
    """The size of what is in the archive. Raises Problem when it can't be used."""
    name = os.path.basename(path)
    if not os.path.isfile(path):
        raise Problem(f"{name} is not there any more.")
    _missing_part(path)
    kind = _kind(path)
    if not kind and not exe:
        raise Problem(f"{name} is not a zip, 7z or rar.")
    if not exe and (kind != "zip" or PART.match(name)):
        raise Problem(NEEDS_7ZIP)
    files = _entries(path, exe)
    for e in files:
        parts = e["name"].replace("\\", "/").split("/")
        if ":" in e["name"] or not parts[0] or ".." in parts or e["link"]:
            raise Problem(f"{name} has an unsafe entry ({e['name'][:80]}) and was not unpacked.")
        if e["locked"]:
            raise Problem(PASSWORD.format(name))
    files = [e for e in files if not e["folder"]]
    last = {e["name"].replace("\\", "/").rsplit("/", 1)[-1].lower() for e in files}
    if "eboot.bin" not in last and not any(n.endswith(".pkg") for n in last):
        inner = next((n for n in last if NAMES.search(n)), None)
        raise Problem(f"{name} holds another archive ({inner}). Unpack it once, then choose that." if inner
                      else f"There is no NHL 24 in {name}: no PKG and no eboot.bin.")
    return sum(e["size"] for e in files)


def _written(folder):
    total = 0
    for at, _, files in os.walk(folder):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(at, f))
            except OSError:
                pass
    return total


def _unzip(path, target, progress, cancel):
    done = 0
    try:
        with zipfile.ZipFile(path) as z:
            for item in z.infolist():
                to = os.path.join(target, *item.filename.replace("\\", "/").rstrip("/").split("/"))
                os.makedirs(to if item.is_dir() else os.path.dirname(to), exist_ok=True)
                if item.is_dir():
                    continue
                with z.open(item) as src, open(to, "wb") as out:
                    while block := src.read(4 << 20):
                        if cancel.is_set():
                            raise Cancelled()
                        out.write(block)
                        done += len(block)
                        progress(done)
    except (zipfile.BadZipFile, zlib.error, EOFError):
        raise Problem(DAMAGED.format(os.path.basename(path)))
    except (RuntimeError, NotImplementedError):
        raise Problem(NEEDS_7ZIP)


def unpack(path, target, size, exe, progress, cancel, on_process=lambda p: None):
    os.makedirs(target)
    if exe:
        process = subprocess.Popen([exe, "x", "-y", "-bso0", "-bsp0", "-sccUTF-8", _password(), "-o" + target, "--", path], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NO_WINDOW | BELOW_NORMAL)
        on_process(process)
        said = []
        reader = threading.Thread(target=lambda: said.append(process.stderr.read()), daemon=True)
        reader.start()
        while process.poll() is None:
            if cancel.is_set():
                process.kill()
            progress(_written(target))
            cancel.wait(.5) if not cancel.is_set() else time.sleep(.05)
        reader.join(5)
        process.stderr.close()
        if cancel.is_set():
            raise Cancelled()
        if process.returncode:
            raise Problem(_refusal(os.path.basename(path), process.returncode, (said or [b""])[0].decode("utf-8", "replace")))
    else:
        _unzip(path, target, progress, cancel)
    if _written(target) < size:
        raise Problem(f"Files are missing after unpacking {os.path.basename(path)}. Try again.")


def folders(root):
    """{"game": folder, "update": folder} of the NHL 24 folders below root, either may be missing."""
    games, updates = [], []
    for at, below, files in os.walk(root):
        sfo = sfo_values(os.path.join(at, "sce_sys", "param.sfo"))
        if sfo.get("TITLE_ID") in TITLE_IDS:
            below.clear()
            whole = "eboot.bin" in map(str.lower, files)
            merged = sfo.get("CATEGORY", "").startswith("gp") and whole and _written(at) >= WHOLE_GAME
            (updates if sfo.get("CATEGORY", "").startswith("gp") and not merged else games if whole else []).append(at)
    return {k: v[0] for k, v in (("game", games), ("update", updates)) if v}


def run(exe, archives, game, say, cancel, on_process=lambda p: None):
    """Unpack the archives and put NHL 24 in place; returns installed(game) as install.run does. exe: nhl24pc, for PKGs."""
    beside = os.path.dirname(os.path.abspath(game))
    work = os.path.join(beside, WORK)
    os.makedirs(beside, exist_ok=True)
    shutil.rmtree(work, ignore_errors=True)
    seven = engine()
    say("Looking into your archive", 0, 0)
    sizes = [inspect(a, seven) for a in archives]
    total, before = sum(sizes), 0
    need_space(beside, total)
    try:
        for n, (path, size) in enumerate(zip(archives, sizes)):
            text = f"Unpacking {os.path.basename(path)}"
            unpack(path, os.path.join(work, str(n)), size, seven, lambda done, b=before, t=text: say(t, b + done, total), cancel, on_process)
            before += size
        have, found = installed(game), folders(work)
        if found:
            _place(found, have, game)
        if find_pkgs(work):
            return install.run(exe, work, game, say, cancel, on_process)
        if not found:
            raise Problem("There is no NHL 24 (CUSA37933 or CUSA37934) in that archive.")
        return installed(game)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _place(found, have, game):
    if "game" in found and not have:
        if os.path.isdir(game) and os.listdir(game):
            raise Problem(f"{game} is not empty and holds no complete game. Move your files out of it, then try again.")
        if os.path.isdir(game):
            os.rmdir(game)
        _swap(found["game"], game)
    have = installed(game)
    if not have and "update" in found:
        raise Problem("The archive has an NHL 24 update but not the base game.")
    if "update" in found:
        title = sfo_values(os.path.join(found["update"], "sce_sys", "param.sfo"))["TITLE_ID"]
        if title != have["id"]:
            raise Problem(f"The base game is {have['id']} ({TITLE_IDS[have['id']]}), but the update is for {title} ({TITLE_IDS[title]}).")
        _swap(found["update"], game + "-UPDATE")
