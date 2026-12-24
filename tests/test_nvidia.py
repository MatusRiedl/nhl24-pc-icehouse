"""DLSS and frame generation: who gets them, and NVIDIA's files."""
import hashlib
import json
import os
import struct
import zipfile

import pytest

from conftest import wait
from icehouse import config, engines, nvidia


@pytest.mark.parametrize("gpu, card, frames", [
    ("NVIDIA GeForce RTX 5080", 50, 3), ("NVIDIA GeForce RTX 4070 Laptop GPU", 40, 1), ("NVIDIA GeForce RTX 3060 Ti", 30, 0),
    ("NVIDIA RTX A4000", 1, 0), ("NVIDIA GeForce GTX 1660", 0, 0), ("AMD Radeon RX 7800 XT", 0, 0), (None, 0, 0)])
def test_cards(gpu, card, frames):
    assert (nvidia.series(gpu), nvidia.frames(nvidia.series(gpu))) == (card, frames)


def test_only_an_engine_that_has_it(tmp_path):
    exe = tmp_path / "nhl24.exe"
    exe.write_bytes(b"x" * 100)
    assert not nvidia.engine_can(str(exe)) and not nvidia.engine_can(str(tmp_path / "none.exe"))
    exe.write_bytes(b"x" * (4 * 1024 * 1024 - 5) + nvidia.MARK + b"y")       # across two reads
    assert nvidia.engine_can(str(exe))


def pack(path):
    with zipfile.ZipFile(path, "w") as z:
        for name in nvidia.FILES:
            z.writestr(name, name)
        z.writestr("licenses/DLSS/LICENSE.txt", "terms")
        for name in ("evil.exe", "licenses/../../out.txt", "nhl24.exe"):
            z.writestr(name, "no")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_only_its_own_files_are_unpacked(tmp_path):
    pack(tmp_path / "p.zip")
    folder = tmp_path / "engine"
    folder.mkdir()
    nvidia.unpack(str(tmp_path / "p.zip"), str(folder))
    assert sorted(os.listdir(folder)) == sorted([*nvidia.FILES, "licenses"]) and nvidia.here(str(folder))
    assert not (tmp_path / "out.txt").exists() and not (tmp_path.parent / "out.txt").exists()


def dlls(folder, names=nvidia.FILES, data=None):
    folder.mkdir()
    for name in names:
        (folder / name).write_bytes(data or b"MZ" + b"\0" * 58 + struct.pack("<I", 64) + b"PE\0\0" + struct.pack("<H", 0x8664) + name.encode() * 900)
    return folder


def test_the_players_own_files(tmp_path):
    mine, engine = dlls(tmp_path / "mine"), tmp_path / "engine"
    engine.mkdir()
    for bad in (dlls(tmp_path / "some", nvidia.FRAMES), dlls(tmp_path / "text", data=b"hello" * 99)):
        with pytest.raises(ValueError):
            nvidia.take(str(bad / "sl.common.dll"), str(engine))
        assert os.listdir(engine) == []
    nvidia.take(str(mine / nvidia.UPSCALER), str(engine))
    nvidia.take(str(engine / nvidia.UPSCALER), str(engine))                              # the same files again
    assert all((engine / n).read_bytes() == (mine / n).read_bytes() for n in nvidia.FILES)
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        for name in nvidia.FILES:
            z.write(mine / name, "some/folder/" + name.upper())
    other = tmp_path / "other"
    other.mkdir()
    nvidia.take(str(tmp_path / "a.zip"), str(other))
    assert sorted(os.listdir(other)) == sorted(nvidia.FILES) and (other / "sl.pcl.dll").read_bytes() == (mine / "sl.pcl.dll").read_bytes()
    (tmp_path / "b.zip").write_bytes(b"no zip")
    with pytest.raises(ValueError):
        nvidia.take(str(tmp_path / "b.zip"), str(other))


def test_turning_it_on_brings_the_files(ready, root, server, monkeypatch, tmp_path):
    engine = engines.chosen(root)
    path, folder = engines.config_file(engine), os.path.dirname(engine["exe"])
    assert "can't do that" in ready.set_engine("upscale", "dlss")["error"]              # the engine has no DLSS
    with open(engine["exe"], "ab") as f:
        f.write(nvidia.MARK)
    ready._pc = {"gpu_name": "NVIDIA GeForce RTX 4080"}
    assert ready.state()["engine"]["nvidia"]["frames"] == 1
    assert "can't do that" in ready.set_engine("frames", 3)["error"]
    sha = pack(server / nvidia.PACK)
    monkeypatch.setenv("ICEHOUSE_NVIDIA_URL", os.environ["ICEHOUSE_RELEASES"].replace("latest.json", nvidia.PACK))
    monkeypatch.setattr(nvidia, "SIZE", (server / nvidia.PACK).stat().st_size)
    ready.set_engine("frames", 1)                                                        # not the files we know
    wait(lambda: not ready.state()["job"])
    assert "damaged" in str(ready.state()["problem"]) and config.read_engine(path)["frames"] == 0 and not nvidia.here(folder)
    monkeypatch.setattr(nvidia, "SHA256", sha)
    ready.set_engine("frames", 1)
    wait(lambda: not ready.state()["job"])
    assert nvidia.here(folder) and config.read_engine(path)["frames"] == 1
    assert ready.set_engine("upscale", "dlss") == {} and config.read_engine(path)["upscale"] == "dlss"
    monkeypatch.setattr(ready, "_pick", lambda kind=None: str(tmp_path / "own" / "sl.pcl.dll"))
    dlls(tmp_path / "own")
    ready.use_nvidia("pick")
    wait(lambda: not ready.state()["job"])
    with open(os.path.join(folder, "sl.pcl.dll"), "rb") as f:
        assert ready.state()["problem"] is None and f.read(2) == b"MZ"
    gpu = config.read_json(path)["GPU"]
    assert (gpu["upscaler"], gpu["fsr_enabled"], gpu["frame_gen"], gpu["frame_gen_frames"]) == ("dlss", False, "dlss", 1)
    ready.set_engine("upscale", "fsr")
    ready.set_engine("frames", 0)
    s = config.read_engine(path)
    assert (s["upscale"], s["fsr"], s["frames"]) == ("fsr", True, 0) and json.dumps(config.read_json(path)).count("keep") == 1
