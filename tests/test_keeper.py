"""The studio looks after itself: outages, crashes, a full disk, updates. No model, Blender or network."""
import json
import subprocess
import sys
import time
from types import SimpleNamespace

import psutil
import pytest

from ufiles import autopilot, config, keeper, net, server, youtube
from ufiles.db import DB
from ufiles.llm import ModelUnavailable
from ufiles.pipeline import Studio, _placeless


@pytest.fixture
def st(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(config, "BASE", tmp_path)
    monkeypatch.setattr(keeper, "_woke", {"at": 0.0, "last": 0.0})
    s = Studio(DB(tmp_path / "s.db"), dict(config.DEFAULTS), SimpleNamespace(available=lambda: False, url="http://127.0.0.1:1"))
    s.db.set("approved_stories", [line.split()[0] for line in (config.ROOT / "stories" / "approved.txt").read_text().splitlines()])
    return s


def job(st, title="a"):
    return st.create(st.db.run("INSERT INTO topics(title,category) VALUES(?,'y')", title))


def status(st, j):
    return st.db.one("SELECT status FROM jobs WHERE id=?", j)["status"]


def test_an_outage_is_not_the_videos_fault(st, monkeypatch):
    j, down = job(st), [ModelUnavailable("closed")] * 5 + [net.Offline("no internet")] * 5

    def research(jid):
        raise down.pop()
    monkeypatch.setattr(st, "do_research", research)
    for _ in range(10):
        assert st.run() == j and status(st, j) == "queued"
        assert st.db.one("SELECT attempts FROM stages WHERE job_id=? AND name='research'", j)["attempts"] == 0
        assert st.run() is None and not keeper.ready(st.db)  # it waits its turn instead of hammering
        h = st.db.get("hold")
        st.db.set("hold", {j: {**h[j], "until": 0}})
    other = job(st, "b")
    st.db.set("hold", {j: {"until": time.time() + 99, "n": 1, "why": "net"}})
    assert st.claim() == other  # one waiting video never holds up the rest


def test_an_address_that_is_gone_for_good_does_stop_the_video(st, monkeypatch):
    j = job(st)

    def research(jid):
        raise net.Offline("HTTP 404")
    monkeypatch.setattr(st, "do_research", research)
    for _ in range(40):
        st.run()
        st.db.set("hold", {k: {**h, "until": 0} for k, h in (st.db.get("hold") or {}).items()})
    assert status(st, j) == "failed"


def test_a_failed_video_gets_two_more_chances_and_then_asks_for_help(st):
    j, now = job(st), time.time()
    for wait, back in ((60, False), (3700, True), (3700, False), (7 * 3600, True), (99 * 3600, False)):
        st.set(j, "failed")
        keeper.again(st, now + wait)
        assert (status(st, j) == "queued") is back
    assert keeper.set_aside(st.db) == [j]


def test_the_round_survives_every_kind_of_trouble(st, monkeypatch):
    ran = []

    def boom(*a):
        raise OSError("disk went away")
    for name in ("model", "tidy", "again", "approved_stories"):
        monkeypatch.setattr(keeper, name, boom)
    monkeypatch.setattr(autopilot, "post_next", boom)
    monkeypatch.setattr(youtube, "due", lambda db: True)
    monkeypatch.setattr(youtube, "sync", boom)
    j = job(st)
    for _ in range(3):
        assert keeper.round(st, lambda db: ran.append("render"), lambda s: ran.append("write")) is False
    assert ran == ["write", "render"] * 3 and not st.db.get("autopilot")  # an approved video renders even with autopilot off
    assert st.db.one("SELECT count(*) n FROM logs WHERE message LIKE '%disk went away%'")["n"] == 5  # said once, not every minute
    st.db.set("paused", True)
    keeper.round(st, lambda db: ran.append("x"), lambda s: ran.append("x"))
    assert "x" not in ran and status(st, j) == "queued"


def test_a_stuck_renderer_is_restarted_and_a_working_one_is_left_alone(st):
    j = job(st)
    p = subprocess.Popen([sys.executable, "-c", "import subprocess,sys,time;subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);time.sleep(60)"])
    try:
        st.db.run("UPDATE jobs SET status='running', worker=? WHERE id=?", f"{p.pid}:{psutil.Process(p.pid).create_time()}", j)
        st.db.run("UPDATE stages SET status='running', started=? WHERE job_id=? AND name='animation'", time.time() - 9999, j)
        st.progress(j, "animation", 3, 9)
        keeper.unstick(st)
        assert p.poll() is None and status(st, j) == "running"
        keeper.unstick(st, time.time() + keeper.STUCK + 60)
        assert p.wait(5) is not None and status(st, j) == "queued"
    finally:
        p.kill()
        p.wait()


def test_low_disk_drops_only_loose_frames_of_finished_videos(st, monkeypatch):
    done, busy = job(st), job(st, "b")
    st.set(done, "approved")
    for j in (done, busy):
        (st.folder(j) / "frames" / "S01").mkdir(parents=True)
        (st.folder(j) / "final.mp4").write_bytes(b"v")
    monkeypatch.setattr(keeper.shutil, "disk_usage", lambda p: SimpleNamespace(free=100e9))
    keeper.tidy(st)
    assert (st.folder(done) / "frames").exists()
    monkeypatch.setattr(keeper.shutil, "disk_usage", lambda p: SimpleNamespace(free=9e9))
    keeper.tidy(st)
    assert not (st.folder(done) / "frames").exists() and (st.folder(done) / "final.mp4").exists() and (st.folder(busy) / "frames").exists()


def test_moving_the_studio_keeps_finished_frames():
    a = json.dumps({"out": "/Users/k/Documents/Kitty/data/jobs/1/frames/S01", "picture": {"file": "/Users/k/Documents/Kitty/data/jobs/1/pictures/S01.png", "font": "/Users/k/Documents/Kitty/assets/fonts/A.ttf"}, "seed": 1})
    assert _placeless(a) == _placeless(a.replace("/Documents/Kitty", "/UnknownKittyFiles")) != _placeless(a.replace('"seed": 1', '"seed": 2'))


def test_no_internet_does_not_switch_posting_off(st, monkeypatch):
    j = job(st)
    (st.folder(j) / "final.mp4").write_bytes(b"v")
    st.set(j, "approved")
    st.db.set("posting", {"on": True, "kids": False})

    def away(*a):
        raise net.Offline("youtube.googleapis.com: URLError")
    monkeypatch.setattr(youtube, "post", away)
    monkeypatch.setattr(autopilot, "calendar", lambda s, n: {"upcoming": [{"job": j, "title": "a", "description": "", "at": time.time() + 3600, "late": False}]})
    for _ in range(5):
        assert autopilot.post_next(st) is None
    assert st.db.get("posting")["on"] and st.db.get("post_wait") > time.time()


def test_updates_wait_for_the_video_in_hand_and_skip_versions_that_failed(st, monkeypatch, tmp_path):
    u = tmp_path / "update"
    u.mkdir()
    new = "a" * 40
    monkeypatch.setattr(keeper, "managed", lambda: True)
    monkeypatch.setattr(keeper, "look", lambda db: new)
    monkeypatch.setattr(server, "worker_alive", lambda db: True)
    assert keeper.update(st) is False and keeper.waiting(st.db)
    monkeypatch.setattr(server, "worker_alive", lambda db: False)
    assert keeper.update(st) is True and (u / "want").read_text() == new
    st.db.set("auto_update", False)
    assert keeper.update(st) is False and not keeper.waiting(st.db) and keeper.update(st, force=True) is True


def test_only_a_real_new_version_is_taken(st, monkeypatch, tmp_path):
    says = []

    class R:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n): return says[-1].encode()
    monkeypatch.setattr(keeper.urllib.request, "urlopen", lambda *a, **k: R())
    passed = []
    monkeypatch.setattr(keeper, "tested", lambda db, sha: bool(passed))
    (tmp_path / "update").mkdir()
    (tmp_path / "version").write_text("a" * 40)
    (tmp_path / "update" / "bad").write_text("b" * 40 + "\n")
    for text, want in (("a" * 40, None), ("b" * 40, None), ("$(reboot)", None), ("c" * 40, "c" * 40)):
        says.append(text)
        assert keeper.look(st.db) is None  # not one that has not passed its tests
        passed.append(1)
        assert keeper.look(st.db) == want
        passed.clear()


def test_reading_scripts_first_is_the_owners_choice(st, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    j, mine = job(st), job(st, "b")
    st.set(j, "script review")
    st.set(mine, "script review")
    st.db.run("INSERT INTO plans(title,category,own,job_id) VALUES('b','y',1,?)", mine)
    assert st.cfg["approve_scripts"] is True
    server.act(st, "script-check", {"on": False})
    assert (status(st, j), status(st, mine)) == ("queued", "script review") and config.load()["approve_scripts"] is False


def test_approved_stories_are_queued_once_with_the_first_one_first(st):
    st.db.set("approved_stories", [])
    keeper.approved_stories(st)
    n = st.db.one("SELECT count(*) n FROM jobs WHERE status='queued'")["n"]
    top = st.db.one("SELECT t.title FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.status='queued' ORDER BY j.priority DESC, j.created LIMIT 1")["title"]
    assert n == 12 and top == json.loads((config.ROOT / "stories" / "deinocheirus.json").read_text())["topic"]
    keeper.approved_stories(st)
    assert st.db.one("SELECT count(*) n FROM jobs")["n"] == n


def test_a_hanging_graphics_card_does_not_stop_the_install(st, tmp_path, monkeypatch):
    import json
    import time

    from ufiles import cli
    fake = tmp_path / "blender"
    fake.write_text("""#!/bin/bash
grep -q '"engine": "cycles"' "$2" || exec sleep 60
d=$(sed 's/.*"out": "\\([^"]*\\)".*/\\1/' "$2"); mkdir -p "$d"; touch "$d/00015.png"
echo '{"frame": 15, "sec": 30}'
""")
    fake.chmod(0o755)
    monkeypatch.setenv("UFILES_BLENDER_PYTHON", str(fake))
    monkeypatch.setattr(config, "ROOT", tmp_path)
    t = time.time()
    assert cli.bench(st, pick=True, limit=1) == {"cycles": 30}
    assert time.time() - t < 10
    assert json.loads((tmp_path / "config.json").read_text())["engine"] == "cycles"
