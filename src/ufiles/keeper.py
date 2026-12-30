"""Keeps the studio going without anyone watching: opens the writing model, restarts what stopped, tries again after trouble, tidies the disk and fetches updates.

It never approves, posts or rejects anything. What only the owner can solve is told in plain words by notes().
"""
import json
import platform
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import psutil

from . import autopilot, checkup, config, net, radar, results, upgrades, youtube

MAC = platform.system() == "Darwin"
AGAIN = (3600, 6 * 3600)          # a failed video is tried again by itself after an hour, then after six more
STUCK = 45 * 60                   # no new frame for this long: the renderer is started again
LONG = {"research": 4 * 3600, "script": 4 * 3600, "storyboard": 4 * 3600, "narration": 90 * 60}  # stages that say less often how far they are
LOW, TINY = 20e9, 4e9             # free disk: tidy up, stop rendering
REPO = "kennithdones8-glitch/youtube"
_pull = {"on": False, "done": 0, "total": 0, "error": None}
_opened = {"at": 0.0}


def quiet(cmd):
    return subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


# ---------------------------------------------------------------- the writing model
def ollama():
    spots = [shutil.which("ollama")] + [str(p / "Ollama.app/Contents/Resources/ollama") for p in (Path("/Applications"), Path.home() / "Applications")]
    return next((s for s in spots if s and Path(s).exists()), None)


def tags(st):
    """The installed models, or None when the writing program is not running."""
    try:
        with st.llm._open(st.llm.url + "/api/tags", timeout=4) as r:
            return [m["name"] for m in json.load(r)["models"]]
    except (OSError, ValueError, KeyError, AttributeError):
        return None


def model(st, now=None):
    """Start the writing program if it is closed, and download a missing model. Neither needs the owner."""
    now, have = now or time.time(), tags(st)
    if have is None:
        exe = ollama()
        if exe and now - _opened["at"] > 120:
            _opened["at"] = now
            quiet([exe, "serve"])
            st.db.log("Started the writing program")
        return
    todo = [m for m in dict.fromkeys((st.cfg["model"], st.cfg["writer_model"])) if not any(h.startswith(m) for h in have)]
    if todo and not _pull["on"] and shutil.disk_usage(config.ROOT).free > 15e9:
        _pull.update(on=True, done=0, total=0, error=None)
        threading.Thread(target=_fetch, args=(st, todo[0]), daemon=True).start()


def _fetch(st, name):
    try:
        req = urllib.request.Request(st.llm.url + "/api/pull", json.dumps({"model": name}).encode(), {"Content-Type": "application/json"})
        with st.llm._open(req, timeout=300) as r:
            for line in r:
                d = json.loads(line)
                if d.get("error"):
                    raise OSError(d["error"])
                if d.get("total"):
                    _pull.update(done=d.get("completed", 0), total=d["total"])
        st.db.log(f"Writing model ready: {name}")
    except (OSError, ValueError) as e:
        _pull["error"] = str(e)  # tried again on the next round; a download carries on where it stopped
    finally:
        _pull["on"] = False


# ---------------------------------------------------------------- production
def again(st, now=None):
    """Give a failed video another chance by itself, twice, with time in between."""
    db, now = st.db, now or time.time()
    tried = db.get("second_tries") or {}  # only the caretaker writes this one
    before = json.dumps(tried)
    failed = db.q("SELECT id, updated FROM jobs WHERE status='failed'")
    tried = {k: v for k, v in tried.items() if db.one("SELECT 1 FROM jobs WHERE id=? AND status NOT IN ('approved','rejected','awaiting approval','script review','picture review')", k)}
    for j in failed:
        n = tried.get(j["id"], 0)
        if n < len(AGAIN) and now - j["updated"] > AGAIN[n]:
            tried[j["id"]] = n + 1
            st.retry(j["id"])
            db.log("Trying this video again by itself", j["id"])
    if json.dumps(tried) != before:
        db.set("second_tries", tried)


def set_aside(db):
    """Failed videos the studio has stopped trying by itself."""
    tried = db.get("second_tries") or {}
    return [j["id"] for j in db.q("SELECT id FROM jobs WHERE status='failed'") if tried.get(j["id"], 0) >= len(AGAIN)]


def end(pid_born):
    """Stop one of the studio's own workers and what it started. Finished frames are kept."""
    pid, _, born = (pid_born or "0:0").partition(":")
    try:
        p = psutil.Process(int(pid))
        if abs(p.create_time() - float(born)) >= 2 or p.pid == psutil.Process().pid:
            return False
        family = p.children(recursive=True) + [p]
    except (psutil.Error, ValueError):
        return False
    for x in family:
        try:
            x.terminate()
        except psutil.Error:
            pass
    for x in psutil.wait_procs(family, 10)[1]:
        try:
            x.kill()
        except psutil.Error:
            pass
    return True


def unstick(st, now=None):
    now = now or time.time()
    for r in st.db.q("SELECT j.id, j.worker, s.name, s.started, s.progress FROM jobs j JOIN stages s ON s.job_id=j.id WHERE j.status='running' AND s.status='running'"):
        last = max(r["started"] or now, (json.loads(r["progress"]) if r["progress"] else {}).get("at", 0), _woke["at"])
        if now - last > LONG.get(r["name"], STUCK) and end(r["worker"]):
            st.db.log("Work on this video stopped answering, so it was started again. Finished work is kept.", r["id"], r["name"], "warn")
            st.recover()


def tidy(st):
    """When the disk runs low, drop the loose frames of videos that are approved. The videos stay."""
    if shutil.disk_usage(config.ROOT).free > LOW:
        return
    for j in st.db.q("SELECT id FROM jobs WHERE status IN ('approved','rejected') ORDER BY updated"):
        d = config.DATA / "jobs" / j["id"] / "frames"
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
            st.db.log("Disk is low: removed the loose frames of a finished video. The video is kept.", j["id"])
            if shutil.disk_usage(config.ROOT).free > LOW:
                return


def approved_stories(st):
    """Hand-made stories the owner has approved, listed in stories/approved.txt, each put in the queue once."""
    from . import story
    f, seen = config.ROOT / "stories" / "approved.txt", st.db.get("approved_stories") or []
    for name, *first in (line.split() for line in (f.read_text().splitlines() if f.exists() else []) if line.strip()):
        if name in seen:
            continue
        try:
            jid = story.load(st, f.with_name(name + ".json"))
            if first:
                st.db.run("UPDATE jobs SET priority=2 WHERE id=?", jid)
            st.review_script(jid, "approved")
        except ValueError as e:  # already made, or being made
            st.db.log(f"{name}: {e}")
        except OSError as e:
            st.db.log(f"{name} could not be loaded yet: {e}", level="warn")
            continue
        seen = [*seen, name]
        st.db.set("approved_stories", seen)


# ---------------------------------------------------------------- telling the owner
def tell(st):
    """A Mac notification when something new needs the owner."""
    c = autopilot.counts(st.db)
    now, old = {"scripts": c["scripts"], "pictures": c["pictures"], "review": c["review"], "aside": len(set_aside(st.db))}, st.db.get("told") or {}
    if now == old:
        return
    st.db.set("told", now)
    says = [t for k, t in (("review", "A finished video is ready for you to watch."), ("scripts", "A new script is ready for you to read."), ("pictures", "A storyboard is ready for you to look at."), ("aside", "A video needs your help.")) if now[k] > old.get(k, 0)]
    if says and MAC:
        quiet(["osascript", "-e", "on run a", "-e", "display notification (item 1 of a) with title (item 2 of a)", "-e", "end run", says[0], st.cfg["channel"].title() if st.cfg["channel"].isupper() else st.cfg["channel"]])


def notes(st, up):
    """What is not going smoothly, in plain words. up: is the writing model answering. An empty list means all is well."""
    db, out = st.db, []
    free = shutil.disk_usage(config.ROOT).free
    if free < TINY:
        out.append({"help": True, "text": f"The disk is almost full ({free / 1e9:.0f} GB free). Rendering waits until there is more room."})
    if not up:
        if _pull["on"]:
            part = f", {100 * _pull['done'] // _pull['total']}% done" if _pull["total"] else ""
            out.append({"text": f"Downloading the writing model{part}. New scripts start when it is ready; rendering is not held up."})
        elif tags(st) is None and not ollama():
            out.append({"help": True, "text": "The writing program is not installed, so no new scripts can be written.", "link": "https://ollama.com/download", "do": "Get it, free"})
        else:
            out.append({"text": "The writing program is starting."})
    n = db.one("SELECT count(*) n FROM jobs WHERE status='needs voices'")["n"]
    if n:
        out.append({"help": True, "voices": True, "text": ("One video waits" if n == 1 else f"{n} videos wait") + " for recorded voices. This Mac cannot record the acted voices, and the studio no longer swaps in the plain ones. Download the voices file, then bring it in."})
    for f, names in config.unknown.items():
        if names:
            out.append({"text": f"Settings this version does not know are ignored: {', '.join(names)}."})
    if (last := upgrades.newest(db.path)) and time.time() - last > 3 * 86400:
        out.append({"help": True, "text": "The daily safety copy of your history has not worked for three days. Check the free space on the disk."})
    if off := [p for p in (db.get("checkup") or {}).get("parts", []) if not p["ok"] and p["name"] in ("Your history", "Editing", "Renderer")]:
        out.append({"help": True, "text": " ".join(p["text"] for p in off)})
    hold = db.get("hold") or {}
    wait = [h for h in hold.values() if h["until"] > time.time() and h["why"] == "net"]
    if wait:
        out.append({"text": "The internet is not answering. " + ("One video waits and carries on by itself." if len(wait) == 1 else f"{len(wait)} videos wait and carry on by themselves.")})
    rest = db.get("rest_until") or 0
    if rest > time.time():
        out.append({"text": f"The last three new ideas did not work out, so autopilot rests until {time.strftime('%H:%M', time.localtime(rest))} and then goes on."})
    return out


# ---------------------------------------------------------------- updates
def here():
    f = config.BASE / "version"
    return f.read_text().strip() if f.exists() else None


def managed():
    """True when scripts/run.sh started this copy, which is what puts an update in place."""
    return (config.BASE / "update" / "managed").exists() and not (config.ROOT / ".git").exists()


def look(db):
    """Ask GitHub which version is newest. Returns it when it is new and has not failed here before."""
    host, status = "api.github.com", "failed"
    try:
        req = urllib.request.Request(f"https://{host}/repos/{REPO}/commits/main", headers={"Accept": "application/vnd.github.sha", "User-Agent": net.AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            new, status = r.read(100).decode().strip(), "ok"
    except OSError:
        return None
    finally:
        db.run("INSERT INTO network(ts,host,purpose,status,bytes) VALUES(?,?,?,?,?)", time.time(), host, "Looking for a newer studio", status, 40)
    bad = config.BASE / "update" / "bad"
    if len(new) != 40 or not set(new) <= set("0123456789abcdef") or new == here() or (bad.exists() and new in bad.read_text().split()):
        return None
    return new if tested(db, new) else None


def tested(db, sha):
    """Has this version passed every test on GitHub? Anything else is not installed."""
    host, status = "api.github.com", "failed"
    try:
        req = urllib.request.Request(f"https://{host}/repos/{REPO}/commits/{sha}/check-runs?check_name=Tests&per_page=100", headers={"Accept": "application/vnd.github+json", "User-Agent": net.AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            runs, status = json.loads(r.read(2_000_000))["check_runs"], "ok"
        good = bool(runs) and all(x.get("conclusion") == "success" for x in runs)
    except (OSError, ValueError, KeyError, TypeError):
        good = False
    finally:
        db.run("INSERT INTO network(ts,host,purpose,status,bytes) VALUES(?,?,?,?,?)", time.time(), host, "Did the newer studio pass its tests", status, 0)
    db.set("untested", None if good else sha)
    return good


def copies(dbs, name=None):
    """Safety copies of every channel's history: today's, or one with a name."""
    for db in dbs:
        upgrades.copy(db.path, name) if name else upgrades.daily(db.path)


def update(st, now=None, force=False):
    """Look every hour. Returns True when the studio should close so that run.sh can put the new version in place."""
    db, now = st.db, now or time.time()
    if not managed():
        return False
    want = config.BASE / "update" / "want"
    if force or now - (db.get("looked") or 0) > 3600:
        db.set("looked", now)
        new = look(db)
        if new:
            want.write_text(new)
        elif want.exists():
            want.unlink()
    if not want.exists() or not (force or db.get("auto_update", True)):
        return False
    from .server import worker_alive
    if worker_alive(db) and not force:
        return False  # workers stop after the video or script in hand, see waiting()
    from .server import _dbs
    copies(_dbs(db), "before-update")  # no copy, no update: an error here is logged and it is tried again
    for w in {db.get("worker"), db.get("writer"), *(j["worker"] for j in db.q("SELECT worker FROM jobs WHERE status='running'"))}:
        end(w)
    return True


def waiting(db):
    """An update is ready: finish the job in hand, then make room."""
    return managed() and (config.BASE / "update" / "want").exists() and db.get("auto_update", True)


# ---------------------------------------------------------------- the round
_woke = {"at": 0.0, "last": 0.0}


def round(st, start_worker, start_writer, hub=None):  # noqa: A001
    """Everything that is looked after once a minute, for every channel. One part failing never stops the others. Returns True to close for an update."""
    now = time.time()
    if _woke["last"] and now - _woke["last"] > 600:
        _woke["at"] = now  # the computer slept: that time does not count as being stuck
    _woke["last"] = now
    if _look_after(st, now, start_worker, start_writer, True):
        return True
    for slug, s in (hub.all() if hub else [])[1:]:
        with config.use(slug):
            _look_after(s, now, start_worker, start_writer, False)
    return False


def _look_after(st, now, start_worker, start_writer, first):
    """One channel's share of the round; the first channel's also covers the computer."""
    paused, seen = bool(st.db.get("paused")), st.db.get("keeper_errors") or {}
    errors = {}

    def part(name, f, *a):
        try:
            return f(*a)
        except Exception as e:  # noqa: BLE001  the round must always go on
            errors[name] = f"{type(e).__name__}: {e}"[:300]
            if seen.get(name) != errors[name]:
                try:
                    st.db.log(f"{name}: {errors[name]}", level="warn")
                except Exception:  # noqa: BLE001  a busy database is tried again next minute
                    pass

    if first and part("update", update, st):
        return True
    part("settings", st.refresh)
    part("clean up", st.recover)
    part("disk", tidy, st)
    part("safety copy", copies, [st.db])
    part("log size", st.db.tidy)
    part("voices", st.voices_arrived)
    if not paused:
        if first or st.db.get("autopilot"):
            part("writing model", model, st)
        part("stuck renderer", unstick, st)
        if first:
            part("approved stories", approved_stories, st)
        part("second try", again, st)
        if not waiting(st.db):
            part("writer", start_writer, st)
            part("renderer", _render, st, start_worker)
        if now > (st.db.get("post_wait") or 0):
            part("posting", autopilot.post_next, st)
    if youtube.due(st.db):
        try:
            youtube.sync(st.db)
            results.pull(st)
        except Exception:  # noqa: BLE001  kept and shown on the Analytics page
            pass
    if radar.due(st.db):
        st.db.set("radar_tried", time.time())
        try:
            radar.look(st)
        except Exception:  # noqa: BLE001  only hints; the last ones stay, and it looks again later
            pass
    if first and checkup.due(st.db):
        part("weekly check", checkup.start, st)
    part("notification", tell, st)
    if errors != seen:
        part("record", st.db.set, "keeper_errors", errors)
    return False


def ready(db, more=""):
    """Is there a queued video that is not waiting for the internet or the writing model?"""
    held = {k for k, h in (db.get("hold") or {}).items() if h["until"] > time.time()}
    return any(j["id"] not in held for j in db.q("SELECT id FROM jobs WHERE status='queued'" + more))


def _render(st, start_worker):
    if shutil.disk_usage(config.ROOT).free < TINY:
        return
    if st.db.get("autopilot") or ready(st.db):
        start_worker(st.db)
