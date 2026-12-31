import os

from icehouse import __file__ as here

WEB = os.path.join(os.path.dirname(here), "web")


def test_play_nhl_24_is_the_only_play_button():
    """As in Faceoff and Overtime: one button, top right, on every tab. It signs in by itself when it can."""
    with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
        page = f.read()
    with open(os.path.join(WEB, "app.js"), encoding="utf-8") as f:
        script = f.read()
    head = page[page.index("<header"):page.index("</header>")]
    assert head.count('id="play"') == 1 == page.count('class="play"')
    assert script.count("call('play'") == 1 and "play_online" not in script and "Play online" not in script
