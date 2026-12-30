"""The road to being paid by YouTube, and the channel's own books. Every figure is read from YouTube or typed in by the owner; nothing is guessed.

The rules were read on 25 December 2026 at support.google.com/youtube/answer/72851, 13429240, 12504220 and 1311392.
"""
import csv
import io
import re
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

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
    return db.run("INSERT INTO money(day,kind,cents,note,created) VALUES(?,?,?,?,?)", _day(b.get("day")), b["kind"], cents(b.get("amount")), _note(b.get("note")), time.time())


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
            "per1000": round(ads * 1000 / views) if views and ads else None, "entries": db.q("SELECT m.*, d.id deal FROM money m LEFT JOIN deals d ON d.money_id=m.id ORDER BY m.day DESC, m.id DESC LIMIT 200"),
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
    row = (brand, amount, due, status, _note(b.get("note")))
    with db.tx() as c:
        if b.get("id"):
            i = int(b["id"])
            old = c.execute("SELECT * FROM deals WHERE id=?", (i,)).fetchone()
            if not old:
                raise ValueError("That deal no longer exists")
            c.execute("UPDATE deals SET brand=?, cents=?, due=?, status=?, note=? WHERE id=?", (*row, i))
            entry = old["money_id"]
        else:
            i, entry = c.execute("INSERT INTO deals(brand,cents,due,status,note,created) VALUES(?,?,?,?,?,?)", (*row, time.time())).lastrowid, None
        if status == "paid" and entry:
            c.execute("UPDATE money SET cents=?, note=? WHERE id=?", (amount, brand, entry))
        elif status == "paid":
            m = c.execute("INSERT INTO money(day,kind,cents,note,created) VALUES(?,'sponsor',?,?,?)", (date.today().isoformat(), amount, brand, time.time())).lastrowid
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
        return {"known": False, "tiers": [{**t, "needs": [], "open": False} for t in TIERS]}
    since = datetime.now(timezone.utc) - timedelta(days=90)
    ups = sum(v.get("privacy", "public") in ("public", None) and datetime.fromisoformat(v["published"].replace("Z", "+00:00")) > since for v in y.get("videos") or [])
    subs, shorts, hours, daily = y.get("subs"), y.get("shorts90"), y.get("hours365"), (y.get("views28") or 0) / 28
    out = []
    for t in TIERS:
        needs = [{"what": "Subscribers", "have": subs, "need": t["subs"], "days": round((t["subs"] - subs) / pace) if subs is not None and pace and pace > 0 and subs < t["subs"] else None}]
        if t["uploads"]:
            needs.append({"what": "Public videos in 90 days", "have": ups, "need": t["uploads"]})
        needs.append({"what": "Shorts views in 90 days", "have": shorts, "need": t["shorts"], "daily": round(daily), "aim": round(t["shorts"] / 90), "or": {"what": "watch hours on longer videos in a year", "have": hours, "need": t["hours"]}})
        done = lambda n: (n["have"] or 0) >= n["need"] or ("or" in n and (n["or"]["have"] or 0) >= n["or"]["need"])  # noqa: E731
        for n in needs:
            n["done"] = done(n)
        out.append({**t, "needs": needs, "open": all(n["done"] for n in needs)})
    return {"known": True, "tiers": out}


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
    return {"road": rewards(db) if tt else road(db), "original": original(st), "books": books(db, {"ads": "TikTok Creator Rewards"} if tt else {}), "checks": [{"id": k, "text": v, "on": bool(done.get(k))} for k, v in (TIKTOK_CHECKS if tt else CHECKS).items()], "currency": st.cfg["currency"]}


def tick(st, key, on):
    if key not in (TIKTOK_CHECKS if st.cfg["format"] == "comedy" else CHECKS):
        raise ValueError("Unknown item")
    st.db.change("pay_checks", lambda d: {**(d or {}), key: bool(on)})
