"""What people did with each video: one row for every reading, on every platform it is on. YouTube's come from its own numbers; TikTok gives small
programs no way in, so the owner types them (or pastes the line TikTok shows). Nothing is estimated: what is not known stays empty.

Videos are compared at the same age, 72 hours after they were posted (docs/STRATEGY.md), because an older video has simply had more time.
"""
import re
import statistics
import time

from . import comedy

AGE = 72  # hours
FIELDS = ("views", "likes", "comments", "shares", "saves", "follows")


def count(v):
    """1250, "1,250", "12.4K" or "1.2M"; None when it was left empty."""
    if v is None or v == "":
        return None
    m = re.fullmatch(r"(\d+(?:[.,]\d+)*)\s*([km]?)", str(v).strip().lower())
    if not m:
        raise ValueError("Write whole numbers, such as 1250 or 12.4K")
    k = {"": 1, "k": 1000, "m": 10**6}[m[2]]
    n = m[1].replace(",", "") if k == 1 or re.fullmatch(r"\d{1,3}(,\d{3})+", m[1]) else m[1].replace(",", ".")
    if k == 1 and "." in n:
        raise ValueError("Write whole numbers, such as 1250 or 12.4K")
    return round(float(n) * k)


def seconds(v):
    """12.5, "12.5s" or "0:12"."""
    if v is None or v == "":
        return None
    v = str(v).strip().lower().rstrip("s").strip()
    m = re.fullmatch(r"(\d+):(\d\d(?:\.\d+)?)", v)
    try:
        return int(m[1]) * 60 + float(m[2]) if m else float(v.replace(",", "."))
    except ValueError:
        raise ValueError("Write the average watch time in seconds, such as 14.5") from None


def outs(db, jid):
    """Everywhere this video is: {platform: (when, link)}, the first time on each."""
    p, out = db.one("SELECT posted, video_id FROM posts WHERE job_id=?", jid), {}
    if p:
        out["tiktok" if "tiktok." in (p["video_id"] or "") else "youtube"] = (p["posted"], p["video_id"])
    for a in db.q("SELECT platform, posted, link FROM also WHERE job_id=? ORDER BY posted", jid):
        out.setdefault(a["platform"], (a["posted"], a["link"]))
    return out


def length(st, jid):
    n = st.out(jid, "narration") or {}
    return n.get("seconds") or (n["shots"][-1]["start"] + n["shots"][-1]["duration"] if n.get("shots") else None)


def add(st, b, now=None):
    """What the owner read in the app for one video."""
    jid, where, now = b.get("job"), b.get("platform") or ("tiktok" if comedy.on(st.cfg) else "youtube"), now or time.time()
    there = outs(st.db, jid)
    if where not in there:
        raise ValueError("Mark this video as posted there first")
    v = {k: count(b.get(k)) for k in FIELDS}
    w, sec = seconds(b.get("watched")), length(st, jid)
    if v["views"] is None:
        raise ValueError("Write at least the views")
    if any((v[k] or 0) > v["views"] for k in ("likes", "saves", "follows")):
        raise ValueError("There cannot be more likes, saves or follows than views. Check the numbers.")
    if w is not None and (w <= 0 or sec and w > sec * 3):
        raise ValueError(f"The average watch time cannot be right: this video is {sec:.0f} seconds long." if sec else "The average watch time cannot be right.")
    put(st.db, jid, where, there[where][0], v, w, "typed", now)


def put(db, jid, where, posted, v, watched, source, now):
    """One reading a day for each video and platform; a newer one on the same day replaces it."""
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    db.run("INSERT OR REPLACE INTO results(job_id,platform,day,hours,views,likes,comments,shares,saves,follows,watched,source,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
           jid, where, day, round((now - posted) / 3600, 1), *[v.get(k) for k in FIELDS], watched, source, now)


def pull(st, now=None):
    """After YouTube's numbers were fetched: keep today's for every video of ours. Returns how many."""
    snap, n = st.db.get("youtube") or {}, 0
    mine = {v["id"]: v for v in snap.get("videos") or [] if v.get("privacy") != "private"}
    for p in st.db.q("SELECT job_id FROM posts UNION SELECT job_id FROM also"):
        at = outs(st.db, p["job_id"]).get("youtube")
        v = at and mine.get(re.split(r"[/=]", at[1] or "")[-1])
        if v:
            put(st.db, p["job_id"], "youtube", at[0], {"views": v["views"], "likes": v.get("likes"), "comments": v.get("comments"), "follows": v.get("subs")}, v.get("watched_sec"), "YouTube", now or snap.get("synced") or time.time())
            n += 1
    return n


def fair(rows):
    """The reading closest to 72 hours, if there is one between two and six days; readings at other ages are not compared."""
    ok = [r for r in rows if 48 <= r["hours"] <= 144]
    return min(ok, key=lambda r: abs(r["hours"] - AGE)) if ok else None


def table(st, now=None):
    """Every posted video, the newest first, once for each platform: its latest numbers, its 72-hour numbers, and whether a reading is due."""
    db, now, out, by = st.db, now or time.time(), [], {}
    for r in db.q("SELECT * FROM results ORDER BY hours"):
        by.setdefault((r["job_id"], r["platform"]), []).append(r)
    spent = {r["job_id"]: r["s"] for r in db.q("SELECT job_id, sum(wall) s FROM stages GROUP BY job_id")}
    for j in db.q("SELECT DISTINCT p.job_id id, t.title, t.category FROM (SELECT job_id FROM posts UNION SELECT job_id FROM also) p JOIN jobs j ON j.id=p.job_id JOIN topics t ON t.id=j.topic_id"):
        sec, title = length(st, j["id"]), (st.out(j["id"], "script") or {}).get("title") or j["title"]
        for where, (at, link) in outs(db, j["id"]).items():
            if at > now:
                continue
            rows = by.get((j["id"], where), [])
            f, age = fair(rows), (now - at) / 3600
            out.append({"job": j["id"], "title": title, "category": j["category"], "platform": where, "posted": at, "link": link, "seconds": sec and round(sec, 1), "made_in": spent.get(j["id"]),
                        "last": rows and reading(rows[-1], sec) or None, "at72": f and reading(f, sec), "due": where == "tiktok" and not f and 60 <= age <= 144})
    return sorted(out, key=lambda x: -x["posted"])


def reading(r, sec):
    v = {k: r[k] for k in (*FIELDS, "watched", "hours", "source")}
    v["share"] = round(100 * r["watched"] / sec, 1) if r["watched"] and sec else None  # part of the video that people watched
    v["per1000"] = round(1000 * r["shares"] / r["views"], 1) if r["shares"] is not None and r["views"] else None  # shares for every 1,000 views
    return v


AIMS = {"tiktok": (("share", "Share watched", "%", 40), ("per1000", "Shares for every 1,000 views", "", 5), ("views", "Views", "", 1000)),  # docs/STRATEGY.md
        "youtube": (("views", "Views", "", 2000), ("share", "Share watched", "%", None))}


def lately(rows, where, n=8):
    """The middle value of the last eight videos beside the eight before, as the strategy asks. None where there is too little."""
    mine, out = [r["at72"] for r in rows if r["platform"] == where and r["at72"]], []
    for key, name, unit, aim in AIMS[where]:
        v = [x[key] for x in mine if x[key] is not None]
        mid = lambda a: round(statistics.median(a), 1) if len(a) >= 4 else None  # noqa: E731
        out.append({"name": name, "unit": unit, "aim": aim, "now": mid(v[:n]), "before": mid(v[n:2 * n]), "videos": len(v[:n])})
    return out


def page(st):
    rows = table(st)
    return {"videos": rows, "lately": {w: lately(rows, w) for w in AIMS if any(r["platform"] == w for r in rows)}}
