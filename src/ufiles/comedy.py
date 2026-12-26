"""Comedy stories: a friend tells what happened, the others play it out in their own voices, and the last line turns it around.

A story is a list of scenes and lines (see stories/comedy/*.json). direct() turns the lines into cuts, perform() gives each person a voice and
bleeps what has to be bleeped, and the usual renderer and editor do the rest. Nothing here is a true story, so there are no facts to check.
"""
import json
import random
import re
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from . import config
from .research import flat

SR = 48000
STORIES = config.ROOT / "stories" / "comedy"
# voice, speed, pitch in half tones, name, who they are. The storyteller is quick, fed up and talking to a friend.
CAST = {
    "jay": ("am_puck", 1.14, 0, "Jay", "the storyteller: sensible, tired, always dragged into it"),
    "moose": ("am_fenrir", 1.10, -1, "Moose", "Jay's best friend: huge confidence, terrible ideas, never sorry, weirdly successful"),
    "nia": ("af_nova", 1.12, 0, "Nia", "the friend who says the truth in very few words and is never impressed"),
    "pip": ("af_sky", 1.05, 4, "Pip", "Jay's little sister: seven years old, cute, ruthless, good with money"),
    "mom": ("af_sarah", 1.12, -1, "Mom", "Jay and Pip's mother: loving, loud, always finds out"),
    "boss": ("am_onyx", 1.08, 0, "The boss", "any manager: worn out, close to tears"),
    "teacher": ("af_kore", 1.06, -1, "Ms. Hart", "their teacher: strict, has given up"),
    "guy": ("am_eric", 1.10, 1, "A guy", "any man who happens to be there"),
    "lady": ("af_jessica", 1.12, 0, "A lady", "any woman who happens to be there"),
    "kid": ("af_bella", 1.05, 5, "A kid", "any small boy"),
    "officer": ("am_adam", 1.05, -2, "The officer", "a police officer or examiner: very calm"),
    "biscuit": (None, 1, 0, "Biscuit", "Jay's dog: never speaks, always judges"),
}
PLACES = {"living_room": "Jay's living room", "bedroom": "Jay's bedroom with his gaming desk", "kitchen": "the kitchen", "burger": "Big Bun, a burger place", "classroom": "a classroom", "store": "a supermarket", "street": "the street in front of Jay's house", "car": "a car"}
WHERE = {"living_room": ["roommate", "party", "gift", "couch", "movie", "santa", "dog", "resolution"], "bedroom": ["game", "gaming", "controller", "sleep", "night", "monitor", "phone", "text"], "kitchen": ["mom", "cook", "dinner", "food", "thanksgiving", "family", "recipe"],
         "burger": ["job", "boss", "work", "restaurant", "customer", "hired", "fired", "manager"], "classroom": ["school", "teacher", "test", "homework", "class", "project", "principal"], "store": ["shopping", "store", "buy", "black friday", "sale", "money"],
         "street": ["neighbor", "police", "halloween", "dog", "house", "delivery"], "car": ["drive", "driving", "car", "road", "trip", "uber"]}
ACTS = ("idle", "explain", "point", "shrug", "facepalm", "headgrab", "crossed", "hips", "cheer", "laugh", "wave", "walk", "run", "hold", "phone", "lean", "stomp", "cower", "think", "still")
MOODS = ("neutral", "happy", "angry", "smug", "sad", "shocked", "deadpan", "nervous", "evil", "disgust", "proud")
THINGS = ("phone", "burger", "paper", "gift", "controller", "money", "box", "cup", "trophy", "monitor", "plate", "mic", "baby")
HITS = ("pop", "whoosh", "boing", "ding", "glass", "thud", "womp", "scratch", "crickets", "drum", "cash", "sting")
SELF = {"jay": "nervous", "moose": "happy", "nia": "deadpan", "pip": "happy", "mom": "neutral", "boss": "sad", "teacher": "deadpan", "officer": "deadpan", "biscuit": "deadpan"}
SEASONS = ("", "christmas", "halloween", "birthday")
SHORT, LONG = 61, 120  # seconds: over a minute, because TikTok pays only for videos longer than that
WORDS = (205, 300)
# a bleeped word is written with stars. This harmless one is spoken in its place, and the bleep covers it.
STAND = {"f": "fudge", "s": "shoot", "a": "ash", "b": "bish", "d": "dang", "h": "heck", "g": "gosh"}
RAW = {r"\bf+u+c+k(\w*)": r"f***\1", r"\bshit(\w*)": r"sh*t\1", r"\bbitch(\w*)": r"b****\1", r"\basshole(\w*)": r"a**hole\1", r"\bass\b": "a**", r"\bdumbass\b": "dumba**", r"\bbastard(\w*)": r"b******\1", r"\bdick(\w*)": r"d***\1", r"\bpiss(\w*)": r"p***\1"}


def on(cfg):
    return cfg.get("format") == "comedy"


def bleep(text):
    """Swear words never reach the captions whole."""
    for a, b in RAW.items():
        text = re.sub(a, b, text, flags=re.I)
    return text


def spoken(word):
    """What the voice says for one written word."""
    if "*" not in word:
        return word
    w = re.sub(r"[^\w*]", "", word)
    s = STAND.get(w[:1].lower(), "fudge")
    s = {"ing": s.rstrip("e") + "ing", "in": s.rstrip("e") + "ing", "ed": s.rstrip("e") + "ed"}.get(re.sub(r"^.*\*", "", w), s)
    return s + "".join(re.findall(r"[.,!?;:]+$", word))


def said(text):
    return " ".join(spoken(w) for w in text.split())


def sentences(text):
    return [x for x in re.split(r"(?<=[.?!])\s+", text.strip()) if x]


# ---------------------------------------------------------------- the story
def check(s):
    """What is wrong with a story, in plain words. Empty when it can be filmed."""
    bad = []
    if not isinstance(s.get("scenes"), list) or not s["scenes"] or not isinstance(s.get("lines"), list) or not s["lines"]:
        return ["The story has no scenes or no lines."]
    for i, c in enumerate(s["scenes"], 1):
        if c.get("place") not in PLACES:
            bad.append(f"Scene {i} plays somewhere the studio cannot show.")
        folks = c.get("people") or []
        if not 1 <= len(folks) <= 4 or any(p not in CAST for p in folks):
            bad.append(f"Scene {i} needs one to four people from the cast.")
    n = 0
    for i, x in enumerate(s["lines"], 1):
        if x.get("who") not in CAST or x["who"] == "biscuit":
            bad.append(f"Line {i} is spoken by nobody in the cast.")
        if not str(x.get("line") or "").strip():
            bad.append(f"Line {i} is empty.")
        elif len(str(x["line"]).split()) > 45:
            bad.append(f"Line {i} is too long. Split it, or cut it to 45 words.")
        if not 0 <= int(x.get("scene", 0)) < len(s["scenes"]):
            bad.append(f"Line {i} belongs to no scene.")
        n += len(str(x.get("line") or "").split())
    if n < WORDS[0]:
        bad.append(f"Too short: {n} words. TikTok pays only for videos over a minute, so it needs at least {WORDS[0]}.")
    if n > WORDS[1]:
        bad.append(f"Too long: {n} words. Keep it under {WORDS[1]}, or people swipe away before the ending.")
    return bad


def tidy(s):
    """Fill what may be left out, and drop what the studio does not know."""
    ok = lambda v, among, other: v if v in among else other
    s = {**s, "season": ok(s.get("season"), SEASONS, "")}
    for c in s["scenes"]:
        c["people"] = list(dict.fromkeys(c.get("people") or []))[:4]
    for x in s["lines"]:
        x["line"] = bleep(" ".join(str(x.get("line") or "").split()))
        x["scene"] = max(0, min(len(s["scenes"]) - 1, int(x.get("scene") or 0)))
        folks = s["scenes"][x["scene"]]["people"]
        x["aside"] = bool(x.get("aside"))
        if x["who"] in CAST and not x["aside"] and x["who"] not in folks:
            if x["who"] == "jay":
                x["aside"] = True  # he can talk over anything
            elif len(folks) < 4:
                folks.append(x["who"])
        x["act"], x["mood"] = ok(x.get("act"), ACTS, None), ok(x.get("mood"), MOODS, None)
        x["show"] = x.get("show") if x.get("show") in folks else None
        x["hit"] = ok(x.get("hit"), HITS, None)
        x["prop"] = ok(x.get("prop"), THINGS, None)
        x["react"] = {k: [ok(v[0], ACTS, "still"), ok(v[1], MOODS, "neutral")] for k, v in (x.get("react") or {}).items() if k in folks and isinstance(v, (list, tuple)) and len(v) == 2}
    return s


def seats(place, folks):
    """Who stands where, so the two who matter are in front."""
    if place == "burger":
        crew = [p for p in folks if p in ("boss",)] or folks[:1]
        rest = [p for p in folks if p not in crew]
        return {**dict(zip(crew, ("behind", "till"))), **dict(zip(rest, ("left", "right", "floor")))}
    if place == "car":
        return dict(zip(folks, ("driver", "passenger", "back")))
    if place == "classroom":
        t = [p for p in folks if p in ("teacher", "mom", "boss")]
        return {**dict(zip(t, ("teacher", "right"))), **dict(zip([p for p in folks if p not in t], ("seat2", "seat3", "seat1")))}
    dog = [p for p in folks if p == "biscuit"]
    rest = [p for p in folks if p != "biscuit"]
    if len(rest) == 1:
        return {**dict(zip(rest, ("center",))), **dict(zip(dog, ("floor",)))}
    return {**dict(zip(rest, ("left", "right", "back", "far"))), **dict(zip(dog, ("floor",)))}


def direct(s, seed=1):
    """Lines into cuts: one for every sentence or so, like a comic strip that moves."""
    rnd, shots, last_scene, last_kind = random.Random(seed), [], None, None
    for li, x in enumerate(s["lines"]):
        c = s["scenes"][x["scene"]]
        at = {**seats(c["place"], c["people"]), **(c.get("at") or {})}
        parts, buf = [], ""
        for sent in sentences(x["line"]):  # short sentences share a cut
            buf = (buf + " " + sent).strip()
            if len(buf.split()) >= 6:
                parts.append(buf)
                buf = ""
        if buf:
            parts = parts + [buf] if not parts or len(buf.split()) >= 3 else parts[:-1] + [parts[-1] + " " + buf]
        for k, text in enumerate(parts):
            who, aside = x["who"], x["aside"]
            seen = who in at
            star = x["show"] or (who if seen and not (aside and len(at) > 1) else next((p for p in at if p not in (who, "biscuit")), next(iter(at))))
            cast = []
            for p in at:
                act, mood = "still", (c.get("mood") or {}).get(p) or SELF.get(p, "neutral")
                look = star if p != star else next((q for q in at if q != p and q != "biscuit"), "camera")
                if p in x["react"]:
                    act, mood = x["react"][p]
                if p == star:
                    act, mood = x["act"] or ("explain" if p == who and k % 2 else "idle"), x["mood"] or mood
                if p == who and not aside and p != star:
                    act = "idle"
                if p == who and (aside or x.get("look") == "camera"):
                    look = "camera"
                if p == star and x.get("look"):
                    look = x["look"]
                m = {"who": p, "at": at[p], "act": act, "mood": mood, "look": look, **((c.get("wear") or {}).get(p) or {})}
                if p == star and x["prop"]:
                    m["prop"] = x["prop"]
                elif (c.get("holds") or {}).get(p):
                    m["prop"] = c["holds"][p]
                    m["act"] = "hold" if m["act"] in ("still", "idle", "explain") or m["prop"] == "baby" else m["act"]
                if p == who and (not aside or p == star):
                    m["speaks"] = True
                cast.append(m)
            kind = x.get("cam") if k == 0 or x.get("cam") == "wide" else None
            if not kind:
                if x["scene"] != last_scene:
                    kind = "wide"
                elif li == len(s["lines"]) - 1 and k == len(parts) - 1:
                    kind = "close"
                elif len(at) > 1 and last_kind in ("close", "low"):
                    kind = rnd.choice(("two", "two", "close", "wide"))
                else:
                    kind = "close"
            cam = {"kind": kind, "on": star, "side": 1 if len(shots) % 2 else -1, "move": x.get("move") or ("crash" if x["mood"] in ("shocked", "evil") and kind == "close" else "push")}
            if kind == "two" and star != who and who in at:
                cam["with"] = who
            if x["mood"] == "angry" and who == star:
                cam["shake"] = True
            shots.append({"id": f"S{len(shots) + 1:02d}", "template": "sitcom", "place": c["place"], "night": bool(c.get("night")), "season": s["season"], "params": {k2: c[k2] for k2 in ("broken", "board", "sign") if c.get(k2)}, "item": c.get("item"),
                          "cast": cast, "camera": cam, "who": who, "aside": aside, "narration": text, "subtitle": text, "line": li, "hit": x["hit"] if k == (len(parts) - 1 if x.get("late") else 0) else None, "pause": float(x.get("pause") or 0) if k == len(parts) - 1 else 0,
                          "emphasis": "", "fact_ids": [], "transition": "cut", "sfx": None, "seed": seed + len(shots), "host": {"on": False, "meow": False}})
            last_scene, last_kind = x["scene"], kind
    return {"shots": shots}


# ---------------------------------------------------------------- voices
def _line(text, who, mood=None):
    from . import voice
    v, speed, up, *_ = CAST[who]
    k = 2 ** (up / 12)
    fast = {"angry": 1.06, "shocked": 1.08, "sad": .92, "deadpan": .96, "evil": .95}.get(mood, 1)
    a = voice._raw(voice.phonemes(said(text)), {"voice": v, "voice_speed": min(1.5, speed * fast / k)})  # slower first, because raising the pitch speeds it up again
    if up:
        n = int(len(a) / k)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    return voice._trim(a)


def perform(shots, out, lead=.05, tail=.55):
    """Everybody's lines in order, close together like people who interrupt each other. Returns seconds, words with times, and how much was understood."""
    import soundfile as sf
    from . import voice
    parts, t = [np.zeros(int(lead * SR), np.float32)], lead
    for i, s in enumerate(shots):
        mood = next((m["mood"] for m in s["cast"] if m["who"] == s["who"]), None)
        a = _line(s["narration"], s["who"], mood)
        a = a * (.12 / max(1e-4, float(np.sqrt(np.mean(a[np.abs(a) > .01] ** 2)))))
        s["voice_start"], s["start"] = round(t, 3), 0.0 if i == 0 else round(t - .05, 3)
        same = i + 1 < len(shots) and shots[i + 1]["line"] == s["line"]
        g = tail if i == len(shots) - 1 else s["pause"] + (.12 if same else .20)
        parts += [a, np.zeros(int(g * SR), np.float32)]
        t += len(a) / SR + g
    for a, b in zip(shots, shots[1:]):
        a["duration"] = round(b["start"] - a["start"], 3)
    shots[-1]["duration"] = round(t - shots[-1]["start"], 3)
    x = np.concatenate(parts)
    heard = [{**s, "narration": said(s["narration"])} for s in shots]
    words, matched = voice.align(heard, voice.listen(x))
    real = [w for s in shots for w in s["narration"].split()]
    x = np.clip(x, -1, 1)
    for w, r in zip(words, real):
        w["w"] = r
        if "*" in r:
            a, b = int((w["s"] - .02) * SR), int((w["e"] + .03) * SR)
            n = max(1, min(len(x), b) - a)
            tone = .16 * np.sin(2 * np.pi * 1000 * np.arange(n) / SR)
            f = min(n // 2, int(.006 * SR))
            tone[:f] *= np.linspace(0, 1, f)
            tone[n - f:] *= np.linspace(1, 0, f)
            x[a:a + n] = tone
    sf.write(out, x, SR)
    fps = 30
    env = np.array([np.sqrt(np.mean(x[int(k * SR / fps):int((k + 1) * SR / fps) + 1] ** 2)) for k in range(int(len(x) / SR * fps))])
    env = np.clip((env - .012) / .13, 0, 1) ** .7
    return len(x) / SR, words, matched, [round(float(v), 2) for v in env]


def spec(st, jid, s, **kw):
    """What the renderer needs for one cut."""
    from .pipeline import parts
    c, nar = st.cfg, st.out(jid, "narration")
    fps = c["fps"]
    a = round(s["start"] * fps)
    n = round((s["start"] + s["duration"]) * fps) - a + 2 * c["frame_step"]
    talk = nar["talk"][a:a + n] or [0]
    cast = [{**{k: v for k, v in m.items() if k != "speaks"}, **({"talk": talk} if m.get("speaks") else {})} for m in s["cast"]]
    w = c["render_width"]
    samples = ((st.out(jid, "previews") or {}).get("samples") or {}).get(s["id"], c["samples"])
    return {"template": "sitcom", "place": s["place"], "night": s["night"], "season": s["season"], "params": s["params"], "item": s.get("item"), "cast": cast, "camera": s["camera"], "seed": s["seed"], "frames": n, "fps": fps, "step": c["frame_step"],
            "width": w, "height": w * 16 // 9, "samples": samples, "engine": c["engine"], "cuts": [[0, "main"]], "parts": parts(n, [[0, "main"]], c["frame_step"], w, samples, s["start"] < .5, c["crisp"]), **kw}


# ---------------------------------------------------------------- sound
def _env(n, a=.004, d=.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def _sweep(f0, f1, sec, bend=1.0):
    n = int(sec * SR)
    u = np.linspace(0, 1, n) ** bend
    return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR)


def hit(kind, rng):
    """One comic sound, made from scratch."""
    from .sound import _noise
    if kind == "pop":
        x = _sweep(300, 900, .09) * _env(int(.09 * SR), .002, .03)
    elif kind == "whoosh":
        x = _noise(.32, rng, 500, 5000) * np.hanning(int(.32 * SR)) * 2.2
    elif kind == "boing":
        n = int(.65 * SR)
        t = np.arange(n) / SR
        x = np.sin(2 * np.pi * (170 * t + 9 * np.sin(2 * np.pi * 11 * t) * np.exp(-t * 4))) * _env(n, .003, .22)
    elif kind == "ding":
        n = int(1.1 * SR)
        t = np.arange(n) / SR
        x = sum(g * np.sin(2 * np.pi * f * t) for f, g in ((1568, .6), (3136, .25), (4210, .12))) * _env(n, .002, .32)
    elif kind == "glass":
        x = np.zeros(int(.9 * SR))
        for _ in range(26):
            at, f = int(abs(rng.normal(0, .12)) * SR), rng.uniform(2200, 8200)
            n = int(rng.uniform(.05, .28) * SR)
            y = np.sin(2 * np.pi * f * np.arange(n) / SR) * _env(n, .001, .05) * rng.uniform(.1, .45)
            x[at:at + n] += y[:max(0, len(x) - at)]
        y = _noise(.12, rng, 1500, 9000)
        x[:len(y)] += y * _env(len(y), .001, .03) * 2
    elif kind == "thud":
        x = _sweep(150, 45, .32, .5) * _env(int(.32 * SR), .002, .10) * 1.3
    elif kind == "womp":
        x = np.concatenate([np.tanh(2.2 * _sweep(f, f * k, d)) * np.minimum(1, np.linspace(0, 14, int(d * SR))) * np.linspace(1, .5, int(d * SR)) for f, k, d in ((233, .98, .26), (220, .98, .26), (207, .98, .26), (196, .80, .75))]) * .5
    elif kind == "scratch":
        y = _noise(.42, rng, 700, 6000)
        x = y * np.abs(np.sin(np.linspace(0, 7.5, len(y)))) ** .6 * np.linspace(1, .3, len(y)) * 2
    elif kind == "crickets":
        n = int(1.5 * SR)
        t = np.arange(n) / SR
        x = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 26 * t) > 0) * (np.sin(2 * np.pi * 2.1 * t) > .1) * .22
    elif kind == "drum":
        x = np.zeros(int(.75 * SR))
        for at, f in ((0, 190), (.16, 150)):
            y = _sweep(f, f * .55, .16, .5) * _env(int(.16 * SR), .001, .06)
            x[int(at * SR):int(at * SR) + len(y)] += y
        y = _noise(.4, rng, 4000, 14000)
        x[int(.33 * SR):int(.33 * SR) + len(y)] += (y * _env(len(y), .001, .11))[:len(x) - int(.33 * SR)] * 1.6
    elif kind == "cash":
        x = np.zeros(int(.8 * SR))
        for at, f in ((0, 2093), (.09, 2794)):
            y = np.sin(2 * np.pi * f * np.arange(int(.6 * SR)) / SR) * _env(int(.6 * SR), .001, .14)
            x[int(at * SR):int(at * SR) + len(y)] += y[:len(x) - int(at * SR)] * .6
    else:  # sting: three low notes that say "oh no"
        x = np.zeros(int(1.5 * SR))
        for at, f in ((0, 98), (.22, 98), (.44, 73.4)):
            n = int((1.0 if at > .4 else .2) * SR)
            t = np.arange(n) / SR
            y = np.tanh(2 * (np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) + .3 * np.sin(6 * np.pi * f * t))) * _env(n, .006, .40)
            x[int(at * SR):int(at * SR) + n] += y[:len(x) - int(at * SR)] * .7
    return np.asarray(x, np.float64) / (np.abs(x).max() + 1e-9)


def beat(sec, seed, season=""):
    """A light, plucky groove that keeps moving and leaves room for the voices."""
    rng = np.random.default_rng(seed)
    bpm = float(rng.choice([96, 100, 104, 108]))
    q, n = 60 / bpm, int(sec * SR)
    L, R = np.zeros(n + SR), np.zeros(n + SR)
    root = float(rng.choice([196.0, 207.65, 220.0]))
    chords = [[(0, 4, 7), (9, 12, 16), (5, 9, 12), (7, 11, 14)], [(0, 3, 7), (8, 12, 15), (3, 7, 10), (10, 14, 17)]][int(rng.integers(2))]
    note = lambda st: root * 2 ** (st / 12)

    def pluck(f, d, g):
        m = int(d * SR)
        t = np.arange(m) / SR
        return g * (np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) * np.exp(-t * 14) + .2 * np.sin(6 * np.pi * f * t) * np.exp(-t * 22)) * _env(m, .003, d * .28)

    def put(x, at, pan=0.0):
        i = int(at * SR)
        x = x[:max(0, len(L) - i)]
        L[i:i + len(x)] += x * (1 - max(0, pan))
        R[i:i + len(x)] += x * (1 + min(0, pan))
    hats, clap = [_noise_hat(rng, .05) for _ in range(3)], _noise_hat(rng, .13, 1100, 5200)
    kick = _sweep(120, 46, .20, .4) * _env(int(.20 * SR), .002, .08)
    bars = int(sec / (4 * q)) + 1
    pat = [int(v) for v in rng.choice([0, 1, 2], 8)]
    for b in range(bars):
        c, t0 = chords[b % 4], b * 4 * q
        put(pluck(note(c[0] - 24), q * 1.2, .55), t0)
        put(pluck(note(c[0] - 24), q * .7, .38), t0 + 1.5 * q)
        put(pluck(note(c[2] - 24), q * .9, .42), t0 + 2.5 * q)
        for k in range(8):
            sw = .06 * q if k % 2 else 0
            if k % 2 or k == 0:
                put(pluck(note(c[pat[(k + b) % 8] % 3] + (12 if (k + b) % 5 == 0 else 0)), .34, .20), t0 + k * q / 2 + sw, .35 if k % 4 == 1 else -.35)
            put(hats[k % 3] * (.08 if k % 2 else .045), t0 + k * q / 2 + sw, .2)
        put(kick * .55, t0)
        put(kick * .45, t0 + 2.5 * q)
        put(clap * .16, t0 + q)
        put(clap * .16, t0 + 3 * q)
        if season == "christmas":
            for k in range(8):
                put(_noise_hat(rng, .045, 5500, 12000) * .07, t0 + k * q / 2)
    x = np.stack([L[:n], R[:n]])
    f = min(n // 4, int(.5 * SR))
    x[:, -f:] *= np.linspace(1, .2, f)
    return x


def _noise_hat(rng, sec, lo=6000, hi=15000):
    from .sound import _noise
    x = _noise(sec, rng, lo, hi)
    return x / (np.abs(x).max() + 1e-9) * _env(len(x), .001, sec * .3)


def poster(shots):
    """The cut that makes the best cover: a close face with a strong expression, early enough not to give the ending away."""
    loud = {"shocked": 4, "evil": 3, "angry": 3, "proud": 2, "smug": 2}
    early = shots[:max(1, len(shots) * 3 // 4)]
    return max(early, key=lambda s: loud.get(next((m["mood"] for m in s["cast"] if m["who"] == s["camera"]["on"]), ""), 0) + (s["camera"]["kind"] == "close") + .5 * (s["camera"]["on"] == "moose"))["id"]


def mix(voice, shots, seed, season=""):
    from .sound import _add, _conv
    rng, n = np.random.default_rng(seed), len(voice)
    bed, fx = beat((n + 1) / SR, seed, season)[:, :n] * .22, np.zeros((2, n))
    for a, b in zip([None] + shots, shots):
        if a and (a["place"], a["night"]) != (b["place"], b["night"]):
            _add(fx, hit("whoosh", rng), b["start"] - .16, 0, .07)
        if b.get("hit"):
            k = b["hit"]
            _add(fx, hit(k, rng), max(0, b["start"] + (.02 if k in ("glass", "thud", "scratch", "sting", "pop", "boing", "whoosh") else b["duration"] - max(.25, b.get("pause", 0)))), 0, .16)
    w = int(.05 * SR)
    env = _conv(np.abs(voice), np.ones(w) / w)
    talk = _conv((env > .012).astype(float), np.hanning(int(.25 * SR)) / np.hanning(int(.25 * SR)).sum())
    v, m = np.stack([voice, voice]).astype(np.float64), talk > .9
    bed = bed * (1 - .45 * np.clip(talk, 0, 1))
    level = lambda b: 20 * np.log10(np.sqrt(np.mean(v[:, m] ** 2)) / (np.sqrt(np.mean(b[:, m] ** 2)) + 1e-9))
    bed *= min(1, 10 ** ((level(bed) - 16) / 20))
    ratio = level(bed)
    return np.tanh((v + bed + fx) * .95) / np.tanh(1), float(ratio)


# ---------------------------------------------------------------- writing
def when(today=None):
    """What is coming up, so stories fit the season they are posted in. [(name, days away)]"""
    d = today or date.today()

    def nth(y, m, wd, n):  # the nth weekday of a month
        a = date(y, m, 1)
        return a + timedelta((wd - a.weekday()) % 7 + 7 * (n - 1))
    out = []
    for y in (d.year, d.year + 1):
        for name, x in (("New Year's resolutions", date(y, 1, 2)), ("Valentine's Day", date(y, 2, 14)), ("April Fools' Day", date(y, 4, 1)), ("Mother's Day", nth(y, 5, 6, 2)), ("the last day of school", date(y, 6, 10)), ("summer jobs", date(y, 7, 5)),
                        ("back to school", date(y, 8, 25)), ("Halloween", date(y, 10, 31)), ("Thanksgiving", nth(y, 11, 3, 4)), ("Black Friday", nth(y, 11, 3, 4) + timedelta(1)), ("Christmas", date(y, 12, 25))):
            if 0 <= (x - d).days <= 45:
                out.append((name, (x - d).days))
    return sorted(out, key=lambda v: v[1])


FORMULA = """How these stories work:
- Jay tells it straight to his friends, fast and fed up. His first line says something absurd as plain fact ("My best friend just got hired as a school principal.").
- Moose does the worst possible thing with total confidence. It gets worse three times, each time bigger than you expect.
- Other people react like normal people would. That is where the laughs are. Short lines. People interrupt.
- Something small said early comes back at the end.
- The LAST line is a twist: it changes what the whole story meant, or Jay ends up paying for it. Never explain the joke, never end on a lesson.
- Concrete beats vague: a number, a brand-new silly rule, a name for the dog.
- Swear lightly, two to five times in the whole story, written with stars: f***ing, sh*t, a**, b****. Never slurs; never jokes about race, religion, bodies, disability, sex, or real people."""


def ideas(st, category, n=6):
    """New premises for one kind of story. Returns the ids of the new topics."""
    from .llm import INT, STR, arr, obj
    db = st.db
    done = [t["title"] for t in db.q("SELECT title FROM topics ORDER BY id DESC LIMIT 60")]
    soon = when()
    season = f"Coming up: {soon[0][0]}, in {soon[0][1]} days. At least two ideas must be about that.\n" if soon else ""
    r = st.llm.ask(f"{FORMULA}\n\nThe cast: " + "; ".join(f"{v[3]}: {v[4]}" for v in CAST.values()) + f"\nPlaces: {', '.join(PLACES.values())}\n\nKind of story: {category}\n{season}Already used, do not repeat: {'; '.join(done) or 'nothing'}\n\n"
                   f"Give {n} ideas for 80-second stories. title: at most 8 words, the way a friend would text it. angle: two sentences: what goes wrong, and the twist. Score surprise, relatable and visual from 1 to 10, honestly.",
                   obj(ideas=arr(obj(title=STR, angle=STR, surprise=INT, relatable=INT, visual=INT), 3, n)), "You write short comedy for TikTok. You are specific, quick and never explain a joke.", .9, seed=int(time.time()) % 9999)
    added = []
    for t in r["ideas"]:
        if flat(t["title"]) in [flat(x) for x in done]:
            continue
        v = {k: max(1, min(10, t[k])) for k in ("surprise", "relatable", "visual")}
        done.append(t["title"])
        added.append(db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES(?,?,?,?,?,?,?,?)", t["title"][:90], category, bleep(t["angle"]), "", json.dumps(v), round(8 * sum(v.values()) / 3), "discovery", time.time()))
    return added


def write(st, topic, seed=11):
    """A whole story for one premise. It is written, then punched up once by the same pen."""
    from .llm import STR, INT, arr, obj
    pen = st.llm.writer(st.cfg["writer_model"])
    if pen is not st.llm:
        st.llm.unload()
    enum = lambda v: {"type": "string", "enum": list(v)}  # noqa: E731
    yes = {"type": "boolean"}
    form = obj(title=STR, caption=STR, hashtags=arr(STR, 3, 5), season=enum(SEASONS), scenes=arr(obj(place=enum(PLACES), night=yes, people=arr(enum(CAST), 1, 4)), 1, 4),
               lines=arr(obj(who=enum([k for k in CAST if k != "biscuit"]), line=STR, scene=INT, aside=yes, show=enum(CAST), act=enum(ACTS), mood=enum(MOODS), hit=enum(("none", *HITS))), 14, 34))
    example = json.loads((STORIES / "driving_test.json").read_text())
    ex = "\n".join(f"{x['who']}{' (telling it)' if x.get('aside') else ''}: {x['line']}" for x in example["lines"])
    ask = (f"{FORMULA}\n\nThe cast: " + "; ".join(f"{k} = {v[3]}: {v[4]}" for k, v in CAST.items()) + "\nPlaces: " + "; ".join(f"{k} = {v}" for k, v in PLACES.items()) +
           f"\n\nA story that works, for its rhythm only. Do not reuse its joke:\n{ex}\n\nNow write this one: {topic['title']}\nIdea: {topic['angle']}\n\n"
           f"Between 225 and 275 spoken words in 20 to 32 lines. aside = true when Jay tells it over the pictures, false when someone speaks inside the scene. scene counts from 0. show = who the camera is on. act and mood are what that person does. hit = a comic sound, on at most six lines, otherwise none. "
           "title: at most 8 words. caption: what a teenager would write under the video, lower case, no hashtags.")
    out, bad = None, []
    for k in range(4):
        r = pen.ask(ask + (f"\n\nYour last try had problems: {' '.join(bad)} Fix them." if bad else ""), form, "You write short comedy for TikTok. You are specific, quick and never explain a joke.", .85, seed=seed + k, max_tokens=5000)
        r = tidy(r)
        bad = check(r)
        if not bad:
            out = r
            break
        st.db.log("Rewriting: " + " ".join(bad), stage="script")
    if not out:
        raise RuntimeError("The story did not come out right: " + " ".join(bad))
    try:  # one more pass over the words only: sharper reactions, a better last line
        lines = "\n".join(f"{i}. {x['who']}: {x['line']}" for i, x in enumerate(out["lines"]))
        r = pen.ask(f"{FORMULA}\n\nHere is a draft:\n{lines}\n\nPunch it up. Keep who says what and the number of lines. Cut filler words, make reactions funnier and more specific, and make the last line a real twist. Return all {len(out['lines'])} lines in order.",
                    obj(lines=arr(STR, len(out["lines"]), len(out["lines"]))), "You are the comedian who fixes other people's scripts.", .8, seed=seed + 7, max_tokens=3000)
        better = tidy(json.loads(json.dumps({**out, "lines": [{**x, "line": re.sub(r"^\s*\d+\.\s*|^\s*\w+:\s*", "", y)} for x, y in zip(out["lines"], r["lines"])]})))
        if len(r["lines"]) == len(out["lines"]) and not check(better):
            out = better
    except (ValueError, KeyError) as e:
        st.db.log(f"The second pass was skipped: {e}", stage="script")
    pen.unload()
    return finish(out)


def own(st, jid):
    """The owner's own script: one line each, "Moose: what he says". A line without a name is Jay telling it."""
    p = st.db.one("SELECT * FROM plans WHERE job_id=? AND own=1", jid)
    if not p or not p["draft"]:
        return None
    names, lines, folks = {k: k for k in CAST} | {v[3].lower(): k for k, v in CAST.items()}, [], ["jay"]
    for row in p["draft"].split("\n"):
        if not row.strip():
            continue
        a, sep, b = row.partition(":")
        who = names.get(a.strip().lower()) if sep else None
        if who and who != "biscuit" and b.strip():
            lines.append({"who": who, "line": b.strip(), "scene": 0})
            folks.append(who)
        else:
            lines.append({"who": "jay", "line": row.strip(), "scene": 0, "aside": True})
    return {**finish({"title": p["title"], "caption": p["angle"] or p["title"], "hashtags": ["comedy", "storytime", "animation"], "scenes": [{"place": "living_room", "people": list(dict.fromkeys(folks))[:4]}], "lines": lines}), "by_owner": True}


def finish(s):
    """A story as the rest of the studio expects a script."""
    s = tidy(s)
    tags = [re.sub(r"[^A-Za-z0-9]", "", h) for h in s.get("hashtags") or []]
    return {**s, "title": str(s.get("title") or "Story")[:90], "description": bleep(str(s.get("caption") or s.get("title") or ""))[:400], "hashtags": [t for t in dict.fromkeys(tags) if t][:5], "hook_style": "story", "drafts": 1,
            "beats": [{"line": x["line"], "fact_ids": [], "who": x["who"], "name": CAST[x["who"]][3], "aside": x["aside"]} for x in s["lines"]]}


def edit(st, jid, b):
    """The owner's changes to the words. Who speaks and what happens stay as they are."""
    s = st.out(jid, "script")
    new, title = b.get("beats"), " ".join(str(b.get("title") or "").split())[:90]
    if not title:
        raise ValueError("The video needs a title")
    if not isinstance(new, list) or len(new) != len(s["lines"]) or not all(isinstance(x, dict) for x in new):
        raise ValueError("Each line belongs to one moment, so lines cannot be added or removed here")
    for x, y in zip(s["lines"], new):
        x["line"] = " ".join(str(y.get("line") or "").split())[:400]
        if not x["line"]:
            raise ValueError("A line is empty. Everybody needs something to say.")
    s = {**finish({**s, "title": title, "caption": str(b.get("description") or "")}), "by_owner": True}
    now = time.time()
    with st.db.tx() as c:
        for name, o in (("script", s), ("storyboard", direct(s, sum(map(ord, jid))))):
            c.execute("UPDATE stages SET output=?, finished=? WHERE job_id=? AND name=?", (json.dumps(o), now, jid, name))
    return check(s)


def in_season(a, b, today=None):
    d = (today or date.today()).strftime("%m-%d")
    return a <= d <= b if a <= b else d >= a or d <= b


def stock(st, today=None):
    """Hand-written premises: a small free model writes good lines, but thinks of weak ideas. Seasonal ones appear in their weeks and leave after them."""
    db, cats = st.db, {c.lower(): c for c in st.cfg["categories"]}
    have = {r["title"] for r in db.q("SELECT title FROM topics")}
    for cat, title, angle, when_ in json.loads((STORIES / "premises.json").read_text()):
        fits = not when_ or in_season(*when_.split(), today)
        if title not in have and fits and cat.lower() in cats:
            db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES(?,?,?,?,?,?,?,?)", title, cats[cat.lower()], angle, "", json.dumps({"surprise": 9, "visual": 9}), 100 if when_ else 90, "premise", time.time())
        elif title in have and when_:
            db.run("UPDATE topics SET status=? WHERE title=? AND origin='premise' AND status=?", *(("candidate", title, "resting") if fits else ("resting", title, "candidate")))


def starters(st, today=None):
    """The hand-written stories that come with the studio, each offered once to every comedy channel."""
    seen, new = st.db.get("comedy_seen") or [], []
    order = [x for x in (STORIES / "order.txt").read_text().split() if x]
    stock(st, today)
    for name in reversed(order):  # the first in the list is loaded last, so it is the one on top
        a, b = json.loads((STORIES / f"{name}.json").read_text()).get("dates") or ("01-01", "12-31")
        if name in seen or not in_season(a, b, today):  # a Halloween story waits for its season
            continue
        load(st, STORIES / f"{name}.json")
        seen = [*seen, name]
        st.db.set("comedy_seen", seen)
        new.append(name)
    return new


def load(st, path):
    s = json.loads(Path(path).read_text())
    if bad := check(tidy(s)):
        raise ValueError(f"{Path(path).name}: " + " ".join(bad))
    s, db = finish(s), st.db
    cats = st.cfg["categories"]
    t = db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES(?,?,?,?,?,?,?,?)", s["title"], s.get("category") if s.get("category") in cats else cats[0], s.get("angle") or s["description"], "", "{}", 90, "by hand", time.time())
    jid = st.create(t)
    for n, o in (("research", {"claims": 0, "by_hand": True}), ("script", s), ("storyboard", direct(s, sum(map(ord, jid))))):
        db.run("UPDATE stages SET status='done', finished=?, output=? WHERE job_id=? AND name=?", time.time(), json.dumps(o), jid, n)
    st.set(jid, "script review")
    db.log(f"Story ready: {s['title']}; waiting for the script to be approved", jid, "script")
    return jid
