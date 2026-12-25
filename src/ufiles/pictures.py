"""Real photographs from the research papers themselves, shown inside the film.

Only papers whose own licence text is Creative Commons Attribution (or CC0) are accepted: those allow commercial reuse with
credit. "nasa:ID" takes a picture from NASA's own library, which is in the public domain unless it says otherwise.
"pensoft:NUMBER" is a paper in a Pensoft open journal such as ZooKeys, read from the publisher; the same licence rule applies.
"yale:BOOK/PAGE" takes a page of an old book from Yale University Library, and only when the library dates the book before 1800.
The credit is printed in the video description.
"""
import json
import re
import urllib.request

from PIL import Image

from . import config

KINDS = {"photo": "THE REAL THING", "scan": "REAL X-RAY", "model": "SCIENTISTS' MODEL", "nasa": "REAL NASA PHOTO", "page": "THE REAL PAGE"}


def _get(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (unknown-files studio)"})
    return urllib.request.urlopen(r, timeout=40).read()


def _plain(x):
    return " ".join(re.sub("<[^>]+>", " ", x).split())


def nasa(nid):
    if not re.fullmatch(r"[\w-]+", nid):
        raise ValueError("That is not a NASA picture number")
    i = json.loads(_get(f"https://images-api.nasa.gov/search?nasa_id={nid}&media_type=image"))["collection"]["items"]
    m = next(x["data"][0] for x in i if x["data"][0]["nasa_id"] == nid)
    says = " ".join(str(m.get(k, "")) for k in ("title", "description", "photographer", "secondary_creator"))
    files = json.loads(_get(f"https://images-api.nasa.gov/asset/{nid}"))["collection"]["items"]
    big = next(h for size in ("~large", "~orig", "~medium") for h in (x["href"] for x in files) if size in h and h.lower().endswith((".jpg", ".png")))
    return {"pmc": "nasa:" + nid, "reusable": not re.search(r"copyright|\u00a9|\(c\)|all rights|courtesy|permission|\b(?:esa|jaxa|csa|getty|spacex|boeing)\b", says, re.I), "licence": "NASA media, public domain", "journal": "NASA Image and Video Library", "year": m.get("date_created", "")[:4],
            "doi": "", "author": "NASA", "more": False, "figures": [{"file": big.replace("http://", "https://").replace(" ", "%20"), "caption": f"{m['title']}. {m.get('description', '')}"[:1500]}]}


def yale(name):
    if not re.fullmatch(r"\d+/\w+", name):
        raise ValueError("That is not a Yale book and page")
    book, page = name.split("/")
    d = json.loads(_get(f"https://collections.library.yale.edu/manifests/{book}"))
    label = lambda x: " ".join(v for vs in x.values() for v in vs)
    when = next((label(m["value"]) for m in d["metadata"] if "Created Date" in label(m["label"])), "")
    years = [int(y) for y in re.findall(r"\d{4}", when)]
    body = next(c for c in d["items"] if label(c["label"]) == page)["items"][0]["items"][0]["body"]
    return {"pmc": "yale:" + name, "reusable": bool(years) and max(years) < 1800, "licence": f"Public domain by age, dated {when}", "journal": "Beinecke Rare Book and Manuscript Library, Yale University", "year": when, "doi": "", "author": "Yale University Library", "more": False,
            "figures": [{"file": (body[0] if isinstance(body, list) else body)["id"].replace("/full/full/", "/full/!2000,2000/"), "caption": f"{label(d['label'])}, page {page}"}]}


def paper(pmc):
    """Licence, authors and figures of an open-access paper, kept on disk after the first download."""
    d = config.DATA / "pictures" / re.sub(r"[:/]", "_", pmc)
    f = d / "paper.json"
    if f.exists():
        return json.loads(f.read_text())
    if pmc.startswith(("nasa:", "yale:")):
        p = (nasa if pmc.startswith("nasa:") else yale)(pmc[5:])
        d.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(p, indent=1))
        return p
    if re.fullmatch(r"pensoft:\d+", pmc):
        t = _get(f"https://zookeys.pensoft.net/article/{pmc[8:]}/download/xml/").decode("utf8", "ignore")
    else:
        try:
            t = _get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML").decode("utf8", "ignore")
        except OSError:                                                              # the other official library holds the same papers
            t = _get(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={pmc.removeprefix('PMC')}").decode("utf8", "ignore")
    lic = _plain(" ".join(re.findall(r"<license.*?</license>", t, re.S)))
    bad = re.search(r"non-?commercial|no-?deriv|by-nc|by-nd", lic, re.I)
    ok = bool(re.search(r"Creative Commons Attribution|licenses/by/|publicdomain/zero", lic, re.I)) and not bad
    one = lambda p: _plain((re.findall(p, t, re.S) or [""])[0])
    names = re.findall(r"<surname>(.*?)</surname>", t.split("</contrib-group>")[0], re.S)
    p = {"pmc": pmc, "reusable": ok, "licence": lic[:600], "journal": one(r"<journal-title[^>]*>(.*?)</journal-title>"), "year": one(r"<pub-date.*?<year>(\d{4})</year>"),
         "doi": one(r'<article-id pub-id-type="doi">(.*?)</article-id>'), "author": _plain(names[0]) if names else "", "more": len(set(names)) > 1,
         "figures": [{"file": (re.findall(r"https://binary\.pensoft\.net/fig/\d+", x) or re.findall(r'<(?:inline-)?graphic[^>]*xlink:href="([^"]+)"', x) or [""])[0], "caption": _plain(x)[:1500]} for x in re.findall(r"<fig .*?</fig>", t, re.S)]}
    d.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(p, indent=1))
    return p


def credit(p):
    if p["pmc"].startswith("nasa:"):
        return f"NASA, {p['figures'][0]['caption'].split('. ')[0]}"
    if p["pmc"].startswith("yale:"):
        return f"{p['figures'][0]['caption']}, {p['journal']}"
    return f"{p['author']}{' et al.' if p['more'] else ''} {p['year']}, {p['journal']}, CC BY"


def figure(pmc, number):
    """The full-size figure file (1 = Figure 1)."""
    p = paper(pmc)
    if not p["reusable"]:
        raise RuntimeError(f"{pmc} does not allow reuse of its pictures")
    f = config.DATA / "pictures" / re.sub(r"[:/]", "_", pmc) / f"fig{number}.img"
    if not f.exists():
        name = p["figures"][number - 1]["file"]
        if name.startswith(("https://images-assets.nasa.gov/", "https://collections.library.yale.edu/iiif/", "https://binary.pensoft.net/fig/")):
            url = name
        elif p["doi"].startswith("10.1371/"):
            url = f"https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.{name.rsplit('.', 1)[0].removeprefix('journal.')}"
        elif p["doi"].startswith("10.1038/"):
            old = re.fullmatch(r"(ncomms|srep)(\d+)-f(\d+)\.\w+", name)          # older papers were renamed on the journal's picture server
            if old:
                name = f"{dict(ncomms=41467, srep=41598)[old[1]]}_{p['year']}_Article_BF{old[1]}{old[2]}_Fig{old[3]}_HTML.jpg"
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
