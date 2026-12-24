"""DLSS 5: who can turn it on, the download of its file, and the player's own file. And what a new player starts with."""
import hashlib
import os
import struct

import pytest

from conftest import wait
from icehouse import config, dlss5, engines, nvidia


def model(path, mark=dlss5.MARK.encode("utf-16-le"), calls=dlss5.CALLS, machine=0x8664):
    head = b"MZ" + b"\0" * 58 + struct.pack("<I", 64) + b"PE\0\0" + struct.pack("<H", machine)
    path.write_bytes(head + b"\0" * 50 + mark + b"\0\0" + b"\0".join(calls) + b"\0")
    return path


def test_only_a_real_model_is_taken(tmp_path, root):
    for bad in (model(tmp_path / "a.dll", mark=b"DLSS"), model(tmp_path / "b.dll", machine=0x14C), model(tmp_path / "c.dll", calls=dlss5.CALLS[:2])):
        with pytest.raises(ValueError):
            dlss5.take(root, str(bad))
    (tmp_path / "short.dll").write_bytes(b"MZ")
    with pytest.raises(ValueError):
        dlss5.take(root, str(tmp_path / "short.dll"))
    (tmp_path / "text.dll").write_bytes(b"hello " * 50)
    with pytest.raises(ValueError):
        dlss5.take(root, str(tmp_path / "text.dll"))
    assert dlss5.file(root, True) is None
    dlss5.take(root, str(model(tmp_path / "nvngx_dlssnr.dll")))
    dlss5.take(root, dlss5.own(root))                                       # the same file again
    assert dlss5.file(root, True) == dlss5.own(root) and os.listdir(os.path.dirname(dlss5.own(root))) == [dlss5.NAME]


def test_the_switch_the_download_and_the_own_file(ready, root, server, monkeypatch, tmp_path):
    engine = engines.chosen(root)
    path, folder = engines.config_file(engine), os.path.dirname(engine["exe"])
    ready._pc = {"gpu_name": "NVIDIA GeForce RTX 3060"}
    assert "can't do that" in ready.set_engine("dlss5", True)["error"]       # the engine has no DLSS
    with open(engine["exe"], "ab") as f:
        f.write(nvidia.MARK)
    assert not ready.state()["engine"]["nvidia"]["dlss5"]["can"]             # an engine without the bridge
    assert "can't do that" in ready.set_engine("dlss5", True)["error"]
    open(os.path.join(folder, dlss5.BRIDGE), "w").close()
    data = model(server / dlss5.NAME).read_bytes()
    monkeypatch.setattr(dlss5, "SIZE", len(data))
    monkeypatch.setenv("ICEHOUSE_DLSS5_URL", os.environ["ICEHOUSE_RELEASES"].replace("latest.json", dlss5.NAME))
    ready.set_engine("dlss5", True)                                          # not the file we tested
    wait(lambda: not ready.state()["job"])
    assert "damaged" in ready.state()["problem"] and not config.read_engine(path)["dlss5"] and dlss5.file(root, False) is None
    monkeypatch.setattr(dlss5, "SHA256", hashlib.sha256(data).hexdigest())
    ready.set_engine("dlss5", True)
    wait(lambda: not ready.state()["job"])
    assert config.read_engine(path)["dlss5"] and ready.state()["engine"]["nvidia"]["dlss5"]["source"] == "ours"
    monkeypatch.setattr(ready, "_pick", lambda kind=None: str(model(tmp_path / "mine.dll")))
    ready.use_dlss5("pick")
    wait(lambda: not ready.state()["job"])
    assert ready.state()["engine"]["nvidia"]["dlss5"]["source"] == "own" and dlss5.file(root, True) == dlss5.own(root)
    ready.use_dlss5("ours")
    assert ready.state()["engine"]["nvidia"]["dlss5"] == {"can": True, "source": "ours", "own": True, "mb": 0}
    ready.use_dlss5("own")
    ready.play()
    assert config.read_json(path)["GPU"]["dlss_nr_dll"] == dlss5.own(root)
    wait(lambda: not ready.state()["running"])
    ready._pc = {"gpu_name": "AMD Radeon RX 7800 XT"}
    assert "can't do that" in ready.set_engine("dlss5", True)["error"] and ready.set_engine("dlss5", False) == {}


def test_a_new_player_starts_in_full_screen(root, engine_zip):
    engines.install(root, str(engine_zip), "0.9.5")
    path = engines.config_file(engines.chosen(root))
    s = config.read_engine(path)
    assert (s["display"], s["size"]) == ("fullscreen", "1080p") and config.read_json(path)["Odd"] == {"keep": 1}
    config.write_engine(path, "display", "window")
    config.write_engine(path, "size", "720p")
    engines.install(root, str(engine_zip), "0.9.6")                          # an update keeps what the player chose
    s = config.read_engine(path)
    assert (s["display"], s["size"]) == ("window", "720p")
