"""Nothing private or not ours gets into git: game files, other people's programs, paths of one PC."""
import os
import re
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = re.compile(r"\.(pkg|exe|dll|zip|log|bin|sfo)$|savedata|(^|/)eboot|^IceHouseLauncher|^game", re.I)
TEXT = re.compile(rb"[A-Z]:[\\/]+Users[\\/]+\w|[A-Z]:[\\/]+PS\d|[\w.]+@(gmail|outlook|seznam)\.", re.I)


def test_tracked_files_are_clean():
    r = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True)
    if r.returncode:
        pytest.skip("not a git folder")
    bad = []
    for name in filter(None, r.stdout.decode().split("\0")):
        path = os.path.join(ROOT, name)
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as f:
            data = f.read()
        if NAMES.search(name) or len(data) > 3_000_000 or (TEXT.search(data) and not name.endswith("test_repo.py")):
            bad.append(name)
    assert not bad
