"""ICEHOUSE: a launcher for NHL 24 on PC."""
import os
import sys

__version__ = "0.1.1"
TITLE_IDS = {"CUSA37933": "US", "CUSA37934": "EU"}
WANTED = (1, 60)                    # the game version that rosters and lines are made for


def home():
    """The launcher's folder (game, engines, backups, logs): next to NHL 24 Icehouse.exe; from source ICEHOUSE_HOME or run/."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.abspath(os.environ.get("ICEHOUSE_HOME")
                           or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "run"))
