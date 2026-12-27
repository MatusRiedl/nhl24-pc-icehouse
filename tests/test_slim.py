"""Format 2 packages: packaging/slim_mod.py makes them out of ICEHOUSE's, and they put exactly the same files in the game."""
import os
import random
import subprocess
import sys

import pytest

pytest.importorskip("numpy")
from icehouse import config, install, mods  # noqa: E402
from test_mods import CAS, HERE, NEW, TOC, made, package, quiet, sfo, tree, write  # noqa: E402,F401

OTHER, LATE = "game/Data/cas_00.cas", "game-UPDATE/Patch/cas_09.cas"


def slim(source, game, target, *more):
    tool = os.path.join(os.path.dirname(HERE), "packaging", "slim_mod.py")
    done = subprocess.run([sys.executable, tool, source, game, target, "--work", os.path.dirname(target), "--jobs", "2", *more], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return str(target)


@pytest.fixture
def big(tmp_path, monkeypatch):
    """A game whose mod moves the game's own data about, repeats itself, and holds a file that is packed whole."""
    monkeypatch.setattr(mods, "SPARE", 0)
    rnd = random.Random(7)
    stock = {"game/eboot.bin": b"\0" * 16, "game/sce_sys/param.sfo": sfo(), OTHER: rnd.randbytes(700_000), CAS: rnd.randbytes(900_000),
             TOC: rnd.randbytes(70_000), LATE: rnd.randbytes(400_000)}
    new = rnd.randbytes(150_000)
    cas = bytearray(stock[CAS])
    cas[100_000:250_000] = new
    cas[500_000:600_000] = stock[CAS][100_000:200_000]                 # its own bytes, from a place that is written over before
    one = {**stock, CAS: bytes(cas) + stock[OTHER][12_345:300_000] + new, TOC: stock[TOC][:50_000], NEW: new[5:90_000] + stock[CAS][120_000:240_001],
           LATE: stock[LATE][:390_000] + stock[CAS][110_000:180_000]}

    class Big:
        pass
    b = Big()
    b.root, b.stock, b.one = str(tmp_path / "game1"), stock, one
    write(b.root, stock)
    b.old = package(str(tmp_path / "old.cimspkg"), stock, one, puts=())
    b.new = slim(b.old, b.root, str(tmp_path / "new.cimspkg"))
    return b


def go(b, path):
    import threading
    mods.install(b.root, path, None, quiet, threading.Event())


def without_backup(root):
    return {k: v for k, v in tree(root).items() if "cims_mod_backup" not in k}


def test_the_same_files_from_far_fewer_bytes(big):
    assert os.path.getsize(big.new) < 170_000 < 900_000 < os.path.getsize(big.old)
    go(big, big.new)
    assert without_backup(big.root) == big.one
    mods.remove(big.root, None, quiet)
    assert tree(big.root) == big.stock


def test_it_goes_in_over_the_old_format_and_back(big):
    go(big, big.old)
    go(big, big.new)
    assert without_backup(big.root) == big.one
    go(big, big.old)
    mods.remove(big.root, None, quiet)
    assert tree(big.root) == big.stock


def test_data_at_the_end_that_the_package_writes_over_is_fine(big):
    write(big.root, {CAS: big.stock[CAS] + b"rosters" * 100})
    go(big, big.new)
    assert without_backup(big.root) == big.one
    mods.remove(big.root, None, quiet)
    assert tree(big.root)[CAS] == big.stock[CAS] + b"rosters" * 100


@pytest.mark.parametrize("name, at", [(OTHER, 20_000), (CAS, 10), (CAS, 150_000)])
def test_a_changed_file_that_it_needs_stops_it_before_anything_is_written(big, name, at):
    data = bytearray(big.stock[name])
    data[at] ^= 1
    write(big.root, {name: bytes(data)})
    before = tree(big.root)
    with pytest.raises(install.Problem, match="changed by something else.*Nothing was changed"):
        go(big, big.new)
    assert tree(big.root) == before


def test_a_change_where_it_never_looks_does_not_matter(big):
    data = bytearray(big.stock[OTHER])
    data[650_000] ^= 1
    write(big.root, {OTHER: bytes(data)})
    go(big, big.new)
    assert without_backup(big.root) == {**big.one, OTHER: bytes(data)}


def test_a_damaged_package_puts_everything_back(big):
    data = bytearray(open(big.new, "rb").read())
    data[70_000] ^= 1
    with open(big.new, "wb") as f:
        f.write(data)
    with pytest.raises(install.Problem, match="put back"):
        go(big, big.new)
    assert tree(big.root) == big.stock


def test_the_other_kinds_of_change_too(made, tmp_path):  # noqa: F811
    write(str(tmp_path / "clean"), {k: v for k, v in made.stock.items() if not k.startswith("user")})
    made.go(slim(made.p1, str(tmp_path / "clean"), str(tmp_path / "small.cimspkg")))
    assert without_backup(made.root) == made.one
    assert config.read_json(os.path.join(made.root, mods.BACKUP, "state.json"))["Status"] == "installed"
    mods.remove(made.root, None, quiet)
    assert tree(made.root) == made.stock


def test_a_file_can_be_left_out(big, tmp_path):
    path = slim(big.old, big.root, str(tmp_path / "less.cimspkg"), "--without", NEW)
    assert NEW not in {f["Path"].replace("\\", "/") for f in mods.read(path)["Files"]}
    go(big, path)
    assert without_backup(big.root) == {k: v for k, v in big.one.items() if k != NEW}
    mods.remove(big.root, None, quiet)
    assert tree(big.root) == big.stock


@pytest.mark.parametrize("path", [CAS, "game/not there.dll"])
def test_only_a_file_that_the_package_adds_can_be_left_out(big, tmp_path, path):
    with pytest.raises(AssertionError, match="is not a file that this package adds"):
        slim(big.old, big.root, str(tmp_path / "less.cimspkg"), "--without", path)
