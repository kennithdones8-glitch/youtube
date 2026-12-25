"""Real photographs from the research papers themselves, shown inside the film.

Only papers whose own licence text is Creative Commons Attribution (or CC0) are accepted: those allow commercial reuse with
credit. The credit is printed on the picture and in the video description.
"""
import json
import re
import urllib.request

from PIL import Image

from . import config

KINDS = {"photo": "THE REAL THING", "scan": "REAL X-RAY", "model": "SCIENTISTS' MODEL"}


def _get(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (unknown-files studio)"})
    return urllib.request.urlopen(r, timeout=40).read()


def _plain(x):
    return " ".join(re.sub("<[^>]+>", " ", x).split())


def paper(pmc):
    """Licence, authors and figures of an open-access paper, kept on disk after the first download."""
    d = config.DATA / "pictures" / pmc
    f = d / "paper.json"
    if f.exists():
        return json.loads(f.read_text())
    t = _get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML").decode("utf8", "ignore")
    lic = _plain(" ".join(re.findall(r"<license.*?</license>", t, re.S)))
    bad = re.search(r"non-?commercial|no-?deriv|by-nc|by-nd", lic, re.I)
    ok = bool(re.search(r"Creative Commons Attribution|licenses/by/|publicdomain/zero", lic, re.I)) and not bad
    one = lambda p: _plain((re.findall(p, t, re.S) or [""])[0])
    names = re.findall(r"<surname>(.*?)</surname>", t.split("</contrib-group>")[0], re.S)
    p = {"pmc": pmc, "reusable": ok, "licence": lic[:600], "journal": one(r"<journal-title>(.*?)</journal-title>"), "year": one(r"<pub-date.*?<year>(\d{4})</year>"),
         "doi": one(r'<article-id pub-id-type="doi">(.*?)</article-id>'), "author": _plain(names[0]) if names else "", "more": len(set(names)) > 1,
         "figures": [{"file": (re.findall(r'xlink:href="([^"]+)"', x) or [""])[0], "caption": _plain(x)[:1500]} for x in re.findall(r"<fig .*?</fig>", t, re.S)]}
    d.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(p, indent=1))
    return p


def credit(p):
    return f"{p['author']}{' et al.' if p['more'] else ''} {p['year']}, {p['journal']}, CC BY"


def figure(pmc, number):
    """The full-size figure file (1 = Figure 1)."""
    p = paper(pmc)
    if not p["reusable"]:
        raise RuntimeError(f"{pmc} does not allow reuse of its pictures")
    f = config.DATA / "pictures" / pmc / f"fig{number}.img"
    if not f.exists():
        name = p["figures"][number - 1]["file"]
        if p["doi"].startswith("10.1371/"):
            url = f"https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.{name.rsplit('.', 1)[0].removeprefix('journal.')}"
        elif p["doi"].startswith("10.1038/"):
            url = f"https://media.springernature.com/full/springer-static/image/art%3A10.1038%2F{p['doi'].split('/')[1]}/MediaObjects/{name}"
        else:
            raise RuntimeError(f"No known picture address for {p['doi']}")
        f.write_bytes(_get(url))
        Image.open(f).verify()
    return f


def attach(shot, pmc, number, crop, kind, word, note=""):
    """Plan a picture for a shot: it appears as `word` is spoken."""
    if word not in shot["narration"].split():
        raise ValueError(f"'{word}' is not spoken in {shot['id']}")
    figure(pmc, number)
    p = paper(pmc)
    shot["picture"] = {"paper": pmc, "figure": number, "crop": crop, "kind": kind, "word": word, "credit": credit(p), "doi": p["doi"], "note": note}


def load(pic):
    im = Image.open(figure(pic["paper"], pic["figure"])).convert("RGB")
    x0, y0, x1, y1 = pic["crop"]
    return im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))


def window(shot, words):
    """When a shot's picture is on show: from the word that names it, never over a meow, gone before the cut."""
    a = next((w["s"] for w in words if w["shot"] == shot["id"] and w["w"] == shot["picture"]["word"]), shot["start"]) - .15
    b = min(shot["start"] + shot["duration"] - .15, a + 4.8)
    if shot.get("meow_at") is not None:
        b = min(b, shot["start"] + shot["meow_at"])
    return max(shot["start"], a), b
