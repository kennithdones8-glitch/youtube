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
    b = s.add_parser("story", help="load a hand-directed story file; it waits for your OK before anything renders")
    b.add_argument("file")
    b.add_argument("--go", action="store_true", help="approve the script and put it in the queue")
    yt = s.add_parser("youtube", help="read-only link to your channel's numbers")
    yt.add_argument("do", choices=["connect", "sync", "disconnect"])
    yt.add_argument("file", nargs="?", help="connect: the client file downloaded from Google Cloud (first time only)")
    s.add_parser("bench", help="time one frame in each renderer on this computer")
    a = p.parse_args(argv)
    if a.cmd == "doctor":
        return doctor()
    st = Studio()
    if a.cmd == "dashboard":
        from .server import serve
        serve(st, a.port)
    elif a.cmd == "discover":
        from .research import discover
        cat = a.category or min(config.CATEGORIES, key=lambda c: st.db.one("SELECT count(*) n FROM topics WHERE category=?", c)["n"])
        print(f"{len(discover(st.db, st.llm, cat))} new topics in {cat}")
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
    elif a.cmd == "retry":
        st.retry(a.job)
        print("Queued. Run: ufiles work")
    elif a.cmd == "story":
        from . import story
        jid = story.load(st, a.file)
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
                print("Your browser opens Google's sign-in page. It asks for view-only access.")
                youtube.connect(st.db)
            if a.do == "disconnect":
                youtube.disconnect(st.db)
            else:
                y = youtube.sync(st.db)
                print(f"{y['channel']}: {y['subs']} subscribers, {y['views']} views, {y['count']} videos")
        except ValueError as e:
            return print(e) or 1
    elif a.cmd == "say":
        import soundfile as sf
        from . import voice
        out = config.DATA / "say.wav"
        sf.write(out, voice.say(a.text, st.cfg), voice.SR)
        print(out)
    elif a.cmd == "bench":
        bench(st)


def work(st, forever):
    """Runs the queue. With autopilot on it stays open, keeps a few scripts waiting for you, and renders the approved ones."""
    import os

    import psutil

    from . import autopilot
    from .server import _live
    other = st.db.get("worker")
    if _live(other):
        return print("The studio is already working.")
    st.db.set("worker", f"{os.getpid()}:{psutil.Process().create_time()}")
    st.recover()
    while True:
        if st.run():
            continue
        if not (forever or st.db.get("autopilot")):
            return
        if not st.db.get("paused") and autopilot.top_up(st):
            continue
        time.sleep(30)


def bench(st):
    import tempfile
    from pathlib import Path
    print("Rendering one 720x1280 frame of the shipwreck in each renderer...")
    jid = "bench"
    for e in ("cycles", "eevee"):
        with tempfile.TemporaryDirectory() as d:
            t = {}
            sp = dict(template="shipwreck", params={}, move="track", amount=1, seed=7, frames=30, fps=30, step=1, width=720, height=1280, samples=st.cfg["samples"] if e == "cycles" else 24, engine=e, only=[14, 15], out=str(Path(d) / "f"), host=dict(talk=False, mood="curious"))
            try:
                st.blender(jid, sp, e, lambda x: t.update({x["frame"]: x["sec"]}))
                sec = t[15]
                n = 45 * st.cfg["fps"] / st.cfg["frame_step"]
                print(f"  {e:<7} {sec:.1f}s a frame  ->  about {n * sec / 3600:.1f} hours for a 45-second video")
            except RuntimeError as x:
                print(f"  {e:<7} not usable here: {str(x)[-160:]}")
    print('To switch, put {"engine": "eevee"} in config.json')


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
