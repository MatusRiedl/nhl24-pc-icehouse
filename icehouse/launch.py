"""Start the chosen engine, watch it, and know whether any engine runs (nothing is written while one does)."""
import os
import re
import shutil
import subprocess
import threading
import time

from . import config, engines

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LOG, LOG_PREVIOUS = "last-run.log", "previous-run.log"
PRIORITY = {"higher": 0x8000, "high": 0x80}      # Windows' ABOVE_NORMAL and HIGH priority classes
RUNS, CRASHES, KEPT = 30, 5, 6                   # runs on the list, logs kept of runs that ended with an error, and logs kept of any run
DRIVERS = ("nvlddmkm", "amdkmdag", "amdwddmg", "igfxnd", "Display")      # who writes graphics driver errors to Windows' System log


def processes():
    """[(exe name in lower case, parent process id)] of every process; None when Windows does not say."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", wintypes.WCHAR * 260)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    k32.Process32FirstW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
    k32.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)                # TH32CS_SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value:
        return None
    try:
        e, out = Entry(), []
        e.dwSize = ctypes.sizeof(Entry)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            out.append((e.szExeFile.lower(), int(e.th32ParentProcessID)))
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return out


class Game:
    """The engine that this launcher started. on_end(seconds, exit code) runs on the watching thread."""

    def __init__(self, root, on_end=lambda seconds, code: None):
        self.root, self.on_end = root, on_end
        self.process = None
        self.started = 0.0
        self._ending = None              # the thread that waits for the game and then writes the run down
        self._seen = (0.0, False)

    def mine(self):
        return self.process is not None and self.process.poll() is None

    def elapsed(self):
        return int(time.time() - self.started) if self.mine() else 0

    def other(self):
        """An engine that this launcher did not start runs. Our own children don't count: nhl24.exe also unpacks PKGs."""
        if time.monotonic() - self._seen[0] > 2:
            known = engines.exe_names(self.root)
            self._seen = (time.monotonic(), any(
                name in known and parent != os.getpid() for name, parent in processes() or ()))
        return self._seen[1]

    def start(self, command, env=None, priority="normal"):
        logs = os.path.join(self.root, "logs")
        os.makedirs(logs, exist_ok=True)
        log = os.path.join(logs, LOG)
        if os.path.exists(log):
            keep_run_log(logs, log)
            shutil.move(log, os.path.join(logs, LOG_PREVIOUS))
        with open(log, "wb") as out:
            self.process = subprocess.Popen(command, cwd=os.path.dirname(command[0]), stdin=subprocess.DEVNULL, stdout=out,
                                            stderr=subprocess.STDOUT, env=env,
                                            creationflags=NO_WINDOW | PRIORITY.get(priority, 0))
        self.started = time.time()
        self._ending = threading.Thread(target=self._wait, args=(self.process, self.started), daemon=True)
        self._ending.start()

    def settle(self, seconds=10):
        """Wait until everything after the last run is done (on_end). Nothing to wait for while a game runs."""
        if self._ending and not self.mine():
            self._ending.join(seconds)

    def _wait(self, process, started):
        code = process.wait()
        self._seen = (0.0, False)
        self.on_end(int(time.time() - started), code)


def keep_run_log(logs, log):
    """A copy of the run that is about to be replaced, so an odd ending is not lost (the last KEPT are kept)."""
    try:
        name = time.strftime("run-%Y%m%d-%H%M%S.log", time.localtime(os.path.getmtime(log)))
        shutil.copy2(log, os.path.join(logs, name))
        for old in sorted(n for n in os.listdir(logs) if n.startswith("run-") and n.endswith(".log"))[:-KEPT]:
            os.remove(os.path.join(logs, old))
    except OSError:
        pass


def _driver_events(since):
    """Windows' own list of graphics driver errors from then on, as XML; "" when it does not say."""
    if os.name != "nt":
        return ""
    who = " or ".join(f"@Name='{d}'" for d in DRIVERS)
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(since))
    tool = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wevtutil.exe")
    try:
        return subprocess.run([tool, "qe", "System", f"/q:*[System[Provider[{who}] and (Level=1 or Level=2 or Level=3) and TimeCreated[@SystemTime>='{at}']]]",
                               "/c:50", "/rd:true", "/f:xml"], stdin=subprocess.DEVNULL, capture_output=True, timeout=5,
                              creationflags=NO_WINDOW).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return ""


def driver_error(since):
    """The graphics driver errors since then, such as "nvlddmkm 13, 153", or None. The game can close without an error code after one."""
    found = {}
    for event in re.findall(r"<Event\b.*?</Event>", _driver_events(since), re.S):
        who, number = re.search(r"<Provider Name=['\"]([^'\"]+)", event), re.search(r"<EventID[^>]*>(\d+)<", event)
        if who and number:
            found.setdefault(who[1], set()).add(int(number[1]))
    return "; ".join(f"{who} {', '.join(map(str, sorted(ids)))}" for who, ids in sorted(found.items())) or None


def remember(root, seconds, code, engine=None):
    """The last runs and the play time in all, for the Play tab. A run that ended with an error keeps its log, and so does one in which
    the graphics driver had an error."""
    prefs, run = config.load(root), {"seconds": seconds, "code": code, "ended": int(time.time()), "engine": engine}
    driver = driver_error(time.time() - seconds - 1)
    if driver:
        run["driver"] = driver
    if code or driver:
        logs, name = os.path.join(root, "logs"), time.strftime("crash-%Y%m%d-%H%M%S.log")
        try:
            shutil.copy2(os.path.join(logs, LOG), os.path.join(logs, name))
            run["log"] = name
            for old in sorted(n for n in os.listdir(logs) if n.startswith("crash-") and n.endswith(".log"))[:-CRASHES]:
                os.remove(os.path.join(logs, old))
        except OSError:
            pass
    config.update(root, last_run=run, runs=([run] + runs(prefs))[:RUNS], played=int(prefs.get("played") or 0) + seconds)


def runs(prefs):
    """The newest first. Before this list there was only last_run."""
    found = prefs.get("runs") if isinstance(prefs.get("runs"), list) else [prefs.get("last_run")]
    return [r for r in found if isinstance(r, dict) and "seconds" in r]
