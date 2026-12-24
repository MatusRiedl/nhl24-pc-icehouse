import os

from icehouse import api, controls, engines

INI = """# mine
cross = n
cross = kp2   # both
circle = b
l1 = q
l2 = e
cross = cross
hotkey_x = f9
l2 = l1, r1
odd line
key_toggle = f5, a
analog_deadzone = leftjoystick, 5, 100
"""


def file(tmp_path, text=INI):
    (tmp_path / "global.ini").write_text("hotkey_pause = f9\nhotkey_quit = lctrl, lshift, end\n")
    path = tmp_path / "default.ini"
    path.write_text(text)
    return str(path)


def test_only_the_changed_lines_change(tmp_path):
    p = file(tmp_path)
    assert controls.read(p)["keys"]["cross"] == ["n", "kp2"] and controls.read(p)["dead"] == {"left": 5, "right": 1}
    controls.set_key(p, "cross", "h")
    assert open(p).read() == INI.replace("cross = n", "cross = h").replace("cross = kp2   # both\n", "")
    assert open(p + ".before-icehouse").read() == INI
    controls.set_dead(p, "left", 9)
    controls.set_dead(p, "right", 12)
    text = open(p).read()
    assert "leftjoystick, 9, 100" in text and text.endswith("rightjoystick, 12, 127\n") and "l2 = l1, r1" in text


def test_a_taken_key_changes_places(tmp_path):
    p = file(tmp_path)
    controls.set_key(p, "l1", "e")
    keys = controls.read(p)["keys"]
    assert keys["l1"] == ["e"] and keys["l2"] == ["q"]
    controls.set_key(p, "r1", "b")                        # r1 had none, so circle has none now
    assert controls.read(p)["keys"]["circle"] == [] and controls.read(p)["keys"]["r1"] == ["b"]
    controls.reset(p)
    assert controls.read(p)["keys"] == {n: [k] for n, k in controls.DEFAULTS.items()}


def test_from_the_page(ready, root, monkeypatch):
    path = engines.keys_file(engines.chosen(root))
    assert ready.set_key("cross", "h") == {} and ready.state()["keys"]["keys"]["cross"] == ["h"]
    for button, key in (("cross", "nope"), ("nope", "h"), ("cross", "f9"), ("cross", None)):
        assert "error" in ready.set_key(button, key)
    assert "error" in ready.set_dead("left", 0) and "error" in ready.set_dead("up", 5)
    monkeypatch.setattr(ready, "_running", lambda: True)
    before = open(path).read()
    for r in (ready.set_key("cross", "g"), ready.reset_keys(), ready.set_dead("left", 9)):
        assert r == {"error": api.RUNNING}
    assert open(path).read() == before and os.path.isfile(path + ".before-icehouse")
