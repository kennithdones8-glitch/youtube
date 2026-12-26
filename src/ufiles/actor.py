"""Voice actors for comedy: every line is acted from a written direction ("fed up, talking to a friend"), by a voice that exists nowhere else.

The voices are designed from the descriptions below by Qwen3-TTS (free, Apache-2.0, runs on this computer). It lives in its own environment and is
fetched once. A computer that cannot run it keeps the older, plainer voices: a video never waits for this.
"""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import psutil

from . import config

MODEL, REVISION = "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", "5ecdb67327fd37bb2e042aab12ff7391903235d3"
ENV = config.ROOT / ".voice-env"
NEED = 12e9  # free disk for the program and the voices
VOICES = {
    "jay": "Young man, about 24, American, smooth low-mid voice, naturally funny, relaxed, sounds like a friend talking into his phone at 2 am. Understated, dry, quick, mumbles slightly. Completely natural, no acting, no announcer.",
    "moose": "Man, about 25, American, relaxed low voice, sounds like a real friend hanging out on the couch, half laughing, casual, a little sleepy. Speaks at a normal volume. Completely natural, no acting, no announcer.",
    "nia": "Young woman, about 24, American, low calm voice, bored, very dry, sounds like a friend who is looking at her phone. Completely natural, no acting.",
    "pip": "Girl, about ten, American, low energy, bored, talks like a tired adult, quiet and flat. Real child in a real kitchen, natural, no acting, not cute, not a cartoon.",
    "mom": "Woman, about 45, American, low relaxed voice, tired, dry humor, sounds like a real mom talking from the next room. Completely natural, no acting.",
    "boss": "Man, about 50, American, low quiet voice, worn out after a long shift, dry, sounds like a real manager talking to himself. Completely natural, no acting.",
    "teacher": "Woman, about 45, American, low tired voice, dry, sounds like a real teacher in the last hour of a Friday. Completely natural, no acting.",
    "guy": "Man, about 30, American, relaxed ordinary voice, polite, a little unsure, sounds like somebody you meet at the store. Completely natural, no acting.",
    "lady": "Woman, about 30, American, relaxed friendly voice, sounds like a real neighbor at the door. Completely natural, no acting.",
    "kid": "Boy, about ten, American, low energy, matter of fact, talks like a tired adult. Real child, natural, no acting, not cute, not a cartoon.",
    "officer": "Man, about 45, American, low slow calm voice, sounds like a real police officer near the end of his shift. Completely natural, no acting.",
    "coach": "Man, about 55, from Texas, thick warm Texan drawl, low gravelly voice, slow and sure of himself, sounds like a real high school coach leaning on a truck. Completely natural, no acting, no announcer.",
    "ollie": "Young man, about 22, from London, natural modern British accent, polite, dry, quiet, a little worried, sounds like a real student talking to a flatmate. Completely natural, no acting, not posh.",
    "tony": "Man, about 35, from Brooklyn, strong New York accent, quick, casual, a little hoarse, sounds like a real driver talking over his shoulder. Completely natural, no acting, no announcer.",
    "nana": "Woman, about 70, from Louisiana, soft Southern accent, slow, warm, a little raspy, sounds like a real grandmother on her porch. Completely natural, no acting.",
}
HOW = {"neutral": "matter of fact, relaxed", "happy": "cheerful and completely unashamed, smiling", "angry": "really angry, raising the voice", "smug": "pleased with himself or herself, a small laugh in the voice", "sad": "quiet and hurt, voice close to breaking",
       "shocked": "cannot believe it, almost yelling", "deadpan": "flat, instant, brutally honest, no emotion at all", "nervous": "panicking, too fast, trying to sound normal", "evil": "low and slow, enjoying it, almost whispering", "disgust": "grossed out", "proud": "very proud, as if this were a great achievement", "dazed": "very slow, dreamy, long pauses, amazed by ordinary things"}
# Everybody but the storyteller talks like a real person in the room: loud, theatrical voices were tried, and they were cringe.
CALM = {"neutral": "casual, matter of fact", "happy": "in a good mood, laughing a little, not loud", "angry": "annoyed, talking fast, like arguing with friends for real", "smug": "casual, sure of himself or herself, as if this is obvious", "sad": "quiet, a little hurt, not crying",
        "shocked": "in disbelief, talking fast, half laughing", "deadpan": "flat, quick, not even looking up", "nervous": "a bit too quick, trying to sound normal", "evil": "quiet, calm, slightly amused", "disgust": "dry, put off", "proud": "pleased, a quick laugh, not loud", "dazed": "very slow and relaxed, dreamy, amazed by ordinary things"}
PACE = {"sad": 2.7, "evil": 2.8, "deadpan": 3.2, "dazed": 2.5}  # words a second; everything else is quicker


def key(who, text, how):
    return hashlib.sha1(json.dumps([REVISION, VOICES[who], text, how]).encode()).hexdigest()[:16]


def direction(s):
    moods = HOW if s.get("who", "jay") == "jay" else CALM
    how = s.get("how") or moods.get(s.get("mood"), moods["neutral"])
    return f"{'Telling a friend what happened, fed up: ' if s.get('aside') else ''}{how}"


def python():
    return next((p for p in (ENV / "bin/python", ENV / "Scripts/python.exe") if p.exists()), None)


def able():
    """Why this computer cannot have the voice actors, or None when it can."""
    if platform.system() == "Darwin" and platform.machine() != "arm64":
        return "Macs with an Intel processor cannot run them"
    if psutil.virtual_memory().total < 14e9:
        return "they need 16 GB of memory"
    if not ready() and shutil.disk_usage(config.ROOT).free < NEED:
        return "they need 12 GB of free disk space"


def ready():
    return python() is not None and (ENV / "ready").exists()


def state():
    """For the settings page: ready, to be fetched with the next video, or why not."""
    return "ready" if ready() else able() or "next"


def _env():
    return {**os.environ, "HF_HOME": str(config.MODELS / "voices"), "HF_HUB_DISABLE_TELEMETRY": "1", "TOKENIZERS_PARALLELISM": "false"}


def _run(job, tick=lambda d: None):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "job.json"
        f.write_text(json.dumps({"model": MODEL, "revision": REVISION, **job}))
        with open(Path(d) / "err", "w+") as err:
            p = subprocess.Popen([str(python()), str(config.ROOT / "scripts" / "act.py"), str(f)], stdout=subprocess.PIPE, stderr=err, text=True, env=_env())
            for line in p.stdout:
                if line.startswith("{"):
                    tick(json.loads(line))
            if p.wait():
                err.seek(0)
                raise RuntimeError((err.read().strip().splitlines() or ["The voice actors stopped"])[-1][:300])


def install(log=print):
    """About 6 GB, once: the program, then the voices. Stops nothing if it fails; it is tried again with the next video."""
    if ready():
        return
    uv = shutil.which("uv") or str(Path.home() / ".local/bin/uv")
    log("Fetching the voice actors (about 6 GB, once)")
    if not python():
        subprocess.run([uv, "venv", "-q", "--python", "3.12", str(ENV)], check=True, capture_output=True)
    extra = ["--extra-index-url", "https://download.pytorch.org/whl/cpu", "--index-strategy", "unsafe-best-match"] if platform.system() == "Linux" and not shutil.which("nvidia-smi") else []
    subprocess.run([uv, "pip", "install", "-q", "--python", str(python()), "qwen-tts==0.1.1", "soundfile", *extra], check=True, capture_output=True)
    _run({"fetch": True, "items": []})
    (ENV / "ready").write_text(REVISION)
    log("The voice actors are ready")


def act(shots, folder, tick=lambda a, b: None, log=print, loud=False):
    """Every shot's line as sound at 24 kHz, in order. Lines that were acted before are kept."""
    from .comedy import said
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    items = []
    for s in shots:
        text, how = said(s["narration"], loud), direction(s)
        items.append({"text": text, "how": f"{VOICES[s.get('voice') or s['who']]} Right now: {how}.", "out": str(folder / (key(s.get("voice") or s["who"], text, how) + ".wav"))})
    todo = {x["out"]: x for x in items if not Path(x["out"]).exists()}
    n = [len(items) - sum(x["out"] in todo for x in items)]

    def got(d):
        if "done" in d:
            n[0] += 1
            tick(n[0], len(items))
        elif "note" in d:
            log("Voice actors, " + d["note"])
    if todo:
        _run({"items": list(todo.values())}, got)
    return [x["out"] for x in items]


def tighten(a, sr, words, mood=None):
    """Comedy is quick: long gaps inside a line are cut short, and a slow reading is sped up a little without changing its pitch."""
    a = np.asarray(a, np.float32)
    n = max(1, int(sr * .02))
    e = np.array([np.sqrt(np.mean(a[i:i + n] ** 2)) for i in range(0, len(a), n)])
    loud = e > max(.004, .06 * np.percentile(e, 95))
    if not loud.any():
        return a
    first, last = max(0, int(np.argmax(loud)) - 2), len(loud) - int(np.argmax(loud[::-1])) + 3
    keep, quiet_ = [], 0
    for i in range(first, min(last, len(e))):
        quiet_ = 0 if loud[i] else quiet_ + 1
        if quiet_ <= 13:  # a quarter of a second
            keep.append(a[i * n:(i + 1) * n])
    a = np.concatenate(keep)
    want = PACE.get(mood, 3.7)
    k = min(1.25, want / max(.1, words / (len(a) / sr)))
    if words >= 4 and k > 1.03:
        r = subprocess.run([config.ffmpeg(), "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"atempo={k:.3f}", "-f", "f32le", "-"], input=a.tobytes(), capture_output=True, check=True)
        a = np.frombuffer(r.stdout, np.float32).copy()
    f = min(len(a) // 2, int(sr * .006))
    a[:f] *= np.linspace(0, 1, f)
    a[len(a) - f:] *= np.linspace(1, 0, f)
    return a
