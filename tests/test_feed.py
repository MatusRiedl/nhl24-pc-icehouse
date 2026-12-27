"""Mod packages online: listed by packaging/list_mod.py, found, asked about, downloaded and put in. One small server plays GitHub and ours."""
import functools
import http.server
import json
import os
import sys
import threading
import zipfile

import pytest

from conftest import wait
from icehouse import config, feed, install, mods
from test_mods import made, page, quiet, tree  # noqa: F401

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packaging"))
import list_mod  # noqa: E402


class Online(http.server.BaseHTTPRequestHandler):
    files, breaks, asked, full, ranges = {}, [], [], [], True

    def log_message(self, *a):
        pass

    def do_GET(self):
        name = self.path[1:]
        if name not in self.files:
            return self.send_error(404)
        if name != "list" and self.full:
            self.full.pop()
            return self.send_error(503)
        data, at = self.files[name], int((self.headers.get("Range") or "bytes=0-")[6:-1]) if self.ranges else 0
        self.asked.append((name, at))
        self.send_response(206 if at else 200)
        self.send_header("Content-Length", str(len(data) - at))
        self.end_headers()
        if name != "list" and self.breaks:
            self.wfile.write(data[at:at + self.breaks.pop(0)])
            return self.connection.close()
        self.wfile.write(data[at:])


@pytest.fixture
def online(monkeypatch, root):
    class Mine(Online):
        files, breaks, asked, full = {}, [], [], []
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mine)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    Mine.address = f"http://127.0.0.1:{s.server_port}"
    monkeypatch.setenv("ICEHOUSE_MOD_LIST", Mine.address + "/list")
    monkeypatch.setattr(feed, "WAIT_S", 0.01)
    monkeypatch.setattr(feed, "FULL_S", 0.01)
    monkeypatch.setattr(feed, "READ", 1024)
    os.makedirs(os.path.join(root, "mods"), exist_ok=True)
    with open(os.path.join(root, "mods", "server.txt"), "w") as f:
        f.write(Mine.address + "\n")
    yield Mine
    s.shutdown()


def publish(online, path):
    data = list_mod.listing(path, 4000)
    online.files.update({data["file"]: open(path, "rb").read(), "list": json.dumps(data).encode()})
    return feed.newest(online.address)


def test_a_package_comes_down_whole(online, made, tmp_path):  # noqa: F811
    assert feed.newest(online.address) is None and feed.newest(None) is None          # no list, or no server: nothing is online
    one = publish(online, made.p1)
    assert (one["name"], one["version"], one["size"]) == ("Test mod", "1", os.path.getsize(made.p1)) and len(one["pieces"]) > 3
    online.breaks += [100, 5_000, 7]
    said = []
    path = feed.fetch(str(tmp_path / "in"), one, lambda *a: said.append(a), threading.Event())
    assert open(path, "rb").read() == open(made.p1, "rb").read() and said[-1] == (one["size"], one["size"]) and not online.breaks
    assert [at for name, at in online.asked if name != "list"] == [0, 100, 5_100, 5_107]
    two = publish(online, made.p2)
    assert two["version"] == "2" and feed.newer(two, one) and not feed.newer(one, two)


def test_a_download_goes_on_after_a_start_and_finds_damage(online, made, tmp_path):  # noqa: F811
    one, folder, stop = publish(online, made.p1), str(tmp_path / "in"), threading.Event()
    with pytest.raises(feed.Cancelled):
        feed.fetch(folder, one, lambda done, total: done >= 9_000 and stop.set(), stop)
    part = os.path.join(folder, feed.file_name(one) + ".part")
    have = os.path.getsize(part)
    assert have >= 9_000 and feed.waiting(folder, one) == have
    with open(part, "r+b") as f:                                              # what is there of the second piece is wrong
        f.seek(5_000)
        f.write(b"\xff" * 10)
    online.asked.clear()
    assert open(feed.fetch(folder, one, quiet, threading.Event()), "rb").read() == open(made.p1, "rb").read()
    assert online.asked[0][1] == 4_000
    name = one["url"].rsplit("/", 1)[1]
    online.files[name] = online.files[name][:6_000] + b"x" * (one["size"] - 6_000)
    with pytest.raises(install.Problem, match="damaged"):
        feed.fetch(str(tmp_path / "two"), one, quiet, threading.Event())
    assert os.path.getsize(tmp_path / "two" / (feed.file_name(one) + ".part")) == 4_000


def test_it_waits_for_room_on_a_full_server(online, made, tmp_path):  # noqa: F811
    one, said = publish(online, made.p1), []
    online.full += [1] * (feed.TRIES + 5)
    path = feed.fetch(str(tmp_path / "in"), one, lambda *a: said.append(a), threading.Event())
    assert open(path, "rb").read() == open(made.p1, "rb").read() and said[0] == (0, one["size"], True) and said[-1] == (one["size"], one["size"])


def test_a_server_that_starts_over_is_not_mixed_in(online, made, tmp_path):  # noqa: F811
    one = publish(online, made.p1)
    online.breaks += [5_000]
    online.ranges = False
    with pytest.raises(install.Problem, match="go on"):
        feed.fetch(str(tmp_path / "in"), one, quiet, threading.Event())


def test_lists_that_make_no_sense_are_left_out(online, made):  # noqa: F811
    publish(online, made.p1)
    good = json.loads(online.files["list"])
    for change in ({"format": 3}, {"size": 5}, {"pieces": []}, {"version": "x"}, {"piece": 0}, {"file": "../x"}, {"pieces": 5}):
        online.files["list"] = json.dumps({**good, **change}).encode()
        assert feed.newest(online.address) is None


def there(page, version):  # noqa: F811
    wait(lambda: (page.state()["mod"]["in"] or {}).get("version") == version and not page.state()["job"] and not page.state()["mod_get"])
    assert page.state()["mod_get_problem"] is None and page.state()["problem"] is None


def test_the_pop_up_decides(online, page, made, root, monkeypatch):  # noqa: F811
    monkeypatch.setattr(mods, "find", lambda *a: [])
    assert page.state()["mod"]["ask"] is None
    page._online = publish(online, made.p1)
    ask = page.state()["mod"]["ask"]
    assert ask["id"] == "Test mod 1" and ask["online"] and mods.inside(made.root) is None and not [n for n, _ in online.asked if n != 'list']
    assert page.mod_answer("Test mod 1", "later") == {} and page.state()["mod"]["ask"] is None and "mod_skip" not in config.load(root)
    page._not_now.clear()
    with monkeypatch.context() as m:                                          # the game runs: it is not asked, and nothing goes in
        m.setattr(page._game, "mine", lambda: True)
        assert page.state()["mod"]["ask"] is None
    monkeypatch.setattr(mods, "SPARE", 0)
    assert page.mod_answer("Test mod 1", "yes") == {}
    there(page, "1")
    assert os.listdir(os.path.join(root, "mods")) == ["server.txt"] and "mod_get" not in config.load(root)
    assert page.state()["mod"]["ask"] is None                                 # the same one is not offered again
    monkeypatch.setattr(feed, "newest", lambda *a: page._online)
    page._online = {**page._online, "version": "2"}
    assert "You have 1." in page.state()["mod"]["ask"]["text"]
    assert page.mod_answer("Test mod 2", "skip") == {} and page.state()["mod"]["ask"] is None and config.load(root)["mod_skip"] == "Test mod 2"
    assert page.mod_answer("Test mod 2", "yes")["error"]


def test_it_waits_for_the_game_to_close(online, page, made, monkeypatch):  # noqa: F811
    monkeypatch.setattr(mods, "find", lambda *a: [])
    page._online = publish(online, made.p1)
    playing = [False]
    monkeypatch.setattr(page._game, "mine", lambda: playing[0])
    fetch = feed.fetch
    monkeypatch.setattr(feed, "fetch", lambda *a: (playing.__setitem__(0, True), fetch(*a))[1])
    assert page.mod_answer("Test mod 1", "yes") == {}
    wait(lambda: "Downloaded" in (page.state()["mod_get"] or {}).get("text", ""))
    assert mods.inside(made.root) is None
    playing[0] = False
    there(page, "1")


def test_every_drive_is_looked_at(page, made, tmp_path, monkeypatch):  # noqa: F811
    os.makedirs(tmp_path / "drive" / "Center Ice" / "Center Ice")
    monkeypatch.setattr(mods, "find", functools.partial(lambda find, folder, depth: find(folder, depth) if "drive" in folder else [], mods.find))
    os.replace(made.p2, tmp_path / "drive" / "Center Ice" / "Center Ice" / "two.cimspkg")
    monkeypatch.setattr(mods, "drives", lambda: [str(tmp_path / "drive")])
    page._packages = (None, None, [])
    wait(lambda: (page.state()["mod"]["ask"] or {}).get("id") == "Test mod 2")


def test_a_zip_on_this_pc(page, made, tmp_path):  # noqa: F811
    os.remove(made.p1)
    with zipfile.ZipFile(made.home / "Downloads" / "Center Ice.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(made.p2, "Center Ice/Test mod 2026.12.22.cimspkg")
        z.writestr("Center Ice/guide.txt", "x")
    zipfile.ZipFile(made.home / "Downloads" / "other.zip", "w").close()
    wait(lambda: page.state()["mod"]["new"])
    ask = page.state()["mod"]["ask"]
    assert ask["id"] == "Test mod 2026.12.22" and not ask["online"] and page.state()["mod"]["new"]["zip"]
    assert page.mod_answer(ask["id"], "yes") == {}
    there(page, "2")
    assert {k: v for k, v in tree(made.root).items() if "cims_mod_backup" not in k} == made.two and os.listdir(os.path.join(page._root, "mods")) == []


def test_the_engine_is_checked_without_the_feed(page, monkeypatch):  # noqa: F811
    monkeypatch.setattr(page, "_check", lambda: None)
    assert page.check_engine() == {}                                          # nothing answers at the packages' address


def test_pause_go_on_and_cancel(online, page, made, root, monkeypatch):  # noqa: F811
    monkeypatch.setattr(mods, "find", lambda *a: [])
    monkeypatch.setattr(mods, "SPARE", 0)
    publish(online, made.p1)
    assert page.mod_check() == {} and page.state()["mod"]["online"]["here"] == 0
    stopped, fetch = [], feed.fetch

    def slow(folder, package, say, stop):
        return fetch(folder, package, lambda done, total: (say(done, total), done > 5_000 and not stopped and (stopped.append(1), page.mod_get_stop())), stop)
    monkeypatch.setattr(feed, "fetch", slow)
    assert page.mod_get() == {}
    wait(lambda: stopped and not page.state()["mod_get"])
    assert page.state()["mod"]["online"]["here"] > 5_000 and page.state()["mod_get_problem"] is None and mods.inside(made.root) is None
    assert page.mod_get_drop() == {} and page.state()["mod"]["online"]["here"] == 0 and os.listdir(os.path.join(root, "mods")) == ["server.txt"]
    assert page.mod_get() == {}
    there(page, "1")
