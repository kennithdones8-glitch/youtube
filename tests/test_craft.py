"""Notes on scripts, results of videos, one-change tests, and the livelier edit."""
import json
import time

import numpy as np
import pytest

from ufiles import comedy, config, craft, edit, results, trials
from ufiles.db import DB
from ufiles.pipeline import Studio


def tale(name):
    return comedy.finish(json.loads((comedy.STORIES / f"{name}.json").read_text()))


def note(n, key):
    return next(x for x in n if x["key"] == key)


@pytest.fixture
def st(tmp_path, monkeypatch):
    monkeypatch.setattr(Studio, "refresh", lambda self: None)
    monkeypatch.setattr(config, "settings_file", lambda: tmp_path / "config.json")
    s = Studio()
    s.db = DB(tmp_path / "own.db")
    s.cfg.update(format="comedy", channel="Bro What Happened", categories=["Friends"])
    return s


def posted(st, name, ago, platform="tiktok"):
    jid = comedy.load(st, comedy.STORIES / f"{name}.json")
    st.db.run("UPDATE stages SET output=?, status='done', wall=600 WHERE job_id=? AND name='narration'", json.dumps({"seconds": 50.0, "shots": []}), jid)
    st.set(jid, "approved")
    st.db.run("INSERT INTO posts VALUES(?,?,?)", jid, time.time() - ago * 3600, "https://www.tiktok.com/t/x" + jid if platform == "tiktok" else "abcdefghijk")
    return jid


def test_the_notes_find_the_running_joke_of_the_stories_the_owner_liked():
    for name, words in (("saving_it", "saving it"), ("got_a_guy", "got a guy"), ("lag", "that was lag"), ("grow_back", "itll grow back")):
        n = note(craft.story(tale(name)), "running")
        assert n["ok"] and words in n["text"], n
    assert not note(craft.story(tale("wrong_class")), "running")["ok"]
    assert not note(craft.story(tale("two_minutes")), "hook")["ok"]  # 26 words before the joke


def test_the_notes_say_what_they_counted_and_give_no_score():
    n = craft.story(tale("winter_arc"))
    assert "10 words" in note(n, "hook")["text"] and all(set(x) <= {"key", "ok", "text", "line"} for x in n)
    assert not note(n, "send")["ok"] and note(craft.story({**tale("winter_arc"), "send": "the gym friend"}), "send")["ok"]


def test_a_copy_and_a_row_of_the_same_openings_are_noticed():
    s = tale("winter_arc")
    assert not note(craft.story(s, [tale("winter_arc")]), "new")["ok"] and note(craft.story(s, [tale("lag")]), "new")["ok"]
    v = note(craft.story(s, [tale(n) for n in ("old_me", "recap", "podcast", "shortcut", "light_weight", "cheat_day", "geeked")]), "variety")
    assert not v["ok"] and "My homeboy" in v["text"]


def test_a_true_story_is_judged_by_its_sources_not_by_its_jokes():
    shots = [{"narration": "This jellyfish can live forever.", "fact_ids": [1]}, {"narration": "Scientists saw it turn young again.", "fact_ids": []}, {"narration": "So the jellyfish starts over.", "fact_ids": [2]}]
    n = craft.facts({}, shots, [{"id": 1, "source_id": 7}, {"id": 2, "source_id": 8}])
    assert {x["key"] for x in n}.isdisjoint({"running", "talk", "variety"}) and "1 of 3 lines" in note(n, "facts")["text"] and note(n, "ending")["ok"]


def test_numbers_as_people_type_them():
    assert [results.count(x) for x in ("1250", "1,250", "12.4K", "1.2M", "", None, 7)] == [1250, 1250, 12400, 1200000, None, None, 7]
    assert [results.seconds(x) for x in ("14.5", "14,5", "0:12", "12s", "")] == [14.5, 14.5, 12, 12, None]
    for bad in ("many", "12.5", "-3"):
        with pytest.raises(ValueError):
            results.count(bad)


def test_results_are_kept_by_day_and_compared_at_72_hours(st):
    jid = posted(st, "winter_arc", 72)
    assert results.table(st)[0]["due"]
    results.add(st, {"job": jid, "views": "1.2K", "likes": 90, "shares": 6, "watched": "20"})
    results.add(st, {"job": jid, "views": "1.3K", "likes": 90, "shares": 13, "watched": "20"})  # the same day again: it replaces the first
    r = results.table(st)[0]
    assert r["at72"]["views"] == 1300 and r["at72"]["share"] == 40 and r["at72"]["per1000"] == 10 and not r["due"] and r["made_in"] >= 600
    assert st.db.one("SELECT count(*) n FROM results")["n"] == 1
    for bad in ({"views": ""}, {"views": 10, "likes": 20}, {"views": 10, "watched": 500}):
        with pytest.raises(ValueError):
            results.add(st, {"job": jid, **bad})
    old = posted(st, "lag", 400)
    results.add(st, {"job": old, "views": 9000})
    assert next(x for x in results.table(st) if x["job"] == old)["at72"] is None  # read far too late to be compared
    assert results.lately(results.table(st), "tiktok")[0]["now"] is None  # one video is no middle value


def test_youtube_numbers_come_in_by_themselves(st):
    jid = posted(st, "lag", 70, "youtube")
    st.db.set("youtube", {"synced": time.time(), "videos": [{"id": "abcdefghijk", "views": 900, "likes": 30, "comments": 2, "subs": 4, "watched_sec": 25.0, "privacy": "public"}]})
    assert results.pull(st) == 1 and results.table(st)[0]["at72"]["share"] == 50 and results.table(st)[0]["at72"]["shares"] is None and jid


def test_a_test_changes_one_thing_fills_both_sides_and_waits_for_enough(st):
    trials.start(st, "cuts")
    with pytest.raises(ValueError):
        trials.start(st, "words")
    names = ["winter_arc", "lag", "old_me", "recap", "npc", "podcast", "bodyguard", "shortcut"]
    ids = [posted(st, n, 72) for n in names]
    sides = [trials.side(st, j) for j in ids]
    assert sorted(sides) == ["a"] * 4 + ["b"] * 4 and [trials.side(st, j) for j in ids] == sides
    d = trials.dressed(st, ids[0])
    assert {k for k in d if d[k] != st.cfg.get(k)} <= {"cut_style"} and st.cfg["cut_style"] == "calm"
    for j, s in list(zip(ids, sides))[:6]:
        results.add(st, {"job": j, "views": 1000, "watched": 15 if s == "a" else 25})
    assert "Too early" in trials.read(st)["text"] and trials.read(st)["win"] is None
    for k, (j, s) in enumerate(zip(ids, sides)):
        results.add(st, {"job": j, "views": 1000, "watched": (15 if s == "a" else 25) + k / 10})
    r = trials.read(st)
    assert r["win"] == "b" and "times in 100" in r["text"] and st.cfg["cut_style"] == "calm"  # it says so, and changes nothing
    trials.end(st, "b")
    assert st.cfg["cut_style"] == "lively" and trials.page(st)["now"] is None and trials.page(st)["past"][0]["used"] == "Lively cuts"


def test_luck_is_not_called_a_winner(st):
    trials.start(st, "words")
    ids = [posted(st, n, 72) for n in ("winter_arc", "lag", "old_me", "recap", "npc", "podcast", "bodyguard", "shortcut")]
    n = {"a": 0, "b": 0}
    for j in ids:
        s = trials.side(st, j)
        results.add(st, {"job": j, "views": 1000, "watched": (14, 22, 17, 20)[n[s]] + (s == "b")})
        n[s] += 1
    assert trials.read(st)["win"] is None and "No difference you can rely on" in trials.read(st)["text"]


def test_lively_cuts_stay_small_and_never_show_an_edge():
    cam = {"kind": "close", "on": "jay"}
    shots = [{"duration": 2, "camera": cam}, {"duration": 2, "camera": cam, "hit": "thud"}, {"duration": 1, "camera": {"kind": "wide", "on": "jay"}, "hearts": {"jay": [5, 4]}, "hit": "womp"}, {"duration": 2, "camera": cam, "hit": "womp", "pause": .5}]
    m = edit.moves(shots, 30)
    assert m[0][0].max() == 1 and m[1][0].min() >= 1.09 and m[2][0].max() == 1 and not m[2][1].any() and max(z.max() for z, _ in m) < 1.2
    assert np.abs(m[1][1][:9]).max() > 3 and not m[0][1].any()
    f = np.full((edit.H, edit.W, 3), 200, np.uint8)
    assert (edit.moved(f, 1.1, (400, -900)) == 200).all() and edit.moved(f, 1.0, (5, 5)) is f
