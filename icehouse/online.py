"""Online play: our own engine (engines\\icehouse-online\\nhl24_new.exe, the 0.9.3a online build) with its own user folder.
The launcher writes the three small files it needs; no password, token or key is ever written."""
import functools
import json
import os
import re
import shutil
import sys
import zipfile

from . import config, download, engines

FOLDER = "icehouse-online"
EXE = "nhl24_new.exe"
KIT = ("server.json", "nhl24-online.xml", "config.default.json")     # the server, the game patches, the settings to start with
PACKED = "icehouse-online.zip"      # in our own exe (packaging/zip_online.py): program files only, never a user folder
SERVER = {"server": "", "blaze_port": 10041, "web_port": 10080, "p2p_port": 3658}      # the address is never in the source, see _kit
NAME = re.compile(r"^[A-Za-z0-9_]{3,16}$")
ADDRESS = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def exe(root):
    return os.path.join(root, "engines", FOLDER, EXE)


def engine(root):
    """The online engine as engines.py lists it; None when its exe is not there. It is added to the list (not chosen)."""
    path = exe(root)
    if not os.path.isfile(path):
        return None
    known = [e for e in config.load(root).get("engines") or [] if isinstance(e, dict)]
    if not any(os.path.normcase(e.get("exe") or "") == os.path.normcase(path) for e in known):
        config.update(root, engines=known + [{"kind": "icehouse", "exe": path}])
    return next(e for e in engines.listing(root) if os.path.normcase(e["exe"]) == os.path.normcase(path))


def _read(*path):
    try:
        data = config.read_json(os.path.join(*path))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _user(root):
    return os.path.join(os.path.dirname(exe(root)), "user")


@functools.lru_cache(maxsize=8)
def _from_pack(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode("utf-8-sig")


def _kit(root, name):
    """One of KIT: online\\<name> beside the launcher wins, else the one in our exe. None of them is in the source."""
    try:
        with open(os.path.join(root, "online", name), encoding="utf-8-sig") as f:
            return f.read()
    except FileNotFoundError:
        path = packed()
        return _from_pack(path, name) if path else None


def _server(root):
    try:
        data = json.loads(_kit(root, "server.json") or "{}")
    except (OSError, ValueError):
        data = {}
    return {**SERVER, **(data if isinstance(data, dict) else {})}


def packed():
    path = os.path.join(getattr(sys, "_MEIPASS", ""), PACKED)
    return path if getattr(sys, "_MEIPASS", None) and os.path.isfile(path) else None


def install(root, path=None):
    """The online engine from inside our exe. It is put in when it is missing, and replaced only when the one there came from an
    earlier launcher: an engine that the player put there stays. Nothing in its user folder is touched."""
    path = path or packed()
    if not path:
        return
    folder, mine = os.path.dirname(exe(root)), config.load(root).get("online_engine")
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if EXE not in names or any(re.search(r"[\\/:]|^\.\.?$", n) for n in names):
            raise ValueError("The online engine in this launcher is damaged.")
        new = z.read(EXE + ".sha256").decode("ascii").strip()
        if os.path.isfile(exe(root)) and (mine is None or mine == new or download.sha256(exe(root)) != mine):
            return
        part = folder + ".new"
        shutil.rmtree(part, ignore_errors=True)
        try:
            z.extractall(part)
            if download.sha256(os.path.join(part, EXE)) != new:
                raise ValueError("The online engine in this launcher is damaged.")
            os.makedirs(folder, exist_ok=True)
            for name in sorted(names, key=lambda n: n == EXE):             # the exe last: until then the old one counts
                if name not in KIT and not name.endswith(".sha256"):
                    os.replace(os.path.join(part, name), os.path.join(folder, name))
        finally:
            shutil.rmtree(part, ignore_errors=True)
    config.update(root, online_engine=new)


def status(root):
    """The name also comes from a set-up made earlier with Play Online.bat, so nobody is asked twice."""
    name = config.load(root).get("online_name") or _read(_user(root), "icehouse_online.json").get("username")
    return {"installed": os.path.isfile(exe(root)) or bool(packed()), "name": name if isinstance(name, str) and NAME.match(name) else "",
            "server": str(_server(root)["server"])}


def set_name(root, name):
    name = (name or "").strip()
    if not NAME.match(name):
        raise ValueError("Use 3 to 16 letters, digits or _. Every player needs a different name.")
    config.update(root, online_name=name)


def prepare(root):
    """Write icehouse_online.json, user\\patches\\nhl24.xml and the three settings the online engine needs."""
    install(root)
    st = status(root)
    if not st["installed"]:
        raise ValueError("The online engine is not installed (engines\\icehouse-online\\nhl24_new.exe).")
    if not NAME.match(st["name"]):
        raise ValueError("Choose your online player name first.")
    if not ADDRESS.match(st["server"]):
        raise ValueError("There is no usable server address (online\\server.json beside the launcher).")
    patch, first = _kit(root, "nhl24-online.xml"), _kit(root, "config.default.json")
    if not patch:
        raise ValueError("The online engine's patch file is missing (online\\nhl24-online.xml beside the launcher).")
    user, server = _user(root), _server(root)
    os.makedirs(os.path.join(user, "patches"), exist_ok=True)
    mine = os.path.join(user, "icehouse_online.json")
    config.write_json(mine, {"blaze_secure": 0, "blaze_hostname": "", "connect_on_demand": False, "account_id": 0, "session_token": "",
                             **_read(mine), "enabled": True, "server": st["server"], "blaze_port": int(server["blaze_port"]),
                             "web_port": int(server["web_port"]), "username": st["name"]})
    config.write_text(os.path.join(user, "patches", "nhl24.xml"), patch)
    settings = os.path.join(user, "config.json")
    if not os.path.isfile(settings):
        config.write_text(settings, first or "{}\n")
        for name, value in config.FIRST:
            config.write_engine(settings, name, value)
    data = config.read_json(settings)
    for section, key, value in (("General", "extra_dmem_in_mbytes", 3500), ("Network", "connected_to_network", True),
                                ("Network", "shad_net_enabled", True), ("Network", "p2p_port", int(server["p2p_port"]))):
        data.setdefault(section, {})[key] = value
    config.write_json(settings, data)
    return engine(root)
