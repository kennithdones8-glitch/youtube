"""What people are looking up right now, from Wikipedia's public page counts: free, no account, and nothing about the owner is sent.
A page counts when it is read far more than a week before. These are only hints. The studio makes nothing of them until the owner says so."""
import json
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from . import comedy, net

HOST = {"wikimedia.org"}
TOP = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{:%Y/%m/%d}"
SKIP = re.compile(r"^(Main_Page|Special:|Wikipedia:|File:|Portal:|Help:|Template:|Category:|List_of|Deaths_in|\d{4}|-$|.*\.(php|html?)$)|^\d+(st|nd|rd|th)_|porn|xxx|sex", re.I)
PEOPLE = re.compile(r"\b(born|actor|actress|singer|rapper|musician|politician|president|footballer|player|coach|wrestler|model|journalist|businessman|businesswoman|author|director|comedian|youtuber|influencer|criminal|murder\w*|killer|victim|shooting|massacre|rape|suicide|war|attack|bombing|crash|pornograph\w*|king|queen|prince|princess|pope|\d{4}[–-](?:\d{4})?\))\b", re.I)
FUN = re.compile(r"\b(film|series|season|game|song|album|holiday|festival|food|drink|dance|meme|slang|sport|show|toy|app|console|celebration|dish)\b", re.I)
TRUE = re.compile(r"\b(species|genus|animal|bird|fish|mammal|reptile|insect|dinosaur|extinct|planet|moon|star|galaxy|comet|asteroid|spacecraft|space|telescope|ancient|archaeolog\w*|civili[sz]ation|empire|temple|pyramid|ruins|shipwreck|island|volcano|mountain|lake|river|cave|desert|ocean|sea|phenomenon|earthquake|scientific|chemical|disease|mineral|invention|machine|legend|mythology|folklore|mystery|expedition|eclipse|meteor)\b", re.I)


def risers(new, old, most=40):
    """Pages read at least twice as much as a week before, the steepest first: (name, reads, times)."""
    before, out = dict(old), []
    floor = min(before.values(), default=1)
    for name, n in new:
        if SKIP.search(name) or n < 20_000:
            continue
        t = n / before.get(name, floor)
        if t >= 2:
            out.append((name, n, round(t, 1)))
    return sorted(out, key=lambda x: -x[2] * x[1] ** .5)[:most]


def about(db, names):
    """Wikipedia's own short description of each page."""
    out = {}
    for i in range(0, len(names), 40):
        d = json.loads(net.get(db, "https://en.wikipedia.org/w/api.php?action=query&prop=description&redirects=1&format=json&titles=" + quote("|".join(names[i:i + 40])), "what people look up"))["query"]
        back = {x["to"]: x["from"] for k in ("normalized", "redirects") for x in d.get(k, [])}
        for p in d.get("pages", {}).values():
            t = p["title"]
            out[back.get(back.get(t, t), back.get(t, t)).replace(" ", "_")] = out[t.replace(" ", "_")] = p.get("description") or ""
    return out


def fits(comic, what):
    """Does this suit the channel? No real people, no tragedies, on either of them."""
    return bool(what) and not PEOPLE.search(what) and bool((FUN if comic else TRUE).search(what))


def look(st, now=None):
    """Once a day. Keeps the last list when the internet is away."""
    db = st.db
    day = datetime.fromtimestamp(now or time.time(), timezone.utc) - timedelta(days=1, hours=8)  # yesterday's counts come a few hours after midnight
    read = lambda d: [(a["article"], a["views"]) for a in json.loads(net.get(db, TOP.format(d), "what people look up", HOST))["items"][0]["articles"]]  # noqa: E731
    up = risers(read(day), read(day - timedelta(days=7)))
    what = about(db, [n for n, _, _ in up]) if up else {}
    comic = comedy.on(st.cfg)
    found = [{"name": n.replace("_", " "), "what": what.get(n, ""), "reads": r, "times": t, "link": "https://en.wikipedia.org/wiki/" + quote(n)} for n, r, t in up if fits(comic, what.get(n, ""))]
    db.set("radar", {"day": f"{day:%Y-%m-%d}", "at": time.time(), "found": found[:8]})
    return found[:8]


def due(db, now=None):
    r, t = db.get("radar") or {}, db.get("radar_tried") or 0
    now = now or time.time()
    return now - r.get("at", 0) > 20 * 3600 and now - t > 3 * 3600


def page(st):
    r = st.db.get("radar") or {}
    return {"day": r.get("day"), "found": r.get("found", []), "soon": [{"name": n, "days": d} for n, d in comedy.when()[:3]]}
