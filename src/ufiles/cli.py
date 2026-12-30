"""ufiles: command line for the studio."""
import argparse
import json
import sys
import time

from . import config
from .db import DB
from .pipeline import STAGES, Studio


def main(argv=None):
    p = argparse.ArgumentParser(prog="ufiles", description="The Unknown Files studio")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("doctor", help="check that everything needed is installed")
    s.add_parser("dashboard", help="open the studio at http://127.0.0.1:8765").add_argument("--port", type=int, default=8765)
    s.add_parser("port", help="the first free address for the studio page")
    d = s.add_parser("discover", help="find new topics")
    d.add_argument("--category", choices=config.CATEGORIES)
    s.add_parser("topics", help="list topics, best first")
    m = s.add_parser("make", help="produce one video now")
    m.add_argument("--topic", type=int, help="topic number (default: the best available)")
    w = s.add_parser("work", help="run queued jobs")
    w.add_argument("--forever", action="store_true", help="stay open and keep the stock of videos topped up")
    s.add_parser("status", help="show jobs")
    for name, h in (("pause", "stop all work safely"), ("resume", "carry on")):
        s.add_parser(name, help=h)
    r = s.add_parser("retry", help="retry a failed job")
    r.add_argument("job")
    y = s.add_parser("say", help="hear how the narrator says something")
    y.add_argument("text")
    v = s.add_parser("voices", help="move acted recordings between computers")
    v.add_argument("do", choices=["pack", "bring"])
    v.add_argument("what", nargs="?", help="pack: the video's number; bring: the file (default: the newest in Downloads)")
    k = s.add_parser("backup", help="safety copies of the studio's history")
    k.add_argument("do", choices=["now", "list", "restore"], nargs="?", default="now")
    k.add_argument("name", nargs="?", help="restore: a name from the list")
    b = s.add_parser("story", help="load a hand-directed story file; it waits for your OK before anything renders")
    b.add_argument("file")
    b.add_argument("--go", action="store_true", help="approve the script and put it in the queue")
    b.add_argument("--first", action="store_true", help="make it before everything else that is waiting")
    yt = s.add_parser("youtube", help="link to your channel")
    yt.add_argument("do", choices=["connect", "sync", "disconnect"])
    yt.add_argument("file", nargs="?", help="connect: the client file downloaded from Google Cloud (first time only)")
    bn = s.add_parser("bench", help="time one frame in each renderer on this computer")
    bn.add_argument("--pick", action="store_true", help="use the faster one from now on")
    s.add_parser("write", help="write scripts until enough are waiting; runs beside the renderer")
    ap = s.add_parser("autopilot", help="keep writing scripts; every script and video still waits for your OK")
    ap.add_argument("state", choices=["on", "off"])
    a = p.parse_args(argv)
    if a.cmd == "doctor":
        return doctor()
    if a.cmd == "port":
        import socket
        for n in range(8765, 8775):
            with socket.socket() as k:
                k.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    k.bind(("127.0.0.1", n))
                except OSError:
                    continue
                return print(n)
        return 1
    st = Studio()
    if a.cmd == "dashboard":
        from .server import serve
        serve(st, a.port)
    elif a.cmd == "discover":
        from . import comedy
        from .research import discover
        cat = a.category or min(config.CATEGORIES, key=lambda c: st.db.one("SELECT count(*) n FROM topics WHERE category=?", c)["n"])
        print(f"{len(comedy.ideas(st, cat) if comedy.on(st.cfg) else discover(st.db, st.llm, cat))} new topics in {cat}")
    elif a.cmd == "topics":
        for t in st.db.q("SELECT * FROM topics ORDER BY total DESC"):
            print(f"{t['id']:>4}  {t['total']:>5}  {t['status']:<14} {t['title']}")
    elif a.cmd == "make":
        t = a.topic or (st.next_topic() or {}).get("id")
        if not t:
            return print("No topics yet. Run: ufiles discover") or 1
        print("Finished", st.run(st.create(t, priority=10)))
    elif a.cmd == "work":
        work(st, a.forever)
    elif a.cmd == "status":
        for j in st.db.q("SELECT j.*, t.title FROM jobs j JOIN topics t ON t.id=j.topic_id ORDER BY created DESC"):
            now = st.db.one("SELECT name, status, progress, error FROM stages WHERE job_id=? AND status<>'done' ORDER BY CASE status WHEN 'running' THEN 0 WHEN 'failed' THEN 1 ELSE 2 END, rowid", j["id"])
            pr = json.loads(now["progress"]) if now and now["progress"] else None
            print(f"{j['id']}  {j['status']:<18} {j['title'][:40]:<40} " + (f"{now['name']} {str(pr['done']) + '/' + str(pr['total']) + ' ' + pr['note'] if pr else ''} {now['error'] or ''}" if now else ""))
    elif a.cmd in ("pause", "resume"):
        st.db.set("paused", a.cmd == "pause")
        print("Paused. Running work stops at the next frame." if a.cmd == "pause" else "Resumed.")
    elif a.cmd == "write":
        write(st)
    elif a.cmd == "retry":
        st.retry(a.job)
        print("Queued. Run: ufiles work")
    elif a.cmd == "story":
        from . import story
        jid = story.load(st, a.file)
        if a.first:
            st.db.run("UPDATE jobs SET priority=2 WHERE id=?", jid)
        print(story.show(st, jid))
        if a.go:
            st.review_script(jid, "approved")
            print("Approved. Run: ufiles work")
        else:
            print(f"Waiting for your OK. To approve: ufiles story {a.file} --go")
    elif a.cmd == "youtube":
        from . import youtube
        try:
            if a.do == "connect":
                if a.file:
                    youtube.add_client(a.file)
                print("Your browser opens Google's sign-in page. It asks to see your numbers and to add videos. Only videos that you approve are ever sent.")
                youtube.connect(st.db)
            if a.do == "disconnect":
                youtube.disconnect(st.db)
            else:
                y = youtube.sync(st.db)
                print(f"{y['channel']}: {y['subs']} subscribers, {y['views']} views, {y['count']} videos")
        except ValueError as e:
            return print(e) or 1
    elif a.cmd == "voices":
        from . import actor
        try:
            if a.do == "pack":
                out = config.DATA / f"voices-{a.what}.zip"
                print(actor.pack(st.folder(a.what or "") / "takes", out), "recordings in", out)
            else:
                print(actor.bring_in(a.what), "recordings brought in.", st.voices_arrived(), "videos go on.")
        except ValueError as e:
            return print(e) or 1
    elif a.cmd == "backup":
        from . import upgrades
        d = st.db.path.parent / "backups"
        if a.do == "restore":
            f = d / f"{a.name}.db"
            if not f.exists():
                return print("There is no such copy. See: ufiles backup list") or 1
            print("Put back. What was there is kept as", upgrades.restore(st.db.path, f).stem)
        elif a.do == "list":
            for p in sorted(d.glob("*.db"), key=lambda p: p.stat().st_mtime):
                print(time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime)), " ", p.stem)
        else:
            print(upgrades.copy(st.db.path, "by-hand-" + time.strftime("%Y%m%d-%H%M%S")))
    elif a.cmd == "say":
        import numpy as np
        import soundfile as sf
        from . import voice
        out = config.DATA / "say.wav"
        sf.write(out, np.concatenate(voice.perform(voice.sentences(a.text), st.cfg)), voice.SR)
        print(out)
    elif a.cmd == "bench":
        bench(st, a.pick)
    elif a.cmd == "autopilot":
        st.db.set("autopilot", a.state == "on")
        print("Autopilot is " + a.state + ". Nothing is made or posted without your OK.")


def write(st):
    """The writer's half of the queue, so scripts keep coming while videos render."""
    import os

    import psutil

    from . import autopilot, channels, keeper
    from .server import _live
    if _live(st.db.get("writer")):
        return print("The writer is already working.")
    st.db.set("writer", f"{os.getpid()}:{psutil.Process().create_time()}")
    hub, last = channels.Hub(st), {}
    while not keeper.waiting(st.db) and _turn(hub, last, lambda s: s.run(part="write") or (s.db.get("autopilot") and not s.db.get("paused") and autopilot.top_up(s))):
        pass


def _turn(hub, last, job):
    """Give the channel that has waited longest a turn. True when one of them had something to do."""
    for slug, s in sorted(hub.all(), key=lambda x: last.get(x[0], 0)):
        with config.use(slug):
            if job(s):
                last[slug] = time.time()
                return True
    return False


def work(st, forever):
    """Runs the queue. With autopilot on it stays open, keeps a few scripts waiting for you, and renders the approved ones."""
    import os

    import psutil

    from . import autopilot, channels, keeper
    from .server import _live
    other = st.db.get("worker")
    if _live(other):
        return print("The studio is already working.")
    st.db.set("worker", f"{os.getpid()}:{psutil.Process().create_time()}")
    hub, last = channels.Hub(st), {}
    while not keeper.waiting(st.db):  # an update goes in between two videos
        busy = _live(st.db.get("writer"))  # then the scripts are the writer's job
        if _turn(hub, last, lambda s: s.run(part="make" if busy else None)):
            continue
        if not (forever or any(s.db.get("autopilot") for _, s in hub.all())):
            return
        if not busy and _turn(hub, last, lambda s: s.db.get("autopilot") and not s.db.get("paused") and autopilot.top_up(s)):
            continue
        time.sleep(30)


def bench(st, pick=False, limit=300):
    """Times real frames in each renderer. pick: use the fastest from now on."""
    import shutil

    from . import config
    d, cfg, took = config.DATA / "bench", st.cfg, {}
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    print("Timing one real frame in each renderer. This takes a few minutes...", flush=True)
    for e, name in (("cycles", "Processor"), ("cycles_gpu", "Graphics card"), ("eevee", "Graphics card, simpler light")):
        t = {}
        sp = dict(template="dance_canal", params={"dancers": "few", "time": "day"}, move="push_in", amount=1, seed=7, frames=30, fps=30, step=1, width=720, height=1280, samples=24 if e == "eevee" else cfg["samples"], engine=e,
                  only=[14, 15], out=str(d / e), look=cfg["look"], host=dict(front=False, action=None, mood="curious", meow=None), cuts=[[0, "main"]])
        try:
            st.blender("bench", sp, e, lambda x: t.update({x["frame"]: x["sec"]}), limit=limit if took else 3 * limit)
            took[e] = t[15]  # the first frame also pays for loading
            shutil.copy(d / e / "00015.png", d / f"{e}.png")
            print(f"  {name:<30} {t[15]:6.1f}s a frame  ->  about {45 * cfg['fps'] / (1 if e == 'eevee' else 2) * t[15] / 3600:.1f} hours for a 45-second video", flush=True)
        except (RuntimeError, KeyError) as x:
            print(f"  {name:<30} not usable here ({str(x).strip().splitlines()[-1][-120:] if str(x).strip() else 'stopped'})", flush=True)
    print(f"Pictures to compare: {d}")
    if pick and "cycles" in took:
        new = {"engine": "cycles"}
        if took.get("cycles_gpu", 1e9) < .9 * took["cycles"]:
            new = {"engine": "cycles_gpu"}
        if took.get("eevee", 1e9) < min(took.values()) * 1.01 and took["eevee"] * 3 < took["cycles"]:
            new = {"engine": "eevee", "samples": 24, "frame_step": 1}  # so fast that every frame can be real: smoother than filling in between
        f = config.ROOT / "config.json"
        own = json.loads(f.read_text()) if f.exists() else {}
        f.write_text(json.dumps({**own, **new}, indent=1) + "\n")
        print("Using the " + ("processor." if new["engine"] == "cycles" else "graphics card."))
    return took


def doctor():
    import shutil
    import subprocess
    from pathlib import Path
    ok = True

    def line(good, name, detail):
        nonlocal ok
        ok &= bool(good)
        print(("  ok    " if good else "  FIX   ") + f"{name}: {detail}")

    cfg = config.load()
    line(sys.version_info[:2] == (3, 12), "Python", sys.version.split()[0])
    bp = config.blender_python()
    v = subprocess.run([bp, "-c", "import bpy;print(bpy.app.version_string)"], capture_output=True, text=True).stdout.strip().splitlines() if Path(bp).exists() else []
    line(v and v[-1].startswith("4.5"), "Blender", v[-1] if v else "missing; run scripts/setup.sh")
    from .llm import LLM
    line(LLM(cfg).available(), "Writing model", cfg["model"] + " (needs the Ollama app open)")
    line((config.MODELS / "kokoro-v1.0.onnx").exists(), "Narration voice", cfg["voice"])
    try:
        line(Path(config.ffmpeg()).exists(), "FFmpeg", "bundled")
    except Exception as e:
        line(False, "FFmpeg", e)
    free = shutil.disk_usage(config.ROOT).free / 1e9
    line(free > 15, "Disk space", f"{free:.0f} GB free (15 needed)")
    DB()
    print("Ready." if ok else "Fix the lines above, then run this again.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
