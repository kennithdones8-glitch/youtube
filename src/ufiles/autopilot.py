"""Keeps the channel supplied. It writes scripts and renders approved ones, but a person approves every script and every video.

Approved videos get a slot in the calendar. They are posted for the owner only after the owner connects YouTube and turns posting on.
"""
import re
import time
from datetime import datetime, timedelta

from . import comedy, config, net, planner, youtube

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def counts(db):
    n = lambda s: db.one(f"SELECT count(*) n FROM jobs WHERE {s}")["n"]  # noqa: E731
    ready = n("status='approved' AND id NOT IN (SELECT job_id FROM posts)")
    return {"scripts": n("status='script review'"), "pictures": n("status='picture review'"), "making": n("status IN ('queued','running')"), "review": n("status='awaiting approval'"), "ready": ready}


def wants_more(st):
    c = counts(st.db)
    return c["scripts"] < st.cfg["scripts_ahead"] and sum(c.values()) < st.cfg["stock_target"]


def top_up(st):
    """Start at most one new script. Returns the job id, or None when nothing should be started."""
    db = st.db
    if comedy.on(st.cfg):
        comedy.starters(st)  # stories that came with an update
    if not wants_more(st) or not st.llm.available():
        return None
    last = db.q("SELECT status FROM jobs ORDER BY created DESC LIMIT 3")
    if len(last) == 3 and all(j["status"] == "failed" for j in last):
        rest = db.get("rest_until") or 0
        if rest < time.time() - 60 * 60:  # rest once, then go on: a bad run of ideas ends by itself
            db.set("rest_until", time.time() + 6 * 3600)
            db.log("The last three videos all failed. Autopilot rests for six hours, then goes on.", level="warn")
            return None
        if rest > time.time():
            return None
    mine = planner.next_idea(db)
    if mine:  # what the owner planned comes before anything the studio thinks of
        return planner.start(st, mine["id"], 0)
    if db.one("SELECT count(*) n FROM topics WHERE status IN ('candidate','researched')")["n"] < 20 or comedy.on(st.cfg) and comedy.trends(db, fresh=True):
        from .research import discover
        cat = min(config.CATEGORIES, key=lambda c: db.one("SELECT count(*) n FROM topics WHERE category=?", c)["n"])
        try:
            comedy.ideas(st, cat) if comedy.on(st.cfg) else discover(db, st.llm, cat)
        except Exception as e:  # a bad idea session must not stop production
            db.log(f"Topic search failed: {e}", level="warn")
    t = st.next_topic()
    return st.create(t["id"]) if t else None


def slots(cfg, now, taken=(), n=30):
    """The next posting times, skipping days that already had a post."""
    h, m = map(int, cfg["post_time"].split(":"))
    out, day = [], now
    while len(out) < n:
        at = day.replace(hour=h, minute=m, second=0, microsecond=0)
        if DAYS[at.weekday()] in cfg["post_days"] and at > now and at.date() not in taken:
            out.append(at)
        day += timedelta(days=1)
    return out


def calendar(st, now=None):
    now = now or datetime.now()
    posted = st.db.q("SELECT p.*, t.title FROM posts p JOIN jobs j ON j.id=p.job_id JOIN topics t ON t.id=j.topic_id ORDER BY p.posted DESC")
    ready = st.db.q("SELECT j.id, t.title FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.status='approved' AND j.id NOT IN (SELECT job_id FROM posts) ORDER BY j.created")
    for j in ready:
        s = st.out(j["id"], "script") or {}
        j["title"] = s.get("title") or j["title"]
        j["description"] = st.description(j["id"])
    for p in posted:
        p["title"] = (st.out(p["job_id"], "script") or {}).get("title") or p["title"]
    chosen = planner.dates(st.db)
    busy = {datetime.fromtimestamp(t).date() for t in [p["posted"] for p in posted] + planner.taken(st.db)}
    loose = [j for j in ready if j["id"] not in chosen]
    times = [t.timestamp() for t in slots(st.cfg, now, busy, len(loose) + 1)]  # days the owner did not choose
    up = [{"job": j["id"], "title": j["title"], "description": j["description"], "at": chosen[j["id"]], "chosen": True, "late": chosen[j["id"]] < now.timestamp()} for j in ready if j["id"] in chosen]
    up += [{"job": j["id"], "title": j["title"], "description": j["description"], "at": t, "chosen": False, "late": False} for j, t in zip(loose, times)]
    for u in up:
        u["art"] = planner.art(st, u["job"])
        u["cover"] = (config.DATA / "jobs" / u["job"] / "cover.jpg").exists()
    return {"upcoming": sorted(up, key=lambda x: x["at"]), "next_slot": times[-1],
            "posted": [{"job": p["job_id"], "title": p["title"], "at": p["posted"], "video": p["video_id"], "art": planner.art(st, p["job_id"])} for p in posted]}


def video_id(url):
    m = re.fullmatch(r"(?:https?://)?(?:www\.|m\.)?(?:youtube\.com/(?:shorts/|watch\?v=)|youtu\.be/)([\w-]{11})(?:[?&].*)?", (url or "").strip())
    if not m:
        raise ValueError("That does not look like a YouTube link. It should look like youtube.com/shorts/…")
    return m[1]


def tiktok_link(url):
    m = re.fullmatch(r"(?:https?://)?((?:www\.|vm\.|vt\.|m\.)?tiktok\.com/[\w@./-]{2,120})/?(?:\?\S*)?", url.strip())
    if not m:
        raise ValueError("Paste the link TikTok gives you under Share, Copy link")
    return "https://" + m[1]


def mark_posted(st, jid, url):
    """The first link is where it came out; a link added later is another place, or a second try there."""
    there = "tiktok" if "tiktok." in (url or "") else "youtube"
    home = "tiktok" if comedy.on(st.cfg) else "youtube"
    v = tiktok_link(url) if there == "tiktok" else video_id(url)
    if st.db.one("SELECT 1 FROM posts WHERE job_id=?", jid):
        full = v if there == "tiktok" else "https://www.youtube.com/shorts/" + v
        st.db.run("INSERT OR IGNORE INTO also(job_id,platform,posted,link) VALUES(?,?,?,?)", jid, there, time.time(), full)
        return st.db.log(f"Also posted: {full}", jid)
    if there != home:
        raise ValueError("Paste the link TikTok gives you under Share, Copy link" if home == "tiktok" else "That does not look like a YouTube link. It should look like youtube.com/shorts/…")
    j = st.db.one("SELECT status FROM jobs WHERE id=?", jid)
    if not j or j["status"] != "approved":
        raise ValueError("Only an approved video can be marked as posted")
    st.db.run("INSERT OR REPLACE INTO posts VALUES(?,?,?)", jid, time.time(), v)
    st.db.log(f"Marked as posted: {v if comedy.on(st.cfg) else 'youtube.com/shorts/' + v}", jid)




def set_posting(st, on, kids=None, ai=None):
    if on:
        if not youtube.can_post():
            raise ValueError("Connect YouTube first, and allow it to add videos.")
        if kids not in ("yes", "no"):
            raise ValueError("Answer YouTube's question first: are your videos made for kids?")
    st.db.set("posting", {"on": bool(on), "kids": kids == "yes", **({"ai": ai == "yes"} if ai in ("yes", "no") else {})} if on else None)
    st.db.set("posting_error", None)
    st.db.log("Posting approved videos: " + ("on" if on else "off"))


def _stop(st, why, jid=None):
    st.db.set("posting", None)
    st.db.set("posting_error", why)
    st.db.log(why + " Posting is switched off.", jid, level="error")


def post_next(st, now=None):
    """Send the next approved video when its slot is less than two days away. Returns the video id, or None."""
    db, p, now = st.db, st.db.get("posting"), now or datetime.now()
    if not p or not p["on"] or db.get("paused"):
        return None
    shut = {v["id"]: v for v in (db.get("youtube") or {}).get("videos", []) if v.get("privacy") == "private"}
    synced = (db.get("youtube") or {}).get("synced", 0)
    for old in db.q("SELECT * FROM posts"):
        if old["video_id"] in shut and old["posted"] + 1800 < synced:
            return _stop(st, f"YouTube kept “{shut[old['video_id']]['title']}” private after its posting time. Check it in YouTube Studio.", old["job_id"])
    due = [u for u in calendar(st, now + timedelta(minutes=20))["upcoming"] if not u["late"] and not db.one("SELECT 1 FROM deals WHERE job_id=?", u["job"])]  # a sponsored one needs the paid-promotion label, which only the owner can switch on  # a day the owner chose that has passed waits for a new one: YouTube would show it at once
    if not due or due[0]["at"] - now.timestamp() > 48 * 3600:
        return None
    v = due[0]
    jid = v["job"]
    file = st.folder(jid) / "final.mp4"
    try:
        if not file.exists():
            raise ValueError("The finished video file is missing")
        if db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] != "approved":  # the owner may have just changed their mind
            return None
        s = st.out(jid, "script") or {}
        vid = youtube.post(db, jid, file, v["title"], v["description"], [t.lstrip("#") for t in s.get("hashtags", [])], v["at"], p["kids"], "23" if comedy.on(st.cfg) else "27", p.get("ai"))
    except (ValueError, KeyError, net.Offline) as e:
        db.set("post_wait", time.time() + 900)
        if isinstance(e, net.Offline) and "HTTP" not in str(e):  # no internet: nobody's fault, and nothing was refused
            db.set("posting_error", "The internet is not answering. Posting is tried again every 15 minutes.")
            return None
        n = db.change("post_tries", lambda d: {**(d or {}), jid: (d or {}).get(jid, 0) + 1})[jid]
        db.set("posting_error", f"“{v['title']}” was not posted: {e}")
        db.log(f"Posting failed ({n} of 3): {e}", jid, level="warn")
        if n >= 3:
            st.forget("post_tries", jid)
            _stop(st, f"“{v['title']}” could not be posted after 3 tries: {e}.", jid)
        return None
    db.run("INSERT OR REPLACE INTO posts VALUES(?,?,?)", jid, v["at"], vid)
    youtube.posted_ok(jid)
    db.set("posting_error", None)
    db.log(f"Sent to YouTube. It goes public at {datetime.fromtimestamp(v['at']):%a %d %b %H:%M}: youtube.com/shorts/{vid}", jid)
    return vid
