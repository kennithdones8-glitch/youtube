"""The studio looks after itself: the weekly check, problems by kind, suggestions with their numbers, and changes that can be undone."""
import json
import time

import pytest

from ufiles import advice, checkup, config, insights, server, upgrades

from test_craft import posted, st  # noqa: F401


def test_every_part_is_really_tried(st, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setattr(checkup, "_renderer", lambda s: (True, ""))
    monkeypatch.setattr(st.llm, "available", lambda: False, raising=False)
    upgrades.daily(st.db.path)
    got = {p["name"]: p for p in checkup.run(st)}
    assert got["Your history"]["ok"] and got["Safety copy"]["ok"] and got["Disk"]["ok"] and got["Editing"]["ok"] and not got["Writing"]["ok"]
    copy = next((tmp_path / "backups").glob("day-*.db"))
    b = bytearray(copy.read_bytes())
    b[4096:20000] = b"\x07" * (20000 - 4096)
    copy.write_bytes(b)
    assert not {p["name"]: p for p in checkup.run(st)}["Safety copy"]["ok"]  # a copy that is there but broken is found
    assert not checkup.due(st.db) and not (config.DATA / ".room").exists()


def test_a_check_that_breaks_is_a_finding(st, monkeypatch):  # noqa: F811
    def broken(s):
        raise OSError("x")
    monkeypatch.setattr(checkup, "PARTS", (("A", broken),))
    assert checkup.run(st) == [{"name": "A", "ok": False, "text": "This could not be checked: OSError."}]


def test_problems_are_put_together_by_kind(st):  # noqa: F811
    j = posted(st, "saving_it", 72)
    st.db.log("Render failed: Blender said no", j, level="warn")
    st.db.log("Render failed: Blender said no", j, level="warn")
    st.db.log("wikimedia.org: HTTP 429", level="warn")
    p = {x["kind"]: x for x in checkup.problems(st.db)}
    assert p["The renderer had trouble"]["times"] == 2 and p["The renderer had trouble"]["open"] == 0 and p["A website did not answer"]["times"] == 1
    st.set(j, "failed")
    assert {x["kind"]: x for x in checkup.problems(st.db)}["The renderer had trouble"]["open"] == 1
    assert checkup.problems(st.db, now=time.time() + 40 * 86400) == []


def test_a_change_is_remembered_and_undone_once(st):  # noqa: F811
    was = st.cfg["length"]
    insights.save_settings(st, {"length": "rewards"})
    insights.save_settings(st, {"post_days": ["Mon"], "post_time": "18:00", "archived": False})
    c = advice.changes(st)
    assert {x["name"] for x in c} == {"Length of the videos", "Posting days", "Posting time"}
    server.act(st, "undo", {"at": next(x["at"] for x in c if x["name"].startswith("Length"))})
    assert st.cfg["length"] == was and json.loads(config.settings_file().read_text())["length"] == was
    with pytest.raises(ValueError):
        advice.undo(st, next(x["at"] for x in c if x["name"].startswith("Length")))
    old = next(x["at"] for x in c if x["name"] == "Posting time")
    insights.save_settings(st, {"post_time": "19:00"})
    with pytest.raises(ValueError):
        advice.undo(st, old)  # it was changed again since


def rows(short, long, n=4):
    return [{"platform": "tiktok", "posted": 1798000000 + i * 86400, "seconds": 50 if i < n else 75, "at72": {"share": (short if i < n else long) + i % n}} for i in range(2 * n)]


def test_a_suggestion_needs_enough_videos_and_a_real_difference(st, monkeypatch):  # noqa: F811
    st.cfg.update(length="rewards")
    monkeypatch.setattr(advice.results, "table", lambda s: rows(50, 20, 3))
    assert advice.suggest(st) == []  # three on each side is too few
    monkeypatch.setattr(advice.results, "table", lambda s: rows(30, 30.5))
    assert advice.suggest(st) == []  # no real difference
    monkeypatch.setattr(advice.results, "table", lambda s: rows(50, 20))
    x = advice.suggest(st)
    assert [a["key"] for a in x] == ["length"] and "52%" in x[0]["why"] and "4 videos" in x[0]["why"]
    assert st.cfg["length"] == "rewards"  # nothing happens by itself
    advice.take(st, "length", False)
    assert advice.suggest(st) == []
    st.db.set("advice_no", {})
    advice.take(st, "length", True)
    assert st.cfg["length"] == "short" and advice.changes(st)[0]["why"].startswith("People watched") and advice.suggest(st) == []
    advice.undo(st, advice.changes(st)[0]["at"])
    st.db.set("trial", {"key": "cuts", "started": 1, "jobs": {}})
    assert advice.suggest(st) == []  # one change at a time


def test_only_harmless_settings_can_be_suggested_or_undone():
    assert not {"min_score", "repair_limit", "stage_retries", "currency", "ollama_url"} & set(advice.NAMES)


def test_the_cast_knows_its_videos_and_voices(st):  # noqa: F811
    posted(st, "saving_it", 72)
    c = checkup.cast(st)
    assert c["jay"]["videos"] == 1 and c["jay"]["voice"] and not c["biscuit"]["voice"] and checkup.voice("../x") is None
