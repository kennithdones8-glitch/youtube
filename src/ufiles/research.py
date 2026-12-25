"""Find topics, gather sources, and extract claims that can be traced to an exact sentence in a source.

The model proposes; plain code decides. A claim survives only if its quote really is in the source text and
every number in the claim is in that quote.
"""
import difflib
import html
import json
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET

from . import config, net
from .llm import INT, STR, arr, obj

WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
WORDS.update(thirty="30", forty="40", fifty="50", sixty="60", seventy="70", eighty="80", ninety="90", hundred="100", thousand="1000", million="1000000",
             first="1", second="2", third="3")
SOFT = {"zero", "one", "first", "second", "third"}  # too often ordinary English ("one of the", "a second later")
STOP = set("the a an of and or in on at to for by with from is are was were be been it its this that these those as which who had has have not but than then into over about their his her they he she we our can could may might also more most such each other some any all no".split())


def norm(s):
    s = html.unescape(s).replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", s).strip()


def flat(s):
    return re.sub(r"[^a-z0-9]+", " ", norm(s).lower()).strip()


def numbers(s):
    s = norm(s).lower()
    out = {n.replace(",", "").rstrip(".") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", s)}
    return out | {WORDS[w] for w in re.findall(r"[a-z]+", s) if w in WORDS and w not in SOFT}


def terms(s):
    return {re.sub(r"(ies|es|s)$", "", w) for w in flat(s).split() if len(w) > 2 and w not in STOP}


def quote_in(quote, text):
    q, t = flat(quote), flat(text)
    if len(q) < 25:
        return False
    if q in t:
        return True
    m = difflib.SequenceMatcher(None, t, q, autojunk=False).find_longest_match(0, len(t), 0, len(q))
    return m.size >= 0.85 * len(q)


# ---------------------------------------------------------------- discovery
def discover(db, llm, category, n=6):
    done = [t["title"] for t in db.q("SELECT title FROM topics")]
    shows = "; ".join(t["shows"] for t in config.CATALOG["templates"].values())
    item = obj(title=STR, angle=STR, search_query=STR, curiosity=INT, educational=INT, audience=INT, originality=INT)
    r = llm.ask(
        f"Category: {category}\n\nSuggest {n} specific, real, well-documented subjects for a 45-second educational video. Each must be one concrete thing "
        f"(a named object, place, species or event), be studied in published research, and contain a surprise most people don't know.\n"
        f"Our 3D library can currently show: {shows}. Prefer subjects these scenes can illustrate.\n"
        f"Already covered, do not repeat: {'; '.join(done[-40:]) or 'nothing'}\n"
        "search_query: 2-4 words that would find research papers on it. Score curiosity, educational, audience and originality from 1 to 10, honestly; not everything is a 9.",
        obj(topics=arr(item, 3, n)), "You are a documentary researcher. You never invent subjects.", 0.7, seed=int(time.time()) % 9999)
    added = []
    for t in r["topics"]:
        key = terms(t["title"])
        if any(len(key & terms(d)) >= max(1, 0.6 * min(len(key), len(terms(d)))) for d in done):
            continue
        s = {k: max(1, min(10, t[k])) for k in ("curiosity", "educational", "audience", "originality")}
        s["visual"] = coverage(t["title"] + " " + t["angle"] + " " + category)
        s["ease"] = min(10, s["visual"] + 1)
        s["confidence"] = None  # unknown until sources are actually read
        done.append(t["title"])
        tid = db.run("INSERT INTO topics(title,category,angle,query,scores,total,origin,created) VALUES(?,?,?,?,?,?,?,?)",
                     t["title"], category, t["angle"], t["search_query"], json.dumps(s), total(s), "discovery", time.time())
        added.append(tid)
    return added


def coverage(text):
    """How much of a subject the current scene library can really show, 1-10."""
    w = flat(text)
    hits = sum(any(f" {k} " in f" {w} " for k in t["keywords"]) for t in config.CATALOG["templates"].values())
    return min(10, 2 + 2 * hits)


WEIGHTS = {"curiosity": .22, "educational": .12, "visual": .20, "audience": .13, "originality": .10, "confidence": .15, "ease": .08}


def total(s):
    known = {k: w for k, w in WEIGHTS.items() if s.get(k) is not None}
    return round(10 * sum(s[k] * w for k, w in known.items()) / sum(known.values()), 1)


# ---------------------------------------------------------------- sources
def _pmc(db, query, limit):
    q = urllib.parse.quote(f"({query}) AND OPEN_ACCESS:Y AND HAS_FT:Y AND SRC:MED")
    r = net.get_json(db, f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}&format=json&resultType=core&pageSize=12", "Search research papers")
    want, out = terms(query), []
    for p in r["resultList"]["result"]:
        about = terms(p["title"] + " " + p.get("abstractText", ""))
        if re.match(r"(author |publisher )?(correction|erratum|retraction|corrigendum)", p["title"], re.I):
            continue  # part of another paper, not a source of its own
        if not p.get("pmcid") or len(want & about) < -(-len(want) * 2 // 3):
            continue
        try:
            root = ET.fromstring(net.get(db, f"https://www.ebi.ac.uk/europepmc/webservices/rest/{p['pmcid']}/fullTextXML", "Read a research paper"))
        except (net.Offline, ET.ParseError):
            continue
        paras = [norm("".join(x.itertext())) for x in root.iter("p")]
        text = "\n".join(x for x in paras if len(x) > 80)
        if len(text) > 1500:
            out.append(dict(kind="paper", title=norm(re.sub("<.*?>", "", p["title"])), url=f"https://europepmc.org/article/PMC/{p['pmcid']}",
                            authors=p.get("authorString", ""), year=str(p.get("pubYear", "")), licence=p.get("license", "open access"), text=text))
        if len(out) >= limit:
            break
    return out


def _wiki(db, title):
    base = "https://en.wikipedia.org/w/api.php?format=json&"
    hit = net.get_json(db, base + "action=query&list=search&srlimit=1&srsearch=" + urllib.parse.quote(title), "Find encyclopedia article")["query"]["search"]
    if not hit:
        return []
    t = hit[0]["title"]
    p = next(iter(net.get_json(db, base + "action=query&prop=extracts&explaintext=1&titles=" + urllib.parse.quote(t), "Read encyclopedia article")["query"]["pages"].values()))
    text = norm_paras(p.get("extract", "").split("\n== See also")[0])
    return [dict(kind="encyclopedia", title=t, url="https://en.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_")), authors="Wikipedia contributors", year="", licence="CC BY-SA 4.0", text=text)]


def norm_paras(t):
    return "\n".join(norm(x) for x in t.split("\n") if len(x) > 80)


def gather(db, topic):
    have = db.q("SELECT * FROM sources WHERE topic_id=?", topic["id"])
    if have:
        return have
    found = []
    for name, fn in (("Europe PMC", lambda: _pmc(db, topic["query"] or topic["title"], 4)), ("Wikipedia", lambda: _wiki(db, topic["title"]))):
        try:
            found += fn()
        except net.Offline as e:
            db.log(f"{name} unavailable, continuing without it ({e})", stage="research", level="warn")
    for s in found:
        db.run("INSERT OR IGNORE INTO sources(topic_id,kind,title,url,authors,year,licence,text,fetched) VALUES(?,?,?,?,?,?,?,?,?)",
               topic["id"], s["kind"], s["title"], s["url"], s["authors"], s["year"], s["licence"], s["text"], time.time())
    return db.q("SELECT * FROM sources WHERE topic_id=?", topic["id"])


HOOKY = re.compile(r"\b(first|oldest|only|earliest|largest|smallest|unique|unknown|mystery|surpris\w+|remarkabl\w+|extraordinar\w+|discover\w*|recover\w*|found|lost|"
                   r"shipwreck|centur\w+|ancient|predict\w*|never|until|before|built|calculat\w*|device|survive\w*|years|years ago|\d{4})\b", re.I)


def passages(text, about, k, size=1500):
    chunks, cur = [], ""
    for p in text.split("\n"):
        for s in re.split(r"(?<=[.!?]) (?=[A-Z])", p):
            if len(cur) + len(s) > size:
                chunks.append(cur)
                cur = ""
            cur += s + " "
    chunks.append(cur)
    want = terms(about)

    def score(i, c):
        n = max(60, len(c.split()))
        return (len(HOOKY.findall(c)) + 2 * len(want & terms(c))) / n + (.05 if i < 3 else 0) - .4 * c.count("Fig") / n - .02 * len(re.findall(r"[=\u2211\u00b1]", c))

    best = sorted(range(len(chunks)), key=lambda i: -score(i, chunks[i]))[:k]
    return [chunks[i] for i in sorted(best)]


def independent(a, b):
    """Different works by different people. Two papers from one team are not two witnesses."""
    who = lambda s: {re.sub(r"[^a-z]", "", x.split()[0].lower()) for x in (s["authors"] or "").split(",") if x.split()}
    return a["id"] != b["id"] and not (who(a) & who(b))


# ---------------------------------------------------------------- claims
def best_sentences(text, about, k):
    """The most story-worthy sentences of a paper, in reading order."""
    out, want = [], terms(about)
    for p in text.split("\n"):
        for x in re.split(r"(?<=[.!?]) (?=[A-Z])", p):
            x = re.sub(r"\s*\[[\d, -]+\]", "", x)
            n = len(x.split())
            if not 9 <= n <= 48 or re.search(r"\b(Fig|Figs|Table|Eq|Supplementary|doi|Data|dataset|licen[cs]e|funding|authors?|we|our|this paper|section)\b|https?:|[=\u2211\u00b1]", x):
                continue
            hits = {h.lower() for h in HOOKY.findall(x)}
            out.append((len(hits) + 1.2 * len(want & terms(x)) + 1.0 * bool(numbers(x)) - .03 * abs(n - 22), len(out), x))
    top = sorted(out, reverse=True)[:k]
    return [x for _, _, x in sorted(top, key=lambda r: r[1])]


def extract(db, llm, topic, sources, job=None, per_source=26, batch=13):
    """The model only points at a numbered sentence; the code copies the quote, so a quote can never be invented."""
    have = db.q("SELECT * FROM claims WHERE topic_id=?", topic["id"])
    if have:
        return have
    seen = []
    for s in sources:
        sents = best_sentences(s["text"], topic["title"] + " " + (topic["angle"] or ""), per_source)
        for at in range(0, len(sents), batch):
            part = sents[at:at + batch]
            lines = "\n".join(f"{i}. {x}" for i, x in enumerate(part, 1))
            r = llm.ask(
                f"Subject: {topic['title']}\n\nSentences from a published source:\n{lines}\n\nChoose the 4 to 6 sentences that would make a curious viewer say 'no way': how it was found, "
                "how old it is, what it could do, how it worked, why it is unusual, what is still unknown.\n"
                "sentence: its number.\nclaim: that sentence's most interesting fact retold in short plain English, using ONLY what that one sentence says. Name the subject. "
                "Keep its numbers and dates exactly. Add nothing you know from elsewhere. If the sentence says 'may', 'probably' or 'suggests', so must the claim.",
                obj(facts=arr(obj(sentence=INT, claim=STR), 3, 6)), "You retell facts faithfully. You never add knowledge that is not in the sentence.", 0.1, max_tokens=600)
            for f in r["facts"]:
                if not 1 <= f["sentence"] <= len(part):
                    continue
                c, q = norm(f["claim"]), part[f["sentence"] - 1]
                if any(difflib.SequenceMatcher(None, flat(c), flat(o)).ratio() > .8 for o in seen):
                    continue
                subject = terms(topic["title"])
                note = ""
                if not quote_in(q, re.sub(r"\s*\[[\d, -]+\]", "", s["text"])):
                    note = "Rejected: the quote is not in the source"
                elif numbers(c) - numbers(q):
                    note = "Rejected: a number in the claim is not in the quote: " + ", ".join(sorted(numbers(c) - numbers(q)))
                elif len((terms(c) - subject) & terms(q)) < .3 * len(terms(c) - subject):
                    note = "Rejected: the quote does not cover the claim"
                else:
                    seen.append(c)
                db.run("INSERT INTO claims(topic_id,text,quote,source_id,support,status,note) VALUES(?,?,?,?,?,?,?)",
                       topic["id"], c, q, s["id"], "[]", "rejected" if note else "quoted", note)
            db.log(f"Read {len(part)} key sentences of \"{s['title'][:60]}\"", job, "research")
    return db.q("SELECT * FROM claims WHERE topic_id=?", topic["id"])


def crosscheck(db, llm, topic, sources, job=None):
    """Judge each claim against its own quote, then look for a second, independent source."""
    schema = obj(entailed={"type": "boolean"}, second_source={"type": "string", "enum": ["supports", "contradicts", "says nothing"]}, second_quote=STR)
    for c in db.q("SELECT * FROM claims WHERE topic_id=? AND status='quoted'", topic["id"]):
        src = next(s for s in sources if s["id"] == c["source_id"])
        others = [s for s in sources if independent(s, src)]
        best = max(((len(terms(c["text"]) & terms(p)), s, p) for s in others for p in passages(s["text"], c["text"], 2, 900)), key=lambda x: x[0], default=(0, None, ""))
        r = llm.ask(f"Claim: {c['text']}\n\nQuote A: \"{c['quote']}\"\n\nPassage B: \"\"\"{best[2]}\"\"\"\n\n"
                    "entailed: does Quote A by itself fully support the claim, without exaggeration?\nsecond_source: does Passage B support the claim, contradict it, or say nothing about it?\n"
                    "second_quote: the exact sentence copied from Passage B that shows this, or an empty string.",
                    schema, "You are a strict fact checker. When unsure, answer false or 'says nothing'.", 0.0, max_tokens=250)
        sup, status, note = [], "single", "One source"
        if not r["entailed"]:
            status, note = "rejected", "Rejected: the quote does not fully support the claim"
        elif r["second_source"] == "contradicts" and best[1] and quote_in(r["second_quote"], best[1]["text"]):
            status, note = "disputed", "Another source disagrees: " + r["second_quote"][:300]
        elif r["second_source"] == "supports" and best[1] and quote_in(r["second_quote"], best[1]["text"]) and len(terms(c["text"]) & terms(r["second_quote"])) >= 2:
            status, note = "corroborated", "Two independent sources"
            sup = [{"source_id": best[1]["id"], "quote": r["second_quote"]}]
        elif src["kind"] == "paper":
            note = "One peer-reviewed source"
        db.run("UPDATE claims SET status=?, note=?, support=? WHERE id=?", status, note, json.dumps(sup), c["id"])
        db.log(f"{status}: {c['text']}", job, "research")
    return usable(db, topic["id"])


def usable(db, topic_id):
    """Corroborated claims, plus single-source claims when that source is a published paper."""
    return db.q("""SELECT c.*, s.title source_title, s.url source_url, s.kind FROM claims c JOIN sources s ON s.id=c.source_id
                   WHERE c.topic_id=? AND (c.status='corroborated' OR (c.status='single' AND s.kind='paper')) ORDER BY c.status, c.id""", topic_id)


BY_HAND = "quotes copied from the sources by hand"


def citable(db, topic_id):
    """What a finished video may rest on: the usable claims, plus those that came with a hand-directed story."""
    return db.q("""SELECT c.*, s.title source_title, s.url source_url, s.kind FROM claims c JOIN sources s ON s.id=c.source_id
                   WHERE c.topic_id=? AND (c.status='corroborated' OR (c.status='single' AND (s.kind='paper' OR c.note=?))) ORDER BY c.status, c.id""", topic_id, BY_HAND)


def research(db, llm, topic, job=None):
    sources = gather(db, topic)
    if not sources:
        raise RuntimeError("No open sources found for this topic. Choose another topic or check the internet connection.")
    extract(db, llm, topic, sources, job)
    good = crosscheck(db, llm, topic, sources, job)
    s = json.loads(topic["scores"] or "{}")
    two = sum(c["status"] == "corroborated" for c in good)
    s["confidence"] = min(10, round(2 + len(good) * .4 + two * .5 + min(3, len(sources)))) if good else 1
    db.run("UPDATE topics SET scores=?, total=?, status=? WHERE id=?", json.dumps(s), total(s), "researched" if len(good) >= 6 else "thin", topic["id"])
    if len(good) < 6:
        raise RuntimeError(f"Only {len(good)} facts could be verified; at least 6 are needed for an honest script.")
    return {"sources": len(sources), "claims": len(good), "corroborated": two}


def geocode(db, place):
    r = net.get_json(db, "https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + urllib.parse.quote(place), "Look up map coordinates")
    return (float(r[0]["lat"]), float(r[0]["lon"])) if r else None
