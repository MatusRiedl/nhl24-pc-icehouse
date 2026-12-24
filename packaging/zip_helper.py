"""zip_helper.py <folder> <zip>: the helper as one zip, the same bytes for the same files, plus its SHA-256 and the exe's
version details for Windows."""
import hashlib
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from icehouse import __version__  # noqa: E402

folder, out = sys.argv[1:3]
os.makedirs(os.path.dirname(out), exist_ok=True)
names = sorted(os.path.relpath(os.path.join(d, n), folder) for d, _, files in os.walk(folder) for n in files if not n.endswith(".pdb"))
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for name in names:
        info = zipfile.ZipInfo(name.replace("\\", "/"))
        info.compress_type = zipfile.ZIP_DEFLATED
        with open(os.path.join(folder, name), "rb") as f:
            z.writestr(info, f.read())
with open(out, "rb") as f, open(out + ".sha256", "w", encoding="ascii") as s:
    s.write(hashlib.file_digest(f, "sha256").hexdigest())
v = tuple(int(p) for p in __version__.split(".")) + (0,)
text = {"CompanyName": "ICEHOUSE and Puck Peak", "FileDescription": "NHL 24 Icehouse", "FileVersion": __version__,
        "ProductName": "NHL 24 Icehouse", "ProductVersion": __version__, "OriginalFilename": "NHL 24 Icehouse.exe"}
with open(os.path.join(os.path.dirname(out), "version.txt"), "w", encoding="utf-8") as f:
    f.write(f"VSVersionInfo(ffi=FixedFileInfo(filevers={v}, prodvers={v}), kids=[StringFileInfo([StringTable('040904B0', ["
            + ", ".join(f"StringStruct({k!r}, {t!r})" for k, t in text.items())
            + "])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])\n")
print(f"{len(names)} files, {os.path.getsize(out) / 1e6:.0f} MB")
