"""Persistent production line. Each stage saves its result before the next begins, so nothing finished is ever redone."""
import hashlib
import json
import math
import os
import re
import resource
import shutil
import subprocess
import threading
import time
import traceback
import uuid
from pathlib import Path

import psutil

from . import comedy, config, eyes, net, planner, qc, research, writer
from .db import DB
from .llm import LLM, ModelUnavailable

STAGES = ["research", "script", "storyboard", "narration", "previews", "animation", "edit", "quality"]


class Paused(Exception):
    pass


HOLD = (2, 5, 10, 20, 30)  # minutes to wait when the internet or the writing model is away


def angles(n, pic, seed, host=True):
    """Where the camera cuts inside a shot of n frames. A real picture is always shown whole, from the main camera. Without Milo there is no close-up of him, only of the subject."""
    if not host:
        return [[0, "main"]] if pic or n < 120 else [[0, "main"], [int(n * .56) // 2 * 2, "detail"]]
    even = lambda f: int(f) // 2 * 2
    a, b = ("face", "detail") if seed % 2 else ("detail", "face")
    if pic:
        lo, hi, out = even(pic["from"]) - 4, even(pic["to"]) + 4, []
        out += [[0, "main"], [even(lo / 2), a]] if lo >= 100 else [[0, a if lo >= 40 else "main"]]
        if lo >= 40:
            out.append([lo, "main"])
        if n - hi >= 30:
            out.append([hi, b])
        return out
    if n < 120:
        return [[0, "main"]]
    if n < 200:
        return [[0, "main"], [even(n * .5), a]]
    return [[0, "main"], [even(n * .36), a], [even(n * .68), b]]


OPENING = 90  # frames at the start of a video that are all real
FULL = 1080  # width of the finished video
CLOSE = 900  # width for close-ups: nearly as sharp and much quicker
LEAN = (6, 10, 16)  # samples a scene may end up with
CLEAN = 7.0  # largest difference, of 255, that still counts as clean: up to here 6 and 10 samples look alike even enlarged (six scenes compared)
TESTED = 24  # samples of the clean preview the others are compared with


def spin(action, n, fps):
    """[first frame, last + 1] of Milo's full turn, or None: too fast to fill in, which gave him ghost eyes. Timed as in blender/host.py."""
    a, b = {"celebrate": (.38 * n, .38 * n + 1.1 * fps), "dance": (.56 * n, .80 * n)}.get(action, (0, 0))
    return [max(0, int(a) - 2), min(n, math.ceil(b) + 2)] if b else None


def parts(n, plan, step, width, samples, first, crisp, fast=None):
    """[[first frame, last + 1, step, width, samples], ...]: how each stretch of a shot is rendered. Stretches follow the camera angles."""
    big, lean = max(width, FULL), max(4, round(samples * .6))  # more pixels need fewer samples each to look as clean
    out = []
    for (a, kind), b in zip(plan, [p[0] for p in plan[1:]] + [n]):
        edge = min(b, OPENING) if first and crisp and a < OPENING else a
        if b - edge < 15:  # no scraps
            edge = b if edge > a else a
        if edge > a:
            out.append([a, edge, 1, big, lean])
        if edge < b:
            out.append([edge, b, step, max(width, min(CLOSE, big)), lean] if crisp and kind == "face" else [edge, b, step, width, samples])
    return whole(out, fast) if fast else out


def whole(out, fast):
    """Draws every frame inside fast. The new edges keep to the frames a stretch would have anyway, and the frame before a fast part is always a drawn one."""
    res = []
    for a, b, step, *how in out:
        lo, hi = max(a, fast[0]), min(b, fast[1])
        if step == 1 or lo >= hi:
            res.append([a, b, step, *how])
            continue
        lo = a if lo - a < 6 else a + (lo - a - 1) // step * step + 1
        hi = b if b - hi < 6 else a + -(-(hi - a) // step) * step
        res += [x for x in ([a, lo, step, *how], [lo, hi, 1, *how], [hi, b, step, *how]) if x[1] > x[0]]
    return res


def frames_of(sp):
    if not sp.get("parts"):
        return list(range(0, sp["frames"], sp["step"]))
    return [f for a, b, step, *_ in sp["parts"] for f in range(a, b, step)]


def weight(f, sp):
    """How long frame f takes compared with a plain one."""
    p = next((p for p in sp.get("parts") or [] if p[0] <= f < p[1]), None)
    return (p[3] / 720) ** 2 * (2 + p[4]) / 12 if p else 1


def rough(path, clean):
    """How visibly a quick picture differs from the clean one: its worst small patches, 0-255. Fine grain is averaged away; blotches are not."""
    import numpy as np
    from PIL import Image
    a, b = (np.asarray(Image.open(p).convert("RGB"), np.float32) for p in (path, clean))
    d = a - b
    h, w = d.shape[0] // 8 * 8, d.shape[1] // 8 * 8
    d = np.abs(d[:h, :w].reshape(h // 8, 8, w // 8, 8, 3).mean((1, 3))).mean(2)
    return float(np.percentile(d, 98))


CRASHES = 3  # a video that stops the computer this often without getting further is set aside


class NeedsVoices(Exception):
    """The acted voices of this story are not recorded, and this computer cannot record them."""


class Studio:
    def __init__(self, db=None, cfg=None, llm=None):
        self.own_cfg = cfg is None
        self.cfg = cfg or config.load()
        self.db = db or DB()
        self.llm = llm or LLM(self.cfg)

    def refresh(self):
        """Settings changed on the page reach a studio that is already running."""
        if self.own_cfg:
            self.cfg = config.load()

    # ------------------------------------------------------------ jobs
    def folder(self, jid):
        p = config.DATA / "jobs" / jid
        p.mkdir(parents=True, exist_ok=True)
        return p

    def description(self, jid):
        p = config.DATA / "jobs" / jid / "description.txt"
        text = p.read_text() if p.exists() else (self.out(jid, "script") or {}).get("description", "")
        from . import money
        paid = [x for x in money.told(self.db, jid) if x.startswith("Paid")] if comedy.on(self.cfg) else money.told(self.db, jid)  # TikTok captions have no links
        return "\n".join(paid) + "\n\n" + text if paid else text

    def create(self, topic_id, priority=0):
        if not self.db.one("SELECT id FROM topics WHERE id=?", topic_id):
            raise ValueError("No such topic")
        jid = time.strftime("%Y%m%d-") + uuid.uuid4().hex[:6]
        now = time.time()
        with self.db.tx() as c:
            c.execute("INSERT INTO jobs(id,topic_id,status,priority,created,updated) VALUES(?,?,?,?,?,?)", (jid, topic_id, "queued", priority, now, now))
            c.executemany("INSERT INTO stages(job_id,name) VALUES(?,?)", [(jid, s) for s in STAGES])
            c.execute("UPDATE topics SET status='in production' WHERE id=?", (topic_id,))
            c.execute("UPDATE plans SET job_id=? WHERE id=(SELECT id FROM plans WHERE topic_id=? AND job_id IS NULL ORDER BY id LIMIT 1)", (jid, topic_id))
        self.db.log("Job created", jid)
        return jid

    def recover(self):
        """Release jobs whose worker died (crash, power cut, closed terminal)."""
        for j in self.db.q("SELECT id, worker FROM jobs WHERE status='running'"):
            pid, _, born = (j["worker"] or "0:0").partition(":")
            try:
                alive = abs(psutil.Process(int(pid)).create_time() - float(born)) < 2
            except (psutil.Error, ValueError):
                alive = False
            if not alive and self.crashed(j["id"]) >= CRASHES:
                self.db.run("UPDATE stages SET status='failed', error=? WHERE job_id=? AND status='running'", f"The computer or the program stopped {CRASHES} times at the same place", j["id"])
                self.set(j["id"], "failed")
                self.db.log(f"Set aside: work on this video stopped {CRASHES} times at the same place. Finished work is kept.", j["id"], level="error")
            elif not alive:
                self.db.run("UPDATE stages SET status='pending', attempts=max(0,attempts-1) WHERE job_id=? AND status='running'", j["id"])
                self.set(j["id"], "queued")
                self.db.log("Recovered after an interruption; finished work kept", j["id"], level="warn")

    def crashed(self, jid):
        """How often in a row this video's worker died without getting any further."""
        s = self.db.one("SELECT name, progress FROM stages WHERE job_id=? AND status='running'", jid) or {}
        at = [s.get("name"), (json.loads(s["progress"]) if s.get("progress") else {}).get("done", 0)]

        def more(all_):
            n, *was = all_.get(jid, [0, None, None])
            return {**all_, jid: [n + 1 if was == at else 1, *at]}
        return self.db.change("crashes", more, {})[jid][0]

    def set(self, jid, status):
        self.db.run("UPDATE jobs SET status=?, updated=? WHERE id=?", status, time.time(), jid)

    def claim(self, jid=None, part=None):
        """part: "write" takes only jobs whose script is not written yet, "make" only the others, None takes any."""
        want = {"write": " AND id NOT IN (%s)", "make": " AND id IN (%s)"}.get(part, "") % (("SELECT job_id FROM stages WHERE name='storyboard' AND status='done'",) if part else ())
        me = f"{os.getpid()}:{psutil.Process().create_time()}"
        held = [] if jid else [k for k, h in (self.db.get("hold") or {}).items() if h["until"] > time.time()]
        want += f" AND id NOT IN ({','.join('?' * len(held))})"
        with self.db.tx() as c:
            c.execute("BEGIN IMMEDIATE")
            r = c.execute(f"SELECT id FROM jobs WHERE status='queued' AND (? IS NULL OR id=?){want} ORDER BY priority DESC, created LIMIT 1", (jid, jid, *held)).fetchone()
            if not r:
                return None
            c.execute("UPDATE jobs SET status='running', worker=?, updated=? WHERE id=?", (me, time.time(), r["id"]))
            return r["id"]

    def check_pause(self, jid):
        if self.db.get("paused") or self.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] in ("paused", "cancelled"):
            raise Paused

    def out(self, jid, stage):
        r = self.db.one("SELECT output FROM stages WHERE job_id=? AND name=? AND status='done'", jid, stage)
        return json.loads(r["output"]) if r and r["output"] else None

    def progress(self, jid, stage, done, total, note=""):
        self.db.run("UPDATE stages SET progress=? WHERE job_id=? AND name=?", json.dumps({"done": done, "total": total, "note": note, "at": time.time()}), jid, stage)

    def rewind(self, jid, stage):
        """Redo from a stage onward."""
        if STAGES.index(stage) <= STAGES.index("storyboard"):
            self.forget("shots", jid)  # what was changed belongs to the old scenes
        for s in STAGES[STAGES.index(stage):]:
            self.db.run("UPDATE stages SET status='pending', attempts=0, error=NULL, progress=NULL WHERE job_id=? AND name=?", jid, s)

    # ------------------------------------------------------------ run
    def run(self, jid=None, part=None):
        self.recover()
        self.refresh()
        if self.db.get("paused"):
            return None
        jid = self.claim(jid, part)
        if not jid:
            return None
        try:
            while True:
                nxt = next((s for s in STAGES if self.db.one("SELECT status FROM stages WHERE job_id=? AND name=?", jid, s)["status"] != "done"), None)
                if nxt is None:
                    break
                self.check_pause(jid)
                if nxt == "narration" and (self.cfg["approve_scripts"] or (self.out(jid, "script") or {}).get("by_owner")) and not self.script_ok(jid):
                    self.set(jid, "script review")
                    self.db.log("Script ready; waiting for your OK before anything is recorded or rendered", jid, "script")
                    return jid
                if nxt == "animation" and self.shows_pictures() and not self.pictures_ok(jid):
                    self.set(jid, "picture review")
                    self.db.log("Storyboard ready; waiting for your OK before it is rendered", jid, "previews")
                    return jid
                if part == "write" and nxt == "narration":
                    self.set(jid, "queued")  # the renderer takes it from here
                    return jid
                if not self.stage(jid, nxt):
                    return jid
            q = self.out(jid, "quality")
            self.set(jid, "awaiting approval" if q["passed"] else "failed")
            self.db.log(f"Finished: quality {q['score']}/100, " + ("waiting for your approval" if q["passed"] else "did not pass"), jid)
        except Paused:
            self.db.run("UPDATE stages SET status='pending', attempts=max(0,attempts-1) WHERE job_id=? AND status='running'", jid)
            if self.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "running":
                self.set(jid, "queued")
            self.db.log("Paused; finished work kept", jid)
        return jid

    def stage(self, jid, name):
        a = self.db.one("SELECT attempts FROM stages WHERE job_id=? AND name=?", jid, name)["attempts"]
        self.db.run("UPDATE stages SET status='running', attempts=?, started=?, error=NULL WHERE job_id=? AND name=?", a + 1, time.time(), jid, name)
        t, cpu = time.time(), _cpu()
        try:
            res = getattr(self, "do_" + name)(jid)
        except Paused:
            raise
        except NeedsVoices as e:
            self.db.run("UPDATE stages SET status='pending', attempts=?, error=NULL, wall=wall+? WHERE job_id=? AND name=?", a, time.time() - t, jid, name)
            self.set(jid, "needs voices")
            self.db.log(f"Waiting for its voices to be recorded elsewhere: {e}", jid, name, "warn")
            return False
        except (ModelUnavailable, net.Offline) as e:
            if self.hold(jid, name, a, e, time.time() - t):
                return False
            raise_to_owner = e
        except Exception as e:
            raise_to_owner = e
        else:
            raise_to_owner = None
        if raise_to_owner:
            e = raise_to_owner
            self.db.log("".join(traceback.format_exception(e)), jid, name, "error")
            final = a + 1 > self.cfg["stage_retries"]
            self.db.run("UPDATE stages SET status=?, error=?, wall=wall+? WHERE job_id=? AND name=?", "failed" if final else "pending", f"{type(e).__name__}: {e}", time.time() - t, jid, name)
            if final:
                self.set(jid, "failed")
                self.db.log("Stopped after repeated failures. Earlier stages are saved; use Retry when fixed.", jid, name, "error")
                return False
            return True
        self.db.run("UPDATE stages SET status='done', finished=?, wall=wall+?, cpu=cpu+?, output=? WHERE job_id=? AND name=?",
                    time.time(), time.time() - t, _cpu() - cpu, json.dumps(res), jid, name)
        self.db.log(f"Done in {time.time() - t:.0f}s", jid, name)
        self.forget("hold", jid)
        self.forget("crashes", jid)
        if name == "quality" and not res["passed"]:
            return self.repair(jid, res)
        return True

    def forget(self, key, jid):
        if jid in (self.db.get(key) or {}):
            self.db.change(key, lambda d: {k: v for k, v in (d or {}).items() if k != jid})

    def hold(self, jid, name, attempts, e, wall):
        """The internet or the writing model is away. That is not the video's fault: it waits its turn and is tried again by itself."""
        kind = "model" if isinstance(e, ModelUnavailable) else "net"
        hold = self.db.get("hold") or {}
        n = hold.get(jid, {}).get("n", 0)
        if kind == "net" and n >= 12:  # about five hours: more likely one address that is gone
            self.forget("hold", jid)
            return False
        wait = HOLD[min(n, len(HOLD) - 1)]
        self.db.change("hold", lambda d: {**(d or {}), jid: {"until": time.time() + 60 * wait, "n": n + 1, "why": kind}})
        self.db.run("UPDATE stages SET status='pending', attempts=?, error=NULL, wall=wall+? WHERE job_id=? AND name=?", attempts, wall, jid, name)
        self.set(jid, "queued")
        self.db.log(f"Waiting {wait} minutes: {e}", jid, name, "warn")
        return True

    def repair(self, jid, res):
        n = self.db.one("SELECT repairs FROM jobs WHERE id=?", jid)["repairs"]
        why = "; ".join(f"{c['name']} ({c['detail']})" for c in res["checks"] if not c["ok"] and c["critical"])
        if n >= self.cfg["repair_limit"] or not res["repair_from"]:
            self.db.log(f"Quality failed and the repair limit is reached: {why}", jid, "quality", "error")
            return True
        if res["repair_from"] in ("script", "storyboard") and ((self.out(jid, "research") or {}).get("by_hand") or (self.out(jid, "script") or {}).get("by_owner")):
            self.db.log(f"Quality failed: {why}. This script was written by hand, so it is left as it is and the video is kept", jid, "quality", "error")
            return True
        self.db.run("UPDATE jobs SET repairs=repairs+1 WHERE id=?", jid)
        self.db.log(f"Quality failed: {why}. Repairing from '{res['repair_from']}' ({n + 1} of {self.cfg['repair_limit']})", jid, "quality", "warn")
        if res["repair_from"] in ("script", "storyboard", "animation"):
            bad = {w for c in res["checks"] if not c["ok"] and c["critical"] for w in re.findall(r"\bS\d+[a-z]?\b", str(c["detail"]))} if res["repair_from"] == "animation" else set()
            for f in [self.folder(jid) / "frames" / b for b in sorted(bad)] or [self.folder(jid) / "frames"]:
                shutil.rmtree(f, ignore_errors=True)  # made by this job; only the faulty shots are drawn again when they are known
        self.rewind(jid, res["repair_from"])
        return True

    # ------------------------------------------------------------ stages
    def topic(self, jid):
        return self.db.one("SELECT t.* FROM topics t JOIN jobs j ON j.topic_id=t.id WHERE j.id=?", jid)

    def do_research(self, jid):
        t = self.topic(jid)
        if comedy.on(self.cfg):
            return {"claims": 0, "made_up": True}  # a made-up story: there is nothing to look up
        have = research.usable(self.db, t["id"])
        if len(have) >= 6:
            return {"claims": len(have), "reused": True}
        return research.research(self.db, self.llm, t, jid)

    def do_script(self, jid):
        t = self.topic(jid)
        if comedy.on(self.cfg):
            n = self.db.one("SELECT attempts FROM stages WHERE job_id=? AND name='script'", jid)["attempts"]
            return comedy.own(self, jid) or comedy.write(self, {**t, "job": jid}, seed=sum(map(ord, jid)) + 50 * n + self.db.one("SELECT count(*) n FROM reviews WHERE job_id=?", jid)["n"])
        mine = planner.own_script(self, jid, research.usable(self.db, t["id"]))
        if mine:
            self.db.log("Using your own script", jid, "script")
            return mine
        styles = list(writer.HOOKS)  # rotate openings so results can be compared later
        hook = styles[self.db.one("SELECT count(*) n FROM jobs WHERE id<>?", jid)["n"] % 3]
        pen = self.llm.writer(self.cfg["writer_model"])
        self.db.log(f"Writing with {pen.model}", jid, "script")
        if pen is not self.llm:
            self.llm.unload()  # one model in memory at a time
        return writer.write(self.db, pen, t, research.usable(self.db, t["id"]), hook, jid,
                            seed=11 + 50 * self.db.one("SELECT attempts FROM stages WHERE job_id=? AND name='script'", jid)["attempts"])  # a retry must not repeat itself

    def do_storyboard(self, jid):
        t = self.topic(jid)
        if comedy.on(self.cfg):
            return comedy.direct(self.out(jid, "script"), sum(map(ord, jid)))
        self.llm.writer(self.cfg["writer_model"]).unload()
        b = writer.storyboard(self.db, self.llm, t, self.out(jid, "script"), research.usable(self.db, t["id"]), jid)
        self.llm.unload()
        return b

    def actors(self, jid, shots):
        """The lines as acted by the voice actors. None only when the owner chose the plain voices: they never take over by themselves."""
        from . import actor
        say = lambda m, level="info": self.db.log(m, jid, "narration", level)  # noqa: E731
        if not self.cfg["voice_actors"]:
            return None
        loud, folder = self.cfg["swearing"] == "loud", self.folder(jid) / "takes"
        how = "full"
        if actor.missing(shots, folder, loud):  # a video whose full recordings are all here keeps them
            how = self.cfg["voice_engine"]
            if actor.missing(shots, folder, loud, how):
                if why := actor.able(how):
                    raise NeedsVoices(why)
                actor.install(say, how)
        return actor.act(shots, folder, lambda a, b: self.progress(jid, "narration", a, b, "voices"), say, loud, how)

    def do_narration(self, jid):
        from . import voice
        board, wav = self.out(jid, "storyboard"), self.folder(jid) / "narration.wav"
        if comedy.on(self.cfg):
            waves = self.actors(jid, board["shots"])
            sec, words, matched, talk = comedy.perform(board["shots"], wav, waves=waves, loud=self.cfg["swearing"] == "loud")
            return {"seconds": sec, "shots": board["shots"], "words": words, "matched": matched, "talk": talk, "lips": comedy.lips(words, len(talk), loud=self.cfg["swearing"] == "loud"), "acted": bool(waves)}
        if not self.cfg["host"]:  # a channel without Milo: nobody on screen, nobody meowing
            for s in board["shots"]:
                s["host"] = {**(s.get("host") or {}), "on": False, "meow": False}
        sec = voice.narrate(board["shots"], self.cfg, wav)
        words, matched = voice.align(board["shots"], voice.listen(wav))
        (self.folder(jid) / "storyboard.json").write_text(json.dumps(board, indent=1))
        return {"seconds": sec, "shots": board["shots"], "words": words, "matched": matched}

    def spec(self, jid, s, **kw):
        c = self.cfg
        if s["template"] == "sitcom":
            return comedy.spec(self, jid, s, **kw)
        w = c["render_width"]
        from .edit import OVERLAP
        n = round((s["start"] + s["duration"]) * c["fps"]) - round(s["start"] * c["fps"]) + OVERLAP + 2 * c["frame_step"]
        host = None
        if c["host"] and s.get("host", {}).get("on"):
            host = {k: s["host"][k] for k in ("front", "action", "mood")} | {"meow": s.get("meow_at")}
        pic = self.picture(jid, s, n) if s.get("picture") else None
        plan = angles(n, pic, s["seed"], bool(host)) if c["camera_cuts"] and (host or c["host"]) and s["template"] != "white_stage" else [[0, "main"]]
        samples = ((self.out(jid, "previews") or {}).get("samples") or {}).get(s["id"], c["samples"])
        return {"host": host, "picture": pic, "look": c["look"], "cuts": plan, "template": s["template"], "params": s["params"], "move": s["camera_move"], "amount": s["camera_amount"], "seed": s["seed"], "frames": n, "fps": c["fps"], "step": c["frame_step"],
                "width": w, "height": w * 16 // 9, "samples": samples, "engine": c["engine"], "edge": c["edge_light"],
                "parts": parts(n, plan, c["frame_step"], w, samples, s["start"] < .5, c["crisp"], spin((host or {}).get("action"), n, c["fps"])), **kw}

    def picture(self, jid, s, n):
        """The real photograph for a shot, cut out and timed to the word that names it."""
        from . import pictures
        a, b = pictures.window(s, self.out(jid, "narration")["words"])
        f = self.folder(jid) / "pictures" / f"{s['id']}.png"
        f.parent.mkdir(exist_ok=True)
        im = pictures.load(s["picture"])
        im.thumbnail((1400, 1400))
        im.save(f)
        fps = self.cfg["fps"]
        return {"file": str(f), "label": pictures.KINDS[s["picture"]["kind"]], "font": str(config.FONTS / "Anton-Regular.ttf"), "from": max(0, round((a - s["start"]) * fps)), "to": min(n - 1, round((b - s["start"]) * fps))}

    def blender(self, jid, spec, tag, on_frame=lambda *_: None, limit=None):
        """limit: seconds until it is given up; a graphics card that hangs never answers by itself."""
        f = self.folder(jid) / "specs" / f"{tag}.json"
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps(spec))
        p = subprocess.Popen([config.blender_python(), str(config.ROOT / "blender" / "render.py"), str(f)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=config.ROOT)
        tail, late = [], threading.Event()
        clock = threading.Timer(limit or 0, lambda: (late.set(), p.kill()))
        if limit:
            clock.start()
        try:
            for line in p.stdout:
                if line.startswith('{"frame"'):
                    on_frame(json.loads(line))
                else:
                    tail = (tail + [line])[-25:]
            if p.wait():
                if late.is_set():
                    raise RuntimeError(f"no answer after {limit} seconds")
                raise RuntimeError("Blender stopped: " + "".join(tail)[-1500:])
        finally:
            clock.cancel()
            if p.poll() is None:
                p.terminate()
                p.wait()

    def do_previews(self, jid):
        """One finished-look still per shot, checked before hours of rendering are spent."""
        shots, d = self.shots(jid), self.folder(jid) / "previews"
        done = json.loads((d / "done.json").read_text()) if (d / "done.json").exists() else {}  # only what changed is drawn again
        d.mkdir(exist_ok=True)
        for f in d.glob("S*"):
            if f.stem not in {s["id"] for s in shots}:
                shutil.rmtree(f) if f.is_dir() else f.unlink()
        res, picked, tested, auto = [], {}, {}, self.cfg["auto_samples"] and self.cfg["engine"].startswith("cycles")
        for i, s in enumerate(shots):
            self.check_pause(jid)
            sp = {**self.spec(jid, s), "parts": None}
            sig = hashlib.sha1(_placeless(json.dumps({k: v for k, v in sp.items() if k != "samples"}, sort_keys=True)).encode()).hexdigest()
            old = done.get(s["id"])
            if old and old["sig"] == sig and (d / f"{s['id']}.png").exists():
                res.append(old["res"])
                if old.get("samples"):
                    picked[s["id"]] = tested[(s.get("place"), s.get("night")) if s["template"] == "sitcom" else s["id"]] = old["samples"]
                self.progress(jid, "previews", i + 1, len(shots), s["template"])
                continue
            trouble = was = []
            shutil.rmtree(d / s["id"], ignore_errors=True)
            at = int(sp["frames"] * .62)
            place = (s.get("place"), s.get("night")) if s["template"] == "sitcom" else s["id"]  # thirty cuts in four places: each place is tested once
            test = auto and place not in tested
            self.blender(jid, {**sp, "only": [at], "out": str(d / s["id"]), **({"samples": TESTED, "try": LEAN[:2]} if test else {"samples": tested[place]} if auto else {})}, "preview-" + s["id"])
            if test:
                marks = {k: rough(d / s["id"] / f"try{k}.png", d / s["id"] / f"{at:05d}.png") for k in LEAN[:2]}
                tested[place] = next((k for k in LEAN[:2] if marks[k] < CLEAN), LEAN[2])
            if auto:
                picked[s["id"]] = tested[place]
            if s["template"] == "sitcom" and (seen := eyes.read(d / s["id"])):
                cam, trouble, was = eyes.settle(s, seen, lambda x: self.glance(jid, x, d / s["id"]))
                if cam != s["camera"]:
                    new = {k: v for k, v in cam.items() if s["camera"].get(k) != v}
                    self.db.change("shots", lambda q, new=new, s=s: _changed(q, jid, s["id"], new))
                    s["camera"] = cam
                    self.db.log(f"{s['id']}: {was[0][2]}. The camera was moved", jid, "previews")
                    (d / s["id"] / f"{at:05d}.png").unlink()
                    sp = {**self.spec(jid, s), "parts": None}
                    sig = hashlib.sha1(_placeless(json.dumps({k: v for k, v in sp.items() if k != "samples"}, sort_keys=True)).encode()).hexdigest()
                    self.blender(jid, {**sp, "only": [at], "out": str(d / s["id"]), **({"samples": tested[place]} if auto else {})}, "preview-" + s["id"])
                    seen = eyes.read(d / s["id"])
                trouble = trouble + eyes.light(s, seen, d / s["id"] / f"{at:05d}.png")
            ok, m = qc.frame_ok(d / s["id"] / f"{at:05d}.png")
            if not ok:
                raise RuntimeError(f"{s['id']} ({s['template']}) preview is too dark or empty: {m}")
            shutil.copy(d / s["id"] / f"{at:05d}.png", d / f"{s['id']}.png")
            shutil.rmtree(d / s["id"])
            res.append({"shot": s["id"], "image": f"previews/{s['id']}.png", **m, **({"trouble": [t[2] for t in trouble]} if trouble else {}), **({"was": [t[2] for t in was]} if was else {})})
            done[s["id"]] = {"sig": sig, "res": res[-1], "samples": picked.get(s["id"])}
            (d / "done.json").write_text(json.dumps(done))
            self.progress(jid, "previews", i + 1, len(shots), s["template"])
        return {"previews": res, "samples": picked}

    def glance(self, jid, s, folder):
        """What another camera would see: where the heads are, without drawing anything. About two seconds."""
        self.blender(jid, {**self.spec(jid, s), "parts": None, "look_only": True, "out": str(folder)}, "glance-" + s["id"], limit=300)
        return eyes.read(folder)

    def do_animation(self, jid):
        shots, d = self.shots(jid), self.folder(jid) / "frames"
        specs = [(s, self.keep(self.spec(jid, s, out=str(d / s["id"])))) for s in shots]
        want = {s["id"]: len(frames_of(sp)) for s, sp in specs}
        for s, sp in specs:  # frames from an older version of the shot must not leak in
            mark, sig = d / s["id"] / "spec.json", json.dumps(sp, sort_keys=True)
            if mark.exists() and _placeless(mark.read_text()) != _placeless(sig):
                shutil.rmtree(d / s["id"])
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(sig)
        count = lambda: sum(len(list((d / k).glob("[0-9]*.png"))) for k in want)
        load = sum(weight(f, sp) for s, sp in specs for f in frames_of(sp) if not (d / s["id"] / f"{f:05d}.png").exists())
        need, state = sum(want.values()), {"n": count(), "sec": 0.0, "k": 0, "load": load}
        for s, sp in specs:
            def tick(e, s=s, sp=sp):
                state["n"] += 1
                state["sec"] += e["sec"] / weight(e["frame"], sp)
                state["k"] += 1
                state["load"] -= weight(e["frame"], sp)
                left = state["load"] * state["sec"] / state["k"]
                self.progress(jid, "animation", state["n"], need, f"{s['id']} {s['template']}, about {max(1, left / 60):.0f} min left")
                if state["k"] % 5 == 0:
                    self.check_pause(jid)
            self.blender(jid, sp, s["id"], tick)
        if count() < need:
            raise RuntimeError(f"Only {count()} of {need} frames were rendered")
        return {"frames": need, "seconds_per_frame": round(state["sec"] / max(1, state["k"]), 2)}

    def keep(self, sp):
        """A shot that is partly rendered is finished the way it was begun, so an update never throws hours of work away."""
        mark = Path(sp["out"]) / "spec.json"
        if not mark.exists() or not any(mark.parent.glob("[0-9]*.png")):
            return sp
        old, how = json.loads(mark.read_text()), ("samples", "parts", "edge", "width", "height")
        same = lambda x: _placeless(json.dumps({k: v for k, v in x.items() if k not in how}, sort_keys=True))
        return {**{k: v for k, v in sp.items() if k not in how}, **{k: old[k] for k in how if k in old}} if same(old) == same(sp) else sp

    def do_edit(self, jid):
        import soundfile as sf
        from . import edit, pictures, sound, trials
        n, d, t = self.out(jid, "narration"), self.folder(jid), self.topic(jid)
        script = self.out(jid, "script")
        if bad := edit.damaged(d / "frames"):  # half-written pictures: draw them again, or the film would skip them without a word
            for f in bad:
                f.unlink()
            self.db.log(f"{len(bad)} damaged pictures are drawn again", jid, "edit", "warn")
            self.do_animation(jid)
        v, sr = sf.read(d / "narration.wav", dtype="float32")
        if comedy.on(self.cfg):
            x, ratio = comedy.mix(v, n["shots"], sum(map(ord, jid)), script.get("season"))
            edit.master(x, sr, d / "mix.wav")
            r = edit.assemble(n["shots"], n["words"], d / "frames", d / "mix.wav", d / "final.mp4", trials.dressed(self, jid), 0, t["title"], lambda a, b: (self.progress(jid, "edit", a, b), self.check_pause(jid)))
            self.cover(jid, n["shots"], script["title"])
            (d / "description.txt").write_text(f"{script['description']} " + " ".join("#" + h for h in script["hashtags"]) + "\n")
            return {**r, "voice_over_bed_db": round(ratio, 1), "video": "final.mp4", "cover": "cover.jpg"}
        photos = [pictures.window(s, n["words"])[0] for s in n["shots"] if s.get("picture")]
        x, ratio = sound.mix(v, n["shots"], sum(map(ord, jid)), sound.mood(t["category"], script.get("music")), photos)
        edit.master(x, sr, d / "mix.wav")
        num = self.db.one("SELECT count(*) n FROM jobs WHERE created<=(SELECT created FROM jobs WHERE id=?)", jid)["n"]
        r = edit.assemble(n["shots"], n["words"], d / "frames", d / "mix.wav", d / "final.mp4", self.cfg, num, t["title"], lambda a, b: (self.progress(jid, "edit", a, b), self.check_pause(jid)))
        self.cover(jid, n["shots"], script["title"])
        srcs = {c["source_url"]: c["source_title"] for c in research.citable(self.db, t["id"]) if any(c["id"] in s["fact_ids"] for s in n["shots"])}
        tags = " ".join("#" + "".join(ch for ch in h if ch.isalnum()) for h in script["hashtags"])
        pics = sorted({f"- {s['picture']['credit']}, public domain, images.nasa.gov/details/{s['picture']['paper'][5:]}, cropped" if s["picture"]["paper"].startswith("nasa:") else f"- {s['picture']['credit']}, public domain, https://collections.library.yale.edu/catalog/{s['picture']['paper'][5:].split('/')[0]}, cropped" if s["picture"]["paper"].startswith("yale:") else f"- {s['picture']['credit']} 4.0, https://doi.org/{s['picture']['doi']}, cropped" for s in n["shots"] if s.get("picture")})
        pics = "\n\nReal pictures" + (" (https://creativecommons.org/licenses/by/4.0/)" if any(" 4.0, " in p for p in pics) else "") + ":\n" + "\n".join(pics) if pics else ""
        pics += "".join(f"\n\nReal recording:\n- {s['recording']['credit']}, {s['recording']['url']}" for s in n["shots"] if s.get("recording"))
        (d / "description.txt").write_text(f"{script['title']}\n\n{script['description']}\n\nSources:\n" + "\n".join(f"- {b}\n  {a}" for a, b in srcs.items()) + pics + f"\n\nAnimated reconstruction. Narration is a synthetic voice.\n\n{tags}\n")
        return {**r, "voice_over_bed_db": round(ratio, 1), "video": "final.mp4", "cover": "cover.jpg"}

    def cover(self, jid, shots, title):
        """The picture people see before they press play: the owner's choice, or the strongest one."""
        from . import edit
        d, mine = self.folder(jid), (self.db.get("covers") or {}).get(jid)
        if mine in {s["id"] for s in shots}:
            best = mine
        elif comedy.on(self.cfg):
            best = comedy.poster(shots)
        else:
            best = max(shots, key=lambda s: qc.frame_ok(d / "previews" / f"{s['id']}.png")[1]["std"])["id"]
        edit.cover(d / "previews" / f"{best}.png", title, self.cfg, d / "cover.jpg")
        return best

    def choose_cover(self, jid, shot):
        n = self.out(jid, "narration")
        if not n or shot not in {s["id"] for s in n["shots"]} or not (self.folder(jid) / "previews" / f"{shot}.png").exists():
            raise ValueError("There is no such picture")
        self.db.change("covers", lambda d: {**(d or {}), jid: shot})
        if self.out(jid, "edit"):
            self.cover(jid, n["shots"], self.out(jid, "script")["title"])

    def do_quality(self, jid):
        n = self.out(jid, "narration")
        r = qc.inspect(self.db, self.topic(jid)["id"], self.folder(jid) / "final.mp4", {"shots": n["shots"]}, n, self.out(jid, "edit"), self.cfg)
        self.db.run("UPDATE jobs SET quality=? WHERE id=?", json.dumps(r), jid)
        return r

    # ------------------------------------------------------------ decisions
    def script_ok(self, jid):
        """True if a person approved this script after it was last written."""
        r = self.db.one("SELECT max(ts) t FROM reviews WHERE job_id=? AND decision='script approved'", jid)["t"]
        return r is not None and r >= (self.db.one("SELECT finished FROM stages WHERE job_id=? AND name='storyboard'", jid)["finished"] or 0)

    def shows_pictures(self):
        return comedy.on(self.cfg) if self.cfg["approve_pictures"] is None else self.cfg["approve_pictures"]

    def pictures_ok(self, jid):
        """True if a person approved these pictures after they were last drawn, or rendering had already begun."""
        if self.db.one("SELECT progress FROM stages WHERE job_id=? AND name='animation'", jid)["progress"]:
            return True
        r = self.db.one("SELECT max(ts) t FROM reviews WHERE job_id=? AND decision='pictures approved'", jid)["t"]
        return r is not None and r >= (self.db.one("SELECT finished FROM stages WHERE job_id=? AND name='previews'", jid)["finished"] or 0)

    def review_pictures(self, jid, decision, changes=None):
        """approved: it is rendered. redraw: changes = {shot: {"kind": ..., "light": ...}}, only those pictures are drawn again. rejected: the video is dropped."""
        j = self.db.one("SELECT status FROM jobs WHERE id=?", jid)
        if not j or j["status"] != "picture review":
            raise ValueError("These pictures are not waiting for a decision")
        if decision not in ("approved", "rejected", "redraw"):
            raise ValueError("Unknown decision")
        if decision == "redraw":
            shots = {s["id"]: s for s in self.shots(jid)}
            new = {}
            for sid, c in (changes or {}).items():
                if sid not in shots or not isinstance(c, dict):
                    raise ValueError("There is no such picture")
                x = {}
                if c.get("kind") in ("close", "two", "wide", "full", "low"):
                    if c["kind"] == "two" and len(shots[sid]["cast"]) < 2:
                        raise ValueError("There is only one person in that scene")
                    x["camera"] = {"kind": c["kind"], "turn": 0, "back": 1}
                if c.get("light") in comedy.LIGHTS:
                    x["light"] = c["light"]
                if x:
                    new[sid] = x
            if not new:
                raise ValueError("Choose what should be different first")

            def put(d):
                d = d or {}
                mine = d.setdefault(jid, {})
                for sid, x in new.items():
                    old = mine.get(sid, {})
                    mine[sid] = {**old, **x, "owner": True}
                return d
            self.db.change("shots", put)
            self.rewind(jid, "previews")
        self.db.run("INSERT INTO reviews(ts,job_id,decision,note) VALUES(?,?,?,?)", time.time(), jid, "pictures " + decision, json.dumps(changes) if changes else "")
        if decision == "rejected":
            self.db.run("UPDATE topics SET status='rejected' WHERE id=(SELECT topic_id FROM jobs WHERE id=?)", jid)
        self.set(jid, "rejected" if decision == "rejected" else "queued")

    def shots(self, jid):
        """The cuts as they are filmed: as written, with what the picture check and the owner changed."""
        shots, new = self.out(jid, "narration")["shots"], (self.db.get("shots") or {}).get(jid) or {}
        for s in shots:
            c = new.get(s["id"])
            if c and s["template"] == "sitcom":
                s["camera"] = {**s["camera"], **c.get("camera", {})}
                if "light" in c:
                    s["params"] = {**{k: v for k, v in s["params"].items() if k != "light"}, **({"light": c["light"]} if c["light"] else {})}
        return shots

    def review_script(self, jid, decision):
        j = self.db.one("SELECT status FROM jobs WHERE id=?", jid)
        if not j or j["status"] != "script review":
            raise ValueError("This script is not waiting for a decision")
        if decision not in ("approved", "rejected", "rewrite"):
            raise ValueError("Unknown decision")
        if decision == "approved" and (bad := planner.issues(self, jid)):
            raise ValueError("Fix the script first. " + " ".join(bad))
        self.db.run("INSERT INTO reviews(ts,job_id,decision,note) VALUES(?,?,?,?)", time.time(), jid, "script " + decision, "")
        if decision == "rejected":
            self.db.run("UPDATE topics SET status='rejected' WHERE id=(SELECT topic_id FROM jobs WHERE id=?)", jid)
        if decision == "rewrite":
            self.db.run("UPDATE plans SET own=0 WHERE job_id=?", jid)  # the studio writes it this time
            self.rewind(jid, "script")
        self.set(jid, "rejected" if decision == "rejected" else "queued")

    def review(self, jid, decision, note=""):
        j = self.db.one("SELECT status FROM jobs WHERE id=?", jid)
        if not j or j["status"] not in ("awaiting approval", "approved", "rejected"):
            raise ValueError("Only finished videos can be reviewed")
        out = self.db.one("SELECT posted, video_id FROM posts WHERE job_id=?", jid)
        if out and decision != "approved":  # the studio cannot take a video back; saying "rejected" here would only hide that it goes public
            when = time.strftime("%A %d %B at %H:%M", time.localtime(out["posted"]))
            raise ValueError(f"This video is already posted (since {when}). Delete it there first, then press “I deleted it”." if out["posted"] <= time.time() or comedy.on(self.cfg) else
                             f"This video is already at YouTube and goes public on {when}. Open YouTube Studio, delete it or set it to private, then press “I deleted it”.")
        if decision == "revise":
            stage = note if note in STAGES else None
            if not stage:
                raise ValueError("Choose which stage to redo")
            if stage in ("research", "script", "storyboard", "animation"):
                shutil.rmtree(self.folder(jid) / "frames", ignore_errors=True)
            self.rewind(jid, stage)
            self.db.run("UPDATE jobs SET repairs=0 WHERE id=?", jid)
            self.set(jid, "queued")
        elif decision in ("approved", "rejected"):
            self.forget("post_tries", jid)
            self.set(jid, decision)
            self.db.run("UPDATE topics SET status=? WHERE id=(SELECT topic_id FROM jobs WHERE id=?)", "covered" if decision == "approved" else "rejected", jid)
        else:
            raise ValueError("Unknown decision")
        self.db.run("INSERT INTO reviews(ts,job_id,decision,note) VALUES(?,?,?,?)", time.time(), jid, decision, note)

    def retry(self, jid):
        if self.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] in ("failed", "paused", "needs voices"):
            self.forget("hold", jid)
            self.forget("crashes", jid)
            self.db.run("UPDATE stages SET status='pending', attempts=0, error=NULL WHERE job_id=? AND status IN ('failed','running')", jid)
            q = self.out(jid, "quality")
            if q and not q["passed"]:
                self.rewind(jid, q["repair_from"] or "edit")
            self.set(jid, "queued")

    def taken_back(self, jid):
        """The owner deleted a posted video on its platform. It needs a new OK before it can go out again."""
        if not self.db.one("SELECT 1 FROM posts WHERE job_id=?", jid):
            raise ValueError("This video is not posted")
        self.db.run("DELETE FROM posts WHERE job_id=?", jid)
        self.set(jid, "awaiting approval")
        self.db.run("INSERT INTO reviews(ts,job_id,decision,note) VALUES(?,?,'taken back','')", time.time(), jid)
        self.db.log("The owner deleted this video where it was posted. It waits for a new decision.", jid)

    def voices_arrived(self):
        """Videos whose recordings are all here now go on. Returns how many."""
        from . import actor
        n = 0
        for j in self.db.q("SELECT id FROM jobs WHERE status='needs voices'"):
            shots = (self.out(j["id"], "storyboard") or {}).get("shots") or []
            how, here = self.cfg["voice_engine"], lambda how: not actor.missing(shots, self.folder(j["id"]) / "takes", self.cfg["swearing"] == "loud", how)  # noqa: B023
            if not self.cfg["voice_actors"] or actor.able(how) is None or here("full") or here(how):
                self.set(j["id"], "queued")
                n += 1
        return n

    def next_topic(self):
        """Best topic, with a push away from categories used in the last few videos."""
        if comedy.on(self.cfg):
            return comedy.turn(self, self.db.q("SELECT * FROM topics WHERE status IN ('candidate','researched')"))
        recent = [r["category"] for r in self.db.q("SELECT t.category FROM jobs j JOIN topics t ON t.id=j.topic_id ORDER BY j.created DESC LIMIT 3")]
        ts = self.db.q("SELECT * FROM topics WHERE status IN ('candidate','researched')")
        return max(ts, key=lambda t: t["total"] - 12 * recent.count(t["category"]), default=None)


def _changed(all_, jid, sid, camera):
    all_ = all_ or {}
    mine = all_.setdefault(jid, {}).setdefault(sid, {})
    mine["camera"] = {**mine.get("camera", {}), **camera}
    return all_


def _placeless(spec):
    """A shot's settings without the folder the studio sits in, so moving the studio does not redo finished frames."""
    return re.sub(r'"[^"]*/((?:data/)?jobs/|assets/)', r'"\1', spec).replace('"data/jobs/', '"jobs/')


def _cpu():
    a, b = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime
