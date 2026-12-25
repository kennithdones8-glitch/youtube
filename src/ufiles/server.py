"""Local dashboard. Listens only on this computer; every number shown is read from the studio database or the machine."""
import json
import mimetypes
import re
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import psutil

from . import config
from .pipeline import STAGES

WEB = Path(__file__).parent / "web"
_worker = {"p": None}


def worker_alive(db):
    if _worker["p"] and _worker["p"].poll() is None:
        return True
    return any(_live(j["worker"]) for j in db.q("SELECT worker FROM jobs WHERE status='running'"))


def _live(w):
    pid, _, born = (w or "0:0").partition(":")
    try:
        return abs(psutil.Process(int(pid)).create_time() - float(born)) < 2
    except (psutil.Error, ValueError):
        return False


def start_worker(db, *cmd):
    if cmd or not worker_alive(db):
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
    v = {"id": j["id"], "topic": j["title"], "category": j["category"], "status": j["status"], "created": j["created"], "repairs": j["repairs"], "stages": stages, "title": script.get("title"),
         "video": (d / "final.mp4").exists(), "cover": (d / "cover.jpg").exists(), "quality": json.loads(j["quality"]) if j["quality"] else None, "previews": [p.name for p in sorted((d / "previews").glob("S*.png"))]}
    if full:
        v.update(script=script, storyboard=(st.out(j["id"], "narration") or st.out(j["id"], "storyboard") or {}).get("shots"), claims=claims(db, j["topic_id"]),
                 description=(d / "description.txt").read_text() if (d / "description.txt").exists() else None,
                 logs=db.q("SELECT ts,stage,level,message FROM logs WHERE job_id=? ORDER BY id DESC LIMIT 60", j["id"]), reviews=db.q("SELECT * FROM reviews WHERE job_id=? ORDER BY id DESC", j["id"]))
    return v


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
    midnight = time.mktime(time.localtime()[:3] + (0,) * 5 + (-1,))
    return {"channel": st.cfg["channel"], "tagline": st.cfg["tagline"], "now": time.time(), "stages": STAGES, "paused": bool(db.get("paused")), "working": worker_alive(db), "jobs": jobs, "topics": topics,
            "today": {"finished": db.one("SELECT count(*) n FROM stages WHERE name='quality' AND status='done' AND finished>=?", midnight)["n"], "target": st.cfg["daily_target"]},
            "assets": db.q("SELECT * FROM assets"), "network": db.q("SELECT host,purpose,count(*) n,sum(bytes) bytes,max(ts) last,sum(status<>'ok') failed FROM network GROUP BY host,purpose ORDER BY last DESC"),
            "analytics": db.q("SELECT * FROM analytics LIMIT 500"),
            "health": {"cpu": psutil.cpu_percent(None), "cores": psutil.cpu_count(), "ram_used": vm.used, "ram": vm.total, "disk_free": du.free, "disk": du.total, "model": st.llm.available(), "model_name": st.cfg["model"],
                       "voice": (config.MODELS / "kokoro-v1.0.onnx").exists(), "blender": Path(config.blender_python()).exists(), "engine": st.cfg["engine"], "render_width": st.cfg["render_width"], "samples": st.cfg["samples"], "frame_step": st.cfg["frame_step"]}}


def act(st, name, b):
    db = st.db
    if name == "make":
        t = b.get("topic") or (st.next_topic() or {}).get("id")
        if not t:
            raise ValueError("There are no topics yet. Find some first.")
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
        except (ValueError, KeyError) as e:
            self.reply({"error": str(e)}, 400)


def serve(st, port=8765):
    st.recover()
    Handler.st = st
    psutil.cpu_percent(None)
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"The Unknown Files studio: http://127.0.0.1:{port}  (Ctrl+C to close)")
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
