"""Voice actors for comedy: every line is said like somebody talking to a friend, by a voice that exists nowhere else.

Everybody has one recording in assets/voices, about ten seconds long, and everything they say in any video is said in that voice by Chatterbox
(free, MIT, runs on this computer). The recordings were designed from the descriptions below, so they belong to nobody. What somebody says in a row is
recorded as one long take: said line by line it sounds like a robot. The program is fetched once. A computer that cannot run it keeps the older,
plainer voices: a video never waits for this.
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

MODEL, REVISION = "ResembleAI/chatterbox", "5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18"
ENV = config.ROOT / ".voice-env"
CLIPS = config.ROOT / "assets" / "voices"  # who.flac, and in pitch.json how high each of them speaks in a video, in Hz
NEED = 9e9  # free disk for the program and the voices
VOICES = {
    "jay": "Black American teenage boy, about 17, ranting to his friends about something that just happened, fed up, fast, animated, funny without trying. Completely natural, no acting, no announcer.",
    "moose": "American teenage boy, 17, jock, loud chest voice, cocky, hyped up, talks fast over people, big swings in his voice, joking with his friends at lunch, real kid, not an actor.",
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


def together(lines, most=45):
    """Which lines are recorded as one take: [[0], [1, 3, 5], ...]. Somebody who only says a few words at a time starts cold every time, with another
    pitch and another melody, and that sounds like a robot. So everything they say in a story is said in one go and cut apart afterwards."""
    talkers = {who for who, text in lines if len(text.split()) > 18}  # whoever tells the story has long runs, and sounds like talking already
    out, open_ = [], {}
    for i, (who, text) in enumerate(lines):
        n = len(text.split())
        g = open_.get(who)
        if any(lines[q] == (who, text) for h in out for q in h):
            continue  # said before: the same recording
        if who in talkers:
            out.append([i])
        elif g and sum(len(lines[q][1].split()) for q in g) + n <= most:
            g.append(i)
        else:
            open_[who] = g = [i]
            out.append(g)
    return out


def apart(f, texts):
    """Cuts one take into its lines, each in the quietest place between two of them. Returns the sounds, the rate, and how well each was understood."""
    import soundfile as sf
    from . import voice
    a, sr = sf.read(f, dtype="float32")
    heard, end = voice.listen(f), len(a) / sr
    words, _ = voice.align([{"id": "take", "narration": " ".join(texts), "voice_start": 0.0, "duration": end}], heard)
    n = int(sr * .01)
    e = np.convolve([np.sqrt(np.mean(a[i:i + n] ** 2)) for i in range(0, len(a) - n, n)], np.ones(5) / 5, "same")
    cuts, k = [0], 0
    for text in texts[:-1]:
        k += len(text.split())
        x, y = words[k - 1], words[k]
        lo, hi = int((x["s"] + x["e"]) / 2 / .01), int((y["s"] + y["e"]) / 2 / .01)
        lo = min(max(lo, cuts[-1] // n + 1), len(e) - 1)
        cuts.append((lo + int(np.argmin(e[lo:max(lo + 1, hi)]))) * n)
    cuts.append(len(a))
    return [a[p:q] for p, q in zip(cuts, cuts[1:])], sr


def python():
    return next((p for p in (ENV / "bin/python", ENV / "Scripts/python.exe") if p.exists()), None)


def able():
    """Why this computer cannot have the voice actors, or None when it can."""
    if platform.system() == "Darwin" and platform.machine() != "arm64":
        return "Macs with an Intel processor cannot run them"
    if psutil.virtual_memory().total < 14e9:
        return "they need 16 GB of memory"
    if not ready() and shutil.disk_usage(config.ROOT).free < NEED:
        return "they need 9 GB of free disk space"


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
    """About 5 GB, once: the program, then the voices. Stops nothing if it fails; it is tried again with the next video."""
    if ready():
        return
    uv = shutil.which("uv") or str(Path.home() / ".local/bin/uv")
    log("Fetching the voice actors (about 5 GB, once)")
    if ENV.exists() and (ENV / "ready").exists():  # the program for the voices from before these
        shutil.rmtree(ENV)
    if not python():
        subprocess.run([uv, "venv", "-q", "--python", "3.12", str(ENV)], check=True, capture_output=True)
    extra = ["--extra-index-url", "https://download.pytorch.org/whl/cpu", "--index-strategy", "unsafe-best-match"] if platform.system() == "Linux" and not shutil.which("nvidia-smi") else []
    subprocess.run([uv, "pip", "install", "-q", "--python", str(python()), "chatterbox-tts==0.1.7", "setuptools<81", "soundfile", *extra], check=True, capture_output=True)
    _run({"fetch": True, "items": []})
    (ENV / "ready").write_text(REVISION)
    for old in ("VoiceDesign", "Base"):  # the voices from before these, 5 GB each
        shutil.rmtree(config.MODELS / "voices" / "hub" / f"models--Qwen--Qwen3-TTS-12Hz-1.7B-{old}", ignore_errors=True)
    log("The voice actors are ready")


def act(shots, folder, tick=lambda a, b: None, log=print, loud=False):
    """Every line as sound at 24 kHz: a file for the first cut of each line, None for the cuts that share it. Lines that were acted before are kept."""
    import soundfile as sf
    from .comedy import said
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pitch, lines, where, out = json.loads((CLIPS / "pitch.json").read_text()), [], [], []
    for g in breaths(shots):
        lines.append((shots[g[0]].get("voice") or shots[g[0]]["who"], " ".join(said(shots[i]["narration"], loud) for i in g)))
        where.append(len(out))
        out += [None] * len(g)
    takes, file = [], {}
    for g in together(lines):
        who, text = lines[g[0]][0], " ".join(lines[i][1] for i in g)
        x = {"text": text, "clip": str(CLIPS / f"{who}.flac"), "pitch": pitch[who], "parts": {}}
        for k, i in enumerate(g):
            file[lines[i]] = x["parts"][lines[i][1]] = str(folder / (key(who, text if len(g) == 1 else f"{k}|{text}") + ".wav"))
        x["out"] = file[lines[g[0]]] if len(g) == 1 else str(folder / (key(who, text) + "_whole.wav"))
        takes.append(x)
    for i, x in zip(where, lines):
        out[i] = file[x]
    todo = [x for x in takes if not all(Path(f).exists() for f in x["parts"].values())]
    n = [len(takes) - len(todo)]

    def got(d):
        if "done" in d:
            n[0] += 1
            tick(n[0], len(takes))
        elif "note" in d:
            log("Voice actors, " + d["note"])
    best = {}
    for go in range(3):  # a take with wrong words in it is said again
        if not todo:
            break
        _run({"items": [{k: x[k] for k in ("text", "clip", "pitch", "out")} for x in todo], "seed": go + 1}, got)
        for x in list(todo):
            f, parts = x["out"], x["parts"]
            if len(parts) > 1:
                sounds, sr = apart(f, list(parts))
                Path(f).unlink()
                for p, a in zip(parts.values(), sounds):
                    sf.write(p, a, sr)
            right = min(understood(p, w) for w, p in parts.items())  # a chain is as good as its worst line
            if f not in best or right > best[f][0]:
                best[f] = right, {p: Path(p).read_bytes() for p in parts.values()}
            if best[f][0] >= .8 or go == 2:
                for p, b in best[f][1].items():
                    Path(p).write_bytes(b)
                todo.remove(x)
            else:
                for p in parts.values():
                    Path(p).unlink()
                n[0] -= 1
    return out


def understood(f, text):
    """How much of a take is heard as what was written, 0 to 1."""
    from . import voice
    heard = voice.listen(f)
    return voice.align([{"id": "take", "narration": text, "voice_start": 0.0, "duration": heard[-1][2] if heard else 1.0}], heard)[1]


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
