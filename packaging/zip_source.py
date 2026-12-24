"""engine-build\\nhl24pc-v<version>-source.tar.xz: the exact source of our engine build, its libraries' source included.
It goes on the same release as the build, as the GPL asks.
    python packaging/zip_source.py <version> [folder in engine-build] [our revision, such as .1]
A folder with changes of ours holds them as commits on top of the version, and CHANGES-ICEHOUSE.md says what they are."""
import hashlib
import os
import subprocess
import sys
import tarfile

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
work, version = os.path.join(root, "engine-build"), sys.argv[1]
src, top = os.path.join(work, sys.argv[2] if len(sys.argv) > 2 else "src"), f"nhl24pc-v{version}{''.join(sys.argv[3:4])}-source"


def git(*args):
    return subprocess.run(["git", "-C", src, *args], capture_output=True, check=True).stdout.decode("utf-8")


if git("describe", "--tags", "--abbrev=0").strip() != f"v{version}" or git("status", "--porcelain").strip():
    sys.exit(f"{src} is not v{version}, or has changes that are not committed")
if git("rev-list", "--count", f"v{version}..HEAD").strip() != "0" and not os.path.isfile(os.path.join(src, "CHANGES-ICEHOUSE.md")):
    sys.exit("Say what was changed in CHANGES-ICEHOUSE.md first.")


def plain(info):                                   # nothing about this PC
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    return info


out = os.path.join(work, top + ".tar.xz")
count = 0
with tarfile.open(out, "w:xz", preset=1) as t:
    for name in sorted(git("ls-files", "-z", "--recurse-submodules").split("\0")):
        path = "\\\\?\\" + os.path.join(src, name.replace("/", "\\"))          # some are longer than 260 characters
        if name and os.path.lexists(path):
            t.add(path, f"{top}/{name}", recursive=False, filter=plain)
            count += 1
    t.add(os.path.join(root, "packaging", "build_engine.ps1"), f"{top}/build_engine.ps1", filter=plain)
with open(out, "rb") as f:
    print(out, count, "files", f"{os.path.getsize(out) / 1e6:.0f} MB", hashlib.file_digest(f, "sha256").hexdigest())
