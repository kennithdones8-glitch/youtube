"""What comes next: the owner's own ideas, their scripts, and the day each video should go out.

A plan row exists for every idea, and for every video whose posting day the owner chose. Autopilot makes dated ideas before
it invents its own. Planning never posts anything.
"""
import json
import math
import re
import time

from . import comedy, config, research, writer

STAGE = {"queued": "making", "running": "making", "paused": "making", "script review": "script", "picture review": "script", "needs voices": "making", "awaiting approval": "review", "approved": "ready", "failed": "failed"}


def _text(v, limit):
    return str(v or "").replace("\r\n", "\n").strip()[:limit]


def _when(v):
    if v in (None, ""):
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 946684800 < v < 4102444800:
        raise ValueError("That is not a usable date")
    return float(v)


def get(db, pid):
    p = db.one("SELECT * FROM plans WHERE id=?", int(pid))
    if not p:
        raise ValueError("That idea no longer exists")
    return p


def save(db, b):
    """Add an idea, or change one. Returns its number."""
    title, cat = _text(b.get("title"), 120), b.get("category")
    if not title:
        raise ValueError("Give the idea a title first")
    if cat not in config.CATEGORIES:
        raise ValueError("Choose a category")
    row, now = (title, cat, _text(b.get("angle"), 600), _text(b.get("draft"), 4000), _text(b.get("notes"), 3000), _when(b.get("at"))), time.time()
    if not b.get("id"):
        return db.run("INSERT INTO plans(title,category,angle,draft,notes,at,created,updated) VALUES(?,?,?,?,?,?,?,?)", *row, now, now)
    if get(db, b["id"])["job_id"]:
        raise ValueError("This idea is already being made. Open the video to change its script or date.")
    db.run("UPDATE plans SET title=?, category=?, angle=?, draft=?, notes=?, at=?, updated=? WHERE id=?", *row, now, int(b["id"]))
    return int(b["id"])


def from_topic(db, tid):
    t = db.one("SELECT * FROM topics WHERE id=?", int(tid))
    if not t:
        raise ValueError("No such topic")
    p = db.one("SELECT id FROM plans WHERE topic_id=? AND job_id IS NULL", t["id"])
    now = time.time()
    return p["id"] if p else db.run("INSERT INTO plans(title,category,angle,draft,topic_id,created,updated) VALUES(?,?,?,'',?,?,?)", t["title"], t["category"], t["angle"] or "", t["id"], now, now)


def remove(db, pid):
    if get(db, pid)["job_id"]:
        raise ValueError("This idea is already being made. Open the video to stop it.")
    db.run("DELETE FROM plans WHERE id=?", int(pid))


def schedule(db, b):
    """Move an idea or a video to another day. No date means: use the next free posting slot when it is ready."""
    at, now = _when(b.get("at")), time.time()
    if b.get("id"):
        get(db, b["id"])
        return db.run("UPDATE plans SET at=?, updated=? WHERE id=?", at, now, int(b["id"]))
    j = db.one("SELECT j.id, j.topic_id, t.title, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.id=?", str(b.get("job")))
    if not j:
        raise ValueError("No such video")
    if db.one("SELECT 1 FROM posts WHERE job_id=?", j["id"]):
        raise ValueError("This video is already posted")
    if db.one("SELECT id FROM plans WHERE job_id=?", j["id"]):
        db.run("UPDATE plans SET at=?, updated=? WHERE job_id=?", at, now, j["id"])
    else:
        db.run("INSERT INTO plans(title,category,angle,draft,at,topic_id,job_id,created,updated) VALUES(?,?,'','',?,?,?,?,?)", j["title"], j["category"], at, j["topic_id"], j["id"], now, now)


def dates(db):
    """Chosen posting time of each video being made, by job."""
    return {p["job_id"]: p["at"] for p in db.q("SELECT job_id, at FROM plans WHERE job_id IS NOT NULL AND at IS NOT NULL")}


def taken(db):
    """Chosen times that automatic slots must leave free."""
    return [p["at"] for p in db.q("SELECT p.at FROM plans p LEFT JOIN jobs j ON j.id=p.job_id WHERE p.at IS NOT NULL AND (j.id IS NULL OR j.status<>'rejected') AND coalesce(p.job_id,'') NOT IN (SELECT job_id FROM posts)")]


def art(st, jid):
    """The worlds a video is staged in, in order, and its own stills once they are rendered."""
    shots = (st.out(jid, "storyboard") or {}).get("shots", [])
    own = {p.stem: f"{p.name}?{int(p.stat().st_mtime)}" for p in (config.DATA / "jobs" / jid / "previews").glob("S*.png")}  # with its time, so a picture that was drawn again is seen
    if comedy.on(st.cfg):  # a face for a close-up, the place for everything else
        return [{"id": s["id"], "world": ("who_" + s["camera"]["on"]) if s["camera"]["kind"] in ("close", "low") else "at_" + s["place"], "still": own.get(s["id"])} for s in shots]
    return [{"id": s["id"], "world": s["template"], "still": own.get(s["id"])} for s in shots]


def items(st):
    """Everything not posted yet: ideas first, then videos in the works."""
    db = st.db
    out = [{"id": p["id"], "job": None, "title": p["title"], "category": p["category"], "angle": p["angle"], "draft": p["draft"], "notes": p["notes"], "at": p["at"], "stage": "idea"}
           for p in db.q("SELECT * FROM plans WHERE job_id IS NULL ORDER BY at IS NULL, at, created")]
    when = dates(db)
    for j in db.q("SELECT j.id, j.status, t.title, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.status NOT IN ('rejected','cancelled') AND j.id NOT IN (SELECT job_id FROM posts) ORDER BY j.created"):
        out.append({"id": None, "job": j["id"], "title": (st.out(j["id"], "script") or {}).get("title") or j["title"], "category": j["category"], "at": when.get(j["id"]), "art": art(st, j["id"]), "stage": STAGE.get(j["status"], "making")})
    return out


# ---------------------------------------------------------------- the owner's own scripts
def lines(draft):
    return [re.sub(r"^\s*(?:\d{1,2}[.)]|[-*•])\s+", "", x).strip() for x in (draft or "").split("\n") if x.strip()]


def _plain(problems):
    """The rules were written for the model; the owner sees "line", not "beat"."""
    return [re.sub(r"\bBeat\b", "Line", x).replace(" with detail already in their facts", "").replace("cites no valid fact id. Every beat", "is not linked to a fact. Every line").replace("beats", "lines").replace("beat ", "line ") for x in problems]


def shape(draft):
    """What can be checked before any research: length, number of lines, the hook, cliches, repeats."""
    if comedy.on(config.load()):
        n = len(draft.split())
        f = comedy.LENGTHS[config.load()["length"]]
        return [] if f["words"][0] <= n <= f["words"][1] else [f"It has {n} words. A story {f['name']} needs {f['words'][0]} to {f['words'][1]}."]
    ls = lines(draft)
    return _plain(writer.problems({"beats": [{"line": x, "fact_ids": [i]} for i, x in enumerate(ls)]}, [{"id": i, "text": x, "quote": ""} for i, x in enumerate(ls)]))


def start(st, pid, priority=5):
    """Turn an idea into a video. Its script, if the owner wrote one, is used word for word."""
    db, p = st.db, get(st.db, pid)
    if p["job_id"]:
        raise ValueError("This idea is already being made")
    if p["draft"] and (bad := shape(p["draft"])):
        raise ValueError("Your script is not ready yet. " + " ".join(bad))
    tid = p["topic_id"]
    if tid:
        db.run("UPDATE topics SET title=?, category=?, angle=? WHERE id=?", p["title"], p["category"], p["angle"], tid)
    else:
        tid = db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES(?,?,?,?,'{}',0,'your idea',?)", p["title"], p["category"], p["angle"], p["title"], time.time())
        db.run("UPDATE plans SET topic_id=? WHERE id=?", tid, p["id"])
    if p["draft"]:
        db.run("UPDATE plans SET own=1 WHERE id=?", p["id"])
    return st.create(tid, priority)  # also ties the plan to the new job


def next_idea(db):
    """The dated idea that is due first and can be made as it stands."""
    return next((p for p in db.q("SELECT * FROM plans WHERE job_id IS NULL AND at IS NOT NULL ORDER BY at") if not (p["draft"] and shape(p["draft"]))), None)


def closest(line, claims):
    """A first guess at the facts behind a line; the owner can correct it."""
    t, n = research.terms(line), research.numbers(line)

    def score(c):
        proof = c["text"] + " " + c["quote"]
        return len(t & research.terms(proof)) + 3 * len(n & research.numbers(proof))
    best = sorted(((score(c), -c["id"]) for c in claims), reverse=True)[:2]
    return [-i for s, i in best if s >= 2]


def own_script(st, jid, claims):
    """The owner's draft as a script, or None. Approval is refused until every line rests on a verified fact."""
    p = st.db.one("SELECT * FROM plans WHERE job_id=? AND own=1", jid)
    if not p or not p["draft"]:
        return None
    tag = re.sub(r"[^A-Za-z0-9]", "", p["title"].title())[:30]
    return {"title": p["title"], "description": p["angle"], "hashtags": [t for t in (tag, "Shorts") if t], "hook_style": "yours", "drafts": 1, "by_owner": True,
            "beats": [{"line": x, "fact_ids": closest(x, claims)} for x in lines(p["draft"])]}


def allowed(st, jid, script):
    """Facts a line may rest on: the verified ones, plus those a hand-directed story already cites."""
    cited = {i for b in script["beats"] for i in b["fact_ids"]}
    tid = st.topic(jid)["id"]
    ok = {c["id"] for c in research.usable(st.db, tid)}
    return [c for c in st.db.q("SELECT id, text, quote, status FROM claims WHERE topic_id=? ORDER BY id", tid) if c["id"] in ok or (c["id"] in cited and c["status"] in ("corroborated", "single"))]


def issues(st, jid):
    s = st.out(jid, "script")
    if comedy.on(st.cfg):
        return comedy.check(s) if s else []
    return _plain(writer.problems(s, allowed(st, jid, s))) if s and s.get("by_owner") else []


def edit_script(st, jid, b):
    """Save the owner's changes. They are always kept; problems are returned, and block approval rather than saving."""
    j = st.db.one("SELECT status FROM jobs WHERE id=?", jid)
    if not j or j["status"] != "script review":
        raise ValueError("A script can be changed only while it is waiting for your OK")
    if comedy.on(st.cfg):
        return comedy.edit(st, jid, b)
    s, board = st.out(jid, "script"), st.out(jid, "storyboard")
    new, title = b.get("beats"), _text(b.get("title"), 100)
    if not title:
        raise ValueError("The video needs a title")
    if not isinstance(new, list) or len(new) != len(s["beats"]) or not all(isinstance(x, dict) for x in new):
        raise ValueError("Each line belongs to one scene, so lines cannot be added or removed here")
    known = {c["id"] for c in allowed(st, jid, s)}
    beats = []
    for x in new:
        line = " ".join(_text(x.get("line"), 400).split())
        if not line:
            raise ValueError("A line is empty. Every scene needs something to say.")
        beats.append({"line": line, "fact_ids": [i for i in x.get("fact_ids") or [] if i in known]})
    s.update(title=title, description=_text(b.get("description"), 1500), beats=beats, by_owner=True)
    for shot, x in zip(board["shots"], beats):
        shot.update(narration=x["line"], subtitle=x["line"], fact_ids=x["fact_ids"])
        if research.flat(shot["emphasis"] or "") not in research.flat(x["line"]):
            shot["emphasis"] = ""
    now = time.time()
    with st.db.tx() as c:
        for name, o in (("script", s), ("storyboard", board)):
            c.execute("UPDATE stages SET output=?, finished=? WHERE job_id=? AND name=?", (json.dumps(o), now, jid, name))
    return issues(st, jid)
