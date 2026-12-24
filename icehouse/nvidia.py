"""DLSS and frame generation: whether this PC and this engine can do them, and NVIDIA's files. They are
downloaded from Puck Peak's server the first time the player turns one on, as one zip with NVIDIA's licences, or are the player's
own. They are never on our release or in our exe, and go beside the engine's exe."""
import contextlib
import functools
import os
import re
import shutil
import struct
import zipfile

from . import download

PACK = "NHL24-NVIDIA-files-1.zip"
URL = "https://ot.puckpeak.com/app/packs/" + PACK
SIZE = 35_862_057
SHA256 = "19615b3ea4648a9fcf6460322fb4046a1198841b548176202aed40c56dfd41cc"
UPSCALER = "nvngx_dlss.dll"
FRAMES = ("sl.interposer.dll", "sl.common.dll", "sl.dlss_g.dll", "sl.reflex.dll", "sl.pcl.dll", "nvngx_dlssg.dll")
FILES = (UPSCALER, *FRAMES)
LICENCES = "licenses/"
MOST = 128 * 1024 * 1024             # no file of the pack is larger
MARK = b"frame_gen_frames"           # the setting's name, which only an engine with these features has in it
SCHEDULER = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"


@functools.lru_cache(16)
def _marked(exe, size, changed):
    with open(exe, "rb") as f:
        tail = b""
        while chunk := f.read(4 * 1024 * 1024):
            if MARK in tail + chunk:
                return True
            tail = chunk[-len(MARK):]
    return False


def engine_can(exe):
    try:
        about = os.stat(exe)
        return _marked(exe, about.st_size, about.st_mtime_ns)
    except OSError:
        return False


def series(gpu):
    """20, 30, 40, 50 for a GeForce RTX card, 1 for another RTX card, else 0."""
    if not (found := re.search(r"\bRTX\b(?:\s+(\d{4})\b)?", gpu or "", re.I)):
        return 0
    return int(found[1]) // 1000 * 10 if found[1] and "geforce" in gpu.lower() else 1


def scheduling():
    """Whether Windows' hardware-accelerated GPU scheduling is on: frame generation needs it. None: Windows doesn't say."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, SCHEDULER) as key:
            return winreg.QueryValueEx(key, "HwSchMode")[0] == 2
    except (OSError, ImportError):
        return None


def frames(card):
    """How many frames the card can add to each one of the game."""
    return 3 if card >= 50 else 1 if card >= 40 else 0


def here(folder):
    return all(os.path.isfile(os.path.join(folder, name)) for name in FILES)


def about(engine, gpu):
    """For the Graphics tab; None when this engine has neither."""
    if engine["own"] or not engine["installed"] or not engine_can(engine["exe"]):
        return None
    card = series(gpu)
    return {"dlss": card > 0, "frames": frames(card), "scheduling": scheduling() if card else None,
            "here": here(os.path.dirname(engine["exe"])), "mb": round(SIZE / 1e6)}


def get(root, folder, progress=None, cancel=None):
    """Put NVIDIA's files into the engine's folder. A copy of the pack beside the launcher is used when it is the right one."""
    path = os.path.join(root, PACK)
    if not (os.path.isfile(path) and download.sha256(path) == SHA256):
        info = {"name": PACK, "url": os.environ.get("ICEHOUSE_NVIDIA_URL") or URL, "size": SIZE, "sha256": SHA256}
        path = download.fetch(os.path.join(root, "engines", ".downloads"), info, progress, cancel)
    unpack(path, folder)
    if os.path.dirname(path) != root:
        os.remove(path)


def unpack(path, folder):
    with zipfile.ZipFile(path) as z:
        inside = {i.filename: i for i in z.infolist()}
        if any(name not in inside for name in FILES):
            raise ValueError("The download with NVIDIA's files is not complete.")
        for name, info in inside.items():
            parts = name.split("/")
            if info.is_dir() or not (name in FILES or name.startswith(LICENCES)) or ".." in parts or "" in parts \
                    or ":" in name or "\\" in name or info.file_size > MOST:
                continue
            target = os.path.join(folder, *parts)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(info) as src, open(target + ".new", "wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            os.replace(target + ".new", target)


def _is_dll(head):
    """A 64-bit Windows DLL, by its first bytes. It is read, never loaded."""
    try:
        at = struct.unpack_from("<I", head, 0x3C)[0] if head[:2] == b"MZ" else 0
        return bool(at) and head[at:at + 4] == b"PE\0\0" and struct.unpack_from("<H", head, at + 4)[0] == 0x8664
    except struct.error:
        return False


def take(path, folder):
    """The player's own files: a zip with them anywhere inside, or one of the DLLs with the others beside it. All or nothing."""
    try:
        with zipfile.ZipFile(path) if path.lower().endswith(".zip") else contextlib.nullcontext() as z:
            if z:
                found = {i.filename.replace("\\", "/").split("/")[-1].lower(): i for i in z.infolist() if i.file_size <= MOST}
            else:
                near = os.path.dirname(path)
                found = {n.lower(): os.path.join(near, n) for n in os.listdir(near)}
            lacks = [n for n in FILES if n not in found]
            if lacks:
                raise ValueError(f"Not all files are there. Missing: {', '.join(lacks)}.")
            if not z and os.path.samefile(near, folder):
                return
            try:
                for name in FILES:
                    with z.open(found[name]) if z else open(found[name], "rb") as src, open(os.path.join(folder, name + ".new"), "wb") as dst:
                        head = src.read(4096)
                        if not _is_dll(head):
                            raise ValueError(f"{name} is not a 64-bit Windows DLL.")
                        dst.write(head)
                        shutil.copyfileobj(src, dst, 1024 * 1024)
                for name in FILES:
                    os.replace(os.path.join(folder, name + ".new"), os.path.join(folder, name))
            finally:
                for name in FILES:
                    if os.path.exists(os.path.join(folder, name + ".new")):
                        os.remove(os.path.join(folder, name + ".new"))
    except zipfile.BadZipFile as e:
        raise ValueError("This zip is damaged.") from e
