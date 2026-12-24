"""NVIDIA's files for DLSS and frame generation as one zip for Puck Peak's server (icehouse/nvidia.py downloads it):
    python packaging\\zip_nvidia.py <DLSS SDK folder> <Streamline pack .zip> <out folder>
Only what NVIDIA lets an application pass on (the release DLLs), with its licences. The zip never goes into Git, on a release or into the exe."""
import hashlib
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from icehouse import nvidia  # noqa: E402

sdk, pack, folder = sys.argv[1:4]
files = {}
with zipfile.ZipFile(pack) as z:
    for info in z.infolist():
        if info.filename in nvidia.FRAMES or info.filename.startswith(nvidia.LICENCES) and not info.is_dir():
            files[info.filename] = z.read(info)
for name, path in ((nvidia.UPSCALER, os.path.join("lib", "Windows_x86_64", "rel", nvidia.UPSCALER)), ("licenses/DLSS/LICENSE.txt", "LICENSE.txt")):
    with open(os.path.join(sdk, path), "rb") as f:
        files[name] = f.read()
missing = [n for n in nvidia.FILES if n not in files]
if missing:
    sys.exit("missing: " + ", ".join(missing))
out = os.path.join(folder, nvidia.PACK)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name in sorted(files):                       # fixed dates: the same files always give the same checksum
        z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), files[name], zipfile.ZIP_DEFLATED, 9)
with open(out, "rb") as f:
    print(out, f"{os.path.getsize(out) / 1e6:.0f} MB", hashlib.file_digest(f, "sha256").hexdigest())
