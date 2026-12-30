"""Several channels in one studio, and the money page. No model, Blender or network."""
import http.client
import json
import threading
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from ufiles import autopilot, channels, cli, config, keeper, money, planner, server, story, youtube
from ufiles.db import DB
from ufiles.pipeline import Studio

NEW = {"channel": "Tiny Machines", "topics": "How machines work\nInventions that failed", "color": "#5fd6b4", "voice": "bm_george"}


@pytest.fixture
def hub(tmp_path, monkeypatch):
    root = tmp_path / "studio"
    (root / "data").mkdir(parents=True)
    monkeypatch.delitem(vars(config), "DATA", raising=False)  # another test may have pinned it
    monkeypatch.setattr(config, "BASE", root / "data")
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.setattr(server, "start_worker", lambda *a: None)
    monkeypatch.setattr(keeper, "_woke", {"at": 0.0, "last": 0.0})
    (root / "config.json").write_text(json.dumps({"engine": "eevee", "post_time": "09:00", "tagline": "Mine"}))
    h = channels.Hub(Studio(DB(root / "data" / "studio.db"), None, SimpleNamespace(available=lambda: False, url="http://127.0.0.1:1")))
    monkeypatch.setattr(server.Handler, "hub", h)
    monkeypatch.setattr(server.Handler, "st", h.main)
    return h


def job(st, title="a"):
    return st.create(st.db.run("INSERT INTO topics(title,category) VALUES(?,'y')", title))


def test_a_new_channel_has_its_own_everything_but_shares_the_computer(hub):
    k = channels.create(hub, NEW)
    st = hub.get(k)
    assert st.cfg["engine"] == "eevee" and st.cfg["post_time"] == "09:00"  # this computer's renderer, and the same working days
    assert st.cfg["tagline"] == "" and st.cfg["host"] is False and st.cfg["voice"] == "bm_george"
    job(st)
    assert not hub.main.db.q("SELECT 1 FROM jobs") and st.db.path == config.BASE / "channels" / k / "studio.db"
    with config.use(k):
        assert config.CATEGORIES == ["How machines work", "Inventions that failed"] and planner.save(st.db, {"title": "x", "category": "How machines work"})
        channels.change(st, {"channel": "Small Machines", "color": "#b9a0ff"})
        assert config.load()["channel"] == "Small Machines" and config.DATA == st.db.path.parent
    assert config.DATA == config.BASE and config.load()["channel"] == "UNKNOWN KITTY FILES" and json.loads((config.ROOT / "config.json").read_text())["tagline"] == "Mine"
    for bad in ({"channel": "x"}, {"channel": "small machines"}, {"topics": " \n"}, {"topics": "\n".join(map(str, range(13)))}, {"voice": "../x"}, {"color": "red"}):
        with pytest.raises(ValueError):
            channels.create(hub, {**NEW, **bad})
    assert channels.create(hub, {**NEW, "channel": "Main"}) == "main-2"
    assert channels.create(hub, {**NEW, "channel": "日本"}) == "channel"


def test_channels_take_turns_and_one_that_is_put_away_rests(hub, monkeypatch):
    k = channels.create(hub, NEW)
    st, done = hub.get(k), []
    for s in (hub.main, st):
        for i in range(2):
            job(s, str(i))
        monkeypatch.setattr(s, "stage", lambda jid, name, s=s: (s.set(jid, "failed"), done.append((config.here(), s is st)), False)[-1])
    last = {}
    monkeypatch.setattr(channels, "Hub", lambda _: hub)
    cli.work(hub.main, False)
    assert done == [("", False), (k, True)] * 2 and last == {}
    with config.use(k):
        with pytest.raises(ValueError):
            with config.use(""):
                channels.put_away(hub, hub.main, True)
        channels.put_away(hub, st, True)
    assert [s for s, _ in hub.all()] == [""] and [s for s, _ in hub.all(True)] == ["", k] and st.db.get("paused")


def test_the_round_looks_after_every_channel(hub, monkeypatch):
    k = channels.create(hub, NEW)
    st = hub.get(k)
    hub.main.db.set("approved_stories", ["x"])
    monkeypatch.setattr(keeper, "model", lambda *a: None)
    j, seen = job(st), []
    monkeypatch.setattr(autopilot, "post_next", lambda s: seen.append(config.here()))
    assert keeper.round(hub.main, lambda db: seen.append("render"), lambda s: None, hub) is False
    assert seen == ["", "render", k] and st.db.one("SELECT status FROM jobs WHERE id=?", j)["status"] == "queued"


def test_each_channel_signs_in_for_itself_with_the_same_key_file(hub):
    k = channels.create(hub, NEW)
    youtube._save("youtube_client.json", {"client_id": "c", "client_secret": "s"})
    youtube._save("youtube_token.json", {"refresh_token": "t", "scope": ""})
    with config.use(k):
        assert youtube.has_client() and not youtube.connected()


def test_the_page_serves_each_channel_under_its_own_address(hub):
    k = channels.create(hub, NEW)
    s = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def call(path, body=None):
        r = urllib.request.Request(f"http://127.0.0.1:{s.server_port}{path}", json.dumps(body).encode() if body is not None else None, {"X-Studio": "1"})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=10) as x:
                return x.status, x.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    try:
        a, b, plain = (json.loads(call(p + "/api/state")[1]) for p in ("/c/main", f"/c/{k}", ""))
        assert (a["slug"], b["slug"], plain["slug"]) == ("main", k, "main") and b["channel"] == "Tiny Machines" and len(a["channels"]) == 2
        assert call(f"/c/{k}/api/plan", {"title": "Clock", "category": "How machines work"})[0] == 200 and call("/api/plan", {"title": "Clock", "category": "How machines work"})[0] == 400
        assert len(json.loads(call(f"/c/{k}/api/state")[1])["plan"]) == 1 and json.loads(call("/c/main/api/state")[1])["plan"] == []
        c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=10)  # one connection for several channels, as a browser does it
        got = []
        for p in (f"/c/{k}", "/c/main", "", f"/c/{k}"):
            c.request("GET", p + "/api/state")
            d = json.loads(c.getresponse().read())
            got.append((d["slug"], d["channel"], len(d["plan"])))
        c.close()
        assert got == [(k, "Tiny Machines", 1), ("main", "UNKNOWN KITTY FILES", 0), ("main", "UNKNOWN KITTY FILES", 0), (k, "Tiny Machines", 1)]
        assert call("/c/nothing/api/state")[0] == 404 and call("/c/..%2f..%2fetc/api/state")[0] == 404 and call("/c/nothing/api/pause", {})[0] == 400
        call(f"/c/{k}/api/money-add", {"kind": "cost", "amount": "3.10", "day": "2026-12-01", "note": "=1+1"})
        assert call(f"/c/{k}/api/money.csv")[1].decode().splitlines()[1] == "2026-12-01,Costs,-3.10,'=1+1" and hub.main.db.q("SELECT 1 FROM money") == []
    finally:
        s.shutdown()


def test_books_and_deals_add_up_to_the_cent(hub):
    db, today = hub.main.db, date.today().isoformat()
    for kind, a in (("ads", "0.10"), ("ads", "0.20"), ("cost", "1,000.05")):
        money.add(db, {"kind": kind, "amount": a, "day": today})
    assert money.totals(db) == {"month": 30 - 100005, "total": 30 - 100005, "in": 30, "out": 100005}
    for bad in ("", "-5", "0", "1.234", "nan", "1e99", "x", None):
        with pytest.raises(ValueError):
            money.add(db, {"kind": "ads", "amount": bad, "day": today})
    for bad in ({"kind": "x"}, {"day": "soon"}):
        with pytest.raises(ValueError):
            money.add(db, {"kind": "ads", "amount": "1", "day": today, **bad})
    d = money.deal(db, {"brand": "B", "status": "agreed"})
    with pytest.raises(ValueError):
        money.deal(db, {"id": d, "brand": "B", "status": "paid"})
    for _ in range(2):  # saving a paid deal twice counts it once
        money.deal(db, {"id": d, "brand": "B", "status": "paid", "amount": "50"})
    assert money.totals(db)["in"] == 5030
    with pytest.raises(ValueError):
        money.remove(db, db.one("SELECT money_id m FROM deals")["m"])
    with pytest.raises(ValueError):
        money.deal_remove(db, d)
    money.deal(db, {"id": d, "brand": "B", "status": "delivered", "amount": "50"})
    assert money.totals(db)["in"] == 30
    money.deal_remove(db, d)
    b = money.books(db)
    assert b["deals"] == [] and len(b["months"]) == 12 and b["months"][-1] == [today[:7], 30, 100005] and b["per1000"] is None


def test_the_road_to_being_paid_uses_only_real_numbers(hub):
    db, now = hub.main.db, datetime.now(timezone.utc)
    assert not money.road(db)["known"]
    vid = lambda n, days, privacy="public": {"id": f"v{n}", "privacy": privacy, "published": (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")}  # noqa: E731
    y = {"synced": time.time(), "subs": 600, "views": 9, "views28": 2800, "videos": [vid(1, 2), vid(2, 80), vid(3, 95), vid(4, 1, "private")], "shorts90": None, "hours365": None}
    db.set("youtube", y)
    fans, ads = money.road(db)["tiers"]
    assert [n["have"] for n in fans["needs"]] == [600, 2, None] and not fans["open"] and fans["needs"][0]["done"] and ads["needs"][0]["days"] is None  # no pace seen yet: no date is promised
    for i in range(15):
        db.run("INSERT INTO analytics VALUES('channel',?,'subs',?)", (date.today() - timedelta(days=14 - i)).isoformat(), 460 + 10 * i)
    db.set("youtube", {**y, "shorts90": 3_000_000, "videos": [vid(i, 5) for i in range(3)]})
    fans, ads = money.road(db)["tiers"]
    assert fans["open"] and not ads["open"] and ads["needs"][0]["days"] == 40 and ads["needs"][1]["daily"] == 100
    db.set("youtube", {**y, "subs": 1000, "hours365": 4000})
    assert money.road(db)["tiers"][1]["open"]


def test_signs_of_mass_production_are_counted(hub, monkeypatch):
    st = hub.main
    monkeypatch.setattr(config, "ROOT", server.config.Path(__file__).resolve().parents[1])
    assert money.original(st)["signs"] == []
    for n in ("wow_signal", "turritopsis", "dancing_plague"):
        story.load(st, config.ROOT / "stories" / f"{n}.json")
    r = money.original(st)
    assert r["videos"] == 3 and len(r["signs"]) == 5 and r["signs"][4]["ok"] and r["signs"][3]["ok"]
    money.tick(st, "twostep", True)
    assert [c["id"] for c in money.page(st)["checks"] if c["on"]] == ["twostep"]
    with pytest.raises(ValueError):
        money.tick(st, "minute", True)  # that one is about TikTok


def test_a_channel_without_milo_has_nobody_on_screen_and_no_meow(hub, monkeypatch):
    from ufiles import voice
    k = channels.create(hub, NEW)
    st = hub.get(k)
    monkeypatch.setattr(st, "out", lambda j, s: {"shots": [{"id": "S01", "narration": "x", "host": {"on": True, "meow": True}}]})
    monkeypatch.setattr(voice, "narrate", lambda *a: 1.0)
    monkeypatch.setattr(voice, "listen", lambda *a: [])
    monkeypatch.setattr(voice, "align", lambda *a: ([], 1))
    with config.use(k):
        assert st.do_narration("j")["shots"][0]["host"] == {"on": False, "meow": False}


def test_a_long_channel_name_fits_the_picture_and_the_colour_follows_the_channel():
    from ufiles import edit
    assert edit.wordmark(150, "The Extraordinary Museum of Lost Machines").width <= edit.W
    edit.colour("#5fd6b4")
    assert edit.AMBER == (95, 214, 180)
    edit.colour(config.DEFAULTS["color"])
    assert edit.AMBER == (255, 176, 46)
