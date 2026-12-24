"""zip_online.py <engine folder> <licence> <kit folder> <zip>: the online engine's program files and its
kit (server, game patches, first settings), from a fixed list. Its user folder (profiles,
saves, settings) is never read."""
import hashlib
import os
import sys
import zipfile

FILES = ("nhl24_new.exe", "msvcp140.dll", "msvcp140_atomic_wait.dll", "vcruntime140.dll", "vcruntime140_1.dll")
KIT = ("server.json", "nhl24-online.xml", "config.default.json")
folder, licence, kit, out = sys.argv[1:5]
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for name, path in [(n, os.path.join(folder, n)) for n in FILES] + [("LICENSE", licence), *((n, os.path.join(kit, n)) for n in KIT)]:
        with open(path, "rb") as f:
            data = f.read()
        z.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_DEFLATED)
        if name == FILES[0]:
            z.writestr(zipfile.ZipInfo(name + ".sha256"), hashlib.sha256(data).hexdigest())
print(f"{len(FILES) + 1 + len(KIT)} files, {os.path.getsize(out) / 1e6:.0f} MB")
