"""Nothing is lost, swapped or sent by accident: copies, upgrades, crashes, voices, posted videos. No model, Blender or network."""
import json
import sqlite3
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

from ufiles import actor, autopilot, comedy, config, edit, insights, keeper, money, server, upgrades, youtube
from ufiles.db import DB
from ufiles.pipeline import CRASHES, NeedsVoices, Studio


@pytest.fixture
def st(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(config, "BASE", tmp_path)
    monkeypatch.setattr(config, "settings_file", lambda: tmp_path / "config.json")
    monkeypatch.setattr(server.Handler, "hub", None)
    return Studio(DB(tmp_path / "s.db"), dict(config.DEFAULTS), SimpleNamespace(available=lambda: False, url="http://127.0.0.1:1"))


def job(st, title="a"):
    return st.create(st.db.run("INSERT INTO topics(title,category) VALUES(?,'y')", title))


def status(st, j):
    return st.db.one("SELECT status FROM jobs WHERE id=?", j)["status"]


# ---------------------------------------------------------------- the history
def rows(path):
    c = sqlite3.connect(path)
    return {t: c.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall() for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite%'")}


def test_an_old_history_is_copied_then_upgraded_and_no_row_is_lost(st, tmp_path):
    for i in range(5):
        job(st, f"video {i}")
    c = sqlite3.connect(tmp_path / "s.db")  # as an older studio left it
    c.executescript("DROP TABLE also; DROP TABLE results; DROP TABLE offers; ALTER TABLE money DROP COLUMN job_id; ALTER TABLE deals DROP COLUMN job_id; PRAGMA user_version=0")
    c.close()
    before = rows(tmp_path / "s.db")
    DB(tmp_path / "s.db")
    after = rows(tmp_path / "s.db")
    assert {k: after[k] for k in before} == before and after["also"] == [] and upgrades.version(tmp_path / "s.db") == len(upgrades.STEPS)
    assert rows(tmp_path / "backups" / "before-1.db") == before


def test_an_upgrade_that_breaks_changes_nothing(st, tmp_path, monkeypatch):
    before = rows(tmp_path / "s.db")
    monkeypatch.setattr(upgrades, "STEPS", (*upgrades.STEPS, "CREATE TABLE fresh(a); INSERT INTO nowhere VALUES(1)"))
    with pytest.raises(sqlite3.Error):
        DB(tmp_path / "s.db")
    assert rows(tmp_path / "s.db") == before


def test_a_copy_a_day_and_the_way_back(st, tmp_path):
    job(st, "kept")
    now = time.time()
    assert upgrades.daily(st.db.path, now) and upgrades.daily(st.db.path, now) is None
    for d in range(1, 20):
        upgrades.daily(st.db.path, now + d * 86400)
    copies = sorted((tmp_path / "backups").glob("day-*.db"))
    assert len(copies) == upgrades.KEEP
    st.db.run("DELETE FROM jobs")
    kept = upgrades.restore(st.db.path, copies[-1])
    assert st.db.one("SELECT count(*) n FROM jobs")["n"] == 1 and kept.exists()


def test_two_changes_at_once_both_stay(st, tmp_path):
    def add(n):
        for i in range(20):
            st.db.change("many", lambda d: {**(d or {}), f"{n}-{i}": 1})
            insights.save_settings(st, {f"k{n}-{i}": 1})
    ts = [threading.Thread(target=add, args=(n,)) for n in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(st.db.get("many")) == 80 and len(json.loads((tmp_path / "config.json").read_text())) == 80


def test_a_setting_from_a_newer_studio_does_not_stop_this_one(tmp_path):
    (tmp_path / "c.json").write_text('{"channel": "X", "from_the_future": 1}')
    assert config._read(tmp_path / "c.json") == {"channel": "X"} and config.unknown[str(tmp_path / "c.json")] == ["from_the_future"]


def test_the_log_does_not_grow_for_ever(st):
    st.db.log("bad", level="error")
    for i in range(30):
        st.db.log(str(i))
    st.db.tidy(10)
    left = [r["message"] for r in st.db.q("SELECT message FROM logs")]
    assert len(left) == 10 and "bad" in left and "29" in left


# ---------------------------------------------------------------- crashes and stuck work
def test_a_video_that_keeps_stopping_the_computer_is_set_aside(st):
    j = job(st)
    for i in range(CRASHES):
        assert status(st, j) == "queued"
        st.db.run("UPDATE jobs SET status='running', worker='1:1' WHERE id=?", j)
        st.db.run("UPDATE stages SET status='running' WHERE job_id=? AND name='research'", j)
        st.recover()
    assert status(st, j) == "failed"
    st.retry(j)
    assert status(st, j) == "queued"


def test_a_long_render_with_many_restarts_is_not_a_crash_loop(st):
    j = job(st)
    for i in range(3 * CRASHES):  # it gets further every time
        st.db.run("UPDATE jobs SET status='running', worker='1:1' WHERE id=?", j)
        st.db.run("UPDATE stages SET status='running' WHERE job_id=? AND name='animation'", j)
        st.progress(j, "animation", i, 99)
        st.recover()
    assert status(st, j) == "queued"


def test_a_program_that_stops_says_why(st, tmp_path):
    p = server._start("renderer", "no-such-command")
    p.wait(30)
    server.ended(st.db)
    assert "invalid choice" in st.db.one("SELECT message FROM logs WHERE level='error'")["message"] and not server._started


def test_a_stuck_voice_is_given_up(monkeypatch, tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "act.py").write_text("import time; print('{}', flush=True); time.sleep(60)")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(actor, "python", lambda: Path(sys.executable))
    t = time.time()
    with pytest.raises(RuntimeError, match="no answer"):
        actor._run({"items": []}, quiet=1)
    assert time.time() - t < 15


# ---------------------------------------------------------------- pictures
def test_a_fix_to_an_extra_shot_keeps_the_other_shots(st, monkeypatch):
    j = job(st)
    for s in ("S06", "S06b", "S07"):
        (st.folder(j) / "frames" / s).mkdir(parents=True)
    st.repair(j, {"repair_from": "animation", "checks": [{"ok": False, "critical": True, "name": "Picture", "detail": "S06b is black"}]})
    left = {p.name for p in (st.folder(j) / "frames").iterdir()}
    assert {"S06", "S07"} <= left and "S06b" not in left


def test_half_written_pictures_are_found_and_missing_ones_stop_the_film(tmp_path):
    from PIL import Image
    d = tmp_path / "S01"
    d.mkdir()
    for i in range(6):
        Image.new("RGB", (90, 160), (i * 9, 0, 0)).save(d / f"{i:05d}.png")
    assert edit.damaged(tmp_path) == []
    b = (d / "00003.png").read_bytes()
    (d / "00003.png").write_bytes(b[:len(b) // 2])
    assert edit.damaged(tmp_path) == [d / "00003.png"]
    (d / "00003.png").write_bytes(b)
    clip = edit.Clip(d, 1, 30, 60)
    with pytest.raises(RuntimeError, match="too early"):
        for _ in range(60):
            clip.next()
    clip.close()


# ---------------------------------------------------------------- voices
SHOTS = [{"who": "jay", "line": 0, "narration": "Okay so listen to this.", "pause": 0}]


def test_the_plain_voices_never_take_over_by_themselves(st, monkeypatch):
    monkeypatch.setattr(actor, "able", lambda how="full": "they need a newer Mac")
    st.cfg.update(format="comedy", voice_actors=True)
    j = job(st)
    with pytest.raises(NeedsVoices):
        st.actors(j, SHOTS)
    st.cfg["voice_actors"] = False  # only the owner can choose them
    assert st.actors(j, SHOTS) is None


def test_a_video_waits_for_its_voices_and_goes_on_when_they_arrive(st, monkeypatch, tmp_path):
    monkeypatch.setattr(actor, "able", lambda how="full": "they need a newer Mac")
    st.cfg.update(format="comedy", voice_actors=True, approve_scripts=False)
    j = job(st)
    st.db.run("UPDATE stages SET status='done', output=? WHERE job_id=? AND name='storyboard'", json.dumps({"shots": SHOTS}), j)
    st.db.run("UPDATE stages SET status='done', output='{}' WHERE job_id=? AND name IN ('research','script')", j)
    monkeypatch.setattr(st, "do_narration", lambda jid: st.actors(jid, SHOTS))
    st.run()
    assert status(st, j) == "needs voices" and st.voices_arrived() == 0 and st.claim() is None
    assert any(n.get("voices") for n in keeper.notes(st, True))
    away = tmp_path / "away"  # recorded on another computer
    away.mkdir()
    name = Path(actor._plan(SHOTS, away, False)[1][0]).name
    sf.write(away / name, np.zeros(2400, np.float32), 24000)
    assert actor.pack(away, tmp_path / "my-voices.zip") == 1
    assert actor.bring_in(tmp_path / "my-voices.zip") == 1 and st.voices_arrived() == 1 and status(st, j) == "queued"


def test_a_voices_file_can_only_bring_sounds(st, tmp_path):
    with zipfile.ZipFile(tmp_path / "voices.zip", "w") as z:
        z.writestr("../../evil.wav", b"x")
        z.writestr("run.sh", b"x")
    with pytest.raises(ValueError, match="no recordings"):
        actor.bring_in(tmp_path / "voices.zip")
    assert not list((tmp_path / "takes").iterdir())


# ---------------------------------------------------------------- posting
def test_a_video_already_sent_cannot_just_be_rejected(st):
    j = job(st)
    st.set(j, "approved")
    st.db.run("INSERT INTO posts VALUES(?,?,'abcdefghijk')", j, time.time() + 86400)
    for d in ("rejected", "revise"):
        with pytest.raises(ValueError, match="YouTube Studio"):
            st.review(j, d, "script")
    assert status(st, j) == "approved"
    st.taken_back(j)
    assert status(st, j) == "awaiting approval" and not st.db.one("SELECT 1 FROM posts")  # only a new OK sends it again


def test_a_second_place_does_not_hide_the_first(st):
    st.cfg["format"] = "comedy"
    j = job(st)
    st.set(j, "approved")
    with pytest.raises(ValueError):
        autopilot.mark_posted(st, j, "https://youtube.com/shorts/abcdefghijk")
    autopilot.mark_posted(st, j, "https://www.tiktok.com/t/ZPabc/")
    autopilot.mark_posted(st, j, "https://youtube.com/shorts/abcdefghijk")
    assert "tiktok" in st.db.one("SELECT video_id FROM posts")["video_id"] and [a["platform"] for a in st.db.q("SELECT * FROM also")] == ["youtube"]


def test_each_channel_tells_youtube_what_it_is(st, monkeypatch, tmp_path):
    sent = []
    monkeypatch.setattr(youtube, "access", lambda db: "key")
    monkeypatch.setattr(youtube.net, "upload", lambda db, key, path, meta, *a: sent.append(meta) or {"id": "abcdefghijk"})
    youtube.post(st.db, "j", "v.mp4", "t", "d", [], time.time(), False)
    youtube.post(st.db, "j", "v.mp4", "t", "d", [], time.time(), False, "23", False)
    assert [m["snippet"]["categoryId"] for m in sent] == ["27", "23"] and "containsSyntheticMedia" not in sent[0]["status"] and sent[1]["status"]["containsSyntheticMedia"] is False


# ---------------------------------------------------------------- numbers
@pytest.mark.parametrize("text,n", [("1250", 1250), ("1,250", 1250), ("1.250", 1250), ("12.3K", 12300), ("1.2m", 1200000), ("", 0), (7, 7)])
def test_numbers_are_read_as_written(text, n):
    assert money.count(text) == n


@pytest.mark.parametrize("text", ["1.2", "1,250.5", "-4", "many", "1.25.0"])
def test_unclear_numbers_are_refused(text):
    with pytest.raises(ValueError):
        money.count(text)


def test_a_sponsor_does_not_count_as_view_money(st):
    st.db.set("youtube", {"views": 1000})
    money.add(st.db, {"kind": "sponsor", "amount": 100, "day": "2026-12-01"})
    assert money.books(st.db)["per1000"] is None
    money.add(st.db, {"kind": "ads", "amount": 5, "day": "2026-12-01"})
    assert money.books(st.db)["per1000"] == 500


def test_a_short_story_stays_under_a_minute():
    s = lambda n, short: {"short": short, "scenes": [{"place": "street", "people": ["jay"]}], "lines": [{"who": "jay", "line": "word " * 40}] * (n // 40)}  # noqa: E731
    assert not comedy.check(s(160, True)) and comedy.check(s(240, True)) and not comedy.check(s(240, False)) and comedy.check(s(160, False))


# ---------------------------------------------------------------- the page and the updater
def test_only_a_version_that_passed_its_tests_is_installed(st, monkeypatch):
    def github(runs):
        class R:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n): return json.dumps({"check_runs": runs}).encode()
        monkeypatch.setattr(keeper.urllib.request, "urlopen", lambda *a, **k: R())
        return keeper.tested(st.db, "c" * 40)
    assert not github([]) and not github([{"conclusion": None}]) and not github([{"conclusion": "success"}, {"conclusion": "failure"}])
    assert st.db.get("untested") == "c" * 40
    assert github([{"conclusion": "success"}]) and st.db.get("untested") is None


def test_going_back_leaves_nothing_of_the_new_version(tmp_path):
    src = (config.ROOT / "scripts" / "run.sh").read_text()
    funcs = src[src.index("apply() {"):src.index("main() {")]
    new = tmp_path / "pack" / "studio-x"
    for f, t in (("scripts/run.sh", "new"), ("scripts/setup.sh", "exit 1"), ("src/ufiles/cli.py", "x = 2"), ("src/ufiles/extra.py", "x = 3"), ("data/mine", "theirs")):
        (new / f).parent.mkdir(parents=True, exist_ok=True)
        (new / f).write_text(t)
    home = tmp_path / "home"
    for f, t in (("scripts/run.sh", "old"), ("scripts/setup.sh", "exit 0"), ("src/ufiles/cli.py", "x = 1"), ("data/version", "a" * 40), ("data/mine", "mine"), ("config.json", "{}")):
        (home / f).parent.mkdir(parents=True, exist_ok=True)
        (home / f).write_text(t)
    (home / ".venv/bin").mkdir(parents=True)
    (home / ".venv/bin/python").symlink_to(sys.executable)
    subprocess.run(["tar", "czf", tmp_path / "new.tar.gz", "-C", new.parent, "studio-x"], check=True)
    r = subprocess.run(["bash", "-c", f"U=data/update; REPO=x; curl() {{ cp '{tmp_path}/new.tar.gz' $U/new.tar.gz; }}; {funcs}\napply {'c' * 40}"], cwd=home, capture_output=True, text=True)
    assert "going back" in r.stdout, r.stdout + r.stderr
    read = lambda f: (home / f).read_text().strip()  # noqa: E731
    assert read("src/ufiles/cli.py") == "x = 1" and read("scripts/run.sh") == "old" and read("data/version") == "a" * 40 and read("data/mine") == "mine"
    assert not (home / "src/ufiles/extra.py").exists() and "c" * 40 in read("data/update/bad")


def test_a_strange_request_is_refused_and_not_a_crash(st):
    import http.client
    from http.server import ThreadingHTTPServer
    server.Handler.st = st
    server.Handler.hub = SimpleNamespace(get=lambda s: st, all=lambda away=False: [("", st)])
    s = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        for size, body, code in (("-5", b"", 403), ("x", b"", 403), ("2", b"[]", 400), ("1", b"3", 400)):
            c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=5)
            c.putrequest("POST", "/api/goal")
            [c.putheader(*h) for h in (("X-Studio", "1"), ("Content-Length", size))]
            c.endheaders(body)
            assert c.getresponse().status == code, size
        d = config.DATA / "jobs" / "j" / "previews"
        d.mkdir(parents=True)
        (d / "S06b.png").write_bytes(b"p")
        c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=5)
        c.request("GET", "/media/j/previews/S06b.png")
        assert c.getresponse().status == 200
    finally:
        s.shutdown()
        server.Handler.hub = None


def test_the_studio_says_it_is_there_at_once(st):
    """open.sh and run.sh ask only this: it needs no database, and starting never looks this computer up in the network."""
    import socket
    import threading
    import urllib.request
    asked, real = [], socket.getfqdn
    socket.getfqdn = lambda *a: asked.append(a) or "slow"
    try:
        s = server.Server(("127.0.0.1", 0), server.Handler)
    finally:
        socket.getfqdn = real
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        assert b'"studio"' in urllib.request.urlopen(f"http://127.0.0.1:{s.server_port}/api/alive", timeout=4).read() and not asked
    finally:
        s.shutdown()
        s.server_close()
