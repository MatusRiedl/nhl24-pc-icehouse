"""zip_online.py <kit folder> <zip>: what online play needs besides the engine: the server's address (server.json), the game patches
(nhl24-online.xml) and, when there is one, the settings to start with (config.default.json). Nothing else in the folder is read."""
import os
import sys
import zipfile

KIT = {"nhl24-online.xml": True, "server.json": False, "config.default.json": False}       # whether it can't be left out
kit, out = sys.argv[1:3]
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for name, needed in KIT.items():
        path = os.path.join(kit, name)
        if needed or os.path.isfile(path):
            with open(path, "rb") as f:
                z.writestr(zipfile.ZipInfo(name), f.read(), zipfile.ZIP_DEFLATED)
        else:
            print("without", name)
