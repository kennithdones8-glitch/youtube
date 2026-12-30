"""The road to being paid by YouTube, and the channel's own books. Every figure is read from YouTube or typed in by the owner; nothing is guessed.

The rules are in RULES, each with the page it was read on and the day.
"""
import csv
import io
import re
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

RULES = (  # what the platforms ask, where that is written, and when it was last read
    {"where": "youtube", "read": "2026-12-30", "link": "https://support.google.com/youtube/answer/12843009", "text": "From February 1, 2027, new channels need 1,000 subscribers and 20 million Shorts views in 90 days, or 8,000 watch hours on longer videos in a year. Until then it is 10 million, or 4,000 hours."},
    {"where": "youtube", "read": "2026-12-30", "link": "https://support.google.com/youtube/answer/12843009", "text": "The first tier does not change: 500 subscribers, and 3 million Shorts views in 90 days or 3,000 watch hours in a year, for memberships, Super Thanks and Shopping."},
    {"where": "youtube", "read": "2026-12-30", "link": "https://support.google.com/youtube/answer/12843009", "text": "From February 1, 2027, the Shorts pool pays only in months when a channel has 10 million Shorts views over the last 90 days."},
    {"where": "youtube", "read": "2026-12-25", "link": "https://support.google.com/youtube/answer/1311392", "text": "Channels that look mass-produced or repeat themselves are not paid. The whole channel is judged."},
    {"where": "tiktok", "read": "2026-12-26", "link": "https://www.tiktok.com/support/faq_detail?id=7581821550694013452", "text": "Creator Rewards: 10,000 followers, 100,000 video views in 30 days, 18 or older, original videos longer than a minute. A video earns from 1,000 qualified views."},
    {"where": "tiktok", "read": "2026-12-26", "link": "https://www.tiktok.com/support/faq_detail?id=7581821550694013452", "text": "Sponsored videos earn no rewards, and neither do vulgar or disturbing ones."},
)
OLD = 45  # days after which a rule should be read again
IN = {"ads": "YouTube ads and Premium", "fans": "Fan funding", "sponsor": "Sponsors", "affiliate": "Affiliate links", "products": "Products", "other": "Other income"}
KINDS = {**IN, "cost": "Costs"}
STEPS = ("talking", "agreed", "delivered", "paid")
TIERS = (
    {"id": "fans", "name": "Fan funding", "unlocks": "Memberships, Super Thanks and Shopping. Only in countries on YouTube's list, which includes the US and UK.", "subs": 500, "uploads": 3, "shorts": 3_000_000, "hours": 3000},
    {"id": "ads", "name": "Ad money", "unlocks": "A share of ads and YouTube Premium. Shorts creators keep 45% of what their views are allocated.", "subs": 1000, "uploads": 0, "shorts": 10_000_000, "hours": 4000},
)
# TikTok's Creator Rewards Program, read on 26 December 2026 at tiktok.com/support/faq_detail?id=7581821550694013452
TIKTOK = {"id": "rewards", "name": "Creator Rewards", "unlocks": "TikTok pays for original videos of at least a minute, once each has 1,000 qualified views. It cannot be read automatically, so type your two numbers in under Analytics.", "subs": 10_000, "views30": 100_000}
TIKTOK_CHECKS = {"age": "You are at least 18 and the account has your real date of birth", "personal": "It is a personal account, not a business account", "country": "Creator Rewards is available where you live", "strikes": "No Community Guidelines strikes on the account",
                 "minute": "The videos you make for rewards are longer than a minute (Settings, Length of the videos)", "label": "You decided about TikTok's AI-generated switch: it is required for realistic scenes and encouraged for videos made with AI"}
CHECKS = {"twostep": "2-Step Verification is on for the Google account", "country": "YouTube's partner program is available where you live", "strikes": "No active Community Guidelines strikes",
          "features": "Advanced features are switched on in YouTube Studio", "adsense": "An AdSense for YouTube account is linked, or you will make one when you apply", "terms": "After joining: the Shorts Monetization Module is accepted. Earlier views are never paid"}


def tiers(today=None):
    """YouTube's two thresholds as they are on that day."""
    late = (today or date.today()) >= date(2027, 2, 1)
    return tuple({**t, "shorts": 20_000_000, "hours": 8000} if late and t["id"] == "ads" else t for t in TIERS)


def rules(where, today=None):
    today = today or date.today()
    return [{**r, "old": (today - date.fromisoformat(r["read"])).days > OLD} for r in RULES if r["where"] == where]


def cents(v, none=False):
    if none and v in (None, ""):
        return None
    try:
        d = Decimal(str(v).strip().replace(",", "").lstrip("$€£"))
        if not d.is_finite() or not 0 < d < 10**9 or d != d.quantize(Decimal("0.01")):
            raise InvalidOperation
    except InvalidOperation:
        raise ValueError("Write the amount as a number, such as 25 or 12.50") from None
    return int(d * 100)


def _day(v, none=False):
    if none and not v:
        return None
    try:
        return date.fromisoformat(str(v)).isoformat()
    except ValueError:
        raise ValueError("Choose a date") from None


def _note(v, n=200):
    return " ".join(str(v or "").split())[:n]


# ---------------------------------------------------------------- the books
def add(db, b):
    if b.get("kind") not in KINDS:
        raise ValueError("Choose what the money was for")
    return db.run("INSERT INTO money(day,kind,cents,note,created,job_id) VALUES(?,?,?,?,?,?)", _day(b.get("day")), b["kind"], cents(b.get("amount")), _note(b.get("note")), time.time(), _job(db, b.get("job")))


def _job(db, jid):
    if not jid:
        return None
    if not db.one("SELECT 1 FROM jobs WHERE id=?", jid):
        raise ValueError("There is no such video")
    return jid


def earned(db):
    """What each video brought in and cost, from the lines of the books that name it."""
    out = {}
    for r in db.q("SELECT job_id, kind='cost' cost, sum(cents) c FROM money WHERE job_id IS NOT NULL GROUP BY 1, 2"):
        out.setdefault(r["job_id"], {"in": 0, "out": 0})["out" if r["cost"] else "in"] = r["c"]
    return out


def offer(db, b):
    """A link that pays when somebody buys through it. Always shown with the words that say so."""
    if b.get("remove"):
        return db.run("DELETE FROM offers WHERE id=?", int(b["remove"]))
    if b.get("id"):
        return db.run("UPDATE offers SET active=? WHERE id=?", int(bool(b.get("on"))), int(b["id"]))
    name, link = _note(b.get("name"), 80), str(b.get("link") or "").strip()
    if not name:
        raise ValueError("Write what the link is for")
    if not re.fullmatch(r"https://[\w.-]+\.[a-z]{2,}(/\S*)?", link) or len(link) > 400:
        raise ValueError("The link should start with https://")
    return db.run("INSERT INTO offers(name,link,created) VALUES(?,?,?)", name, link, time.time())


def told(db, jid):
    """The lines that a video's description must have because somebody pays: a partner by name, and links that earn."""
    d = db.one("SELECT brand FROM deals WHERE job_id=? AND status<>'talking'", jid)
    out = [f"Paid partnership with {d['brand']}. #ad"] if d else []
    links = db.q("SELECT name, link FROM offers WHERE active=1 ORDER BY id")
    return out + (["Links that pay this channel when you buy through them (#ad):"] + [f"- {x['name']}: {x['link']}" for x in links] if links else [])


def remove(db, i):
    if db.one("SELECT 1 FROM deals WHERE money_id=?", int(i)):
        raise ValueError("This came from a sponsor deal. Change the deal instead.")
    db.run("DELETE FROM money WHERE id=?", int(i))


def totals(db):
    now, out = date.today().isoformat()[:7], {"month": 0, "total": 0, "in": 0, "out": 0}
    for r in db.q("SELECT substr(day,1,7) m, kind='cost' cost, sum(cents) c FROM money GROUP BY 1, 2"):
        v = -r["c"] if r["cost"] else r["c"]
        out["total"] += v
        out["out" if r["cost"] else "in"] += r["c"]
        out["month"] += v if r["m"] == now else 0
    return out


def books(db, other={}):
    names = {**KINDS, **other}
    t, today = totals(db), date.today()
    months = [f"{(today.year * 12 + today.month - 1 - i) // 12}-{(today.year * 12 + today.month - 1 - i) % 12 + 1:02d}" for i in range(11, -1, -1)]
    by = {m: [0, 0] for m in months}
    for r in db.q("SELECT substr(day,1,7) m, kind='cost' cost, sum(cents) c FROM money GROUP BY 1, 2"):
        if r["m"] in by:
            by[r["m"]][r["cost"]] += r["c"]
    views = (db.get("youtube") or {}).get("views")
    ads = db.one("SELECT coalesce(sum(cents),0) c FROM money WHERE kind='ads'")["c"]  # what the views themselves earned; a sponsor pays for something else
    return {**t, "months": [[m, *by[m]] for m in months], "kinds": [[names[r["kind"]], r["c"]] for r in db.q("SELECT kind, sum(cents) c FROM money WHERE kind<>'cost' GROUP BY kind ORDER BY c DESC")],
            "per1000": round(ads * 1000 / views) if views and ads else None, "offers": db.q("SELECT * FROM offers ORDER BY id"), "entries": db.q("SELECT m.*, d.id deal FROM money m LEFT JOIN deals d ON d.money_id=m.id ORDER BY m.day DESC, m.id DESC LIMIT 200"),
            "deals": db.q("SELECT * FROM deals ORDER BY status='paid', due IS NULL, due, id DESC"), "names": names}


def as_csv(db):
    """For a spreadsheet or a tax return. Text that a spreadsheet would run as a formula is kept as text."""
    safe = lambda s: "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s  # noqa: E731
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(["Date", "Type", "Amount", "Note"])
    for r in db.q("SELECT * FROM money ORDER BY day, id"):
        w.writerow([r["day"], KINDS[r["kind"]], f"{(-1 if r['kind'] == 'cost' else 1) * Decimal(r['cents']) / 100:.2f}", safe(r["note"] or "")])
    return f.getvalue()


def deal(db, b):
    """Add or change a sponsor deal. Marking it paid writes it in the books once; taking that back removes it again."""
    brand, status = _note(b.get("brand"), 80), b.get("status") or "talking"
    if not brand:
        raise ValueError("Write who the deal is with")
    if status not in STEPS:
        raise ValueError("Unknown step")
    amount, due = cents(b.get("amount"), True), _day(b.get("due"), True)
    if status == "paid" and not amount:
        raise ValueError("Add the amount before marking the deal as paid")
    row = (brand, amount, due, status, _note(b.get("note")), _job(db, b.get("job")))
    with db.tx() as c:
        if b.get("id"):
            i = int(b["id"])
            old = c.execute("SELECT * FROM deals WHERE id=?", (i,)).fetchone()
            if not old:
                raise ValueError("That deal no longer exists")
            if "job" not in b:
                row = (*row[:5], old["job_id"])
            c.execute("UPDATE deals SET brand=?, cents=?, due=?, status=?, note=?, job_id=? WHERE id=?", (*row, i))
            entry = old["money_id"]
        else:
            i, entry = c.execute("INSERT INTO deals(brand,cents,due,status,note,job_id,created) VALUES(?,?,?,?,?,?,?)", (*row, time.time())).lastrowid, None
        if status == "paid" and entry:
            c.execute("UPDATE money SET cents=?, note=?, job_id=? WHERE id=?", (amount, brand, row[5], entry))
        elif status == "paid":
            m = c.execute("INSERT INTO money(day,kind,cents,note,created,job_id) VALUES(?,'sponsor',?,?,?,?)", (date.today().isoformat(), amount, brand, time.time(), row[5])).lastrowid
            c.execute("UPDATE deals SET money_id=? WHERE id=?", (m, i))
        elif entry:
            c.execute("DELETE FROM money WHERE id=?", (entry,))
            c.execute("UPDATE deals SET money_id=NULL WHERE id=?", (i,))
    return i


def deal_remove(db, i):
    if (db.one("SELECT status FROM deals WHERE id=?", int(i)) or {}).get("status") == "paid":
        raise ValueError("This deal is paid and in your books. Move it back a step first.")
    db.run("DELETE FROM deals WHERE id=?", int(i))


# ---------------------------------------------------------------- the road
def _pace(db):
    """New subscribers a day over up to four weeks; None until a week has been seen."""
    r = db.q("SELECT day, value FROM analytics WHERE video_id='channel' AND metric='subs' AND day>=? ORDER BY day", (date.today() - timedelta(days=28)).isoformat())
    n = (date.fromisoformat(r[-1]["day"]) - date.fromisoformat(r[0]["day"])).days if r else 0
    return (r[-1]["value"] - r[0]["value"]) / n if n >= 7 else None


def count(v):
    """A whole number as people and TikTok write it: 1250, 1,250, 1.250, 12.3K, 1.2M. Anything else is refused, never guessed."""
    s = str(v if v not in (None, "") else 0).strip().replace(" ", "").upper()
    if m := re.fullmatch(r"(\d+)(?:[.,](\d{1,2}))?([KM])", s):
        return int(Decimal(f"{m[1]}.{m[2] or 0}") * (1000 if m[3] == "K" else 10**6))
    if re.fullmatch(r"\d+|\d{1,3}(,\d{3})+|\d{1,3}(\.\d{3})+", s):
        return int(re.sub(r"[.,]", "", s))
    raise ValueError(s)


def tiktok_numbers(db, b):
    """TikTok gives small studios no way to read these, so the owner types them in. Every day's entry is kept for the chart."""
    try:
        new = {k: count(b.get(k)) for k in ("followers", "views30")}
    except ValueError:
        raise ValueError("Write both as whole numbers, such as 1250") from None
    if min(new.values()) < 0 or max(new.values()) > 10**11:
        raise ValueError("Write both as whole numbers, such as 1250")
    old = db.get("tiktok") or {}
    days = [d for d in old.get("days", []) if d[0] != date.today().isoformat()][-400:]
    db.set("tiktok", {**new, "at": time.time(), "days": [*days, [date.today().isoformat(), new["followers"], new["views30"]]]})


def rewards(db):
    """How far a TikTok channel is from being paid."""
    t = db.get("tiktok")
    if not t:
        return {"known": False, "tiers": [{**TIKTOK, "needs": [], "open": False}]}
    needs = [{"what": "Followers", "have": t["followers"], "need": TIKTOK["subs"], "days": None}, {"what": "Video views in 30 days", "have": t["views30"], "need": TIKTOK["views30"], "daily": round(t["views30"] / 30), "aim": round(TIKTOK["views30"] / 30)}]
    d = t["days"]
    n = (date.fromisoformat(d[-1][0]) - date.fromisoformat(d[0][0])).days
    pace = (d[-1][1] - d[0][1]) / n if n >= 7 else 0
    if pace > 0 and t["followers"] < TIKTOK["subs"]:
        needs[0]["days"] = round((TIKTOK["subs"] - t["followers"]) / pace)
    for x in needs:
        x["done"] = x["have"] >= x["need"]
    return {"known": True, "tiers": [{**TIKTOK, "needs": needs, "open": all(x["done"] for x in needs)}]}


def road(db):
    """How far the channel is from each of YouTube's two thresholds."""
    y, pace = db.get("youtube") or {}, _pace(db)
    if not y.get("synced"):
        return {"known": False, "tiers": [{**t, "needs": [], "open": False} for t in tiers()]}
    since = datetime.now(timezone.utc) - timedelta(days=90)
    ups = sum(v.get("privacy", "public") in ("public", None) and datetime.fromisoformat(v["published"].replace("Z", "+00:00")) > since for v in y.get("videos") or [])
    subs, shorts, hours, daily = y.get("subs"), y.get("shorts90"), y.get("hours365"), (y.get("views28") or 0) / 28
    out = []
    for t in tiers():
        needs = [{"what": "Subscribers", "have": subs, "need": t["subs"], "days": round((t["subs"] - subs) / pace) if subs is not None and pace and pace > 0 and subs < t["subs"] else None}]
        if t["uploads"]:
            needs.append({"what": "Public videos in 90 days", "have": ups, "need": t["uploads"]})
        needs.append({"what": "Shorts views in 90 days", "have": shorts, "need": t["shorts"], "daily": round(daily), "aim": round(t["shorts"] / 90), "or": {"what": "watch hours on longer videos in a year", "have": hours, "need": t["hours"]}})
        done = lambda n: (n["have"] or 0) >= n["need"] or ("or" in n and (n["or"]["have"] or 0) >= n["or"]["need"])  # noqa: E731
        for n in needs:
            n["done"] = done(n)
        out.append({**t, "needs": needs, "open": all(n["done"] for n in needs)})
    return {"known": True, "tiers": out}


def forecast(series, need, today=None):
    """When a number may reach what is needed: a range, from the slowest and fastest of its own last weeks. It says nothing before three whole
    weeks were seen, and nothing about luck: one video that takes off changes everything."""
    today = today or date.today()
    s = sorted((date.fromisoformat(d), v) for d, v in series if v is not None)
    if not s:
        return {"ok": False, "text": "No numbers yet."}
    end, have = s[-1]
    if have >= need:
        return {"ok": True, "done": True, "text": "Reached."}

    def at(d):  # the number on that day, on a straight line between the two readings around it
        a, b = max((x for x in s if x[0] <= d), default=None), min((x for x in s if x[0] >= d), default=None)
        return a[1] if a == b else a[1] + (b[1] - a[1]) * (d - a[0]).days / (b[0] - a[0]).days if a and b else None
    weeks = [at(end - timedelta(7 * k)) - at(end - timedelta(7 * k + 7)) for k in range(8) if at(end - timedelta(7 * k + 7)) is not None]
    if len(weeks) < 3:
        return {"ok": False, "text": f"A forecast needs three weeks of numbers; there {'is' if len(weeks) == 1 else 'are'} {len(weeks)}."}
    slow, fast = min(weeks), max(weeks)
    if fast <= 0:
        return {"ok": True, "text": "It is not growing right now, so there is no date."}
    soon = today + timedelta(7 * (need - have) / fast)
    late = today + timedelta(7 * (need - have) / slow) if slow > 0 else None
    far = lambda d: d is None or (d - today).days > 3 * 365  # noqa: E731
    if far(soon):
        return {"ok": True, "text": f"Not within three years at the pace of the best of the last {len(weeks)} weeks. One video that takes off changes that."}
    name = lambda d: f"{d:%B %Y}"  # noqa: E731
    return {"ok": True, "soon": soon.isoformat(), "late": None if far(late) else late.isoformat(),
            "text": f"{name(soon)} at the pace of the best week, " + ("and not within three years at the pace of the slowest" if far(late) else f"{name(late)} at the pace of the slowest" if name(late) != name(soon) else "and about the same at the slowest") + f", of the last {len(weeks)}."}


def when_paid(st):
    """The forecast for the followers that the first payment needs."""
    db = st.db
    if st.cfg["format"] == "comedy":
        return forecast([(d[0], d[1]) for d in (db.get("tiktok") or {}).get("days", [])], TIKTOK["subs"])
    return forecast([(r["day"], r["value"]) for r in db.q("SELECT day, value FROM analytics WHERE video_id='channel' AND metric='subs'")], TIERS[0]["subs"])


def original(st, n=10):
    """YouTube takes money away from a whole channel whose videos look mass-produced. These are the signs of it that can be counted."""
    rows = st.db.q("SELECT id FROM jobs WHERE status NOT IN ('rejected','cancelled') AND id IN (SELECT job_id FROM stages WHERE name='storyboard' AND status='done') ORDER BY created DESC LIMIT ?", n)
    if len(rows) < 3:
        return {"videos": len(rows), "signs": []}
    k, first, asks, worlds, own, cited = len(rows), Counter(), 0, Counter(), 0, 0
    for r in rows:
        s, b, res = st.out(r["id"], "script") or {}, st.out(r["id"], "storyboard") or {}, st.out(r["id"], "research") or {}
        first[(re.findall(r"[\w']+", (s.get("title") or "").lower()) or [""])[0]] += 1
        asks += "?" in (b.get("shots") or [{}])[0].get("narration", "")
        worlds.update({x.get("place") or x["template"] for x in b.get("shots", [])})
        own += bool(s.get("by_owner") or res.get("by_hand") and not res.get("starter"))  # a story that came with the studio is not the owner's work
        cited += all(x.get("fact_ids") or x.get("recording") for x in b.get("shots", []))
    many, comic = max(3, round(k * .6)), st.cfg["format"] == "comedy"
    (word, w), (place, p) = first.most_common(1)[0], (worlds.most_common(1) or [("", 0)])[0]
    signs = [
        {"ok": asks <= many, "text": "The openings vary." if asks <= many else f"{asks} of the last {k} videos open with a question. Start some with a fact or in the middle of the action."},
        {"ok": w < many or not word, "text": "The titles start differently." if w < many or not word else f"{w} of the last {k} titles start with “{word}”. Reword a few."},
        {"ok": p <= many, "text": "The scenes change from video to video." if p <= many else f"The {place.replace('_', ' ')} scene is in {p} of the last {k} videos. Pick subjects set somewhere else."},
        {"ok": cited == k, "text": "Every line rests on a checked source." if cited == k else f"{k - cited} of the last {k} videos have a line without a source."},
        {"ok": own * 3 >= k, "text": f"You wrote, directed or changed {own} of the last {k} scripts." + ("" if own * 3 >= k else " Put your own words into more of them: it is the clearest sign of a person behind the channel.")},
    ]
    if comic:  # no facts to cite; places come back in every sitcom, so that sign needs more videos to mean anything
        signs = [s for s in signs if "source" not in s["text"] and "question" not in s["text"] and "openings" not in s["text"] and (k >= 6 or "scene" not in s["text"])]
    return {"videos": k, "signs": signs}


def page(st):
    db = st.db
    done = db.get("pay_checks") or {}
    tt = st.cfg["format"] == "comedy"
    return {"road": rewards(db) if tt else road(db), "rules": rules("tiktok" if tt else "youtube"), "forecast": when_paid(st), "earned": earned(db), "original": original(st), "books": books(db, {"ads": "TikTok Creator Rewards"} if tt else {}), "checks": [{"id": k, "text": v, "on": bool(done.get(k))} for k, v in (TIKTOK_CHECKS if tt else CHECKS).items()], "currency": st.cfg["currency"]}


def tick(st, key, on):
    if key not in (TIKTOK_CHECKS if st.cfg["format"] == "comedy" else CHECKS):
        raise ValueError("Unknown item")
    st.db.change("pay_checks", lambda d: {**(d or {}), key: bool(on)})
