"""nhl24pc's newest release on GitHub, and downloads that are always checked (SHA-256) and can go on after a break."""
import errno
import hashlib
import json
import os
import re
import urllib.error
import urllib.request

from . import __version__

RELEASES = "https://api.github.com/repos/HajDEO/nhl24pc/releases/latest"
ASSET = re.compile(r"NHL24-PC-v[\d.]+\.zip")
MAX_BYTES = 1024 ** 3
TIMEOUT = 20
BLOCKED = ("Your antivirus blocked {}, so nothing was installed. The name of what it found is in its history "
           "(Windows Security, Protection history).")


class Cancelled(Exception):
    pass


def _open(url, start=0, accept="application/octet-stream"):
    headers = {"User-Agent": f"ICEHOUSE-launcher/{__version__}", "Accept": accept}       # nothing about the player
    if start:
        headers["Range"] = f"bytes={start}-"
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT)


def release(data):
    """GitHub's answer -> {version, name, url, size, sha256}. ValueError when it has no Windows zip with a checksum."""
    for a in data.get("assets") or []:
        digest = a.get("digest") or ""
        if ASSET.fullmatch(a.get("name") or "") and re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
            return {"version": str(data.get("tag_name") or "").lstrip("v"), "name": a["name"],
                    "url": a["browser_download_url"], "size": int(a.get("size") or 0), "sha256": digest[7:].lower()}
    raise ValueError("The newest nhl24pc release has no Windows zip with a checksum.")


def latest():
    with _open(os.environ.get("ICEHOUSE_RELEASES") or RELEASES, accept="application/vnd.github+json") as r:
        return release(json.loads(r.read(2 * 1024 * 1024).decode("utf-8")))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def blocked(e):
    """Whether antivirus stopped this. Windows says 225 or 226; Python's own open() only passes on "Invalid argument"."""
    return isinstance(e, OSError) and (getattr(e, "winerror", None) in (225, 226) or e.errno == errno.EINVAL)


def fetch(folder, info, progress=None, cancel=None):
    """Download info["url"] into folder; returns the path. A broken connection leaves <name>.<sha>.part to go on from; a
    wrong checksum leaves nothing."""
    os.makedirs(folder, exist_ok=True)
    final = os.path.join(folder, os.path.basename(info["name"]))
    if os.path.isfile(final):
        if sha256(final) == info["sha256"]:
            return final
        os.remove(final)
    part = f"{final}.{info['sha256'][:12]}.part"
    start = os.path.getsize(part) if os.path.isfile(part) else 0
    try:
        r = _open(info["url"], start)
    except urllib.error.HTTPError as e:
        if not start or e.code != 416:
            raise
        start, r = 0, _open(info["url"])
    with r:
        if start and r.status != 206:                          # the server sent the whole file
            start = 0
        done = start
        total = info["size"] or start + int(r.headers.get("Content-Length") or 0)
        with open(part, "ab" if start else "wb") as f:
            while chunk := r.read(256 * 1024):
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                done += len(chunk)
                if done > MAX_BYTES:
                    raise ValueError("The download is larger than it should be.")
                f.write(chunk)
                if progress:
                    progress(done, total)
    if total and done < total:
        raise ConnectionError("The connection dropped. Try again, it goes on from here.")
    try:
        good = sha256(part) == info["sha256"]
        if good:
            os.replace(part, final)
    except OSError as e:
        if blocked(e) or not os.path.exists(part):
            raise ValueError(BLOCKED.format(os.path.basename(final))) from e
        raise
    if not good:
        os.remove(part)
        raise ValueError("The download was damaged. Try again.")
    return final
