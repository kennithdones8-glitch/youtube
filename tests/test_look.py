"""The picture check, the storyboard step, the light voices and the sound of a place."""
import copy
import io
import json
import time

import numpy as np
import pytest

from ufiles import actor, comedy, config, eyes
from ufiles.pipeline import Studio

HEAD = {"eyes": [.3, .7], "x": .5, "y": .37, "r": .45, "far": 3.0, "covered": 0.0}


def seen(kind="close", hidden=(), **who):
    return {"kind": kind, "hidden": list(hidden), "at": [{"frame": f, "who": {k: {**HEAD, **v} for k, v in who.items()}} for f in (0, 10, 20, 30)]}


def shot(kind="close", **cam):
    return {"id": "S01", "template": "sitcom", "place": "gym", "night": False, "params": {}, "cast": [{"who": "jay", "act": "idle", "mood": "neutral", "speaks": True}, {"who": "moose", "act": "flex", "mood": "proud"}], "camera": {"kind": kind, "on": "jay", "side": 1, **cam}}


def kinds(s, w):
    return {t[0] for t in eyes.look(s, w)}


def test_a_good_picture_is_left_alone():
    assert eyes.look(shot(), seen(jay={})) == []
    w = seen(jay={})
    assert eyes.settle(shot(), w, lambda s: pytest.fail("no other camera is needed")) == (shot()["camera"], [], [])


@pytest.mark.parametrize("what, who, kind", [
    ("covered", {"jay": {"covered": .5}}, "close"), ("out", {"jay": {"x": 1.1}}, "close"), ("caption", {"jay": {"y": .65}}, "close"), ("near", {"jay": {"r": .85}}, "close"), ("cut", {"jay": {"eyes": [-.02, .4]}}, "close"),
    ("two heads", {"jay": {"r": .15}, "moose": {"r": .13, "x": .53, "far": 4.0}}, "wide"), ("talker", {"moose": {"r": .3}, "jay": {"r": .3, "x": 1.3}}, "two"), ("small", {"jay": {"r": .05}}, "full")])
def test_what_is_wrong_is_seen(what, who, kind):
    s = shot(kind)
    if what == "talker":
        s["camera"]["on"] = "moose"
    assert what in kinds(s, seen(kind, **who))


def test_a_moment_in_passing_is_no_trouble_and_who_is_hidden_is_not_looked_for():
    w = seen(jay={})
    w["at"][0]["who"]["jay"]["covered"] = 1.0
    assert not eyes.look(shot(), w) and not eyes.look(shot(), seen(hidden=["jay"], jay={"covered": 1.0}))


def test_the_camera_is_turned_until_nothing_is_wrong_and_the_rest_is_said():
    bad, tried = seen(jay={"covered": .6}), []

    def again(s):
        tried.append(s["camera"])
        return seen(jay={"covered": 0 if s["camera"].get("turn") == -13 else .6})
    cam, left, was = eyes.settle(shot(), bad, again)
    assert cam["turn"] == -13 and not left and was and len(tried) == 2
    cam, left, _ = eyes.settle(shot(), bad, lambda s: bad)
    assert cam == shot()["camera"] and left[0][0] == "covered"  # nothing helped: it stays, and it is told


def test_a_dark_face_is_seen_in_the_picture(tmp_path):
    from PIL import Image
    for v, says in ((8, "dark"), (120, None), (254, "pale")):
        Image.new("RGB", (108, 192), (v, v, v)).save(tmp_path / "a.png")
        assert [t[0] for t in eyes.light(shot(), seen(jay={}), tmp_path / "a.png")] == ([says] if says else [])


@pytest.mark.parametrize("name", ["saving_it", "winter_arc", "not_hungry"])
def test_every_picture_can_be_told_in_words(name):
    for s in comedy.direct(comedy.finish(json.loads((comedy.STORIES / f"{name}.json").read_text())), 3)["shots"]:
        t = comedy.describe(s)
        assert t.endswith(".") and "{" not in t and "None" not in t and len(t) < 260, t


def test_every_act_can_be_told_and_every_light_is_known_to_the_renderer():
    assert set(comedy.ACTS) - set(comedy.DOES) == {"idle", "still"} and set(comedy.GAMES) == set(comedy.PLAYS)
    code = (config.ROOT / "blender" / "sitcom.py").read_text()
    assert all(f'"{x}": (' in code for x in comedy.LIGHTS if x)
    assert set(comedy.ROOMS) == set(comedy.PLACES)


def test_mouths_have_the_shape_of_the_word():
    w = [{"w": "Mom", "s": 0.0, "e": .3}, {"w": "goes", "s": .5, "e": .8}]
    t = comedy.lips(w, 30)
    assert len(t) == 30 and t[0] == "M" and "O" in t[:9] and "O" in t[15:24] and set(t[9:15]) == {"."} and set(t[24:]) == {"."}
    assert comedy.lips([{"w": "***", "s": 0, "e": .2}], 6)[0] in "AEOM."


def test_people_answer_at_different_speeds():
    a, b = {"line": 0, "who": "jay", "mood": None}, {"line": 1, "who": "moose", "mood": None}
    assert comedy.gap(a, {**b, "cut": True}) < 0 < comedy.gap(a, {**b, "mood": "angry"}) < comedy.gap(a, b) and comedy.gap(a, {**b, "line": 0}) == .12


def test_a_place_can_be_heard_but_the_voice_stays_in_front():
    n = 3 * comedy.SR
    v = np.zeros(n)
    v[comedy.SR:2 * comedy.SR] = .15 * np.sin(np.arange(comedy.SR) / comedy.SR * 2 * np.pi * 200)
    s = [{"place": "gym", "night": False, "aside": False, "start": 0.0, "duration": 3.0}]
    x, air = comedy.stage(v, s, 1)
    rms = lambda q: float(np.sqrt(np.mean(np.asarray(q) ** 2)))  # noqa: E731
    assert rms(x[2 * comedy.SR + 2000:2 * comedy.SR + 12000]) > 1e-3 and rms(x[:comedy.SR - 100]) < 1e-6  # an echo after it, nothing before
    assert -40 < 20 * np.log10(rms(air) / rms(v[comedy.SR:2 * comedy.SR])) < -28
    assert np.allclose(comedy.stage(v, [{**s[0], "aside": True}], 1)[0], v)  # a storyteller stays dry
    assert all(np.isfinite(comedy.air(k[2], 48000, np.random.default_rng(1))).all() for k in comedy.ROOMS.values())


# ------------------------------------------------ the storyboard step
@pytest.fixture
def st(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path / "data")
    s = Studio()
    s.cfg.update(format="comedy", voice_actors=False)
    s.refresh = lambda: None
    return s


@pytest.fixture
def waiting(st, monkeypatch):
    jid = comedy.load(st, comedy.STORIES / "winter_arc.json")
    shots = st.out(jid, "storyboard")["shots"]
    for i, s in enumerate(shots):
        s.update(start=i * 2.0, duration=2.0)
    drawn = []

    def previews(j):
        drawn.append([s["camera"]["kind"] for s in st.shots(j)])
        return {"previews": [], "samples": {}}
    monkeypatch.setattr(st, "do_narration", lambda j: {"shots": copy.deepcopy(shots), "words": [], "talk": []})
    monkeypatch.setattr(st, "do_previews", previews)
    monkeypatch.setattr(st, "do_animation", lambda j: pytest.fail("rendered without an OK"))
    st.review_script(jid, "approved")
    st.run(jid)
    return jid, shots, drawn


def status(st, jid):
    return st.db.one("SELECT status FROM jobs WHERE id=?", jid)["status"]


def test_nothing_is_rendered_before_the_pictures_are_approved(st, waiting, monkeypatch):
    jid, shots, _ = waiting
    assert status(st, jid) == "picture review"
    done = []
    monkeypatch.setattr(st, "do_animation", lambda j: done.append(j) or {})
    monkeypatch.setattr(st, "do_edit", lambda j: {})
    monkeypatch.setattr(st, "do_quality", lambda j: {"passed": True, "score": 90})
    st.review_pictures(jid, "approved")
    st.run(jid)
    assert done == [jid] and status(st, jid) == "awaiting approval"


def test_a_changed_picture_is_drawn_again_and_shown_again(st, waiting):
    jid, shots, drawn = waiting
    st.review_pictures(jid, "redraw", {"S01": {"kind": "full", "light": "tense"}})
    time.sleep(.01)
    st.run(jid)
    s = st.shots(jid)[0]
    assert status(st, jid) == "picture review" and len(drawn) == 2 and drawn[1][0] == "full" and s["params"]["light"] == "tense"
    assert st.shots(jid)[1]["camera"] == shots[1]["camera"]
    st.rewind(jid, "script")
    assert jid not in (st.db.get("shots") or {})  # another script has other pictures


def test_senseless_changes_are_refused(st, waiting):
    jid = waiting[0]
    for c in ({}, {"S99": {"kind": "close"}}, {"S01": {"kind": "moon"}}, {"S01": "close"}):
        with pytest.raises(ValueError):
            st.review_pictures(jid, "redraw", c)
    st.review_pictures(jid, "rejected")
    assert status(st, jid) == "rejected"
    with pytest.raises(ValueError):
        st.review_pictures(jid, "approved")


def test_facts_channels_go_on_as_before_unless_asked(st):
    assert st.shows_pictures()
    st.cfg["format"] = "facts"
    assert not st.shows_pictures()
    st.cfg["approve_pictures"] = True
    assert st.shows_pictures()


# ------------------------------------------------ the light voices
SAYS = [{"who": "moose", "voice": None, "line": 0, "narration": "I'm good, bro.", "flow": False, "play": None, "pause": 0}]


def test_light_and_full_recordings_never_get_mixed_up(tmp_path):
    a, b, c = (actor._plan(SAYS, tmp_path, True, how)[0][0] for how in ("full", "light", "mix"))
    assert len({a["out"], b["out"], c["out"]}) == 3 and "light" in b["clip"] and b["clip"] == c["clip"] and "light" not in a["clip"]
    assert "sound" in actor._sound("moose") and actor._sound("nana").endswith("voices/nana.flac")


def test_the_mix_is_said_light_and_then_gets_the_sound(tmp_path, monkeypatch):
    import soundfile as sf
    jobs = []

    def run(job, *a, **k):
        jobs.append(job)
        for x in job["items"]:
            sf.write(x["out"], np.zeros(2400) + .1, 24000)
    monkeypatch.setattr(actor, "_run", run)
    monkeypatch.setattr(actor, "library", lambda: tmp_path / "none")
    monkeypatch.setattr(actor, "understood", lambda f, t: 1.0)
    out = actor.act(SAYS, tmp_path / "t", how="mix")
    assert [j.get("light") for j in jobs] == [True, None] and jobs[1]["sound"][0]["file"] == out[0] == jobs[0]["items"][0]["out"]


def test_moose_chuckles_now_and_then_and_the_captions_never_show_it(tmp_path):
    says = [{**SAYS[0], "line": i, "narration": t, "mood": m} for i, (t, m) in enumerate((("Bro, they make these so cheap now.", "happy"), ("I eat eggs, bro, and I go to bed.", "happy"), ("I broke it. My bad, bro.", "happy"), ("Bro, get it off me right now!", "scared")))]
    for s in list(says):  # somebody else talks in between
        says.insert(says.index(s) + 1, {**s, "who": "jay", "narration": f"What {s['line']}?"})
    x = next(x for x in actor._plan(says, tmp_path, True, "mix")[0] if x["who"] == "moose")
    assert x["say"] == "Bro, [chuckle] they make these so cheap now. I eat eggs, bro, and I go to bed. I broke it. [sigh] My bad, bro. Bro, get it off me right now!"
    assert "[" not in x["text"] and not any("[" in t for t in x["parts"])
    assert all("[" not in x["say"] for x in actor._plan(says, tmp_path, True, "full")[0]) and "[" not in actor.human("jay", [("Bro, it's over, we lost.", "happy")])


def test_a_video_never_has_two_kinds_of_voices(st, monkeypatch, tmp_path):
    """One full recording of two is here: then all of them are recorded in the chosen way."""
    two = [*SAYS, {**SAYS[0], "who": "jay", "line": 1, "narration": "You said that before, and then you ate all of my fries while I was looking right at you, bro."}]
    monkeypatch.setattr(actor, "library", lambda: tmp_path / "lib")
    (tmp_path / "lib").mkdir()
    f = actor._plan(two, tmp_path, False)[0][0]["out"]
    (tmp_path / "lib" / f.split("/")[-1]).write_bytes(b"x")
    st.cfg["voice_actors"], asked = True, []
    monkeypatch.setattr(actor, "able", lambda how="full": None)
    monkeypatch.setattr(actor, "install", lambda say, how: asked.append(how))
    monkeypatch.setattr(actor, "act", lambda *a: asked.append(a[-1]))
    st.cfg["swearing"] = "bleep"
    st.actors("x", two)
    assert asked == ["mix", "mix"]


def test_an_intel_mac_can_have_the_light_voices(monkeypatch):
    monkeypatch.setattr(actor.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(actor.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(actor.psutil, "virtual_memory", lambda: type("M", (), {"total": 16e9})())
    assert actor.able() and actor.able("mix") and actor.able("light") is None


def test_a_damaged_download_of_the_voices_is_never_used(tmp_path, monkeypatch):
    import hashlib
    monkeypatch.setattr(actor, "light_home", lambda: tmp_path)
    monkeypatch.setattr(actor, "LIGHT_FILES", {"a.onnx": hashlib.sha256(b"right").hexdigest()})
    answers = [b"wrong", b"wrong", b"ri", b"right"]

    class R(io.BytesIO):
        status = 200
    get = lambda u, start: R(answers.pop(0))  # noqa: E731
    with pytest.raises(RuntimeError):
        actor._fetch_light(lambda *_: None, get)
    assert not actor.light_ready() and not list(tmp_path.iterdir())
    actor._fetch_light(lambda *_: None, get)  # the first is cut short, the second is whole
    assert actor.light_ready() and (tmp_path / "a.onnx").read_bytes() == b"right"
