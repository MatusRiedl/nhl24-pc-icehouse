import json
import os
import shutil
import subprocess
import sys

import pytest

from conftest import wait
from icehouse import config, engines, launch, online

PATCH = "<Patch><!-- test --></Patch>"


@pytest.fixture(autouse=True)
def _nothing_else_runs(monkeypatch):
    monkeypatch.setattr(launch.Game, "other", lambda self: False)      # a real game on this PC must not matter


def put_engine(root, fake_exe):
    folder = os.path.join(root, "engines", online.FOLDER)
    os.makedirs(folder)
    shutil.copy(fake_exe, os.path.join(folder, online.EXE))
    os.makedirs(os.path.join(root, "online"), exist_ok=True)
    config.write_json(os.path.join(root, "online", "server.json"), {"server": "192.0.2.7"})
    with open(os.path.join(root, "online", "nhl24-online.xml"), "w") as f:
        f.write(PATCH)
    config.write_json(os.path.join(root, "online", "config.default.json"), {"GPU": {"vblank_frequency": 60}})
    return folder


def test_not_installed(ready, root):
    assert ready.state()["online"]["installed"] is False
    assert "not installed" in ready.play_online()["error"]


def test_name_rules(ready, root, fake_exe):
    put_engine(root, fake_exe)
    for bad in ("", "ab", "a b", "x" * 17, "näme"):
        assert "error" in ready.online_name(bad)
    assert ready.online_name("B5nny") == {}
    assert ready.state()["online"]["name"] == "B5nny"


def test_play_online_writes_its_own_files_and_keeps_the_chosen_engine(ready, root, fake_exe):
    folder = put_engine(root, fake_exe)
    assert "name first" in ready.play_online()["error"]
    ready.online_name("B5nny")
    chosen = ready.state()["engine"]["id"]
    assert ready.play_online() == {}
    user = os.path.join(folder, "user")
    cfg = json.load(open(os.path.join(user, "icehouse_online.json")))
    assert cfg["username"] == "B5nny" and cfg["server"] == "192.0.2.7" and cfg["session_token"] == "" and cfg["enabled"] is True
    assert open(os.path.join(user, "patches", "nhl24.xml"), encoding="utf-8").read() == PATCH
    c = config.read_json(os.path.join(user, "config.json"))
    assert c["General"]["extra_dmem_in_mbytes"] == 3500 and c["Network"]["connected_to_network"] and c["Network"]["shad_net_enabled"]
    assert ready.state()["engine"]["id"] == chosen                       # the player's engine did not change
    assert any(e["kind"] == "icehouse" and e["exe"].endswith(online.EXE) for e in ready.state()["engines"])


def test_other_settings_survive(root, fake_exe):
    folder = put_engine(root, fake_exe)
    os.makedirs(os.path.join(folder, "user"))
    config.write_json(os.path.join(folder, "user", "config.json"), {"GPU": {"fsr_enabled": False}, "Network": {"x": 1}})
    config.update(root, online_name="Abc")
    online.prepare(root)
    c = config.read_json(os.path.join(folder, "user", "config.json"))
    assert c["GPU"]["fsr_enabled"] is False and c["Network"]["x"] == 1 and c["Network"]["p2p_port"] == 3658


def test_an_earlier_set_up_is_taken_over(ready, root, fake_exe):
    folder = put_engine(root, fake_exe)
    os.makedirs(os.path.join(folder, "user"))
    config.write_json(os.path.join(folder, "user", "icehouse_online.json"), {"username": "Earlier", "account_id": 7, "server": "1.2.3.4"})
    config.write_json(os.path.join(root, "online", "server.json"), {"server": "10.0.0.5", "p2p_port": 3659})
    assert ready.state()["online"] == {"installed": True, "name": "Earlier", "server": "10.0.0.5", "edited": False}
    assert ready.play_online() == {}
    mine = config.read_json(os.path.join(folder, "user", "icehouse_online.json"))
    assert (mine["username"], mine["account_id"], mine["server"]) == ("Earlier", 7, "10.0.0.5")
    c = config.read_json(os.path.join(folder, "user", "config.json"))
    assert c["Network"]["p2p_port"] == 3659 and c["GPU"]["vblank_frequency"] == 60
    wait(lambda: ready.state()["last_run"])
    assert "icehouse-online" in ready.state()["last_run"]["engine"]
    ran = open(os.path.join(folder, "ran.txt")).read().split("\n")
    assert ran[:4] == ["--game", os.path.join(root, "game", "eboot.bin"), "--patch", os.path.join(folder, "user", "patches", "nhl24.xml")]


def test_without_the_patch_file_it_says_so(ready, root, fake_exe):
    put_engine(root, fake_exe)
    os.remove(os.path.join(root, "online", "nhl24-online.xml"))
    ready.online_name("B5nny")
    assert "patch file" in ready.play_online()["error"]


@pytest.fixture
def pack(tmp_path, fake_exe):
    """A packed engine made by packaging/zip_online.py from a folder that also holds a user folder."""
    def make(name, extra=b""):
        folder = tmp_path / name
        (folder / "user" / "home" / "1000").mkdir(parents=True)
        (folder / "user" / "home" / "1000" / "secret").write_text("x")
        (folder / online.EXE).write_bytes(fake_exe.read_bytes() + extra)
        for dll in ("msvcp140", "msvcp140_atomic_wait", "vcruntime140", "vcruntime140_1"):
            (folder / f"{dll}.dll").write_bytes(b"dll")
        (tmp_path / "LICENSE").write_text("GPL")
        config.write_json(str(tmp_path / "server.json"), {"server": "192.0.2.9"})
        config.write_json(str(tmp_path / "config.default.json"), {})
        (tmp_path / "nhl24-online.xml").write_text(PATCH)
        out, script = str(tmp_path / f"{name}.zip"), os.path.join(os.path.dirname(os.path.dirname(__file__)), "packaging", "zip_online.py")
        subprocess.run([sys.executable, script, str(folder), str(tmp_path / "LICENSE"), str(tmp_path), out], check=True, capture_output=True)
        return out
    return make


def test_the_packed_engine_goes_in_and_is_updated(ready, root, pack, monkeypatch):
    one, two = pack("one"), pack("two", b"2")
    monkeypatch.setattr(online, "packed", lambda: one)
    ready.online_name("B5nny")
    assert ready.state()["online"]["server"] == "192.0.2.9"                    # no online folder beside the launcher
    assert ready.state()["online"]["installed"] and not os.path.exists(online.exe(root))
    assert ready.play_online() == {}
    folder = os.path.dirname(online.exe(root))
    assert not os.path.exists(os.path.join(folder, "server.json"))
    assert open(os.path.join(folder, "user", "patches", "nhl24.xml")).read() == PATCH
    assert not os.path.exists(os.path.join(folder, "user", "home")) and not os.path.exists(folder + ".new")
    wait(lambda: ready.state()["last_run"])
    size = os.path.getsize(online.exe(root))
    online.install(root, two)
    assert os.path.getsize(online.exe(root)) == size + 1
    assert config.read_json(os.path.join(folder, "user", "icehouse_online.json"))["username"] == "B5nny"


def test_an_engine_of_the_players_is_never_replaced(root, fake_exe, pack):
    put_engine(root, fake_exe)
    online.install(root, pack("other", b"x"))
    assert os.path.getsize(online.exe(root)) == os.path.getsize(fake_exe)


def test_roster_edits_are_asked_about(ready, root, fake_exe, monkeypatch):
    put_engine(root, fake_exe)
    ready.online_name("B5nny")
    said = {"undo": {"enabled": True}}
    monkeypatch.setattr(ready._tools, "alive", lambda: True)
    monkeypatch.setattr(ready._tools, "slice", lambda name: said if name == "save" else None)
    assert ready.state()["online"]["edited"] is True
    monkeypatch.setattr(ready._tools, "alive", lambda: False)                  # the tools are closed: still known
    assert "roster edits" in ready.play_online()["ask"]
    monkeypatch.setattr(ready._tools, "alive", lambda: True)
    said["undo"]["enabled"] = False
    assert ready.state()["online"]["edited"] is False
    monkeypatch.setattr(ready._tools, "alive", lambda: False)
    assert ready.play_online() == {}


def test_without_a_server_it_says_so(ready, root, fake_exe):
    put_engine(root, fake_exe)
    os.remove(os.path.join(root, "online", "server.json"))
    ready.online_name("B5nny")
    assert "server address" in ready.play_online()["error"]


def test_a_report_holds_no_sign_in():
    from icehouse import report
    text = report.scrub('value: "nhl24_at_abc.DEF-1", nhl24_rt_x9 nhl24_code_z Bearer abcdefghij Authorization: "Basic QUJDREVGRw==" '
                        'SessionId: "ice0123456789" SessionId: 71c8abcdef00 name Tester_1', {})
    for gone in ("abc.DEF", "x9", "code_z", "abcdefghij", "QUJDREVGRw", "ice0123456789", "71c8abcdef00"):
        assert gone not in text
    assert "name Tester_1" in text


def test_a_build_with_online_play_never_offers_the_released_launcher(ready, monkeypatch):
    from icehouse import update
    monkeypatch.setattr(update, "packed", lambda: True)
    ready._own = {"version": "9.9.9"}
    assert ready._own_update() == "9.9.9"
    monkeypatch.setattr(online, "packed", lambda: "icehouse-online.zip")
    assert ready._own_update() is None and "newest" in ready.update_launcher()["error"]
