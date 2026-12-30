"""Is the studio itself well? Every part is really tried, not assumed: the history is read through, the last safety copy is opened, each program is started.
Once a week by itself, and whenever the owner asks. Also: what went wrong lately, put together by kind."""
import re
import shutil
import sqlite3
import subprocess
import threading
import time
from pathlib import Path

from . import comedy, config, upgrades

WEEK = 7 * 86400
_busy = threading.Lock()


def _says(cmd, seconds=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=seconds)
        return r.stdout + r.stderr if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _sound(path):
    """SQLite's own look through a database file."""
    try:
        c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30)
        try:
            return c.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        finally:
            c.close()
    except sqlite3.Error:
        return False


def _history(st):
    ok = _sound(st.db.path)
    return ok, "Your history reads without errors." if ok else "Your history file is damaged. Do not delete anything. The last safety copy can be put back: the README says how, under “backup restore”."


def _copy(st):
    files = sorted((Path(st.db.path).parent / "backups").glob("*.db"), key=lambda p: p.stat().st_mtime)
    if not files:
        return False, "There is no safety copy yet. One is made every day while the studio runs."
    days = (time.time() - files[-1].stat().st_mtime) / 86400
    ok = _sound(files[-1])
    return ok and days < 3, (f"The newest safety copy opens and reads well. It is {'from today' if days < 1 else f'{days:.0f} days old'}." if ok and days < 3 else "The newest safety copy cannot be read." if not ok else f"The newest safety copy is {days:.0f} days old.")


def _disk(st):
    free = shutil.disk_usage(config.ROOT).free / 1e9
    f = config.DATA / ".room"
    try:
        f.write_bytes(b"x" * 1_000_000)
        ok = f.stat().st_size == 1_000_000
    except OSError:
        ok = False
    finally:
        f.unlink(missing_ok=True)
    return ok and free > 10, f"{free:.0f} GB free" + (", enough for many videos." if free > 10 else ". A video needs up to 5 GB while it is made; make some room.") if ok else "The studio cannot write files. Is the disk full or locked?"


def _editor(st):
    ok = _says([config.ffmpeg(), "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=64x64:d=0.1", "-frames:v", "2", "-c:v", "libx264", "-f", "null", "-"]) is not None
    return ok, "Editing works." if ok else "The editing program does not work. Open Studio Setup again to put it back."


def _renderer(st):
    v = re.search(r"Blender (\S+)", _says([config.blender_python(), "--version"], 90) or "")
    ok = v or _says([config.blender_python(), "-c", "import bpy; print('Blender', bpy.app.version_string)"], 90)
    return bool(ok), "The renderer starts." if ok else "The renderer does not start. Open Studio Setup again to put it back."


def _writer(st):
    ok = st.llm.available()
    return ok, "The writing program answers." if ok else "The writing program does not answer. New scripts wait; everything else goes on."


def _voices(st):
    if not (config.MODELS / "kokoro-v1.0.onnx").exists():
        return False, "The narration voice is missing. It is fetched with the next video."
    n = st.db.one("SELECT count(*) n FROM jobs WHERE status='needs voices'")["n"]
    return not n, f"{n} {'video waits' if n == 1 else 'videos wait'} for recorded voices." if n else "The voices are here."


def _stuck(st):
    """A video in hand that has not moved for hours. The caretaker restarts such a program by itself; this says when that did not help."""
    r = st.db.one("SELECT j.id, max(coalesce(s.started,0), coalesce(s.finished,0)) t FROM jobs j JOIN stages s ON s.job_id=j.id WHERE j.status='running' GROUP BY j.id ORDER BY t LIMIT 1")
    old = r and r["t"] and time.time() - r["t"] > 12 * 3600
    return not old, "One video has been at the same step for more than twelve hours." if old else "Nothing is stuck."


PARTS = (("Your history", _history), ("Safety copy", _copy), ("Disk", _disk), ("Editing", _editor), ("Renderer", _renderer), ("Writing", _writer), ("Voices", _voices), ("Work in hand", _stuck))


def run(st):
    """Try every part. Returns what was found, which is also kept."""
    out = []
    for name, f in PARTS:
        try:
            ok, text = f(st)
        except Exception as e:  # noqa: BLE001  a check that breaks is itself a finding
            ok, text = False, f"This could not be checked: {type(e).__name__}."
        out.append({"name": name, "ok": bool(ok), "text": text})
    st.db.set("checkup", {"at": time.time(), "parts": out})
    return out


def start(st):
    """In the background. False when a check is already running."""
    if not _busy.acquire(blocking=False):
        return False
    slug = config.here()

    def go():
        try:
            with config.use(slug):
                run(st)
        finally:
            _busy.release()
    threading.Thread(target=go, daemon=True).start()
    return True


def due(db):
    return time.time() - (db.get("checkup") or {}).get("at", 0) > WEEK


KIND = (  # the technical text of a problem, and what it means
    (r"no space|disk", "The disk was full"), (r"stopped by itself", "A program stopped by itself"), (r"recovered after an interruption|stopped \d+ times", "Work was interrupted and carried on"),
    (r"offline|urlerror|connection|timed? ?out|HTTP \d|internet|unavailable", "A website did not answer"), (r"voice|understood|recording", "A recording was not good enough"),
    (r"blender|frames|renderer|picture", "The renderer had trouble"), (r"posting|not posted|youtube", "Posting or YouTube had trouble"), (r"quality|check", "A finished video did not pass its checks"),
    (r"script|draft|story|fact", "A script did not pass its checks"))


def problems(db, days=30, now=None):
    """Warnings and errors of the last weeks by kind, the latest first: how often, when last, and whether the videos they hit were finished after all."""
    now, out = now or time.time(), {}
    status = {j["id"]: j["status"] for j in db.q("SELECT id, status FROM jobs")}
    for r in db.q("SELECT ts, job_id, message FROM logs WHERE level<>'info' AND ts>? ORDER BY ts", now - days * 86400):
        kind = next((v for k, v in KIND if re.search(k, r["message"], re.I)), "Something else")
        p = out.setdefault(kind, {"kind": kind, "times": 0, "jobs": set()})
        p.update(times=p["times"] + 1, last=r["ts"], said=r["message"][:240])
        if r["job_id"]:
            p["jobs"].add(r["job_id"])
    for p in out.values():
        open_ = [j for j in p.pop("jobs") if status.get(j) in ("failed", "running", "queued")]
        p["open"], p["quiet"] = len(open_), now - p["last"] > 7 * 86400
    return sorted(out.values(), key=lambda p: -p["last"])


def page(st):
    c = st.db.get("checkup") or {}
    return {"at": c.get("at"), "parts": c.get("parts", []), "busy": _busy.locked(), "problems": problems(st.db)}


# ---------------------------------------------------------------- the cast
def cast(st):
    """Each person of the comedy channel: in how many videos, in which last, and whether there is a voice to listen to."""
    seen = {}
    for j in st.db.q("SELECT j.id, t.title FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.status NOT IN ('rejected','cancelled') ORDER BY j.created"):
        s = st.out(j["id"], "script") or {}
        for who in {b.get("who") for b in s.get("beats", [])}:
            e = seen.setdefault(who, {"videos": 0, "last": ""})
            e["videos"], e["last"] = e["videos"] + 1, s.get("title") or j["title"]
    return {k: {"about": v[4], "voice": bool(voice(k)), **seen.get(k, {"videos": 0, "last": ""})} for k, v in comedy.CAST.items()}


def voice(who):
    """The recording whose sound a person's voice has."""
    if who not in comedy.CAST:
        return None
    return next((p for p in (config.ROOT / "assets" / "voices" / "sound" / f"{who}.flac", config.ROOT / "assets" / "voices" / f"{who}.flac") if p.exists()), None)
