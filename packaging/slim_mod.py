"""Make a mod package (.cimspkg) much smaller, without changing one byte of what it puts in the game (format 2, icehouse/mods.py).
    python packaging/slim_mod.py <package.cimspkg> <folder that holds the unmodified `game`> <new.cimspkg> [--work <folder>] [--jobs 4]
        [--without <path in the package>]...

1. What a patch writes although the game has it there already is left out.
2. What is anywhere else in the game's own files, or earlier in the package, is copied from there by the player's launcher.
3. The rest is packed with LZMA.

--without leaves out a file that the package adds, such as a program that we may not give out. Every other file stays the same.

Needs numpy (only here, not in the launcher), and free space in the work folder for the unpacked package. The game is only read."""
import argparse
import concurrent.futures
import hashlib
import json
import lzma
import os
import shutil
import struct
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from icehouse import mods  # noqa: E402

GRAIN, GAP = 4096, 64 * 1024                # patches are compared in blocks of this size; ranges closer than GAP become one
WINDOW, RATE_BITS = 64, 10                  # one place in 2^RATE_BITS is remembered, by the hash of the WINDOW bytes there
LEAST = 256                                 # shorter copies are not worth their line in the list
STEP = 4 * 1024 * 1024
MOST = 1 << 30
BLOCK, DICTIONARY = 1 << 30, 256 * 1024 * 1024
U = np.uint64


def powers(base, n):
    out = np.full(n, base, U)                              # whole numbers all the way, which run over at 2^64
    out[0] = 1
    return np.cumprod(out, dtype=U)


TABLE = np.random.default_rng(24).integers(0, 2 ** 64, 256, dtype=U)
BASE = 0x9E3779B97F4A7C15
POWERS = powers(BASE, STEP + WINDOW)
BACK = powers(pow(BASE, -1, 2 ** 64), STEP)


def say(*a):
    print(*a, flush=True)


# ---- where the same bytes are ---------------------------------------------------------------------------------------
def places(path, start, size):
    """(hashes, positions) of the remembered places in this part of a file. The same bytes are remembered wherever they are."""
    data = np.fromfile(path, np.uint8, size + WINDOW - 1, offset=start)
    n = min(size, len(data) - WINDOW + 1)
    if n <= 0:
        return np.empty(0, U), np.empty(0, np.int64)
    s = np.concatenate([np.zeros(1, U), np.cumsum(TABLE[data] * POWERS[:len(data)], dtype=U)])
    h = (s[WINDOW:WINDOW + n] - s[:n]) * BACK[:n]
    h ^= h >> U(29)
    h *= U(0xBF58476D1CE4E5B9)
    good = h >> U(64 - RATE_BITS) == 0
    good[1:] &= h[1:] != h[:-1]                            # long runs of one byte
    at = np.flatnonzero(good)
    return h[at], at.astype(np.int64) + start


def index(pool, files):
    """The places of all these files, one after another: (hashes, positions), positions counted over all of them."""
    jobs, base = [], 0
    for path, size in files:
        jobs += [(base, pool.submit(places, path, at, min(STEP, size - at))) for at in range(0, size, STEP)]
        base += size
    found = [(job.result(), base) for base, job in jobs]
    return (np.concatenate([h for (h, _), _ in found] or [np.empty(0, U)]),
            np.concatenate([at + base for (_, at), base in found] or [np.empty(0, np.int64)]))


def same(a, b, i, j, most):
    """How many bytes are the same from a[i] and b[j] on."""
    n = 0
    step = 4096
    while n < most:
        k = min(step, most - n)
        x = a[i + n:i + n + k] != b[j + n:j + n + k]
        if x.any():
            return n + int(x.argmax())
        n, step = n + k, min(step * 4, STEP)
    return most


def same_back(a, b, i, j, most):
    n = 0
    step = 4096
    while n < most:
        k = min(step, most - n)
        x = (a[i - n - k:i - n] != b[j - n - k:j - n])[::-1]
        if x.any():
            return n + int(x.argmax())
        n, step = n + k, min(step * 4, STEP)
    return most


# ---- the package ----------------------------------------------------------------------------------------------------
def changed(f, blob, game, out, kept):
    """Write the parts of a file that really differ from the game to `out`; returns them as ranges. `kept` gets the rest."""
    ranges, at = [], 0

    def leave(to):
        nonlocal at
        game.seek(at)
        while at < to:
            data = game.read(min(STEP, to - at))
            if not data:
                sys.exit(f"{f['Path']}: the game's file is shorter than the package counts on")
            kept.update(data)
            at += len(data)

    def put(where, data):
        nonlocal at
        if ranges and where - at < GAP and where != at:    # a short gap: take it along
            game.seek(at)
            data, where = game.read(where - at) + data, at
        if ranges and where == at:
            ranges[-1][1] += len(data)
        else:
            if game:
                leave(where)
            ranges.append([where, len(data)])
        out.write(data)
        at = where + len(data)

    for start, n in f["Ranges"]:
        while n:
            size = min(STEP, n)
            data = b""
            while len(data) < size:
                more = blob.read(size - len(data))
                if not more:
                    sys.exit(f"{f['Path']}: the package is incomplete")
                data += more
            own = b""
            if game:
                game.seek(start)
                own = game.read(size)
            for i in range(0, size, GRAIN):
                if data[i:i + GRAIN] != own[i:i + GRAIN]:
                    put(start + i, data[i:i + GRAIN])
            start, n = start + size, n - size
    if game:
        leave(f["ModSize"])
    return ranges


def pack(path, start, size):
    """One part of the bytes that are nowhere else, as an .xz of its own. liblzma works outside Python's lock."""
    z = lzma.LZMACompressor(filters=[{"id": lzma.FILTER_LZMA2, "preset": 7, "dict_size": min(DICTIONARY, max(size, 4096))}])
    with open(path, "rb") as f, tempfile.NamedTemporaryFile(dir=os.path.dirname(path), delete=False) as out:
        f.seek(start)
        while size:
            data = f.read(min(STEP, size))
            out.write(z.compress(data))
            size -= len(data)
        out.write(z.flush())
    return out.name


def main(package, root, target, work, jobs, without=()):
    m = mods.read(package)
    if m["Format"] != 1:
        sys.exit("This package is small already.")
    for path in without:
        gone = [f for f in m["Files"] if f["Path"].replace("\\", "/") == path.replace("\\", "/")]
        if not gone or gone[0]["Action"] not in ("add", "put"):
            sys.exit(f"{path} is not a file that this package adds.")
        m["Files"].remove(gone[0])
        say(f"left out: {gone[0]['Path']}, {gone[0]['ModSize']:,} bytes")
    names = [f["Path"].replace("\\", "/") for f in m["Files"]]
    full = lambda name: os.path.join(root, *name.split("/"))
    for f, name in zip(m["Files"], names):
        if f["Action"] in ("patch", "delete") and mods._hash(full(name)) != f["StockSha256"].upper():
            sys.exit(f"{name} is not the game's own file.")
    say(f"{len(names)} files, the game's own are right")

    # 1. what is really new, all in one file
    fresh, files, parts, starts = os.path.join(work, "fresh.bin"), [], [], []
    with open(package, "rb") as p, open(fresh, "wb") as out:
        for i, (f, name) in enumerate(zip(m["Files"], names)):
            new = {k: v for k, v in f.items() if k not in ("BlobOffset", "BlobLength", "Ranges")}
            starts.append(out.tell())
            new["Ranges"] = []
            if f["Action"] != "delete":
                kept, game = hashlib.sha256(), open(full(name), "rb") if f["Action"] == "patch" else None
                new["Ranges"] = changed(f, mods._Blob(p, f["BlobOffset"], f["BlobLength"]), game, out, kept)
                if game:
                    game.close()
                    new["KeepSha256"] = kept.hexdigest().upper()
            at = starts[-1]
            for a, n in new["Ranges"]:
                parts.append((at, n, i, a))                # place in fresh.bin, length, file, place in it
                at += n
            files.append(new)
        total = out.tell()
    say(f"unpacked {sum(n for f in m['Files'] for _, n in f['Ranges']):,} bytes, {total:,} of them differ from the game")

    # 2. where they are already
    # Never from the program: PS4 Pro mode edits it. Nor from small files that an engine or a tool may have put there
    stock = {full(name) for f, name in zip(m["Files"], names) if f["Action"] in ("patch", "delete")}
    for top in ("game", "game-UPDATE"):
        for at, _, found in os.walk(os.path.join(root, top)):
            stock |= {os.path.join(at, name) for name in found if name.lower().endswith(".cas")}
    stock = {p for p in stock if os.path.basename(p).lower() != "eboot.bin"}
    stock = [(p, os.path.getsize(p)) for p in sorted(stock) if os.path.getsize(p) >= WINDOW]
    ends = np.cumsum([n for _, n in stock])
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        own_hash, own_at = index(pool, stock)
        new_hash, new_at = index(pool, [(fresh, total)] if total else [])
    say(f"remembered {len(own_hash):,} places in the game and {len(new_hash):,} in the package")
    order = np.argsort(own_hash, kind="stable")
    own_hash, own_at = own_hash[order], own_at[order]
    i = np.minimum(np.searchsorted(own_hash, new_hash), max(len(own_hash) - 1, 0))
    in_game = np.where(own_hash[i] == new_hash, own_at[i], -1) if len(own_hash) else np.full(len(new_hash), -1)
    order = np.argsort(new_hash, kind="stable")
    ordered = new_hash[order]
    first = new_at[order][np.searchsorted(ordered, new_hash)]
    earlier = np.where(first < new_at, first, -1)
    worth = (in_game >= 0) | (earlier >= 0)
    at_, in_game, earlier = new_at[worth], in_game[worth], earlier[worth]
    del own_hash, own_at, new_hash, new_at, order, ordered, first

    data = np.memmap(fresh, np.uint8, "r") if total else np.empty(0, np.uint8)
    maps, sources, used = {}, {}, {}
    part_at = np.array([p[0] for p in parts] or [0])
    file_at = np.array([*starts, total])
    ops, literal, now = [[] for _ in files], os.path.join(work, "literal.bin"), 0

    def plain(out, to):                                    # [now, to) is nowhere else; files are kept apart
        nonlocal now
        while now < to:
            i = int(np.searchsorted(file_at, now, "right")) - 1
            n = min(to, int(file_at[i + 1])) - now
            n = min(n, MOST)
            out.write(data[now:now + n])
            ops[i].append((mods.FRESH, 0, 0, n))
            now += n

    with open(literal, "wb") as out:
        k = 0
        while k < len(at_):
            at = int(at_[k])
            if at < now:
                k = int(np.searchsorted(at_, now))
                continue
            i = int(np.searchsorted(file_at, at, "right")) - 1
            low, high, best = max(now, int(file_at[i])), int(file_at[i + 1]), None
            for kind, src in ((mods.STOCK, int(in_game[k])), (mods.DONE, int(earlier[k]))):
                if src < 0:
                    continue
                if kind == mods.STOCK:
                    j = int(np.searchsorted(ends, src, "right"))
                    path, size = stock[j]
                    if j not in maps:
                        maps[j] = np.memmap(path, np.uint8, "r")
                    other, begin, end, shift = maps[j], 0, size, int(ends[j]) - size
                else:
                    j = int(np.searchsorted(part_at, src, "right")) - 1
                    other, begin, end, shift = data, parts[j][0], min(parts[j][0] + parts[j][1], low), 0
                src -= shift
                if src >= end:
                    continue
                ahead = same(data, other, at, src, min(high - at, end - src, MOST // 2))
                back = same_back(data, other, at, src, min(at - low, src - begin, MOST // 2)) if ahead else 0
                if ahead + back >= LEAST and (best is None or ahead + back > best[0]):
                    best = (ahead + back, at - back, kind, j, src - back)
            if best is None:
                k += 1
                continue
            n, start, kind, j, src = best
            plain(out, start)
            if kind == mods.STOCK:
                which = sources.setdefault(j, len(sources))
                used.setdefault(j, []).append((src, src + n))
            else:
                which, src = parts[j][2], src - parts[j][0] + parts[j][3]
            ops[i].append((kind, which, src, n))
            now = start + n
        plain(out, total)
        rest = out.tell()
    for name, f, mine in zip(names, files, ops):
        if name.lower().endswith((".bin", ".prx", ".sprx", ".self", ".elf", ".dll", ".exe")):
            say(f"program: {name}, {f['Action']}, {sum(n for kind, _, _, n in mine if kind == mods.FRESH):,} bytes of it are in the package")
    say(f"{rest:,} bytes are nowhere else; {sum(map(len, ops)):,} steps, copies from {len(sources)} files of the game")

    # 3. pack the rest
    listed = []
    for j in sources:                                      # in the order of their numbers
        path, size = stock[j]
        h = hashlib.sha256()
        for a, b in mods.joined(used[j]):
            for at in range(a, b, STEP):
                h.update(maps[j][at:min(at + STEP, b)])
        listed.append({"Path": os.path.relpath(path, root).replace(os.sep, "\\"), "Size": size, "Sha256": mods._hash(path), "UsedSha256": h.hexdigest().upper()})
    for f, mine in zip(files, ops):
        f["Ops"] = len(mine)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(target, "wb") as out:
        out.write(mods.MAGIC)
        streams = []
        for at, job in [(at, pool.submit(pack, literal, at, min(BLOCK, rest - at))) for at in range(0, rest, BLOCK)]:
            name = job.result()
            streams.append({"Offset": out.tell(), "Length": os.path.getsize(name), "Size": min(BLOCK, rest - at)})
            with open(name, "rb") as f:
                shutil.copyfileobj(f, out, STEP)
            os.remove(name)
            say(f"packed {at + streams[-1]['Size']:,} of {rest:,} bytes")
        raw = b"".join(mods.OP.pack(*op) for mine in ops for op in mine)
        small = lzma.compress(raw, preset=6)
        op_list = {"Offset": out.tell(), "Length": len(small), "Size": len(raw)}
        out.write(small)
        listing = json.dumps({**m, "Format": 2, "Files": files, "Sources": listed, "Streams": streams, "OpList": op_list}, separators=(",", ":")).encode()
        out.write(listing + struct.pack("<q", len(listing)) + mods.MAGIC)
    mods.read(target)
    was, size = os.path.getsize(package), os.path.getsize(target)
    say(f"{was:,} -> {size:,} bytes ({size / was:.0%})")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("package")
    cli.add_argument("game")
    cli.add_argument("target")
    cli.add_argument("--work", default=None)
    cli.add_argument("--jobs", type=int, default=4)
    cli.add_argument("--without", action="append", default=[], metavar="PATH", help="leave out this file that the package adds")
    a = cli.parse_args()
    folder = tempfile.mkdtemp(prefix="slim-", dir=a.work)
    try:
        main(a.package, os.path.abspath(a.game), a.target, folder, a.jobs, a.without)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
