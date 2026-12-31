"""Ice House launcher adapter for a verified session on a configured server."""
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

ID_SERVICE = "https://net.crosscrease.com/v1"


def identity_file():
    """The CrossCrease ID of this Windows user. Every CrossCrease game and launcher uses this one file."""
    folder = os.environ.get("APPDATA") if os.name == "nt" else os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(folder or Path.home() / "AppData" / "Roaming") / "CrossCrease" / "crosscrease-id.json"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def post(url, body, token=None, ca_file=None):
    context = ssl.create_default_context(cafile=str(ca_file) if ca_file else None)
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), _NoRedirect(),
        urllib.request.HTTPSHandler(context=context))
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, json.dumps(body).encode(), headers, method="POST")
    try:
        response = opener.open(request, timeout=5)
    except urllib.error.HTTPError as exc:
        response = exc
    except OSError:
        return 503, {"error": "The configured HTTPS service did not answer."}
    with response:
        try:
            data = response.read(65537)
            if len(data) > 65536:
                raise ValueError
            value = json.loads(data)
            if not isinstance(value, dict):
                raise ValueError
        except (ValueError, OSError):
            return 502, {"error": "Unexpected response from the configured service."}
        return response.code, value


def request(server, session, payload, ca_file=None, transport=post):
    """Send to the configured game server only, refusing session/profile mismatch."""
    try:
        address = str(ipaddress.IPv4Address(server.get("server", "")))
        port = int(server.get("account_port", 10443))
        if not 1 <= port <= 65535:
            raise ValueError
    except (ValueError, TypeError):
        return 400, {"error": "Set up the Ice House server profile first."}
    token = session.get("session_token")
    if (session.get("server") != address or not isinstance(token, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{20,128}", token)):
        return 401, {"error": "Sign in to a verified Ice House account on this server first."}
    return transport(f"https://{address}:{port}/account/v1/crosscrease", payload, token, ca_file)


def link(server, session, identity_file, ca_file=None, transport=post):
    """Get a ticket directly from CrossCrease and redeem it through Ice House."""
    status, state = request(server, session, {"op": "state"}, ca_file, transport)
    account = state.get("account")
    if status != 404 or state.get("notLinked") is not True:
        return status, state
    if not isinstance(account, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", account):
        return 502, {"error": "Ice House returned an invalid account identifier."}
    try:
        with Path(identity_file).open("rb") as file:
            raw = file.read(8193)
        if len(raw) > 8192:
            raise ValueError
        account_file = json.loads(raw)
        identity, secret = account_file["id"], account_file["secret"]
        if not re.fullmatch(r"[0-9a-f]{32}", identity) or not re.fullmatch(r"[0-9a-f]{64}", secret):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        return 401, {"error": "Sign in to CrossCreaseNet on this PC first."}

    fields = {"op": "ticket", "game": "nhl24", "account": account, "rid": secrets.token_hex(16)}
    payload = json.dumps(fields, separators=(",", ":"))
    now = int(time.time())
    signed = "\n".join(("crosscrease-id-v1", str(now), payload)).encode()
    tag = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    status, ticket = transport(ID_SERVICE,
        {"id": identity, "time": now, "payload": payload, "signature": tag})
    if status != 200:
        return status, {"error": "CrossCrease could not issue a link ticket for NHL 24."}
    value = ticket.get("ticket")
    if not isinstance(value, str) or not 1 <= len(value) <= 260:
        return 502, {"error": "CrossCrease returned an invalid link ticket."}
    return request(server, session, {"op": "link", "ticket": value}, ca_file, transport)
