"""The only door to the internet. Fixed list of free research hosts, every request logged, polite by default."""
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config

HOSTS = {"www.ebi.ac.uk": "Europe PMC (open research papers)", "en.wikipedia.org": "Wikipedia", "nominatim.openstreetmap.org": "OpenStreetMap place lookup"}
GOOGLE = {"oauth2.googleapis.com", "youtube.googleapis.com", "youtubeanalytics.googleapis.com"}  # used only after the owner connects a channel
AGENT = "UnknownFilesResearch/0.1 (local educational research tool)"
_last = {}


class Offline(RuntimeError):
    pass


def get(db, url, purpose, extra_hosts=()):
    host = urllib.parse.urlsplit(url).hostname or ""
    if not url.startswith("https://") or (host not in HOSTS and host not in extra_hosts):
        raise PermissionError(f"Network access to {host!r} is not on the approved list")
    cache = config.DATA / "cache" / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".txt")
    if cache.exists():
        return cache.read_text()
    for attempt in range(3):
        time.sleep(max(0, 1.1 - (time.time() - _last.get(host, 0))))
        _last[host] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=40) as r:
                body = r.read(8_000_000).decode("utf-8", "replace")
            db.run("INSERT INTO network(ts,host,purpose,status,bytes) VALUES(?,?,?,?,?)", time.time(), host, purpose, "ok", len(body))
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(body)
            return body
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            if e.code in (400, 403, 404, 429):  # told no, or told to slow down: respect it
                break
        except OSError as e:
            err = str(e)
        time.sleep(2 ** attempt)
    db.run("INSERT INTO network(ts,host,purpose,status,bytes) VALUES(?,?,?,?,?)", time.time(), host, purpose, err, 0)
    raise Offline(f"{host}: {err}")


def google(db, url, purpose, token=None, form=None):
    """Talk to the owner's own YouTube account. Never cached; only the host and result are logged, never the address or the keys."""
    host = urllib.parse.urlsplit(url).hostname or ""
    if not url.startswith("https://") or host not in GOOGLE:
        raise PermissionError(f"Network access to {host!r} is not on the approved list")
    if form and host != "oauth2.googleapis.com":
        raise PermissionError("The YouTube link is read-only")
    r = urllib.request.Request(url, data=urllib.parse.urlencode(form).encode() if form else None, headers={"User-Agent": AGENT, **({"Authorization": "Bearer " + token} if token else {})})
    status, size = "ok", 0
    try:
        with urllib.request.urlopen(r, timeout=40) as f:
            body = f.read(8_000_000)
        size = len(body)
        return json.loads(body)
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read(20_000)).get("error")
            why = err if isinstance(err, str) else (err.get("errors") or [{}])[0].get("reason") or err.get("status")
        except (ValueError, AttributeError):
            why = ""
        status = f"HTTP {e.code} {why or ''}".strip()
    except OSError as e:
        status = type(e).__name__
    finally:
        db.run("INSERT INTO network(ts,host,purpose,status,bytes) VALUES(?,?,?,?,?)", time.time(), host, purpose, status, size)
    raise Offline(f"{host}: {status}")


def get_json(db, url, purpose):
    return json.loads(get(db, url, purpose))
