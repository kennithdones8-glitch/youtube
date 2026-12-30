"""Planning, the owner's own scripts, and connecting YouTube from the dashboard. No model, Blender or network."""
import json
import time
from datetime import datetime
from types import SimpleNamespace

import pytest

from ufiles import autopilot, config, insights, planner, server, story, writer, youtube
from ufiles.db import DB
from ufiles.pipeline import Studio

CAT = "Space and astronomy"
DRAFT = "\n".join(["1. What did this telescope hear in 1977?", "It was a giant radio telescope in Ohio, called Big Ear, and it was listening for aliens.",
                   "One August night something incredibly strong came through, and it lasted for 72 seconds.", "A few days later an astronomer circled it in red ink and wrote one word beside it.",
                   "Scientists pointed dishes back at the same patch of sky, for years, and heard nothing at all.", "Now some think a cold cloud of hydrogen gas suddenly lit up in deep space, without any help."])


@pytest.fixture
def st(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(server, "start_worker", lambda *a: None)
    return Studio(DB(tmp_path / "p.db"), dict(config.DEFAULTS), SimpleNamespace(available=lambda: True))


def idea(st, **kw):
    return server.act(st, "plan", {"title": "Wow", "category": CAT, **kw})["plan"]


def test_an_idea_can_be_planned_changed_and_started(st):
    at = time.time() + 86400
    p = idea(st, at=at, angle="heard once")
    assert planner.items(st)[0]["at"] == at
    assert idea(st, id=p, title="Wow!", at=None) == p and planner.items(st)[0]["at"] is None
    for bad in ({"title": " "}, {"category": "x"}, {"at": "soon"}, {"at": float("nan")}, {"at": True}):
        with pytest.raises(ValueError):
            idea(st, **bad)
    j = server.act(st, "plan-start", {"id": p})["job"]
    assert st.topic(j)["title"] == "Wow!" and [i["stage"] for i in planner.items(st)] == ["making"]
    for name in ("plan-start", "plan-remove"):
        with pytest.raises(ValueError):
            server.act(st, name, {"id": p})


def test_autopilot_makes_the_owners_dated_ideas_first(st):
    for i in range(25):
        st.db.run("INSERT INTO topics(title,category,total,status) VALUES(?,?,90,'candidate')", f"t{i}", CAT)
    idea(st, title="someday")
    idea(st, title="later", at=time.time() + 9e5)
    idea(st, title="sooner", at=time.time() + 9e4)
    idea(st, title="unfinished script", at=time.time() + 100, draft="Too short.")  # must not stop production
    assert [st.topic(autopilot.top_up(st))["title"] for _ in range(2)] == ["sooner", "later"]
    assert st.topic(autopilot.top_up(st))["title"].startswith("t")


def test_chosen_days_are_kept_and_other_videos_fit_around_them(st):
    now = datetime(2026, 12, 25, 9, 0)
    at = lambda *a: datetime(*a).timestamp()  # noqa: E731
    jobs = [st.create(st.db.run("INSERT INTO topics(title,category) VALUES(?,?)", n, CAT)) for n in "ab"]
    for j in jobs:
        st.set(j, "approved")
    server.act(st, "schedule", {"job": jobs[0], "at": at(2026, 12, 27, 9, 30)})
    idea(st, at=at(2026, 12, 25, 17, 0))
    c = autopilot.calendar(st, now)
    assert [(u["job"], u["at"], u["chosen"]) for u in c["upcoming"]] == [(jobs[0], at(2026, 12, 27, 9, 30), True), (jobs[1], at(2026, 12, 28, 17, 0), False)]
    assert c["next_slot"] == at(2026, 12, 30, 17, 0)
    assert autopilot.calendar(st, datetime(2026, 12, 29))["upcoming"][0]["late"]
    server.act(st, "schedule", {"job": jobs[0], "at": None})
    assert not any(u["chosen"] for u in autopilot.calendar(st, now)["upcoming"])


def test_edits_are_saved_but_cannot_be_approved_until_the_facts_agree(st):
    j = story.load(st, config.ROOT / "stories" / "wow_signal.json")
    s = st.out(j, "script")
    beats = [dict(b) for b in s["beats"]]
    beats[1]["line"] = "Big Ear was a radio telescope in Ohio with 999 dishes."
    send = lambda: server.act(st, "edit-script", {"job": j, "title": "New title", "description": "d", "beats": beats})["issues"]  # noqa: E731
    assert any("999" in x for x in send())
    assert st.out(j, "storyboard")["shots"][1]["narration"] == beats[1]["line"]  # what will be spoken
    with pytest.raises(ValueError, match="999"):
        server.act(st, "script", {"job": j, "decision": "approved"})
    beats[1]["line"] = s["beats"][1]["line"]
    assert send() == []
    server.act(st, "script", {"job": j, "decision": "approved"})
    assert st.script_ok(j)
    with pytest.raises(ValueError, match="waiting for your OK"):
        send()


def test_an_edit_cannot_drop_a_line_or_cite_an_unknown_fact(st):
    j = story.load(st, config.ROOT / "stories" / "wow_signal.json")
    beats = [dict(b) for b in st.out(j, "script")["beats"]]
    with pytest.raises(ValueError):
        planner.edit_script(st, j, {"title": "t", "beats": beats[:-1]})
    beats[0]["fact_ids"] = [123456]
    assert any("Line 1 is not linked to a fact. Every line" in x for x in planner.edit_script(st, j, {"title": "t", "beats": beats}))


def test_the_owners_script_is_used_word_for_word_and_always_waits(st, monkeypatch):
    p = idea(st, draft="Too short.")
    with pytest.raises(ValueError, match="not ready"):
        server.act(st, "plan-start", {"id": p})
    idea(st, id=p, draft=DRAFT)
    j = server.act(st, "plan-start", {"id": p})["job"]
    st.cfg["approve_scripts"] = False
    monkeypatch.setattr(st, "do_research", lambda j: {})
    monkeypatch.setattr(st, "do_storyboard", lambda j: {"shots": []})
    st.run(j)
    s = st.out(j, "script")
    assert [b["line"] for b in s["beats"]] == planner.lines(DRAFT) and s["beats"][0]["line"].startswith("What did")
    assert st.db.one("SELECT status FROM jobs WHERE id=?", j)["status"] == "script review"
    with pytest.raises(ValueError, match="not linked to a fact"):
        st.review_script(j, "approved")
    st.review_script(j, "rewrite")
    monkeypatch.setattr(writer, "write", lambda *a, **k: {"beats": [], "studio": True})
    st.llm.writer = lambda m: SimpleNamespace(model=m, unload=lambda: None)
    st.llm.unload = lambda: None
    assert st.do_script(j) == {"beats": [], "studio": True}


def test_connecting_from_the_dashboard(st, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # an empty Downloads folder
    for bad in ("nonsense", "[]", '{"web": {"client_id": "x"}}', '{"installed": null}'):
        with pytest.raises(ValueError):
            server.act(st, "connect", {"client": bad})
    with pytest.raises(ValueError, match="no Google key file"):
        server.act(st, "connect", {})

    def refused(db):
        raise ValueError("Google sign-in was not finished")
    monkeypatch.setattr(youtube, "connect", refused)
    server.act(st, "connect", {"client": json.dumps({"installed": {"client_id": "c", "client_secret": "HUSH"}})})
    end = time.time() + 5
    while youtube.connecting() and time.time() < end:
        time.sleep(.01)
    y = server.yt(st.db)
    assert y["error"] == "Google sign-in was not finished" and not y["connected"] and not y["connecting"]
    assert "HUSH" not in json.dumps(y) + json.dumps(st.db.q("SELECT * FROM logs"))


def test_posting_days_are_changed_on_the_page_and_keep_other_settings(st, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    (tmp_path / "config.json").write_text('{"engine": "eevee"}')
    server.act(st, "rhythm", {"days": ["Sun", "Tue"], "time": "09:15"})
    assert config.load()["engine"] == "eevee" and config.load()["post_days"] == ["Tue", "Sun"]
    assert datetime.fromtimestamp(autopilot.calendar(st, datetime(2026, 12, 25))["next_slot"]) == datetime(2026, 12, 27, 9, 15)
    for bad in ({"days": [], "time": "09:15"}, {"days": ["Someday"], "time": "09:15"}, {"days": ["Sun"], "time": "25:00"}, {}):
        with pytest.raises(ValueError):
            server.act(st, "rhythm", bad)


def test_goal(st):
    server.act(st, "goal", {"metric": "subs", "target": 1000, "by": "2027-06-01"})
    assert st.db.get("goal")["target"] == 1000
    for bad in ({"target": -1, "metric": "subs"}, {"target": 5, "metric": "likes"}, {"target": 5, "metric": "subs", "by": "June"}, {"target": "5", "metric": "subs"}):
        with pytest.raises(ValueError):
            server.act(st, "goal", bad)
    server.act(st, "goal", {"target": None})
    assert st.db.get("goal") is None


def test_what_works_uses_only_posted_videos_with_real_numbers(st):
    from ufiles import insights
    assert insights.working(st) == {"category": [], "opening": [], "videos": 0}
    seen = []
    for i, (cat, views, pct) in enumerate([(CAT, 100, 50), (CAT, 300, None), ("Animals and wildlife", 900, 80), (CAT, 0, 0)]):
        j = st.create(st.db.run("INSERT INTO topics(title,category) VALUES('x',?)", cat))
        st.db.run("INSERT INTO posts VALUES(?,?,?)", j, time.time(), f"v{i}")
        if i < 3:  # the last one is not in YouTube's numbers yet
            seen.append({"id": f"v{i}", "views": views, "watched_pct": pct})
    st.db.set("youtube", {"videos": seen})
    w = insights.working(st)
    assert w["videos"] == 3 and w["category"] == [{"name": "Animals and wildlife", "videos": 1, "views": 900, "watched": 80}, {"name": CAT, "videos": 2, "views": 200, "watched": 50}]


def test_every_world_has_its_picture_and_a_colour_white_text_can_sit_on():
    ws = {w["name"]: w["tint"] for w in server.worlds()}
    assert {w["name"] for w in server.worlds() if not w.get("comedy")} == set(config.CATALOG["templates"]) - {"white_stage"}
    for name, tint in ws.items():
        c = [int(tint[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lum = sum(k * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for k, x in zip((.2126, .7152, .0722), c))
        assert 1.05 / (lum + .05) > 7, name


def test_videos_carry_the_worlds_they_are_staged_in(st):
    j = story.load(st, config.ROOT / "stories" / "wow_signal.json")
    art = next(i for i in planner.items(st) if i["job"] == j)["art"]
    assert "big_ear" in {a["world"] for a in art} and all(a["still"] is None for a in art)
    (config.DATA / "jobs" / j / "previews").mkdir(parents=True)
    (config.DATA / "jobs" / j / "previews" / "S01.png").write_bytes(b"x")
    assert planner.art(st, j)[0]["still"].split("?")[0] == "S01.png"


def test_automatic_posting_follows_the_owners_dates_and_never_a_passed_one(st, monkeypatch):
    sent, now = [], datetime(2026, 12, 25, 12, 0)  # a Friday; the free slot is 17:00 today
    monkeypatch.setattr(youtube, "can_post", lambda: True)
    monkeypatch.setattr(youtube, "post", lambda db, jid, path, title, text, tags, at, kids, *more: sent.append((jid, at)) or f"abcdefghi{len(sent):02d}")
    autopilot.set_posting(st, True, "no")

    def approved(title, at):
        j = st.create(st.db.run("INSERT INTO topics(title,category) VALUES(?,'y')", title))
        (st.folder(j) / "final.mp4").write_bytes(b"v")
        st.set(j, "approved")
        if at:
            st.db.run("INSERT INTO plans(title,category,at,job_id,created,updated) VALUES(?,'y',?,?,0,0)", title, at.timestamp(), j)
        return j
    approved("its day has passed", datetime(2026, 12, 24, 9, 0))
    assert autopilot.post_next(st, now) is None and not sent
    a, b = approved("chosen day", datetime(2026, 12, 26, 8, 30)), approved("next free slot", None)
    far = approved("next month", datetime(2027, 1, 20, 9, 0))
    assert autopilot.post_next(st, now) and autopilot.post_next(st, now) and autopilot.post_next(st, now) is None
    assert sent == [(b, datetime(2026, 12, 25, 17, 0).timestamp()), (a, datetime(2026, 12, 26, 8, 30).timestamp())] and far not in dict(sent)


def test_a_video_nobody_can_watch_yet_does_not_count_in_what_works(st):
    j = st.create(st.db.run("INSERT INTO topics(title,category) VALUES('a','y')"))
    st.db.run("INSERT INTO posts VALUES(?,?,'abcdefghijk')", j, time.time() + 9e4)
    v = {"id": "abcdefghijk", "views": 0, "watched_pct": None, "privacy": "private"}
    st.db.set("youtube", {"videos": [v]})
    assert insights.working(st)["videos"] == 0
    st.db.set("youtube", {"videos": [{**v, "privacy": "public"}]})
    assert insights.working(st)["videos"] == 1
