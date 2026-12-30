"""One local SQLite file holds every record: topics, sources, claims, jobs, stages, logs, reviews."""
import json
import sqlite3
import time
from contextlib import contextmanager

from . import config, upgrades

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics(id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, angle TEXT, query TEXT,
  scores TEXT, total REAL, status TEXT NOT NULL DEFAULT 'candidate', origin TEXT, created REAL);
CREATE TABLE IF NOT EXISTS sources(id INTEGER PRIMARY KEY, topic_id INTEGER, kind TEXT, title TEXT, url TEXT, authors TEXT, year TEXT,
  licence TEXT, text TEXT, fetched REAL, UNIQUE(topic_id, url));
CREATE TABLE IF NOT EXISTS claims(id INTEGER PRIMARY KEY, topic_id INTEGER, text TEXT, quote TEXT, source_id INTEGER, support TEXT,
  status TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, topic_id INTEGER, status TEXT, priority INTEGER DEFAULT 0, created REAL, updated REAL,
  repairs INTEGER DEFAULT 0, quality TEXT, worker TEXT);
CREATE TABLE IF NOT EXISTS stages(job_id TEXT, name TEXT, status TEXT DEFAULT 'pending', attempts INTEGER DEFAULT 0, started REAL, finished REAL,
  wall REAL DEFAULT 0, cpu REAL DEFAULT 0, output TEXT, error TEXT, progress TEXT, PRIMARY KEY(job_id, name));
CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY, ts REAL, job_id TEXT, stage TEXT, level TEXT, message TEXT);
CREATE TABLE IF NOT EXISTS network(id INTEGER PRIMARY KEY, ts REAL, host TEXT, purpose TEXT, status TEXT, bytes INTEGER);
CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, ts REAL, job_id TEXT, decision TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY, kind TEXT, source TEXT, licence TEXT, attribution TEXT, restrictions TEXT);
CREATE TABLE IF NOT EXISTS analytics(video_id TEXT, day TEXT, metric TEXT, value REAL, PRIMARY KEY(video_id, day, metric));
CREATE TABLE IF NOT EXISTS posts(job_id TEXT PRIMARY KEY, posted REAL, video_id TEXT);
CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, angle TEXT, draft TEXT, notes TEXT, own INTEGER DEFAULT 0,
  at REAL, topic_id INTEGER, job_id TEXT, created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS money(id INTEGER PRIMARY KEY, day TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL, note TEXT, created REAL);
CREATE TABLE IF NOT EXISTS deals(id INTEGER PRIMARY KEY, brand TEXT NOT NULL, cents INTEGER, due TEXT, status TEXT NOT NULL, note TEXT, money_id INTEGER, created REAL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
"""

ASSETS = [
    ("host", "Cartoon host character", "blender/host.py (original design, built from code)", "Own work", "None", "None"),
    ("blender-scenes", "3D scenes", "blender/scenes.py (original procedural work)", "Own work", "None", "None"),
    ("sound-engine", "Music and sound effects", "src/ufiles/sound.py (synthesised, no samples)", "Own work", "None", "None"),
    ("natural-earth", "Map coastlines", "naturalearthdata.com 1:50m land", "Public domain", "Not required", "None"),
    ("kokoro-82m", "Narration voice", "huggingface.co/hexgrad/Kokoro-82M", "Apache-2.0", "Keep licence with redistributed model", "Commercial use allowed"),
    ("chatterbox", "Comedy voices (from recordings designed from descriptions, no real person)", "huggingface.co/ResembleAI/chatterbox", "MIT", "Not required for output", "Every take carries an inaudible mark that says it is synthetic"),
    ("whisper-base-en", "Caption timing", "Systran/faster-whisper-base.en", "MIT", "Not required for output", "None"),
    ("font-anton", "Caption font", "Google Fonts: Anton", "OFL-1.1", "Not required in video", "Font may not be sold alone"),
    ("font-archivo", "Interface font", "Google Fonts: Archivo", "OFL-1.1", "Not required in video", "Font may not be sold alone"),
    ("qwen2.5-7b", "Writing model", "ollama.com/library/qwen2.5:7b-instruct", "Apache-2.0", "Not required for output", "None"),
]


class DB:
    def __init__(self, path=None):
        path = path or config.DB_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, fresh = path, not path.exists()
        with self.tx() as c:
            c.execute("PRAGMA journal_mode=WAL")  # stays on in the file
            c.executescript(SCHEMA)
            c.executemany("INSERT OR REPLACE INTO assets VALUES(?,?,?,?,?,?)", ASSETS)
        upgrades.run(path, fresh)

    @contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()

    def q(self, sql, *a):
        with self.tx() as c:
            return [dict(r) for r in c.execute(sql, a).fetchall()]

    def one(self, sql, *a):
        r = self.q(sql, *a)
        return r[0] if r else None

    def run(self, sql, *a):
        with self.tx() as c:
            return c.execute(sql, a).lastrowid

    def get(self, key, default=None):
        r = self.one("SELECT value FROM settings WHERE key=?", key)
        return json.loads(r["value"]) if r else default

    def set(self, key, value):
        self.run("INSERT OR REPLACE INTO settings VALUES(?,?)", key, json.dumps(value))

    def change(self, key, f, default=None):
        """Read a value, change it and write it back as one step, so two parts of the studio never undo each other. f gets the old value and returns the new one."""
        with self.tx() as c:
            c.execute("BEGIN IMMEDIATE")
            r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            new = f(json.loads(r["value"]) if r else default)
            c.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, json.dumps(new)))
        return new

    def tidy(self, most=100_000):
        """The logs would grow for ever. The oldest ordinary lines go; warnings and errors stay."""
        with self.tx() as c:
            for table, keep in (("logs", " AND level='info'"), ("network", " AND status='ok'")):
                n = c.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                if n > most:
                    c.execute(f"DELETE FROM {table} WHERE id IN (SELECT id FROM {table} WHERE 1{keep} ORDER BY id LIMIT ?)", (n - most,))

    def log(self, message, job=None, stage=None, level="info"):
        self.run("INSERT INTO logs(ts,job_id,stage,level,message) VALUES(?,?,?,?,?)", time.time(), job, stage, level, str(message)[:4000])
        print(f"[{time.strftime('%H:%M:%S')}] {stage or '-'}: {message}", flush=True)
