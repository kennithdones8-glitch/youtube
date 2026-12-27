"""Several channels, one studio. Each channel has its own videos, plan, settings, books and YouTube sign-in; they share the computer and take turns."""
import json
import re
from datetime import date

from . import autopilot, comedy, config, money, youtube
from .db import DB

VOICES = {"am_michael": "Michael, warm American", "am_fenrir": "Fenrir, deep American", "am_puck": "Puck, lively American", "af_heart": "Heart, soft American", "af_bella": "Bella, bright American",
          "bm_george": "George, calm British", "bm_fable": "Fable, storybook British", "bf_emma": "Emma, clear British"}
COLORS = ("#ffb02e", "#5fd6b4", "#6cb8ff", "#ff8d78", "#b9a0ff", "#b8d84a", "#ff9ccb", "#e3cfa4")


class Hub:
    """Every channel's studio. The first channel is ""."""
    def __init__(self, main):
        self.main, self.open = main, {}

    def slugs(self):
        d = config.BASE / "channels"
        return ["", *sorted(p.parent.name for p in d.glob("*/config.json"))] if d.is_dir() else [""]

    def get(self, slug):
        if slug in ("", "main"):
            return self.main
        if slug not in self.slugs():
            raise ValueError("There is no such channel")
        if slug not in self.open:
            from .pipeline import Studio
            with config.use(slug):
                self.open[slug] = Studio(DB(), None, self.main.llm)
        return self.open[slug]

    def all(self, away=False):
        """[(slug, studio)] with fresh settings; channels that are put away only when asked for."""
        out = []
        for s in self.slugs():
            st = self.get(s)
            with config.use(s):
                st.refresh()
            if away or not st.cfg["archived"]:
                out.append((s, st))
        return out


def _clean(b, new):
    out = {}
    if new or "channel" in b:
        out["channel"] = " ".join(str(b.get("channel") or "").split())
        if not 2 <= len(out["channel"]) <= 40:
            raise ValueError("Give the channel a name of 2 to 40 characters")
    if "tagline" in b:
        out["tagline"] = " ".join(str(b["tagline"] or "").split())[:48]
    if new or "topics" in b:
        t = list(dict.fromkeys(" ".join(x.split())[:60] for x in str(b.get("topics") or "").split("\n") if x.strip()))
        if not 1 <= len(t) <= 12:
            raise ValueError("Write between 1 and 12 subjects, one on each line")
        out["categories"] = t
    if "voice" in b:
        if b["voice"] not in VOICES:
            raise ValueError("Choose a voice from the list")
        out["voice"] = b["voice"]
    if "color" in b:
        if b["color"] not in COLORS:
            raise ValueError("Choose a colour from the list")
        out["color"] = b["color"]
    if new and b.get("format") == "comedy":
        out["format"], out["swearing"], out["post_time"] = "comedy", "loud", "18:00"
    if "host" in b:
        out["host"] = bool(b["host"])
    return out


def create(hub, b):
    """A new channel with the same way of working. Returns its slug."""
    new = _clean(b, True)
    names = [st.cfg["channel"].lower() for _, st in hub.all(True)]
    if new["channel"].lower() in names:
        raise ValueError("You already have a channel with this name")
    base = slug = re.sub(r"[^a-z0-9]+", "-", new["channel"].lower()).strip("-")[:30] or "channel"
    n = 1
    while slug in hub.slugs() or slug == "main":
        n += 1
        slug = f"{base}-{n}"
    like = hub.get(str(b.get("like") or "")).cfg
    keep = {k: like[k] for k in ("voice", "voice_speed", "breath", "post_days", "post_time", "stock_target", "scripts_ahead")}
    d = config.folder(slug)
    d.mkdir(parents=True)
    (d / "config.json").write_text(json.dumps({"tagline": "", "series": "EPISODE", "host": False, "approve_scripts": True, **keep, **new}, indent=1) + "\n")
    st = hub.get(slug)
    st.db.log(f"Channel created: {new['channel']}")
    if comedy.on(new):
        with config.use(slug):
            comedy.starters(st)  # stories to read straight away
    return slug


def change(st, b):
    """Name, look and subjects of the channel in hand."""
    from .insights import save_settings
    save_settings(st, _clean(b, False))


def put_away(hub, st, on):
    from .insights import save_settings
    if on and not config.here():
        raise ValueError("The first channel holds the studio's own settings, so it stays. You can pause it instead.")
    save_settings(st, {"archived": bool(on)})
    st.db.set("paused", bool(on))  # what is being made stops at the next frame and is kept


def brief(slug, st):
    """One line of the overview of all channels."""
    from .server import doing_now
    with config.use(slug):
        db, y, c = st.db, st.db.get("youtube") or {}, autopilot.counts(st.db)
        m = money.totals(db)
        return {"slug": slug or "main", "name": st.cfg["channel"], "format": st.cfg["format"], "tiktok": db.get("tiktok"), "color": st.cfg["color"], "archived": st.cfg["archived"], "autopilot": bool(db.get("autopilot")), "paused": bool(db.get("paused")), "now": doing_now(st), "stock": c,
                "connected": youtube.connected(), "synced": y.get("synced"), "subs": y.get("subs"), "views28": y.get("views28"), "month": m["month"], "total": m["total"],
                "next": None if st.cfg["archived"] else (autopilot.calendar(st)["upcoming"] or [None])[0], "today": date.today().isoformat()}
