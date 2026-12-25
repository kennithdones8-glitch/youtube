"""Stories directed by hand: one JSON file holds the sources, the facts with their exact quotes, the script and the scenes.

Loading one runs the same fact rules as the automatic writer, then stops at "script review". Nothing renders until it is approved.
"""
import json
import time
from pathlib import Path

from . import pictures, research, sound, voice, writer


def load(st, path):
    d, db = json.loads(Path(path).read_text()), st.db
    t = db.one("SELECT id FROM topics WHERE title=?", d["topic"])
    tid = t["id"] if t else db.run("INSERT INTO topics(title,category,angle,query,scores,total,status,origin,created) VALUES(?,?,?,?,?,?,?,?,?)",
                                   d["topic"], d["category"], d["angle"], d["topic"], "{}", 0, "researched", "story file", time.time())
    src = {}
    for k, s in d["sources"].items():
        db.run("INSERT OR IGNORE INTO sources(topic_id,kind,title,url,authors,year,licence,text,fetched) VALUES(?,?,?,?,?,?,?,?,?)",
               tid, s["kind"], s["title"], s["url"], s["authors"], s["year"], "quoted for fact checking only", "", time.time())
        src[k] = db.one("SELECT id FROM sources WHERE topic_id=? AND url=?", tid, s["url"])["id"]
    ids = {}
    for k, f in d["facts"].items():
        quotes = f["quotes"]
        first = next(iter(quotes))
        r = db.one("SELECT id FROM claims WHERE topic_id=? AND text=?", tid, f["text"])
        ids[k] = r["id"] if r else db.run("INSERT INTO claims(topic_id,text,quote,source_id,support,status,note) VALUES(?,?,?,?,?,?,?)", tid, f["text"], " / ".join(quotes.values()), src[first],
                                          json.dumps([src[q] for q in quotes]), "corroborated" if len(quotes) > 1 else "single", research.BY_HAND)
    claims = db.q("SELECT * FROM claims WHERE topic_id=?", tid)
    script = {"title": d["title"], "description": d["description"], "hashtags": d["hashtags"], "hook_style": d.get("hook_style", "A_question"), "drafts": 1, "music": sound.mood(d["category"], d.get("music")), "written_by": "directed by hand from checked facts",
              "beats": [{"line": b["line"], "fact_ids": [ids[f] for f in b["facts"]]} for b in d["beats"]]}
    bad = writer.problems(script, claims)
    if bad:
        raise ValueError("The script breaks the fact rules: " + " | ".join(bad))
    j = db.one("SELECT id, status FROM jobs WHERE topic_id=? ORDER BY created DESC LIMIT 1", tid)
    if j:
        db.run("UPDATE jobs SET priority=max(priority,1) WHERE id=?", j["id"])  # hand-directed stories go before the ones the studio writes itself
    if j and j["status"] not in ("script review", "queued", "failed"):
        raise ValueError(f"This story is already {j['status']} as job {j['id']}")
    jid = j["id"] if j else st.create(tid)
    db.run("UPDATE jobs SET priority=max(priority,1) WHERE id=?", jid)
    st.set(jid, "script review")
    picks = [{"scene": b["scene"], "purpose": b["purpose"], "place": "", "emphasis": b["emphasis"], "params": b.get("params")} for b in d["beats"]]
    board = writer.storyboard(db, None, {"title": d["topic"]}, script, claims, jid, picks)
    for s, b in zip(board["shots"], d["beats"]):
        s["host"].update({"meow": False, **b.get("milo", {})})  # he meows only where the story says so
        if b.get("recording"):
            if s["host"]["meow"]:
                raise ValueError("Milo cannot meow over a real recording")
            if not voice.recording(b["recording"]["file"]).exists():
                raise ValueError(f"No such recording: {b['recording']['file']}")
            s["recording"] = b["recording"]
        if b.get("picture"):
            p = b["picture"]
            try:
                pictures.attach(s, p["paper"], p["figure"], p["crop"], p["kind"], p["word"])
            except OSError as e:                                # a sleeping picture server should not stop a video
                db.log(f"The real picture for beat {s['id']} could not be downloaded ({e}); the scene is shown without it. Load the story again to retry", jid, "script", "warn")
    changed = [n for n, o in (("script", script), ("storyboard", board)) if st.out(jid, n) != json.loads(json.dumps(o))]
    if changed:
        st.rewind(jid, "script")
        for n, o in (("research", {"claims": len(claims), "by_hand": True}), ("script", script), ("storyboard", board)):
            db.run("UPDATE stages SET status='done', finished=?, output=? WHERE job_id=? AND name=?", time.time(), json.dumps(o), jid, n)
        db.log(f"Story loaded from {Path(path).name}; waiting for the script to be approved", jid, "script")
    return jid


def show(st, jid):
    b, s = st.out(jid, "storyboard")["shots"], st.out(jid, "script")
    n = sum(len(x["narration"].split()) for x in b)
    return "\n".join([f"{s['title']}   ({n} words, job {jid})", ""] + [f"{i}. {x['narration']}\n     [{x['template']}{' ' + str(x['params']) if x['params'] else ''}{', Milo meows' if x['host']['meow'] else ''}{', real picture' if x.get('picture') else ''}]" for i, x in enumerate(b, 1)])


