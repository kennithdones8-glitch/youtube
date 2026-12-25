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


def unsupported(llm, beat, claims):
    by = {c["id"]: c for c in claims}
    proof = "\n".join(f"- {by[i]['text']} (source: \"{by[i]['quote']}\")" for i in beat["fact_ids"] if i in by)
    r = llm.ask(f"Facts:\n{proof}\n\nNarration line: \"{beat['line']}\"\n\nDoes the line state anything as fact that the facts above do not say? "
                "Rhetorical questions and mood are fine. New dates, causes, purposes, superlatives, people or certainty are not.\n"
                "invented: the exact invented words, or an empty string.", obj(adds_facts={"type": "boolean"}, invented=STR), "You are a strict fact checker.", 0.0, max_tokens=120)
    return r["invented"] if r["adds_facts"] and r["invented"].strip() else ""


def write(db, llm, topic, claims, hook, job=None, attempts=5, seed=11):
    schema = obj(title=STR, beats=arr(obj(line=STR, fact_ids=arr({"type": "integer"}, 1, 3)), 6, 9), description=STR, hashtags=arr(STR, 3, 6))
    claims = storyworthy(claims)
    facts = "\n".join(f"[{c['id']}] {c['text']}" for c in claims)
    base = (f"Subject: {topic['title']}\n\nVerified facts (the only facts you may use):\n{facts}\n\n"
            f"Write what {config.DEFAULTS['host_name']} says in a 45-second adventure Short. He is a small black cat, curious and brave, who walks through the story and talks straight to the viewer. {HOOKS[hook].capitalize()}.\n"
            "Shape: hook, the surprising fact, how it was found or how it worked, an unexpected twist, then a last line that lingers.\n"
            f"7 or 8 beats. Each beat is one or two spoken sentences, 12 to 18 words. Tell it in order: found, puzzled over, understood. Total {MIN_WORDS + 7}-{MAX_WORDS - 10} words.\n"
            "Voice: a brave friend letting the viewer in on a secret. Say 'you' and 'look'. Short plain words a ten-year-old knows; replace technical terms. Concrete nouns. Each beat makes the listener need the next one. Vary sentence length. "
            "Say the subject's name early. If a fact says 'may' or 'suggests', keep that doubt.\n"
            "Never add facts, dates, names or numbers that are not listed. fact_ids lists the facts each beat uses.\n"
            "Example of the voice, about a different subject: 'Look closely. This rock is breathing. Under its shell sits an animal older than the dinosaurs, and it has blue blood.'\n"
            "title: under 60 characters, intriguing but true. description: two sentences. hashtags: without spaces.")
    prompt, best = base, None
    for n in range(attempts):
        s = llm.ask(prompt, schema, "You write tight, vivid, truthful documentary narration.", 0.55 + .05 * n, seed=seed + n)
        for b in s["beats"]:
            b["line"] = norm(b["line"])
        bad = problems(s, claims)
        if not bad:
            for i, b in enumerate(s["beats"], 1):
                extra = unsupported(llm, b, claims)
                if extra:
                    bad.append(f"Beat {i} invents something its facts do not say: \"{extra}\". Say only what the facts support.")
        db.log(f"Draft {n + 1} text: " + " / ".join(b["line"] for b in s["beats"]), job, "script")
        db.log(f"Script draft {n + 1}: " + ("accepted" if not bad else f"{len(bad)} problem(s): " + " | ".join(bad)), job, "script")
        if not bad:
            s.update(hook_style=hook, drafts=n + 1)
            return s
        if best is None or len(bad) <= len(best[1]):
            best = (s, bad)
        draft = "\n".join(f"{i}. {b['line']} {b['fact_ids']}" for i, b in enumerate(best[0]["beats"], 1))
        prompt = base + f"\n\nYour previous draft:\n{draft}\n\nAn editor found these problems. Fix every one and keep what works:\n- " + "\n- ".join(best[1])
    raise RuntimeError("No draft passed the script rules after " + str(attempts) + " tries. Remaining problems: " + " | ".join(best[1]))


# ---------------------------------------------------------------- storyboard
TRANSITIONS = ["cut", "dissolve", "whip", "flash"]


def fit(line, name):
    t = config.CATALOG["templates"][name]
    w = f" {flat(line)} "
    return sum((2 if " " in k else 1) for k in t["keywords"] if f" {k} " in w)


def storyboard(db, llm, topic, script, claims, job=None):
    cat = config.CATALOG["templates"]
    menu = "\n".join(f"- {k}: {v['shows']}" for k, v in cat.items())
    lines = "\n".join(f"{i}. {b['line']}" for i, b in enumerate(script["beats"], 1))
    n = len(script["beats"])
    want = min(6, n)
    r = llm.ask(f"Narration for a film about {topic['title']}:\n{lines}\n\nAvailable 3D scenes:\n{menu}\n\n"
                f"Choose the scene that best shows what each line is talking about. {n} choices, in order. Use at least {want} different scenes and never the same scene twice in a row.\n"
                "purpose: in under 12 words, what the viewer should notice.\nplace: only for map_flyover, the real place name from the line; otherwise empty.\nemphasis: the 1-3 words of the line to highlight in captions.",
                obj(shots=arr(obj(scene={"type": "string", "enum": list(cat)}, purpose=STR, place=STR, emphasis=STR), n, n)),
                "You are a documentary film director.", 0.2)
    picks = [s["scene"] for s in r["shots"]]
    evidence = flat(" ".join(c["text"] + " " + c["quote"] for c in claims))
    coords = {}
    for i, s in enumerate(r["shots"]):
        if picks[i] == "map_flyover":
            place = s["place"].strip()
            at = geocode(db, place) if place and flat(place) in evidence else None  # never mark a place the sources don't mention
            if at:
                coords[i] = (place, *at)
    picks = arrange([b["line"] for b in script["beats"]], picks, coords, want)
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
        trans = "cut" if i == 0 else {"eclipse": "dissolve", "orrery": "dissolve", "shipwreck": "dissolve", "mechanism_assembly": "flash"}.get(name, "whip" if i % 3 == 0 else "cut")
        shots.append({"id": f"S{i + 1:02d}", "narration": b["line"], "fact_ids": b["fact_ids"], "subtitle": b["line"], "emphasis": s["emphasis"],
                      "purpose": s["purpose"] or t["shows"], "visual": t["shows"], "template": name, "params": p, "objects": t["objects"], "environment": t["environment"], "characters": config.DEFAULTS["host_name"], "host": acting(i, n, b["line"]),
                      "camera_position": "hero framing defined by scene", "camera_move": move, "camera_amount": 1.0 if i else 1.4, "lighting": t["lighting"],
                      "animation": f"{t['shows']}; camera: {move.replace('_', ' ')}", "sfx": t["sfx"] + ("_storm" if p.get("mood") == "storm" else ""), "transition": trans, "seed": 7 + 13 * i, "duration": None})
    bad = check_board(shots)
    if bad:
        raise RuntimeError("Storyboard rejected: " + "; ".join(bad))
    return {"shots": shots, "distinct_scenes": len(set(picks))}


def acting(i, n, line):
    """Direct the host: he speaks to the viewer at the open, the turn and the close, and acts the story out in between."""
    low = line.lower()
    talk = i in {0, n // 2, n - 1} or "?" in line and i % 2 == 0
    if re.search(r"\b(sank|storm|lost|wreck|destroyed|mystery|unknown|vanished|corroded|broken)\b", low):
        mood = "worried"
    elif re.search(r"\b(first|only|never|predict\w*|thousand|extraordinar\w+|complex|most|oldest|before)\b", low):
        mood = "amazed"
    else:
        mood = "happy" if i == n - 1 else "curious"
    return {"on": True, "talk": bool(talk), "mood": mood}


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


def check_board(shots):
    out = []
    for s in shots:
        miss = [f for f in FIELDS if s.get(f) in (None, "", [])]
        if miss:
            out.append(f"{s['id']} is missing {', '.join(miss)}")
        if s["template"] not in config.CATALOG["templates"]:
            out.append(f"{s['id']} uses unknown scene {s['template']}")
    if any(a["template"] == b["template"] for a, b in zip(shots, shots[1:])):
        out.append("the same scene appears twice in a row")
    if len({s["template"] for s in shots}) < 5:
        out.append("fewer than five distinct scenes")
    return out
