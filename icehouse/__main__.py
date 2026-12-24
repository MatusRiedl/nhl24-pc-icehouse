"""Open the ICEHOUSE window."""
import os
import sys
import time

from . import __version__, guard, home, update
from .api import Api

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
LARGEST, SHARE, MIN_SIZE, USUAL = (1760, 1100), (0.9, 0.94), (940, 640), (1080, 780)
TITLE_BAR = 0x0D0706                # #06070D as Windows writes it (blue, green, red)
WEBVIEW2 = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"


def message(text):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, "ICEHOUSE", 0x30 | 0x10000)
    else:
        print(text)


def only_one(folder):
    """False when a launcher for this folder is open already. The mutex goes with this process."""
    if os.name != "nt":
        return True
    import ctypes
    import hashlib
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    name = hashlib.sha256(os.path.normcase(os.path.realpath(folder)).encode("utf-8", "replace")).hexdigest()[:24]
    k32.CloseHandle.argtypes = (ctypes.c_void_p,)
    end = time.monotonic() + (30 if os.environ.pop(update.AGAIN, None) else 0)     # the launcher that started us is closing
    while True:
        handle = k32.CreateMutexW(None, False, ctypes.c_wchar_p("Local\\ICEHOUSE-" + name))
        if ctypes.get_last_error() != 183:                     # ERROR_ALREADY_EXISTS
            return True
        k32.CloseHandle(handle)
        if time.monotonic() >= end:
            return False
        time.sleep(0.3)


def webview2_installed():
    if os.name != "nt":
        return True
    import winreg
    client = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\WOW6432Node\\" + client),
                      (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\" + client), (winreg.HKEY_CURRENT_USER, "SOFTWARE\\" + client)):
        try:
            with winreg.OpenKey(root, key) as k:
                if winreg.QueryValueEx(k, "pv")[0] not in ("", "0.0.0.0"):
                    return True
        except OSError:
            continue
    return False


def dark_title_bar(window):
    try:
        import ctypes
        hwnd = window.native.Handle.ToInt64()
        for what, value in ((20, 1), (35, TITLE_BAR)):         # dark mode; the caption's colour (Windows 11)
            v = ctypes.c_int(value)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, what, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:
        pass


def fit(area):
    """The screen's free area (x, y, width, height) -> the window's width, height, x, y."""
    ax, ay, aw, ah = area
    w = max(MIN_SIZE[0], min(LARGEST[0], max(min(USUAL[0], aw), int(aw * SHARE[0]))))
    h = max(MIN_SIZE[1], min(LARGEST[1], max(min(USUAL[1], ah), int(ah * SHARE[1]))))
    return w, h, ax + max(0, (aw - w) // 2), ay + max(0, (ah - h) // 2)


def window_box(webview):
    try:
        screens = list(webview.screens)
        s = next((x for x in screens if x.x == 0 and x.y == 0), screens[0])
        f = getattr(s, "frame", None)
        return fit((int(f.X), int(f.Y), int(f.Width), int(f.Height)) if f is not None
                   else (int(s.x), int(s.y), int(s.width), int(s.height) - 80))
    except Exception:
        return (*USUAL, None, None)


def main():
    folder = home()
    try:
        os.makedirs(folder, exist_ok=True)
        probe = os.path.join(folder, f".write-test-{os.getpid()}")
        open(probe, "w").close()
        os.remove(probe)
    except OSError:
        message(f"ICEHOUSE can't write to its folder:\n{folder}\n\nMove it to a normal folder, such as D:\\Games\\ICEHOUSE.")
        return 1
    if not only_one(folder):
        message("ICEHOUSE is open already.")
        return 0
    if not webview2_installed():
        message(f"ICEHOUSE needs Microsoft's WebView2 Runtime, which this PC does not have.\n\nInstall it from {WEBVIEW2} "
                "and start ICEHOUSE again.")
        return 1
    again = guard.prepare()
    import webview

    api = Api(folder)
    w, h, x, y = window_box(webview)
    window = webview.create_window(f"NHL 24 Icehouse {__version__}", os.path.join(WEB, "index.html"), js_api=api, width=w, height=h,
                                   x=x, y=y, min_size=MIN_SIZE, background_color="#06070D")
    api._window = window
    window.events.shown += lambda: dark_title_bar(window)
    window.events.closing += api._may_close
    api._startup()
    guard.Guard(api, again, message).start()
    webview.start(debug=bool(os.environ.get("ICEHOUSE_DEBUG")), private_mode=True)
    api._finish()
    return 0


if __name__ == "__main__":
    sys.exit(main())
