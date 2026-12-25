"""Local dashboard. Listens only on this computer; every number shown is read from the studio database or the machine."""
import json
import mimetypes
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import psutil

from . import autopilot, config, insights, planner, youtube
from .pipeline import STAGES

WEB = Path(__file__).parent / "web"
WORLDS = config.ROOT / "assets" / "worlds"
_worker = {"p": None, "w": None}


def worker_alive(db):
    if _worker["p"] and _worker["p"].poll() is None:
        return True
    return _live(db.get("worker")) or any(_live(j["worker"]) for j in db.q("SELECT worker FROM jobs WHERE status='running'"))


def _live(w):
    pid, _, born = (w or "0:0").partition(":")
    try:
        return abs(psutil.Process(int(pid)).create_time() - float(born)) < 2
    except (psutil.Error, ValueError):
        return False


def renderer_alive(db):
    if _worker["p"] and _worker["p"].poll() is None:
        return True
    w = db.get("writer")
    return _live(db.get("worker")) or any(j["worker"] != w and _live(j["worker"]) for j in db.q("SELECT worker FROM jobs WHERE status='running'"))


def start_writer(st):
    """Scripts are written beside the rendering, so neither waits for the other."""
    db = st.db
    if (_worker["w"] and _worker["w"].poll() is None) or _live(db.get("writer")) or db.get("paused") or not st.llm.available():
        return
    todo = db.one("SELECT 1 FROM jobs WHERE status='queued' AND id NOT IN (SELECT job_id FROM stages WHERE name='storyboard' AND status='done')")
    if todo or (db.get("autopilot") and autopilot.wants_more(st)):
        _worker["w"] = subprocess.Popen([sys.executable, "-m", "ufiles.cli", "write"], cwd=config.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def start_worker(db, *cmd):
    if cmd or not renderer_alive(db):
        p = subprocess.Popen([sys.executable, "-m", "ufiles.cli", *(cmd or ("work",))], cwd=config.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        if not cmd:
            _worker["p"] = p


def job_view(st, j, full=False):
    db = st.db
    d = config.DATA / "jobs" / j["id"]
    stages = db.q("SELECT name,status,attempts,wall,cpu,error,progress,started,finished FROM stages WHERE job_id=?", j["id"])
    stages.sort(key=lambda s: STAGES.index(s["name"]))
    for s in stages:
        s["progress"] = json.loads(s["progress"]) if s["progress"] else None
    script = st.out(j["id"], "script") or {}
    v = {"id": j["id"], "topic": j["title"], "category": j["category"], "status": j["status"], "created": j["created"], "repairs": j["repairs"], "stages": stages, "title": script.get("title"), "art": planner.art(st, j["id"]),
         "video": (d / "final.mp4").exists(), "cover": (d / "cover.jpg").exists(), "quality": json.loads(j["quality"]) if j["quality"] else None, "previews": [p.name for p in sorted((d / "previews").glob("S*.png"))]}
    if j["status"] == "script review":
        v["lines"] = [s["narration"] for s in (st.out(j["id"], "storyboard") or {}).get("shots", [])]
        v["issues"] = planner.issues(st, j["id"])
        if full and script:
            v["facts"] = [c["id"] for c in planner.allowed(st, j["id"], script)]
    if full:
        v.update(notes=(db.one("SELECT notes FROM plans WHERE job_id=?", j["id"]) or {}).get("notes"), at=planner.dates(db).get(j["id"]), posted=bool(db.one("SELECT 1 FROM posts WHERE job_id=?", j["id"])), script=script, storyboard=(st.out(j["id"], "narration") or st.out(j["id"], "storyboard") or {}).get("shots"), claims=claims(db, j["topic_id"]),
                 description=(d / "description.txt").read_text() if (d / "description.txt").exists() else None,
                 logs=db.q("SELECT ts,stage,level,message FROM logs WHERE job_id=? ORDER BY id DESC LIMIT 60", j["id"]), reviews=db.q("SELECT * FROM reviews WHERE job_id=? ORDER BY id DESC", j["id"]))
    return v


def worlds():
    """Every 3D set, with the words that call for it and the colour of its light."""
    f = WORLDS / "tints.json"
    tints = json.loads(f.read_text()) if f.exists() else {}
    return [{"name": k, "shows": v["shows"], "words": v["keywords"], "tint": tints.get(k, "#3a2a16")} for k, v in config.CATALOG["templates"].items() if (WORLDS / f"{k}.jpg").exists()]


def claims(db, topic):
    r = db.q("SELECT c.id,c.text,c.quote,c.status,c.note,c.support,s.title source,s.url,s.year,s.authors FROM claims c JOIN sources s ON s.id=c.source_id WHERE c.topic_id=? ORDER BY CASE c.status WHEN 'corroborated' THEN 0 WHEN 'single' THEN 1 WHEN 'disputed' THEN 2 ELSE 3 END, c.id", topic)
    for c in r:
        c["support"] = json.loads(c["support"] or "[]")
    return r


def state(st):
    db = st.db
    jobs = [job_view(st, j) for j in db.q("SELECT j.*, t.title, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id ORDER BY j.created DESC LIMIT 60")]
    topics = db.q("SELECT id,title,category,angle,scores,total,status FROM topics ORDER BY total DESC")
    for t in topics:
        t["scores"] = json.loads(t["scores"] or "{}")
    vm, du = psutil.virtual_memory(), shutil.disk_usage(config.ROOT)
    return {"channel": st.cfg["channel"], "tagline": st.cfg["tagline"], "now": time.time(), "stages": STAGES, "paused": bool(db.get("paused")), "working": worker_alive(db), "jobs": jobs, "topics": topics,
            "autopilot": bool(db.get("autopilot")), "stock": autopilot.counts(db), "calendar": autopilot.calendar(st), "rhythm": {"days": st.cfg["post_days"], "time": st.cfg["post_time"], "stock": st.cfg["stock_target"]},
            "assets": db.q("SELECT * FROM assets"), "network": db.q("SELECT host,purpose,count(*) n,sum(bytes) bytes,max(ts) last,sum(status<>'ok') failed FROM network GROUP BY host,purpose ORDER BY last DESC"),
            "youtube": yt(db), "plan": planner.items(st), "goal": db.get("goal"), "history": insights.history(db), "working_well": insights.working(st), "categories": config.CATEGORIES,
            "health": {"cpu": psutil.cpu_percent(None), "cores": psutil.cpu_count(), "ram_used": vm.used, "ram": vm.total, "disk_free": du.free, "disk": du.total, "model": st.llm.available(), "model_name": st.cfg["model"],
                       "voice": (config.MODELS / "kokoro-v1.0.onnx").exists(), "blender": Path(config.blender_python()).exists(), "engine": st.cfg["engine"], "render_width": st.cfg["render_width"], "samples": st.cfg["samples"], "frame_step": st.cfg["frame_step"]}}


def yt(db):
    return {"connected": youtube.connected(), "connecting": youtube.connecting(), "can_post": youtube.can_post(), "posting": bool((db.get("posting") or {}).get("on")), "posting_error": db.get("posting_error"), "error": db.get("youtube_error"), **(db.get("youtube") or {})}


def summary(st):
    """The short version other dashboards on this computer (Homebase) show. No sign-in details, no file paths."""
    db = st.db
    c, cal, y = autopilot.counts(db), autopilot.calendar(st), yt(db)
    j = db.one("SELECT j.id, t.title FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.status='running' ORDER BY j.worker=? LIMIT 1", db.get("writer") or "")
    now = None
    if j:
        s = db.one("SELECT name, progress FROM stages WHERE job_id=? AND status='running'", j["id"])
        now = {"title": (st.out(j["id"], "script") or {}).get("title") or j["title"], "stage": s and s["name"], "progress": json.loads(s["progress"]) if s and s["progress"] else None}
    return {"version": 1, "channel": st.cfg["channel"], "autopilot": bool(db.get("autopilot")), "paused": bool(db.get("paused")), "working": worker_alive(db), "now": now, "stock": c,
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
    if name == "posted":
        autopilot.mark_posted(st, b["job"], str(b.get("url", "")))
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
    if name == "goal":
        insights.set_goal(db, b)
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
        autopilot.set_posting(st, bool(b.get("on")), b.get("kids"))
        return {}
    if name == "sync":
        youtube.sync(db)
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
            raise ValueError("The writing model is not running. Open the Ollama app, then try again.")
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
    st = None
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

    def do_GET(self):
        if not self.local():
            return self.reply({"error": "Local access only"}, 403)
        path = unquote(urlsplit(self.path).path)
        if path == "/api/state":
            return self.reply(state(self.st))
        if path == "/api/worlds":
            return self.reply(worlds())
        m = re.fullmatch(r"/worlds/(\w+)\.jpg", path)
        if m:
            return self.file(WORLDS / f"{m[1]}.jpg")
        if path == "/api/summary":
            return self.reply(summary(self.st))
        m = re.fullmatch(r"/api/job/([\w-]+)", path)
        if m:
            j = self.st.db.one("SELECT j.*, t.title, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.id=?", m[1])
            return self.reply(job_view(self.st, j, True)) if j else self.reply({"error": "No such job"}, 404)
        m = re.fullmatch(r"/api/claims/(\d+)", path)
        if m:
            return self.reply(claims(self.st.db, int(m[1])))
        m = re.fullmatch(r"/media/([\w-]+)/(final\.mp4|cover\.jpg|previews/S\d+\.png)", path)
        if m:
            return self.file(config.DATA / "jobs" / m[1] / m[2])
        m = re.fullmatch(r"/fonts/([\w-]+\.ttf)", path)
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
        n = int(self.headers.get("Content-Length") or 0)
        if not self.local() or self.headers.get("X-Studio") != "1" or n > 20000:
            self.close_connection = True
            return self.reply({"error": "Refused"}, 403)
        raw = self.rfile.read(n)
        try:
            self.reply({"ok": True, **act(self.st, self.path.removeprefix("/api/"), json.loads(raw or b"{}"))})
        except KeyError as e:
            self.reply({"error": f"Missing: {e.args[0]}"}, 400)
        except (ValueError, TypeError) as e:
            self.reply({"error": str(e)}, 400)


def caretaker(st):
    """While the dashboard is open: restart production if autopilot is on, and refresh the channel numbers every few hours."""
    while True:
        try:
            start_writer(st)
            if st.db.get("autopilot") and not st.db.get("paused"):
                start_worker(st.db)
            autopilot.post_next(st)
            if youtube.due(st.db):
                youtube.sync(st.db)
        except ValueError:
            pass  # already recorded and shown on the Analytics page
        time.sleep(60)


def serve(st, port=8765):
    st.recover()
    Handler.st = st
    psutil.cpu_percent(None)
    threading.Thread(target=caretaker, args=(st,), daemon=True).start()
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"The Unknown Files studio: http://127.0.0.1:{port}  (Ctrl+C to close)")
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
