"""Local dashboard. Listens only on this computer; every number shown is read from the studio database or the machine."""
import json
import mimetypes
import os
import re
import shutil
import subprocess
import socketserver
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import psutil

from . import advice, actor, autopilot, channels, checkup, comedy, config, craft, insights, keeper, money, planner, radar, results, trials, youtube
from .pipeline import STAGES

WEB = Path(__file__).parent / "web"
WORLDS = config.ROOT / "assets" / "worlds"
_worker = {"p": None, "w": None}
_started = []  # (what, process) of every program the page has started
_now = threading.Event()  # set to have the caretaker look at once
_model = {"at": 0.0, "up": False}

mimetypes.add_type("audio/flac", ".flac")  # some Macs do not know it, and then the page may not play it


def _dbs(db):
    """The databases of all channels, the first one first: there is one renderer and one writer for all of them."""
    return [s.db for _, s in Handler.hub.all(True)] if Handler.hub else [db]


def worker_alive(db):
    if _worker["p"] and _worker["p"].poll() is None:
        return True
    dbs = _dbs(db)
    return _live(dbs[0].get("worker")) or any(_live(j["worker"]) for d in dbs for j in d.q("SELECT worker FROM jobs WHERE status='running'"))


def _live(w):
    pid, _, born = (w or "0:0").partition(":")
    try:
        return abs(psutil.Process(int(pid)).create_time() - float(born)) < 2
    except (psutil.Error, ValueError):
        return False


def renderer_alive(db):
    if _worker["p"] and _worker["p"].poll() is None:
        return True
    dbs = _dbs(db)
    w = dbs[0].get("writer")
    return _live(dbs[0].get("worker")) or any(j["worker"] != w and _live(j["worker"]) for d in dbs for j in d.q("SELECT worker FROM jobs WHERE status='running'"))


def _start(what, *cmd, channel=""):
    """Start a part of the studio. What it says goes to work.log, so a crash is never silent."""
    f = config.BASE / "work.log"
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.exists() and f.stat().st_size > 3e6:
        f.replace(f.with_name("work.old.log"))
    with f.open("a") as out:
        p = subprocess.Popen([sys.executable, "-m", "ufiles.cli", *cmd], cwd=config.ROOT, env={**os.environ, "UFILES_CHANNEL": channel, "PYTHONUNBUFFERED": "1"}, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    _started.append((what, p))
    return p


def ended(db):
    """Programs that stopped by themselves with an error since the last look: written down with what they said last."""
    for what, p in list(_started):
        code = p.poll()
        if code is None:
            continue
        _started.remove((what, p))
        if code > 0:  # below zero it was stopped from outside, by an update or the caretaker
            f = config.BASE / "work.log"
            said = [x for x in f.read_text(errors="replace")[-4000:].splitlines() if x.strip()] if f.exists() else []
            db.log(f"The {what} stopped by itself: {said[-1] if said else 'it said nothing'}"[:400], level="error")


def start_writer(st):
    """Scripts are written beside the rendering, so neither waits for the other."""
    db = st.db
    if (_worker["w"] and _worker["w"].poll() is None) or _live(_dbs(db)[0].get("writer")) or db.get("paused") or not st.llm.available():
        return
    todo = keeper.ready(db, " AND id NOT IN (SELECT job_id FROM stages WHERE name='storyboard' AND status='done')")
    if todo or (db.get("autopilot") and autopilot.wants_more(st)):
        _worker["w"] = _start("writer", "write")


def start_worker(db, *cmd):
    if cmd or not renderer_alive(db):
        p = _start("topic search" if cmd else "renderer", *(cmd or ("work",)), channel=config.here() if cmd else "")
        if not cmd:
            _worker["p"] = p
            if keeper.MAC:  # the Mac stays awake while there is work, and only then
                keeper.quiet(["caffeinate", "-ims", "-w", str(p.pid)])


def job_view(st, j, full=False):
    db = st.db
    d = config.DATA / "jobs" / j["id"]
    stages = db.q("SELECT name,status,attempts,wall,cpu,error,progress,started,finished FROM stages WHERE job_id=?", j["id"])
    stages.sort(key=lambda s: STAGES.index(s["name"]))
    for s in stages:
        s["progress"] = json.loads(s["progress"]) if s["progress"] else None
    if not full:
        stages = [{k: x for k, x in s.items() if x not in (None, 0, 0.0)} for s in stages]
    script = st.out(j["id"], "script") or {}
    v = {"id": j["id"], "topic": j["title"], "category": j["category"], "status": j["status"], "created": j["created"], "priority": j["priority"], "repairs": j["repairs"], "stages": stages, "title": script.get("title"), "art": planner.art(st, j["id"]),
         "video": (d / "final.mp4").exists(), "cover": (d / "cover.jpg").exists(), "quality": json.loads(j["quality"]) if j["quality"] else None, "previews": [p.name for p in sorted((d / "previews").glob("S*.png"))]}
    if comedy.on(st.cfg) and (full or j["status"] == "picture review") and st.out(j["id"], "narration"):  # what is on the screen, in words, and what the picture check found
        seen = {p["shot"]: p for p in (st.out(j["id"], "previews") or {}).get("previews", [])}
        v["board"] = [{"id": s["id"], "what": comedy.describe(s), "says": s["narration"], "who": "" if s["aside"] else comedy.CAST[s["who"]][3], "kind": s["camera"]["kind"], "light": s["params"].get("light", ""), "two": len(s["cast"]) > 1,
                       "at": s["start"], "trouble": seen.get(s["id"], {}).get("trouble", []), "was": seen.get(s["id"], {}).get("was", [])} for s in st.shots(j["id"])]
        v["lights"] = {"": "Normal", "golden": "Late sun", "gloomy": "Gloomy", "tense": "Dark and tense", "party": "Party"}
    if j["status"] == "script review":
        shots = (st.out(j["id"], "storyboard") or {}).get("shots", [])
        v["lines"] = [s["narration"] for s in shots]
        if comedy.on(st.cfg):  # one picture a line, although a line can be several cuts
            v["lines"], v["who"] = [b["line"] for b in script.get("beats", [])], ["" if b["aside"] else b["name"] for b in script.get("beats", [])]
            first = {s["line"]: i for i, s in reversed(list(enumerate(shots)))}
            v["pics"] = [first.get(i, 0) for i in range(len(v["lines"]))]
        v["issues"] = planner.issues(st, j["id"])
        v["craft"], v["send"] = craft.notes(st, j["id"]), (db.get("send") or {}).get(j["id"]) or script.get("send") or ""
        if full and script:
            v["facts"] = [c["id"] for c in planner.allowed(st, j["id"], script)]
    if full:
        v.update(notes=(db.one("SELECT notes FROM plans WHERE job_id=?", j["id"]) or {}).get("notes"), at=planner.dates(db).get(j["id"]), posted=db.one("SELECT posted at, video_id video FROM posts WHERE job_id=?", j["id"]), also=db.q("SELECT platform, link, posted at FROM also WHERE job_id=? ORDER BY id", j["id"]), script=script, storyboard=(st.out(j["id"], "narration") or st.out(j["id"], "storyboard") or {}).get("shots"), claims=claims(db, j["topic_id"]),
                 description=st.description(j["id"]) if (d / "description.txt").exists() else None,
                 logs=db.q("SELECT ts,stage,level,message FROM logs WHERE job_id=? ORDER BY id DESC LIMIT 60", j["id"]), reviews=db.q("SELECT * FROM reviews WHERE job_id=? ORDER BY id DESC", j["id"]))
    return v


def worlds():
    """Every 3D set, with the words that call for it and the colour of its light."""
    f = WORLDS / "tints.json"
    tints = json.loads(f.read_text()) if f.exists() else {}
    out = [{"name": k, "shows": v["shows"], "words": v["keywords"], "tint": tints.get(k, "#3a2a16")} for k, v in config.CATALOG["templates"].items() if (WORLDS / f"{k}.jpg").exists()]
    out += [{"name": "at_" + k, "title": k.replace("_", " ").capitalize(), "shows": v, "words": comedy.WHERE[k], "tint": "#2c4a45", "comedy": True} for k, v in comedy.PLACES.items()]
    return out + [{"name": "who_" + k, "title": v[3], "shows": v[4], "words": [], "tint": "#2c4a45", "comedy": True, "person": True} for k, v in comedy.CAST.items()]


def claims(db, topic):
    r = db.q("SELECT c.id,c.text,c.quote,c.status,c.note,c.support,s.title source,s.url,s.year,s.authors FROM claims c JOIN sources s ON s.id=c.source_id WHERE c.topic_id=? ORDER BY CASE c.status WHEN 'corroborated' THEN 0 WHEN 'single' THEN 1 WHEN 'disputed' THEN 2 ELSE 3 END, c.id", topic)
    for c in r:
        c["support"] = json.loads(c["support"] or "[]")
    return r


def model_up(st):
    """Asked at most every 15 seconds: a sleeping model must not slow the page down."""
    if time.time() - _model["at"] > 15:
        _model.update(at=time.time(), up=st.llm.available())
    return _model["up"]


def state(st):
    d = _state(st)
    have = {j["id"] for j in d["jobs"]}
    for x in d["plan"] + d["calendar"]["upcoming"] + d["calendar"]["posted"]:  # the page takes a video's pictures from its job
        if x.get("job") in have:
            x.pop("art", None)
    return d


def _state(st):
    db = st.db
    jobs = [job_view(st, j) for j in db.q("SELECT j.*, t.title, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id ORDER BY j.status IN ('approved','rejected'), j.created DESC LIMIT 200")]
    topics = db.q("SELECT id,title,category,angle,scores,total,status FROM topics ORDER BY total DESC")
    for t in topics:
        t["scores"] = json.loads(t["scores"] or "{}")
    vm, du = psutil.virtual_memory(), shutil.disk_usage(config.ROOT)
    return {"version": keeper.here(), "notes": keeper.notes(st, model_up(st)), "aside": keeper.set_aside(db), "auto_update": bool(db.get("auto_update", True)), "managed": keeper.managed(), "notifies": keeper.MAC, "update": keeper.managed() and (config.BASE / "update" / "want").exists(), "approve_scripts": st.cfg["approve_scripts"], "approve_pictures": st.shows_pictures(), "crisp": st.cfg["crisp"], "edge": bool(st.cfg["edge_light"]),
            "slug": config.here() or "main", "channel": st.cfg["channel"], "tagline": st.cfg["tagline"], "format": st.cfg["format"], "tiktok": db.get("tiktok"), "trends": comedy.trends(db) if comedy.on(st.cfg) else [], "swearing": st.cfg["swearing"] == "loud", "actors": {"on": bool(st.cfg["voice_actors"]), "state": actor.state(st.cfg["voice_engine"]), "light": actor.state("light"), "engine": st.cfg["voice_engine"]} if comedy.on(st.cfg) else None, "words": comedy.LENGTHS[st.cfg["length"]]["words"], "length": st.cfg["length"], "lengths": {k: {"name": v["name"], "why": v["why"]} for k, v in comedy.LENGTHS.items()}, "color": st.cfg["color"], "host": st.cfg["host"], "voice": st.cfg["voice"], "voices": channels.VOICES, "colors": channels.COLORS, "archived": st.cfg["archived"],
            "channels": [channels.brief(k, s) for k, s in Handler.hub.all(True)] if Handler.hub else [], "money": money.page(st), "now": time.time(), "stages": STAGES, "paused": bool(db.get("paused")), "working": worker_alive(db), "jobs": jobs, "topics": topics,
            "autopilot": bool(db.get("autopilot")), "stock": autopilot.counts(db), "calendar": autopilot.calendar(st), "rhythm": {"days": st.cfg["post_days"], "time": st.cfg["post_time"], "stock": st.cfg["stock_target"]},
            "assets": db.q("SELECT * FROM assets"), "network": db.q("SELECT host,purpose,count(*) n,sum(bytes) bytes,max(ts) last,sum(status<>'ok') failed FROM network GROUP BY host,purpose ORDER BY last DESC"),
            "youtube": yt(db), "plan": planner.items(st), "goal": db.get("goal"), "history": insights.history(db), "working_well": insights.working(st), "results": results.page(st), "trials": trials.page(st), "radar": radar.page(st), "advice": advice.page(st), "checkup": checkup.page(st), "cast": checkup.cast(st) if comedy.on(st.cfg) else {}, "categories": config.CATEGORIES,
            "health": {"cpu": psutil.cpu_percent(None), "cores": psutil.cpu_count(), "ram_used": vm.used, "ram": vm.total, "disk_free": du.free, "disk": du.total, "model": model_up(st), "model_name": st.cfg["model"],
                       "voice": (config.MODELS / "kokoro-v1.0.onnx").exists(), "blender": Path(config.blender_python()).exists(), "engine": st.cfg["engine"], "render_width": st.cfg["render_width"], "samples": st.cfg["samples"], "frame_step": st.cfg["frame_step"]}}


def yt(db):
    return {"connected": youtube.connected(), "connecting": youtube.connecting(), "can_post": youtube.can_post(), "posting": bool((db.get("posting") or {}).get("on")), "posting_error": db.get("posting_error"), "error": db.get("youtube_error"), **(db.get("youtube") or {})}


def doing_now(st):
    """The video in hand and how far it is."""
    db = st.db
    j = db.one("SELECT j.id, t.title FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.status='running' ORDER BY j.worker=? LIMIT 1", _dbs(db)[0].get("writer") or "")
    if not j:
        return None
    s = db.one("SELECT name, progress FROM stages WHERE job_id=? AND status='running'", j["id"])
    return {"title": (st.out(j["id"], "script") or {}).get("title") or j["title"], "stage": s and s["name"], "progress": json.loads(s["progress"]) if s and s["progress"] else None}


def summary(st):
    """The short version other dashboards on this computer (Homebase) show. No sign-in details, no file paths."""
    db = st.db
    c, cal, y = autopilot.counts(db), autopilot.calendar(st), yt(db)
    return {"version": 1, "channel": st.cfg["channel"], "autopilot": bool(db.get("autopilot")), "paused": bool(db.get("paused")), "working": worker_alive(db), "now": doing_now(st), "stock": c,
            "next": (cal["upcoming"] or [None])[0], "youtube": {k: y.get(k) for k in ("connected", "error", "subs", "views", "views28", "count", "days", "synced")} | {"top": sorted(y.get("videos") or [], key=lambda v: -v["views"])[:3]}}


def act(st, name, b):
    db = st.db
    if name == "autopilot":
        db.set("autopilot", bool(b.get("on")))
        db.log("Autopilot " + ("on" if b.get("on") else "off"))
        if b.get("on"):
            start_worker(db)
        return {}
    if name == "script":
        st.review_script(b["job"], b["decision"])
        if b["decision"] != "rejected":
            start_worker(db)
        return {}
    if name == "pictures":
        st.review_pictures(b["job"], b["decision"], b.get("changes"))
        if b["decision"] != "rejected":
            start_worker(db)
        return {}
    if name == "cover":
        st.choose_cover(b["job"], str(b.get("shot", "")))
        return {}
    if name == "picture-check":
        insights.save_settings(st, {"approve_pictures": bool(b.get("on"))})
        if not b.get("on"):
            db.run("UPDATE jobs SET status='queued' WHERE status='picture review'")
            _now.set()
        return {}
    if name == "voice-engine":
        if b.get("engine") not in ("mix", "light"):
            raise ValueError("Unknown voices")
        insights.save_settings(st, {"voice_engine": b["engine"]})
        if b["engine"] == "light" and st.voices_arrived():
            start_worker(db)
        return {}
    if name == "posted":
        autopilot.mark_posted(st, b["job"], str(b.get("url", "")))
        return {}
    if name == "taken-back":  # the owner deleted it where it was posted
        st.taken_back(b["job"])
        return {}
    if name == "voices":  # recordings made on another computer, from the Downloads folder
        n = actor.bring_in()
        for slug, s in (Handler.hub.all() if Handler.hub else [(config.here(), st)]):
            with config.use(slug):
                s.voices_arrived()
        start_worker(db)
        return {"brought": n}
    if name == "length":
        if b.get("length") not in comedy.LENGTHS:
            raise ValueError("Choose a length")
        insights.save_settings(st, {"length": b["length"]})
        return {}
    if name == "plan":
        return {"plan": planner.save(db, b)}
    if name == "plan-topic":
        return {"plan": planner.from_topic(db, b["topic"])}
    if name == "plan-remove":
        planner.remove(db, b["id"])
        return {}
    if name == "plan-start":
        jid = planner.start(st, b["id"])
        start_worker(db)
        return {"job": jid}
    if name == "schedule":
        planner.schedule(db, b)
        return {}
    if name == "trend":  # something the owner saw going around: the writer makes stories of it right away
        text = comedy.add_trend(db, b.get("text"))
        if st.llm.available():
            start_worker(db, "discover", "--category", b["category"] if b.get("category") in config.CATEGORIES else config.CATEGORIES[0])
        return {"trend": text, "writing": st.llm.available()}
    if name == "tiktok":
        money.tiktok_numbers(db, b)
        return {}
    if name == "goal":
        insights.set_goal(db, b)
        return {}
    if name == "script-check":  # the owner's choice: read every script first, or only the finished video
        insights.save_settings(st, {"approve_scripts": bool(b.get("on"))})
        db.log("Scripts " + ("wait for your OK" if b.get("on") else "go straight to rendering; finished videos still wait for your OK"))
        if not b.get("on"):
            db.run("UPDATE jobs SET status='queued' WHERE status='script review' AND id NOT IN (SELECT job_id FROM plans WHERE own=1 AND job_id IS NOT NULL)")
            _now.set()
        return {}
    if name == "actors":
        insights.save_settings(st, {"voice_actors": bool(b.get("on"))})
        return {}
    if name == "swearing":  # heard, or covered with a tone; captions have stars either way
        insights.save_settings(st, {"swearing": "loud" if b.get("on") else "bleep"})
        return {}
    if name in ("crisp", "edge"):  # how pictures are made; shots already begun are finished as they were
        insights.save_settings(st, {"crisp": bool(b.get("on"))} if name == "crisp" else {"edge_light": .5 if b.get("on") else 0})
        return {}
    if name == "auto-update":
        db.set("auto_update", bool(b.get("on")))
        return {}
    if name == "update":
        if not keeper.managed():
            raise ValueError("This copy does not update itself")
        if db.get("untested") and keeper.look(db) is None and db.get("untested"):
            raise ValueError("A newer version is there, but it has not passed its tests yet. It is installed as soon as it has.")
        if keeper.update(st, force=True):
            threading.Timer(.5, Handler.server_ref.shutdown).start()
            return {"closing": True}
        raise ValueError("This is the newest version")
    if name == "channel-new":
        return {"channel": channels.create(Handler.hub, b)}
    if name == "channel":
        channels.change(st, b)
        return {}
    if name == "channel-away":
        channels.put_away(Handler.hub, st, b.get("on"))
        return {}
    if name == "money-add":
        money.add(db, b)
        return {}
    if name == "money-remove":
        money.remove(db, b["id"])
        return {}
    if name == "deal":
        return {"deal": money.deal(db, b)}
    if name == "deal-remove":
        money.deal_remove(db, b["id"])
        return {}
    if name == "pay-check":
        money.tick(st, b.get("key"), b.get("on"))
        return {}
    if name == "rhythm":
        insights.set_rhythm(st, b)
        return {}
    if name == "edit-script":
        return {"issues": planner.edit_script(st, b["job"], b)}
    if name == "connect":
        if b.get("client"):
            youtube.add_client_text(str(b["client"]))
        elif b.get("id") or b.get("secret"):
            youtube.paste_client(str(b.get("id", "")), str(b.get("secret", "")))
        else:
            youtube.find_client()
        youtube.connect_soon(db)
        return {}
    if name == "disconnect":
        youtube.disconnect(db)
        db.set("posting", None)
        return {}
    if name == "posting":
        autopilot.set_posting(st, bool(b.get("on")), b.get("kids"), b.get("ai"))
        return {}
    if name == "sync":
        youtube.sync(db)
        results.pull(st)
        return {}
    if name == "checkup":
        checkup.start(st)
        return {}
    if name == "advice":
        advice.take(st, b.get("key"), bool(b.get("on")))
        return {}
    if name == "undo":
        advice.undo(st, b.get("at") or 0)
        return {}
    if name == "offer":
        money.offer(db, b)
        return {}
    if name == "result":
        results.add(st, b)
        return {}
    if name == "trial":
        trials.start(st, b.get("key")) if b.get("on") else trials.end(st, b.get("use"))
        return {}
    if name == "send":
        craft.send(st, b["job"], b.get("text"))
        return {}
    if name == "make":
        mine = None if b.get("topic") else planner.next_idea(db)
        if mine:
            jid = planner.start(st, mine["id"])
            start_worker(db)
            return {"job": jid}
        t = b.get("topic") or (st.next_topic() or {}).get("id")
        if not t:
            raise ValueError("There is nothing to make yet. Plan an idea, or find topics first.")
        jid = st.create(int(t), 5)
        start_worker(db)
        return {"job": jid}
    if name == "discover":
        if b.get("category") not in config.CATEGORIES:
            raise ValueError("Unknown category")
        if not st.llm.available():
            raise ValueError("The writing program is still starting. Try again in a minute.")
        start_worker(db, "discover", "--category", b["category"])
        return {}
    if name in ("pause", "resume"):
        db.set("paused", name == "pause")
        if name == "resume":
            start_worker(db)
        return {}
    if name == "retry":
        st.retry(b["job"])
        start_worker(db)
        return {}
    if name == "review":
        st.review(b["job"], b["decision"], str(b.get("note", ""))[:500])
        if b["decision"] == "revise":
            start_worker(db)
        return {}
    raise ValueError("Unknown action")


class Handler(BaseHTTPRequestHandler):
    st = server_ref = hub = None
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def local(self):  # stops other websites from talking to the dashboard through your browser
        return (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

    def reply(self, data, code=200, kind="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", len(body)), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                     ("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")):
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(body)

    def enter(self, path):
        """/c/NAME/... is about that channel, anything else about the first one. Returns (channel, rest of the path)."""
        m = re.fullmatch(r"/c/([a-z0-9-]+)(/.*)", path)
        slug = m[1] if m and m[1] != "main" else ""
        self.st = self.hub.get(slug) if slug else type(self).st  # set every time: one connection carries requests for several channels
        return slug, m[2] if m else path

    def do_GET(self):
        if not self.local():
            return self.reply({"error": "Local access only"}, 403)
        if self.path == "/api/alive":  # for open.sh and run.sh: answers at once, however busy the studio is
            return self.reply({"studio": True})
        try:
            slug, path = self.enter(unquote(urlsplit(self.path).path))
        except (ValueError, AttributeError):
            return self.reply({"error": "There is no such channel"}, 404)
        with config.use(slug):
            self.show(path)

    def show(self, path):
        if path == "/api/state":
            return self.reply(state(self.st))
        if path == "/api/worlds":
            return self.reply(worlds())
        m = re.fullmatch(r"/worlds/(\w+)\.jpg", path)
        if m:
            return self.file(WORLDS / f"{m[1]}.jpg")
        if path == "/api/money.csv":
            return self.reply(money.as_csv(self.st.db).encode(), kind="text/csv; charset=utf-8")
        if path == "/api/summary":
            return self.reply(summary(self.st))
        m = re.fullmatch(r"/api/job/([\w-]+)", path)
        if m:
            j = self.st.db.one("SELECT j.*, t.title, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.id=?", m[1])
            return self.reply(job_view(self.st, j, True)) if j else self.reply({"error": "No such job"}, 404)
        m = re.fullmatch(r"/api/claims/(\d+)", path)
        if m:
            return self.reply(claims(self.st.db, int(m[1])))
        m = re.fullmatch(r"/media/([\w-]+)/(final\.mp4|cover\.jpg|previews/S\d+[a-z]?\.png)", path)
        if m:
            return self.file(config.DATA / "jobs" / m[1] / m[2])
        m = re.fullmatch(r"/voice/([a-z]+)", path)
        if m and (f := checkup.voice(m[1])):
            return self.file(f)
        m = re.fullmatch(r"/fonts/([\w-]+\.(?:ttf|woff2))", path)
        if m:
            return self.file(config.FONTS / m[1])
        if path in ("/milo.png", "/favicon.ico"):
            return self.file(config.ROOT / "assets" / "channel" / "logo.png")
        if path in ("/", "/app.js", "/app.css"):
            return self.file(WEB / (path[1:] or "index.html"))
        self.reply({"error": "Not found"}, 404)

    def file(self, p):
        if not p.is_file():
            return self.reply({"error": "Not found"}, 404)
        size, a, b, code = p.stat().st_size, 0, None, 200
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if m and (m[1] or m[2]):  # seeking in the video player
            a, b = (int(m[1]), int(m[2]) if m[2] else size - 1) if m[1] else (max(0, size - int(m[2])), size - 1)
            code = 206
            if a >= size:
                return self.reply({"error": "Bad range"}, 416)
        b = min(size - 1, b if b is not None else size - 1)
        self.send_response(code)
        self.send_header("Content-Type", mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("X-Content-Type-Options", "nosniff")
        if code == 206:
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.end_headers()
        try:
            with p.open("rb") as f:
                f.seek(a)
                left = b - a + 1
                while left > 0 and (c := f.read(min(1 << 18, left))):
                    self.wfile.write(c)
                    left -= len(c)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def do_POST(self):
        size = self.headers.get("Content-Length") or "0"
        n = int(size) if size.isdecimal() else 10**9
        if not self.local() or self.headers.get("X-Studio") != "1" or n > 20000:
            self.close_connection = True
            return self.reply({"error": "Refused"}, 403)
        raw = self.rfile.read(n)
        try:
            slug, path = self.enter(urlsplit(self.path).path)
            b = json.loads(raw or b"{}")
            if not isinstance(b, dict):
                raise ValueError("Unknown request")
            with config.use(slug):
                done = act(self.st, path.removeprefix("/api/"), b)
            self.reply({"ok": True, **done})
        except KeyError as e:
            self.reply({"error": f"Missing: {e.args[0]}"}, 400)
        except (ValueError, TypeError) as e:
            self.reply({"error": str(e)}, 400)
        except Exception as e:  # noqa: BLE001  said in plain words; the details go to the log
            self.st.db.log(f"{self.path}: {type(e).__name__}: {e}"[:300], level="error")
            self.reply({"error": "The internet did not answer. Try again in a moment." if isinstance(e, OSError) else "That did not work. Try again in a moment."}, 500)


def caretaker(st, server):
    """Looks after the studio once a minute, see keeper.py. Closes the page's server only to let an update in."""
    while True:
        ended(st.db)
        if keeper.round(st, start_worker, start_writer, Handler.hub):
            st.db.log("Closing for a moment to update")
            return server.shutdown()
        _now.wait(60)
        _now.clear()


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):
        """Without the lookup of this computer's name in the network that Python does here: on a Mac that can take a minute, and it asks the owner for access to the local network."""
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def serve(st, port=8765):
    st.recover()
    Handler.st, Handler.hub = st, channels.Hub(st)
    psutil.cpu_percent(None)
    s = Server(("127.0.0.1", port), Handler)
    Handler.server_ref = s
    threading.Thread(target=caretaker, args=(st, s), daemon=True).start()
    print(f"The studio: http://127.0.0.1:{port}  (Ctrl+C to close)", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
