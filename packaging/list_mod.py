"""Make the list that tells every launcher about a new mod package (icehouse/feed.py): mods/latest.json.
    python packaging/list_mod.py <package.cimspkg>

Put the package on the server first, under the name that this prints. Launchers offer it as soon as the list is on `main`."""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from icehouse import feed, mods  # noqa: E402

PIECE = 32 * 1024 * 1024


def listing(path, piece=PIECE):
    facts, size, pieces = mods.facts(path), os.path.getsize(path), []
    with open(path, "rb") as f:
        while data := f.read(piece):
            pieces.append(hashlib.sha256(data).hexdigest())
    return {"format": feed.FORMAT, **{k: facts[k] for k in ("name", "version", "files", "need", "notes")},
            "file": feed.file_name(facts).replace(" ", "-"), "size": size, "piece": piece, "pieces": pieces}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data, target = listing(sys.argv[1]), os.path.join(ROOT, "mods", "latest.json")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    print("On the server:", data["file"], "\nThe list:", target)
