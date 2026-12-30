"""How the database of an older studio becomes that of this one, and its safety copies.

Steps only ever add: a new table, column or index. An older version of the studio can therefore still open a database that a newer one has
upgraded, so going back after a bad update loses nothing. Never change or remove a step here; add the next one at the end.
"""
import sqlite3
import time
from pathlib import Path

KEEP = 14  # daily copies

STEPS = (
    # 1: a video can be out in more than one place, or be posted again; `posts` keeps its first time out
    """CREATE TABLE IF NOT EXISTS also(id INTEGER PRIMARY KEY, job_id TEXT NOT NULL, platform TEXT NOT NULL, posted REAL, link TEXT, UNIQUE(job_id, link));
       CREATE INDEX IF NOT EXISTS logs_job ON logs(job_id, id);
       CREATE INDEX IF NOT EXISTS logs_level ON logs(level, id);
       CREATE INDEX IF NOT EXISTS network_host ON network(host, purpose, ts);
       CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status, created);
       CREATE INDEX IF NOT EXISTS claims_topic ON claims(topic_id);
       CREATE INDEX IF NOT EXISTS reviews_job ON reviews(job_id, ts);""",
    # 2: what people did with each video, one reading a day on each platform
    """CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, job_id TEXT NOT NULL, platform TEXT NOT NULL, day TEXT NOT NULL, hours REAL, views INTEGER, likes INTEGER, comments INTEGER,
         shares INTEGER, saves INTEGER, follows INTEGER, watched REAL, source TEXT, created REAL, UNIQUE(job_id, platform, day))""",
    # 3: which video earned it, and links that pay
    """ALTER TABLE money ADD COLUMN job_id TEXT;
       ALTER TABLE deals ADD COLUMN job_id TEXT;
       CREATE TABLE IF NOT EXISTS offers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, link TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created REAL)""",
)


def version(path):
    c = sqlite3.connect(path, timeout=30)
    try:
        return c.execute("PRAGMA user_version").fetchone()[0]
    finally:
        c.close()


def copy(path, name):
    """A whole and checked copy of a database that may be in use. Returns its path."""
    out = Path(path).parent / "backups" / f"{name}.db"
    out.parent.mkdir(exist_ok=True)
    tmp = out.with_suffix(".part")
    tmp.unlink(missing_ok=True)
    a, b = sqlite3.connect(path, timeout=30), sqlite3.connect(tmp)
    try:
        a.backup(b)
        if b.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("The copy of the database is damaged")
    finally:
        a.close()
        b.close()
    tmp.replace(out)
    return out


def daily(path, now=None):
    """One copy a day, the newest KEEP of them. Returns the copy, or None when today's is there."""
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    d = Path(path).parent / "backups"
    if (d / f"day-{day}.db").exists():
        return None
    out = copy(path, "day-" + day)
    for old in sorted(d.glob("day-*.db"))[:-KEEP]:
        old.unlink()
    return out


def newest(path):
    """The time of the latest copy, or None."""
    return max((p.stat().st_mtime for p in (Path(path).parent / "backups").glob("*.db")), default=None)


def restore(path, copy_):
    """Put a copy back. What was there is kept beside it first."""
    c = sqlite3.connect(copy_)
    try:
        if c.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("That copy is damaged. Choose another one.")
        kept = copy(path, "replaced-" + time.strftime("%Y%m%d-%H%M%S"))
        d = sqlite3.connect(path, timeout=30)
        try:
            c.backup(d)
        finally:
            d.close()
    finally:
        c.close()
    return kept


def run(path, fresh=False):
    """Bring a database up to date. An existing one is copied first; a step is done whole or not at all."""
    have = version(path)
    if have >= len(STEPS):  # up to date, or last used by a newer studio
        return have
    if not fresh:
        copy(path, f"before-{have + 1}")
    c = sqlite3.connect(path, timeout=30, isolation_level=None)
    try:
        for n in range(have, len(STEPS)):
            c.execute("BEGIN IMMEDIATE")
            try:
                if c.execute("PRAGMA user_version").fetchone()[0] == n:  # another program may just have done it
                    for sql in filter(str.strip, STEPS[n].split(";")):
                        c.execute(sql)
                    c.execute(f"PRAGMA user_version={n + 1}")
                c.execute("COMMIT")
            except Exception:
                c.execute("ROLLBACK")
                raise
    finally:
        c.close()
    return len(STEPS)
