"""What the numbers say should change, each with the numbers it rests on and a button. Nothing is changed by itself, and every change of a setting can be undone.

A suggestion needs at least FEW videos on each side at the same age, and a difference that chance alone makes less than one time in ten. Posting, money, sign-ins and updates are never touched from here."""
import statistics
import time
from datetime import datetime

from . import comedy, results, trials

FEW = 4
SURE = .1
NAMES = {"length": "Length of the videos", "post_days": "Posting days", "post_time": "Posting time", "swearing": "Swearing out loud", "crisp": "Sharper opening", "edge_light": "Light along Milo's edge", "voice_actors": "Voice actors", "voice_engine": "Who records the voices",
         "cut_style": "How it is cut", "caption_words": "Words in a caption", "approve_scripts": "Ask me about every script", "approve_pictures": "Show me the pictures first"}  # the settings whose changes are remembered; no others can be undone from the page
SAY = {True: "on", False: "off", "loud": "on", "bleep": "off", "mix": "the voices you chose", "light": "the light voices", "full": "the full voices", "short": "under a minute", "rewards": "over a minute", "calm": "calm", "lively": "lively", 0: "off", .5: "on"}


# ---------------------------------------------------------------- changes that can be taken back
def note(db, old, new, why=""):
    """Remember what a setting was before it changes."""
    rows = [{"at": time.time(), "key": k, "old": old.get(k), "new": v, "why": why} for k, v in new.items() if k in NAMES and old.get(k) != v]
    if rows:
        db.change("changes", lambda have: ([*reversed(rows), *(have or [])])[:60])


def undo(st, at):
    """Put one setting back to what it was before that change."""
    from .insights import save_settings
    r = next((x for x in st.db.get("changes") or [] if abs(x["at"] - float(at)) < .001), None)
    if not r or r["key"] not in NAMES or r.get("undone"):
        raise ValueError("That change can no longer be undone")
    if st.cfg.get(r["key"]) != r["new"]:
        raise ValueError("This setting was changed again after that. Change it by hand.")
    save_settings(st, {r["key"]: r["old"]}, "You undid a change")
    st.db.change("changes", lambda have: [{**x, "undone": True} if x["at"] == r["at"] else x for x in have or []])


def say(v):
    try:
        if v in SAY:
            return SAY[v]
    except TypeError:
        pass
    return ", ".join(v) if isinstance(v, (list, tuple)) else str(v)


def changes(st):
    return [{"at": r["at"], "name": NAMES[r["key"]], "old": say(r["old"]), "new": say(r["new"]), "why": r["why"], "can": not r.get("undone") and st.cfg.get(r["key"]) == r["new"], "undone": bool(r.get("undone"))} for r in (st.db.get("changes") or [])[:20] if r["key"] in NAMES]


# ---------------------------------------------------------------- suggestions
def _split(rows, key):
    """Two groups by a yes-or-no question, when both are big enough and really differ in the part watched."""
    a, b = [r["at72"]["share"] for r in rows if key(r)], [r["at72"]["share"] for r in rows if not key(r)]
    if min(len(a), len(b)) < FEW or (p := trials.luck(a, b)) > SURE:
        return None
    return {"a": statistics.mean(a), "b": statistics.mean(b), "na": len(a), "nb": len(b), "p": p}


def suggest(st):
    """A list of {key, text, why, set}; empty when the numbers do not say anything clear yet."""
    if st.db.get("trial"):  # a second change would spoil the running test
        return []
    comic, where = comedy.on(st.cfg), "tiktok" if comedy.on(st.cfg) else "youtube"
    rows = [r for r in results.table(st) if r["platform"] == where and r["at72"] and r["at72"]["share"] is not None][:40]
    out = []
    if comic and (d := _split([r for r in rows if r["seconds"]], lambda r: r["seconds"] < 60)):
        best = "short" if d["a"] > d["b"] else "rewards"
        if st.cfg["length"] != best:
            out.append({"key": "length", "set": {"length": best}, "text": f"Make the next videos {comedy.LENGTHS[best]['name']}.",
                        "why": f"People watched {d['a']:.0f}% of the {d['na']} videos under a minute and {d['b']:.0f}% of the {d['nb']} longer ones." + (" TikTok pays only for videos over a minute, so this is about growing first." if best == "short" else "")})
    hour = lambda r: datetime.fromtimestamp(r["posted"]).hour  # noqa: E731
    if d := _split(rows, lambda r: hour(r) >= 17):
        good = [r for r in rows if (hour(r) >= 17) == (d["a"] > d["b"])]
        at = f"{round(statistics.median(hour(r) for r in good)):02d}:00"
        if (int(st.cfg["post_time"][:2]) >= 17) != (d["a"] > d["b"]):
            out.append({"key": "post_time", "set": {"post_time": at}, "text": f"Post at {at} instead of {st.cfg['post_time']}.", "why": f"Videos posted from 5 pm on were watched for {d['a']:.0f}% ({d['na']} videos), earlier ones for {d['b']:.0f}% ({d['nb']} videos)."})
    gone = st.db.get("advice_no") or {}
    return [x for x in out if time.time() - gone.get(x["key"], 0) > 30 * 86400]


def take(st, key, yes):
    """The owner's answer. No means: not again for a month."""
    from .insights import save_settings
    x = next((s for s in suggest(st) if s["key"] == key), None)
    if not x:
        raise ValueError("The numbers have changed since. Look again.")
    if yes:
        save_settings(st, x["set"], x["why"])
    else:
        st.db.change("advice_no", lambda d: {**(d or {}), key: time.time()})


def page(st):
    n = sum(1 for r in results.table(st) if r["at72"] and r["at72"]["share"] is not None)
    return {"now": suggest(st), "changes": changes(st), "measured": n, "need": 2 * FEW}
