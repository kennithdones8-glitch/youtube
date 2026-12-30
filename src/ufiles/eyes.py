"""Looks at every picture of a story before hours of rendering are spent on it, and turns the camera where something is wrong.

Two things are looked at. What the renderer knows (blender/sitcom.py, witness): where everybody's head is on the screen, how big it is, and how much of the
face stands behind something else. And the test picture itself: is that face too dark or washed out? What cannot be put right is said, never hidden.
It judges whether somebody can be SEEN. Whether a picture is funny or beautiful it cannot tell.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .comedy import CAST

CAPTION = .725  # from here down the captions cover the picture (edit.CAP_Y)
SMALLEST = {"close": .28, "low": .22, "two": .12, "full": .10}  # a head is at least so big, as a share of the picture's width


def name(who):
    return CAST[who][3] if who in CAST else who


def look(shot, seen):
    """[(kind of trouble, how bad 1-3, in words)] from where everybody is. seen: what sitcom.witness wrote."""
    on, kind, talks = shot["camera"].get("on"), seen["kind"], next((m["who"] for m in shot["cast"] if m.get("speaks")), None)
    if on in seen["hidden"] or on == "biscuit" or not seen["at"] or on not in seen["at"][0]["who"]:
        return []  # a look at a thing, not at a person
    count, words = {}, {}

    def say(what, bad, text):
        count[what] = count.get(what, 0) + 1
        words[what] = (bad, text)
    down = any(m["who"] == on and m.get("act") in ("down", "fall", "faint", "bonk", "enter", "leave", "backflip", "cower", "knees") for m in shot["cast"])
    for t in seen["at"]:
        w = t["who"]
        me = w[on]
        r = me["r"] * 9 / 16  # the same size, measured down the picture
        if me["covered"] >= .34:
            say("covered", 3, f"Something is in front of {name(on)}'s face")
        if not down and not (.10 < me["x"] < .90 and .06 < me["y"] < .70):
            say("out", 3, f"{name(on)} is not in the picture")
        elif kind in ("close", "low") and not down and not (.03 + .15 * me["r"] < me["eyes"][0] and me["eyes"][1] < .97 - .15 * me["r"]):
            say("cut", 1, f"The edge of the picture cuts into {name(on)}'s face")
        elif not down and me["y"] + .45 * r > CAPTION:
            say("caption", 2, f"The captions cover {name(on)}'s mouth")
        if not down and me["r"] < SMALLEST.get(kind, 0):
            say("small", 1, f"{name(on)} is very small")
        if kind == "close" and me["r"] > .80:
            say("near", 2, f"The camera is too close to {name(on)}")
        if kind == "two" and talks and talks != on and talks in w and (not .06 < w[talks]["x"] < .94 or w[talks]["covered"] >= .5):
            say("talker", 2, f"{name(talks)} talks but cannot be seen")
        near = [(p, v) for p, v in w.items() if .02 < v["x"] < .98 and v["y"] < .9 and v["far"] > 0]
        for p, a in near:
            for q, b in near:
                if a["far"] < b["far"] - .1 and abs(a["x"] - b["x"]) < .75 * a["r"] and abs(a["y"] - b["y"]) * 16 / 9 < .9 * a["r"] + .4 * b["r"] and (on in (p, q) or a["r"] > .15):
                    say("two heads", 2, f"{name(q)} stands right behind {name(p)}, so it looks like one body with two heads")
    return [(k, *words[k]) for k, n in count.items() if n > len(seen["at"]) / 3]  # a moment in passing is no trouble


def light(shot, seen, picture):
    """Is the face we look at too dark, or washed out? From the test picture."""
    on = shot["camera"].get("on")
    t = seen["at"][min(2, len(seen["at"]) - 1)]["who"].get(on) if seen["at"] else None
    if not t or on in seen["hidden"] or t["covered"] > .5:
        return []
    im = np.asarray(Image.open(picture).convert("L"), np.float32)
    h, w = im.shape
    x, y, r = t["x"] * w, t["y"] * h, .55 * t["r"] * w
    face = im[int(max(0, y - r)):int(max(0, y + r)), int(max(0, x - r)):int(max(0, x + r))]
    if face.size < 30:
        return []
    mid, high = float(np.median(face)), float(np.mean(face > 250))
    if mid < 26:
        return [("dark", 2, f"{name(on)}'s face is very dark")]
    if high > .35:
        return [("pale", 2, f"{name(on)}'s face is washed out")]
    return []


def score(trouble):
    return sum(t[1] for t in trouble)


def other(shot, trouble):
    """Cameras to try instead, the smallest change first."""
    cam, what = shot["camera"], {t[0] for t in trouble}
    side = -1 if cam.get("side", 1) > 0 else 1
    tries = []
    if what & {"covered", "two heads", "talker"}:
        tries += [{"turn": 13}, {"turn": -13}, {"side": side}, {"turn": 24}, {"turn": -24}]
    if "small" in what:
        tries += [{"kind": "two"} if len(shot["cast"]) > 1 and cam["kind"] == "wide" else {"kind": "close"}]
    if what & {"near", "caption", "out", "cut"}:
        tries += [{"back": 1.2}, {"back": 1.45}]
    if cam["kind"] == "close" and what & {"covered", "two heads", "out", "near"}:
        tries += [{"kind": "low"}]
    if cam["kind"] in ("two", "wide") and what & {"covered", "out", "two heads"}:
        tries += [{"kind": "close"}]
    return [{**cam, **t} for t in tries][:6]


def settle(shot, seen, again):
    """(camera, what is still wrong, what was wrong): the first camera with nothing wrong, or the least bad. again: draws what another camera would see."""
    first = found = look(shot, seen)
    best = shot["camera"]
    if not found:
        return best, [], []
    for cam in other(shot, found):
        now = look({**shot, "camera": cam}, again({**shot, "camera": cam}))
        if score(now) < score(found):
            best, found = cam, now
        if not found:
            break
    return best, found, first


def read(folder):
    f = Path(folder) / "seen.json"
    return json.loads(f.read_text()) if f.exists() else None
