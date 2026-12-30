"""One-change tests: half of the videos are made one way, half the other, and nothing else differs. The studio says who won only when luck is an
unlikely explanation, and it never changes a setting by itself: the owner presses the button.
"""
import itertools
import random
import statistics
import time

from . import comedy, results

FEW, MANY = 4, 10  # videos on each side: fewer say nothing, more are not needed
SURE = .1  # one in ten: how often luck alone may make a difference this large

# what may be tried. "set" are settings of the edit, so both sides use the same story, voices and pictures
TRIALS = {
    "cuts": {"ask": "Do livelier cuts hold people longer?", "only": "comedy", "reads": "share", "arms": {"a": {"name": "Calm cuts, as now", "set": {"cut_style": "calm"}}, "b": {"name": "Lively cuts", "set": {"cut_style": "lively"}}}},
    "words": {"ask": "One word at a time, or two?", "only": "comedy", "reads": "share", "arms": {"a": {"name": "Two words, as now", "set": {"caption_words": 2}}, "b": {"name": "One word", "set": {"caption_words": 1}}}},
    "first": {"ask": "Does a loud or a clean first line hold more people?", "only": "comedy", "reads": "share", "sorted": True, "arms": {"a": {"name": "Swears in the first line"}, "b": {"name": "Clean first line"}}},
}
READS = {"share": "of the video watched", "per1000": "shares for every 1,000 views", "views": "views"}


def offered(st):
    return {k: t for k, t in TRIALS.items() if t["only"] in ("both", "comedy" if comedy.on(st.cfg) else "facts")}


def start(st, key):
    if key not in offered(st):
        raise ValueError("There is no such test")
    if (t := st.db.get("trial")) and not t.get("ended"):
        raise ValueError("One test at a time, or nobody can say which change did it. End the other one first.")
    st.db.set("trial", {"key": key, "started": time.time(), "jobs": {}, "ended": None})


def end(st, use=None):
    """Stop the test. use: the side whose settings the owner wants from now on."""
    from . import insights
    t = st.db.get("trial")
    if not t or t.get("ended"):
        raise ValueError("No test is running")
    arms = TRIALS[t["key"]]["arms"]
    if use is not None:
        if use not in arms or "set" not in arms[use]:
            raise ValueError("There is no such side")
        insights.save_settings(st, arms[use]["set"], "It won its test")
    past = {**t, "ended": time.time(), "used": use, "read": read(st, t)}
    st.db.change("trials_done", lambda d: [*(d or []), past][-30:])
    st.db.set("trial", None)


def side(st, jid):
    """Which side this video is on, chosen once: the side with fewer videos, so both fill up evenly. None without a test that changes the edit."""
    t = st.db.get("trial")
    if not t or t.get("ended") or t["key"] not in TRIALS:
        return None
    if TRIALS[t["key"]].get("sorted"):
        return None

    def put(t):
        if t and jid not in t["jobs"]:
            n = {a: sum(x == a for x in t["jobs"].values()) for a in ("a", "b")}
            t["jobs"][jid] = "a" if n["a"] < n["b"] or n["a"] == n["b"] and random.Random(jid).random() < .5 else "b"
        return t
    return st.db.change("trial", put)["jobs"][jid]


def dressed(st, jid):
    """The studio's settings, with the change under test for this video."""
    a = side(st, jid)
    return {**st.cfg, **TRIALS[st.db.get("trial")["key"]]["arms"][a]["set"]} if a else st.cfg


def swears(line):
    return "*" in line


def luck(a, b):
    """How often the same numbers, dealt at random to the two sides, differ at least this much."""
    both, n, real = a + b, len(a), abs(statistics.mean(a) - statistics.mean(b))
    ways = list(itertools.combinations(range(len(both)), n)) if len(both) <= 14 else [tuple(random.Random(i).sample(range(len(both)), n)) for i in range(3000)]
    total, hit = sum(both), 0
    for w in ways:
        s = sum(both[i] for i in w)
        hit += abs(s / n - (total - s) / len(b)) >= real - 1e-9
    return hit / len(ways)


def read(st, t=None):
    """How the test stands: each side's videos and middle value, and a sentence that does not promise more than the numbers do."""
    t = t or st.db.get("trial")
    if not t or t["key"] not in TRIALS:
        return None
    d, rows = TRIALS[t["key"]], [r for r in results.table(st) if r["at72"]]
    where = "tiktok" if comedy.on(st.cfg) else "youtube"
    vals = {"a": [], "b": []}
    for r in rows:
        if r["platform"] != where or r["at72"][d["reads"]] is None:
            continue
        a = t["jobs"].get(r["job"])
        if d.get("sorted"):  # every video already is one or the other
            ls = (st.out(r["job"], "script") or {}).get("lines") or []
            a = ("a" if swears(comedy.sentences(ls[0]["line"])[0]) else "b") if ls else None
        if a:
            vals[a].append(r["at72"][d["reads"]])
    arms = {a: {"name": d["arms"][a]["name"], "videos": len(v), "value": round(statistics.mean(v), 1) if v else None} for a, v in vals.items()}
    out = {"key": t["key"], "ask": d["ask"], "started": t["started"], "reads": READS[d["reads"]], "unit": "%" if d["reads"] == "share" else "", "arms": arms, "win": None, "can_use": "set" in d["arms"]["a"]}
    few = min(len(v) for v in vals.values())
    if few < FEW:
        out["text"] = f"Too early to say. Each side needs at least {FEW} videos with their 72-hour numbers."
        return out
    p = luck(vals["a"], vals["b"])
    best = max(arms, key=lambda a: arms[a]["value"])
    if p <= SURE:
        out["win"] = best
        out["text"] = f"{arms[best]['name']} did better. Luck alone makes a difference this large about {max(1, round(p * 100))} times in 100."
    else:
        out["text"] = "No difference you can rely on" + (". Both work the same, as far as the numbers can tell: end the test." if few >= MANY else " yet: luck alone would often do this.")
    return out


def page(st):
    t = st.db.get("trial")
    now = read(st, t) if t else None
    return {"now": now, "offered": [{"key": k, "ask": v["ask"]} for k, v in offered(st).items()] if not now else [],
            "past": [{"ask": TRIALS[x["key"]]["ask"], "ended": x["ended"], "used": x["used"] and TRIALS[x["key"]]["arms"][x["used"]]["name"], "text": (x.get("read") or {}).get("text", "")} for x in reversed(st.db.get("trials_done") or []) if x["key"] in TRIALS]}
