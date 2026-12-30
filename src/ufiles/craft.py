"""Notes on a script, for the owner and for the writer: what the first line does, whether something comes back, how it ends, and whether it is too
much like the ones before. Everything here is counted in the text, and every note says what was counted. There is no overall score, because
nobody can measure "funny" before people have watched it; the numbers that decide are in results.py.

A comedy is judged as a comedy (story) and a true story as one that needs sources (facts); neither is held to the other's rules.
"""
import json
import re

from . import comedy

PACE = {"comedy": 3.3, "facts": 2.5}  # words a second, middle value of the finished videos
STYLES = {"claim": "what he claims", "did": "what he did", "cost": "what it costs Jay", "asks": "a question", "warns": "a warning", "talk": "straight into the talk", "fact": "a fact"}
SMALL = set("a about after again all am an and any are as at be been before but by can come could did do does for from get go going gonna got had has have he her here him his how i if in into is it its just know like look make man me my no not now of off "
            "oh okay on one or our out over really right said say says she so some something tell than that the their them then there they thing think this time to too up us wait want was we well went were what when where which who why will with would yeah you your bro homeboy "
            "im hes shes dont cant thats youre ive whats didnt aint gotta wanna back never even still only down thing things people goes gets took take every whole literally first next two three four five ten hundred".split())

NAMES = {n for v in comedy.CAST.values() for n in comedy.flat(v[3]).split()} | {"nana", "coach", "teacher", "mama"}


def words(text):
    return [w for w in re.sub(r"[^\w\s*]", "", str(text).lower().replace("’", "'")).split() if w]


def heavy(text):
    """The words that carry the meaning."""
    return {w for w in words(text) if len(w) > 2 and w not in SMALL and "*" not in w}


def opening(line, who="jay"):
    """Which kind of first line it is, by its words."""
    t = " " + " ".join(words(line)) + " "
    if who != "jay":
        return "talk"
    if line.strip().endswith("?"):
        return "asks"
    if re.match(r" (never|do not|dont|stop|if your) ", t):
        return "warns"
    if re.search(r" (thinks|says|said|swears|claims|told|believes|promised|wont|refuses|hes|is|does|keeps) ", t) and re.match(r" (my|this|bro|he|she) ", t):
        return "claim"
    if re.match(r" (i|im|ive|my mom|we) ", t):
        return "cost"
    return "did"


def running(lines):
    """The words that come back, and in which lines: (phrase, [line numbers])."""
    seen = {}
    for i, x in enumerate(lines):
        w = words(x)
        for n in range(1, 8):
            for k in range(len(w) - n + 1):
                g = tuple(w[k:k + n])
                if g[0] not in ("and", "a", "the", "to", "of") and set(g) & heavy(" ".join(g)) and (len("".join(g)) > 8 or n < 3 and max(map(len, g)) >= 4 and not set(g) & NAMES):
                    seen.setdefault(g, set()).add(i)
    best = max(seen.items(), key=lambda e: (min(len(e[1]), 3), len(e[0]) > 1, len(e[1]), len(e[0])), default=(None, ()))
    return (" ".join(best[0]), sorted(best[1])) if len(best[1]) >= 2 else ("", [])


def shared(a, b):
    """The part of a's four-word sequences that is also in b."""
    four = lambda t: {tuple(w[i:i + 4]) for w in [words(t)] for i in range(len(w) - 3)}  # noqa: E731
    x, y = four(a), four(b)
    return len(x & y) / len(x) if x else 0.0


def whole(s):
    return " ".join(x["line"] for x in s.get("lines") or [])


def story(s, others=()):
    """Notes on a comedy script. others: scripts before this one, the newest first."""
    ls, out = s["lines"], []
    say = lambda key, ok, text, line=None: out.append({"key": key, "ok": ok, "text": text, **({} if line is None else {"line": line})})  # noqa: E731
    texts, others = [x["line"] for x in ls], [o for o in others if o.get("lines")]
    first = comedy.sentences(texts[0])[0]
    n, kind = len(first.split()), opening(first, ls[0]["who"])
    bad = comedy.slow(s)
    say("hook", not bad, f"The first sentence has {n} words, about {n / PACE['comedy']:.1f} seconds, and opens with {STYLES[kind]}." + (" " + " ".join(bad) if bad else ""), 0)

    phrase, at = running(texts)
    last = len(ls) - 1
    if len(at) >= 3 and at[-1] >= last - 2:
        say("running", True, f"“{phrase}” comes back in {len(at)} lines and pays off at the end.", at[-1])
    elif len(at) >= 3:
        say("running", False, f"“{phrase}” comes back in {len(at)} lines, but not in the last three. Bring it back there: the end is where it pays.", at[-1])
    else:
        say("running", False, "Nothing comes back three times. In your favourite, the race video, “saving” does: one short thing that returns and means something else at the end.")

    end = comedy.sentences(texts[-1])[-1]
    old = heavy(" ".join(texts[:max(1, int(len(ls) * .7))]))
    back = heavy(texts[-1]) & old
    m = len(end.split())
    say("ending", m <= 16 and bool(back), f"The last sentence has {m} words" + (f" and calls back to “{sorted(back, key=len)[-1]}” from earlier." if back else ". Nothing in it was planted earlier, so it may feel like it just stops.")
        + (" Shorter hits harder: 16 words or fewer." if m > 16 else ""), last)

    run = longest = 0
    where = 0
    for i, x in enumerate(ls):
        run = run + len(x["line"].split()) if i and x["who"] == ls[i - 1]["who"] else len(x["line"].split())
        if run > longest:
            longest, where = run, i
    if s.get("style") != "told":
        say("talk", longest <= 60, f"The longest stretch by one person is {longest} words, about {longest / PACE['comedy']:.0f} seconds." + ("" if longest <= 60 else " Let somebody answer in the middle."), where)

    total = sum(len(t.split()) for t in texts)
    sec, short = total / PACE["comedy"], s.get("short")
    say("length", sec < 60 if short else True, f"{total} words, about {sec:.0f} seconds." + (" You asked for under a minute." if short and sec >= 60 else ""))

    near = max(((shared(whole(s), whole(o)), o) for o in others), key=lambda e: e[0], default=(0, None))
    say("new", near[0] < .04, f"{near[0]:.0%} of its phrases are also in “{near[1]['title']}”." + ("" if near[0] < .04 else " Reword those.") if near[1] else "There is no earlier story to compare it with.")

    ten = others[:9]
    if len(ten) >= 4:
        same = []
        two = lambda o: " ".join(words(o.get("title"))[:2])  # noqa: E731
        k = sum(two(o) == two(s) for o in ten)
        if k >= 4:
            same.append(f"{k} of the last {len(ten)} titles also start with “{' '.join(str(s.get('title')).split()[:2])}”")
        k = sum(opening(comedy.sentences(o["lines"][0]["line"])[0], o["lines"][0]["who"]) == kind for o in ten)
        if k >= 5:
            same.append(f"{k} of the last {len(ten)} also open with {STYLES[kind]}")
        place = s["scenes"][0]["place"]
        k = sum((o.get("scenes") or [{}])[0].get("place") == place for o in ten)
        if k >= 4:
            same.append(f"{k} of the last {len(ten)} also start in {comedy.PLACES[place].split(',')[0]}")
        say("variety", not same, "; ".join(same)[:1].upper() + "; ".join(same)[1:] + ". People who see two in a row should not think it is the same one." if same else f"It opens differently enough from the last {len(ten)}.")

    say("send", bool(s.get("send")), f"People will send this to {s['send']}" if s.get("send") else "Finish this sentence before you say yes: “People will send this to ___ because ___.” If you cannot, choose another idea.")
    return out


def facts(s, shots, claims=(), others=()):
    """Notes on a true story."""
    out = []
    say = lambda key, ok, text: out.append({"key": key, "ok": ok, "text": text})  # noqa: E731
    if not shots:
        return out
    first = re.split(r"(?<=[.!?])\s+", shots[0]["narration"].strip())[0]
    n = len(first.split())
    say("hook", n <= 14, f"The first sentence has {n} words, about {n / PACE['facts']:.1f} seconds." + ("" if n <= 10 else " Aim for 10." if n <= 14 else " Cut it to 14 or fewer; aim for 10."))
    from_ = {c["id"]: c.get("source_id") for c in claims}
    loose = sum(not (x.get("fact_ids") or x.get("recording")) for x in shots)
    places = {from_[f] for x in shots for f in x.get("fact_ids") or [] if from_.get(f) is not None}
    say("facts", not loose, (f"Every line rests on a checked fact, from {len(places)} source{'s' if len(places) != 1 else ''}." if not loose else f"{loose} of {len(shots)} lines have no checked fact behind them."))
    ends, start = heavy(shots[-1]["narration"]), heavy(" ".join(x["narration"] for x in shots[:2]))
    say("ending", bool(ends & start), "The ending comes back to the beginning, so it can be watched again without a seam." if ends & start else "The last line does not come back to the first. A line that does makes people watch it twice.")
    total = sum(len(x["narration"].split()) for x in shots)
    say("length", True, f"{total} words, about {total / PACE['facts']:.0f} seconds.")
    say("send", bool(s.get("send")), f"People will send this to {s['send']}" if s.get("send") else "Finish this sentence before you say yes: “People will send this to ___ because ___.” If you cannot, choose another idea.")
    return out


def before(st, jid):
    """The scripts made before this one, the newest first; rejected ones do not count."""
    rows = st.db.q("SELECT s.output FROM stages s JOIN jobs j ON j.id=s.job_id WHERE s.name='script' AND s.status='done' AND j.id<>? AND j.status NOT IN ('rejected','cancelled') ORDER BY j.created DESC LIMIT 60", jid)
    return [o for r in rows if (o := json.loads(r["output"] or "null"))]


_kept = {}


def notes(st, jid):
    """The notes on one script, worked out again only when a script or the answer changed."""
    n = st.db.one("SELECT count(*) n, max(finished) at FROM stages WHERE name='script'")
    own = st.db.one("SELECT output FROM stages WHERE job_id=? AND name='script'", jid)
    sig = (n["n"], n["at"], hash(own and own["output"]), (st.db.get("send") or {}).get(jid))
    key = (str(st.db.path), jid)
    if _kept.get(key, (None,))[0] != sig:
        if len(_kept) > 50:
            _kept.clear()
        _kept[key] = (sig, _notes(st, jid))
    return _kept[key][1]


def _notes(st, jid):
    s = st.out(jid, "script")
    if not s:
        return []
    s = {**s, "send": (st.db.get("send") or {}).get(jid) or s.get("send")}
    if comedy.on(st.cfg):
        return story(s, before(st, jid)) if s.get("lines") else []
    t = st.topic(jid)
    return facts(s, (st.out(jid, "storyboard") or {}).get("shots") or [], st.db.q("SELECT id, source_id FROM claims WHERE topic_id=?", t["id"]))


def send(st, jid, text):
    """The owner's answer to "who will people send this to, and why"."""
    text = " ".join(str(text or "").split())[:160]
    if not st.db.one("SELECT 1 FROM jobs WHERE id=?", jid):
        raise ValueError("There is no such video")
    st.db.change("send", lambda d: {**(d or {}), jid: text})
