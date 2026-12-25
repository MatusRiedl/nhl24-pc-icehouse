"""A zip for asking for help: versions, settings and the last logs. It is only written to the logs folder; the player looks
at it and sends it. Sign-in tokens and the names of the player, the PC and their folders are taken out of every file. No saves, no game files."""
import json
import os
import platform
import re
import time
import zipfile

TAIL = 60_000_000        # a whole online match: the game writes over 1 MB a minute, and it zips well
# Online sign-in, as the game prints it
SECRETS = ((re.compile(r"\bnhl24_(at|rt|idt|code)_[A-Za-z0-9._~+/=-]+"), r"<sign-in \1>"),
           (re.compile(r"(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 <removed>"),
           (re.compile(r"(?i)(session_?(?:id|key|token)[\"']?\s*[:=]\s*[\"']?)[A-Za-z0-9._~+/=-]{8,}"), r"\1<removed>"))


def scrub(text, folders):
    """Sign-in tokens go first. folders: {token: path}. The longest path goes first, then the user's and the PC's name."""
    for pattern, instead in SECRETS:
        text = pattern.sub(instead, text)
    for token, path in sorted(folders.items(), key=lambda f: -len(f[1] or "")):
        if path and len(path) > 3:
            p = r"[\\/]+".join(map(re.escape, re.split(r"[\\/]+", path.rstrip("\\/"))))
            text = re.sub(p, lambda m, token=token: f"<{token}>", text, flags=re.I)
    text = re.sub(r"(?i)([A-Z]:[\\/]+Users[\\/]+)[^\\/\r\n\"'<>|:*?]+", r"\1<user>", text)
    for token, name in (("user", os.environ.get("USERNAME")), ("PC", os.environ.get("COMPUTERNAME"))):
        if name and len(name) >= 3:
            text = re.sub(r"(?<!\w)" + re.escape(name) + r"(?!\w)", f"<{token}>", text, flags=re.I)
    return text


def tail(path, size=TAIL):
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - size))
            return f.read().decode("utf-8", "replace")
    except OSError:
        return None


def make(root, facts, logs, folders):
    """facts: plain values for report.txt. logs: {name in the zip: path}. Returns the zip's path."""
    os.makedirs(os.path.join(root, "logs"), exist_ok=True)
    path = os.path.join(root, "logs", time.strftime("ICEHOUSE-report %Y-%m-%d %H.%M.%S.zip"))
    folders = {**folders, "home": os.path.expanduser("~")}
    facts = {"time": time.strftime("%Y-%m-%d %H:%M"), "windows": platform.platform(), **facts}
    with zipfile.ZipFile(path + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        # the values are scrubbed before JSON doubles their backslashes
        z.writestr("report.txt", scrub(json.dumps(facts, indent=2, ensure_ascii=False).replace("\\\\", "\\"), folders))
        for name, log in logs.items():
            text = tail(log)
            if text is not None:
                z.writestr(name, scrub(text, folders))
    os.replace(path + ".tmp", path)
    return path
