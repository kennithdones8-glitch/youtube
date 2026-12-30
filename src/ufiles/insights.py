"""What the channel's own numbers say, the owner's goal, and the posting rhythm. Nothing here is estimated: no data, no answer."""
import json
import re
import time
from datetime import date, timedelta

from . import autopilot, config

OPENINGS = {"A_question": "A question", "B_fact": "An unbelievable fact", "C_reveal": "Mid-scene", "yours": "Your own script"}


def working(st):
    """Average views and share watched of posted videos, by category and by how they open."""
    db = st.db
    stats = {v["id"]: v for v in (db.get("youtube") or {}).get("videos") or []}
    rows = []
    for p in db.q("SELECT p.job_id, p.video_id, t.category FROM posts p JOIN jobs j ON j.id=p.job_id JOIN topics t ON t.id=j.topic_id"):
        if (v := stats.get(p["video_id"])) and v.get("privacy") != "private":  # sent early, nobody can watch it yet
            hook = (st.out(p["job_id"], "script") or {}).get("hook_style")
            rows.append({"category": p["category"], "opening": OPENINGS.get(hook), "views": v["views"], "watched": v["watched_pct"]})

    def group(key):
        out = []
        for name in {r[key] for r in rows if r[key]}:
            mine = [r for r in rows if r[key] == name]
            seen = [r["watched"] for r in mine if r["watched"] is not None]
            out.append({"name": name, "videos": len(mine), "views": round(sum(r["views"] for r in mine) / len(mine)), "watched": round(sum(seen) / len(seen)) if seen else None})
        return sorted(out, key=lambda x: -x["views"])
    return {"category": group("category"), "opening": group("opening"), "videos": len(rows)}


def history(db, days=90):
    """Subscribers by day, and views by day for each video, from every refresh so far."""
    since = (date.today() - timedelta(days=days)).isoformat()
    subs, videos = [], {}
    for r in db.q("SELECT video_id, day, metric, value FROM analytics WHERE day>=? AND ((video_id='channel' AND metric='subs') OR (video_id<>'channel' AND metric='views')) ORDER BY day", since):
        (subs if r["video_id"] == "channel" else videos.setdefault(r["video_id"], [])).append([r["day"], r["value"]])
    return {"subs": subs, "videos": videos}


def set_goal(db, b):
    if not b.get("target"):
        return db.set("goal", None)
    target, metric = b["target"], b.get("metric")
    if isinstance(target, bool) or not isinstance(target, int) or not 0 < target <= 10**10 or metric not in ("subs", "views"):
        raise ValueError("Give the goal a whole number of subscribers or views")
    by = b.get("by") or None
    if by:
        date.fromisoformat(by)
    db.set("goal", {"metric": metric, "target": target, "by": by, "set": time.time()})


def set_rhythm(st, b):
    """Posting days and time, kept in config.json with the owner's other settings."""
    days, at = b.get("days"), str(b.get("time") or "")
    if not isinstance(days, list) or not days or any(d not in autopilot.DAYS for d in days):
        raise ValueError("Choose at least one posting day")
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", at):
        raise ValueError("Choose a posting time")
    save_settings(st, {"post_days": [d for d in autopilot.DAYS if d in days], "post_time": at})


def save_settings(st, new, why=""):
    """Kept in config.json with the owner's other settings. One at a time, so two changes never undo each other."""
    import fcntl
    from . import advice
    advice.note(st.db, st.cfg, new, why)
    f = config.settings_file()
    with open(f.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        own = json.loads(f.read_text()) if f.exists() else {}
        tmp = f.with_suffix(".part")
        tmp.write_text(json.dumps({**own, **new}, indent=1) + "\n")
        tmp.replace(f)
    st.cfg.update(new)
