"""Fast tests: no model, no Blender, no network."""
import http.client
import json
import threading
import time

import numpy as np
import pytest

from ufiles import config, net, pictures, qc, research, server, sound, voice, writer
from ufiles.db import DB
from ufiles.edit import groups
from ufiles.llm import LLM
from ufiles.pipeline import STAGES, Studio


@pytest.fixture
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    db = DB(tmp_path / "t.db")
    tid = db.run("INSERT INTO topics(title,category,query,scores,total) VALUES('Antikythera Mechanism','Archaeology and ancient technology','x','{}',50)")
    st = Studio(db, {**config.DEFAULTS, "approve_scripts": False}, llm=object())  # the approval step has its own test
    st.tid = tid
    return st


def claims():
    t = ["Divers found it in a shipwreck in 1901.", "It used at least 30 bronze gears.", "It could predict eclipses.", "Its dials followed the Moon.", "It may show five planets.", "Its maker is unknown."]
    return [{"id": i + 1, "text": x, "quote": x} for i, x in enumerate(t)]


def script(**kw):
    base = "A lump of old bronze hid a secret under the sea for ages and nobody knew"
    lines = ["This lump of bronze could see the future.", "In 1901, divers found it inside a shipwreck, crusted, green and broken into pieces.", "Inside were at least 30 bronze gears, cut by hand and packed together like a watch.",
             "Turn the handle, and small dials followed the Moon as it moved across the sky.", "Another dial did something stranger. It could predict eclipses before anyone saw them.",
             "Some researchers think it may even have shown five planets wandering around the heavens.", "And the person who built this machine? Nobody knows a name. The maker is still unknown."]
    b = [{"line": x, "fact_ids": [i if i else 3]} for i, x in enumerate(lines)]
    b[0]["fact_ids"] = [3]
    del base
    return {"title": "t", "beats": b, **kw}


def test_numbers_and_quotes():
    assert research.numbers("About 2,000 years, thirty gears") == {"2000", "30"}
    assert research.numbers("one of the first") == set()
    src = "It was recovered from a shipwreck in 1900 and consists of 82 corroded fragments. More text."
    assert research.quote_in("recovered from a shipwreck in 1900 and consists of 82 corroded", src)
    assert not research.quote_in("it was built by Archimedes as a gift for a king", src)


def test_same_team_is_not_independent():
    a, b = {"id": 1, "authors": "Freeth T, Higgon D"}, {"id": 2, "authors": "Freeth T."}
    assert not research.independent(a, b) and research.independent(a, {"id": 3, "authors": "Carman CC"})


def test_script_rules():
    assert writer.problems(script(), claims()) == []
    s = script()
    s["beats"][2]["line"] = "Inside were 37 bronze gears."
    assert any("37" in p for p in writer.problems(s, claims()))
    s = script()
    s["beats"][1]["fact_ids"] = [99]
    assert any("cites no valid fact" in p for p in writer.problems(s, claims()))


def test_storyboard_variety():
    lines = [b["line"] for b in script()["beats"]]
    out = writer.arrange(lines, ["gears_macro"] * 7, {}, 6)
    assert len(set(out)) >= 6 and all(a != b for a, b in zip(out, out[1:])) and "map_flyover" not in out


def test_network_is_locked_down(studio):
    for u in ("https://example.com/x", "http://en.wikipedia.org/", "https://en.wikipedia.org.evil.com/"):
        with pytest.raises(PermissionError):
            net.get(studio.db, u, "test")
    with pytest.raises(PermissionError):
        LLM({"ollama_url": "https://api.example.com", "model": "x"})


def fake_stages(st, fail=None):
    ran = []

    def mk(n):
        def f(jid):
            ran.append(n)
            if fail and n == fail[0] and fail[1] > 0:
                fail[1] -= 1
                raise RuntimeError("boom")
            return {"passed": True, "score": 95, "repair_from": None, "checks": []} if n == "quality" else {"n": n}
        return f
    for n in STAGES:
        setattr(st, "do_" + n, mk(n))
    return ran


def test_retry_keeps_finished_work(studio):
    ran = fake_stages(studio, ["edit", 1])
    jid = studio.create(studio.tid)
    studio.run()
    assert ran.count("research") == 1 and ran.count("edit") == 2
    assert studio.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "awaiting approval"


def test_gives_up_after_limit(studio):
    ran = fake_stages(studio, ["script", 99])
    jid = studio.create(studio.tid)
    studio.run()
    assert ran.count("script") == studio.cfg["stage_retries"] + 1
    assert studio.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "failed"


def test_crash_recovery(studio):
    ran = fake_stages(studio)
    jid = studio.create(studio.tid)
    studio.db.run("UPDATE stages SET status='done', output='{}' WHERE job_id=? AND name IN ('research','script')", jid)
    studio.db.run("UPDATE stages SET status='running', attempts=1 WHERE job_id=? AND name='storyboard'", jid)
    studio.db.run("UPDATE jobs SET status='running', worker='999999:1' WHERE id=?", jid)  # its process is gone
    studio.run()
    assert ran[0] == "storyboard" and "research" not in ran


def test_a_hand_written_story_is_never_rewritten_or_thrown_away(studio):
    fake_stages(studio)
    studio.do_quality = lambda j: {"passed": False, "score": 60, "repair_from": "script", "checks": [{"name": "x", "detail": "S01", "ok": False, "critical": True}]}
    jid, wrote = studio.create(studio.tid), []
    studio.do_research = lambda j: {"by_hand": True}
    old = studio.do_script
    studio.do_script = lambda j: wrote.append(1) or old(j)
    keep = studio.folder(jid) / "frames" / "S01" / "00000.png"
    keep.parent.mkdir(parents=True)
    keep.write_bytes(b"x")
    studio.run()
    assert len(wrote) == 1 and keep.exists()
    assert studio.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "failed"


def test_quality_repair_is_limited(studio):
    fake_stages(studio)
    n = []
    studio.do_quality = lambda j: n.append(1) or {"passed": False, "score": 40, "repair_from": "edit", "checks": [{"name": "x", "detail": "y", "ok": False, "critical": True}]}
    jid = studio.create(studio.tid)
    studio.run()
    assert len(n) == 1 + studio.cfg["repair_limit"]
    assert studio.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "failed"


def test_pause_stops_and_resumes(studio):
    ran = fake_stages(studio)
    jid = studio.create(studio.tid)
    old = studio.do_script
    studio.do_script = lambda j: (studio.db.set("paused", True), old(j))[1]
    studio.run()
    assert "storyboard" not in ran and studio.run() is None
    studio.db.set("paused", False)
    studio.run()
    assert ran.count("script") == 1 and studio.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "awaiting approval"


def test_only_finished_videos_can_be_approved(studio):
    with pytest.raises(ValueError):
        studio.review(studio.create(studio.tid), "approved")


def test_captions_and_alignment():
    shots = [{"id": "S01", "narration": "In 1901, divers found it.", "voice_start": .1, "duration": 2.0}, {"id": "S02", "narration": "Thirty gears.", "voice_start": 2.1, "duration": 1.5}]
    heard = [("In", .1, .2), ("1901,", .2, .9), ("divers", .9, 1.3), ("it.", 1.6, 1.8), ("30", 2.1, 2.5), ("gears.", 2.5, 3.0)]
    w, matched = voice.align(shots, heard)
    assert [x["w"] for x in w] == "In 1901, divers found it. Thirty gears.".split()
    assert 1.2 < w[3]["s"] < 1.7 and matched > .8 and all(a["s"] < b["s"] for a, b in zip(w, w[1:]))
    cards = groups(w)
    assert " ".join(x["w"] for c in cards for x in c["words"]) == "In 1901, divers found it. Thirty gears."
    assert all(len({x["shot"] for x in c["words"]}) == 1 for c in cards)


def test_numbers_heard_as_digits_count_as_heard():
    for line, heard, want in [("I weigh a hundred and ten!", "I weigh 110", True), ("It's nine hundred dollars!", "It's $900", True), ("Pay two thousand five hundred now", "Pay 2,500 now", True), ("I weigh a hundred and ten!", "I weigh 210", False), ("He took a red car home", "He took 7 home", False)]:
        n = [(w, k * .3, k * .3 + .3) for k, w in enumerate(heard.split())]
        _, matched = voice.align([{"id": "S01", "narration": line, "voice_start": 0, "duration": 3.0}], n)
        assert (matched == 1) == want, line


def test_mix_keeps_voice_on_top():
    n = 6 * sound.SR
    v = (np.sin(np.arange(n) * .02) * .15).astype(np.float32)
    shots = [{"start": 0, "duration": 3, "sfx": "gears", "transition": "cut"}, {"start": 3, "duration": 3, "sfx": "sea_storm", "transition": "whip"}]
    x, ratio = sound.mix(v, shots, 1)
    assert x.shape == (2, n) and np.abs(x).max() <= 1 and ratio > 9


def test_black_run_detector():
    assert qc.runs([False, True, True, False, True]) == 2


def test_dashboard_refuses_outsiders(studio):
    server.Handler.st = studio
    s = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def call(method, path, headers=None, body=None):
        c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=10)
        c.request(method, path, body, headers or {})
        r = c.getresponse()
        return r.status, r.read()
    studio.llm = type("L", (), {"available": lambda self: False})()
    code, body = call("GET", "/api/state")
    assert code == 200 and json.loads(body)["youtube"] == {"connected": False, "connecting": False, "error": None, "can_post": False, "posting": False, "posting_error": None}
    assert call("GET", "/api/state", {"Host": "evil.example"})[0] == 403
    assert call("POST", "/api/pause", {}, "{}")[0] == 403
    assert call("GET", "/media/x/../../t.db")[0] == 404
    d = config.DATA / "jobs" / "j1"
    d.mkdir(parents=True)
    (d / "final.mp4").write_bytes(b"0123456789")
    assert call("GET", "/media/j1/final.mp4", {"Range": "bytes=2-4"}) == (206, b"234")
    s.shutdown()


def test_nasa_pictures_only_when_free_to_use(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    says = {"description": "Credit: NASA/SDO"}
    monkeypatch.setattr(pictures, "_get", lambda u: json.dumps({"collection": {"items": [{"href": "http://images-assets.nasa.gov/image/A1/A1~orig.jpg"}] if "/asset/" in u else
                        [{"data": [{"nasa_id": "A1", "title": "Sun", "date_created": "2014-10-24", **says}]}]}}).encode())
    p = pictures.paper("nasa:A1")
    assert p["reusable"] and p["figures"][0]["file"].startswith("https://") and pictures.credit(p) == "NASA, Sun"
    says["description"] = "Copyright: a photographer"
    assert not pictures.nasa("A1")["reusable"]
    with pytest.raises(ValueError):
        pictures.nasa("../x")


def test_every_scene_is_described_and_staged():
    import re
    src = (config.ROOT / "blender" / "scenes.py").read_text()
    built = set(re.search(r"for f in \((.*?)\)\}", src)[1].split(", "))
    staged = set(re.findall(r'^    "(\w+)": dict\(at=', (config.ROOT / "blender" / "staging.py").read_text(), re.M))
    files = sorted((config.ROOT / "blender").glob("scenes_*.py"))
    assert len(files) >= 5
    for f in files:
        code = f.read_text()
        built |= set(re.search(r"^ALL = \((.*?)\)", code, re.M)[1].split(", "))
        staged |= set(re.findall(r'^    "(\w+)": dict\(', code, re.M))
    assert built == set(config.CATALOG["templates"]) == staged
    assert time.time() > 0


def test_strays_catches_what_the_facts_do_not_say():
    from ufiles.writer import strays
    proof = "The Antikythera Mechanism used at least 30 bronze gears. It was recovered from a shipwreck in 1900-1."
    assert strays("Divers pulled it from the Aegean.", proof, proof) == ["the name Aegean"]
    assert strays("Look inside. More than 30 gears.", proof, proof)
    assert strays("It was solved in 2005.", proof, proof) == ["number 2005"]
    assert not strays("Look! This Mechanism hides at least 30 bronze gears.", proof, proof)


def test_old_book_pages_only_when_public_domain(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    when = ["[ca. 1401-1599?]"]
    monkeypatch.setattr(pictures, "_get", lambda u: json.dumps({"label": {"none": ["Cipher manuscript"]}, "metadata": [{"label": {"en": ["Published/Created Date"]}, "value": {"none": when}}],
                        "items": [{"label": {"none": ["33v"]}, "items": [{"items": [{"body": {"id": "https://collections.library.yale.edu/iiif/2/1/full/full/0/default.jpg"}}]}]}]}).encode())
    p = pictures.paper("yale:20/33v")
    assert p["reusable"] and pictures.credit(p).startswith("Cipher manuscript, page 33v, Beinecke")
    when[0] = "1950"
    assert not pictures.yale("20/33v")["reusable"]
    when[0] = "undated"
    assert not pictures.yale("20/33v")["reusable"]
    with pytest.raises(ValueError):
        pictures.yale("../x")


def test_pensoft_papers_follow_the_same_licence_rule(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    x = '<journal-title>ZooKeys</journal-title><article-id pub-id-type="doi">10.3897/z.1</article-id><surname>Vahtera</surname><license>Creative Commons Attribution LICENCE</license><fig id="1"><caption>King</caption><uri>https://binary.pensoft.net/fig/7</uri></fig>'
    monkeypatch.setattr(pictures, "_get", lambda u: x.encode())
    p = pictures.paper("pensoft:1")
    assert p["reusable"] and p["figures"][0]["file"] == "https://binary.pensoft.net/fig/7"
    x = x.replace("LICENCE", "NonCommercial")
    assert not pictures.paper("pensoft:2")["reusable"]


def test_only_reusable_pictures_are_used(tmp_path, monkeypatch):
    from ufiles import pictures
    monkeypatch.setattr(config, "DATA", tmp_path)
    xml = '<journal-title>J</journal-title><pub-date><year>2020</year></pub-date><license>{}</license><fig id="1"><graphic xlink:href="a.jpg"/></fig>'
    for name, text, ok in (("A", "Creative Commons Attribution License", True), ("B", "Creative Commons Attribution-NonCommercial License", False), ("C", "All rights reserved", False)):
        monkeypatch.setattr(pictures, "_get", lambda url, t=text: xml.format(t).encode())
        assert pictures.paper(name)["reusable"] is ok
    with pytest.raises(RuntimeError):
        pictures.figure("B", 1)


def test_milo_meows_with_his_own_call_or_two_built_in_ones(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "BASE", tmp_path)
    a, b = sound.meow(0), sound.meow(1)
    assert .4 < len(a) / sound.SR < 1.0 and abs(a).max() == pytest.approx(1)
    assert len(a) != len(b)
    own = tmp_path / "meow" / "milo.flac"
    own.parent.mkdir()
    sound.sf.write(own, a[:9600], sound.SR)
    assert len(sound.meow(0)) == len(sound.meow(1)) < len(b)


def test_every_story_file_passes_the_fact_rules_and_waits_for_approval(tmp_path):
    from ufiles import story
    from ufiles.db import DB
    st = Studio(db=DB(tmp_path / "s.db"))
    for f in sorted((config.ROOT / "stories").glob("*.json")):
        jid = story.load(st, f)
        assert st.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "script review"
        assert st.claim() is None  # nothing renders until a person says yes
        assert story.load(st, f) == jid
        assert sum(x["host"]["meow"] for x in st.out(jid, "storyboard")["shots"]) == 2


def test_no_script_is_recorded_before_a_person_approves_it(studio, monkeypatch):
    ran = []
    for s in STAGES:
        monkeypatch.setattr(studio, "do_" + s, lambda j, s=s: ran.append(s) or {"passed": True, "score": 90, "checks": []}, raising=False)
    t = studio.db.run("INSERT INTO topics(title,category) VALUES('x','History and forgotten events')")
    studio.cfg["approve_scripts"] = True
    j = studio.create(t)
    studio.run(j)
    status = lambda: studio.db.one("SELECT status FROM jobs WHERE id=?", j)["status"]  # noqa: E731
    assert ran == ["research", "script", "storyboard"] and status() == "script review" and studio.claim() is None
    studio.review_script(j, "rewrite")
    studio.run(j)
    assert status() == "script review" and "narration" not in ran
    studio.review_script(j, "approved")
    studio.run(j)
    assert status() == "awaiting approval" and ran[-1] == "quality"
    studio.rewind(j, "script")  # a rewritten script needs a new yes
    studio.set(j, "queued")
    studio.run(j)
    assert status() == "script review"


def test_autopilot_stops_at_its_limits(studio):
    from types import SimpleNamespace

    from ufiles import autopilot
    studio.llm = SimpleNamespace(available=lambda: True)
    for i in range(40):
        studio.db.run("INSERT INTO topics(title,category,total,status) VALUES(?,'Space and astronomy',50,'candidate')", f"t{i}")
    for _ in range(12):
        j = autopilot.top_up(studio)
        if j:
            studio.set(j, "script review")
    assert autopilot.counts(studio.db)["scripts"] == studio.cfg["scripts_ahead"]
    studio.db.run("UPDATE jobs SET status='failed'")
    studio.db.set("autopilot", True)
    assert autopilot.top_up(studio) is None and studio.db.get("autopilot") and studio.db.get("rest_until") > time.time()  # it rests, then goes on by itself


def test_calendar_follows_the_posting_days(studio):
    from datetime import datetime

    from ufiles import autopilot
    s = autopilot.slots(studio.cfg, datetime(2026, 12, 25, 18, 0), {datetime(2026, 12, 27).date()}, 3)  # a Friday, after posting time; Sunday taken
    assert [x.strftime("%a %d %H:%M") for x in s] == ["Mon 28 17:00", "Wed 30 17:00", "Fri 01 17:00"]
    assert autopilot.video_id("https://youtube.com/shorts/abcdefghijk?si=1") == "abcdefghijk"
    with pytest.raises(ValueError):
        autopilot.video_id("https://example.com/shorts/abcdefghijk")
    t = studio.db.run("INSERT INTO topics(title,category) VALUES('x','y')")
    j = studio.create(t)
    with pytest.raises(ValueError):
        autopilot.mark_posted(studio, j, "youtu.be/abcdefghijk")
    studio.set(j, "approved")
    assert [u["job"] for u in autopilot.calendar(studio)["upcoming"]] == [j]
    autopilot.mark_posted(studio, j, "youtu.be/abcdefghijk")
    assert autopilot.calendar(studio)["upcoming"] == [] and server.summary(studio)["stock"]["ready"] == 0


def test_youtube_link_is_private_and_keeps_the_last_good_numbers(studio, monkeypatch, tmp_path):
    import urllib.request

    from ufiles import youtube
    monkeypatch.setattr(config, "DATA", tmp_path / "d")
    assert [s.rsplit("/", 1)[1] for s in youtube.SCOPES.split()] == ["youtube.readonly", "youtube.upload", "yt-analytics.readonly"]  # it can never edit or delete
    with pytest.raises(PermissionError):
        net.google(studio.db, "https://youtube.googleapis.com/youtube/v3/videos", "x", token="t", form={"a": 1})
    with pytest.raises(PermissionError):
        net.google(studio.db, "https://evil.example/", "x", token="t")
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"installed": {"client_id": "cid", "client_secret": "SECRET1"}}))
    for cid, sec in (("cid", "SECRET1SECRET1"), ("1-a.apps.googleusercontent.com", "****wxyz1234")):
        with pytest.raises(ValueError) as e:
            youtube.paste_client(cid, sec)
        assert sec not in str(e.value)
    youtube.paste_client(" 1-a.apps.googleusercontent.com ", " SECRET1SECRET1 ")
    assert (config.DATA / "private" / "youtube_client.json").stat().st_mode & 0o77 == 0
    youtube.add_client(f)

    def ask(db, url, purpose, token=None, form=None):
        if form:
            if form["grant_type"] == "authorization_code":
                assert form["code"] == "CODE" and form["code_verifier"]
            return {"access_token": "SECRET2", "refresh_token": "SECRET3", "scope": youtube.SCOPES}
        assert token == "SECRET2"
        if "/channels" in url:
            return {"items": [{"snippet": {"title": "Test"}, "statistics": {"viewCount": "30", "subscriberCount": "4", "videoCount": "1"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]}
        if "/playlistItems" in url:
            return {"items": [{"contentDetails": {"videoId": "abcdefghijk"}}]}
        if "/videos" in url:
            return {"items": [{"id": "abcdefghijk", "snippet": {"title": "V", "publishedAt": "2026-12-01T00:00:00Z"}, "statistics": {"viewCount": "30"}}]}
        return {"rows": [["abcdefghijk", 81.5, 40, 2, 20]] if "dimensions=video" in url else [["2026-12-20", 10], ["2026-12-21", 20]]}
    monkeypatch.setattr(net, "google", ask)

    def browser(url):  # plays the part of Google's page sending the owner back
        from urllib.parse import parse_qs, urlsplit
        q = parse_qs(urlsplit(url).query)
        assert q["code_challenge_method"] == ["S256"]

        def back():
            for st in ("wrong", q["state"][0]):
                try:
                    urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"{q['redirect_uri'][0]}/?code=CODE&state={st}", timeout=5).read()
                except urllib.error.HTTPError as e:
                    assert st == "wrong" and e.code == 400
        threading.Thread(target=back, daemon=True).start()
    youtube.connect(studio.db, browser, 10)
    assert (config.DATA / "private" / "youtube_token.json").stat().st_mode & 0o77 == 0
    assert youtube.can_post()
    y = youtube.sync(studio.db)
    assert y["views28"] == 30 and y["videos"][0]["watched_pct"] == 81.5 and y["videos"][0]["likes"] is None

    def fail(*a, **k):
        raise net.Offline("oauth2.googleapis.com: HTTP 400 invalid_grant")
    monkeypatch.setattr(net, "google", fail)
    with pytest.raises(ValueError, match="Connect again"):
        youtube.sync(studio.db)
    seen = json.dumps(server.summary(studio)) + json.dumps(studio.db.q("SELECT * FROM logs")) + json.dumps(studio.db.q("SELECT * FROM settings"))
    assert server.summary(studio)["youtube"]["subs"] == 4 and "SECRET" not in seen


def test_every_music_mood_plays_and_builds():
    import numpy as np
    import pytest
    from ufiles import sound
    for m in sound.MOODS:
        x = sound.score(24, 3, 11, m)
        assert x.shape == (2, 24 * sound.SR) and np.isfinite(x).all() and .1 < np.abs(x).max() < 1.2
    assert sound.mood("Archaeology and ancient technology") == "adventure" and sound.mood("Animals and wildlife", "folk") == "folk"
    with pytest.raises(ValueError):
        sound.mood("Animals and wildlife", "jazz")
    for k in ("night", "radio", "radio_loud", "candle", "crowd"):
        a = sound.ambience(k, 2, np.random.default_rng(1))
        assert np.isfinite(a).all() and np.abs(a).max() > .05


def _approved(studio, title="A"):
    j = studio.create(studio.db.run("INSERT INTO topics(title,category) VALUES(?,'y')", title))
    (studio.folder(j) / "final.mp4").write_bytes(b"v" * 100)
    studio.set(j, "approved")
    return j


def test_posting_needs_the_owner_and_only_sends_approved_videos(studio, monkeypatch, tmp_path):
    from datetime import datetime

    from ufiles import autopilot, youtube
    monkeypatch.setattr(config, "DATA", tmp_path / "d")
    sent, now = [], datetime(2026, 12, 25, 12, 0)  # a Friday; the slot is 17:00
    monkeypatch.setattr(youtube, "post", lambda db, jid, *a: sent.append((jid, a)) or "abcdefghijk")
    a = _approved(studio)
    wait = _approved(studio, "B")
    studio.set(wait, "awaiting approval")
    assert autopilot.post_next(studio, now) is None and not sent  # off until the owner turns it on
    with pytest.raises(ValueError, match="Connect"):
        autopilot.set_posting(studio, True, "no")
    monkeypatch.setattr(youtube, "can_post", lambda: True)
    with pytest.raises(ValueError, match="kids"):
        autopilot.set_posting(studio, True, "")
    autopilot.set_posting(studio, True, "no")
    studio.db.set("paused", True)
    assert autopilot.post_next(studio, now) is None and not sent
    studio.db.set("paused", False)
    assert autopilot.post_next(studio, now) == "abcdefghijk" and sent[0][0] == a and sent[0][1][-3:] == (False, "27", None)
    assert sent[0][1][-4] == datetime(2026, 12, 25, 17, 0).timestamp()
    assert autopilot.post_next(studio, now) is None and len(sent) == 1  # never twice, never an unapproved one
    # YouTube kept it private after its time: stop at once
    c = _approved(studio, "C")
    studio.db.set("youtube", {"synced": sent[0][1][-4] + 7200, "videos": [{"id": "abcdefghijk", "title": "A", "privacy": "private"}]})
    assert autopilot.post_next(studio, now) is None and len(sent) == 1 and studio.db.get("posting") is None and "private" in studio.db.get("posting_error")
    # three failures: stop instead of trying for ever
    studio.db.set("youtube", None)
    autopilot.set_posting(studio, True, "no")

    def broken(*a):
        raise net.Offline("youtube.googleapis.com: HTTP 500")
    monkeypatch.setattr(youtube, "post", broken)
    for _ in range(3):
        assert studio.db.get("posting")
        assert autopilot.post_next(studio, datetime(2026, 12, 26, 12, 0)) is None  # Saturday; the free slot is Sunday
    assert studio.db.get("posting") is None and not studio.db.one("SELECT 1 FROM posts WHERE job_id=?", c)


def test_a_broken_upload_carries_on_and_is_sent_once(studio, monkeypatch, tmp_path):
    import io
    import urllib.error
    import urllib.request
    f = tmp_path / "v.mp4"
    f.write_bytes(bytes(range(256)) * 40960)  # 10 MB: two pieces
    got, saved, new, cut = bytearray(), [], [], [True]

    class R(io.BytesIO):
        status, headers = 200, {"Location": "https://youtube.googleapis.com/upload/youtube/v3/videos?upload_id=SECRET"}

    def web(r, timeout):
        if r.method == "POST":
            new.append(json.loads(r.data))
            return R(b"")
        span, size = r.headers["Content-range"][6:].split("/")
        if span != "*":
            if len(got) and cut:
                cut.clear()
                raise ConnectionResetError
            assert int(span.split("-")[0]) == len(got)
            got.extend(r.data)
        if len(got) == int(size):
            return R(b'{"id": "abcdefghijk"}')
        raise urllib.error.HTTPError(r.full_url, 308, "", {"Range": f"bytes=0-{len(got) - 1}"}, io.BytesIO())
    monkeypatch.setattr(urllib.request, "urlopen", web)
    with pytest.raises(net.Offline):
        net.upload(studio.db, "SECRET", f, {"snippet": {}}, None, saved.append)
    assert net.upload(studio.db, "SECRET", f, {}, saved[0])["id"] == "abcdefghijk"
    assert net.upload(studio.db, "SECRET", f, {}, saved[0])["id"] == "abcdefghijk"  # asked again after success: same video, nothing sent
    assert bytes(got) == f.read_bytes() and len(new) == 1
    assert "SECRET" not in json.dumps(studio.db.q("SELECT * FROM network"))
    with pytest.raises(PermissionError):
        net.upload(studio.db, "SECRET", f, {}, "https://evil.example/")


def test_writer_and_renderer_take_different_jobs(studio):
    def job(t):
        return studio.create(studio.db.run("INSERT INTO topics(title,category) VALUES(?,'y')", t))
    a, b = job("to write"), job("to render")
    studio.db.run("UPDATE stages SET status='done' WHERE job_id=? AND name IN ('research','script','storyboard')", b)
    assert studio.claim(part="make") == b and studio.claim(part="make") is None
    assert studio.claim(part="write") == a and studio.claim() is None


def test_a_real_recording_gets_its_own_pause_and_never_meets_a_meow(tmp_path):
    from ufiles import story
    from ufiles.pipeline import Studio
    d = json.loads((config.ROOT / "stories" / "bloop.json").read_text())
    st = Studio(DB(tmp_path / "a.db"))
    s = next(x for x in st.out(story.load(st, config.ROOT / "stories" / "bloop.json"), "storyboard")["shots"] if x.get("recording"))
    assert voice.recording(s["recording"]["file"]).exists() and s["recording"]["url"].startswith("https://www.pmel.noaa.gov/")
    b = next(x for x in d["beats"] if x.get("recording"))
    b["milo"] = {"meow": True}
    f = tmp_path / "bad.json"
    f.write_text(json.dumps(d))
    with pytest.raises(ValueError, match="cannot meow"):
        story.load(Studio(DB(tmp_path / "b.db")), f)


def test_a_camera_cut_is_not_flicker_but_a_flash_is():
    calm = 90 + np.sin(np.arange(200) / 9)
    cut = np.where(np.arange(200) < 90, calm, calm - 36)
    flash = calm.copy()
    flash[70] += 14
    strobe = calm + 9 * ((np.arange(200) // 3) % 2)
    assert not qc.flickers(calm) and not qc.flickers(cut) and qc.flickers(flash) and qc.flickers(strobe)


def test_repair_draws_only_the_faulty_shots_again(studio):
    jid = studio.create(studio.tid)
    for s in ("S01", "S02"):
        (studio.folder(jid) / "frames" / s).mkdir(parents=True)
    studio.repair(jid, {"repair_from": "animation", "checks": [{"name": "x", "detail": "S02", "ok": False, "critical": True}]})
    assert (studio.folder(jid) / "frames" / "S01").exists() and not (studio.folder(jid) / "frames" / "S02").exists()


def test_the_opening_label_always_fits_the_screen():
    from ufiles.edit import label
    names = [json.loads(p.read_text())["topic"] for p in sorted((config.ROOT / "stories").glob("*.json"))] + ["A very long name without any comma that would run right off the edge of a phone"]
    for n in names:
        im = label(3, n)
        assert im.width <= 880, n
        assert im.crop((im.width - 20, 45, im.width, 132)).convert("L").getextrema()[1] < 60, n  # no letter touches the end


def test_a_line_can_turn_into_a_second_picture():
    from ufiles import comedy
    def story(then):
        s = json.loads((comedy.STORIES / "light_weight.json").read_text())
        s["lines"][16]["then"] = then
        return comedy.direct(comedy.finish(s), 4)["shots"]
    new, old = story(["and my back goes pop", "fall", "shocked"]), story(None)
    a, b = [(x, y) for x, y in zip(new, new[1:]) if y["id"].endswith("b")][-1]
    jay = lambda s: next(m for m in s["cast"] if m["who"] == "jay")
    assert jay(a)["act"] == "hold" and jay(b)["act"] == "fall" and "prop" not in jay(b)
    assert a["hit"] is None and b["hit"] == "pop" and a["line"] == b["line"]
    assert a["narration"] + " " + b["narration"] == next(x for x in old if x["id"] == a["id"])["narration"]  # the voice take stays the same
    same = lambda shots: {s["id"]: s for s in shots if s["line"] != a["line"] and s["id"] != "S20"}
    assert same(new) == same(old)  # no other picture is drawn again


def test_one_picture_of_a_line_can_be_somewhere_else():
    from ufiles import comedy
    s = json.loads((comedy.STORIES / "npc.json").read_text())
    new = comedy.direct(comedy.finish(json.loads(json.dumps(s))), 4)["shots"]
    for x in s["lines"]:
        x.pop("cuts", None)
    old = comedy.direct(comedy.finish(s), 4)["shots"]
    assert [(x["id"], x["narration"]) for x in new] == [(x["id"], x["narration"]) for x in old]  # the voice takes stay the same
    away = next(x for x in new if x["narration"].startswith("And she walks away"))
    assert away["place"] == "hallway" and away["camera"]["on"] == "nia"
    assert away["cast"] != next(y for y in old if y["id"] == away["id"])["cast"]


def test_the_voice_is_cut_in_the_pause_and_not_inside_a_word():
    """"practice" goes quiet for a moment before its last sound; cutting there moved "-ce" to the front of the next sentence."""
    say, hush = (lambda d: .2 * np.sin(np.arange(int(d * voice.SR)) * .05)), (lambda d: np.zeros(int(d * voice.SR)))
    a = np.concatenate([say(.5), hush(.10), say(.12), hush(.45), say(.5)]).astype(np.float32)
    assert .80 < voice.pause(a, .2, 1.25) / voice.SR < 1.10
    assert voice.pause(np.concatenate([say(.5), hush(.08), say(.5)]), .2, .9) is None  # no real stop, so no cut
