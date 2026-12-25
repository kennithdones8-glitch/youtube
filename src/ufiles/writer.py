"""Turn verified claims into a script, then a storyboard the animation engine can execute without interpretation."""
import re

from . import config
from .llm import STR, arr, obj
from .research import flat, geocode, norm, numbers, terms

HOOKS = {"A_question": "open with a short surprising question", "B_fact": "open with the single most unbelievable fact, stated flatly", "C_reveal": "open mid-scene, as if the viewer is watching the discovery happen"}
MIN_WORDS, MAX_WORDS = 76, 135  # about 33 to 58 seconds at the narrator's measured pace
BANNED = ["did you know", "delve", "imagine a world", "buckle up", "little did", "mind-blowing", "game-changer", "like and subscribe", "testament to", "in conclusion"]


LAB = re.compile(r"\b(projections?|pixels?|threshold|dataset|images?|imaging|radiographs?|factoriz\w+|FCI|UPP|RTI|CT|tomography|parameters?|research article|this (paper|article)|algorithm|coefficient\w*|"
                 r"statistic\w*|methodolog\w*|p-value|epoch|relations?)\b")


def storyworthy(claims, k=11):
    """Plain, surprising facts first; laboratory detail is true but makes dull narration."""
    from .research import HOOKY

    def score(c):
        w = c["text"].split()
        return (2 * (c["status"] == "corroborated") + min(4, len({h.lower() for h in HOOKY.findall(c["text"])})) - 2.5 * len(LAB.findall(c["text"]))
                - .08 * abs(len(w) - 18) - 1.2 * max(0, sum(map(len, w)) / len(w) - 5.6))
    keep = {c["id"] for c in sorted(claims, key=score, reverse=True)[:k]}
    return [c for c in claims if c["id"] in keep]


def problems(script, claims):
    """Every reason a script is not acceptable. Plain rules, no model opinion."""
    by = {c["id"]: c for c in claims}
    out, beats = [], script["beats"]
    words = sum(len(b["line"].split()) for b in beats)
    if words < MIN_WORDS:
        out.append(f"Too short: {words} words, need at least {MIN_WORDS}. Lengthen these beats with detail already in their facts: "
                   + ", ".join(str(i) for i, b in enumerate(beats, 1) if i > 1 and len(b["line"].split()) < 12) + ". Aim for 12 to 18 words each.")
    if words > MAX_WORDS:
        out.append(f"Too long: {words} words, the limit is {MAX_WORDS}. Cut the weakest details.")
    if not 6 <= len(beats) <= 9:
        out.append(f"Need 6 to 9 beats, got {len(beats)}.")
    if beats and len(re.split(r"(?<=[.?!])\s", beats[0]["line"].strip())[0].split()) > 14:
        out.append("The first sentence is the hook and must be 14 words or fewer.")
    used = set()
    for i, b in enumerate(beats, 1):
        ids = [x for x in b["fact_ids"] if x in by]
        used |= set(ids)
        if not ids:
            out.append(f"Beat {i} cites no valid fact id. Every beat must rest on a listed fact.")
            continue
        proof = " ".join(by[x]["text"] + " " + by[x]["quote"] for x in ids)
        extra = numbers(b["line"]) - numbers(proof)
        if extra:
            out.append(f"Beat {i} uses number(s) {', '.join(sorted(extra))} that are not in its cited facts. Remove or fix.")
        if len(b["line"].split()) > 30:
            out.append(f"Beat {i} is too long to say in one shot ({len(b['line'].split())} words, limit 30).")
        for w in BANNED:
            if w in b["line"].lower():
                out.append(f"Beat {i} uses the cliche '{w}'.")
        for j in range(i):
            if j < i - 1 and len(terms(b["line"]) & terms(beats[j]["line"])) > .7 * max(1, len(terms(b["line"]))):
                out.append(f"Beat {i} repeats beat {j + 1}.")
    if beats and len(used) < min(5, len(claims)):
        out.append("Use at least five different facts.")
    return out


def strays(line, proof, everything):
    """Names, numbers and strengthened quantities in a line that its own facts do not contain."""
    out = [f"number {n}" for n in sorted(numbers(line) - numbers(proof))]
    known = f" {flat(everything)} "
    for sent in re.split(r"(?<=[.?!:])\s+", line):
        for w in re.findall(r"[A-Z][\w'’-]+", " ".join(sent.split()[1:])):
            w = re.sub(r"['’]s$", "", w)
            if f" {flat(w)} " not in known and w not in ("Earth", "I'm", "I've", "I'll", config.DEFAULTS["host_name"]):
                out.append(f"the name {w}")
    if re.search(r"\bat least\b", proof) and re.search(r"\b(more than|over)\s+(\d|[a-z]+ty\b)", line.lower()):
        out.append("'more than' where the source says 'at least'")
    return out


def unsupported(llm, beat, claims):
    by = {c["id"]: c for c in claims}
    proof = "\n".join(f"- {by[i]['text']} (source: \"{by[i]['quote']}\")" for i in beat["fact_ids"] if i in by)
    r = llm.ask(f"Facts:\n{proof}\n\nNarration line: \"{beat['line']}\"\n\nCompare the line with the facts, phrase by phrase. Pay attention to WHAT happened, WHEN, WHERE and WHO: "
                "if the facts say data was collected in a year, a line saying it was solved in that year is wrong.\n"
                "Questions, comparisons, simpler words and talking to the viewer are fine. New events, dates, places, causes, superlatives or certainty are not.\n"
                "reasoning: one short sentence.\ninvented: the exact words that go beyond the facts, or an empty string.",
                obj(reasoning=STR, adds_facts={"type": "boolean"}, invented=STR), "You are a strict fact checker.", 0.0, max_tokens=160)
    return r["invented"] if r["adds_facts"] and r["invented"].strip() else ""


ROLES = [
    ("hook", "", (6, 18)),
    ("found", "where or when it was found, told like an adventure", (9, 28)),
    ("what", "what it actually is, once you look closely", (9, 28)),
    ("power", "the most amazing thing it could do", (9, 28)),
    ("clue", "how people studied it, or the clue that helped them understand it", (9, 28)),
    ("twist", "the detail nobody would expect", (9, 28)),
    ("ending", "a last thought that stays with the viewer, built on this fact", (9, 28)),
]


EXAMPLE = """Match the style of this finished script about another subject. Short sentences. Plain words. One picture per line. Every detail came from its sources:
What if the ancient Greeks built a computer?
It came from a shipwreck, more than a century ago. Just 82 broken, corroded pieces.
But look inside, and you find gears. At least 30 of them, all made of bronze.
Turning together, they could predict eclipses, many years ahead.
Then X-rays found something hidden in the broken pieces: tiny writing, unread for more than 2,000 years.
The sea kept this secret for 2,000 years. So what else is still down there?"""


def outline(llm, topic, claims):
    """Which verified fact carries each moment of the story."""
    facts = "\n".join(f"[{c['id']}] {c['text']}" for c in claims)
    ids = {"type": "integer", "enum": [c["id"] for c in claims]}
    jobs = "\n".join(f"{n}: {d or 'the most surprising fact, to stop someone scrolling'}" for n, d, _ in ROLES)
    r = llm.ask(f"Subject: {topic['title']}\n\nFacts:\n{facts}\n\nPick the one fact number that fits each moment of a short film. Use a different fact for every moment. Prefer concrete facts a ten-year-old would enjoy.\n{jobs}",
                obj(**{n: ids for n, _, _ in ROLES}), "You are a story editor.", 0.1, max_tokens=120)
    used, picks = set(), []
    for n, _, _ in ROLES:
        x = r[n]
        if x in used:
            x = next((c["id"] for c in claims if c["id"] not in used), x)
        used.add(x)
        picks.append(x)
    return picks


def write(db, llm, topic, claims, hook, job=None, attempts=4, seed=11):
    """Write one spoken line at a time. A small local model holds one fact and one job well; a whole script at once it does not."""
    claims = storyworthy(claims)
    by = {c["id"]: c for c in claims}
    everything = topic["title"] + " " + " ".join(c["text"] + " " + c["quote"] for c in claims)
    picks, beats, tries = outline(llm, topic, claims), [], 0
    for k, ((role, job_, (lo, hi)), fid) in enumerate(zip(ROLES, picks)):
        spare = [c["id"] for c in claims if c["id"] not in picks]
        note, line = "", None
        for n in range(attempts):
            if n == attempts - 1 and spare:  # this fact is not making a good line: try another
                fid = spare[0]
                note = ""
            c = by[fid]
            tries += 1
            story = "\n".join(b["line"] for b in beats) or "(nothing yet, this is the first line)"
            r = llm.ask(f"Film about: {topic['title']}\nSaid so far:\n{story}\n\nThe fact for the next line: {c['text']}\nIts source: \"{c['quote']}\"\n\n"
                        f"Write three different versions of the next sentence or two the narrator says. Job of this line: {job_ or HOOKS[hook]}.\n"
                        f"Each version is {lo + 4} to {hi - 5} words, in one or two complete sentences with a subject and a verb. It must follow on naturally from what was said so far without repeating it.\n"
                        "The narrator is a warm, exciting storyteller, like the voice of an adventure film, speaking to one viewer. Words a ten-year-old uses, plain and vivid. No lists of adjectives, no filler such as 'you know' or 'I bet', no 'I'. Name things instead of saying 'this thing'. Do not mention the cat.\n"
                        "Say only what the fact says. No other names, dates, places or numbers.\n"
                        + EXAMPLE + note,
                        obj(versions=arr(STR, 3, 3)), "You write short, clear, truthful lines for an animated adventure film.", .6 + .1 * n, seed=seed + 10 * k + n, max_tokens=260)
            why = []
            for v in sorted((norm(v) for v in r["versions"]), key=lambda v: abs(len(v.split()) - (lo + hi) / 2) - 2 * bool(re.search(r"\b(you|look|this)\b", v.lower()))):
                size, proof = len(v.split()), topic["title"] + " " + c["text"] + " " + c["quote"]
                bad = [f"{size} words long"] if not lo <= size <= hi else []
                bad += strays(v, proof, everything) + [f"the cliche '{w}'" for w in BANNED if w in v.lower()]
                if any(len(terms(v) & terms(b["line"]) - terms(topic["title"])) > .5 * max(1, len(terms(v))) for b in beats):
                    bad.append("repeats an earlier line")
                if not bad:
                    x = unsupported(llm, {"line": v, "fact_ids": [fid]}, claims)
                    bad = [f"invents \"{x}\""] if x else []
                if not bad:
                    line = v
                    break
                why.append(f"\"{v}\" ({'; '.join(bad)})")
            for w in why:
                db.log(f"Line {k + 1} rejected: {w}", job, "script")
            if line:
                break
            note = "\n\nThese were rejected, so do not repeat their mistakes:\n" + "\n".join(why)
        if not line:
            raise RuntimeError(f"No truthful line found for the {role} after {attempts} tries: {'; '.join(why)}")
        db.log(f"Line {k + 1} ({role}): {line}", job, "script")
        beats.append({"line": line, "fact_ids": [fid]})
    text = "\n".join(b["line"] for b in beats)
    r = llm.ask(f"Narration:\n{text}\n\ntitle: under 60 characters, intriguing, true, names the subject.\ndescription: two plain sentences using only what the narration says.\nhashtags: without spaces.",
                obj(title=STR, description=STR, hashtags=arr(STR, 3, 6)), "You title short documentary films truthfully.", 0.4, seed=seed, max_tokens=220)
    s = {"title": r["title"], "beats": beats, "description": r["description"], "hashtags": r["hashtags"], "hook_style": hook, "drafts": tries}
    bad = problems(s, claims)
    if bad:
        raise RuntimeError("Script rejected: " + " | ".join(bad))
    db.log("Script accepted: " + " / ".join(b["line"] for b in beats), job, "script")
    return s


# ---------------------------------------------------------------- storyboard
TRANSITIONS = ["cut", "dissolve", "whip", "flash"]


def fit(line, name):
    t = config.CATALOG["templates"][name]
    w = f" {flat(line)} "
    return sum((2 if " " in k else 1) for k in t["keywords"] if f" {k} " in w)


def storyboard(db, llm, topic, script, claims, job=None, picks=None):
    """`picks`: scenes already chosen by a person, as [{scene, purpose, place, emphasis, params}]; otherwise the model directs."""
    cat = config.CATALOG["templates"]
    menu = "\n".join(f"- {k}: {v['shows']}" for k, v in cat.items())
    lines = "\n".join(f"{i}. {b['line']}" for i, b in enumerate(script["beats"], 1))
    n = len(script["beats"])
    want = min(6, n)
    r = {"shots": picks} if picks else llm.ask(f"Narration for a film about {topic['title']}:\n{lines}\n\nAvailable 3D scenes:\n{menu}\n\n"
                f"Choose the scene that best shows what each line is talking about. {n} choices, in order. Use at least {want} different scenes and never the same scene twice in a row.\n"
                "purpose: in under 12 words, what the viewer should notice.\nplace: only for map_flyover, the real place name from the line; otherwise empty.\nemphasis: the 1-3 words of the line to highlight in captions.",
                obj(shots=arr(obj(scene={"type": "string", "enum": list(cat)}, purpose=STR, place=STR, emphasis=STR), n, n)),
                "You are a documentary film director.", 0.2)
    fixed, picks = bool(picks), [s["scene"] for s in r["shots"]]
    evidence = flat(" ".join(c["text"] + " " + c["quote"] for c in claims))
    coords = {}
    for i, s in enumerate(r["shots"]):
        if picks[i] == "map_flyover":
            place = s["place"].strip()
            at = geocode(db, place) if place and flat(place) in evidence else None  # never mark a place the sources don't mention
            if at:
                coords[i] = (place, *at)
    picks = picks if fixed else arrange([b["line"] for b in script["beats"]], picks, coords, want)
    shots, last_move, storm = [], None, False
    for i, (b, s, name) in enumerate(zip(script["beats"], r["shots"], picks)):
        t = cat[name]
        prior = picks[:i].count(name)
        moves = [m for m in t["moves"] if m != last_move] or t["moves"]
        move = moves[(i + prior) % len(moves)]
        last_move = move
        p, line = {}, b["line"].lower()
        if name == "map_flyover":
            p = {"place": coords[i][0], "lat": coords[i][1], "lon": coords[i][2], "span": 12}
        if name == "temple":
            p = {"time": "night" if prior or re.search(r"\b(night|star|stars|sky|moon)\b", line) else "sunset"}
        if name == "dinosaur_valley":
            p = {"animal": "sauropod" if re.search(r"\b(neck|sauropod\w*|plants?|herbivore\w*|giants?|largest|longest|diplodocus|brachiosaurus)\b", line) else "trex"}
        if name == "ancient_ship":
            p = {"mood": "storm" if prior or re.search(r"\b(storm|sank|wreck|shipwreck|lost)\b", line) else "calm"}
        if name == "desert_dig":
            p = {"time": "night" if re.search(r"\b(poach\w*|night|stolen|looted|thieves|gone)\b", line) else "day"}
        p.update(s.get("params") or {})
        trans = "cut" if i == 0 else {"eclipse": "dissolve", "orrery": "dissolve", "shipwreck": "dissolve", "mechanism_assembly": "flash"}.get(name, "whip" if i % 3 == 0 else "cut")
        shots.append({"id": f"S{i + 1:02d}", "narration": b["line"], "fact_ids": b["fact_ids"], "subtitle": b["line"], "emphasis": s["emphasis"],
                      "purpose": s["purpose"] or t["shows"], "visual": t["shows"], "template": name, "params": p, "objects": t["objects"], "environment": t["environment"], "characters": config.DEFAULTS["host_name"], "host": acting(i, n, b["line"]),
                      "camera_position": "hero framing defined by scene", "camera_move": move, "camera_amount": 1.0 if i else 1.4, "lighting": t["lighting"],
                      "animation": f"{t['shows']}; camera: {move.replace('_', ' ')}", "sfx": "wind" if p.get("state") == "empty" else t["sfx"] + ("_storm" if p.get("mood") == "storm" else "_loud" if p.get("signal") == "loud" else ""), "transition": trans, "seed": 7 + 13 * i, "duration": None})
    bad = check_board(shots, by_hand=bool(picks) and llm is None)
    if bad:
        raise RuntimeError("Storyboard rejected: " + "; ".join(bad))
    return {"shots": shots, "distinct_scenes": len(set(picks))}


def acting(i, n, line):
    """Direct Milo: he never speaks. He trots in, reacts to what the narrator says, meows twice, and dances at the end."""
    low = line.lower()
    if re.search(r"\b(sank|storm|lost|wreck|destroyed|vanished|corroded|broken)\b", low):
        mood = "worried"
    elif re.search(r"\b(first|only|never|predict\w*|thousand|extraordinar\w+|complex|most|oldest|before|believe)\b", low):
        mood = "amazed"
    else:
        mood = "happy" if i == n - 1 else "curious"
    action = ("celebrate" if i == n - 1 else "walk" if i == 0 else "lean_in" if re.search(r"\b(look\w*|inside|closer?|tiny|small|hidden|writing|inscription\w*|read|clue\w*)\b", low)
              else "amazed" if mood == "amazed" else ("point", "walk")[i % 2])
    return {"on": True, "front": i in {0, n - 1}, "action": action, "mood": "happy" if action == "celebrate" else mood, "meow": i in {1, max(3, n - 3)}}


def arrange(lines, picks, coords, want):
    """Keep the director's choices, but enforce variety: no repeats back to back, no scene more than twice, enough distinct sets."""
    names = list(config.CATALOG["templates"])
    ok = lambda i, n: n != "map_flyover" or i in coords
    out = []
    for i, p in enumerate(picks):
        rank = sorted((n for n in names if ok(i, n)), key=lambda n: -(fit(lines[i], n) * 2 + (3 if n == p else 0) - 2.5 * out.count(n)))
        out.append(next(n for n in rank if (not out or out[-1] != n) and out.count(n) < 2))
    while len(set(out)) < want:
        i = next(i for i in range(len(out) - 1, -1, -1) if out.count(out[i]) > 1)
        free = [n for n in names if n not in out and ok(i, n)]
        out[i] = max(free, key=lambda n: fit(lines[i], n))
    return out


FIELDS = ["id", "narration", "visual", "objects", "environment", "characters", "camera_position", "camera_move", "lighting", "animation", "sfx", "transition", "subtitle", "template"]


def check_board(shots, by_hand=False):
    """A person may keep one place for two shots while it changes (a jellyfish shrinks, then becomes a blob); never three."""
    out = []
    for s in shots:
        miss = [f for f in FIELDS if s.get(f) in (None, "", [])]
        if miss:
            out.append(f"{s['id']} is missing {', '.join(miss)}")
        if s["template"] not in config.CATALOG["templates"]:
            out.append(f"{s['id']} uses unknown scene {s['template']}")
    same = [a["template"] == b["template"] and not (by_hand and a["params"] != b["params"]) for a, b in zip(shots, shots[1:])]
    if any(same) or any(a["template"] == b["template"] == c["template"] for a, b, c in zip(shots, shots[1:], shots[2:])):
        out.append("the same scene appears twice in a row")
    if len({s["template"] for s in shots}) < 5:
        out.append("fewer than five distinct scenes")
    return out
