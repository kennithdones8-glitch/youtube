"""Link to the owner's YouTube channel. It reads the numbers and adds videos that the owner approved; Google does not let this sign-in edit or delete.

Posting is off until the owner turns it on, and only approved videos are ever sent.

The sign-in lives in data/private/ (readable only by this computer user, never in git) and is never written to a log.
"""
import base64
import contextvars
import hashlib
import json
import os
import secrets
import threading
import time
import urllib.parse
import webbrowser
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from . import config, net

SCOPES = "https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/yt-analytics.readonly"
API, STATS, TOKEN = "https://youtube.googleapis.com/youtube/v3/", "https://youtubeanalytics.googleapis.com/v2/reports", "https://oauth2.googleapis.com/token"


def _file(name):
    return config.DATA / "private" / name


def _save(name, value):
    p = _file(name)
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = p.with_suffix(".part")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(value, f)
    os.replace(tmp, p)


def _load(name):
    p = _file(name)
    if name == "youtube_client.json" and config.here() and not p.exists():
        p = config.BASE / "private" / name  # one Google key file serves every channel; each still signs in to its own account
    return json.loads(p.read_text()) if p.exists() else None


def has_client():
    return bool(_load("youtube_client.json"))


def connected():
    return _file("youtube_token.json").exists()


def can_post():
    return "youtube.upload" in (_load("youtube_token.json") or {}).get("scope", "")


def paste_client(cid, secret):
    """For when Google's download button does not work: the two codes, copied by the owner into the studio on this computer."""
    cid, secret = cid.strip(), secret.strip()
    if not cid.endswith(".apps.googleusercontent.com") or " " in cid:
        raise ValueError("The client ID should end in .apps.googleusercontent.com. Copy it again.")
    if len(secret) < 10 or " " in secret or "*" in secret or "•" in secret:
        raise ValueError("The client secret looks incomplete. Copy it with Google's copy button.")
    _save("youtube_client.json", {"client_id": cid, "client_secret": secret})


def find_client():
    """Pick up the key file that Google lets the owner download, from the Downloads folder."""
    found = sorted(Path.home().joinpath("Downloads").glob("client_secret*.json"), key=lambda p: p.stat().st_mtime)
    if found:
        add_client(found[-1])
    elif not _load("youtube_client.json"):
        raise ValueError("There is no Google key file in Downloads. Paste the client ID and client secret instead.")


def access(db):
    c, t = _load("youtube_client.json"), _load("youtube_token.json")
    if not (c and t):
        raise ValueError("YouTube is not connected")
    return net.google(db, TOKEN, "YouTube sign-in", form={**c, "refresh_token": t["refresh_token"], "grant_type": "refresh_token"})["access_token"]


def post(db, jid, path, title, description, tags, at, kids, category="27", ai=None):
    """Upload one approved video. YouTube keeps it private until `at`, then makes it public. Returns the video's id."""
    clean = lambda s: s.replace("<", "").replace(">", "")  # noqa: E731  YouTube refuses these two characters
    meta = {"snippet": {"title": clean(title)[:100], "description": clean(description).encode()[:4900].decode("utf-8", "ignore"), "tags": tags[:15], "categoryId": category, "defaultLanguage": "en"},
            "status": {"privacyStatus": "private", "publishAt": datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "selfDeclaredMadeForKids": bool(kids)}}
    if ai is not None:  # the owner's answer to "altered or synthetic content", asked only about scenes that look real
        meta["status"]["containsSyntheticMedia"] = bool(ai)
    name = f"upload_{jid}.json"
    r = net.upload(db, access(db), path, meta, (_load(name) or {}).get("session"), lambda s: _save(name, {"session": s}))
    if not r.get("id"):
        raise ValueError("YouTube did not confirm the upload")
    return r["id"]


def posted_ok(jid):
    _file(f"upload_{jid}.json").unlink(missing_ok=True)


def add_client(path):
    add_client_text(open(path).read())


def add_client_text(text):
    try:
        d = json.loads(text)["installed"]
        good = bool(d["client_id"])
    except (ValueError, KeyError, TypeError):
        good = False
    if not good:
        raise ValueError('Wrong file. In Google Cloud, create an OAuth client of the type "Desktop app" and download its JSON.')
    _save("youtube_client.json", {k: d.get(k, "") for k in ("client_id", "client_secret")})


def connect(db, opener=webbrowser.open, wait=300):
    """Opens Google's own sign-in page; the answer comes back to this computer only."""
    c = _load("youtube_client.json")
    if not c:
        raise ValueError("Add your Google client file first: ufiles youtube connect PATH_TO_FILE")
    verifier, state, got = secrets.token_urlsafe(64), secrets.token_urlsafe(24), {}

    class Back(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
            ok = secrets.compare_digest(q.get("state", ""), state)
            if ok:
                got.update(q)
            body = b"Connected. You can close this tab." if ok and q.get("code") else b"Not connected. Go back to the studio and try again."
            self.send_response(200 if ok else 400)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(body)

    s = HTTPServer(("127.0.0.1", 0), Back)
    s.timeout = 1
    back = f"http://127.0.0.1:{s.server_port}"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    opener("https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({"client_id": c["client_id"], "redirect_uri": back, "response_type": "code", "scope": SCOPES,
           "state": state, "code_challenge": challenge, "code_challenge_method": "S256", "access_type": "offline", "prompt": "consent"}))
    end = time.time() + wait
    try:
        while not got and time.time() < end:
            s.handle_request()
    finally:
        s.server_close()
    if not got.get("code"):
        raise ValueError("Google sign-in was not finished")
    t = net.google(db, TOKEN, "YouTube sign-in", form={**c, "code": got["code"], "code_verifier": verifier, "redirect_uri": back, "grant_type": "authorization_code"})
    if not t.get("refresh_token"):
        raise ValueError("Google did not give lasting access. Try connecting again.")
    _save("youtube_token.json", {"refresh_token": t["refresh_token"], "scope": t.get("scope", "")})
    db.set("youtube_error", None)
    db.log("YouTube connected" + (", may add videos" if can_post() else ", numbers only"))


_signing_in = threading.Lock()


def connecting():
    return _signing_in.locked()


def connect_soon(db):
    """Sign in without holding up the dashboard. The outcome shows on the Analytics page."""
    if not has_client():
        raise ValueError("Add your Google client file first")
    if not _signing_in.acquire(blocking=False):
        raise ValueError("A sign-in is already open. Finish it in the Google tab.")

    def go():
        try:
            db.set("youtube_error", None)
            connect(db)
            sync(db)
        except Exception as e:  # shown to the owner instead of vanishing in a thread
            db.set("youtube_error", str(e) or type(e).__name__)
        finally:
            _signing_in.release()
    threading.Thread(target=contextvars.copy_context().run, args=(go,), daemon=True).start()


def disconnect(db):
    _file("youtube_token.json").unlink(missing_ok=True)
    db.set("youtube_error", None)
    db.log("YouTube disconnected on this computer. To remove it at Google too: myaccount.google.com/connections")


def sync(db):
    """Fetch the channel's real numbers. On any failure the last good numbers stay, with their time."""
    try:
        key = access(db)

        def ask(base, purpose, **q):
            return net.google(db, base + "?" + urllib.parse.urlencode(q), purpose, token=key)

        ch = (ask(API + "channels", "YouTube channel", part="snippet,statistics,contentDetails", mine="true").get("items") or [None])[0]
        if not ch:
            raise ValueError("This Google account has no YouTube channel")
        n = ch["statistics"]
        ups = ask(API + "playlistItems", "YouTube videos", part="contentDetails", maxResults=50, playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"]).get("items", []) if int(n.get("videoCount", 0)) else []
        ids = [u["contentDetails"]["videoId"] for u in ups]
        items = ask(API + "videos", "YouTube videos", part="snippet,statistics,status", id=",".join(ids)).get("items", []) if ids else []
        today = date.today()
        base = dict(ids="channel==MINE", endDate=today.isoformat())
        first = (today - timedelta(days=27)).isoformat()
        days = {r[0]: r[1] for r in ask(STATS, "YouTube statistics", **base, startDate=first, dimensions="day", metrics="views", sort="day").get("rows") or []}
        deep = {r[0]: r[1:] for r in ask(STATS, "YouTube statistics", **base, startDate="2020-01-01", dimensions="video", metrics="averageViewPercentage,averageViewDuration,subscribersGained,engagedViews", sort="-engagedViews", maxResults=200).get("rows") or []} if ids else {}
        kinds = {}
        try:  # Shorts and longer videos are counted apart towards being paid
            for days_, name in ((89, "engagedViews"), (364, "estimatedMinutesWatched")):
                kinds[name] = {str(r[0]).lower().replace("_", ""): r[1] for r in ask(STATS, "YouTube statistics", ids="channel==MINE", startDate=(today - timedelta(days=days_)).isoformat(), endDate=today.isoformat(), dimensions="creatorContentType", metrics=name).get("rows") or []}
        except (ValueError, KeyError, IndexError, net.Offline) as e:
            kinds = None
            db.log(f"YouTube did not split the numbers by kind of video: {e}", level="warn")
        videos = []
        for v in items:
            d = deep.get(v["id"], [None] * 4)
            videos.append({"id": v["id"], "title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"], "privacy": v.get("status", {}).get("privacyStatus"), "views": int(v["statistics"].get("viewCount", 0)), "likes": int(v["statistics"]["likeCount"]) if "likeCount" in v["statistics"] else None,
                           "watched_pct": d[0], "watched_sec": d[1], "subs": d[2], "engaged": d[3]})
        snap = {"channel": ch["snippet"]["title"], "subs": None if n.get("hiddenSubscriberCount") else int(n.get("subscriberCount", 0)), "views": int(n.get("viewCount", 0)), "count": int(n.get("videoCount", 0)),
                "days": sorted(days.items()), "views28": sum(days.values()), "videos": videos, "synced": time.time(),
                "shorts90": int(kinds["engagedViews"].get("shorts", 0)) if kinds else None, "hours365": round(kinds["estimatedMinutesWatched"].get("videoondemand", 0) / 60) if kinds else None}
        for k in ("subs", "views"):
            if snap[k] is not None:
                db.run("INSERT OR REPLACE INTO analytics VALUES('channel',?,?,?)", today.isoformat(), k, snap[k])
        for v in videos:
            for k in ("views", "likes", "watched_pct", "subs", "engaged"):
                if v[k] is not None:
                    db.run("INSERT OR REPLACE INTO analytics VALUES(?,?,?,?)", v["id"], today.isoformat(), k, v[k])
        db.set("youtube", snap)
        db.set("youtube_error", None)
        return snap
    except (ValueError, KeyError, net.Offline) as e:
        why = "Google no longer accepts the saved sign-in. Connect again." if "invalid_grant" in str(e) else str(e) or type(e).__name__
        db.set("youtube_error", why)
        db.set("youtube_tried", time.time())
        raise ValueError(why) from None


def due(db, hours=3):
    s = db.get("youtube") or {}
    return connected() and time.time() - max(s.get("synced", 0), db.get("youtube_tried", 0) or 0) > hours * 3600
