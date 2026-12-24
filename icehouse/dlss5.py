"""DLSS 5's model, nvngx_dlssnr.dll: downloaded from Puck Peak's server when the player turns DLSS 5 on, or the player's own
file. It is never in our zip. Both stay in the launcher's dlss5 folder, so an engine update doesn't touch them."""
import mmap
import os
import shutil
import struct

from . import download

NAME = "nvngx_dlssnr.dll"
URL = "https://ot.puckpeak.com/app/packs/nvngx_dlssnr.dll"
SHA256 = "cdfa6c1ec784867182164c7836f324f087b5c9f374d0c9fe46f54999feabf3ed"
SIZE = 276_162_560
BRIDGE = "nvngx.dll_dlssnr.dll"      # part of our engine: without it beside the exe the engine can't start the model
MARK = "DLSSNR"                      # only NVIDIA's DLSS 5 file has it; the others have the same calls
CALLS = (b"NVSDK_NGX_VULKAN_Init_Ext", b"NVSDK_NGX_VULKAN_CreateFeature", b"NVSDK_NGX_VULKAN_EvaluateFeature",
         b"NVSDK_NGX_VULKAN_ReleaseFeature")
NOT_IT = "This is not a DLSS 5 file. Choose nvngx_dlssnr.dll."


def ours(root):
    return os.path.join(root, "dlss5", NAME)


def own(root):
    return os.path.join(root, "dlss5", "own", NAME)


def _size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def about(root, engine, want_own):
    """For the Graphics tab. source: whose file is used, None while there is none."""
    mine = _size(own(root)) > 0
    source = "own" if mine and want_own else "ours" if _size(ours(root)) == SIZE else "own" if mine else None
    return {"can": os.path.isfile(os.path.join(os.path.dirname(engine["exe"]), BRIDGE)), "source": source, "own": mine,
            "mb": SIZE >> 20}


def file(root, want_own):
    """The model Play uses, or None."""
    source = about(root, {"exe": ""}, want_own)["source"]
    return {"own": own(root), "ours": ours(root), None: None}[source]


def get(root, progress=None, cancel=None):
    info = {"name": NAME, "url": os.environ.get("ICEHOUSE_DLSS5_URL") or URL, "size": SIZE, "sha256": SHA256}
    path = download.fetch(os.path.join(root, "engines", ".downloads"), info, progress, cancel)
    os.makedirs(os.path.dirname(ours(root)), exist_ok=True)
    os.replace(path, ours(root))


def check(path):
    """ValueError unless it is a 64-bit DLL with DLSS 5 and the Vulkan calls the engine makes. It is read, never loaded."""
    try:
        with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            at = struct.unpack_from("<I", m, 0x3C)[0] if m[:2] == b"MZ" else 0
            if not at or m[at:at + 4] != b"PE\0\0" or struct.unpack_from("<H", m, at + 4)[0] != 0x8664:
                raise ValueError(NOT_IT)
            if m.find(MARK.encode()) < 0 and m.find(MARK.encode("utf-16-le")) < 0:
                raise ValueError(NOT_IT)
            if any(m.find(name + b"\0") < 0 for name in CALLS):
                raise ValueError("This DLSS 5 file has no Vulkan support, so it can't run here.")
    except (struct.error, IndexError) as e:
        raise ValueError(NOT_IT) from e


def take(root, path):
    """Copy the player's file, whole or not at all."""
    check(path)
    target = own(root)
    if os.path.exists(target) and os.path.samefile(path, target):
        return
    os.makedirs(os.path.dirname(target), exist_ok=True)
    try:
        shutil.copyfile(path, target + ".new")
        os.replace(target + ".new", target)
    finally:
        if os.path.exists(target + ".new"):
            os.remove(target + ".new")
