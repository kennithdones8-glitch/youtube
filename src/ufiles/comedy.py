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
    "coach": ("am_onyx", 1.12, -1, "Coach Dale", "the basketball coach from Texas: calls everybody son, compares everything to cattle"),
    "ollie": ("bm_george", 1.06, 1, "Ollie", "the exchange student from London: polite, dry, horrified by everything"),
    "tony": ("am_michael", 1.14, 0, "Tony", "from Brooklyn: drives, delivers, sells, and gives advice nobody asked for"),
    "nana": ("bf_emma", 1.0, -1, "Nana", "Jay and Pip's grandmother from Louisiana: sweet, slow, and the most dangerous person in the room"),
    "biscuit": (None, 1, 0, "Biscuit", "Jay's dog: never speaks, always judges"),
}
PLACES = {"living_room": "Jay's living room", "bedroom": "Jay's bedroom with his gaming desk", "kitchen": "the kitchen", "burger": "Big Bun, a burger place", "classroom": "a classroom", "store": "a supermarket", "street": "the street in front of Jay's house", "car": "a car", "gym": "the school gym with a basketball hoop", "hallway": "a school hallway with lockers"}
WHERE = {"living_room": ["roommate", "party", "gift", "couch", "movie", "santa", "dog", "resolution"], "bedroom": ["game", "gaming", "controller", "sleep", "night", "monitor", "phone", "text"], "kitchen": ["mom", "cook", "dinner", "food", "thanksgiving", "family", "recipe"],
         "burger": ["job", "boss", "work", "restaurant", "customer", "hired", "fired", "manager"], "classroom": ["school", "teacher", "test", "homework", "class", "project", "principal"], "store": ["shopping", "store", "buy", "black friday", "sale", "money"],
         "street": ["neighbor", "police", "halloween", "dog", "house", "delivery"], "car": ["drive", "driving", "car", "road", "trip", "uber"], "gym": ["basketball", "coach", "sport", "sports", "team", "workout", "dunk"], "hallway": ["locker", "hallway", "crush", "late"]}
ACTS = ("idle", "explain", "point", "shrug", "facepalm", "headgrab", "crossed", "hips", "cheer", "laugh", "wave", "walk", "run", "hold", "phone", "lean", "stomp", "cower", "think", "zip", "knees", "stare", "blink", "still", "dance", "spin", "backflip", "fall", "down", "faint", "flex", "sneak", "enter", "leave", "score", "dribble", "shoot", "lift", "five", "bonk", "write", "erase", "panic", "rub", "yell", "sip")
ROOM = ("dance", "spin", "backflip", "fall", "down", "faint", "sneak", "enter", "leave", "walk", "run", "dribble", "shoot")  # what nobody can do in a chair or behind a counter
MOODS = ("neutral", "happy", "angry", "smug", "sad", "shocked", "deadpan", "nervous", "evil", "disgust", "proud", "dazed")
THINGS = ("recap", "phone", "burger", "paper", "gift", "controller", "money", "box", "cup", "trophy", "monitor", "plate", "burntpan", "mic", "baby", "slice", "basketball", "brownie", "keys", "remote", "hotdog", "bag", "pen", "pencil", "flowers", "mug", "dish", "clippers", "can", "charger", "bike", "barbell", "backpack", "note", "volcano", "photo", "upsidedown", "menu", "marker", "locker", "eggs", "bus", "fry", "fries", *(f"score{n}" for n in range(11)))
HITS = ("pop", "whoosh", "boing", "ding", "glass", "thud", "womp", "scratch", "crickets", "drum", "cash", "sting", "crowd")
SELF = {"jay": "nervous", "moose": "happy", "nia": "deadpan", "pip": "happy", "mom": "neutral", "boss": "sad", "teacher": "deadpan", "officer": "deadpan", "coach": "proud", "ollie": "nervous", "tony": "smug", "nana": "happy", "biscuit": "deadpan"}
# what people wear changes from story to story; their faces, hair and glasses never do
WARDROBE = {"jay": ((.90, .43, .02), (.12, .24, .52), (.62, .10, .08), (.78, .76, .70)), "moose": ((.045, .30, .27), (.55, .09, .06), (.80, .46, .05), (.16, .18, .40)), "nia": ((.30, .12, .55), (.05, .30, .30), (.75, .22, .10), (.80, .28, .42)),
            "pip": ((.85, .10, .16), (.95, .62, .10), (.20, .50, .30), (.55, .25, .60)), "mom": ((.05, .36, .22), (.62, .14, .20), (.14, .28, .50), (.72, .42, .10))}
CAMS = ("wide", "full", "two", "close", "low", "board", "lift", "aboard", "look")  # board: the big card somebody holds up fills the picture; lift: from the feet to what they carry over their head; look: something else than the people (car "roadside": cow, sign or fuel; street "search": the helicopter)
LIGHTS = ("", "golden", "gloomy", "tense", "party")  # how a scene is lit, see blender/sitcom.py; "" is the usual bright day or cosy night
ONCE = ("backflip", "fall", "faint", "enter", "leave", "spin", "shoot")  # done once, not again in every cut of a long line
# basketball that is really played (blender/plays.py), and the seconds each needs until the ball has landed
PLAYS = {"drive": 1.5, "three": 2.5, "far": 2.9, "miss": 2.4, "cross": 2.0, "dunk": 2.1, "race": 2.6, "lead": 2.0, "drop": 1.5, "back": 1.6, "steal": 3.2}
SEASONS = ("", "christmas", "halloween", "birthday")
SHORT, LONG = 61, 120  # seconds: over a minute, because TikTok pays only for videos longer than that
WORDS = (205, 300)
LENGTHS = {  # which one new stories get is the setting "length"
    "short": {"name": "under a minute", "words": (150, 200), "aim": 178, "seconds": (40, 60), "why": "To grow. TikTok does not pay for these."},
    "rewards": {"name": "over a minute", "words": WORDS, "aim": 242, "seconds": (SHORT, LONG), "why": "For Creator Rewards, from 10,000 followers."},
}
BRIEF = 150  # words a story marked "short": true needs: the owner asked for videos under a minute on December 30
OPENING = 10  # words in the first sentence, at most
# a bleeped word is written with stars. This harmless one is spoken in its place, and the bleep covers it.
STAND = {"f": "fudge", "s": "shoot", "a": "ash", "b": "bish", "d": "dang", "h": "heck", "g": "gosh"}
RAW = {r"\bf+u+c+k(\w*)": r"f***\1", r"\bshit(\w*)": r"sh*t\1", r"\bbitch(\w*)": r"b****\1", r"\basshole(\w*)": r"a**hole\1", r"\bass\b": "a**", r"\bdumbass\b": "dumba**", r"\bbastard(\w*)": r"b******\1", r"\bdick(\w*)": r"d***\1", r"\bpiss(\w*)": r"p***\1"}


WHOLE = (("b******", "bastard"), ("b****", "bitch"), ("f***", "fuck"), ("sh*t", "shit"), ("d***", "dick"), ("p***", "piss"), ("a**", "ass"))


def on(cfg):
    return cfg.get("format") == "comedy"


def bleep(text):
    """Swear words never reach the captions whole."""
    for a, b in RAW.items():
        text = re.sub(a, b, text, flags=re.I)
    return text


def spoken(word, loud=False):
    """What the voice says for one written word. loud: the owner wants swearing heard, and stars only in the captions."""
    if "*" not in word:
        return word
    if loud:
        for a, b in WHOLE:
            word = word.replace(a, b).replace(a.capitalize(), b.capitalize())
        return word.replace("*", "")
    w = re.sub(r"[^\w*]", "", word)
    s = STAND.get(w[:1].lower(), "fudge")
    s = {"ing": s.rstrip("e") + "ing", "in": s.rstrip("e") + "ing", "ed": s.rstrip("e") + "ed"}.get(re.sub(r"^.*\*", "", w), s)
    return s + "".join(re.findall(r"[.,!?;:]+$", word))


def said(text, loud=False):
    return " ".join(spoken(w, loud) for w in text.split())


def sentences(text):
    return [x for x in re.split(r"(?<=[.?!])\s+", text.strip()) if x]


# ---------------------------------------------------------------- the story
def flows(lines):
    """Which lines go on in the same breath as the one before: whatever somebody says in a row, up to 45 words. "flow" in a line decides it by hand."""
    out, n = set(), 0
    for i, x in enumerate(lines):
        a, size = lines[i - 1] if i else {}, len(x["line"].split())
        same_ = a.get("who") == x["who"] and a.get("voice") == x.get("voice")
        go = x["flow"] if x.get("flow") is not None else not (a.get("pause") or a.get("play") or x.get("play")) and n + size <= 45
        n = n + size if same_ and go else size
        if same_ and go:
            out.add(i)
    return out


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
    if s.get("short") and n < BRIEF:
        bad.append(f"Too short: {n} words. Even a short one needs at least {BRIEF}.")
    elif n < WORDS[0] and not s.get("short"):
        bad.append(f"Too short: {n} words. TikTok pays only for videos over a minute, so it needs at least {WORDS[0]}.")
    most = LENGTHS["short" if s.get("short") else "rewards"]["words"][1]
    if n > most:
        bad.append(f"Too long: {n} words. Keep it under {most}" + (", or it runs over a minute." if s.get("short") else ", or people swipe away before the ending."))
    return bad


def tidy(s):
    """Fill what may be left out, and drop what the studio does not know."""
    ok = lambda v, among, other: v if v in among else other
    s = {**s, "season": ok(s.get("season"), SEASONS, "")}
    for c in s["scenes"]:
        c["light"] = ok(c.get("light"), LIGHTS, "")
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
        t = x.get("then")  # [words, act, mood, camera if it changes]: from these words on there is a new picture, so nobody is on the floor before they fall
        x["then"] = [t[0], ok(t[1], ACTS, None), ok(t[2], MOODS, None), *(t[3:4] if t[-1] in CAMS else [])] if isinstance(t, (list, tuple)) and len(t) in (3, 4) and x["line"].find(bleep(str(t[0]))) > 0 else None
        x["cuts"] = {str(k): {"scene": v["scene"], "show": v["show"], "act": ok(v.get("act"), ACTS, None), "mood": ok(v.get("mood"), MOODS, None), "cam": v.get("cam") if v.get("cam") in CAMS else None, **({"prop": v["prop"]} if v.get("prop") in THINGS else {})}  # one picture of the line that is somewhere else: {"0": {scene, show, act, mood, cam, prop}}
                     for k, v in (x.get("cuts") or {}).items() if isinstance(v, dict) and isinstance(v.get("scene"), int) and 0 <= v["scene"] < len(s["scenes"]) and v.get("show") in s["scenes"][v["scene"]]["people"]} if isinstance(x.get("cuts"), dict) else {}
        x["voice"] = x.get("voice") if x.get("voice") in CAST and x["voice"] != "biscuit" else None  # said in another voice: a fake accent that slips
        g = x.get("play") if isinstance(x.get("play"), dict) and s["scenes"][x["scene"]]["place"] == "gym" else None
        x["play"] = {k: g[k] for k in ("kind", "by", "on")} if g and g.get("kind") in PLAYS and g.get("by") in folks and g.get("on") in folks and g["by"] != g["on"] else None
        x["react"] = {k: [ok(v[0], ACTS, "still"), ok(v[1], MOODS, "neutral"), *(v[2:] if v[-1] in THINGS else [])] for k, v in (x.get("react") or {}).items() if k in folks and isinstance(v, (list, tuple)) and len(v) in (2, 3)}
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
    if len(rest) == 1 and not dog:
        return {**dict(zip(rest, ("center",))), **dict(zip(dog, ("floor",)))}
    return {**dict(zip(rest, ("left", "right", "back", "far"))), **dict(zip(dog, ("floor",)))}


def direct(s, seed=1):
    """Lines into cuts: one for every sentence or so, like a comic strip that moves."""
    rnd, shots, last_scene, last_kind = random.Random(seed), [], None, None
    outfit = {p: WARDROBE[p][seed % 4] for p in WARDROBE if seed % 4}
    flow = flows(s["lines"])
    for li, line in enumerate(s["lines"]):
        x = line
        parts, buf = [], ""
        for sent in sentences(x["line"]):  # short sentences share a cut
            buf = (buf + " " + sent).strip()
            if len(buf.split()) >= 6:
                parts.append(buf)
                buf = ""
        if buf:
            parts = parts + [buf] if not parts or len(buf.split()) >= 3 else parts[:-1] + [parts[-1] + " " + buf]
        then = x.get("then")
        if then:
            a = x["line"].index(bleep(then[0]))
            parts = [x["line"][:a].strip(), x["line"][a:]]
        for k, text in enumerate(parts):
            turned = bool(then and k)
            cut = line.get("cuts", {}).get(str(k))
            x = {**line, **cut} if cut else line
            c = s["scenes"][x["scene"]]
            at = {**seats(c["place"], c["people"]), **(c.get("at") or {})}
            if x["scene"] != last_scene:
                floor = set()
            who, aside = x["who"], x["aside"]
            seen = who in at
            star = x["show"] or (who if seen and not (aside and len(at) > 1) else next((p for p in at if p not in (who, "biscuit")), next(iter(at))))
            cast = []
            for p in at:
                act, mood = "still", (c.get("mood") or {}).get(p) or SELF.get(p, "neutral")
                look = star if p != star else next((q for q in at if q != p and q != "biscuit"), "camera")
                if p in x["react"]:
                    act, mood = x["react"][p][:2]
                if p == star:
                    act, mood = x["act"] or ("explain" if p == who and k % 2 else "idle"), x["mood"] or mood
                if p in floor and p not in x["react"] and (p != star or not x["act"]):
                    act = "down"  # who lies on the floor stays there until they do something else
                if turned and p == star:
                    act, mood = then[1] or act, then[2] or mood
                elif k and act in ONCE:
                    act = "idle"
                if p == who and not aside and p != star:
                    act = "idle"
                if p == who and (aside or x.get("look") == "camera"):
                    look = "camera"
                if p == star and x.get("look"):
                    look = x["look"]
                if act in ROOM and (c["place"] == "car" or at[p].startswith("seat") or at[p] in ("behind", "till")):
                    act = {"dance": "cheer", "spin": "cheer", "backflip": "cheer", "fall": "cower", "down": "cower", "faint": "facepalm", "shoot": "cheer"}.get(act, "idle")
                (floor.add if act == "down" or turned and p == star and act in ("fall", "faint") else floor.discard)(p)
                m = {"who": p, "at": at[p], "act": act, "mood": mood, "look": look, **({"wears": outfit[p]} if p in outfit else {}), **((c.get("wear") or {}).get(p) or {})}
                if p != star and len(x["react"].get(p) or ()) == 3:  # what somebody else in the picture is holding
                    m["prop"] = x["react"][p][2]
                if p == x.get("tears"):
                    m["tears"] = True
                if p == star and x["prop"] and not (turned and act not in ("hold", "lift")):
                    m["prop"] = x["prop"]
                elif (c.get("holds") or {}).get(p):
                    m["prop"] = c["holds"][p]
                    m["act"] = "hold" if m["act"] in ("still", "idle", "explain") or m["prop"] == "baby" else m["act"]
                if p == who and (not aside or p == star):
                    m["speaks"] = True
                cast.append(m)
            kind = x.get("cam") if k == 0 or cut or turned or x["act"] in ROOM and x["act"] not in ONCE else None
            if turned and len(then) == 4:
                kind = then[3]
            if x.get("cam") in ("horse", "party", "board") and not (turned and len(then) == 4):  # the whole line looks at it
                kind = x["cam"]
            if not kind:
                if x["scene"] != last_scene:
                    kind = "wide"
                elif li == len(s["lines"]) - 1 and k == len(parts) - 1:
                    kind = "close"
                elif len(at) > 1 and last_kind in ("close", "low", "full"):
                    kind = rnd.choice(("two", "two", "close", "wide"))
                else:
                    kind = "close"
            if star in floor and kind in ("close", "two", "low"):
                kind = "full"
            cam = {"kind": kind, "on": star, "side": 1 if (sum(not q["id"].endswith("b") for q in shots) - turned) % 2 else -1, "move": x.get("move") or ("crash" if x["mood"] in ("shocked", "evil") and kind == "close" else "push")}
            if kind == "two" and star != who and who in at:
                cam["with"] = who
            play = x["play"] if k == 0 else None
            if play:
                cam["kind"] = kind = "wide"
            if x["mood"] == "angry" and who == star:
                cam["shake"] = True
            n = sum(not q["id"].endswith("b") for q in shots)  # the second picture of a line shares its number, so the cuts after it stay the same
            shots.append({"id": f"S{n:02d}b" if turned else f"S{n + 1:02d}", "template": "sitcom", "place": c["place"], "night": bool(c.get("night")), "season": s["season"], "params": {k2: c[k2] for k2 in ("broken", "board", "card", "sign", "fans", "cop", "finish", "snow", "roadside", "bare", "search", "fire", "gum", "light") if c.get(k2)}, "item": c.get("item"),
                          "cast": cast, "camera": cam, "who": who, "aside": aside, "mood": x["mood"], "play": play, "how": x.get("how"), "voice": x.get("voice"), "flow": k == 0 and li in flow, "cut": bool(k == 0 and line.get("cut")), "narration": text, "subtitle": text, "line": li, "hit": x["hit"] if k == (len(parts) - 1 if x.get("late") or then else 0) else None, "pause": float(x.get("pause") or 0) if k == len(parts) - 1 else 0,
                          "hearts": x.get("hearts") if k == len(parts) - 1 else {w: [v[0], v[0]] for w, v in (x.get("hearts") or {}).items()}, "emphasis": "", "fact_ids": [], "transition": "cut", "sfx": None, "seed": seed + n, "host": {"on": False, "meow": False}})
            last_scene, last_kind = x["scene"], kind
    return {"shots": shots}


# ---------------------------------------------------------------- voices
def _line(text, who, mood=None, loud=False):
    from . import voice
    v, speed, up, *_ = CAST[who]
    k = 2 ** (up / 12)
    fast = {"angry": 1.06, "shocked": 1.08, "sad": .92, "deadpan": .96, "evil": .95}.get(mood, 1)
    a = voice._raw(voice.phonemes(said(text, loud)), {"voice": v, "voice_speed": min(1.5, speed * fast / k)})  # slower first, because raising the pitch speeds it up again
    if up:
        n = int(len(a) / k)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    return voice._trim(a)


def _acted(shots, waves):
    """The voice actors' lines at the studio's rate."""
    import soundfile as sf
    from . import actor
    out = []
    for i, (s, f) in enumerate(zip(shots, waves)):
        if f is None:  # said in one breath with the cut before
            out.append(None)
            continue
        end = next((k for k in range(i + 1, len(waves)) if waves[k] is not None), len(waves))
        whole = shots[i:end]
        a, sr = sf.read(f, dtype="float32")
        a = actor.tighten(a if a.ndim == 1 else a.mean(1), sr, sum(len(x["narration"].split()) for x in whole), s.get("mood"))
        n = int(len(a) * SR / sr)
        out.append(np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32))
    return out


def gap(a, b):
    """Seconds between two people. Who is upset answers at once, and who cuts in ("cut" in the story) starts before the other one has finished."""
    if a["line"] == b["line"]:
        return .12
    if b.get("cut") and a["who"] != b["who"]:
        return -.14
    return .09 if a["who"] != b["who"] and b["mood"] in ("angry", "shocked") else .20


def perform(shots, out, lead=.05, tail=.55, waves=None, loud=False):
    """Everybody's lines in order, close together like people who interrupt each other. Returns seconds, words with times, and how much was understood."""
    import soundfile as sf
    from . import voice
    parts, t = [], lead
    takes = _acted(shots, waves) if waves else None
    for i, s in enumerate(shots):
        if takes and takes[i] is None:
            continue  # its place is found below, once we know when each word is said
        mood = next((m["mood"] for m in s["cast"] if m["who"] == s["who"]), None)
        a = takes[i] if takes else _line(s["narration"], s["who"], mood, loud)
        a = a * (.12 / max(1e-4, float(np.sqrt(np.mean(a[np.abs(a) > .01] ** 2)))))
        s["start"] = 0.0 if i == 0 else round(t - .05, 3)
        last = i
        while takes and last + 1 < len(shots) and takes[last + 1] is None:
            last += 1
        n, at = sum(len(x["narration"].split()) for x in shots[i:last + 1]), t
        for x in shots[i:last + 1]:  # a guess, until the words are heard
            x["duration"] = len(a) / SR * len(x["narration"].split()) / n
            x["voice_start"], at = round(at, 3), at + x["duration"]
        if last > i:
            s["pause"] = shots[last]["pause"]
        if s.get("play"):  # the ball lands before the picture changes
            s["pause"] = max(s["pause"], PLAYS[s["play"]["kind"]] - len(a) / SR)
        g = tail + s["pause"] if last == len(shots) - 1 else s["pause"] + gap(s, shots[last + 1])
        parts.append((t, a))
        t += len(a) / SR + g
    x = np.zeros(int(t * SR), np.float32)
    for at, a in parts:
        i = int(at * SR)
        x[i:i + len(a)] += a[:max(0, len(x) - i)]
    heard = [{**s, "narration": said(s["narration"], loud)} for s in shots]
    before = [dict(s) for s in heard]
    words, matched = voice.align(heard, voice.listen(x))
    if matched < .97:  # the listener has bad moments: with a breath of noise it often hears what it missed, and the captions need every word's time
        noise = np.random.default_rng(1).standard_normal(len(x)).astype(np.float32) * .0008
        again = voice.align(before, voice.listen(x + noise))
        if again[1] > matched:
            words, matched = again
    n = 0
    for i, s in enumerate(shots):
        if takes and takes[i] is None:
            s["voice_start"] = round(max(words[n]["s"], shots[i - 1]["voice_start"] + .3), 3)
            s["start"] = round(s["voice_start"] - .05, 3)
        n += len(s["narration"].split())
    for a, b in zip(shots, shots[1:]):
        a["duration"] = round(b["start"] - a["start"], 3)
    shots[-1]["duration"] = round(t - shots[-1]["start"], 3)
    real = [w for s in shots for w in s["narration"].split()]
    x = np.clip(x, -1, 1)
    for w, r in zip(words, real):
        w["w"] = r
        if "*" in r and not loud:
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


DOES = {"write": "writes", "erase": "erases an answer", "panic": "freezes, then erases an answer", "rub": "slowly erases an answer", "yell": "leans over and yells", "sip": "drinks through a straw", "explain": "talks with both hands", "point": "points", "shrug": "shrugs", "facepalm": "puts a hand over the face", "headgrab": "grabs their head", "crossed": "stands with crossed arms", "hips": "stands with hands on hips", "cheer": "cheers", "laugh": "laughs", "wave": "waves", "walk": "walks", "run": "runs", "hold": "holds {}", "phone": "looks at a phone", "lean": "leans in close", "stomp": "stomps", "cower": "ducks away",
        "think": "thinks", "zip": "zips their mouth shut", "knees": "drops to the knees", "stare": "stares without blinking", "blink": "blinks slowly", "dance": "dances", "spin": "spins", "backflip": "does a backflip", "fall": "falls over", "down": "lies on the floor", "faint": "faints", "flex": "flexes", "sneak": "sneaks", "enter": "walks in", "leave": "walks out", "score": "holds up a score card", "dribble": "dribbles the ball", "shoot": "shoots the ball",
        "lift": "lifts {} over their head", "five": "gives a high five", "bonk": "gets a ball in the face"}
FEELS = {"happy": "happy", "angry": "angry", "smug": "smug", "sad": "sad", "shocked": "shocked", "deadpan": "with a blank face", "nervous": "nervous", "evil": "with an evil grin", "disgust": "disgusted", "proud": "proud", "dazed": "dazed"}
CAMERA = {"close": "Close on {}", "low": "Looking up at {}", "full": "{} from head to toe", "two": "{} and {}", "wide": "Everybody", "board": "The card in {}'s hands", "lift": "{} and what is held up", "aboard": "{} through the window"}
SAYS = {"recap": "a big card", "burntpan": "a burnt pan", "upsidedown": "a paper upside down", "eggs": "eggs", "money": "money", "keys": "keys", "clippers": "hair clippers", "flowers": "flowers", "locker": "the locker door"}
GAMES = {"drive": "{} dribbles past {}", "three": "{} shoots over {}", "far": "{} shoots from far away", "miss": "{} shoots and misses", "cross": "{} fakes out {}", "dunk": "{} dunks on {}", "race": "{} races {}", "lead": "{} runs ahead of {}", "drop": "{} drops while running from {}", "back": "{} runs back past {}", "steal": "{} walks the race against {}"}


def describe(s):
    """What is on the screen in one cut, in plain words, for the storyboard."""
    cam, n = s["camera"], lambda w: CAST[w][3] if w in CAST else w
    on = cam.get("on") or s["cast"][0]["who"]
    if g := s.get("play"):
        return GAMES.get(g["kind"], "{} plays {}").format(n(g["by"]), n(g["on"])) + f", in {PLACES[s['place']]}."
    folks = [m for m in s["cast"] if m["who"] == on or cam["kind"] in ("wide", "two")]
    others = [m["who"] for m in s["cast"] if m["who"] != on]
    out = CAMERA.get(cam["kind"], "A look at something else than the people").format(n(on), n(cam.get("with") or (others or [on])[0]))
    out += f" in {PLACES[s['place']].split(' with ')[0].split(', ')[0]}" + (" at night" if s.get("night") else "") + ". "
    if cam["kind"] not in CAMERA:
        return out.strip()
    for m in sorted(folks, key=lambda m: m["who"] != on)[:3]:
        prop = m.get("prop")
        thing = SAYS.get(prop) or (f"a card that says {prop[5:]}" if str(prop).startswith("score") else f"a {prop}" if prop else "something")
        does, feels = DOES.get(m["act"], "").format(thing), FEELS.get(m["mood"], "")
        if prop and thing not in does and m["act"] not in ("score", "phone"):
            does += (" with " if does else "holds ") + thing
        if m.get("tears"):
            does += (" and " if does else "") + "cries"
        if does or feels:
            out += n(m["who"]) + " " + (does or ("stands there" if feels.startswith("with") else "is")) + ((" " if feels.startswith("with") or not does else ", ") + feels if feels else "") + ". "
    return out.strip()


SHAPES = (("ee", "E"), ("oo", "O"), ("ou", "O"), ("ow", "A"), ("aw", "O"), ("ai", "E"), ("ay", "E"), ("ea", "E"), ("th", "."), ("wh", "O"), ("qu", "O"), ("a", "A"), ("e", "E"), ("i", "E"), ("y", "E"), ("o", "O"), ("u", "O"), ("w", "O"), ("m", "M"), ("b", "M"), ("p", "M"), ("f", "."), ("v", "."))


def lips(words, frames, fps=30, loud=False):
    """The shape of the mouth in every frame, from the letters of the word that is heard then."""
    out = ["."] * frames
    for w in words:
        t, got = re.sub(r"[^a-z]", "", said(w["w"], loud).lower()), []
        if len(t) > 2 and t[-1] == "e":  # not heard
            t = t[:-1]
        while t:
            a, c = next(((a, c) for a, c in SHAPES if t.startswith(a)), (t[0], None))
            t = t[len(a):]
            if c and (not got or got[-1] != c):
                got.append(c)
        got = got or ["."]
        a, b = round(w["s"] * fps), max(round(w["s"] * fps) + 1, round(w["e"] * fps))
        for f in range(a, min(b, frames)):
            out[f] = got[min(len(got) - 1, (f - a) * len(got) // (b - a))]
    return "".join(out)


def spec(st, jid, s, **kw):
    """What the renderer needs for one cut."""
    from .pipeline import parts
    c, nar = st.cfg, st.out(jid, "narration")
    fps = c["fps"]
    a = round(s["start"] * fps)
    n = round((s["start"] + s["duration"]) * fps) - a + 2 * c["frame_step"]
    talk = nar["talk"][a:a + n] or [0]
    cast = [{**{k: v for k, v in m.items() if k != "speaks"}, **({"talk": talk, **({"lips": nar["lips"][a:a + n]} if nar.get("lips") else {})} if m.get("speaks") else {})} for m in s["cast"]]
    w = c["render_width"]
    step = 1 if s.get("play") or any(m["act"] in ("backflip", "spin", "fall", "dribble", "shoot", "dance", "wave", "erase", "panic", "yell") for m in cast) else c["frame_step"]  # too fast to fill in the frames between
    samples = ((st.out(jid, "previews") or {}).get("samples") or {}).get(s["id"], c["samples"])
    samples = min(samples, 3)  # smooth clay needs no more: half the time of six, and nobody can tell them apart (compared side by side)
    plan = parts(n, [[0, "main"]], step, w, samples, s["start"] < .5, c["crisp"])
    if step > 1 and len(plan) == 1 and n > 40 and (s["camera"].get("move") == "crash" or any(m["act"] in ("explain", "headgrab", "facepalm") for m in cast)):  # arms fly up in the first half second: every frame is real, or they smear
        plan = [[0, 16, 1, *plan[0][3:]], [16, *plan[0][1:]]]
    elif step > 1 and len(plan) == 1 and n <= 40 and any(m["act"] in ("headgrab", "facepalm") for m in cast):
        plan = [[0, n, 1, *plan[0][3:]]]
    return {"template": "sitcom", "place": s["place"], "night": s["night"], "season": s["season"], "params": s["params"], "item": s.get("item"), "cast": cast, "camera": s["camera"], "hearts": s.get("hearts"), "play": s.get("play"), **({"class": s["class"]} if s.get("class") else {}), "seed": s["seed"], "frames": n, "fps": fps, "step": step,
            "width": w, "height": w * 16 // 9, "samples": samples, "engine": c["engine"], "cuts": [[0, "main"]], "parts": plan, **kw}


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
    elif kind == "bounce":
        x = _sweep(210, 70, .13, .6) * _env(int(.13 * SR), .001, .045)
    elif kind == "swish":
        x = _noise(.30, rng, 2500, 11000) * _env(int(.30 * SR), .03, .09) * 2
    elif kind == "clang":
        n = int(.5 * SR)
        t = np.arange(n) / SR
        x = sum(g * np.sin(2 * np.pi * f * t) for f, g in ((318, .6), (742, .4), (1190, .25), (2210, .1))) * _env(n, .001, .11)
    elif kind == "squeak":  # rubber shoes on a shiny floor
        x = np.concatenate([_sweep(1500, 2600, .09) * np.hanning(int(.09 * SR)), np.zeros(int(.04 * SR)), _sweep(2300, 1700, .07) * np.hanning(int(.07 * SR))])
    elif kind == "crowd":  # a small gym goes "ohh"
        n = int(1.5 * SR)
        t = np.arange(n) / SR
        x = _noise(1.5, rng, 350, 2600) * 1.3 + sum(np.sin(2 * np.pi * (f * (1 + .10 * np.sin(np.pi * t / 1.5)) * t) + rng.uniform(0, 6)) for f in rng.uniform(170, 420, 14)) * .06
        x = x * np.minimum(1, t / .12) * np.minimum(1, (1.5 - t) / .9)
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


ROOMS = {  # how a place answers a voice (seconds, how much) and what can be heard in it when nobody speaks: (kind, how much)
    "gym": (.85, .17, "hall"), "hallway": (.65, .15, "hall"), "classroom": (.35, .08, "quiet"), "kitchen": (.25, .07, "fridge"), "living_room": (.20, .045, "quiet"), "bedroom": (.16, .035, "quiet"),
    "burger": (.32, .07, "grill"), "store": (.45, .08, "fridge"), "car": (.07, .05, "engine"), "street": (.10, .02, "birds")}


def air(kind, n, rng):
    """The sound of a place, very quiet: without it the gaps between two lines are dead."""
    from .sound import _noise
    sec, t = n / SR, np.arange(n) / SR
    if kind == "engine":
        x = _noise(sec, rng, 40, 160) * 2 + .3 * np.sin(2 * np.pi * 62 * t + 2 * np.sin(2 * np.pi * .4 * t))
    elif kind == "fridge":
        x = _noise(sec, rng, 120, 900) * .5 + .25 * np.sin(2 * np.pi * 120 * t)
    elif kind == "grill":
        x = _noise(sec, rng, 2500, 9000) * (.6 + .4 * np.abs(np.sin(2 * np.pi * .31 * t))) + _noise(sec, rng, 200, 900) * .5
    elif kind == "birds":
        x = _noise(sec, rng, 200, 1800) * .35
        for at in np.arange(rng.uniform(.2, 1), sec, 1.7):
            for k in range(int(rng.integers(2, 5))):
                m, i = int(.07 * SR), int((at + .11 * k) * SR)
                y = _sweep(rng.uniform(3200, 4200), rng.uniform(4200, 5400), .07) * np.hanning(m)
                x[i:i + m] += .5 * y[:max(0, n - i)]
    else:
        x = _noise(sec, rng, 90, 700 if kind == "hall" else 400) * .6
    f = min(n // 2, int(.08 * SR))
    if f:
        x[:f] *= np.linspace(0, 1, f)
        x[n - f:] *= np.linspace(1, 0, f)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def stage(voice, shots, seed):
    """The voices as they sound in the place they are said in. A storyteller who is not in the picture stays close and dry. Returns (voices, the air)."""
    from .sound import _conv
    rng, n = np.random.default_rng(seed + 7), len(voice)
    wet, base = np.zeros(n), np.zeros(n)
    level = float(np.sqrt(np.mean(voice[np.abs(voice) > .02] ** 2))) if (np.abs(voice) > .02).any() else .1
    i = 0
    while i < len(shots):  # one place at a time, so the air does not start again with every cut
        j = i
        while j + 1 < len(shots) and (shots[j + 1]["place"], shots[j + 1]["night"]) == (shots[i]["place"], shots[i]["night"]):
            j += 1
        a, b = int(shots[i]["start"] * SR), min(n, int((shots[j]["start"] + shots[j]["duration"]) * SR)) if j + 1 < len(shots) else n
        sec, how, kind = ROOMS.get(shots[i]["place"], (.2, .04, "quiet"))
        if b - a > SR // 10:
            base[a:b] += air("quiet" if shots[i].get("night") and kind == "birds" else kind, b - a, rng) * level * 10 ** (-34 / 20)
            dry = np.zeros(b - a)
            for s in shots[i:j + 1]:
                if not s.get("aside"):
                    p, q = max(0, int(s["start"] * SR) - a), min(b - a, int((s["start"] + s["duration"]) * SR) - a)
                    dry[p:q] = voice[a + p:a + q]
            m = int(sec * SR)
            k = rng.standard_normal(m) * np.exp(-np.arange(m) / (m / 5)) * (np.arange(m) > .004 * SR)
            k = np.convolve(k, np.ones(9) / 9, "same")  # walls swallow the high part first
            r = np.zeros(m * 2 + 1)
            r[m + 1:] = k / np.sqrt(np.sum(k ** 2))
            y = _conv(np.pad(dry, (0, len(r))), r)
            e = min(n, a + len(y))
            wet[a:e] += how * y[:e - a]
        i = j + 1
    return voice + wet, base


STEPS = {"race": 9, "lead": 9, "drop": .75, "back": 1.2, "steal": 0}  # until when somebody runs in these


def mix(voice, shots, seed, season=""):
    from .sound import _add, _conv
    rng, n = np.random.default_rng(seed), len(voice)
    bed, fx = beat((n + 1) / SR, seed, season)[:, :n] * .22, np.zeros((2, n))
    for a, b in zip([None] + shots, shots):
        if a and (a["place"], a["night"]) != (b["place"], b["night"]):
            _add(fx, hit("whoosh", rng), b["start"] - .16, 0, .07)
        kind = b["play"]["kind"] if b.get("play") else None
        if kind in STEPS:  # sneakers on the floor
            for j in range(40):
                at = (j + .5) * np.pi / (11 if kind == "lead" else 15)
                if at < min(STEPS[kind], b["duration"] - .1):
                    _add(fx, hit("bounce", rng), b["start"] + at, 0, .045)
        elif kind:  # the ball on the floor, the net, and everybody who saw it
            k = min(1, b["duration"] / 2.5)
            go = {"three": .5, "miss": .5, "far": .45, "dunk": .6, "cross": 9, "drive": 9}[kind] * k
            for j in range(12):
                at = (j + .5) * np.pi / 9.4
                if at < min(go, b["duration"] - .1):
                    _add(fx, hit("bounce", rng), b["start"] + at, 0, .10)
            end = {"three": .85 * k + .87, "miss": .85 * k + .87, "far": .75 * k + 1.2, "dunk": 1.12 * k, "cross": 1.05 * k}.get(kind)
            if end and end < b["duration"]:
                _add(fx, hit({"miss": "clang", "cross": "squeak", "dunk": "clang"}.get(kind, "swish"), rng), b["start"] + end, 0, .16)
                if kind != "miss":
                    _add(fx, hit("crowd", rng), b["start"] + end + .05, 0, .13)
        if b.get("hit"):
            k = b["hit"]
            _add(fx, hit(k, rng), max(0, b["start"] + (.76 if kind == "drop" and k == "thud" else .02 if k in ("glass", "thud", "scratch", "sting", "pop", "boing", "whoosh") else b["duration"] - max(.25, b.get("pause", 0)))), 0, .16)
    w = int(.05 * SR)
    env = _conv(np.abs(voice), np.ones(w) / w)
    talk = _conv((env > .012).astype(float), np.hanning(int(.25 * SR)) / np.hanning(int(.25 * SR)).sum())
    v, m = np.stack([voice, voice]).astype(np.float64), talk > .9
    bed = bed * (1 - .45 * np.clip(talk, 0, 1))
    hush = np.ones(n)  # the music holds its breath where the story does, so the silence is heard
    for s in shots[:-1]:
        if s.get("pause", 0) >= .35:
            b = int((s["start"] + s["duration"]) * SR)
            hush[max(0, b - int(s["pause"] * SR)):b] = .12
    bed *= _conv(hush, np.hanning(int(.12 * SR)) / np.hanning(int(.12 * SR)).sum())
    said_, room = stage(voice, shots, seed)
    v = np.stack([said_, said_]).astype(np.float64)
    level = lambda b: 20 * np.log10(np.sqrt(np.mean(v[:, m] ** 2)) / (np.sqrt(np.mean(b[:, m] ** 2)) + 1e-9))
    bed *= min(1, 10 ** ((level(bed) - 16) / 20))
    ratio = level(bed)
    return np.tanh((v + bed + fx + room) * .95) / np.tanh(1), float(ratio)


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
- Jay, 17, is ranting to his friends about something his homeboy just did. He is in it, it happens now ("and I look back, and this motherf***er is walking!"). He talks in long run-on sentences with "so", "and" and "and I'm like", the way people really talk.
- It is about something small and real that everybody knows: school, a bet for a sandwich, gym class, a group chat, being broke, somebody's mom. Never spies, magic or millionaires.
- His homeboy Moose says something dumb with total confidence, in very few words, and never admits anything.
- One joke runs through all of it: a short thing Moose says early, again in the middle when it is worse, and as the very last line, where it means something new.
- It gets worse three times. Jay ends up paying for it, out of his own pocket if possible.
- Mostly the two of them talk. Somebody else says a line only when it is funnier than Jay telling it.
- Concrete beats vague: eighty feet, a six dollar chicken sandwich. Never explain the joke, never end on a lesson.
- Jay swears all the time, like a real teenager: in about every other thing he says, written with stars: f***ing, motherf***er, sh*t, a**. Never slurs; never jokes about race, religion, bodies, disability, sex, or real people."""


TREND_DAYS = 14  # a trend is old after this


def trends(db, fresh=False):
    """What the owner saw going around, newest first. fresh: only what no story has been made of yet."""
    return [x for x in db.get("trends") or [] if time.time() - x["at"] < TREND_DAYS * 86400 and not (fresh and x["used"])]


def add_trend(db, text):
    text = " ".join(str(text or "").split())[:160]
    if len(text) < 3:
        raise ValueError("Write what the trend is, in a few words")
    db.set("trends", [{"text": text, "at": time.time(), "used": False}] + [x for x in trends(db) if flat(x["text"]) != flat(text)][:19])
    return text


def recipes(st, n, rnd):
    """What makes every story different: a shape, a situation and a lead, taking whatever has not been used for the longest time."""
    f, past = json.loads((STORIES / "formula.json").read_text()), []
    for r in st.db.q("SELECT query FROM topics WHERE query LIKE 'mix:%' ORDER BY id DESC LIMIT 400"):
        past.append(r["query"][4:].split("|"))

    def turn(kind, names):
        last = {}
        for age, p in enumerate(past):
            last.setdefault(p[kind], age)
        names = list(names)
        rnd.shuffle(names)
        return sorted(names, key=lambda x: -last.get(x, 10 ** 6))
    shapes, now, leads = turn(0, f["shapes"]), turn(1, f["now"]), turn(2, f["leads"])
    hot = [x["text"] for x in trends(st.db, fresh=True)][:n]
    return [{"shape": shapes[k % len(shapes)], "how": f["shapes"][shapes[k % len(shapes)]], "about": hot[k] if k < len(hot) else now[k % len(now)], "hot": k < len(hot), "lead": leads[k % len(leads)]} for k in range(n)]


def known(title, twist, titles, twists):
    """Has this story been told? By its name or by its ending."""
    return any(same(title, x) for x in titles) or any(same(twist, x) for x in twists if x)


def ideas(st, category, n=6):
    """New premises for one kind of story, each from its own recipe. Returns the ids of the new topics."""
    from .llm import INT, STR, arr, obj
    db, rnd = st.db, random.Random(time.time())
    past = db.q("SELECT title, angle FROM topics ORDER BY id DESC")
    done, ends = [t["title"] for t in past], [beats(t["angle"] or "")[1] for t in past]
    soon = when()
    season = f"Coming up: {soon[0][0]}, in {soon[0][1]} days. One of the ideas may be about that.\n" if soon else ""
    pick = rnd.sample(json.loads((STORIES / "premises.json").read_text()), 3)
    example = " / ".join(f"{x[1]}: {x[2]}" for x in pick)
    mix_ = recipes(st, n, rnd)
    todo = "\n".join(f"{i + 1}. About {m['about']}. Mostly {CAST[m['lead']][3]}'s doing. Shape: {m['how']}" for i, m in enumerate(mix_))
    pen = st.llm.writer(st.cfg["writer_model"])
    r = pen.ask(f"{FORMULA}\n\nThe cast: " + "; ".join(f"{v[3]}: {v[4]}" for v in CAST.values()) + f"\nPlaces: {', '.join(PLACES.values())}\n\nKind of story: {category}\n{season}Already used, do not repeat: {'; '.join(done[:60]) or 'nothing'}\n\n"
                   f"Write {n} ideas for {50 if st.cfg['length'] == 'short' else 80}-second stories, one for each line of this list, in this order:\n{todo}\n\nNever name a real person, brand or song. number: which line it is for. title: at most 8 words, the way a friend would text it. angle: exactly three short sentences for three things that happen, each worse than the one before, and then a sentence that begins with \"Twist:\" and turns it around. For example: {example}. Score surprise, relatable and visual from 1 to 10, honestly. relatable means: would somebody send it to a friend and say \"this is you\"?",
                   obj(ideas=arr(obj(number=INT, title=STR, angle=STR, surprise=INT, relatable=INT, visual=INT), 3, n)), "You write short comedy for TikTok. You are specific, quick and never explain a joke.", .9, seed=int(time.time()) % 9999)
    added, spun = [], set()
    for t in r["ideas"]:
        twist = beats(t["angle"])[1]
        if not twist or known(t["title"], twist, done, ends):
            continue
        m = mix_[t["number"] - 1] if 1 <= t.get("number", 0) <= n else {**mix_[-1], "hot": False}
        v = {k: max(1, min(10, t[k])) for k in ("surprise", "relatable", "visual")}
        done.append(t["title"])
        ends.append(twist)
        total = 110 if m["hot"] else round(8 * sum(v.values()) / 3)  # what is going around now cannot wait
        added.append(db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES(?,?,?,?,?,?,?,?)", t["title"][:90], category, bleep(t["angle"]), "mix:" + "|".join(m[k].replace("|", " ") for k in ("shape", "about", "lead")), json.dumps(v), total, "trend" if m["hot"] else "discovery", time.time()))
        if m["hot"]:
            spun.add(m["about"])
    hot = {m["about"] for m in mix_ if m["hot"]}
    if hot:  # a trend that gives no usable story in three tries is let go
        db.set("trends", [{**x, "tries": x.get("tries", 0) + 1, "used": x["used"] or x["text"] in spun or x.get("tries", 0) >= 2} if x["text"] in hot else x for x in db.get("trends") or []])
    return added


def turn(st, topics):
    """Which premise is next: the best one, but not the same lead or kind of story as in the last few videos."""
    past = st.db.q("SELECT t.title, t.angle, t.category FROM jobs j JOIN topics t ON t.id=j.topic_id ORDER BY j.created DESC LIMIT 4")
    lead = lambda t: next((x for x in called(f"{t['title']} {t['angle']}") if x != "jay"), "")  # noqa: E731
    who, kinds = [lead(p) for p in past], [p["category"] for p in past]
    first = [flat(p["title"]).split()[:2] for p in past]
    return max(topics, key=lambda t: 200 + t["total"] if t.get("origin") == "trend" else t["total"] - 9 * who.count(lead(t)) - 9 * kinds.count(t["category"]) - 9 * first.count(flat(t["title"]).split()[:2]) + (t["id"] * 7919 % 100) / 25, default=None)


# how a feeling is acted, so the writer only has to say what somebody feels
# now and then the whole body joins in; a face can only do so much
LEAP = {"happy": ("dance", "spin"), "proud": ("flex", "spin", "dance"), "smug": ("flex", "dance"), "shocked": ("faint", "fall"), "sad": ("faint",), "evil": ("sneak",), "nervous": ("sneak",)}
PLAY = {"neutral": ("explain", "idle", "lean"), "happy": ("wave", "explain", "cheer"), "angry": ("point", "stomp", "crossed"), "smug": ("lean", "hips", "point"), "sad": ("facepalm", "idle", "cower"), "shocked": ("headgrab", "cower"),
        "deadpan": ("crossed", "still", "facepalm"), "nervous": ("cower", "shrug", "explain"), "evil": ("lean", "hips", "laugh"), "disgust": ("crossed", "shrug"), "proud": ("hips", "cheer", "point"), "dazed": ("still", "idle", "think")}
CAPTIONS = ("i can't take him anywhere 😭", "why is it always my friends", "he was so serious about it too", "i need new people in my life", "nobody in my life is normal", "and he would do it again 💀", "i still think about this", "please tell me i'm not the only one", "send this to the friend who would do this",
            "every group has one", "i have not known peace since", "the ending still gets me", "tag the moose in your life", "this is why i stay home")
ENDS = {"shocked": "scratch", "deadpan": "crickets", "angry": "thud", "happy": "ding", "proud": "ding", "smug": "drum", "sad": "womp", "nervous": "drum", "evil": "sting", "dazed": "crickets"}


def beats(angle):
    """A premise as the moments of its story: what happens, step by step, and the twist."""
    body, _, twist = angle.partition("Twist:")
    steps = sentences(body)
    while len(steps) > 4:  # the shortest neighbours share a moment
        k = min(range(len(steps) - 1), key=lambda n: len(steps[n]) + len(steps[n + 1]))
        steps[k:k + 2] = [steps[k] + " " + steps[k + 1]]
    return steps, twist.strip()


def called(text):
    """The people a premise talks about, in the order they come up."""
    t, names = flat(text).split(), {"moose": "moose", "friend": "moose", "nia": "nia", "pip": "pip", "sister": "pip", "mom": "mom", "hart": "teacher", "teacher": "teacher", "boss": "boss", "jay": "jay", "coach": "coach", "ollie": "ollie", "tony": "tony", "nana": "nana", "grandma": "nana"}
    return list(dict.fromkeys(names[w] for w in t if w in names))


def same(a, b):
    """Is this the same line again, give or take a word?"""
    a, b = set(flat(a).split()), set(flat(b).split())
    return bool(a and b) and len(a & b) / min(len(a), len(b)) > .75 and min(len(a), len(b)) > 2 or a == b


def near(a, b):
    """The same line, and about as long."""
    return same(a, b) and .5 <= len(a.split()) / max(1, len(b.split())) <= 2


def again(line, before):
    """Is this said already? A short line may come back up to six times: that is the running joke."""
    return sum(near(line, x) for x in before) > (6 if len(line.split()) <= 8 else 0)


def style(topic):
    """How a premise wants to be told: "contest" (rounds, hearts and scorecards), "told" (only Jay's calm voice), or "" for a normal scene with everybody talking."""
    f, shape = json.loads((STORIES / "formula.json").read_text()), (topic.get("query") or "").removeprefix("mix:").split("|")[0]
    if shape in f["shapes"]:
        return next((k for k in ("contest", "told") if shape in f[k]), "")
    t = set(flat(f"{topic['title']} {topic['angle']}").split())
    return "contest" if t & {"competition", "contest", "battle", "tournament", "rounds", "championship", "versus"} else ""


def contest(lines, scenes, rivals, rnd):
    """Turns a written story into a match: hearts that fall round by round, moves instead of standing around, and a judge with a card."""
    a, b = rivals
    left, out, last, deck = {a: 10, b: 10}, [], len(scenes) - 1, rnd.sample((1, 2, 3, 4, 10), 5)  # no card comes twice
    for n in range(len(scenes)):
        part = [x for x in lines if x["scene"] == n]
        here = a in scenes[n]["people"] and b in scenes[n]["people"]
        loser = (a, b)[n % 2]
        fall = max(1, min(left[loser] - 1, rnd.randint(3, 5)))
        turn_ = max((q for q, x in enumerate(part) if x["aside"] or x["who"] in rivals), default=len(part) - 1) if n < last else -1
        for q, x in enumerate(part):
            now = dict(left)
            if here and q == turn_:
                left[loser] -= fall
            if here and not (n == last and q == len(part) - 1):
                x["hearts"] = {k: [now[k], left[k]] for k in rivals}
            if n < last and x["aside"] and x.get("show") in rivals:
                x["act"] = rnd.choice(("dance", "spin", "backflip", "flex"))
            if q == turn_ and here:
                other = b if loser == a else a
                x["react"] = {**(x.get("react") or {}), **({other: [rnd.choice(("flex", "dance", "cheer")), "proud"]} if x.get("show") != other else {}), **({loser: [rnd.choice(("fall", "headgrab")), "shocked"]} if x.get("show") != loser else {})}
            out.append(x)
        if deck and 0 < n < last and "nia" not in rivals and part and len(set(scenes[n]["people"]) | {"nia"}) <= 4:
            k = deck.pop()
            out.append({"who": "nia", "line": {1: "One.", 2: "Two.", 3: "Three.", 4: "Four.", 10: "Ten."}[k], "scene": n, "aside": False, "mood": "deadpan" if k < 10 else "proud", "act": "score", "prop": f"score{k}", "show": "nia", "cam": "close", "hit": "ding" if k == 10 else "thud", "pause": .3, "how": "one flat word"})
            scenes[n]["people"] = list(dict.fromkeys([*scenes[n]["people"], "nia"]))
    return out


def _sample(who_lines):
    return "\n".join(f"{x['who']}{' (telling)' if x.get('aside') else ''}: {x['line']}" for x in who_lines)


def write(st, topic, seed=11):
    """A story written one moment at a time. A small model loses the thread of a whole script, but can be funny for five lines."""
    from .llm import STR, arr, obj
    pen = st.llm.writer(st.cfg["writer_model"])
    if pen is not st.llm:
        st.llm.unload()
    rnd, aim = random.Random(seed), LENGTHS[st.cfg["length"]]["aim"]
    enum = lambda v: {"type": "string", "enum": list(v)}  # noqa: E731
    steps, twist = beats(topic["angle"])
    if not twist:
        twist = steps.pop() if len(steps) > 1 else "It turns out that Jay is the one who pays for it."
    parts = [("The opening. " + steps[0]) if steps else "The opening."] + steps[1:] + ["The ending: what leads up to the last line."]
    hook, twist = topic["title"].rstrip(".!?") + ("?" if topic["title"].endswith("?") else "."), bleep(twist[:1].upper() + twist[1:]).strip()
    ms = "You write short comedy for TikTok. You are specific, quick and never explain a joke."
    text = flat(topic["title"] + " " + topic["angle"])
    season = next((k for k, w in (("halloween", ("halloween", "haunted", "costume")), ("christmas", ("christmas", "santa", "elf", "gifts", "resolution", "january")), ("birthday", ("birthday",))) if any(x in text.split() for x in w)), "")
    cast = "; ".join(f"{k} = {v[3]}: {v[4]}" for k, v in CAST.items() if k != "biscuit")
    plan = pen.ask(f"Story: {topic['title']}\n" + "\n".join(f"{i + 1}. {x}" for i, x in enumerate(parts)) + f"\n\nPeople: {cast}\nPlaces: " + "; ".join(f"{k} = {v}" for k, v in PLACES.items()) +
                   f"\n\nFor each of the {len(parts)} moments, choose the place it happens in and the two or three people who are there. jay is the storyteller and does not have to be there. Use boss, teacher, officer, lady, guy or kid when a stranger is needed.",
                   obj(moments=arr(obj(place=enum(PLACES), people=arr(enum([k for k in CAST if k != "biscuit"]), 2, 3)), len(parts), len(parts))), ms, .3, seed=seed)["moments"]
    how = style(topic)
    ex = json.loads((STORIES / {"contest": "last_slice.json", "told": "you_too.json"}.get(how, "saving_it.json")).read_text())["lines"]
    extra = {"contest": "\nThis one is a competition. It has rounds with silly rules, people judge it, and both sides take it far too seriously.\n",
             "told": "\nThis one is told by Jay alone, calmly, to a friend. Nobody else speaks: he says what they said. Short plain sentences. It is funny because he stays serious.\n"}.get(how, "")
    head = (f"{FORMULA}\n{extra}\nThe people: {cast}\n\nThis is how a moment sounds. Learn the rhythm, never copy the words:\n{_sample(ex[3:9])}\n\nAnd an ending:\n{_sample(ex[-6:])}\n\n"
            f"The story you are writing: {topic['title']}\nWhat happens in all of it: {topic['angle']}\n")
    people = [k for k in called(topic["title"] + " " + topic["angle"]) if k not in ("jay", "biscuit")] or ["moose"]
    rivals = list(dict.fromkeys([*people, "jay", "moose"]))[:2]
    scenes, size = [], lambda ls: sum(len(x["line"].split()) for x in ls)
    lines = [{"who": "jay", "line": hook, "scene": 0, "aside": True, "mood": "proud", "act": "hips"}]
    for n, (part, m) in enumerate(zip(parts, plan)):
        named = rivals if how == "contest" else [k for k in people if k in called(part)] or people[:1]  # who the premise names is there; the model only fills the room
        folks, last = list(dict.fromkeys([*named, *m["people"]]))[:3], n == len(parts) - 1
        speak = ["jay"] if how == "told" else list(dict.fromkeys([*folks, "jay"]))
        form = obj(lines=arr(obj(who=enum(speak), telling={"type": "boolean"}, line=STR, feels=enum(MOODS)), 2, 7))
        w = max(24 if aim < 200 else 28, (aim - len(twist.split()) - size(lines)) // (len(parts) - n))  # a short moment is made up for by the next ones
        best = []
        for k in range(4):
            more = f"\nThis moment so far:\n{_sample(best)}\nGo on with 2 to 4 more lines, about {max(12, w - size(best))} words. Something new happens or somebody answers; nothing is said twice." if best else ""
            r = pen.ask(head + (f"\nSo far:\n{_sample(lines[-14:])}\n" if lines else "") + f"\nNow write only moment {n + 1} of {len(parts)}: {part}\nWhere: {PLACES[m['place']]}. There: {', '.join(CAST[f][3] for f in folks)}.\n"
                        f"4 to 7 lines, about {w} words together. {"Jay has just said the first line; go on from there. " if n == 0 else "The first line is jay telling (telling = true) what happens. "}{'Jay tells all of it (telling = true).' if how == 'told' else 'After that people talk to each other (telling = false), and they disagree.'} Every line says something new and concrete. "
                        + (f"The last line of the story is already written, so stop just before it and do not say it: {twist} " if last else "Stop before the next moment. Do not give the ending away. ") + "Write only the words that are said, without names in front." + more,
                        form, ms, min(1.0, .75 + .08 * k), seed=seed * 7 + 31 * n + k, max_tokens=700)
            for x in r["lines"]:
                s = re.sub(r"^\s*(?:\((?:telling)\)|[\w .]{2,14}(?: \(telling\))?:)\s*", "", " ".join(x["line"].split())).strip("\"“” ")
                if len(s.split()) and not again(s, [y["line"] for y in lines + best]) and not (best and same(s, best[-1]["line"])) and not any(same(s, y["line"]) for y in ex) and not same(s, twist):
                    best.append({"who": x["who"], "line": bleep(s)[:260], "scene": n, "aside": how == "told" or bool(x["telling"]) and x["who"] == "jay", "mood": x["feels"]})
            if len(best) >= 3 and size(best) >= .85 * w:
                break
        while len(best) > 3 and size(best) > 1.5 * w:
            best.pop()
        if best and n and best[0]["who"] == "jay":
            best[0]["aside"] = True
        subject = next((f for f in folks if f != "jay" and CAST[f][3].split()[-1].lower() in flat(part)), next((f for f in folks if f != "jay"), folks[0]))
        if n == 0:
            lines[0]["show"] = subject if subject in folks else None
        if last:
            best.append({"who": "jay", "line": twist, "scene": n, "aside": True, "mood": "smug"})
        for q, x in enumerate(best):
            star = subject if x["aside"] else x["who"]
            if how == "told":  # one voice, so the picture goes to whoever he talks about
                star = next((f for f in called(x["line"]) if f in folks), "jay" if "jay" in folks and q % 2 else subject)
            x["show"], x["act"] = (star if star in folks else None), rnd.choice(LEAP[x["mood"]] if x["mood"] in LEAP and rnd.random() < .28 else PLAY[x["mood"]])
            if q == len(best) - 1:
                x.update(hit="womp" if last else ENDS.get(x["mood"]), late=True, pause=.9 if last else .4)
        lines += best
        scenes.append({"place": m["place"], "people": folks, "night": False})
        st.progress(topic["job"], "script", n + 1, len(parts)) if topic.get("job") else None
    if how == "contest":
        lines = contest(lines, scenes, rivals, rnd)
    joined = []  # moments that follow each other in one place are one scene
    for n, c in enumerate(scenes):
        old = joined[-1] if joined and joined[-1]["place"] == c["place"] and len(set(joined[-1]["people"]) | set(c["people"])) <= (4 if how == "contest" else 3) else None
        if old:
            old["people"] = list(dict.fromkeys(old["people"] + c["people"]))
        else:
            joined.append(c)
        for x in lines:
            if x["scene"] == n and "done" not in x:
                x["scene"], x["done"] = len(joined) - 1, True
    for x in lines:
        x.pop("done", None)
    cap = rnd.choice(CAPTIONS)
    pen.unload()
    s = finish({"title": topic["title"], "style": how, **({"short": True} if aim < 200 else {}), "caption": cap[:120], "hashtags": ["comedy", "storytime", "animation", *re.sub(r"\band\b", "", topic.get("category") or "").lower().split()[:1]], "season": season, "scenes": joined, "lines": lines})
    if bad := check(s) + dull(s) + slow(s):
        raise RuntimeError("The story did not come out right: " + " ".join(bad))
    return s


def slow(s):
    """Is the first line quick enough? People decide in the first seconds, see docs/STRATEGY.md."""
    first, bad = sentences(s["lines"][0]["line"])[0], []
    n = len(first.split())
    if n > OPENING:
        bad.append(f"The first sentence has {n} words. Say the whole joke in {OPENING} or fewer.")
    if re.match(r"so\b", first, re.I):
        bad.append("It opens with \"So\", which is setup. Start with the joke itself.")
    return bad


def dull(s):
    """What a machine gets wrong and a person does not: loops, no storyteller, one room, one voice."""
    ls, bad = [x["line"] for x in s["lines"]], []
    if any(again(a, ls[:i]) for i, a in enumerate(ls)) or any(near(a, b) for a, b in zip(ls, ls[1:])):
        bad.append("It says the same thing twice.")
    if s.get("style") == "told":
        return bad
    if not .08 <= sum(x["aside"] for x in s["lines"]) / len(ls) <= .7:
        bad.append("Jay has to tell it, and the others have to talk.")
    if len({x["who"] for x in s["lines"]}) < 2:
        bad.append("Only one person speaks.")
    return bad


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
    return {**finish({"title": p["title"], "short": st.cfg["length"] == "short", "caption": p["angle"] or p["title"], "hashtags": ["comedy", "storytime", "animation"], "scenes": [{"place": "living_room", "people": list(dict.fromkeys(folks))[:4]}], "lines": lines}), "by_owner": True}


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
    for i, (cat, title, angle, when_) in enumerate(json.loads((STORIES / "premises.json").read_text())):  # the first in the list is used first
        fits = not when_ or in_season(*when_.split(), today)
        if title not in have and fits and cat.lower() in cats:
            db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES(?,?,?,?,?,?,?,?)", title, cats[cat.lower()], angle, "", json.dumps({"surprise": 9, "visual": 9}), 100 if when_ else 90 - i / 100, "premise", time.time())
        elif title in have and when_:
            db.run("UPDATE topics SET status=? WHERE title=? AND origin='premise' AND status=?", *(("candidate", title, "resting") if fits else ("resting", title, "candidate")))


def starters(st, today=None):
    """The hand-written stories that come with the studio, each offered once to every comedy channel."""
    seen, new = st.db.get("comedy_seen") or [], []
    order = (STORIES / "order.txt").read_text().split("--")[0].split()  # below the line: older stories, kept but no longer offered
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
    for n, o in (("research", {"claims": 0, "by_hand": True, "starter": True}), ("script", s), ("storyboard", direct(s, sum(map(ord, jid))))):
        db.run("UPDATE stages SET status='done', finished=?, output=? WHERE job_id=? AND name=?", time.time(), json.dumps(o), jid, n)
    st.set(jid, "script review")
    db.log(f"Story ready: {s['title']}; waiting for the script to be approved", jid, "script")
    return jid
