import os
import threading

import pytest

from conftest import pkgs, wait
from icehouse import api, config, download, engines, install

BASE, UPDATE = "CUSA37933 base 01.00 5", "CUSA37933 patch 01.60 4"


def tree(folder):
    return sorted(os.listdir(folder))


def finish(a):
    wait(lambda: a.state()["job"] is None)
    return a.state()


def go(a, root, folder):
    config.update(root, pkgs=folder)
    assert a.install() == {}
    return finish(a)


def test_one_folder_to_ready(launcher, root, tmp_path):
    """The player's one choice: engine downloaded, base and newest update installed, nothing left over, PKGs untouched."""
    folder = pkgs(tmp_path, a=BASE, b="CUSA37933 patch 01.20 4", c=UPDATE, d="CUSA00001 base 09.00 2", junk="x")
    before = {p: open(p, "rb").read() for p in install.find_pkgs(folder)}
    s = go(launcher, root, folder)
    assert s["problem"] is None and s["game"]["ready"] and s["game"]["version"] == "1.60" and s["game"]["region"] == "US"
    assert s["main_version"] == "0.9.5" and not s["engine_update"]
    assert tree(root) == ["engines", "game", "game-UPDATE", "icehouse.json"]
    assert tree(os.path.join(root, "engines", ".downloads")) == []
    assert {p: open(p, "rb").read() for p in install.find_pkgs(folder)} == before
    assert not os.path.exists(os.environ["APPDATA"])


@pytest.mark.parametrize("files, text", [
    ({}, "No PKG"), ({"a": "CUSA00001 base 01.00 2"}, "No NHL 24 PKG"), ({"a": UPDATE}, "not the base game"),
    ({"a": BASE, "b": "CUSA37934 patch 01.60 4"}, "must be the same"), ({"a": BASE + " bad", "b": UPDATE}, "damaged block")])
def test_clear_problems(launcher, root, tmp_path, files, text):
    s = go(launcher, root, pkgs(tmp_path, **files))
    assert text in s["problem"] and s["game"] is None
    assert not any(n.startswith((".icehouse", "game")) for n in tree(root))


def test_picks_the_region_with_the_update(launcher, root, tmp_path):
    s = go(launcher, root, pkgs(tmp_path, a=BASE, b="CUSA37934 base 01.00 2", c="CUSA37934 patch 01.60 2"))
    assert s["game"]["id"] == "CUSA37934" and s["game"]["ready"]


def test_missing_update_goes_on_by_itself(launcher, root, tmp_path, monkeypatch):
    monkeypatch.setattr(api, "WATCH_S", 0.05)
    folder = pkgs(tmp_path, a=BASE)
    s = go(launcher, root, folder)
    assert s["waiting"] and s["problem"] is None and not s["game"]["ready"]
    assert "not installed yet" in launcher.play()["error"]
    launcher._startup()
    other = pkgs(tmp_path, other="CUSA00001 patch 01.60 1")      # not ours: it looks once and then waits
    wait(lambda: launcher._tried == launcher._seen(other) and launcher.state()["job"] is None)
    pkgs(tmp_path, a=BASE, late=UPDATE)
    wait(lambda: launcher.state()["game"]["ready"])


def test_cancel_and_go_on(launcher, root, tmp_path):
    folder = pkgs(tmp_path, a=BASE, b="CUSA37933 patch 01.60 100 slow")
    config.update(root, pkgs=folder)
    launcher.install()
    assert "still being installed" in launcher.install()["error"]
    wait(lambda: "update" in (launcher.state()["job"] or {}).get("text", "") and launcher.state()["job"]["done"] > 6000)
    launcher._game._seen = (0.0, False)
    s = launcher.state()
    assert s["job"] and not s["running"]                         # nhl24.exe unpacking is not the game running
    launcher.cancel()
    s = finish(launcher)
    assert launcher.install() == {} and launcher.cancel() == {} and finish(launcher)["problem"] is None
    assert s["game"]["version"] == "1.00" and s["problem"] is None and "game-UPDATE" not in tree(root)
    assert ".icehouse-installing" not in tree(root)
    stamp = os.stat(os.path.join(root, "game", "eboot.bin")).st_mtime_ns
    pkgs(tmp_path, a=BASE, b=UPDATE)
    assert go(launcher, root, folder)["game"]["ready"]
    assert os.stat(os.path.join(root, "game", "eboot.bin")).st_mtime_ns == stamp           # the base was not unpacked again


def test_too_little_space(launcher, root, tmp_path, monkeypatch):
    monkeypatch.setattr(install, "SPARE", 10 ** 18)
    assert "Not enough space" in go(launcher, root, pkgs(tmp_path, a=BASE, b=UPDATE))["problem"]
    assert "game" not in tree(root)


def test_never_touches_other_folders(launcher, root, tmp_path):
    """PKGs kept in game\\ stay, and so do folders that the player named .old."""
    old = os.path.join(root, "game-UPDATE.old")
    os.makedirs(old)
    os.makedirs(os.path.join(root, "game"))
    for name, text in (("a.pkg", BASE), ("b.pkg", UPDATE)):
        with open(os.path.join(root, "game", name), "w") as f:
            f.write(text)
    assert "not empty" in go(launcher, root, os.path.join(root, "game"))["problem"]
    assert tree(os.path.join(root, "game")) == ["a.pkg", "b.pkg"]
    os.rename(os.path.join(root, "game"), os.path.join(root, "pkgs"))
    assert go(launcher, root, os.path.join(root, "pkgs"))["game"]["ready"] and os.path.isdir(old)


def test_leftovers_go_and_a_dead_engine_is_named(launcher, root, tmp_path, monkeypatch):
    left = os.path.join(root, install.WORK, "game")
    os.makedirs(left)
    free = type("D", (), {"free": 10 ** 9})
    monkeypatch.setattr(install.shutil, "disk_usage", lambda p: free if not os.path.exists(left) else type("D", (), {"free": 0}))
    folder = pkgs(tmp_path, a=BASE, b=UPDATE)
    assert go(launcher, root, folder)["game"]["ready"]
    with open(engines.main_exe(root), "wb") as f:
        f.write(b"not a program")
    with pytest.raises(install.Problem, match="engine"):
        install.read_pkg(engines.main_exe(root), install.find_pkgs(folder)[0], left)


def test_broken_download(server, tmp_path):
    info = download.latest()
    with pytest.raises(ValueError, match="damaged"):
        download.fetch(str(tmp_path / "d"), {**info, "sha256": "1" * 64})
    assert os.listdir(tmp_path / "d") == []
    with pytest.raises(ValueError, match="checksum"):
        download.release({"assets": [{"name": info["name"], "browser_download_url": "x"}]})


def test_download_goes_on_after_a_break(server, tmp_path):
    info, stop = download.latest(), threading.Event()
    whole = (server / info["name"]).read_bytes()
    folder = tmp_path / "d"
    folder.mkdir()
    (folder / f"{info['name']}.{info['sha256'][:12]}.part").write_bytes(whole[:100])        # this server has no ranges
    assert open(download.fetch(str(folder), info), "rb").read() == whole
    os.remove(folder / info["name"])
    stop.set()
    with pytest.raises(download.Cancelled):
        download.fetch(str(folder), info, cancel=stop)


def test_engine_update_keeps_the_players_files(root, engine_zip):
    engines.install(root, str(engine_zip), "0.9.4")
    user = os.path.join(engines.main_folder(root), "user")
    save = os.path.join(user, "home", "1000", "savedata", "CUSA37933", "s")
    os.makedirs(save)
    for path, text in ((os.path.join(user, "config.json"), "mine"), (os.path.join(user, "input_config", "default.ini"), "mine"),
                       (os.path.join(user, "patches", "nhl24.xml"), "old"), (os.path.join(save, "x"), "save")):
        with open(path, "w") as f:
            f.write(text)
    engines.install(root, str(engine_zip), "0.9.5")
    read = lambda *p: open(os.path.join(user, *p)).read()                                      # noqa: E731
    assert (read("config.json"), read("input_config", "default.ini"), read("patches", "nhl24.xml")) == ("mine", "mine", "<Patch/>")
    assert open(os.path.join(save, "x")).read() == "save" and engines.listing(root)[0]["version"] == "0.9.5"


def test_bad_zip_changes_nothing(root, tmp_path):
    import zipfile
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("nhl24.exe", "x")
        z.writestr("../evil.txt", "x")
    with pytest.raises(ValueError):
        engines.install(root, str(bad), "1")
    assert not os.path.exists(engines.main_folder(root)) and not (tmp_path / "ICEHOUSE" / "evil.txt").exists()


def test_antivirus_block_is_said_plainly(launcher, root, tmp_path, monkeypatch):
    """Defender lets the download be written, then nobody can read it: open() says "Invalid argument"."""
    def held(path):
        raise OSError(22, "Invalid argument", path)
    monkeypatch.setattr(download, "sha256", held)
    s = go(launcher, root, pkgs(tmp_path, a=BASE, b=UPDATE))
    assert "antivirus blocked" in s["problem"] and not s["game"] and not s["main_version"]
