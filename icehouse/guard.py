"""The window must not stay blank. RivaTuner Statistics Server (RTSS, often with MSI Afterburner) can crash WebView2's
browser process soon after the start; the window then shows only its colour. With --in-process-gpu that did not happen
(found and measured in Faceoff). So: that switch from the start when RTSS runs, and one restart with it when the page is
not there. After that the player gets a message. Never while the game runs or something is being written."""
import os
import sys
import threading
import time

from . import launch, update

TRY, OFF, SWITCHES = "ICEHOUSE_TRY", "ICEHOUSE_NO_GUARD", "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"
RTSS = {"rtss.exe", "rtsshooksloader64.exe", "rtsshooksloader.exe"}
BROWSER = "msedgewebview2.exe"
FIRST_S, LOOK_S, MISSES = 60, 2, 3
TEXT = ("ICEHOUSE's window did not draw.\n\nAn overlay program can cause this (an FPS counter, RivaTuner Statistics Server, a "
        "screen recorder). Close it, or set its detection level for msedgewebview2.exe to None, then start ICEHOUSE again.")


def prepare():
    """Before the window is made. True when this is already the second try."""
    again = bool(os.environ.pop(TRY, None))
    if again or RTSS & {name for name, _ in launch.processes() or ()}:
        os.environ[SWITCHES] = " ".join(filter(None, (os.environ.get(SWITCHES), "--in-process-gpu")))
    return again


def gone(seconds, asked, misses):
    """The page never asked for anything, or its browser process is not there any more."""
    return misses >= MISSES if asked else seconds > FIRST_S


class Guard:
    def __init__(self, api, again, message):
        self.api, self.again, self.message = api, again, message

    def start(self):
        if not os.environ.get(OFF):
            threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        begun, misses = time.monotonic(), 0
        while not self.api._closed.wait(LOOK_S):
            there = any(name == BROWSER and parent == os.getpid() for name, parent in launch.processes() or ((BROWSER, os.getpid()),))
            misses = 0 if there else misses + 1
            if gone(time.monotonic() - begun, self.api._asked, misses) and not self.api._closed.is_set() and self.api._idle():
                return self.act()

    def act(self):
        if self.again:
            self.message(TEXT)
        else:
            command = [update.me()] if update.packed() else [sys.executable, "-m", "icehouse"]
            update.start_again(command, os.getcwd() if not update.packed() else os.path.dirname(update.me()), **{TRY: "1"})
        self.api._leave()
