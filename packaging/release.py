"""Put one file, NHL-24-Icehouse.exe, on GitHub as release v<version>. GitHub sign-in: the one Git has on this PC, never shown.
    python packaging/release.py draft <exe> <text.md>    make or refresh the draft; the exe is its only file
    python packaging/release.py publish                  only when the repository is public and the draft is right"""
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
from icehouse import __version__  # noqa: E402

API, FILE, TAG = "https://api.github.com/repos/MatusRiedl/nhl24-pc-icehouse", "NHL-24-Icehouse.exe", f"v{__version__}"
said = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n", capture_output=True, text=True, check=True).stdout
KEY = dict(line.split("=", 1) for line in said.splitlines() if "=" in line)["password"]


def call(method, url, data=None, kind="application/json", size=None):
    if isinstance(data, dict):
        data = json.dumps(data).encode()
    head = {"Authorization": f"Bearer {KEY}", "Accept": "application/vnd.github+json", "User-Agent": "release-script", "Content-Type": kind}
    if size:
        head["Content-Length"] = str(size)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, head, method=method), timeout=1800) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {url.split('?')[0]}: {e.code} {e.read()[:300].decode('utf-8', 'replace')}")
    return json.loads(body) if body else None


def git(*args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=True).stdout.strip()


mine = [r for r in call("GET", f"{API}/releases?per_page=30") if r["tag_name"] == TAG]
if any(not r["draft"] for r in mine) or len(mine) > 1:
    sys.exit(f"{TAG} is already published, or has several drafts.")
if sys.argv[1] == "draft":
    exe, text = sys.argv[2:4]
    commit = git("rev-parse", "HEAD")
    if git("status", "--porcelain") or git("rev-parse", "@{upstream}") != commit:
        sys.exit("Commit and push first.")
    with open(text, encoding="utf-8") as f:
        info = {"tag_name": TAG, "target_commitish": commit, "name": f"NHL 24 Icehouse v{__version__}", "body": f.read(), "draft": True, "prerelease": False}
    r = call("PATCH", mine[0]["url"], info) if mine else call("POST", f"{API}/releases", info)
    for a in r["assets"]:
        call("DELETE", a["url"])
    with open(exe, "rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
        f.seek(0)
        call("POST", r["upload_url"].split("{")[0] + "?name=" + FILE, f, "application/octet-stream", os.path.getsize(exe))
    r = call("GET", r["url"])
    print(r["name"], "draft", r["draft"], r["target_commitish"], [(a["name"], a["size"], a["digest"]) for a in r["assets"]])
    if [(a["name"], a["digest"]) for a in r["assets"]] != [(FILE, "sha256:" + sha)]:
        sys.exit("The draft does not have exactly this exe.")
elif sys.argv[1] == "publish":
    if call("GET", API)["private"]:
        sys.exit("The repository is still private.")
    if len(mine) != 1 or [a["name"] for a in mine[0]["assets"]] != [FILE]:
        sys.exit("There is no draft with only the exe.")
    r = call("PATCH", mine[0]["url"], {"draft": False, "make_latest": "true"})
    print(r["html_url"], r["published_at"])
