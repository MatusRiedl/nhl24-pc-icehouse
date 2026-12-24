"""dist\\ICEHOUSE-v<version>.zip: what a player downloads. The launcher's own update looks for this name."""
import hashlib
import os
import sys
import zipfile

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dist = sys.argv[1] if len(sys.argv) > 1 else "dist"
sys.path.insert(0, root)
from icehouse import __version__  # noqa: E402

out = os.path.join(root, dist, f"ICEHOUSE-v{__version__}.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for path, name in ((dist + "/ICEHOUSE.exe", "ICEHOUSE.exe"), ("QUICKSTART.md", "QUICKSTART.txt"),
                       ("THIRD-PARTY.txt", "THIRD-PARTY.txt")):
        z.write(os.path.join(root, path), f"ICEHOUSE-v{__version__}/{name}")
with open(out, "rb") as f:
    print(out, f"{os.path.getsize(out) / 1e6:.0f} MB", hashlib.file_digest(f, "sha256").hexdigest())
