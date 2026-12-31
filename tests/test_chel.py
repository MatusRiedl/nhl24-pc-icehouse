import os
import xml.etree.ElementTree as ET

import pytest

from conftest import wait
from icehouse import chel, config
from test_online import _nothing_else_runs, kit, main, modded, ran  # noqa: F401  (fixtures)

AT = dict(zip(chel.SWITCHES, (0x100, 0x200, 0x300, 0x400)))


@pytest.fixture
def switches(root):
    path = os.path.join(root, "mods", chel.FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("<Patch>" + "".join(f'<Metadata Name="{title}" isEnabled="false" AppVer="01.60"><PatchList><Line Type="byte" Address="0x{AT[name]:08X}" '
                                    'Value="0x01"/></PatchList></Metadata>' for name, title in chel.SWITCHES.items()) + "</Patch>")
    return path


def on(path):
    return {b.get("Name") for b in ET.parse(path).getroot().iter("Metadata") if b.get("isEnabled") == "true"}


def played(ready, main):
    assert ready.play() == {}
    wait(lambda: ready.state()["last_run"] and not ready.state()["running"])
    return ran(main)[3]


def test_there_are_no_switches_without_the_file(ready, root):
    assert ready.state()["chel"]["on"] == {}
    config.update(root, chel_arenas=True)
    assert chel.add(root, config.load(root), "own.xml") == ("own.xml", [])


def test_all_are_off_at_first_and_can_be_undone(ready, root, main, switches):
    assert ready.state()["chel"] == {"on": dict.fromkeys(chel.SWITCHES, False), "fits": True, "out": []}
    before = played(ready, main)
    text = open(before).read()
    for name, title in chel.SWITCHES.items():                                    # each one alone
        assert ready.set_pref(name, True) == {} and ready.state()["chel"]["on"][name]
        path = played(ready, main)
        assert os.path.basename(path) == chel.OUT and on(path) & set(chel.SWITCHES.values()) == {title}
        assert ready.set_pref(name, False) == {}
    assert played(ready, main) == before and open(before).read() == text


def test_the_server_hears_the_same_with_the_switches_on(ready, root, main, modded, switches):
    assert played(ready, main).endswith("nhl24-with-mod.xml")
    for name in chel.SWITCHES:
        ready.set_pref(name, True)
    path = played(ready, main)
    assert on(path) >= {"Shots", *chel.SWITCHES.values()} and ready._signed == {"on": True, "why": None}
    assert len(modded) == 2 and modded[0] == modded[1] and modded[0]["gameplay"]


@pytest.mark.parametrize("line, clash", [('Type="byte" Address="0x100" Value="01"', True), ('Type="bytes" Address="0xFE" Value="909090"', True),
                                         ('Type="bytes" Address="0xFE" Value="9090"', False), ('Type="byte" Address="0x101" Value="01"', False)])
def test_a_place_that_is_taken_leaves_the_switch_out(root, switches, tmp_path, line, clash):
    own = tmp_path / "own.xml"
    own.write_text(f'<Patch><Metadata Name="Fix" isEnabled="true" AppVer="01.60"><PatchList><Line {line}/></PatchList></Metadata></Patch>')
    before = own.read_bytes()
    path, out = chel.add(root, {"chel_arenas": True, "chel_builds": True}, str(own))
    assert out == (["chel_arenas"] if clash else []) and chel.SWITCHES["chel_builds"] in on(path)
    assert (chel.SWITCHES["chel_arenas"] in on(path)) is not clash and own.read_bytes() == before


def test_a_patch_file_that_cant_be_read_is_used_as_it_is(root, switches, tmp_path):
    own = tmp_path / "own.xml"
    own.write_text("no xml")
    assert chel.add(root, {"chel_arenas": True}, str(own)) == (str(own), ["chel_arenas"])
    assert chel.add(root, {"chel_arenas": True}, None) == (None, ["chel_arenas"])          # an engine without patches
