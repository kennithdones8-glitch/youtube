"""Keeps the channel supplied. It writes scripts and renders approved ones, but a person approves every script and every video.

Nothing here posts. Approved videos get a slot in the calendar; posting is recorded only when the owner says it happened.
"""
import re
import time
from datetime import datetime, timedelta

from . import config, planner

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def counts(db):
    n = lambda s: db.one(f"SELECT count(*) n FROM jobs WHERE {s}")["n"]  # noqa: E731
    ready = n("status='approved' AND id NOT IN (SELECT job_id FROM posts)")
    return {"scripts": n("status='script review'"), "making": n("status IN ('queued','running')"), "review": n("status='awaiting approval'"), "ready": ready}


def wants_more(st):
    c = counts(st.db)
    return c["scripts"] < st.cfg["scripts_ahead"] and sum(c.values()) < st.cfg["stock_target"]


def top_up(st):
    """Start at most one new script. Returns the job id, or None when nothing should be started."""
    db = st.db
    if not wants_more(st) or not st.llm.available():
        return None
    last = db.q("SELECT status FROM jobs ORDER BY created DESC LIMIT 3")
    if len(last) == 3 and all(j["status"] == "failed" for j in last):
        db.set("autopilot", False)
        db.log("Autopilot switched itself off: the last three videos all failed. Look at them, then turn it back on.", level="error")
        return None
    mine = planner.next_idea(db)
    if mine:  # what the owner planned comes before anything the studio thinks of
        return planner.start(st, mine["id"], 0)
    if db.one("SELECT count(*) n FROM topics WHERE status IN ('candidate','researched')")["n"] < 20:
        from .research import discover
        cat = min(config.CATEGORIES, key=lambda c: db.one("SELECT count(*) n FROM topics WHERE category=?", c)["n"])
        try:
            discover(db, st.llm, cat)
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
        j["title"] = (st.out(j["id"], "script") or {}).get("title") or j["title"]
    for p in posted:
        p["title"] = (st.out(p["job_id"], "script") or {}).get("title") or p["title"]
    chosen = planner.dates(st.db)
    busy = {datetime.fromtimestamp(t).date() for t in [p["posted"] for p in posted] + planner.taken(st.db)}
    loose = [j for j in ready if j["id"] not in chosen]
    times = [t.timestamp() for t in slots(st.cfg, now, busy, len(loose) + 1)]  # days the owner did not choose
    up = [{"job": j["id"], "title": j["title"], "at": chosen[j["id"]], "chosen": True, "late": chosen[j["id"]] < now.timestamp()} for j in ready if j["id"] in chosen]
    up += [{"job": j["id"], "title": j["title"], "at": t, "chosen": False, "late": False} for j, t in zip(loose, times)]
    for u in up:  # what the owner pastes into YouTube
        f = config.DATA / "jobs" / u["job"] / "description.txt"
        u["description"] = f.read_text() if f.exists() else None
        u["art"] = planner.art(st, u["job"])
        u["cover"] = f.with_name("cover.jpg").exists()
    return {"upcoming": sorted(up, key=lambda x: x["at"]), "next_slot": times[-1],
            "posted": [{"job": p["job_id"], "title": p["title"], "at": p["posted"], "video": p["video_id"], "art": planner.art(st, p["job_id"])} for p in posted]}


def video_id(url):
    m = re.fullmatch(r"(?:https?://)?(?:www\.|m\.)?(?:youtube\.com/(?:shorts/|watch\?v=)|youtu\.be/)([\w-]{11})(?:[?&].*)?", (url or "").strip())
    if not m:
        raise ValueError("That does not look like a YouTube link. It should look like youtube.com/shorts/…")
    return m[1]


def mark_posted(st, jid, url):
    v = video_id(url)
    j = st.db.one("SELECT status FROM jobs WHERE id=?", jid)
    if not j or j["status"] != "approved":
        raise ValueError("Only an approved video can be marked as posted")
    st.db.run("INSERT OR REPLACE INTO posts VALUES(?,?,?)", jid, time.time(), v)
    st.db.log(f"Marked as posted: youtube.com/shorts/{v}", jid)


