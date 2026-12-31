"""Linking a CrossCrease ID, with a stand-in for both services."""
import json
import os

import pytest

from icehouse import api, config, crosscrease, online

SERVER, TOKEN = {"server": "192.0.2.7"}, "t" * 40
SESSION = {"server": "192.0.2.7", "session_token": TOKEN}


@pytest.fixture
def identity(tmp_path):
    path = tmp_path / "crosscrease-id.json"
    path.write_text(json.dumps({"id": "a" * 32, "secret": "b" * 64}))
    return path


@pytest.fixture
def services():
    """Answers in order; keeps what was asked."""
    asked = []

    def post(url, body, token=None, ca_file=None):
        asked.append((url, body, token))
        if url == crosscrease.ID_SERVICE:
            return 200, {"ticket": "one-time"}
        return (404, {"notLinked": True, "account": "12"}) if body["op"] == "state" else (200, {"ok": True})
    post.asked = asked
    return post


def test_link(identity, services):
    assert crosscrease.link(SERVER, SESSION, identity, transport=services) == (200, {"ok": True})
    game, ids, link = services.asked
    assert game[0] == link[0] == "https://192.0.2.7:10443/account/v1/crosscrease" and link[1] == {"op": "link", "ticket": "one-time"}
    assert ids[2] is None and TOKEN not in json.dumps(ids[1])                    # the Ice House sign-in does not go to CrossCrease
    assert "b" * 64 not in json.dumps([a[1] for a in services.asked])            # the secret goes nowhere
    asked = json.loads(ids[1]["payload"])
    assert (asked["op"], asked["game"], asked["account"]) == ("ticket", "nhl24", "12")


def test_nothing_is_asked_without_a_sign_in(identity, services):
    for session in ({}, {**SESSION, "server": "192.0.2.8"}, {**SESSION, "session_token": "short"}):
        assert crosscrease.link(SERVER, session, identity, transport=services)[0] == 401
    assert crosscrease.link({}, SESSION, identity, transport=services)[0] == 400 and services.asked == []


def test_without_an_id_on_this_pc(tmp_path, services):
    for text in (None, "no", "{}", json.dumps({"id": "x", "secret": "y"})):
        if text is not None:
            (tmp_path / "id").write_text(text)
        assert crosscrease.link(SERVER, SESSION, tmp_path / "id", transport=services)[0] == 401


def test_the_button(launcher, root, monkeypatch):
    os.makedirs(os.path.join(root, "online"), exist_ok=True)
    config.write_json(os.path.join(root, "online", "server.json"), SERVER)
    assert "verified" in launcher.link_crosscrease()["error"]
    os.makedirs(online._user(root))
    config.write_json(os.path.join(online._user(root), "icehouse_online.json"), SESSION)
    seen = []
    monkeypatch.setattr(api.crosscrease, "link", lambda *a: seen.append(a) or (200, {}))
    assert launcher.link_crosscrease() == {} and seen[0][1]["session_token"] == TOKEN
    monkeypatch.setattr(api.crosscrease, "link", lambda *a: (503, {"error": "CrossCreaseNet is disabled on this server."}))
    assert launcher.link_crosscrease() == {"error": "CrossCreaseNet is disabled on this server."}
