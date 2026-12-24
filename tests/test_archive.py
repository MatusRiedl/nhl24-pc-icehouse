import os
import struct
import subprocess
import threading
import zipfile

import pytest

from conftest import pkgs, wait
from icehouse import archive, config, install

SEVEN = archive.engine()


def sfo(**values):
    keys, data, index = b"", b"", b""
    for k, v in sorted(values.items()):
        index += struct.pack("<HHIII", len(keys), 0x0204, len(v) + 1, len(v) + 1, len(data))
        keys, data = keys + k.encode() + b"\0", data + v.encode() + b"\0"
    at = 20 + len(index)
    return struct.pack("<4sIIII", b"\0PSF", 0x101, at, at + len(keys), len(values)) + index + keys + data


def folder(at, title="CUSA37933", kind="gd", version="01.00"):
    os.makedirs(os.path.join(at, "sce_sys"))
    with open(os.path.join(at, "sce_sys", "param.sfo"), "wb") as f:
        f.write(sfo(TITLE_ID=title, CATEGORY=kind, APP_VER=version))
    with open(os.path.join(at, "eboot.bin"), "wb") as f:
        f.write(os.urandom(5000))
    return at


def pack(path, source):
    if str(path).endswith(".zip"):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for at, _, files in os.walk(source):
                for f in files:
                    z.write(os.path.join(at, f), os.path.relpath(os.path.join(at, f), source))
    else:
        subprocess.run([SEVEN, "a", "-bso0", str(path), os.path.join(source, "*")] + (["-v4k"] if "split" in str(path) else []), check=True)
    return str(path)


def go(a, *files):
    a._start_job("install", "", lambda: a._unpack(list(files)))
    wait(lambda: a.state()["job"] is None)
    return a.state()


@pytest.fixture(params=["zip without 7-Zip", "zip", "7z"])
def ext(request, monkeypatch):
    if request.param == "zip without 7-Zip":
        monkeypatch.setattr(archive, "engine", lambda: None)
    elif not SEVEN:
        pytest.skip("7-Zip is not installed")
    return "." + request.param[:3].strip()


def test_game_and_update_folders(launcher, root, tmp_path, ext):
    folder(tmp_path / "in" / "NHL 24")
    folder(tmp_path / "in" / "NHL 24 patch", kind="gp", version="01.60")
    path = pack(tmp_path / ("both" + ext), tmp_path / "in")
    before = open(path, "rb").read()
    s = go(launcher, path)
    assert s["problem"] is None and s["game"]["ready"] and s["game"]["update"] == "1.60"
    assert open(path, "rb").read() == before
    assert not any(n.startswith(".icehouse") for n in os.listdir(root))


def test_two_archives_and_pkgs_inside(launcher, root, tmp_path, ext):
    a = pack(tmp_path / ("a" + ext), pkgs(tmp_path / "1", a="CUSA37933 base 01.00 5"))
    b = pack(tmp_path / ("b" + ext), pkgs(tmp_path / "2", b="CUSA37933 patch 01.60 4"))
    s = go(launcher, a, b)
    assert s["problem"] is None and s["game"]["ready"]


def test_archives_in_the_pkg_folder(launcher, root, tmp_path):
    """The base game is a PKG and the update a zip."""
    at = pkgs(tmp_path, a="CUSA37933 base 01.00 5")
    folder(tmp_path / "in", kind="gp", version="01.60")
    pack(os.path.join(at, "update.zip"), tmp_path / "in")
    config.update(root, pkgs=at)
    assert launcher.install() == {}
    wait(lambda: launcher.state()["job"] is None)
    s = launcher.state()
    assert s["problem"] is None and s["game"]["ready"]


@pytest.mark.parametrize("make, text", [
    (lambda z: z.writestr("readme.txt", "x"), "no PKG and no eboot.bin"), (lambda z: z.writestr("in/game.rar", "x"), "another archive"),
    (lambda z: z.writestr("../eboot.bin", "x"), "unsafe entry"), (lambda z: z.writestr("eboot.bin", "x"), "no NHL 24")])
def test_archives_that_cannot_be_used(launcher, root, tmp_path, make, text, monkeypatch):
    monkeypatch.setattr(archive, "engine", lambda: None)
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        make(z)
    s = go(launcher, str(tmp_path / "a.zip"))
    assert text in s["problem"] and s["game"] is None
    assert not any(n.startswith((".icehouse", "game")) for n in os.listdir(root))
    assert not os.path.exists(tmp_path / "eboot.bin")


def test_damaged_and_rar_without_7zip(launcher, tmp_path, monkeypatch):
    folder(tmp_path / "in")
    path = pack(tmp_path / "a.zip", tmp_path / "in")
    data = bytearray(open(path, "rb").read())
    data[200:260] = b"\xff" * 60
    open(path, "wb").write(data)
    (tmp_path / "b.rar").write_bytes(b"Rar!\x1a\x07\x01\0 x")
    monkeypatch.setattr(archive, "engine", lambda: None)
    assert "damaged" in go(launcher, path)["problem"]
    assert "needs 7-Zip" in go(launcher, str(tmp_path / "b.rar"))["problem"]


@pytest.mark.skipif(not SEVEN, reason="7-Zip is not installed")
def test_split_and_password(launcher, tmp_path):
    folder(tmp_path / "in")
    pack(tmp_path / "split.7z", tmp_path / "in")
    assert archive.find(tmp_path)[:1] == [str(tmp_path / "split.7z.001")]
    os.remove(tmp_path / "split.7z.002") if os.path.exists(tmp_path / "split.7z.003") else None
    subprocess.run([SEVEN, "a", "-bso0", "-pabc", "-mhe=on", str(tmp_path / "lock.7z"), str(tmp_path / "in" / "*")], check=True)
    if os.path.exists(tmp_path / "split.7z.003"):
        assert "Part 2" in go(launcher, str(tmp_path / "split.7z.001"))["problem"]
    assert "password" in go(launcher, str(tmp_path / "lock.7z"))["problem"]


def test_cancel(launcher, root, tmp_path, monkeypatch):
    folder(tmp_path / "in")
    path = pack(tmp_path / "a.zip", tmp_path / "in")
    monkeypatch.setattr(archive, "engine", lambda: None)
    stop = threading.Event()
    stop.set()
    with pytest.raises(archive.Cancelled):
        archive.run(None, [path], os.path.join(root, "game"), lambda *a: None, stop)
    assert install.installed(os.path.join(root, "game")) is None and not any(n.startswith(".icehouse") for n in os.listdir(root))
