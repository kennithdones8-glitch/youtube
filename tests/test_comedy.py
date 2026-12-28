"""Comedy channels: stories with a cast instead of facts. No model, Blender or network."""
import json
import random
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from test_channels import hub  # noqa: F401

from ufiles import actor, autopilot, channels, comedy, config, money, planner, qc, server, voice

NEW = {"channel": "Group Chat", "topics": "Friends\nFamily\nWork and school\nHolidays", "color": "#5fd6b4", "format": "comedy"}
FILES = sorted(p.stem for p in comedy.STORIES.glob("*.json") if p.stem not in ("premises", "formula"))


@pytest.fixture
def st(hub):  # noqa: F811
    k = channels.create(hub, NEW)
    with config.use(k):
        yield hub.get(k)


def story(name="driving_test"):
    return comedy.finish(json.loads((comedy.STORIES / f"{name}.json").read_text()))


@pytest.mark.parametrize("name", FILES)
def test_every_story_that_comes_with_the_studio_can_be_filmed(name):
    raw = json.loads((comedy.STORIES / f"{name}.json").read_text())
    s = comedy.finish(json.loads(json.dumps(raw)))
    assert comedy.check(s) == []
    for a, b in zip(raw["lines"], s["lines"]):  # nothing was quietly dropped because of a typo
        for k in ("act", "mood", "hit", "prop", "show"):
            assert b.get(k) == a.get(k), (name, a["line"], k)
        assert b["aside"] == bool(a.get("aside")), a["line"]
    shots = comedy.direct(s, 5)["shots"]
    assert " ".join(x["narration"] for x in shots) == " ".join(x["line"] for x in s["lines"])  # every word, once, in order
    for x in shots:
        who = [m["who"] for m in x["cast"]]
        assert x["camera"]["on"] in who and len(set(who)) == len(who) and len({m["at"] for m in x["cast"]}) == len(who)
        assert sum(bool(m.get("speaks")) for m in x["cast"]) <= 1
    assert name in (comedy.STORIES / "order.txt").read_text().split()


def test_swearing_is_starred_and_spoken_as_something_harmless():
    assert comedy.bleep("What the fuck, that fucking ass is full of shit") == "What the f***, that f***ing a** is full of sh*t"
    assert comedy.bleep("A class assignment in Scunthorpe, please pass the bass") == "A class assignment in Scunthorpe, please pass the bass"
    assert comedy.said("my f***ing shoes, oh sh*t.") == "my fudging shoes, oh shoot."


def test_a_story_is_refused_for_the_right_reasons():
    s = story()
    s["lines"] = s["lines"][:5]
    assert "Too short" in comedy.check(s)[0]
    s = story()
    s["lines"][2]["who"] = "nobody"
    s["scenes"][0]["place"] = "moon"
    assert len(comedy.check(s)) == 2
    assert comedy.check({}) == ["The story has no scenes or no lines."]


def test_a_new_comedy_channel_opens_with_stories_that_fit_the_season(st):
    names = lambda: st.db.get("comedy_seen")  # noqa: E731
    assert "two_minutes" in names() and all(j["status"] == "script review" for j in st.db.q("SELECT status FROM jobs"))
    st.db.set("comedy_seen", None)
    assert "got_a_guy" in comedy.starters(st, date(2027, 10, 5)) and not {"old_me", "driving_test"} & set(names())  # the older stories are kept, not offered
    for j in st.db.q("SELECT id FROM jobs"):
        st.set(j["id"], "ready")
    assert "You wrote, directed or changed 0 of the last" in json.dumps(money.page(st), default=str)  # they came with the studio
    assert comedy.starters(st, date(2027, 10, 6)) == []  # each is offered once
    assert comedy.starters(st, date(2028, 1, 3)) == ["old_me"]  # a season that runs over New Year


def test_what_is_coming_up():
    assert comedy.when(date(2026, 12, 26))[0] == ("New Year's resolutions", 7)
    assert ("Thanksgiving", 9) in comedy.when(date(2026, 11, 17)) and comedy.when(date(2026, 11, 17))[1][0] == "Black Friday"
    assert dict(comedy.when(date(2027, 5, 1)))["Mother's Day"] == 8


def test_the_script_can_be_changed_and_is_checked_again(st):
    j = st.db.one("SELECT id FROM jobs ORDER BY created DESC LIMIT 1")["id"]
    s = st.out(j, "script")
    lines = [{"line": b["line"]} for b in s["beats"]]
    lines[0]["line"] = "This was the worst fucking week of my entire life, and I will tell you why."
    r = server.act(st, "edit-script", {"job": j, "title": "New title", "description": "lol", "beats": lines})
    new, board = st.out(j, "script"), st.out(j, "storyboard")
    assert r["issues"] == [] and new["title"] == "New title" and new["beats"][0]["line"].startswith("This was the worst f***ing week")
    assert board["shots"][0]["narration"] in new["beats"][0]["line"]
    with pytest.raises(ValueError, match="cannot be added"):
        server.act(st, "edit-script", {"job": j, "title": "x", "beats": lines[:3]})
    server.act(st, "edit-script", {"job": j, "title": "x", "beats": [{"line": "Hm."} for _ in lines]})
    with pytest.raises(ValueError, match="Too short"):
        st.review_script(j, "approved")
    v = server.job_view(st, st.db.one("SELECT j.*, t.title, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id WHERE j.id=?", j), True)
    assert len(v["lines"]) == len(v["who"]) == len(v["pics"]) and max(v["pics"]) < len(v["art"])


def test_the_owner_can_write_a_whole_story(st):
    draft = "\n".join(["My best friend got a job at the zoo."] + ["Moose: I opened every single door and now they love me so much."] * 12 + ["nia: Why would you do that to all of us on a Tuesday morning?"] * 6)
    p = server.act(st, "plan", {"title": "The zoo job", "category": "Friends", "draft": draft})["plan"]
    j = server.act(st, "plan-start", {"id": p})["job"]
    s = st.do_script(j)
    assert s["by_owner"] and [b["name"] for b in s["beats"][:2]] == ["Jay", "Moose"] and s["beats"][0]["aside"] and s["scenes"][0]["people"] == ["jay", "moose", "nia"]
    assert planner.shape("Moose: too short")[0].startswith("It has 3 words")


PREMISE = {"title": "My best friend got a job at the zoo", "category": "Friends", "angle": "He opens the doors. The monkeys vote. The mayor quits. Twist: he was only there to use the bathroom."}


def pen(st, moment):
    """A stand-in for the writing model."""
    n = [0]

    def ask(prompt, form, *a, **k):
        if "moments" in form["properties"]:
            return {"moments": [{"place": p, "people": ["moose", w]} for p, w in (("street", "nia"), ("street", "guy"), ("store", "lady"), ("kitchen", "mom"))]}
        n[0] += 1
        return {"lines": moment(n[0], prompt)}
    p = SimpleNamespace(ask=ask, unload=lambda: None)
    st.llm = SimpleNamespace(writer=lambda m: p, unload=lambda: None, available=lambda: True)
    return n


def talk(n):
    return [{"who": w, "telling": i == 0, "line": f"{pre}{' '.join(f'word{n}x{i}y{k}' for k in range(13))}.", "feels": "smug"} for i, (w, pre) in enumerate((("jay", ""), ("moose", "Moose: "), ("nia", "What the fuck, "), ("moose", "")))]


def test_a_story_is_built_moment_by_moment_around_a_fixed_hook_and_twist(st):
    pen(st, lambda n, p: talk(n))
    s = comedy.write(st, PREMISE)
    said = [x["line"] for x in s["lines"]]
    assert said[0] == "My best friend got a job at the zoo." and said[-1] == "He was only there to use the bathroom." and s["lines"][-1]["hit"] == "womp"
    assert not any(x.startswith("Moose:") or "fuck" in x for x in said) and any("f***" in x for x in said)
    assert [c["place"] for c in s["scenes"]] == ["street", "store", "kitchen"] and s["scenes"][0]["people"] == ["moose", "nia", "guy"] and s["description"] in comedy.CAPTIONS and comedy.called("My sister hires Moose and Ms. Hart") == ["pip", "moose", "teacher"]
    assert comedy.direct(s, 1)["shots"]


def test_a_model_that_goes_in_circles_is_asked_again_and_then_refused(st):
    n = pen(st, lambda n, p: [{"who": "pip", "telling": False, "line": "Can I go, can I go?", "feels": "sad"}] * 5)
    with pytest.raises(RuntimeError, match="did not come out right"):
        comedy.write(st, PREMISE)
    assert n[0] == 16  # four tries for each of four moments
    assert comedy.dull({"lines": [{"who": "pip", "aside": False, "line": "Can I go now?"}, {"who": "pip", "aside": False, "line": "Can I go now, please?"}]})[0] == "It says the same thing twice."


def test_new_ideas_follow_the_calendar_and_do_not_repeat(st):
    seen = {}

    def ask(prompt, *a, **k):
        seen["p"] = prompt
        return {"ideas": [{"title": t, "angle": f"It gets worse. Twist: it does not, says {t}.", "surprise": 9, "relatable": 30, "visual": 6} for t in ("He became the mayor", "He became the mayor!", "New one")]}
    st.llm = SimpleNamespace(writer=lambda m: SimpleNamespace(ask=ask))
    assert len(comedy.ideas(st, "Friends")) == 2 and "My homeboy is always two minutes away" in seen["p"]
    assert max(t["total"] for t in st.db.q("SELECT total FROM topics WHERE origin='discovery'")) == 67


def test_the_formula_never_serves_the_same_mix_twice_in_a_row(st):
    seen = []
    for k in range(5):
        got = comedy.recipes(st, 3, random.Random(k))
        assert len({r["shape"] for r in got}) == len({r["about"] for r in got}) == 3
        for r in got:
            st.db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES('x','Friends','','mix:' || ?,'{}',1,'discovery',0)", "|".join(r[x] for x in ("shape", "about", "lead")))
        seen += got
    assert len({r["shape"] for r in seen}) == 15 and len({r["about"] for r in seen}) == 15  # every shape comes round before one comes back


def test_a_trend_from_the_owner_goes_first_and_is_used_once(st):
    comedy.add_trend(st.db, "  everyone is   making tiny pancakes ")
    seen = {}

    def ask(prompt, *a, **k):
        seen["p"] = prompt
        return {"ideas": [{"number": 1, "title": "Moose opened a tiny diner", "angle": "One. Two. Three. Twist: the critic is a hamster.", "surprise": 5, "relatable": 5, "visual": 5},
                          {"number": 2, "title": "A different one", "angle": "One. Two. Three. Twist: the critic was a hamster!", "surprise": 5, "relatable": 5, "visual": 5}]}
    st.llm = SimpleNamespace(writer=lambda m: SimpleNamespace(ask=ask))
    ids = comedy.ideas(st, "Friends")
    assert "1. About everyone is making tiny pancakes." in seen["p"] and len(ids) == 1  # the same ending twice is the same story
    assert comedy.trends(st.db) and not comedy.trends(st.db, fresh=True) and st.next_topic()["id"] == ids[0]
    with pytest.raises(ValueError):
        comedy.add_trend(st.db, " ")


def test_the_next_story_has_another_lead_than_the_last(st):
    t = lambda i, title, total: {"id": i, "title": title, "angle": "", "category": "Friends", "total": total}  # noqa: E731
    a = st.db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES('Moose sold my couch','Friends','','','{}',1,'x',0)")
    for _ in range(3):
        st.create(a)
    assert comedy.turn(st, [t(1, "Moose ate the map", 90), t(2, "Mom ate the map", 84)])["id"] == 2


def test_acted_lines_are_quick_and_a_computer_without_actors_uses_the_plain_voices(st, monkeypatch):
    sr = 24000
    tone = lambda s: .3 * np.sin(2 * np.pi * 200 * np.arange(int(s * sr)) / sr).astype(np.float32)  # noqa: E731
    slow = np.concatenate([np.zeros(sr), tone(1), np.zeros(sr), tone(1), np.zeros(sr)])
    a = actor.tighten(slow, sr, 5)
    assert 1.6 * sr < len(a) < 2.5 * sr and abs(a).max() < .5
    pitch = json.loads((actor.CLIPS / "pitch.json").read_text())
    assert set(actor.VOICES) == set(pitch) == {p.stem for p in actor.CLIPS.glob("*.flac")} == set(comedy.CAST) - {"biscuit"}  # one recording each, for good
    assert actor.key("jay", "Hello.") == actor.key("jay", "Hello.") != actor.key("moose", "Hello.")  # and no mood in it
    s = lambda line, who="jay", **k: {"line": line, "who": who, "pause": 0, **k}  # noqa: E731
    assert actor.breaths([s(0), s(0), s(1, "moose"), s(2), s(2), s(3, pause=.4), s(3)]) == [[0, 1], [2], [3, 4], [5], [6]]
    monkeypatch.setattr(actor, "able", lambda: "they need 16 GB of memory")
    assert st.actors("none", []) is None
    monkeypatch.setattr(actor, "able", lambda: None)
    monkeypatch.setattr(actor, "install", lambda log: (_ for _ in ()).throw(OSError("no internet")))
    assert st.actors("none", []) is None and "no internet" in st.db.q("SELECT message FROM logs ORDER BY id DESC LIMIT 1")[0]["message"]


def test_the_stock_of_premises_follows_the_calendar(st):
    left = lambda: {t["title"] for t in st.db.q("SELECT title FROM topics WHERE status='candidate'")}  # noqa: E731
    comedy.stock(st, date(2027, 10, 5))
    assert "He was in charge of the Halloween candy" in left() and "He got fired as an elf" not in left() and len(left()) > 25
    comedy.stock(st, date(2027, 12, 1))
    assert "He was in charge of the Halloween candy" not in left() and "He got fired as an elf" in left()
    comedy.stock(st, date(2028, 10, 5))
    n = st.db.one("SELECT count(*) n FROM topics WHERE title='He was in charge of the Halloween candy'")["n"]
    assert "He was in charge of the Halloween candy" in left() and n == 1


def test_sounds_music_and_mix_are_clean():
    rng = np.random.default_rng(1)
    for k in comedy.HITS:
        x = comedy.hit(k, rng)
        assert np.isfinite(x).all() and .99 < np.abs(x).max() <= 1, k
    n = comedy.SR * 6 + 1
    voice = (np.sin(np.arange(n) * .02) * .2 * (np.arange(n) % 48000 < 40000)).astype(np.float32)
    shots = [{"start": 0, "duration": 3, "place": "car", "night": False, "hit": "boing"}, {"start": 3, "duration": 3, "place": "store", "night": False, "hit": "womp", "pause": .8}]
    x, ratio = comedy.mix(voice, shots, 3, "christmas")
    assert x.shape == (2, n) and np.abs(x).max() <= 1 and ratio >= 15.9


def test_tiktok_numbers_and_the_road_to_being_paid(st):
    assert money.page(st)["road"]["known"] is False
    server.act(st, "tiktok", {"followers": "10,500", "views30": "99000"})
    r = money.page(st)["road"]["tiers"][0]
    assert [n["done"] for n in r["needs"]] == [True, False] and not r["open"]
    with pytest.raises(ValueError):
        server.act(st, "tiktok", {"followers": "many", "views30": "1"})
    server.act(st, "pay-check", {"key": "minute", "on": True})
    assert money.page(st)["books"]["names"]["ads"] == "TikTok Creator Rewards"


def test_a_posted_video_keeps_its_tiktok_link(st):
    assert autopilot.tiktok_link("https://www.tiktok.com/@me/video/123?is_from=1") == "https://www.tiktok.com/@me/video/123"
    assert autopilot.tiktok_link("https://www.tiktok.com/t/ZPabc/") == "https://www.tiktok.com/t/ZPabc/"
    for bad in ("https://evil.com/tiktok.com/x", "javascript:alert(1)//tiktok.com/a", ""):
        with pytest.raises(ValueError):
            autopilot.tiktok_link(bad)


def test_the_story_checks_find_a_raw_word_and_a_repeat(st):
    j = st.db.q("SELECT id, topic_id FROM jobs")[0]
    shots, found = st.out(j["id"], "storyboard")["shots"], {}
    check = lambda g, name, ok, *a, **k: found.update({name: ok})  # noqa: E731
    qc._story(st.db, j["topic_id"], shots, st.cfg, check)
    assert all(found.values())
    qc._story(st.db, j["topic_id"], [{**shots[0], "narration": "what the fuck"}], st.cfg, check)
    assert not found["Swearing is bleeped"]


def test_the_page_has_what_a_comedy_channel_needs(st):
    s = server.state(st)
    assert s["format"] == "comedy" and s["words"] == comedy.WORDS
    names = {w["name"] for w in server.worlds()}
    assert {"who_" + k for k in comedy.CAST} | {"at_" + k for k in comedy.PLACES} <= names
    assert all((server.WORLDS / f"{a['world']}.jpg").exists() for j in s["jobs"] for a in j["art"])


def test_a_facts_channel_is_untouched(hub):  # noqa: F811
    k = channels.create(hub, {"channel": "Old kind", "topics": "Rivers"})
    assert hub.get(k).cfg["format"] == "facts" and not hub.get(k).db.q("SELECT id FROM jobs")
    with config.use(k):
        assert [t["id"] for t in money.page(hub.get(k))["road"]["tiers"]] == ["fans", "ads"]


def test_swearing_is_heard_only_when_the_owner_wants_it():
    line = "This motherf***er ate my F***ing lunch, oh sh*t."
    assert comedy.said(line, True) == "This motherfucker ate my Fucking lunch, oh shit." and "fuck" not in comedy.said(line).lower()


def test_hearts_are_lost_one_after_another_and_bars_stay_apart():
    from PIL import Image
    from ufiles import edit
    shot, heads = {"duration": 3, "hearts": {"moose": [10, 4], "jay": [10, 10]}}, {"moose": [[.40, .3]] * 90, "jay": [[.55, .3]] * 90}

    def red(k):
        im = Image.new("RGB", (1080, 1920))
        edit.hearts(im, shot, heads, k, 30)
        return int((np.asarray(im) == (232, 36, 48)).all(-1).sum())
    a, b = red(0), red(89)
    assert a > 0 and abs(b / a - .7) < .02


def test_a_premise_decides_how_it_is_told():
    of = lambda q, a="He goes to work.": comedy.style({"title": "x", "angle": a, "query": q})  # noqa: E731
    assert of("mix:the showdown|a|moose") == "contest" and of("mix:the stranger|a|moose") == "told" and of("mix:tiny crime|a|moose") == of("") == ""
    assert of("", "They hold a contest over a chair.") == "contest"


def test_a_contest_has_hearts_that_only_fall_and_a_judge_with_a_card(st):
    pen(st, lambda n, p: talk(n))
    s = comedy.write(st, {**PREMISE, "query": "mix:the showdown|a|moose"})
    seen = {}
    for x in s["lines"]:
        for w, (a, b) in (x.get("hearts") or {}).items():
            assert a == seen.get(w, 10) and 1 <= b <= a
            seen[w] = b
    assert len(seen) == 2 and min(seen.values()) < 10 and s["style"] == "contest" and "hearts" not in s["lines"][-1]
    shots = comedy.direct(s, 3)["shots"]
    assert any(m["act"] == "score" and m["prop"].startswith("score") for x in shots for m in x["cast"]) and comedy.check(s) == []


def test_a_told_story_has_one_voice(st):
    pen(st, lambda n, p: [{**x, "who": "jay"} for x in talk(n)])
    s = comedy.write(st, {**PREMISE, "query": "mix:the small mistake|a|jay"})
    assert {x["who"] for x in s["lines"]} == {"jay"} and all(x["aside"] for x in s["lines"])


def test_nobody_flips_in_a_chair_and_clothes_change():
    s = story("last_slice")
    a, b = ({m["who"]: m.get("wears") for x in comedy.direct(s, k)["shots"] for m in x["cast"]} for k in (4, 5))
    assert a["moose"] is None and b["moose"] == comedy.WARDROBE["moose"][1]
    s["scenes"][2] = {**s["scenes"][2], "place": "car", "people": ["moose", "pip"], "at": {}}
    assert not any(m["act"] in comedy.ROOM for x in comedy.direct(s, 4)["shots"] if x["place"] == "car" for m in x["cast"])


def test_every_switch_on_the_settings_page_is_connected():
    import re
    js = (Path(comedy.__file__).parent / "web" / "app.js").read_text()
    wired = re.search(r'\["script-check"[^\]]*\]', js)[0]
    for name in re.findall(r'(?<!\.)toggle\("([\w-]+)"', js):
        assert f'"{name}"' in wired or f'd.do === "{name}"' in js, name


def test_new_people_moves_and_a_slipping_accent():
    s = comedy.finish(json.loads((comedy.STORIES / "fake_british.json").read_text()))
    shots = comedy.direct(s, 3)["shots"]
    assert {x["voice"] for x in shots if x["who"] == "ollie"} == {None, "guy"}  # he is only British until he whispers
    game = comedy.direct(comedy.finish(json.loads((comedy.STORIES / "wrong_jersey.json").read_text())), 3)["shots"]
    acts = [m["act"] for x in game for m in x["cast"]]
    assert "dribble" in acts and acts.count("shoot") == 1
    assert all((config.ROOT / "assets" / "worlds" / f"{n}.jpg").exists() for n in [f"at_{k}" for k in comedy.PLACES] + [f"who_{k}" for k in comedy.CAST])


def test_a_bystander_can_hold_something():
    s = json.loads((comedy.STORIES / "couch_delivery.json").read_text())
    shots = comedy.direct(comedy.finish(s), 4)["shots"]
    assert any(m["who"] == "jay" and m.get("prop") == "remote" and x["camera"]["on"] == "tony" for x in shots for m in x["cast"])


def test_every_play_has_its_sound():
    voice = np.random.default_rng(1).normal(0, .1, comedy.SR * 3).astype(np.float32)
    for kind in comedy.PLAYS:
        shot = {"start": 0.0, "duration": 3.0, "place": "gym", "night": False, "pause": 0, "hit": "thud", "play": {"kind": kind, "by": "jay", "on": "moose"}}
        x, _ = comedy.mix(voice, [shot], 3)
        assert x.shape[1] == len(voice) and np.isfinite(x).all()


def test_what_somebody_says_in_a_row_is_one_breath():
    x = lambda who, n=10, **k: {"who": who, "line": "word " * n, **k}  # noqa: E731
    assert comedy.flows([x("jay"), x("jay"), x("moose"), x("jay"), x("jay", 40), x("jay", 5)]) == {1, 5}  # 45 words at most
    assert comedy.flows([x("jay", pause=.4), x("jay"), x("jay", flow=False), x("jay", 60, flow=True)]) == {3}  # after a pause somebody starts anew, and the story can say so itself


def test_a_take_with_wrong_words_is_said_again_and_the_best_one_stays(tmp_path, monkeypatch):
    rounds = []
    def run(job, tick):  # noqa: E306
        rounds.append(len(job["items"]))
        for x in job["items"]:
            Path(x["out"]).write_bytes(b"%d" % len(rounds))
            tick({"done": x["out"]})
    monkeypatch.setattr(actor, "_run", run)
    monkeypatch.setattr(actor, "understood", lambda f, text: 1 if text == "Fine." else {b"1": .5, b"2": .7, b"3": .2}[Path(f).read_bytes()])
    s = lambda who, text: {"who": who, "line": 0, "narration": text, "pause": 0}  # noqa: E731
    out = actor.act([s("jay", "Fine."), s("moose", "Mumble.")], tmp_path)
    assert rounds == [2, 1, 1] and [Path(f).read_bytes() for f in out] == [b"1", b"2"]
    actor.act([s("jay", "Fine."), s("moose", "Mumble.")], tmp_path)
    assert len(rounds) == 3  # what was recorded before is kept


def test_a_take_is_judged_by_the_words_that_are_heard(monkeypatch):
    say = lambda *w: monkeypatch.setattr(voice, "listen", lambda f: [(x, i * .3, i * .3 + .2) for i, x in enumerate(w)])  # noqa: E731
    say("Nah", "bro", "I'm", "saving", "it.")
    assert actor.understood("x.wav", "Nah bro, I'm saving it.") == 1
    say("Naba", "saving")
    assert actor.understood("x.wav", "Nah bro, I'm saving it.") < .5
    say()
    assert actor.understood("x.wav", "Nah bro.") == 0


def test_a_short_line_may_come_back_but_a_story_may_not_go_in_circles():
    who = [("jay", True), ("moose", False), ("jay", False)] * 3
    s = lambda *ls: {"lines": [{"who": w, "aside": a, "line": x} for (w, a), x in zip(who, ls)]}  # noqa: E731
    joke = ["He owes me money for the pizza.", "I got a guy.", "What guy?", "Now he has the best grade in the whole class somehow.", "I got a guy.", "Who is this?", "Six in the morning, somebody knocks.", "I got a guy.", "It was me."]
    assert comedy.dull(s(*joke)) == []
    assert comedy.dull(s(*joke[:6], joke[3], *joke[7:]))  # a whole sentence again is a mistake
    assert comedy.dull(s("I got a guy.", "I got a guy.", *joke[2:]))  # and so is the same line twice in a row


def test_somebody_with_only_short_lines_says_them_in_one_take(tmp_path, monkeypatch):
    long = "So I walk in and he is just standing there and he is not even blinking and I am like what"
    lines = [("jay", long), ("moose", "I'm calm, bro."), ("jay", "No you're not!"), ("moose", "So calm."), ("moose", "I'm calm, bro."), ("nia", "Hey.")]
    assert actor.together(lines) == [[0], [1, 3], [2], [5]]  # Jay tells the story; the same line again is the same recording
    assert len(actor.together([("moose", f"w{i} a b c d e f g h i") for i in range(9)])) == 3  # not longer than a take can be

    import soundfile as sf
    sr, tone = 24000, lambda sec, hz: .3 * np.sin(np.arange(int(24000 * sec)) * hz / 24000 * 6.283)  # noqa: E731
    asked = []
    def run(job, tick):  # noqa: E306
        for x in job["items"]:
            asked.append(x["text"])
            sf.write(x["out"], np.concatenate([tone(1, 200), np.zeros(sr // 2), tone(1, 300)]), sr)
            tick({"done": x["out"]})
    monkeypatch.setattr(actor, "_run", run)
    monkeypatch.setattr(actor, "understood", lambda f, text: 1)
    monkeypatch.setattr(voice, "listen", lambda f: [("One", 0, .5), ("two.", .5, 1), ("Three", 1.5, 2), ("four.", 2, 2.5)])
    s = lambda who, text, li: {"who": who, "line": li, "narration": text, "pause": 0}  # noqa: E731
    out = actor.act([s("moose", "One two.", 0), s("nia", "Bro.", 1), s("moose", "Three four.", 2)], tmp_path)
    assert asked == ["One two. Three four.", "Bro."]
    a, b = sf.read(out[0])[0], sf.read(out[2])[0]
    assert 1 <= len(a) / sr <= 1.5 and abs(len(a) + len(b) - 2.5 * sr) < 2 and abs(a[-1]) < .01  # cut in the silence
    actor.act([s("moose", "One two.", 0), s("nia", "Bro.", 1), s("moose", "Three four.", 2)], tmp_path)
    assert len(asked) == 2


def test_the_first_sentence_is_the_joke():
    first = lambda line: {"lines": [{"who": "jay", "aside": True, "line": line}]}  # noqa: E731
    assert comedy.slow(first("My homeboy thinks he's a barber! Tomorrow's picture day, and he looks at my head,")) == []
    assert "11 words" in comedy.slow(first("My homeboy is parked outside of my house again right now."))[0]
    assert "setup" in comedy.slow(first("So my homeboy's broke."))[0]
    for f in ("npc", "podcast", "bodyguard", "old_me", "not_hungry", "shortcut", "light_weight", "grow_back", "cheat_day", "my_part", "hey_mama", "lag", "this_road", "on_the_house", "never_find_me", "other_school"):
        assert comedy.slow(json.loads((comedy.STORIES / f"{f}.json").read_text())) == [], f


def test_the_presentation_fills_the_picture_and_is_built():
    s = comedy.finish(json.loads((comedy.STORIES / "recap.json").read_text()))
    assert comedy.check(s) + comedy.dull(s) + comedy.slow(s) == []
    shots = comedy.direct(s, 4)["shots"]
    ranks = [x["params"]["board"] for x in shots if x["camera"]["kind"] == "board" and "BEST" in x["params"]["board"]]
    assert [r.split("|")[-1] for r in ranks] == ["3. ?", "3. Jay"]  # who came third is not given away
    assert shots[0]["params"]["board"] == shots[-1]["params"]["board"] and shots[0]["camera"]["kind"] == shots[-1]["camera"]["kind"]  # it loops
