"""What a video earned, partners, links that pay, the forecast, the rules, and what people look up. No network."""
import json
from datetime import date, datetime, timedelta

import pytest

from ufiles import autopilot, money, net, planner, radar, server
from ufiles.db import DB
from ufiles.pipeline import Studio

from test_craft import posted, st  # noqa: F401  the same studio

DAY = date(2026, 12, 30)


def grows(*n):
    return [((DAY - timedelta(7 * (len(n) - 1 - i))).isoformat(), x) for i, x in enumerate(n)]


def test_the_forecast_is_a_range_and_silent_without_three_weeks():
    assert not money.forecast([], 500)["ok"] and not money.forecast(grows(1, 2, 3), 500)["ok"]
    f = money.forecast(grows(100, 110, 130, 170), 500, DAY)  # 10 to 40 a week, 330 to go
    assert f["soon"] == (DAY + timedelta(days=57)).isoformat() and f["late"] == (DAY + timedelta(days=231)).isoformat()
    assert money.forecast(grows(100, 110, 130, 600), 500, DAY)["done"]
    assert "not growing" in money.forecast(grows(100, 90, 80, 70), 500, DAY)["text"]
    assert "Not within three years" in money.forecast(grows(1, 2, 3, 4), 10_000, DAY)["text"]
    assert money.forecast(grows(100, 100, 130, 170), 500, DAY)["late"] is None


def test_the_ad_threshold_doubles_on_the_first_of_february():
    ads = lambda d: money.tiers(d)[1]  # noqa: E731
    assert (ads(date(2027, 1, 31))["shorts"], ads(date(2027, 1, 31))["hours"]) == (10_000_000, 4000)
    assert (ads(date(2027, 2, 1))["shorts"], ads(date(2027, 2, 1))["hours"]) == (20_000_000, 8000)
    assert money.tiers(date(2027, 2, 1))[0]["subs"] == 500
    assert not any(r["old"] for r in money.rules("youtube", DAY)) and all(r["old"] for r in money.rules("youtube", date(2027, 3, 1)))
    assert all(r["link"].startswith("https://support.google.com/") for r in money.rules("youtube"))


def test_money_goes_to_its_video_and_a_partner_is_always_named(st):  # noqa: F811
    j = posted(st, "saving_it", 72)
    money.add(st.db, {"kind": "ads", "amount": "2.50", "day": "2026-12-30", "job": j})
    money.add(st.db, {"kind": "cost", "amount": "1", "day": "2026-12-30", "job": j})
    d = money.deal(st.db, {"brand": "Energy Co", "status": "talking", "job": j})
    assert "Energy" not in st.description(j)  # nothing agreed yet
    money.deal(st.db, {"id": d, "brand": "Energy Co", "status": "paid", "amount": "50"})  # the video stays although it is not named again
    assert st.description(j).startswith("Paid partnership with Energy Co. #ad\n")
    assert money.earned(st.db) == {j: {"in": 5250, "out": 100}}
    with pytest.raises(ValueError):
        money.add(st.db, {"kind": "ads", "amount": "1", "day": "2026-12-30", "job": "nothing"})


def test_links_that_pay_say_so_and_are_not_put_in_tiktok_captions(st):  # noqa: F811
    j = posted(st, "saving_it", 72)
    for bad in ("http://a.com", "javascript:alert(1)", "https://a b.com", ""):
        with pytest.raises(ValueError):
            money.offer(st.db, {"name": "Mic", "link": bad})
    i = money.offer(st.db, {"name": "Mic", "link": "https://shop.example.com/mic?a=1"})
    assert "https://" not in st.description(j)
    st.cfg["format"] = "facts"
    assert "(#ad)" in st.description(j) and "- Mic: https://shop.example.com/mic?a=1" in st.description(j)
    money.offer(st.db, {"id": i, "on": False})
    assert "#ad" not in st.description(j)


def test_a_sponsored_video_is_never_posted_by_the_studio(st, monkeypatch):  # noqa: F811
    from ufiles import youtube
    j = posted(st, "saving_it", 72)
    st.db.run("DELETE FROM posts")
    (st.folder(j) / "final.mp4").write_bytes(b"x")
    st.db.set("posting", {"on": True, "kids": False})
    now = datetime.now()
    planner.schedule(st.db, {"job": j, "at": (now + timedelta(hours=5)).timestamp()})
    sent = []
    monkeypatch.setattr(youtube, "post", lambda db, jid, *a: sent.append(jid) or "abcdefghijk")
    d = money.deal(st.db, {"brand": "B", "status": "agreed", "job": j})
    assert autopilot.post_next(st, now) is None and not sent
    money.deal_remove(st.db, d)
    autopilot.post_next(st, now)
    assert sent == [j]


def test_what_people_look_up_leaves_out_people_and_tragedies(st, monkeypatch):  # noqa: F811
    new = [["Main_Page", 9e6], ["Harry_Potter_(TV_series)", 280_000], ["Some_Actor", 300_000], ["Bay_Attack", 90_000], ["Quiet_film", 30_000], ["Axolotl", 60_000]]
    old = [["Main_Page", 9e6], ["Harry_Potter_(TV_series)", 24_000], ["Quiet_film", 29_000], ["Tiny", 7000]]
    what = {"Harry Potter (TV series)": "Upcoming fantasy television series", "Some Actor": "American film actor (born 1980)", "Bay Attack": "1961 attack in Cuba film", "Axolotl": "Species of amphibian"}

    def get(db, url, why, hosts=()):
        if "pageviews" in url:
            assert hosts == {"wikimedia.org"}
            return json.dumps({"items": [{"articles": [{"article": a, "views": v} for a, v in (new if url.endswith("/2026/12/28") else old)]}]})
        return json.dumps({"query": {"pages": {str(i): {"title": t, "description": d} for i, (t, d) in enumerate(what.items())}}})
    monkeypatch.setattr(net, "get", get)
    at = datetime.fromisoformat("2026-12-29T12:00:00+00:00").timestamp()
    assert [x["name"] for x in radar.look(st, at)] == ["Harry Potter (TV series)"]
    st.cfg["format"] = "facts"
    assert [x["name"] for x in radar.look(st, at)] == ["Axolotl"]
    assert not radar.due(st.db) and radar.due(st.db, st.db.get("radar")["at"] + 21 * 3600)


def test_the_page_gets_each_picture_list_once(st):  # noqa: F811
    j = posted(st, "saving_it", 72)
    s = server.state(st)
    assert s["jobs"][0]["art"] and "art" not in s["calendar"]["posted"][0] and s["calendar"]["posted"][0]["job"] == j
    assert all("error" not in x for x in s["jobs"][0]["stages"])
