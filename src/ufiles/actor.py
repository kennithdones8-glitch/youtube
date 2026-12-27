"""Voice actors for comedy: every line is acted from a written direction ("fed up, talking to a friend"), by a voice that exists nowhere else.

Everybody has one recording in assets/voices, about ten seconds long, and every line in every video is said in exactly that voice by Qwen3-TTS
(free, Apache-2.0, runs on this computer). The recordings were designed from the descriptions below, so they belong to nobody. Describing the voice
anew for every line was tried first: the same person sounded like somebody else from one sentence to the next. The program is fetched once. A computer that cannot run it keeps the older, plainer voices: a video never waits for this.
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

MODEL, REVISION = "Qwen/Qwen3-TTS-12Hz-1.7B-Base", "fd4b254389122332181a7c3db7f27e918eec64e3"
ENV = config.ROOT / ".voice-env"
CLIPS = config.ROOT / "assets" / "voices"  # who.flac, and in said.json what is said in it and how high they speak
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
PACE = {"sad": 2.7, "evil": 2.8, "deadpan": 3.2, "dazed": 2.5}  # words a second; everything else is quicker


def key(who, text):
    return hashlib.sha1(json.dumps([REVISION, (CLIPS / f"{who}.flac").stat().st_size, who, text]).encode()).hexdigest()[:16]


def breaths(shots):
    """Which cuts are said in one breath: [[0], [1, 2], ...]. A line that is cut in two pictures is still one line, or it sounds chopped."""
    out = []
    for i, s in enumerate(shots):
        if out and shots[i - 1]["who"] == s["who"] and (s.get("flow") or shots[i - 1]["line"] == s["line"] and not shots[i - 1].get("play") and not shots[i - 1]["pause"]):
            out[-1].append(i)
        else:
            out.append([i])
    return out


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
    return python() is not None and (ENV / "ready").exists() and (ENV / "ready").read_text().strip() == REVISION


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
    shutil.rmtree(config.MODELS / "voices" / "hub" / "models--Qwen--Qwen3-TTS-12Hz-1.7B-VoiceDesign", ignore_errors=True)  # the program that made up voices, from before everybody had their own
    log("The voice actors are ready")


def act(shots, folder, tick=lambda a, b: None, log=print, loud=False):
    """Every line as sound at 24 kHz: a file for the first cut of each line, None for the cuts that share it. Lines that were acted before are kept."""
    from .comedy import said
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines, items, out = json.loads((CLIPS / "said.json").read_text()), [], []
    for g in breaths(shots):
        who, text = shots[g[0]].get("voice") or shots[g[0]]["who"], " ".join(said(shots[i]["narration"], loud) for i in g)
        items.append({"text": text, "clip": str(CLIPS / f"{who}.flac"), "said": lines[who]["said"], "pitch": lines[who]["pitch"], "out": str(folder / (key(who, text) + ".wav"))})
        out += [items[-1]["out"]] + [None] * (len(g) - 1)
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
    return out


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
        if quiet_ <= 16:  # a third of a second
            keep.append(a[i * n:(i + 1) * n])
    a = np.concatenate(keep)
    want = PACE.get(mood, 3.7)
    k = min(1.12, want / max(.1, words / (len(a) / sr)))
    if words >= 4 and k > 1.03:
        r = subprocess.run([config.ffmpeg(), "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"atempo={k:.3f}", "-f", "f32le", "-"], input=a.tobytes(), capture_output=True, check=True)
        a = np.frombuffer(r.stdout, np.float32).copy()
    f = min(len(a) // 2, int(sr * .006))
    a[:f] *= np.linspace(0, 1, f)
    a[len(a) - f:] *= np.linspace(1, 0, f)
    return a
